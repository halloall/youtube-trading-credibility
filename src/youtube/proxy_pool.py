"""Free HTTP proxy pool with per-proxy health records for yt-dlp audio downloads.

The whisper drain uses a saved pool instead of searching for proxies on every
run.  Source lists come from GitHub repos that re-test their own lists hourly
(monosans http/socks5, proxifly http, proxyscrape http last).  Every proxy has
a small health record in ``data/youtube/proxy_pool.json``:

- ``last_ok``: last successful watch-page probe or verified audio download (UTC ISO)
- ``last_checked``: last probe check (UTC ISO)
- ``last_download``: last verified audio download (UTC ISO)
- ``last_failed``: last failed probe or download (UTC ISO)
- ``successes``: successful probes + verified downloads
- ``downloads``: verified audio downloads
- ``failures``: failed probes + failed downloads
- ``consecutive_failures``: failures since the last success (dead after 3)
- ``source``: list name the proxy came from
- ``last_error``: short last error text

The pool is capped at 200 entries.  Dead or stale proxies are dropped and the
best entries (fresh, recently downloaded, most successes, fewest failures) are
kept.  A pool entry is usable when ``last_ok`` is fresh (default 1 hour), it
was not benched after a failed download (1 hour), and its last probe did not
fail.  Usable entries are ranked by the most recent audio success first, then
by audio download count and score.  Every health record also stores
``last_good`` and the bounded ``failures_by_reason`` counters (proxy_dead,
slow_download, bot_blocked, http_403, audio_unavailable).  When no entry is
fresh (the 4-hour schedule, or any later run), the pool is re-probed from the
lists and saved again.

SECURITY: a free proxy can read and change all traffic through it.  Use free
proxies only for public video fetches; never send logins, API keys or payment
data through them.  Probes and list fetches use an honest bot user-agent.
"""

from __future__ import annotations

import inspect
import json
import os
import shutil
import ssl
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .constants import (
    PROXY_ATTEMPTS_PER_PROXY_DEFAULT,
    PROXY_AUDIO_CHECK_TIMEOUT_SECONDS,
    PROXY_AUDIO_MAX_AGE_SECONDS,
    PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
    PROXY_AUDIO_TEST_VIDEO_ID,
    PROXY_AUDIO_TEST_WORKERS,
    PROXY_BENCH_SECONDS,
    PROXY_DROP_CONSECUTIVE_FAILURES,
    PROXY_DURATION_MARGIN_RATIO,
    PROXY_DURATION_MARGIN_SECONDS,
    PROXY_ENTRY_MAX_AGE_SECONDS,
    PROXY_LIST_URL,
    PROXY_MAX_TRIES_DEFAULT,
    PROXY_MIN_AUDIO_BYTES,
    PROXY_POOL_FILENAME,
    PROXY_POOL_MAX_ENTRIES,
    PROXY_POOL_RECHECK_SECONDS,
    PROXY_POOL_SIZE_DEFAULT,
    PROXY_PROBE_TIMEOUT_SECONDS,
    PROXY_PROBE_URL,
    PROXY_PROBE_VIDEO_ID,
    PROXY_PROBE_WORKERS,
    MIHOMO_PROXY_ENV,
    PROXY_SOURCES,
    PROXY_SOURCE_LICENSES,
    PROXY_USER_AGENT,
    PROXY_YTDLP_TIMEOUT_SECONDS,
    YOUTUBE_WATCH_URL,
)
from .util import atomic_write_json, parse_utc, to_utc_iso, utcnow, utcnow_iso

Logger = Callable[[str], None]

POOL_SCHEMA = (
    "Scored free proxy pool: health per proxy (last_ok, last_good, last_checked, last_download, "
    "last_failed, successes, downloads, failures, failures_by_reason, consecutive_failures, source, "
    "score, last_reason, audio_ok, audio_checked, audio_test_seconds, audio_test_bytes, audio_error), "
    "sorted by score descending. At most 200 entries; refresh at least every 4 hours. With "
    "verify_audio the saved pool keeps only proxies that delivered a real yt-dlp audio file."
)

HEALTH_FAILURE_REASONS = (
    "proxy_dead",
    "slow_download",
    "bot_blocked",
    "http_403",
    "audio_unavailable",
)
HEALTH_EXTRA_REASONS = (
    "rate_limited",
    "video_unavailable",
    "age_restricted",
    "members_only",
    "other",
)
HEALTH_KNOWN_REASONS = HEALTH_FAILURE_REASONS + HEALTH_EXTRA_REASONS

# Audio download errors that are about the video, not the proxy.  A proxy that got
# one of these answers worked; the drain stops instead of burning more proxies.
VIDEO_LEVEL_REASONS = ("members_only", "age_restricted", "video_unavailable", "no_audio_stream")
TERMINAL_VIDEO_REASONS = ("members_only", "age_restricted")


def classify_error_reason(message: str) -> str:
    """Map a yt-dlp/proxy error message to a short failure reason.

    Reasons used by the pool, check script and drain logs: ``proxy_dead``,
    ``bot_blocked``, ``http_403``, ``age_restricted``, ``no_audio_stream``,
    ``members_only``, ``video_unavailable``, ``rate_limited``, ``slow_download``,
    ``other``.
    """
    low = str(message or "").strip().lower()
    if low in HEALTH_FAILURE_REASONS:
        return low
    if any(
        token in low
        for token in (
            "unable to connect to proxy",
            "proxyerror",
            "proxy error",
            "connection refused",
            "failed to establish a new connection",
            "newconnectionerror",
            "connecttimeouterror",
            "temporary failure in name resolution",
            "name or service not known",
            "could not resolve proxy",
            "connection reset",
            "connection aborted",
            "remote end closed",
            "remote disconnected",
        )
    ):
        return "proxy_dead"
    if any(
        token in low
        for token in (
            "sign in to confirm you're not a bot",
            "sign in to confirm you’re not a bot",
            "confirm you're not a bot",
            "confirm you’re not a bot",
            "not a bot",
            "login_required",
            "use --cookies",
        )
    ):
        return "bot_blocked"
    if any(token in low for token in ("confirm your age", "age-restricted", "age restricted", "age_restricted")):
        return "age_restricted"
    if any(token in low for token in ("join this channel", "members-only", "members only", "member-only")):
        return "members_only"
    if any(
        token in low
        for token in (
            "requested format is not available",
            "no video formats found",
            "no audio stream",
            "no audio formats",
            "does not have any audio",
            "no audio found",
        )
    ):
        return "no_audio_stream"
    if any(
        token in low
        for token in (
            "audio_unavailable",
            "audio unavailable",
            "no audio after all",
            "no audio after",
        )
    ):
        return "audio_unavailable"
    if any(token in low for token in ("http error 403", "403: forbidden", "403 forbidden", "status code 403")):
        return "http_403"
    if any(token in low for token in ("http error 429", "too many requests", "rate limit", "rate-limit")):
        return "rate_limited"
    if any(
        token in low
        for token in (
            "video unavailable",
            "this video is unavailable",
            "this video is not available",
            "private video",
            "premieres in",
            "upcoming",
            "removed by the uploader",
            "has been terminated",
            "live event will begin",
            "sign in if you've been granted access",
        )
    ):
        return "video_unavailable"
    if any(
        token in low
        for token in (
            "timed out after",
            "timed out",
            "timeout",
            "read timed out",
            "incomplete read",
            "read error",
        )
    ):
        return "slow_download"
    return "other"


def _empty_failure_reasons() -> dict[str, int]:
    return {reason: 0 for reason in HEALTH_FAILURE_REASONS}


def _normalize_failure_reasons(raw: object) -> dict[str, int]:
    counts = _empty_failure_reasons()
    if isinstance(raw, dict):
        for key in HEALTH_KNOWN_REASONS:
            try:
                value = max(0, int(raw.get(key) or 0))
            except (TypeError, ValueError):
                value = 0
            if key in counts:
                counts[key] = value
            elif value:
                counts[key] = value
    return counts


def _health_reason(reason: str) -> str:
    key = classify_error_reason(reason)
    if key in HEALTH_FAILURE_REASONS:
        return key
    if key == "no_audio_stream":
        return "audio_unavailable"
    return key if key in HEALTH_EXTRA_REASONS else "other"


def _bump_failure_reason(entry: dict, reason: str) -> str:
    key = _health_reason(reason)
    counts = _normalize_failure_reasons(entry.get("failures_by_reason"))
    counts[key] = int(counts.get(key) or 0) + 1
    entry["failures_by_reason"] = counts
    return key


def proxy_score(entry: dict, now: datetime) -> float:
    """Deterministic 0-100 score: reliability, proven downloads, speed, recency."""
    moment = _utc(now)
    downloads = int(entry.get("downloads") or 0)
    successes = int(entry.get("successes") or 0)
    failures = int(entry.get("failures") or 0)
    consecutive = int(entry.get("consecutive_failures") or 0)
    reliability = (2.0 * downloads + successes + 1.0) / (2.0 * downloads + successes + failures + 2.0)
    score = 40.0 * reliability
    score += 5.0 * min(downloads, 5)
    seconds = entry.get("audio_test_seconds")
    if seconds is not None:
        try:
            speed = max(0.0, 25.0 - float(seconds)) / 25.0
        except (TypeError, ValueError):
            speed = 0.0
        score += 15.0 * speed
    ok_age = _age_seconds(entry.get("last_ok"), moment)
    if ok_age is not None and 0 <= ok_age <= PROXY_AUDIO_MAX_AGE_SECONDS:
        score += 10.0 * max(0.0, 1.0 - ok_age / PROXY_AUDIO_MAX_AGE_SECONDS)
    download_age = _age_seconds(entry.get("last_download"), moment)
    if download_age is not None and 0 <= download_age <= PROXY_AUDIO_MAX_AGE_SECONDS:
        score += 10.0 * max(0.0, 1.0 - download_age / PROXY_AUDIO_MAX_AGE_SECONDS)
    score -= 8.0 * min(consecutive, 3)
    if entry.get("audio_ok") is False:
        score -= 15.0
    if classify_error_reason(str(entry.get("last_error") or "")) in VIDEO_LEVEL_REASONS:
        score -= 5.0
    return round(max(0.0, min(100.0, score)), 2)


def proxy_pool_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / PROXY_POOL_FILENAME


def _utc(moment: datetime | None) -> datetime:
    if moment is None:
        return utcnow()
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _stamp(moment: datetime) -> str:
    return to_utc_iso(moment) or utcnow_iso()


def _age_seconds(stamp: object, now: datetime) -> float | None:
    if not stamp:
        return None
    moment = parse_utc(str(stamp))
    if moment is None:
        return None
    return (now - moment).total_seconds()


def _normalize_entry(raw: dict | None) -> dict:
    data = raw if isinstance(raw, dict) else {}
    last_ok = data.get("last_ok") or data.get("last_good")
    last_good = data.get("last_good") or last_ok
    last_download = data.get("last_download")
    failures = int(data.get("failures") or 0)
    successes = data.get("successes")
    if successes is None:
        successes = 1 if (last_ok or last_download) else 0
    consecutive = data.get("consecutive_failures")
    if consecutive is None:
        consecutive = 0 if last_ok else failures
    entry: dict[str, Any] = {
        "last_ok": last_ok,
        "last_good": last_good,
        "last_checked": data.get("last_checked"),
        "successes": int(successes or 0),
        "downloads": int(data.get("downloads") or (1 if last_download else 0)),
        "failures": failures,
        "failures_by_reason": _normalize_failure_reasons(data.get("failures_by_reason")),
        "consecutive_failures": int(consecutive or 0),
    }
    for key in (
        "last_download",
        "last_failed",
        "source",
        "last_error",
        "last_reason",
        "audio_checked",
        "audio_error",
    ):
        value = data.get(key)
        if value:
            entry[key] = value
    if data.get("audio_ok") is not None:
        entry["audio_ok"] = bool(data.get("audio_ok"))
    if data.get("audio_test_seconds") is not None:
        entry["audio_test_seconds"] = data.get("audio_test_seconds")
    if data.get("audio_test_bytes") is not None:
        entry["audio_test_bytes"] = int(data.get("audio_test_bytes") or 0)
    if data.get("score") is not None:
        entry["score"] = float(data.get("score") or 0.0)
    return entry


def new_pool() -> dict:
    return {"schema": POOL_SCHEMA, "updated_at": None, "last_refresh": None, "proxies": {}}


def load_pool(data_dir: str | Path) -> dict:
    path = proxy_pool_path(data_dir)
    pool = new_pool()
    if not path.exists():
        return pool
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return pool
    if not isinstance(raw, dict):
        return pool
    proxies = raw.get("proxies")
    if isinstance(proxies, dict):
        pool["proxies"] = {
            str(proxy): _normalize_entry(entry)
            for proxy, entry in proxies.items()
            if isinstance(entry, dict)
        }
    pool["updated_at"] = raw.get("updated_at")
    if isinstance(raw.get("last_refresh"), dict):
        pool["last_refresh"] = raw["last_refresh"]
    if isinstance(raw.get("last_check"), dict):
        pool["last_check"] = raw["last_check"]
    if raw.get("scored_at"):
        pool["scored_at"] = raw["scored_at"]
    if raw.get("audio_verified"):
        pool["audio_verified"] = True
        if raw.get("audio_verified_at"):
            pool["audio_verified_at"] = raw["audio_verified_at"]
    return pool


def is_fresh(entry: dict, now: datetime, *, max_age_seconds: float = PROXY_AUDIO_MAX_AGE_SECONDS) -> bool:
    """True when last_ok is recent and the last probe did not fail after it."""
    age = _age_seconds(entry.get("last_ok"), now)
    if age is None or age > float(max_age_seconds) or age < -300:
        return False
    last_ok = parse_utc(str(entry.get("last_ok")))
    last_checked = parse_utc(str(entry.get("last_checked") or ""))
    if last_ok is not None and last_checked is not None and last_checked > last_ok:
        return False
    return True


def is_benched(entry: dict, now: datetime, *, bench_seconds: float = PROXY_BENCH_SECONDS) -> bool:
    age = _age_seconds(entry.get("last_failed"), now)
    return age is not None and 0 <= age <= float(bench_seconds)


def usable_proxies(
    pool: dict,
    now: datetime,
    *,
    limit: int | None = None,
    max_age_seconds: float = PROXY_AUDIO_MAX_AGE_SECONDS,
) -> list[str]:
    """Fresh, not benched proxies, highest score first."""
    moment = _utc(now)
    entries = pool.get("proxies") or {}
    rows: list[tuple[str, dict]] = []
    for proxy, raw in entries.items():
        entry = _normalize_entry(raw)
        if not is_fresh(entry, moment, max_age_seconds=max_age_seconds):
            continue
        if is_benched(entry, moment):
            continue
        rows.append((str(proxy), entry))

    def rank(item: tuple[str, dict]) -> tuple:
        proxy, entry = item
        download_age = _age_seconds(entry.get("last_download"), moment)
        recent_audio = (
            (0, download_age)
            if download_age is not None and -300 <= download_age <= PROXY_ENTRY_MAX_AGE_SECONDS
            else (1, 1e12)
        )
        return (
            *recent_audio,
            -int(entry.get("downloads") or 0),
            -proxy_score(entry, moment),
            -int(entry.get("successes") or 0),
            int(entry.get("failures") or 0),
            proxy,
        )

    rows.sort(key=rank)
    chosen = [proxy for proxy, _ in rows]
    if limit is not None:
        chosen = chosen[: max(0, int(limit))]
    return chosen


def prune_pool(
    pool: dict,
    now: datetime,
    *,
    max_entries: int = PROXY_POOL_MAX_ENTRIES,
    max_age_seconds: float = PROXY_ENTRY_MAX_AGE_SECONDS,
    drop_failures: int = PROXY_DROP_CONSECUTIVE_FAILURES,
) -> tuple[dict, dict]:
    """Drop dead/stale proxies and cap the pool at max_entries best entries."""
    moment = _utc(now)
    raw_entries = pool.get("proxies") if isinstance(pool.get("proxies"), dict) else {}
    kept: dict[str, dict] = {}
    dropped_dead = 0
    for proxy, raw in raw_entries.items():
        if not isinstance(raw, dict):
            dropped_dead += 1
            continue
        entry = _normalize_entry(raw)
        if int(entry.get("consecutive_failures") or 0) >= int(drop_failures):
            dropped_dead += 1
            continue
        checked_age = _age_seconds(entry.get("last_checked") or entry.get("last_ok"), moment)
        ok_age = _age_seconds(entry.get("last_ok"), moment)
        if (checked_age is None or checked_age > float(max_age_seconds)) and (
            ok_age is None or ok_age > float(max_age_seconds)
        ):
            dropped_dead += 1
            continue
        kept[str(proxy)] = entry

    dropped_over_cap = 0
    if len(kept) > int(max_entries):
        def rank(item: tuple[str, dict]) -> tuple:
            proxy, entry = item
            fresh = 0 if is_fresh(entry, moment) else 1
            download_age = _age_seconds(entry.get("last_download"), moment)
            recent_download = 0 if (download_age is not None and download_age <= PROXY_BENCH_SECONDS) else 1
            ok_age = _age_seconds(entry.get("last_ok"), moment)
            return (
                fresh,
                recent_download,
                -int(entry.get("successes") or 0),
                int(entry.get("failures") or 0),
                -int(entry.get("downloads") or 0),
                ok_age if ok_age is not None else 1e12,
                proxy,
            )

        ordered = sorted(kept.items(), key=rank)
        dropped_over_cap = len(ordered) - int(max_entries)
        kept = dict(ordered[: int(max_entries)])

    pool["proxies"] = kept
    return pool, {"dead": dropped_dead, "over_cap": dropped_over_cap, "kept": len(kept)}


def save_pool(
    data_dir: str | Path,
    pool: dict,
    *,
    now: datetime | None = None,
    max_entries: int = PROXY_POOL_MAX_ENTRIES,
) -> Path:
    """Write the scored pool JSON (compact), sorted by score descending."""
    moment = _utc(now)
    if len(pool.get("proxies") or {}) > int(max_entries):
        prune_pool(pool, moment, max_entries=max_entries)
    pool.setdefault("schema", POOL_SCHEMA)
    pool.setdefault("last_refresh", None)
    scored: list[tuple[str, dict]] = []
    for key, value in (pool.get("proxies") or {}).items():
        entry = _normalize_entry(value)
        entry["score"] = proxy_score(entry, moment)
        scored.append((str(key), entry))
    scored.sort(key=lambda item: (-item[1]["score"], item[0]))
    pool["proxies"] = dict(scored)
    _bound_saved_results(pool, max_entries)
    pool["scored_at"] = _stamp(moment)
    pool["updated_at"] = utcnow_iso()
    path = proxy_pool_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(path, pool, indent=None)
    return path


def _bound_saved_results(pool: dict, max_entries: int) -> None:
    """Keep per-proxy refresh/check result maps within the pool entry cap."""
    limit = max(1, int(max_entries))
    last_refresh = pool.get("last_refresh")
    if isinstance(last_refresh, dict):
        results = last_refresh.get("audio_results")
        if isinstance(results, dict) and len(results) > limit:
            ordered = sorted(
                results.items(),
                key=lambda item: (
                    0 if isinstance(item[1], dict) and item[1].get("ok") else 1,
                    str(item[0]),
                ),
            )
            last_refresh["audio_results"] = dict(ordered[:limit])
            last_refresh["audio_results_total"] = len(results)
            last_refresh["audio_results_truncated"] = len(results) - limit
    last_check = pool.get("last_check")
    if isinstance(last_check, dict):
        checked = last_check.get("results")
        if isinstance(checked, dict) and len(checked) > limit:
            ordered_checked = sorted(
                checked.items(),
                key=lambda item: (
                    0 if isinstance(item[1], dict) and item[1].get("ok") else 1,
                    str(item[0]),
                ),
            )
            last_check["results"] = dict(ordered_checked[:limit])
            last_check["results_total"] = len(checked)
            last_check["results_truncated"] = len(checked) - limit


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
    request = urllib.request.Request(
        url, headers={"User-Agent": PROXY_USER_AGENT, "Accept": "text/plain"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            text = response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProxyPoolError("network", f"proxy list fetch failed: {exc}") from exc
    return parse_proxy_list(text, default_scheme=default_scheme)


class ProxyPoolError(RuntimeError):
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


def _normalize_preferred_proxies(values: object) -> list[str]:
    """Normalize optional local proxy URLs (comma-separated env value or list)."""
    if values is None:
        return []
    raw_values = [values] if isinstance(values, str) else list(values or [])
    proxies: list[str] = []
    for raw in raw_values:
        for part in str(raw or "").split(","):
            item = part.strip()
            if not item:
                continue
            if "://" not in item:
                item = f"http://{item}"
            parsed = urllib.parse.urlsplit(item)
            if parsed.scheme not in ("http", "https", "socks5") or not parsed.hostname:
                continue
            try:
                port = parsed.port
            except ValueError:
                continue
            if not port or not (0 < port < 65536):
                continue
            normalized = f"{parsed.scheme}://{parsed.hostname}:{port}"
            if normalized not in proxies:
                proxies.append(normalized)
    return proxies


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
                PROXY_USER_AGENT,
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
    request = urllib.request.Request(url, headers={"User-Agent": PROXY_USER_AGENT})
    with opener.open(request, timeout=timeout) as response:
        return int(response.status)


def probe_proxy(
    proxy: str,
    video_id: str,
    *,
    timeout: float = PROXY_PROBE_TIMEOUT_SECONDS,
    request_fn: Callable[[str, str, float], int] | None = None,
) -> bool:
    """True when the proxy answers HTTP 200 for the YouTube watch page."""
    fn = request_fn or _default_proxy_http_status
    url = PROXY_PROBE_URL.format(video_id=video_id)
    try:
        return int(fn(url, proxy, timeout)) == 200
    except (ssl.SSLError, OSError, urllib.error.URLError, TimeoutError, ValueError):
        return False
    except Exception:  # noqa: BLE001 - a broken proxy must never crash the run
        return False


def _safe_probe(fn: Callable[[str, str], bool], proxy: str, video_id: str) -> bool:
    try:
        return bool(fn(proxy, video_id))
    except Exception:  # noqa: BLE001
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
    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as pool:
        results = list(pool.map(lambda proxy: _safe_probe(fn, proxy, video_id), proxies))
    return [proxy for proxy, good in zip(proxies, results) if good]


def _candidates_for_source(listed: list[str], scheme: str, *, seen: set[str], probe_limit: int) -> list[str]:
    limit = max(0, int(probe_limit))
    if limit <= 0:
        return []
    candidates: list[str] = []
    picked: set[str] = set()
    for raw in listed or []:
        item = str(raw).strip()
        if not item:
            continue
        if "://" not in item:
            item = f"{scheme}://{item}"
        if item in seen or item in picked:
            continue
        picked.add(item)
        candidates.append(item)
        if len(candidates) >= limit:
            break
    return candidates


def refresh_pool(
    data_dir: str | Path,
    *,
    max_entries: int = PROXY_POOL_MAX_ENTRIES,
    probe_limit: int = PROXY_POOL_SIZE_DEFAULT,
    probe_workers: int = PROXY_PROBE_WORKERS,
    probe_timeout: float = PROXY_PROBE_TIMEOUT_SECONDS,
    video_id: str = PROXY_PROBE_VIDEO_ID,
    sources: tuple[tuple[str, str, str], ...] | None = None,
    list_fetcher: Callable[[str], list[str]] | None = None,
    probe_fn: Callable[[str, str], bool] | None = None,
    now: Callable[[], datetime] | datetime | None = None,
    log: Logger | None = None,
    recheck_existing: bool = True,
    verify_audio: bool = False,
    audio_test_fn: Callable[[str, str], dict] | None = None,
    audio_test_workers: int = PROXY_AUDIO_TEST_WORKERS,
    audio_test_timeout: float = PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
    audio_video_id: str = PROXY_AUDIO_TEST_VIDEO_ID,
) -> dict:
    """Probe the hourly-tested source lists, update health records and save the pool.

    Only the first ``probe_limit`` entries of each source are probed (the lists are
    sorted fastest first).  Existing pool entries not in the lists are re-checked too
    so dead ones can be dropped on the schedule.  With ``verify_audio`` every
    watch-alive proxy gets one real yt-dlp audio try; the result is stored per proxy
    in ``last_refresh.audio_results`` and only audio-delivering proxies stay in the
    saved pool.  Returns refresh statistics.
    """
    logger = log or (lambda msg: None)
    started = time.monotonic()
    moment = _utc(now() if callable(now) else now)
    stamp = _stamp(moment)
    pool = load_pool(data_dir)
    entries: dict = pool["proxies"]
    chosen_sources = tuple(sources) if sources is not None else tuple(PROXY_SOURCES)
    fetcher = list_fetcher or fetch_proxy_list
    probe = probe_fn or (lambda proxy, vid: probe_proxy(proxy, vid, timeout=probe_timeout))
    tested = 0
    worked = 0
    seen: set[str] = set()
    by_source: dict[str, dict] = {}
    audio_targets: list[tuple[str, str]] = []

    def apply_result(proxy: str, ok: bool, source: str, *, count_source: bool = True) -> None:
        nonlocal tested, worked
        entry = _normalize_entry(entries.get(proxy))
        entry["last_checked"] = stamp
        if source:
            entry["source"] = source
        if ok:
            if count_source:
                worked += 1
            entry["successes"] = int(entry.get("successes") or 0) + 1
            entry["consecutive_failures"] = 0
            entry.pop("last_error", None)
            entry.pop("last_reason", None)
            if not is_benched(entry, moment):
                entry["last_ok"] = stamp
                entry["last_good"] = stamp
        else:
            entry["failures"] = int(entry.get("failures") or 0) + 1
            entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
            entry["last_error"] = "probe failed"
            entry["last_reason"] = _bump_failure_reason(entry, "proxy_dead")
        entries[proxy] = entry

    for name, url, scheme in chosen_sources:
        stats: dict = {"tested": 0, "worked": 0}
        if verify_audio:
            stats["audio_capable"] = 0
        if name in PROXY_SOURCE_LICENSES:
            stats["license"] = PROXY_SOURCE_LICENSES[name]
        by_source[name] = stats
        try:
            listed = fetcher(url)
        except Exception as exc:  # noqa: BLE001 - one source failure must not stop the rest
            message = getattr(exc, "message", None) or str(exc)
            logger(f"[proxy] {name} list fetch failed: {str(message)[:160]}")
            stats["error"] = str(message)[:160]
            continue
        candidates = _candidates_for_source(listed, scheme, seen=seen, probe_limit=probe_limit)
        if not candidates:
            continue
        seen.update(candidates)
        tested += len(candidates)
        stats["tested"] = len(candidates)
        logger(
            f"[proxy] {name}: probing {len(candidates)} proxies "
            f"(first {probe_limit}, timeout {probe_timeout:.0f}s)"
        )
        working = probe_proxies(
            candidates,
            video_id,
            timeout=probe_timeout,
            workers=probe_workers,
            probe_fn=probe,
        )
        working_set = set(working)
        for proxy in candidates:
            apply_result(proxy, proxy in working_set, name)
        stats["worked"] = len(working)
        if verify_audio:
            audio_targets.extend((proxy, name) for proxy in candidates if proxy in working_set)
        logger(f"[proxy] {name}: {len(working)} of {len(candidates)} proxies reached YouTube")

    recheck_names: list[str] = []
    if recheck_existing:
        recheck_names = [proxy for proxy in entries if proxy not in seen][: max(0, int(max_entries))]
    if recheck_names:
        stats = {"tested": len(recheck_names), "worked": 0, "recheck": True}
        if verify_audio:
            stats["audio_capable"] = 0
        by_source["pool-recheck"] = stats
        tested += len(recheck_names)
        working = probe_proxies(
            recheck_names,
            video_id,
            timeout=probe_timeout,
            workers=probe_workers,
            probe_fn=probe,
        )
        working_set = set(working)
        for proxy in recheck_names:
            apply_result(proxy, proxy in working_set, "", count_source=True)
        stats["worked"] = len(working)
        if verify_audio:
            audio_targets.extend((proxy, "pool-recheck") for proxy in recheck_names if proxy in working_set)

    audio_results: dict[str, dict] = {}
    dropped_not_audio = 0
    if verify_audio:
        test_fn = audio_test_fn or (
            lambda proxy, vid: test_proxy_audio(proxy, vid, timeout=audio_test_timeout)
        )

        def _safe_audio(item: tuple[str, str]) -> tuple[str, str, dict]:
            proxy, source = item
            try:
                value = test_fn(proxy, audio_video_id)
            except Exception as exc:  # noqa: BLE001 - one broken proxy must not stop the run
                value = {"ok": False, "error": str(exc)[:200]}
            if not isinstance(value, dict):
                value = {"ok": bool(value)}
            ok = bool(value.get("ok"))
            result: dict = {"ok": ok}
            if value.get("seconds") is not None:
                result["seconds"] = value["seconds"]
            if value.get("bytes") is not None:
                result["bytes"] = int(value["bytes"] or 0)
            if not ok:
                error = str(value.get("error") or "audio test failed")
                result["error"] = error[:200]
                result["reason"] = str(value.get("reason") or classify_error_reason(error))
            return proxy, source, result

        if audio_targets:
            workers = max(1, int(audio_test_workers))
            with ThreadPoolExecutor(max_workers=min(workers, len(audio_targets))) as apool:
                tested_rows = list(apool.map(_safe_audio, audio_targets))
            logger(
                f"[proxy] audio test: one yt-dlp audio try for {len(audio_targets)} "
                f"watch-alive proxies ({audio_video_id}, {audio_test_timeout:.0f}s, {workers} workers)"
            )
        else:
            tested_rows = []
        for proxy, source, result in tested_rows:
            audio_results[proxy] = result
            ok = bool(result.get("ok"))
            if source in by_source:
                by_source[source]["audio_capable"] = int(by_source[source].get("audio_capable") or 0) + (1 if ok else 0)
            entry = _normalize_entry(entries.get(proxy))
            entry["audio_checked"] = stamp
            entry["audio_ok"] = ok
            if result.get("seconds") is not None:
                entry["audio_test_seconds"] = result["seconds"]
            if result.get("bytes") is not None:
                entry["audio_test_bytes"] = int(result["bytes"] or 0)
            if ok:
                entry.pop("audio_error", None)
                entry.pop("last_failed", None)
                entry.pop("last_reason", None)
                entry["last_ok"] = stamp
                entry["last_good"] = stamp
                entry["last_download"] = stamp
                entry["downloads"] = int(entry.get("downloads") or 0) + 1
                entry["successes"] = int(entry.get("successes") or 0) + 1
                entry["consecutive_failures"] = 0
            else:
                error = str(result.get("error") or "audio test failed")[:200]
                reason = str(result.get("reason") or classify_error_reason(error))
                entry["audio_error"] = error
                entry["last_error"] = f"audio test: {error}"[:200]
                entry["last_reason"] = reason
                entry["last_failed"] = stamp
                entry["failures"] = int(entry.get("failures") or 0) + 1
                entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
                _bump_failure_reason(entry, reason)
            entries[proxy] = entry
        audio_ok_proxies = {proxy for proxy, result in audio_results.items() if result.get("ok")}
        before = len(entries)
        entries = {proxy: entry for proxy, entry in entries.items() if proxy in audio_ok_proxies}
        pool["proxies"] = entries
        pool["audio_verified"] = True
        pool["audio_verified_at"] = stamp
        dropped_not_audio = before - len(entries)
        logger(
            f"[proxy] audio test: {sum(1 for r in audio_results.values() if r.get('ok'))} "
            f"of {len(audio_results)} watch-alive proxies delivered audio; pool keeps audio-capable only"
        )

    pool, pruned = prune_pool(pool, moment, max_entries=max_entries)
    usable = usable_proxies(pool, moment, limit=max_entries)
    stats_out = {
        "at": stamp,
        "wall_seconds": round(time.monotonic() - started, 2),
        "tested": tested,
        "worked": worked,
        "by_source": by_source,
        "kept": len(pool["proxies"]),
        "usable": len(usable),
        "dropped_dead": pruned["dead"],
        "dropped_over_cap": pruned["over_cap"],
        "max_entries": int(max_entries),
        "probe_limit": int(probe_limit),
    }
    if verify_audio:
        stats_out["verify_audio"] = True
        stats_out["audio_video_id"] = audio_video_id
        stats_out["audio_tested"] = len(audio_results)
        stats_out["audio_capable"] = sum(1 for result in audio_results.values() if result.get("ok"))
        stats_out["audio_reasons"] = dict(
            Counter(
                str(result.get("reason") or classify_error_reason(str(result.get("error") or "")))
                for result in audio_results.values()
                if not result.get("ok")
            )
        )
        stats_out["audio_results"] = audio_results
        stats_out["dropped_not_audio"] = dropped_not_audio
        logger(
            "[proxy] audio test failure reasons: "
            + (", ".join(f"{key} {value}" for key, value in sorted(stats_out["audio_reasons"].items())) or "none")
        )
    pool["last_refresh"] = stats_out
    save_pool(data_dir, pool, now=moment, max_entries=max_entries)
    logger(
        f"[proxy] pool refreshed: tested {tested}, worked {worked}, usable {len(usable)}, "
        f"kept {len(pool['proxies'])}/{max_entries} (dropped dead {pruned['dead']}, "
        f"over cap {pruned['over_cap']})"
        + (
            f"; audio tested {stats_out['audio_tested']}, audio capable {stats_out['audio_capable']}"
            if verify_audio
            else ""
        )
    )
    return stats_out


def pool_stale(pool: dict, now: datetime, *, recheck_seconds: float = PROXY_POOL_RECHECK_SECONDS) -> bool:
    """True when the pool was never refreshed or the last refresh is old."""
    last = (pool.get("last_refresh") or {}).get("at") if isinstance(pool.get("last_refresh"), dict) else None
    age = _age_seconds(last, _utc(now))
    return age is None or age > float(recheck_seconds) or not usable_proxies(pool, _utc(now))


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


def test_proxy_audio(
    proxy: str,
    video_id: str = PROXY_AUDIO_TEST_VIDEO_ID,
    *,
    timeout: float = PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
    command: list[str] | None = None,
) -> dict:
    """One real yt-dlp audio download try through ``proxy``; returns the per-proxy result."""
    started = time.monotonic()
    workdir = tempfile.mkdtemp(prefix="yt-audio-test-")
    try:
        path = _run_ytdlp_proxy(proxy, video_id, workdir, command=command, timeout=timeout)
        ok, reason = verify_audio_file(path)
        size = Path(path).stat().st_size if Path(path).is_file() else 0
        result: dict[str, Any] = {
            "ok": bool(ok),
            "seconds": round(time.monotonic() - started, 2),
            "bytes": int(size),
        }
        if not ok:
            result["error"] = reason[:200]
            result["reason"] = "other"
        return result
    except ProxyPoolError as exc:
        return {
            "ok": False,
            "seconds": round(time.monotonic() - started, 2),
            "bytes": 0,
            "error": exc.message[:200],
            "reason": classify_error_reason(exc.message) if exc.kind not in ("other",) else exc.kind,
        }
    except Exception as exc:  # noqa: BLE001 - a broken proxy must never crash the run
        return {
            "ok": False,
            "seconds": round(time.monotonic() - started, 2),
            "bytes": 0,
            "error": str(exc)[:200],
            "reason": classify_error_reason(str(exc)),
        }
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def check_pool(
    data_dir: str | Path,
    *,
    proxies: list[str] | None = None,
    timeout: float = PROXY_AUDIO_CHECK_TIMEOUT_SECONDS,
    workers: int = PROXY_AUDIO_TEST_WORKERS,
    video_id: str = PROXY_AUDIO_TEST_VIDEO_ID,
    test_fn: Callable[[str, str], dict] | None = None,
    now: Callable[[], datetime] | datetime | None = None,
    log: Logger | None = None,
    keep_failed: bool = False,
    max_entries: int = PROXY_POOL_MAX_ENTRIES,
) -> dict:
    """Check pool proxies against YouTube's audio endpoint and save the scored pool.

    Every checked proxy gets one real yt-dlp audio try with ``timeout`` seconds.
    Proxies that deliver a valid audio file are kept (with fresh health and a new
    score); failed proxies are dropped unless ``keep_failed`` is true.
    """
    logger = log or (lambda msg: None)
    moment = _utc(now() if callable(now) else now)
    stamp = _stamp(moment)
    pool = load_pool(data_dir)
    entries: dict = pool.setdefault("proxies", {})
    targets = [str(p) for p in (proxies if proxies is not None else list(entries))]
    if not targets:
        return {"at": stamp, "checked": 0, "working": 0, "failed": 0, "by_reason": {}, "results": {}}
    fn = test_fn or (lambda proxy, vid: test_proxy_audio(proxy, vid, timeout=timeout))

    def _safe(proxy: str) -> tuple[str, dict]:
        try:
            value = fn(proxy, video_id)
        except Exception as exc:  # noqa: BLE001 - one broken proxy must never stop the check
            value = {"ok": False, "error": str(exc)[:200]}
        if not isinstance(value, dict):
            value = {"ok": bool(value)}
        ok = bool(value.get("ok"))
        result: dict[str, Any] = {"ok": ok}
        if value.get("seconds") is not None:
            result["seconds"] = value["seconds"]
        if value.get("bytes") is not None:
            result["bytes"] = int(value["bytes"] or 0)
        if not ok:
            error = str(value.get("error") or "audio check failed")
            result["error"] = error[:200]
            result["reason"] = str(value.get("reason") or classify_error_reason(error))
        return proxy, result

    with ThreadPoolExecutor(max_workers=min(max(1, int(workers)), len(targets))) as apool:
        rows = list(apool.map(_safe, targets))
    results: dict[str, dict] = {}
    for proxy, result in rows:
        results[proxy] = result
        entry = _normalize_entry(entries.get(proxy) or {"source": "pool-check"})
        entry["audio_checked"] = stamp
        entry["audio_ok"] = bool(result["ok"])
        if result.get("seconds") is not None:
            entry["audio_test_seconds"] = result["seconds"]
        if result.get("bytes") is not None:
            entry["audio_test_bytes"] = int(result["bytes"] or 0)
        if result["ok"]:
            entry["last_ok"] = stamp
            entry["last_good"] = stamp
            entry["last_download"] = stamp
            entry["downloads"] = int(entry.get("downloads") or 0) + 1
            entry["successes"] = int(entry.get("successes") or 0) + 1
            entry["consecutive_failures"] = 0
            entry.pop("last_failed", None)
            entry.pop("last_error", None)
            entry.pop("audio_error", None)
            entry.pop("last_reason", None)
            logger(
                f"[proxy-check] ok {proxy} ({result.get('seconds', 0)}s, {result.get('bytes', 0)} bytes)"
            )
        else:
            error = str(result.get("error") or "audio check failed")
            reason = str(result.get("reason") or classify_error_reason(error))
            entry["last_failed"] = stamp
            entry["last_error"] = f"audio check: {error}"[:200]
            entry["last_reason"] = reason
            entry["audio_error"] = error[:200]
            entry["failures"] = int(entry.get("failures") or 0) + 1
            entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
            _bump_failure_reason(entry, reason)
            logger(f"[proxy-check] fail {proxy} ({reason}): {error[:160]}")
        entries[proxy] = entry
    failed = {proxy for proxy, result in results.items() if not result["ok"]}
    working = {proxy for proxy, result in results.items() if result["ok"]}
    if not keep_failed:
        entries = {proxy: entry for proxy, entry in entries.items() if proxy not in failed}
    pool["proxies"] = entries
    pool["audio_verified"] = True
    pool["audio_verified_at"] = stamp
    by_reason = dict(
        Counter(
            str(result.get("reason") or classify_error_reason(str(result.get("error") or "")))
            for result in results.values()
            if not result["ok"]
        )
    )
    stats: dict[str, Any] = {
        "at": stamp,
        "checked": len(targets),
        "working": len(working),
        "failed": len(failed),
        "timeout_seconds": float(timeout),
        "video_id": video_id,
        "by_reason": by_reason,
        "results": results,
    }
    pool["last_check"] = stats
    save_pool(data_dir, pool, now=moment, max_entries=max_entries)
    logger(
        f"[proxy-check] checked {len(targets)} proxies against YouTube audio "
        f"({video_id}, {timeout:.0f}s): {len(working)} working, {len(failed)} failed"
        + (f"; reasons {by_reason}" if by_reason else "")
    )
    return stats


def _ytdlp_command() -> list[str]:
    from .ytdlp import resolve_ytdlp_command

    return resolve_ytdlp_command()


def _error_line(stdout: str, stderr: str) -> str:
    """Return the real ERROR line (stderr first), not the last stdout progress line."""
    for text in (stderr, stdout):
        lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
        important = [line for line in lines if "ERROR" in line or "error" in line.lower()]
        if important:
            return important[-1]
    text = "\n".join(part for part in (stderr, stdout) if part).strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else ""


def _run_ytdlp_proxy(
    proxy: str,
    video_id: str,
    workdir: str | Path,
    *,
    command: list[str] | None = None,
    timeout: float = PROXY_YTDLP_TIMEOUT_SECONDS,
) -> Path:
    """Run yt-dlp through one proxy; return the audio file path (raises ProxyPoolError on failure)."""
    wd = Path(workdir)
    wd.mkdir(parents=True, exist_ok=True)
    cmd = [
        *(command or _ytdlp_command()),
        "--ignore-config",
        "--no-warnings",
        "--no-progress",
        "--no-playlist",
        "--socket-timeout",
        "20",
        "--extractor-retries",
        "0",
        "--retries",
        "2",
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
        raise ProxyPoolError("slow_download", f"yt-dlp through proxy timed out after {timeout:.0f}s") from exc
    except OSError as exc:
        raise ProxyPoolError("proxy_dead", f"yt-dlp failed to start: {exc}") from exc
    files = [
        p
        for p in sorted(wd.glob(f"{video_id}*"))
        if p.is_file() and p.suffix not in (".part", ".ytdl", ".vtt", ".json")
    ]
    if proc.returncode != 0 or not files:
        message = _error_line(proc.stdout, proc.stderr)
        if not message:
            message = f"yt-dlp exit {proc.returncode}"
        reason = classify_error_reason(message)
        raise ProxyPoolError(reason, message[:300])
    return files[0]

class ProxyPool:
    """Use the saved free proxy pool as the yt-dlp audio fallback; refresh it when stale."""

    def __init__(
        self,
        data_dir: str | Path,
        *,
        max_tries: int = PROXY_MAX_TRIES_DEFAULT,
        pool_size: int = PROXY_POOL_SIZE_DEFAULT,
        max_entries: int = PROXY_POOL_MAX_ENTRIES,
        probe_timeout: float = PROXY_PROBE_TIMEOUT_SECONDS,
        probe_workers: int = PROXY_PROBE_WORKERS,
        max_age_seconds: float = PROXY_AUDIO_MAX_AGE_SECONDS,
        recheck_seconds: float = PROXY_POOL_RECHECK_SECONDS,
        list_url: str | None = None,
        sources: tuple[tuple[str, str, str], ...] | None = None,
        preferred_proxies: list[str] | str | None = None,
        list_fetcher: Callable[[str], list[str]] | None = None,
        probe_fn: Callable[[str, str], bool] | None = None,
        attempt_fn: Callable[[str, str, Path], Path] | None = None,
        duration_probe: Callable[[str | Path], float | None] | None = None,
        attempts_per_proxy: int = PROXY_ATTEMPTS_PER_PROXY_DEFAULT,
        attempt_timeout: float = PROXY_YTDLP_TIMEOUT_SECONDS,
        verify_audio: bool = False,
        audio_test_fn: Callable[[str, str], dict] | None = None,
        audio_test_workers: int = PROXY_AUDIO_TEST_WORKERS,
        audio_test_timeout: float = PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
        audio_video_id: str = PROXY_AUDIO_TEST_VIDEO_ID,
        now: Callable[[], datetime] | None = None,
        log: Logger | None = None,
    ):
        self.data_dir = Path(data_dir)
        self.max_tries = max(0, int(max_tries))
        # pool_size is the probe budget per source on a refresh (first N entries).
        self.pool_size = max(1, int(pool_size))
        self.max_entries = max(1, int(max_entries))
        self.probe_timeout = float(probe_timeout)
        self.probe_workers = max(1, int(probe_workers))
        self.max_age_seconds = float(max_age_seconds)
        self.recheck_seconds = float(recheck_seconds)
        if sources is not None:
            self.sources = tuple(sources)
        elif list_url is not None:
            self.sources = (("custom", list_url, "http"),)
        elif list_fetcher is not None:
            self.sources = ((PROXY_SOURCES[0][0], PROXY_SOURCES[0][1], PROXY_SOURCES[0][2]),)
        else:
            self.sources = tuple(PROXY_SOURCES)
        self.list_url = self.sources[0][1] if self.sources else PROXY_LIST_URL
        if preferred_proxies is None:
            preferred_proxies = os.environ.get(MIHOMO_PROXY_ENV, "")
        self.preferred_proxies = _normalize_preferred_proxies(preferred_proxies)
        self._preferred_failed: set[str] = set()
        self.last_used_preferred = False
        self.list_fetcher = list_fetcher or fetch_proxy_list
        self.probe_fn = probe_fn or (lambda proxy, vid: probe_proxy(proxy, vid, timeout=self.probe_timeout))
        self.attempt_fn = attempt_fn or _run_ytdlp_proxy
        self.duration_probe = duration_probe
        # Initial attempt + one retry on a fresh connection per proxy before it is benched.
        self.attempts_per_proxy = max(1, int(attempts_per_proxy))
        self.attempt_timeout = float(attempt_timeout)
        self.verify_audio = bool(verify_audio)
        self.audio_test_fn = audio_test_fn
        self.audio_test_workers = max(1, int(audio_test_workers))
        self.audio_test_timeout = float(audio_test_timeout)
        self.audio_video_id = audio_video_id
        self.now = now or utcnow
        self.log: Logger = log or (lambda msg: None)
        self.tried = 0
        self.downloads = 0
        self.failures = 0
        self.exhausted = False
        self.last_attempts = 0
        self.last_error = ""
        self.last_error_kind = ""
        self.wall_guard_stopped = False
        self.rotation_index = 0
        self.last_refresh: dict = {}
        self._pool: dict = load_pool(self.data_dir)

    # ------------------------------------------------------------ cache / health
    def _moment(self) -> datetime:
        return _utc(self.now())

    def _stamp(self) -> str:
        return _stamp(self._moment())

    def fresh_proxies(self) -> list[str]:
        """Usable cached proxies (fresh last_ok, not benched), best first, up to max_entries."""
        return usable_proxies(
            self._pool,
            self._moment(),
            limit=self.max_entries,
            max_age_seconds=self.max_age_seconds,
        )

    def mark_ok(self, proxy: str, *, download: bool = True) -> None:
        stamp = self._stamp()
        entries = self._pool.setdefault("proxies", {})
        entry = _normalize_entry(entries.get(proxy))
        entry["last_ok"] = stamp
        entry["last_good"] = stamp
        entry["audio_ok"] = True
        entry["audio_checked"] = stamp
        if download:
            entry["last_download"] = stamp
            entry["downloads"] = int(entry.get("downloads") or 0) + 1
        entry["successes"] = int(entry.get("successes") or 0) + 1
        entry["consecutive_failures"] = 0
        entry.pop("last_failed", None)
        entry.pop("last_error", None)
        entry.pop("audio_error", None)
        entry.pop("last_reason", None)
        entries[proxy] = entry
        save_pool(self.data_dir, self._pool, now=self._moment(), max_entries=self.max_entries)

    def mark_failed(self, proxy: str, reason: str = "", *, kind: str = "") -> None:
        stamp = self._stamp()
        entries = self._pool.setdefault("proxies", {})
        entry = _normalize_entry(entries.get(proxy))
        entry["last_checked"] = stamp
        entry["last_failed"] = stamp
        entry["failures"] = int(entry.get("failures") or 0) + 1
        entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
        health_reason = kind if kind in HEALTH_FAILURE_REASONS else (reason or "download failed")
        if reason:
            entry["last_error"] = str(reason)[:200]
            entry["last_reason"] = health_reason if health_reason in HEALTH_FAILURE_REASONS else classify_error_reason(reason)
        else:
            entry["last_error"] = "download failed"
            entry["last_reason"] = _health_reason(health_reason)
        _bump_failure_reason(entry, health_reason)
        entries[proxy] = entry
        prune_pool(self._pool, self._moment(), max_entries=self.max_entries)
        save_pool(self.data_dir, self._pool, now=self._moment(), max_entries=self.max_entries)

    # ------------------------------------------------------------ refreshing
    def probe_list(self, video_id: str, *, refresh: bool = False) -> list[str]:
        """Refresh the pool from the source lists and return usable proxies."""
        if self.exhausted and not refresh:
            return []
        stats = refresh_pool(
            self.data_dir,
            max_entries=self.max_entries,
            probe_limit=self.pool_size,
            probe_workers=self.probe_workers,
            probe_timeout=self.probe_timeout,
            video_id=video_id or PROXY_PROBE_VIDEO_ID,
            sources=self.sources,
            list_fetcher=self.list_fetcher,
            probe_fn=self.probe_fn,
            now=self.now,
            log=self.log,
            verify_audio=self.verify_audio,
            audio_test_fn=self.audio_test_fn,
            audio_test_workers=self.audio_test_workers,
            audio_test_timeout=self.audio_test_timeout,
            audio_video_id=self.audio_video_id,
        )
        self.last_refresh = stats
        self._pool = load_pool(self.data_dir)
        usable = self.fresh_proxies()
        if not usable:
            self.exhausted = True
            self.log("[proxy] no working proxies from any source; proxy source stopped for this run")
        return usable

    def candidates(self, video_id: str, *, refresh: bool = False) -> list[str]:
        """Saved fresh pool first; when the pool is stale or empty, re-check on the schedule."""
        if self.exhausted:
            return []
        if refresh:
            return self.probe_list(video_id, refresh=True)
        preferred = [proxy for proxy in self.preferred_proxies if proxy not in self._preferred_failed]
        fresh = [proxy for proxy in self.fresh_proxies() if proxy not in preferred]
        if preferred or fresh:
            return preferred + fresh
        return self.probe_list(video_id, refresh=False)

    # ------------------------------------------------------------ download
    def entry_downloads(self, proxy: str) -> int:
        """Successful audio downloads recorded for one proxy (0 = not proven yet)."""
        entries = self._pool.get("proxies") or {}
        return int(_normalize_entry(entries.get(proxy)).get("downloads") or 0)

    def _call_attempt(self, proxy: str, video_id: str, workdir: Path, timeout: float) -> Path:
        """Call the attempt function with a timeout when it accepts one."""
        fn = self.attempt_fn
        try:
            params = inspect.signature(fn).parameters
            accepts_timeout = "timeout" in params or any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
            )
        except (TypeError, ValueError):
            accepts_timeout = False
        if accepts_timeout:
            return fn(proxy, video_id, workdir, timeout=timeout)  # type: ignore[call-arg]
        return fn(proxy, video_id, workdir)

    def rotated_candidates(self, video_id: str) -> list[str]:
        """Usable candidates in rank order (most recent audio success first)."""
        return list(self.candidates(video_id))

    def download_audio(
        self,
        video_id: str,
        dest: str | Path,
        *,
        expected_duration: float | None = None,
        max_tries: int | None = None,
        deadline: float | None = None,
    ) -> Path | None:
        """Try up to max_tries pooled proxies, best recent-audio proxy first.

        Every proxy gets the configured attempts (initial try + one retry on a fresh
        connection and fresh workdir) before it is benched, except a dead proxy
        (``proxy_dead``) which is dropped after the first failed connection so the
        next proxy is tried at once.  When ``deadline`` (time.monotonic) is set, no
        attempt runs past it.
        """
        self.last_attempts = 0
        self.last_error = ""
        self.last_error_kind = ""
        self.wall_guard_stopped = False
        self.last_used_preferred = False
        if self.max_tries <= 0:
            return None
        tries = max(1, self.max_tries if max_tries is None else int(max_tries))
        candidates = self.rotated_candidates(video_id)
        if not candidates:
            return None
        directory = Path(dest)
        directory.mkdir(parents=True, exist_ok=True)
        attempted = 0
        last_proxy_error = ""
        last_proxy_kind = ""

        def time_left() -> float | None:
            if deadline is None:
                return None
            return float(deadline) - time.monotonic()

        for proxy in candidates:
            if attempted >= tries:
                break
            left = time_left()
            if left is not None and left <= 0.5:
                self.wall_guard_stopped = True
                self.log(f"[proxy] wall-clock guard hit before proxy {proxy} for {video_id}")
                break
            attempted += 1
            proxy_error = ""
            proxy_kind = ""
            completed_failure = False
            stop_video = False
            is_preferred = proxy in self.preferred_proxies
            proxy_attempts = self.attempts_per_proxy
            for attempt_index in range(1, proxy_attempts + 1):
                left = time_left()
                if left is not None and left <= 0.5:
                    self.wall_guard_stopped = True
                    self.log(
                        f"[proxy] wall-clock guard hit before retry {attempt_index} for {video_id} via {proxy}"
                    )
                    break
                attempt_timeout = self.attempt_timeout if left is None else min(self.attempt_timeout, max(1.0, left))
                self.tried += 1
                workdir = Path(tempfile.mkdtemp(prefix="yt-proxy-", dir=str(directory)))
                try:
                    path = self._call_attempt(proxy, video_id, workdir, attempt_timeout)
                    ok, reason = verify_audio_file(
                        path,
                        expected_duration=expected_duration,
                        duration_probe=self.duration_probe,
                    )
                    if not ok:
                        proxy_error = reason
                        proxy_kind = classify_error_reason(reason)
                        completed_failure = True
                        self.log(
                            f"[proxy] {proxy} download rejected for {video_id} "
                            f"(try {attempt_index}/{proxy_attempts}): {reason}"
                        )
                        shutil.rmtree(workdir, ignore_errors=True)
                        continue
                    if is_preferred:
                        self.last_used_preferred = True
                    else:
                        self.mark_ok(proxy)
                    self.downloads += 1
                    self.last_attempts = attempted
                    self.last_error = ""
                    self.last_error_kind = ""
                    self.log(f"[proxy] ok {video_id} via {proxy} ({Path(path).stat().st_size} bytes)")
                    return Path(path)
                except ProxyPoolError as exc:
                    proxy_error = exc.message
                    proxy_kind = exc.kind if exc.kind in VIDEO_LEVEL_REASONS or exc.kind in (
                        "proxy_dead", "bot_blocked", "http_403", "rate_limited", "slow_download", "other"
                    ) else classify_error_reason(exc.message)
                    left_after = time_left()
                    clipped = left is not None and left < self.attempt_timeout
                    if proxy_kind == "slow_download" and left_after is not None and left_after <= 0.5 and clipped:
                        self.wall_guard_stopped = True
                        self.log(
                            f"[proxy] wall-clock guard stopped slow proxy {proxy} for {video_id} "
                            f"(try {attempt_index}/{proxy_attempts}): {exc.message[:160]}"
                        )
                        shutil.rmtree(workdir, ignore_errors=True)
                        break
                    self.log(
                        f"[proxy:{proxy_kind}] {proxy} failed for {video_id} "
                        f"(try {attempt_index}/{proxy_attempts}): {exc.message[:160]}"
                    )
                    if proxy_kind in VIDEO_LEVEL_REASONS and proxy_kind != "no_audio_stream":
                        stop_video = True
                        break
                    completed_failure = True
                    if proxy_kind == "proxy_dead":
                        break
                except Exception as exc:  # noqa: BLE001
                    proxy_error = str(exc)
                    proxy_kind = classify_error_reason(proxy_error)
                    completed_failure = True
                    self.log(
                        f"[proxy:{proxy_kind}] {proxy} failed for {video_id} "
                        f"(try {attempt_index}/{proxy_attempts}): {str(exc)[:160]}"
                    )
                    if proxy_kind == "proxy_dead":
                        break
                shutil.rmtree(workdir, ignore_errors=True)
                if self.wall_guard_stopped:
                    break
            if proxy_error:
                last_proxy_error = proxy_error
                last_proxy_kind = proxy_kind
            if completed_failure:
                if is_preferred:
                    self._preferred_failed.add(proxy)
                else:
                    self.mark_failed(proxy, proxy_error or "download failed", kind=proxy_kind)
                self.failures += 1
            if self.wall_guard_stopped or stop_video:
                break
        self.last_attempts = attempted
        self.last_error = last_proxy_error
        self.last_error_kind = last_proxy_kind
        if self.wall_guard_stopped:
            self.log(
                f"[proxy] wall-clock guard stopped {video_id} after {attempted} proxies "
                f"(last: {last_proxy_error[:120] or 'time window used'})"
            )
            return None
        self.log(
            f"[proxy] no working proxy after {attempted} proxies "
            f"x {self.attempts_per_proxy} tries for {video_id}"
            + (f": {last_proxy_error[:160]}" if last_proxy_error else "")
        )
        return None

    def summary(self) -> dict:
        return {
            "enabled": self.max_tries > 0,
            "max_tries": self.max_tries,
            "attempts_per_proxy": self.attempts_per_proxy,
            "attempt_timeout": self.attempt_timeout,
            "pool_size": self.pool_size,
            "max_entries": self.max_entries,
            "preferred_proxies": list(self.preferred_proxies),
            "last_used_preferred": self.last_used_preferred,
            "pool_entries": len(self._pool.get("proxies") or {}),
            "probed_working": len(self.fresh_proxies()),
            "tested": int((self.last_refresh or {}).get("tested") or 0),
            "worked": int((self.last_refresh or {}).get("worked") or 0),
            "tried": self.tried,
            "downloads": self.downloads,
            "failures": self.failures,
            "rotation_index": self.rotation_index,
            "wall_guard_stopped": self.wall_guard_stopped,
            "exhausted": self.exhausted,
        }
