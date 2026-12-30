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


# --------------------------------------------------------------------------- proxy pool re-exports
# The free proxy pool now lives in src/youtube/proxy_pool.py (health records, 200-entry
# cap, scheduled re-check).  Re-export the old names here for compatibility.

from .proxy_pool import (  # noqa: E402,F401
    PROXY_MIN_AUDIO_BYTES,
    PROXY_PROBE_WORKERS,
    PROXY_SOURCES,
    PROXY_SOURCE_LICENSES,
    ProxyPool,
    ProxyPoolError,
    fetch_proxy_list,
    media_duration_seconds,
    parse_proxy_list,
    probe_proxies,
    probe_proxy,
    proxy_pool_path,
    resolve_ffprobe,
    verify_audio_file,
)
