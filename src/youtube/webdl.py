"""Audio download client for loader.to / y2down.cc (p.savenow.to API) + request ledger.

Used as the audio source for the whisper fallback when yt-dlp is blocked on a
cloud IP and Supadata is capped or out of budget.

    GET https://p.savenow.to/api/v2/download?format=mp3&url=<watch URL>&apikey=$VIDEODOWNLOADAPI_KEY

The API answers with JSON: ``success``, ``id``, ``progress_url``, ``title``,
``info.image`` and sometimes ``download_url`` directly.  When the file is not
ready yet, ``GET <progress_url>`` returns ``progress`` (0..1000), ``success``,
``text`` and ``download_url`` at the end.  Only ``mp3`` (audio) and ``360``
(360p video) are requested here.

Cost: the free key gives 25 requests on the account, then the service is
pay-as-you-go (crypto only).  Every call goes through a ``WebdlBudget`` backed
by the git-tracked ledger ``data/youtube/webdl_usage.json`` with a per-run cap
(``--webdl-max-requests``, default 0 = off) and a monthly cap
(``--webdl-monthly-cap``, default 25).
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .constants import (
    USER_AGENT,
    WEBDL_API_KEY_ENV,
    WEBDL_BASE_URL,
    WEBDL_DEFAULT_MONTHLY_CAP,
    WEBDL_DOWNLOAD_PATH,
    WEBDL_FORMATS,
    WEBDL_POLL_INTERVAL_SECONDS,
    WEBDL_POLL_TIMEOUT_SECONDS,
    WEBDL_TIMEOUT_SECONDS,
    WEBDL_USAGE_FILENAME,
)
from .util import atomic_write_json, to_utc_iso, utcnow, utcnow_iso

Logger = Callable[[str], None]
# (method, url, headers, body, timeout) -> (status, lower-case headers, body bytes)
Transport = Callable[[str, str, dict[str, str], bytes | None, float], tuple[int, dict[str, str], bytes]]

# Errors that stop the download source for the rest of the run (key / wallet / rate limit).
STOP_KINDS = ("auth", "credits", "forbidden", "limit")


class WebdlError(RuntimeError):
    def __init__(
        self,
        kind: str,
        message: str,
        *,
        status: int | None = None,
        retry_after: float | None = None,
    ):
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.status = status
        self.retry_after = retry_after


def classify_http_status(status: int) -> str:
    if status == 401:
        return "auth"
    if status == 402:
        return "credits"
    if status == 403:
        return "forbidden"
    if status == 404:
        return "not_found"
    if status == 429:
        return "limit"
    if status >= 500:
        return "server"
    return "client"


def _error_message(body: bytes, status: int) -> str:
    text = body.decode("utf-8", errors="replace").strip() if body else ""
    if text:
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            for key in ("message", "error_message", "error", "detail"):
                value = payload.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()[:300]
            code = payload.get("error_code")
            if code:
                return f"{code}"[:300]
        return text[:300]
    return f"HTTP {status}"


def _retry_after_seconds(headers: dict[str, str] | None) -> float | None:
    if not headers:
        return None
    for key, value in headers.items():
        if str(key).lower() == "retry-after":
            try:
                return max(0.0, float(str(value).strip()))
            except ValueError:
                return None
    return None


def _urllib_request(
    method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float
) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return (
                int(response.status),
                {str(k).lower(): str(v) for k, v in response.headers.items()},
                response.read(),
            )
    except urllib.error.HTTPError as exc:
        try:
            err_body = exc.read() or b""
        except Exception:  # noqa: BLE001
            err_body = b""
        err_headers = {str(k).lower(): str(v) for k, v in (exc.headers.items() if exc.headers else [])}
        return int(exc.code), err_headers, err_body
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise WebdlError("network", f"download API request failed: {exc}") from exc


class DownloadClient:
    """loader.to / p.savenow.to audio download client (injectable transport)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = WEBDL_BASE_URL,
        timeout: float = WEBDL_TIMEOUT_SECONDS,
        poll_interval: float = WEBDL_POLL_INTERVAL_SECONDS,
        poll_timeout: float = WEBDL_POLL_TIMEOUT_SECONDS,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        log: Logger | None = None,
    ):
        self.api_key = (api_key if api_key is not None else os.environ.get(WEBDL_API_KEY_ENV, "")).strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = float(timeout)
        self.poll_interval = max(0.0, float(poll_interval))
        self.poll_timeout = max(0.0, float(poll_timeout))
        self.transport: Transport = transport or _urllib_request
        self.sleep = sleep
        self.clock = clock
        self.log: Logger = log or (lambda msg: None)
        self.last_result: dict = {}

    def download_url(self, video_id: str, fmt: str = "mp3") -> str:
        if fmt not in WEBDL_FORMATS:
            raise ValueError(f"unsupported format {fmt!r} (use one of {', '.join(WEBDL_FORMATS)})")
        query = urllib.parse.urlencode(
            {
                "format": fmt,
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "apikey": self.api_key,
            }
        )
        return f"{self.base_url}{WEBDL_DOWNLOAD_PATH}?{query}"

    def _get_json(self, url: str, *, op: str) -> dict:
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        try:
            status, response_headers, body = self.transport("GET", url, headers, None, self.timeout)
        except WebdlError:
            raise
        except Exception as exc:  # noqa: BLE001 - any transport failure is a network error
            raise WebdlError("network", f"download API request failed: {exc}") from exc
        status = int(status)
        if not 200 <= status < 300:
            kind = classify_http_status(status)
            raise WebdlError(
                kind,
                f"{op}: {_error_message(body, status)}",
                status=status,
                retry_after=_retry_after_seconds(response_headers),
            )
        try:
            payload = json.loads(body.decode("utf-8", errors="replace"))
        except ValueError as exc:
            raise WebdlError("protocol", f"invalid JSON from download API ({op}): {exc}", status=status) from exc
        if not isinstance(payload, dict):
            raise WebdlError("protocol", f"download API ({op}) response is not an object", status=status)
        if payload.get("success") is False:
            message = str(payload.get("message") or payload.get("error") or payload.get("text") or "success=false")
            raise WebdlError("failed", f"{op}: {message[:300]}", status=status)
        return payload

    def fetch_audio(self, video_id: str, fmt: str = "mp3") -> dict:
        """Request an audio (mp3) or 360p download and wait for the download URL.

        Polls ``progress_url`` every ``poll_interval`` seconds until the file is
        ready (``download_url`` present / progress 1000) or ``poll_timeout``
        seconds pass.  Returns ``{"download_url", "title", "duration_unknown_ok"}``.
        The API does not report the audio duration, so ``duration_unknown_ok`` is
        always True.
        """
        if not self.api_key:
            raise WebdlError("auth", "VIDEODOWNLOADAPI_KEY is not set")
        payload = self._get_json(self.download_url(video_id, fmt), op="start")
        title = str(payload.get("title") or "")
        download_url = payload.get("download_url")
        progress_url = payload.get("progress_url")
        if not download_url:
            if not progress_url:
                raise WebdlError("protocol", f"download API returned neither download_url nor progress_url for {video_id}")
            progress_url = urllib.parse.urljoin(self.base_url + "/", str(progress_url))
            deadline = self.clock() + self.poll_timeout
            max_attempts = int(self.poll_timeout / self.poll_interval) + 1 if self.poll_interval > 0 else 1
            attempts = 0
            last_progress: Any = None
            while True:
                if attempts >= max_attempts or self.clock() >= deadline:
                    raise WebdlError(
                        "timeout",
                        f"download not ready for {video_id} after {attempts} polls "
                        f"({self.poll_timeout:.0f}s, last progress: {last_progress})",
                    )
                self.sleep(self.poll_interval)
                attempts += 1
                status = self._get_json(progress_url, op="progress")
                last_progress = status.get("progress")
                if status.get("title"):
                    title = str(status.get("title"))
                download_url = status.get("download_url") or download_url
                if download_url:
                    break
                try:
                    if status.get("progress") is not None and float(status.get("progress")) >= 1000:
                        raise WebdlError("protocol", f"progress reached 1000 without download_url for {video_id}")
                except (TypeError, ValueError):
                    pass
        return {
            "download_url": str(download_url),
            "title": title,
            "duration_unknown_ok": True,
        }

    def fetch_audio_file(self, video_id: str, dest: str | Path, fmt: str = "mp3") -> Path:
        """Download the audio into a temp file in ``dest`` (a directory or a file path)."""
        result = self.fetch_audio(video_id, fmt)
        self.last_result = result
        dest_path = Path(dest)
        directory = dest_path if dest_path.is_dir() or not dest_path.suffix else dest_path.parent
        directory.mkdir(parents=True, exist_ok=True)
        headers = {"Accept": "*/*", "User-Agent": USER_AGENT}
        try:
            status, _headers, body = self.transport("GET", result["download_url"], headers, None, self.timeout)
        except WebdlError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise WebdlError("network", f"audio download failed: {exc}") from exc
        status = int(status)
        if not 200 <= status < 300:
            raise WebdlError(
                classify_http_status(status),
                f"audio download failed: {_error_message(body, status)}",
                status=status,
            )
        if not body:
            raise WebdlError("protocol", f"audio download returned an empty body for {video_id}")
        suffix = ".mp3" if fmt == "mp3" else ".mp4"
        fd, tmp_name = tempfile.mkstemp(prefix=f"{video_id}-", suffix=suffix, dir=str(directory))
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(body)
        except BaseException:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
        return Path(tmp_name)


# Backwards-friendly alias.
WebdlClient = DownloadClient


# --------------------------------------------------------------------------- request ledger


def usage_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / WEBDL_USAGE_FILENAME


def month_key(moment: datetime | None = None) -> str:
    """Ledger bucket: UTC calendar month."""
    return (moment or utcnow()).strftime("%Y-%m")


def _empty_counts() -> dict:
    return {"requests": 0, "successes": 0, "errors": 0, "transcripts": 0, "invocations": 0}


def load_usage(data_dir: str | Path) -> dict:
    path = usage_path(data_dir)
    usage: dict = {
        "schema": (
            "loader.to / p.savenow.to download ledger: one request per video; free key has 25 requests "
            "on the account, then pay-as-you-go. calls[] records timestamp, video_id, format, title, success. "
            "Buckets are UTC calendar months."
        ),
        "updated_at": None,
        "monthly_cap": WEBDL_DEFAULT_MONTHLY_CAP,
        "months": {},
        "totals": _empty_counts(),
        "last_run": None,
    }
    if not path.exists():
        return usage
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return usage
    if not isinstance(raw, dict):
        return usage
    usage["months"] = raw.get("months") if isinstance(raw.get("months"), dict) else {}
    if isinstance(raw.get("monthly_cap"), int):
        usage["monthly_cap"] = raw["monthly_cap"]
    usage["updated_at"] = raw.get("updated_at")
    usage["last_run"] = raw.get("last_run")
    totals = raw.get("totals")
    if isinstance(totals, dict):
        usage["totals"] = {key: int(totals.get(key) or 0) for key in _empty_counts()}
    return usage


def save_usage(data_dir: str | Path, usage: dict) -> Path:
    path = usage_path(data_dir)
    usage["updated_at"] = utcnow_iso()
    atomic_write_json(path, usage)
    return path


class WebdlBudget:
    """Per-run and monthly request guard backed by the download ledger.

    Hard stops:
    - ``max_requests`` (run cap, ``--webdl-max-requests``; 0 disables the source)
    - ``monthly_cap`` (``--webdl-monthly-cap``, default 25) against the ledger
    """

    def __init__(
        self,
        data_dir: str | Path,
        *,
        max_requests: int,
        monthly_cap: int = WEBDL_DEFAULT_MONTHLY_CAP,
        now: datetime | None = None,
        log: Logger | None = None,
    ):
        self.data_dir = Path(data_dir)
        self.max_requests = max(0, int(max_requests))
        self.monthly_cap = max(0, int(monthly_cap))
        self.month = month_key(now)
        self.started_at = utcnow_iso()
        self.usage = load_usage(self.data_dir)
        self.month_counts = self._ensure_month()
        self.run_requests = 0
        self.run_successes = 0
        self.run_errors = 0
        self.run_transcripts = 0
        self.stop_reason = ""
        self.log: Logger = log or (lambda msg: None)

    def _ensure_month(self) -> dict:
        months = self.usage.setdefault("months", {})
        counts = months.get(self.month)
        if not isinstance(counts, dict):
            counts = {**_empty_counts(), "calls": [], "last_run_at": None}
            months[self.month] = counts
        for key in _empty_counts():
            counts[key] = int(counts.get(key) or 0)
        if not isinstance(counts.get("calls"), list):
            counts["calls"] = []
        counts.setdefault("last_run_at", None)
        return counts

    @property
    def month_spent(self) -> int:
        return int(self.month_counts.get("requests") or 0)

    @property
    def month_remaining(self) -> int:
        return max(0, self.monthly_cap - self.month_spent)

    @property
    def run_remaining(self) -> int:
        return max(0, min(self.max_requests - self.run_requests, self.month_remaining))

    def check(self) -> str | None:
        if self.max_requests <= 0:
            return "max_requests_zero"
        if self.month_remaining <= 0:
            return "monthly_cap"
        if self.run_requests >= self.max_requests:
            return "run_cap"
        return None

    def can_request(self) -> bool:
        return self.check() is None

    def record_call(
        self,
        video_id: str,
        fmt: str,
        title: str | None,
        success: bool,
        *,
        error: str | None = None,
        timestamp: str | None = None,
    ) -> None:
        """Record one download API call in the month ledger and save it."""
        moment = timestamp or utcnow_iso()
        self.run_requests += 1
        self.month_counts["requests"] = self.month_spent + 1
        call = {
            "timestamp": moment,
            "video_id": video_id,
            "format": fmt,
            "title": title or "",
            "success": bool(success),
        }
        if error:
            call["error"] = str(error)[:200]
        self.month_counts.setdefault("calls", []).append(call)
        if success:
            self.run_successes += 1
            self.month_counts["successes"] = int(self.month_counts.get("successes") or 0) + 1
        else:
            self.run_errors += 1
            self.month_counts["errors"] = int(self.month_counts.get("errors") or 0) + 1
        self.save()

    def record_transcript(self) -> None:
        self.run_transcripts += 1
        self.month_counts["transcripts"] = int(self.month_counts.get("transcripts") or 0) + 1
        self.save()

    def save(self) -> Path:
        self.usage["monthly_cap"] = self.monthly_cap
        return save_usage(self.data_dir, self.usage)

    def summary(self) -> dict:
        return {
            "enabled": self.max_requests > 0,
            "month": self.month,
            "max_requests": self.max_requests,
            "monthly_cap": self.monthly_cap,
            "requests": self.run_requests,
            "successes": self.run_successes,
            "errors": self.run_errors,
            "transcripts": self.run_transcripts,
            "requests_this_month": self.month_spent,
            "monthly_remaining": self.month_remaining,
            "run_remaining": self.run_remaining,
            "stop_reason": self.stop_reason,
        }

    def finish(self) -> dict:
        """Close the run: update month/totals/last_run in the ledger and return the summary."""
        finished_at = utcnow_iso()
        self.month_counts["invocations"] = int(self.month_counts.get("invocations") or 0) + 1
        self.month_counts["last_run_at"] = finished_at
        totals = _empty_counts()
        for counts in (self.usage.get("months") or {}).values():
            if not isinstance(counts, dict):
                continue
            for key in totals:
                totals[key] += int(counts.get(key) or 0)
        self.usage["totals"] = totals
        info = self.summary()
        info["started_at"] = self.started_at
        info["finished_at"] = finished_at
        self.usage["last_run"] = info
        self.save()
        return info


# --------------------------------------------------------------------------- free proxy pool
#
# yt-dlp through free HTTP proxies: no key, no cost.  Free proxies are slow and
# unreliable and some break TLS, so each proxy is probed first (short GET on the
# watch page, 7 s timeout, 30 in parallel), then tried one by one for the audio
# download, and every downloaded file is verified (size > 100 KB, ftyp magic,
# duration roughly matches the catalog duration).  A proxy that fails is
# dropped and the next one is tried.
#
# SECURITY: a proxy can read and change all traffic through it.  Use free
# proxies only for public video fetches; never send logins, API keys or payment
# data through them.

import shutil
import ssl
import subprocess
from concurrent.futures import ThreadPoolExecutor

from .constants import (
    PROXY_AUDIO_MAX_AGE_SECONDS,
    PROXY_DURATION_MARGIN_RATIO,
    PROXY_DURATION_MARGIN_SECONDS,
    PROXY_LIST_URL,
    PROXY_SOURCES,
    PROXY_MAX_TRIES_DEFAULT,
    PROXY_MIN_AUDIO_BYTES,
    PROXY_POOL_FILENAME,
    PROXY_POOL_SIZE_DEFAULT,
    PROXY_PROBE_TIMEOUT_SECONDS,
    PROXY_PROBE_URL,
    PROXY_PROBE_WORKERS,
    PROXY_YTDLP_TIMEOUT_SECONDS,
    YOUTUBE_WATCH_URL,
)


def proxy_pool_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / PROXY_POOL_FILENAME


def parse_proxy_list(text: str, default_scheme: str = "http") -> list[str]:
    """Parse a proxy list (`protocol://ip:port` or bare `ip:port`); keep valid unique entries.

    Bare lines (monosans http.txt / socks5.txt) get ``default_scheme`` from the source.
    """
    proxies: list[str] = []
    seen: set[str] = set()
    for raw in str(text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "://" not in line:
            if not default_scheme:
                continue
            line = f"{default_scheme}://{line}"
        parsed = urllib.parse.urlsplit(line)
        if parsed.scheme not in ("http", "https", "socks4", "socks5"):
            continue
        if not parsed.hostname:
            continue
        try:
            port = parsed.port
        except ValueError:
            continue
        if not port or not (0 < port < 65536):
            continue
        normalized = f"{parsed.scheme}://{parsed.hostname}:{port}"
        if normalized not in seen:
            seen.add(normalized)
            proxies.append(normalized)
    return proxies


def fetch_proxy_list(url: str = PROXY_LIST_URL, *, default_scheme: str = "http", timeout: float = 20.0) -> list[str]:
    """Download one free proxy list (plain text, one proxy per line) and parse it."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/plain"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise WebdlError("network", f"proxy list fetch failed: {exc}") from exc
    return parse_proxy_list(text, default_scheme=default_scheme)


def _default_proxy_http_status(url: str, proxy: str, timeout: float) -> int:
    """HTTP status of ``url`` through ``proxy``; curl handles http and socks5 proxies."""
    curl = shutil.which("curl")
    if curl:
        proxy_arg = "socks5h://" + proxy[len("socks5://") :] if proxy.startswith("socks5://") else proxy
        proc = subprocess.run(
            [
                curl,
                "--silent",
                "--show-error",
                "--output",
                "/dev/null",
                "--write-out",
                "%{http_code}",
                "--proxy",
                proxy_arg,
                "--max-time",
                str(timeout),
                "--user-agent",
                USER_AGENT,
                url,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout + 5,
            check=False,
        )
        code = (proc.stdout or "").strip()
        return int(code) if proc.returncode == 0 and code.isdigit() else 0
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": proxy, "https": proxy}),
    )
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with opener.open(request, timeout=timeout) as response:
        return int(response.status)


def probe_proxy(
    proxy: str,
    video_id: str,
    *,
    timeout: float = PROXY_PROBE_TIMEOUT_SECONDS,
    request_fn: Callable[[str, str, float], int] | None = None,
) -> bool:
    """True when the proxy answers HTTP 200 for the YouTube watch page.

    Any network or TLS error (for example a self-signed certificate from a
    broken proxy) counts as a failed probe and the proxy is dropped.
    """
    fn = request_fn or _default_proxy_http_status
    url = PROXY_PROBE_URL.format(video_id=video_id)
    try:
        return int(fn(url, proxy, timeout)) == 200
    except (ssl.SSLError, OSError, urllib.error.URLError, TimeoutError, ValueError):
        return False
    except Exception:  # noqa: BLE001 - a broken proxy must never crash the run
        return False


def probe_proxies(
    proxies: list[str],
    video_id: str,
    *,
    timeout: float = PROXY_PROBE_TIMEOUT_SECONDS,
    workers: int = PROXY_PROBE_WORKERS,
    probe_fn: Callable[[str, str], bool] | None = None,
) -> list[str]:
    """Probe proxies in parallel (default 30 workers); return the working ones in input order."""
    if not proxies:
        return []
    fn = probe_fn or (lambda proxy, vid: probe_proxy(proxy, vid, timeout=timeout))
    ok: list[str] = []
    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as pool:
        results = list(pool.map(lambda proxy: _safe_probe(fn, proxy, video_id), proxies))
    for proxy, good in zip(proxies, results):
        if good:
            ok.append(proxy)
    return ok


def _safe_probe(fn: Callable[[str, str], bool], proxy: str, video_id: str) -> bool:
    try:
        return bool(fn(proxy, video_id))
    except Exception:  # noqa: BLE001
        return False


def resolve_ffprobe() -> str | None:
    ffmpeg_bin = os.environ.get("FFMPEG_BIN")
    if ffmpeg_bin:
        candidate = Path(ffmpeg_bin).with_name("ffprobe")
        if candidate.exists():
            return str(candidate)
    return shutil.which("ffprobe")


def media_duration_seconds(path: str | Path) -> float | None:
    """Read the media duration with ffprobe (None when unavailable)."""
    ffprobe = resolve_ffprobe()
    if not ffprobe:
        return None
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    try:
        value = float((proc.stdout or "").strip().splitlines()[0])
    except (ValueError, IndexError):
        return None
    return value if value > 0 else None


def verify_audio_file(
    path: str | Path,
    *,
    expected_duration: float | None = None,
    min_bytes: int = PROXY_MIN_AUDIO_BYTES,
    duration_probe: Callable[[str | Path], float | None] | None = None,
) -> tuple[bool, str]:
    """Check a downloaded audio file: exists, > 100 KB, ftyp magic, duration roughly matches."""
    file_path = Path(path)
    if not file_path.is_file():
        return False, "missing file"
    size = file_path.stat().st_size
    if size <= int(min_bytes):
        return False, f"file too small ({size} bytes <= {int(min_bytes)})"
    with file_path.open("rb") as fh:
        head = fh.read(16)
    if b"ftyp" not in head:
        return False, "missing ftyp header"
    if expected_duration:
        probe = duration_probe or media_duration_seconds
        try:
            actual = probe(file_path)
        except Exception:  # noqa: BLE001
            actual = None
        if actual is not None:
            margin = max(PROXY_DURATION_MARGIN_SECONDS, float(expected_duration) * PROXY_DURATION_MARGIN_RATIO)
            if abs(float(actual) - float(expected_duration)) > margin:
                return False, f"duration mismatch ({actual:.0f}s vs catalog {float(expected_duration):.0f}s)"
    return True, "ok"


def _ytdlp_command() -> list[str]:
    from .ytdlp import resolve_ytdlp_command

    return resolve_ytdlp_command()


def _run_ytdlp_proxy(
    proxy: str,
    video_id: str,
    workdir: str | Path,
    *,
    command: list[str] | None = None,
    timeout: float = PROXY_YTDLP_TIMEOUT_SECONDS,
) -> Path:
    """Run yt-dlp through one proxy; return the audio file path (raises WebdlError on failure)."""
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    cmd = [
        *(command or _ytdlp_command()),
        "--ignore-config",
        "--no-warnings",
        "--no-progress",
        "--no-playlist",
        "--socket-timeout",
        "30",
        "--extractor-retries",
        "0",
        "--retries",
        "3",
        "--fragment-retries",
        "2",
        "--proxy",
        proxy,
        "--js-runtimes",
        "node",
        "-f",
        "bestaudio[ext=m4a]/bestaudio",
        "-o",
        str(wd / "%(id)s.%(ext)s"),
        YOUTUBE_WATCH_URL.format(video_id=video_id),
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise WebdlError("timeout", f"yt-dlp through proxy timed out after {timeout:.0f}s") from exc
    except OSError as exc:
        raise WebdlError("client", f"yt-dlp failed to start: {exc}") from exc
    files = [
        p
        for p in sorted(wd.glob(f"{video_id}*"))
        if p.is_file() and p.suffix not in (".part", ".ytdl", ".vtt", ".json")
    ]
    if proc.returncode != 0 or not files:
        text = "\n".join(part for part in (proc.stderr, proc.stdout) if part).strip()
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        message = lines[-1] if lines else f"yt-dlp exit {proc.returncode}"
        raise WebdlError("failed", message[:300])
    return files[0]


class ProxyPool:
    """Probe, cache and use free HTTP proxies for yt-dlp audio downloads."""

    def __init__(
        self,
        data_dir: str | Path,
        *,
        max_tries: int = PROXY_MAX_TRIES_DEFAULT,
        pool_size: int = PROXY_POOL_SIZE_DEFAULT,
        probe_timeout: float = PROXY_PROBE_TIMEOUT_SECONDS,
        probe_workers: int = PROXY_PROBE_WORKERS,
        max_age_seconds: float = PROXY_AUDIO_MAX_AGE_SECONDS,
        list_url: str | None = None,
        sources: tuple[tuple[str, str, str], ...] | None = None,
        list_fetcher: Callable[[str], list[str]] | None = None,
        probe_fn: Callable[[str, str], bool] | None = None,
        attempt_fn: Callable[[str, str, Path], Path] | None = None,
        duration_probe: Callable[[str | Path], float | None] | None = None,
        now: Callable[[], datetime] | None = None,
        log: Logger | None = None,
    ):
        self.data_dir = Path(data_dir)
        self.max_tries = max(0, int(max_tries))
        # pool_size is both the probe budget per source (first N entries) and the cap on
        # working proxies kept from one round.
        self.pool_size = max(1, int(pool_size))
        self.probe_timeout = float(probe_timeout)
        self.probe_workers = max(1, int(probe_workers))
        self.max_age_seconds = float(max_age_seconds)
        if sources is not None:
            self.sources = tuple(sources)
        elif list_url is not None:
            self.sources = (("custom", list_url, "http"),)
        elif list_fetcher is not None:
            # A custom fetcher without explicit sources keeps the old single-source behaviour.
            self.sources = ((PROXY_SOURCES[0][0], PROXY_SOURCES[0][1], PROXY_SOURCES[0][2]),)
        else:
            self.sources = tuple(PROXY_SOURCES)
        self.list_url = self.sources[0][1] if self.sources else PROXY_LIST_URL
        self.list_fetcher = list_fetcher or fetch_proxy_list
        self.probe_fn = probe_fn or (lambda proxy, vid: probe_proxy(proxy, vid, timeout=self.probe_timeout))
        self.attempt_fn = attempt_fn or _run_ytdlp_proxy
        self.duration_probe = duration_probe
        self.now = now or utcnow
        self.log: Logger = log or (lambda msg: None)
        self.tried = 0
        self.downloads = 0
        self.failures = 0
        self.exhausted = False
        self._cache: dict = self._load_cache()

    # ------------------------------------------------------------ cache
    def _stamp(self) -> str:
        return to_utc_iso(self.now()) or utcnow_iso()

    def _load_cache(self) -> dict:
        path = proxy_pool_path(self.data_dir)
        cache: dict = {"schema": "Free proxy pool cache: last_ok (UTC ISO) decides freshness (1 hour).", "updated_at": None, "proxies": {}}
        if not path.exists():
            return cache
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cache
        if isinstance(raw, dict) and isinstance(raw.get("proxies"), dict):
            cache["proxies"] = raw["proxies"]
            cache["updated_at"] = raw.get("updated_at")
        return cache

    def save_cache(self) -> Path:
        path = proxy_pool_path(self.data_dir)
        self._cache["updated_at"] = utcnow_iso()
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(path, self._cache)
        return path

    def _is_fresh(self, entry: dict) -> bool:
        return self._within_max_age(entry.get("last_ok"))

    def _within_max_age(self, stamp: object) -> bool:
        if not stamp:
            return False
        try:
            moment = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        except ValueError:
            return False
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=self.now().tzinfo)
        age = (self.now() - moment).total_seconds()
        return 0 <= age <= self.max_age_seconds

    def fresh_proxies(self) -> list[str]:
        """Cached proxies whose last_ok is within the last hour (up to pool_size).

        Proxies that already completed a verified audio download come first.
        """
        entries = self._cache.get("proxies") or {}
        fresh = [
            proxy
            for proxy, entry in entries.items()
            if isinstance(entry, dict) and self._is_fresh(entry)
        ]
        fresh.sort(key=lambda proxy: 0 if self._within_max_age(entries[proxy].get("last_download")) else 1)
        return fresh[: self.pool_size]

    def mark_ok(self, proxy: str) -> None:
        stamp = self._stamp()
        entries = self._cache.setdefault("proxies", {})
        entry = entries.get(proxy) if isinstance(entries.get(proxy), dict) else {}
        entry.update({"last_ok": stamp, "last_checked": stamp, "last_download": stamp, "failures": 0})
        entries[proxy] = entry
        self.save_cache()

    def mark_failed(self, proxy: str, reason: str = "") -> None:
        stamp = self._stamp()
        entries = self._cache.setdefault("proxies", {})
        entry = entries.get(proxy) if isinstance(entries.get(proxy), dict) else {}
        entry["last_ok"] = None
        entry["last_checked"] = stamp
        entry["last_failed"] = stamp
        entry["failures"] = int(entry.get("failures") or 0) + 1
        if reason:
            entry["last_error"] = str(reason)[:200]
        entries[proxy] = entry
        self.save_cache()

    # ------------------------------------------------------------ probing
    def probe_list(self, video_id: str, *, refresh: bool = False) -> list[str]:
        """Fetch each source in order, probe only its first N entries, cache the winners.

        Sources: monosans http, monosans socks5, proxifly http, proxyscrape http.  Each list is
        already sorted fastest first, so only the first ``pool_size`` (default 120) entries of
        each source are probed.  Up to ``pool_size`` working proxies are kept for this round.
        """
        if self.exhausted and not refresh:
            return []
        stamp = self._stamp()
        entries = self._cache.setdefault("proxies", {})
        kept: list[str] = []
        seen: set[str] = set()
        probed_total = 0
        for name, url, scheme in self.sources:
            if len(kept) >= self.pool_size:
                break
            try:
                listed = self.list_fetcher(url)
            except WebdlError as exc:
                self.log(f"[proxy] {name} list fetch failed: {exc.message[:160]}")
                continue
            except Exception as exc:  # noqa: BLE001
                self.log(f"[proxy] {name} list fetch failed: {exc}")
                continue
            candidates: list[str] = []
            for raw in listed or []:
                item = str(raw).strip()
                if not item:
                    continue
                if "://" not in item:
                    item = f"{scheme}://{item}"
                if item in seen or item in candidates:
                    continue
                candidates.append(item)
            candidates = candidates[: self.pool_size]
            if not candidates:
                continue
            seen.update(candidates)
            probed_total += len(candidates)
            self.log(
                f"[proxy] {name}: probing {len(candidates)} proxies "
                f"(first {self.pool_size}, timeout {self.probe_timeout:.0f}s)"
            )
            working = probe_proxies(
                candidates,
                video_id,
                timeout=self.probe_timeout,
                workers=self.probe_workers,
                probe_fn=self.probe_fn,
            )
            for proxy in candidates:
                entry = entries.get(proxy) if isinstance(entries.get(proxy), dict) else {}
                # A proxy that failed a download stays benched for an hour ("not worked").
                benched = self._within_max_age(entry.get("last_failed"))
                entry["last_checked"] = stamp
                entry["source"] = name
                if proxy in working and not benched:
                    entry["last_ok"] = stamp
                    entry["failures"] = 0
                else:
                    entry["last_ok"] = None
                    if proxy not in working:
                        entry["failures"] = int(entry.get("failures") or 0) + 1
                entries[proxy] = entry
            self.save_cache()
            good = [
                proxy
                for proxy in working
                if not self._within_max_age((entries.get(proxy) or {}).get("last_failed"))
            ]
            self.log(f"[proxy] {name}: {len(working)} of {len(candidates)} proxies reached YouTube")
            for proxy in good:
                if proxy not in kept:
                    kept.append(proxy)
                if len(kept) >= self.pool_size:
                    break
        kept = kept[: self.pool_size]
        self.log(f"[proxy] {len(kept)} working of {probed_total} probed across {len(self.sources)} sources")
        if not kept:
            self.exhausted = True
            self.log("[proxy] no working proxies from any source; proxy source stopped for this run")
        return kept

    def candidates(self, video_id: str, *, refresh: bool = False) -> list[str]:
        """Fresh cached proxies first; when none are fresh, fetch and probe a new list."""
        if not refresh:
            fresh = self.fresh_proxies()
            if fresh:
                return fresh
        return self.probe_list(video_id, refresh=refresh)

    # ------------------------------------------------------------ download
    def download_audio(
        self,
        video_id: str,
        dest: str | Path,
        *,
        expected_duration: float | None = None,
        max_tries: int | None = None,
    ) -> Path | None:
        """Try up to max_tries proxies one by one; return a verified audio file or None."""
        if self.max_tries <= 0:
            return None
        tries = max(1, min(self.max_tries if max_tries is None else int(max_tries), self.pool_size))
        candidates = self.candidates(video_id)
        if not candidates:
            return None
        directory = Path(dest)
        directory.mkdir(parents=True, exist_ok=True)
        attempted = 0
        for proxy in candidates:
            if attempted >= tries:
                break
            attempted += 1
            self.tried += 1
            workdir = Path(tempfile.mkdtemp(prefix="yt-proxy-", dir=str(directory)))
            try:
                path = self.attempt_fn(proxy, video_id, workdir)
                ok, reason = verify_audio_file(
                    path,
                    expected_duration=expected_duration,
                    duration_probe=self.duration_probe,
                )
                if not ok:
                    self.mark_failed(proxy, reason)
                    self.failures += 1
                    self.log(f"[proxy] {proxy} download rejected: {reason}")
                    continue
                self.mark_ok(proxy)
                self.downloads += 1
                self.log(f"[proxy] ok {video_id} via {proxy} ({Path(path).stat().st_size} bytes)")
                return Path(path)
            except WebdlError as exc:
                self.mark_failed(proxy, exc.message)
                self.failures += 1
                self.log(f"[proxy:{exc.kind}] {proxy} failed for {video_id}: {exc.message[:160]}")
            except Exception as exc:  # noqa: BLE001
                self.mark_failed(proxy, str(exc))
                self.failures += 1
                self.log(f"[proxy] {proxy} failed for {video_id}: {exc}")
            finally:
                if attempted < tries:
                    # Clean failed attempts; a successful return keeps its temp file until whisper ends.
                    pass
        self.log(f"[proxy] no working proxy after {attempted} tries for {video_id}")
        return None

    def summary(self) -> dict:
        return {
            "enabled": self.max_tries > 0,
            "max_tries": self.max_tries,
            "pool_size": self.pool_size,
            "probed_working": len(self.fresh_proxies()),
            "tried": self.tried,
            "downloads": self.downloads,
            "failures": self.failures,
            "exhausted": self.exhausted,
        }
