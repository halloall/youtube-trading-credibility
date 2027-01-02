"""Keyless free caption/transcription APIs: SocialTap, Powerfetch, transcribeyoutube and freeapi.pro.

The four sources run in a fixed order before the existing transcript routes:

1. ``socialtap.dev`` (GET ``/v1/youtube/transcript``; no account/key).
2. ``powerfetch.ai`` (POST ``/mcp``, JSON-RPC ``tools/call`` with the
   ``youtube.transcript`` tool; no account/key).
3. ``transcribeyoutube.com`` (POST ``/api/transcript``; no account/key).
4. ``freeapi.pro`` (POST ``/api/transcribe`` with ``{"youtube": URL}``; no
   account/key) as the last-resort audio transcription route.

SocialTap goes first: it has the smallest daily allowance (25/day) and the
best measured transcript yield, so its calls are not spent after larger
routes have used their own.  Powerfetch (90/minute, 100/day) goes second.
transcribeyoutube (5/minute, 30/hour, 100/day) is paced across UTC minute
windows: when its daily and hourly budgets remain but its 5/minute window is
full, the router waits for the next minute instead of wasting the rest of the
run.  freeapi.pro goes last with a small self-imposed cap of 10 requests/day;
its server returned HTTP 502 on 2 of 3 measured rows, so it must never block
the caption APIs.  By default a 429 cooldown is not waited out and the router moves on;
whisper free-phase runs enable bounded cooldown waits (each wait capped at 120 s,
total free-phase wait capped at 8 min) and retry the same route.

Every HTTP request is counted in the git-tracked state file
``data/youtube/caption_api_state.json`` with a UTC date key, per-source
minute/hour/day counters and the last error per source.  Limits are checked
before each request, including retries and Powerfetch transcript parts, so a
fresh runner continues where the last one stopped:

- transcribeyoutube: 5/minute, 30/hour, 100/day per IP.
- SocialTap: 25/day per IP.
- Powerfetch: 90/minute, 100/day per IP (each part is one request).
- freeapi.pro: self-imposed 10/day cap (the service publishes no keyless daily limit).

Special rules:

- transcribeyoutube ``EXTRACTION_FAILED`` gets exactly one retry after 60 s.
- Any HTTP 429 is never retried immediately.  It stores a cooldown
  (``blocked_until``) from the response ``retryAfter`` / ``Retry-After`` value
  (SocialTap without a value is blocked until the next UTC midnight) and the
  router moves to the next source.
- Powerfetch joins all parts before a transcript is used.
- A source blocked only by its per-minute window waits for the next UTC minute
  when its hour and day budgets remain (at most 300 s of waits per run).
- When all four sources are unavailable (daily limit, hour limit or cooldown),
  the router returns ``status: exhausted`` and the drain stops cleanly.  A video
  that no source can transcribe keeps its existing route (``route: whisper``)
  for the existing pipeline routes; nothing is marked terminal on an API failure.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from .constants import USER_AGENT, YOUTUBE_WATCH_URL
from .transcript import normalize_language
from .util import atomic_write_json, parse_utc, to_utc_iso, utcnow

Logger = Callable[[str], None]
# (method, url, headers, body, timeout) -> (status, lower-case headers, body bytes)
Transport = Callable[[str, str, dict[str, str], bytes | None, float], tuple[int, dict[str, str], bytes]]
Sleep = Callable[[float], None]
NowFn = Callable[[], datetime]

CAPTION_API_STATE_FILENAME = "caption_api_state.json"
CAPTION_API_ORDER = ("socialtap", "powerfetch", "transcribeyoutube", "freeapi")
# Credit-based caption sources used before any audio download in whisper runs.
CREDIT_CAPTION_SOURCES = ("powerfetch", "transcribeyoutube")
# Existing routes stay after the keyless APIs.  The drain leaves a row on its
# existing ``whisper`` route when the keyless APIs cannot serve it.
EXISTING_ROUTE_ORDER = ("captions", "proxy_captions", "ytdlp_proxy", "apify", "supadata", "whisper")
ROUTE_ORDER = CAPTION_API_ORDER + EXISTING_ROUTE_ORDER
CAPTION_API_ROUTES = CAPTION_API_ORDER
CAPTION_API_LIMITS: dict[str, dict[str, int]] = {
    "transcribeyoutube": {"minute": 5, "hour": 30, "day": 100},
    "socialtap": {"day": 25},
    "powerfetch": {"minute": 90, "day": 100},
    # Small self-imposed daily cap for the last-resort transcription route.
    "freeapi": {"day": 10},
}
CAPTION_API_TIMEOUT_SECONDS = 45.0
TRANSCRIBEYOUTUBE_URL = "https://transcribeyoutube.com/api/transcript"
SOCIALTAP_BASE_URL = "https://socialtap.dev"
SOCIALTAP_TRANSCRIPT_PATH = "/v1/youtube/transcript"
POWERFETCH_MCP_URL = "https://powerfetch.ai/mcp"
POWERFETCH_TOOL = "youtube.transcript"
POWERFETCH_MAX_PARTS = 20
FREEAPI_URL = "https://freeapi.pro/api/transcribe"
EXTRACTION_FAILED_RETRY_SECONDS = 60.0
DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS = 60.0
MINUTE_WAIT_BUFFER_SECONDS = 1.0
ROUTER_MAX_TOTAL_WAIT_SECONDS = 300.0
COOLDOWN_MAX_SINGLE_WAIT_SECONDS = 120.0
FREE_PHASE_MAX_TOTAL_WAIT_SECONDS = 480.0
STATE_SCHEMA = 1

_POWERFETCH_PART_RE = re.compile(r"This is part\s+(\d+)\s+of\s+(\d+)\.", re.IGNORECASE)
_POWERFETCH_FOOTER_RE = re.compile(
    r"\s*This is part\s+\d+\s+of\s+\d+\.(?:\s*Ask for part\s+\d+\s+to read on\.)?",
    re.IGNORECASE,
)
_POWERFETCH_TS_RE = re.compile(r"^\s*\[(?:(\d{1,2}):)?(\d{1,2}):(\d{2})\]\s*(.*)$")
_POWERFETCH_LANG_RE = re.compile(r"(?im)^language:\s*([^,\n]+)")
_POWERFETCH_CHECKED_RE = re.compile(r"\s*Checked just now\.\s*$", re.IGNORECASE)


class CaptionAPIError(RuntimeError):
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


# --------------------------------------------------------------------------- time helpers


def _utc(moment: datetime | None = None) -> datetime:
    if moment is None:
        return utcnow()
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _resolve_now(now_fn: NowFn | None = None) -> datetime:
    return _utc(now_fn() if now_fn is not None else utcnow())


def _iso(moment: datetime | None = None) -> str:
    return to_utc_iso(_utc(moment)) or ""


def _date_key(moment: datetime | None = None) -> str:
    return _utc(moment).strftime("%Y-%m-%d")


def _floor_minute(moment: datetime) -> datetime:
    return _utc(moment).replace(second=0, microsecond=0)


def _floor_hour(moment: datetime) -> datetime:
    return _utc(moment).replace(minute=0, second=0, microsecond=0)


def _next_utc_midnight(moment: datetime) -> datetime:
    day = _utc(moment).date() + timedelta(days=1)
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc)


# --------------------------------------------------------------------------- state file


def state_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / CAPTION_API_STATE_FILENAME


def new_source_state(source: str, now: datetime) -> dict[str, Any]:
    return {
        "date": _date_key(now),
        "counters": {"minute": 0, "hour": 0, "day": 0},
        "windows": {
            "minute_start": _iso(_floor_minute(now)),
            "hour_start": _iso(_floor_hour(now)),
        },
        "limits": dict(CAPTION_API_LIMITS[source]),
        "blocked_until": None,
        "last_error": None,
        "last_error_at": None,
        "last_attempt_at": None,
        "last_success_at": None,
        "last_status": None,
    }


def new_state(now: datetime | None = None) -> dict[str, Any]:
    moment = _utc(now)
    return {
        "schema": STATE_SCHEMA,
        "date": _date_key(moment),
        "updated_at": _iso(moment),
        "order": list(CAPTION_API_ORDER),
        "sources": {source: new_source_state(source, moment) for source in CAPTION_API_ORDER},
    }


def _normalize_source_state(raw: Any, source: str, now: datetime) -> dict[str, Any]:
    base = new_source_state(source, now)
    if not isinstance(raw, dict):
        return base
    if raw.get("date") not in (None, _date_key(now)):
        return base
    counters = raw.get("counters")
    if isinstance(counters, dict):
        for key in ("minute", "hour", "day"):
            try:
                base["counters"][key] = max(0, int(counters.get(key) or 0))
            except (TypeError, ValueError):
                base["counters"][key] = 0
    windows = raw.get("windows")
    if isinstance(windows, dict):
        for key in ("minute_start", "hour_start"):
            if windows.get(key):
                base["windows"][key] = str(windows[key])
    for key in ("blocked_until", "last_error", "last_error_at", "last_attempt_at", "last_success_at", "last_status"):
        if raw.get(key) is not None:
            base[key] = str(raw[key])[:500] if key == "last_error" else raw[key]
    return base


def load_state(data_dir: str | Path, now: datetime | None = None) -> dict[str, Any]:
    """Load the state file; a missing or unreadable file gives a fresh state.

    A new UTC date resets all counters, windows, cooldowns and the last error;
    the same date keeps the counters and last error so a fresh runner resumes
    the limits correctly.
    """
    moment = _utc(now)
    path = state_path(data_dir)
    fresh = new_state(moment)
    if not path.exists():
        return fresh
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fresh
    if not isinstance(raw, dict):
        return fresh
    if raw.get("date") != _date_key(moment):
        return fresh
    sources_raw = raw.get("sources") if isinstance(raw.get("sources"), dict) else {}
    fresh["sources"] = {
        source: _normalize_source_state(sources_raw.get(source), source, moment)
        for source in CAPTION_API_ORDER
    }
    for source in CAPTION_API_ORDER:
        # Keep fixed limits even when an old state file had different values.
        fresh["sources"][source]["limits"] = dict(CAPTION_API_LIMITS[source])
    fresh["order"] = list(CAPTION_API_ORDER)
    fresh["updated_at"] = raw.get("updated_at") or fresh["updated_at"]
    return fresh


class CaptionAPIState:
    """Usage counters, windows, cooldowns and last error for the free caption APIs."""

    def __init__(
        self,
        data_dir: str | Path,
        *,
        now_fn: NowFn | None = None,
        path: str | Path | None = None,
    ):
        self.data_dir = Path(data_dir)
        self.now_fn: NowFn = now_fn or utcnow
        self.path = Path(path) if path is not None else state_path(self.data_dir)
        self.data = load_state(self.data_dir, now=self.now())
        self._dirty = False
        self._ensure_today(self.now())

    def now(self) -> datetime:
        return _resolve_now(self.now_fn)

    def _ensure_today(self, moment: datetime) -> None:
        moment = _utc(moment)
        today = _date_key(moment)
        if self.data.get("date") != today:
            fresh = new_state(moment)
            self.data = fresh
            self._dirty = True
        sources = self.data.setdefault("sources", {})
        for source in CAPTION_API_ORDER:
            src = sources.get(source)
            if not isinstance(src, dict) or src.get("date") != today:
                sources[source] = new_source_state(source, moment)
                self._dirty = True
            else:
                src["limits"] = dict(CAPTION_API_LIMITS[source])

    def _refresh_source(self, source: str, moment: datetime | None = None) -> dict[str, Any]:
        moment = _utc(moment) if moment is not None else self.now()
        self._ensure_today(moment)
        src = self.data["sources"][source]
        counters = src.setdefault("counters", {"minute": 0, "hour": 0, "day": 0})
        windows = src.setdefault("windows", {})
        minute_start = _iso(_floor_minute(moment))
        if windows.get("minute_start") != minute_start:
            counters["minute"] = 0
            windows["minute_start"] = minute_start
            self._dirty = True
        hour_start = _iso(_floor_hour(moment))
        if windows.get("hour_start") != hour_start:
            counters["hour"] = 0
            windows["hour_start"] = hour_start
            self._dirty = True
        blocked = src.get("blocked_until")
        if blocked:
            until = parse_utc(blocked)
            if until is None or until <= moment:
                src["blocked_until"] = None
                self._dirty = True
        return src

    def available(self, source: str, now: datetime | None = None) -> tuple[bool, str | None]:
        """Return (can_request, reason).  Does not change counters."""
        moment = _utc(now) if now is not None else self.now()
        src = self._refresh_source(source, moment)
        blocked = src.get("blocked_until")
        if blocked:
            until = parse_utc(blocked)
            if until is not None and until > moment:
                return False, f"cooldown_until:{blocked}"
        limits = CAPTION_API_LIMITS[source]
        counters = src.get("counters") or {}
        for key in ("day", "hour", "minute"):
            limit = limits.get(key)
            if limit is not None and int(counters.get(key) or 0) >= int(limit):
                return False, f"{key}_limit"
        return True, None

    def minute_wait_seconds(self, source: str, now: datetime | None = None) -> float:
        """Seconds until the next UTC minute when only the minute window blocks a source.

        Returns 0 when the source is free, or when a day/hour limit or a 429
        cooldown blocks it (those waits are not taken inside a run).
        """
        moment = _utc(now) if now is not None else self.now()
        src = self._refresh_source(source, moment)
        blocked = src.get("blocked_until")
        if blocked:
            until = parse_utc(blocked)
            if until is not None and until > moment:
                return 0.0
        limits = CAPTION_API_LIMITS[source]
        minute_limit = limits.get("minute")
        if minute_limit is None:
            return 0.0
        counters = src.get("counters") or {}
        if int(counters.get("minute") or 0) < int(minute_limit):
            return 0.0
        for key in ("day", "hour"):
            limit = limits.get(key)
            if limit is not None and int(counters.get(key) or 0) >= int(limit):
                return 0.0
        next_minute = _floor_minute(moment) + timedelta(minutes=1)
        wait = (next_minute - moment).total_seconds() + MINUTE_WAIT_BUFFER_SECONDS
        return max(0.0, wait)

    def reserve(self, source: str, now: datetime | None = None) -> tuple[bool, str | None]:
        """Check limits, increment the counters for one HTTP request and save."""
        moment = _utc(now) if now is not None else self.now()
        ok, reason = self.available(source, moment)
        if not ok:
            if self._dirty:
                self.save(moment)
            return False, reason
        src = self._refresh_source(source, moment)
        counters = src["counters"]
        counters["minute"] = int(counters.get("minute") or 0) + 1
        counters["hour"] = int(counters.get("hour") or 0) + 1
        counters["day"] = int(counters.get("day") or 0) + 1
        src["last_attempt_at"] = _iso(moment)
        self.save(moment)
        return True, None

    def record_success(self, source: str, now: datetime | None = None, *, status: str = "ok") -> None:
        moment = _utc(now) if now is not None else self.now()
        src = self._refresh_source(source, moment)
        src["last_success_at"] = _iso(moment)
        src["last_status"] = status
        self.save(moment)

    def record_error(
        self,
        source: str,
        message: str,
        now: datetime | None = None,
        *,
        cooldown_seconds: float = 0.0,
        status: str = "error",
    ) -> None:
        moment = _utc(now) if now is not None else self.now()
        src = self._refresh_source(source, moment)
        src["last_error"] = str(message)[:500]
        src["last_error_at"] = _iso(moment)
        src["last_status"] = status
        if cooldown_seconds and float(cooldown_seconds) > 0:
            src["blocked_until"] = _iso(moment + timedelta(seconds=float(cooldown_seconds)))
        self.save(moment)

    def save(self, now: datetime | None = None) -> Path:
        moment = _utc(now) if now is not None else self.now()
        self.data["date"] = _date_key(moment)
        self.data["order"] = list(CAPTION_API_ORDER)
        self.data["updated_at"] = _iso(moment)
        for source in CAPTION_API_ORDER:
            src = self.data.get("sources", {}).get(source)
            if isinstance(src, dict):
                src["limits"] = dict(CAPTION_API_LIMITS[source])
        atomic_write_json(self.path, self.data)
        self._dirty = False
        return self.path

    def source_summary(self, source: str, now: datetime | None = None) -> dict[str, Any]:
        moment = _utc(now) if now is not None else self.now()
        ok, reason = self.available(source, moment)
        src = self._refresh_source(source, moment)
        limits = dict(CAPTION_API_LIMITS[source])
        counters = dict(src.get("counters") or {})
        remaining = {
            key: max(0, int(limits[key]) - int(counters.get(key) or 0))
            for key in limits
        }
        return {
            "counters": counters,
            "limits": limits,
            "remaining": remaining,
            "available": ok,
            "unavailable_reason": reason,
            "blocked_until": src.get("blocked_until"),
            "last_error": src.get("last_error"),
            "last_error_at": src.get("last_error_at"),
            "last_attempt_at": src.get("last_attempt_at"),
            "last_success_at": src.get("last_success_at"),
            "last_status": src.get("last_status"),
        }

    def summary(self, now: datetime | None = None) -> dict[str, Any]:
        moment = _utc(now) if now is not None else self.now()
        return {
            "date": _date_key(moment),
            "updated_at": _iso(moment),
            "order": list(CAPTION_API_ORDER),
            "sources": {source: self.source_summary(source, moment) for source in CAPTION_API_ORDER},
        }

    def all_exhausted(self, now: datetime | None = None) -> tuple[bool, dict[str, str | None]]:
        """True when no source can be called now, even after a minute-window wait.

        A source blocked only by its minute limit while hour and day budgets
        remain is waitable, so it does not count as exhausted.
        """
        moment = _utc(now) if now is not None else self.now()
        reasons: dict[str, str | None] = {}
        available_any = False
        waitable_any = False
        for source in CAPTION_API_ORDER:
            ok, reason = self.available(source, moment)
            reasons[source] = reason
            if ok:
                available_any = True
            elif self.minute_wait_seconds(source, moment) > 0:
                waitable_any = True
        return (not available_any and not waitable_any), reasons


# --------------------------------------------------------------------------- HTTP helpers


def _lower_headers(headers: dict[str, str] | None) -> dict[str, str]:
    return {str(key).lower(): str(value) for key, value in (headers or {}).items()}


def _urllib_transport(
    method: str,
    url: str,
    headers: dict[str, str],
    body: bytes | None,
    timeout: float,
) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return (
                int(response.status),
                _lower_headers(dict(response.headers.items())),
                response.read(),
            )
    except urllib.error.HTTPError as exc:
        try:
            error_body = exc.read() or b""
        except Exception:  # noqa: BLE001
            error_body = b""
        return int(exc.code), _lower_headers(dict(exc.headers.items()) if exc.headers else {}), error_body
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise CaptionAPIError("network", f"request failed: {exc}") from exc


def _decode_json(body: bytes | str | None) -> Any:
    if body is None:
        return None
    if isinstance(body, (bytes, bytearray)):
        text = bytes(body).decode("utf-8", errors="replace").strip()
    else:
        text = str(body).strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


def _retry_after_value(payload: Any, headers: dict[str, str] | None = None) -> float | None:
    """Read retryAfter from a JSON body or Retry-After from response headers."""
    if isinstance(payload, dict):
        for key in ("retryAfter", "retry_after", "retry-after"):
            value = payload.get(key)
            if value not in (None, ""):
                try:
                    return max(0.0, float(value))
                except (TypeError, ValueError):
                    pass
        error = payload.get("error")
        if isinstance(error, dict):
            for key in ("retryAfter", "retry_after", "retry-after"):
                value = error.get(key)
                if value not in (None, ""):
                    try:
                        return max(0.0, float(value))
                    except (TypeError, ValueError):
                        pass
        details = payload.get("details")
        if isinstance(details, dict):
            for key in ("retryAfter", "retry_after", "retry-after"):
                value = details.get(key)
                if value not in (None, ""):
                    try:
                        return max(0.0, float(value))
                    except (TypeError, ValueError):
                        pass
    for key, value in (headers or {}).items():
        if str(key).lower() == "retry-after":
            try:
                return max(0.0, float(str(value).strip()))
            except (TypeError, ValueError):
                return None
    return None


def _error_message(payload: Any, status: int | None = None) -> str:
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            code = error.get("code") or error.get("type") or ""
            message = error.get("message") or ""
            if code or message:
                return f"{code}: {message}".strip(": ")[:300]
        if isinstance(error, str) and error.strip():
            message = payload.get("message")
            if isinstance(message, str) and message.strip() and message.strip() != error.strip():
                return f"{error.strip()}: {message.strip()}"[:300]
            return error.strip()[:300]
        for key in ("message", "detail", "details"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()[:300]
            if isinstance(value, dict):
                message = value.get("message")
                if isinstance(message, str) and message.strip():
                    return message.strip()[:300]
        text = json.dumps(payload, ensure_ascii=False)
        return text[:300]
    if isinstance(payload, str) and payload.strip():
        return payload.strip()[:300]
    return f"HTTP {status}" if status is not None else "request failed"


def _clean_text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _as_bool(value: Any, default: bool = True) -> bool:
    if value is None:
        return default
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("true", "1", "yes", "auto", "machine"):
            return True
        if low in ("false", "0", "no", "manual", "human"):
            return False
        return default
    return bool(value)


def _float_value(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _transcript_result(
    *,
    text: str,
    segments: list[dict[str, Any]],
    language_code: str | None,
    lang: str | None,
    is_auto_generated: bool,
) -> dict[str, Any]:
    code = str(language_code or lang or "").strip() or None
    return {
        "status": "ok",
        "text": text,
        "segments": segments,
        "language_code": code,
        "language": normalize_language(code) if code else None,
        "is_auto_generated": bool(is_auto_generated),
        "transcript_source": "auto" if is_auto_generated else "manual",
    }


# --------------------------------------------------------------------------- parsers


def parse_transcribeyoutube_payload(
    payload: Any,
    *,
    lang: str = "en",
    duration: float | None = None,
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {"status": "failed", "error": "transcribeyoutube response is not a JSON object"}
    raw = payload.get("transcript")
    segments: list[dict[str, Any]] = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                text = _clean_text(item.get("text"))
                if not text:
                    continue
                start = _float_value(item.get("start")) or 0.0
                dur = _float_value(item.get("dur"))
                if dur is None:
                    dur = _float_value(item.get("duration"))
                end = start + dur if dur is not None else start
                segments.append(
                    {
                        "start": round(max(0.0, start), 3),
                        "end": round(max(max(0.0, start), end), 3),
                        "text": text,
                    }
                )
            elif isinstance(item, str):
                text = _clean_text(item)
                if text:
                    segments.append({"start": 0.0, "end": 0.0, "text": text})
    elif isinstance(raw, str):
        text = _clean_text(raw)
        if text:
            end = float(duration) if duration and float(duration) > 0 else 0.0
            segments.append({"start": 0.0, "end": round(end, 3), "text": text})
    if not segments:
        return {"status": "no_transcript", "reason": "no_captions"}
    text = _clean_text(" ".join(seg["text"] for seg in segments))
    is_auto = _as_bool(payload.get("isAutoGenerated"), default=True)
    return _transcript_result(
        text=text,
        segments=segments,
        language_code=payload.get("selectedLang") or lang,
        lang=lang,
        is_auto_generated=is_auto,
    )


def parse_socialtap_payload(payload: Any, *, lang: str = "en") -> dict[str, Any]:
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, dict):
        return {"status": "failed", "error": "SocialTap response has no data object"}
    segments: list[dict[str, Any]] = []
    raw_segments = data.get("segments")
    if isinstance(raw_segments, list):
        for item in raw_segments:
            if not isinstance(item, dict):
                continue
            text = _clean_text(item.get("text"))
            if not text:
                continue
            start_ms = _float_value(item.get("start_ms")) or 0.0
            end_ms = _float_value(item.get("end_ms"))
            start = start_ms / 1000.0
            end = (end_ms / 1000.0) if end_ms is not None else start
            if end < start:
                end = start
            segments.append(
                {
                    "start": round(max(0.0, start), 3),
                    "end": round(max(0.0, start, end), 3),
                    "text": text,
                }
            )
    text = _clean_text(data.get("text"))
    if not text and segments:
        text = _clean_text(" ".join(seg["text"] for seg in segments))
    if not text:
        return {"status": "no_transcript", "reason": "no_transcript"}
    if not segments:
        segments = [{"start": 0.0, "end": 0.0, "text": text}]
    auto_value = data.get("is_auto_generated")
    if auto_value is None:
        auto_value = data.get("source") == "asr" or True
    is_auto = _as_bool(auto_value, default=True)
    return _transcript_result(
        text=text,
        segments=segments,
        language_code=data.get("language") or lang,
        lang=lang,
        is_auto_generated=is_auto,
    )


def _parse_powerfetch_part(text: str) -> dict[str, Any]:
    """Parse one Powerfetch transcript text part (preamble, timestamp lines, footer)."""
    raw = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    part_match = _POWERFETCH_PART_RE.search(raw)
    part_no = int(part_match.group(1)) if part_match else None
    total_parts = int(part_match.group(2)) if part_match else None
    language_match = _POWERFETCH_LANG_RE.search(raw)
    language_code = language_match.group(1).strip() if language_match else None
    lower = raw.lower()
    is_auto: bool | None = None
    if "heard by a machine" in lower or "auto-generated" in lower:
        is_auto = True
    elif "written by a person" in lower or "written by a human" in lower:
        is_auto = False
    cleaned = _POWERFETCH_FOOTER_RE.sub("", raw)
    cleaned = _POWERFETCH_CHECKED_RE.sub("", cleaned)
    timed: list[dict[str, Any]] = []
    untimed: list[str] = []
    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        low = line.lower()
        if low.startswith("the text below comes from websites"):
            continue
        if low.startswith("language:") or low.startswith("also in:"):
            continue
        if low.startswith("transcript:"):
            line = line.split(":", 1)[1].strip()
            if not line:
                continue
        if low.startswith("checked "):
            continue
        match = _POWERFETCH_TS_RE.match(line)
        if match:
            hours = int(match.group(1) or 0)
            minutes = int(match.group(2))
            seconds = int(match.group(3))
            caption = _clean_text(match.group(4).replace(">>", " "))
            if caption:
                timed.append({"start": float(hours * 3600 + minutes * 60 + seconds), "text": caption})
        else:
            caption = _clean_text(line.replace(">>", " "))
            if caption:
                untimed.append(caption)
    return {
        "timed": timed,
        "untimed": untimed,
        "language_code": language_code,
        "is_auto_generated": is_auto,
        "part": part_no,
        "total_parts": total_parts,
    }


def combine_powerfetch_parts(
    parts: list[dict[str, Any]],
    *,
    lang: str = "en",
    duration: float | None = None,
) -> dict[str, Any]:
    timed: list[dict[str, Any]] = []
    untimed: list[str] = []
    language_code: str | None = None
    is_auto: bool | None = None
    for part in parts:
        timed.extend(part.get("timed") or [])
        untimed.extend(part.get("untimed") or [])
        if language_code is None and part.get("language_code"):
            language_code = str(part["language_code"])
        if is_auto is None and part.get("is_auto_generated") is not None:
            is_auto = bool(part["is_auto_generated"])
    if timed:
        segments: list[dict[str, Any]] = []
        for index, item in enumerate(timed):
            start = float(item.get("start") or 0.0)
            next_start = float(timed[index + 1].get("start") or 0.0) if index + 1 < len(timed) else None
            if next_start is not None and next_start > start:
                end = next_start
            elif duration and float(duration) > start and index + 1 == len(timed):
                end = float(duration)
            else:
                end = start
            segments.append(
                {
                    "start": round(max(0.0, start), 3),
                    "end": round(max(0.0, start, end), 3),
                    "text": str(item.get("text") or ""),
                }
            )
        text = _clean_text(" ".join(seg["text"] for seg in segments))
    else:
        text = _clean_text(" ".join(untimed))
        if not text:
            return {"status": "no_transcript", "reason": "no_captions"}
        end = float(duration) if duration and float(duration) > 0 else 0.0
        segments = [{"start": 0.0, "end": round(end, 3), "text": text}]
    if not text:
        return {"status": "no_transcript", "reason": "no_captions"}
    return _transcript_result(
        text=text,
        segments=segments,
        language_code=language_code or lang,
        lang=lang,
        is_auto_generated=True if is_auto is None else is_auto,
    )


def _parse_powerfetch_sse(body: bytes | str | None) -> str:
    """Return result.content[0].text from a Powerfetch SSE or JSON response."""
    if isinstance(body, (bytes, bytearray)):
        text = bytes(body).decode("utf-8", errors="replace").strip()
    else:
        text = str(body or "").strip()
    if not text:
        raise CaptionAPIError("protocol", "Powerfetch returned an empty response")
    objects: list[dict[str, Any]] = []
    try:
        raw = json.loads(text)
        if isinstance(raw, dict):
            objects.append(raw)
    except ValueError:
        raw = None
    if raw is None:
        events: list[str] = []
        data_lines: list[str] = []
        for line in text.splitlines():
            if line.startswith("event:"):
                continue
            if line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
            elif not line.strip():
                if data_lines:
                    events.append("\n".join(data_lines))
                    data_lines = []
        if data_lines:
            events.append("\n".join(data_lines))
        for event in events:
            if not event.strip():
                continue
            try:
                decoded = json.loads(event)
            except ValueError:
                continue
            if isinstance(decoded, dict):
                objects.append(decoded)
    if not objects:
        raise CaptionAPIError("protocol", "Powerfetch response has no JSON object")
    for obj in objects:
        if obj.get("error"):
            raise CaptionAPIError("protocol", _error_message(obj))
        result = obj.get("result")
        if isinstance(result, dict):
            content = result.get("content")
            output = ""
            if isinstance(content, list) and content:
                first = content[0]
                if isinstance(first, dict):
                    output = str(first.get("text") or "")
            if result.get("isError"):
                raise CaptionAPIError("client", _clean_text(output) or "Powerfetch tool error")
            return output
    raise CaptionAPIError("protocol", "Powerfetch response has no result")


def is_powerfetch_no_transcript(text: str) -> bool:
    low = str(text or "").strip().lower()
    if low.startswith("nothing found"):
        return True
    return "has no captions, so nobody can read" in low or "this video has no captions" in low


def parse_freeapi_payload(
    payload: Any,
    *,
    lang: str = "en",
    duration: float | None = None,
) -> dict[str, Any]:
    """Parse a freeapi.pro/api/transcribe answer (plain text and optional language)."""
    if not isinstance(payload, dict):
        return {"status": "failed", "error": "freeapi.pro response is not a JSON object"}
    text = _clean_text(payload.get("text"))
    if not text:
        return {
            "status": "no_transcript",
            "reason": "no_captions",
            "error": "freeapi.pro returned no text",
        }
    segments: list[dict[str, Any]] = []
    raw_segments = payload.get("segments")
    if isinstance(raw_segments, list):
        for item in raw_segments:
            if not isinstance(item, dict):
                continue
            part = _clean_text(item.get("text"))
            if not part:
                continue
            start = _float_value(item.get("start")) or 0.0
            end = _float_value(item.get("end"))
            if end is None:
                end = start
            segments.append(
                {
                    "start": round(max(0.0, start), 3),
                    "end": round(max(0.0, start, end), 3),
                    "text": part,
                }
            )
    if not segments:
        end = float(duration) if duration and float(duration) > 0 else 0.0
        segments = [{"start": 0.0, "end": round(end, 3), "text": text}]
    return _transcript_result(
        text=text,
        segments=segments,
        language_code=payload.get("language") or lang,
        lang=lang,
        is_auto_generated=True,
    )


# --------------------------------------------------------------------------- clients


class _BaseClient:
    source: str

    def __init__(
        self,
        state: CaptionAPIState,
        *,
        transport: Transport | None = None,
        sleep: Sleep = time.sleep,
        timeout: float = CAPTION_API_TIMEOUT_SECONDS,
        log: Logger | None = None,
    ):
        self.state = state
        self.transport: Transport = transport or _urllib_transport
        self.sleep = sleep
        self.timeout = float(timeout)
        self.log: Logger = log or (lambda msg: None)

    def _limited(self, reason: str | None) -> dict[str, Any]:
        return {"status": "limited", "reason": reason, "error": reason}

    def _call(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body: bytes | None,
    ) -> tuple[int, dict[str, str], bytes]:
        try:
            return self.transport(method, url, headers, body, self.timeout)
        except CaptionAPIError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise CaptionAPIError("network", f"request failed: {exc}") from exc


class TranscribeYouTubeClient(_BaseClient):
    source = "transcribeyoutube"

    def __init__(self, state: CaptionAPIState, *, url: str = TRANSCRIBEYOUTUBE_URL, **kwargs: Any):
        super().__init__(state, **kwargs)
        self.url = url

    def fetch(self, video_id: str, *, lang: str = "en", duration: float | None = None) -> dict[str, Any]:
        watch_url = YOUTUBE_WATCH_URL.format(video_id=video_id)
        body = json.dumps({"url": watch_url, "lang": lang}, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        retried = False
        while True:
            now = self.state.now()
            ok, reason = self.state.reserve(self.source, now)
            if not ok:
                return self._limited(reason)
            try:
                status, response_headers, response_body = self._call("POST", self.url, headers, body)
            except CaptionAPIError as exc:
                self.state.record_error(self.source, str(exc), now=self.state.now(), status="network")
                return {"status": "failed", "error": str(exc)}
            payload = _decode_json(response_body)
            if int(status) == 429:
                retry_after = _retry_after_value(payload, response_headers)
                if retry_after is None:
                    retry_after = DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS
                error = f"HTTP 429 RATE_LIMITED retryAfter {retry_after:g}s"
                self.state.record_error(
                    self.source,
                    error,
                    now=self.state.now(),
                    cooldown_seconds=retry_after,
                    status="rate_limited",
                )
                return {"status": "rate_limited", "retry_after": retry_after, "error": error}
            if not isinstance(payload, dict):
                error = f"HTTP {status}: invalid JSON from transcribeyoutube"
                self.state.record_error(self.source, error, now=self.state.now(), status="protocol")
                return {"status": "failed", "error": error}
            if payload.get("ok") is True:
                result = parse_transcribeyoutube_payload(payload, lang=lang, duration=duration)
                if result.get("status") == "ok":
                    self.state.record_success(self.source, now=self.state.now())
                    return result
                error = "NO_CAPTIONS: no captions are available for this video."
                self.state.record_error(self.source, error, now=self.state.now(), status="no_transcript")
                return result
            code = str(payload.get("error") or "").strip()
            message = str(payload.get("message") or "").strip()
            error = f"{code}: {message}" if code and message else (code or message or f"HTTP {status}")
            if code == "EXTRACTION_FAILED" and not retried:
                retried = True
                self.state.record_error(self.source, error, now=self.state.now(), status="retrying")
                self.log(
                    f"[transcribeyoutube] {video_id}: EXTRACTION_FAILED; retry 1/1 in "
                    f"{EXTRACTION_FAILED_RETRY_SECONDS:g}s"
                )
                self.sleep(EXTRACTION_FAILED_RETRY_SECONDS)
                continue
            if code == "NO_CAPTIONS":
                self.state.record_error(self.source, error, now=self.state.now(), status="no_transcript")
                return {"status": "no_transcript", "reason": "no_captions", "error": error}
            status_kind = "rate_limited" if code == "RATE_LIMITED" else "error"
            self.state.record_error(self.source, error, now=self.state.now(), status=status_kind)
            if code == "RATE_LIMITED":
                # Some deployments return RATE_LIMITED in a 200 body; use the body value.
                retry_after = _retry_after_value(payload, response_headers)
                if retry_after is None:
                    retry_after = DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS
                self.state.record_error(
                    self.source,
                    error,
                    now=self.state.now(),
                    cooldown_seconds=retry_after,
                    status="rate_limited",
                )
                return {"status": "rate_limited", "retry_after": retry_after, "error": error}
            return {"status": "failed", "error": error}


class SocialTapClient(_BaseClient):
    source = "socialtap"

    def __init__(
        self,
        state: CaptionAPIState,
        *,
        base_url: str = SOCIALTAP_BASE_URL,
        path: str = SOCIALTAP_TRANSCRIPT_PATH,
        **kwargs: Any,
    ):
        super().__init__(state, **kwargs)
        self.base_url = base_url.rstrip("/")
        self.path = path

    def transcript_url(self, video_id: str, *, lang: str = "en") -> str:
        query = urllib.parse.urlencode({"url": video_id, "lang": lang})
        return f"{self.base_url}{self.path}?{query}"

    def fetch(self, video_id: str, *, lang: str = "en", duration: float | None = None) -> dict[str, Any]:
        now = self.state.now()
        ok, reason = self.state.reserve(self.source, now)
        if not ok:
            return self._limited(reason)
        url = self.transcript_url(video_id, lang=lang)
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        try:
            status, response_headers, response_body = self._call("GET", url, headers, None)
        except CaptionAPIError as exc:
            self.state.record_error(self.source, str(exc), now=self.state.now(), status="network")
            return {"status": "failed", "error": str(exc)}
        payload = _decode_json(response_body)
        if int(status) == 429:
            retry_after = _retry_after_value(payload, response_headers)
            if retry_after is None:
                retry_after = max(0.0, (_next_utc_midnight(self.state.now()) - self.state.now()).total_seconds())
            error = f"HTTP 429 RATE_LIMITED retryAfter {retry_after:g}s"
            self.state.record_error(
                self.source,
                error,
                now=self.state.now(),
                cooldown_seconds=retry_after,
                status="rate_limited",
            )
            return {"status": "rate_limited", "retry_after": retry_after, "error": error}
        if 200 <= int(status) < 300:
            result = parse_socialtap_payload(payload, lang=lang)
            if result.get("status") == "ok":
                self.state.record_success(self.source, now=self.state.now())
                return result
            error = str(result.get("error") or "no transcript")
            self.state.record_error(self.source, error, now=self.state.now(), status="no_transcript")
            return result
        error = _error_message(payload, int(status))
        status_kind = "error"
        if "no_transcript" in error.lower() or "no transcript" in error.lower() or int(status) == 404:
            status_kind = "no_transcript"
        self.state.record_error(self.source, error, now=self.state.now(), status=status_kind)
        if status_kind == "no_transcript":
            return {"status": "no_transcript", "reason": "no_transcript", "error": error}
        return {"status": "failed", "error": error}


class PowerfetchClient(_BaseClient):
    source = "powerfetch"

    def __init__(self, state: CaptionAPIState, *, url: str = POWERFETCH_MCP_URL, **kwargs: Any):
        super().__init__(state, **kwargs)
        self.url = url
        self._request_id = 0

    def _payload(self, video_id: str, *, lang: str, part: int | None) -> bytes:
        self._request_id += 1
        arguments: dict[str, Any] = {
            "tool": POWERFETCH_TOOL,
            "input": {"video_id": video_id, "language": lang},
        }
        if part is not None and int(part) > 1:
            arguments["part"] = int(part)
        message = {
            "jsonrpc": "2.0",
            "id": self._request_id,
            "method": "tools/call",
            "params": {"name": "use_tool", "arguments": arguments},
        }
        return json.dumps(message, ensure_ascii=False).encode("utf-8")

    def _fetch_part(self, video_id: str, *, lang: str, part: int) -> dict[str, Any]:
        now = self.state.now()
        ok, reason = self.state.reserve(self.source, now)
        if not ok:
            return self._limited(reason)
        body = self._payload(video_id, lang=lang, part=part)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": USER_AGENT,
        }
        try:
            status, response_headers, response_body = self._call("POST", self.url, headers, body)
        except CaptionAPIError as exc:
            self.state.record_error(self.source, str(exc), now=self.state.now(), status="network")
            return {"status": "failed", "error": str(exc)}
        if int(status) == 429:
            payload = _decode_json(response_body)
            retry_after = _retry_after_value(payload, response_headers)
            if retry_after is None:
                retry_after = DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS
            error = f"HTTP 429 RATE_LIMITED retryAfter {retry_after:g}s"
            self.state.record_error(
                self.source,
                error,
                now=self.state.now(),
                cooldown_seconds=retry_after,
                status="rate_limited",
            )
            return {"status": "rate_limited", "retry_after": retry_after, "error": error}
        if not (200 <= int(status) < 300):
            error = _error_message(_decode_json(response_body), int(status))
            self.state.record_error(self.source, error, now=self.state.now(), status="error")
            return {"status": "failed", "error": error}
        try:
            text = _parse_powerfetch_sse(response_body)
        except CaptionAPIError as exc:
            error = str(exc)
            status_kind = "error"
            if "rate limit" in error.lower() or "too many" in error.lower():
                retry_after = DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS
                self.state.record_error(
                    self.source,
                    error,
                    now=self.state.now(),
                    cooldown_seconds=retry_after,
                    status="rate_limited",
                )
                return {"status": "rate_limited", "retry_after": retry_after, "error": error}
            self.state.record_error(self.source, error, now=self.state.now(), status=status_kind)
            return {"status": "failed", "error": error}
        if not text.strip():
            error = "empty Powerfetch transcript"
            self.state.record_error(self.source, error, now=self.state.now(), status="no_transcript")
            return {"status": "no_transcript", "reason": "no_captions", "error": error}
        if is_powerfetch_no_transcript(text):
            error = _clean_text(text)[:300]
            lowered = error.lower().replace("-", " ")
            reason = "audio_only" if "audio only" in lowered else "no_captions"
            self.state.record_error(self.source, error, now=self.state.now(), status="no_transcript")
            return {"status": "no_transcript", "reason": reason, "error": error}
        parsed = _parse_powerfetch_part(text)
        return {"status": "ok", "text": text, "parsed": parsed}

    def fetch(self, video_id: str, *, lang: str = "en", duration: float | None = None) -> dict[str, Any]:
        part_no = 1
        total_parts = 1
        parts: list[dict[str, Any]] = []
        while part_no <= total_parts:
            if part_no > POWERFETCH_MAX_PARTS:
                error = f"Powerfetch transcript has more than {POWERFETCH_MAX_PARTS} parts"
                self.state.record_error(self.source, error, now=self.state.now(), status="error")
                return {"status": "failed", "error": error}
            response = self._fetch_part(video_id, lang=lang, part=part_no)
            if response.get("status") != "ok":
                if part_no == 1:
                    return response
                # Part 1 was already fetched; the remaining transcript could not be joined.
                error = f"part {part_no}/{total_parts}: {response.get('error') or response.get('status')}"
                self.state.record_error(self.source, error, now=self.state.now(), status=str(response.get("status")))
                return {
                    "status": "rate_limited" if response.get("status") == "rate_limited" else "limited",
                    "reason": response.get("reason"),
                    "retry_after": response.get("retry_after"),
                    "error": error,
                    "partial": True,
                }
            parsed = response.get("parsed") or {}
            parts.append(parsed)
            reported_total = parsed.get("total_parts")
            if reported_total:
                total_parts = int(reported_total)
            reported_part = parsed.get("part")
            if reported_part and int(reported_part) != part_no:
                # Trust the server's part numbering and stop to avoid an endless loop.
                break
            part_no += 1
        result = combine_powerfetch_parts(parts, lang=lang, duration=duration)
        if result.get("status") == "ok":
            self.state.record_success(self.source, now=self.state.now())
            return result
        error = str(result.get("error") or "no transcript")
        self.state.record_error(self.source, error, now=self.state.now(), status="no_transcript")
        return result


# --------------------------------------------------------------------------- source layer


def route_order() -> list[str]:
    """Full route order: keyless free APIs first, then the existing routes."""
    return list(ROUTE_ORDER)


def route_order_by_remaining(
    state: CaptionAPIState,
    now: Any | None = None,
    sources: Iterable[str] | None = None,
) -> list[str]:
    """Caption source order: most remaining daily quota first (stable tie-break by default order)."""
    moment = now if now is not None else state.now()
    candidates = tuple(sources) if sources is not None else CAPTION_API_ORDER
    remaining: dict[str, int] = {}
    for source in candidates:
        summary = state.source_summary(source, moment)
        remaining[source] = int(summary.get("remaining", {}).get("day") or 0)
    order_index = {source: index for index, source in enumerate(CAPTION_API_ORDER)}
    return sorted(candidates, key=lambda source: (-remaining[source], order_index.get(source, 99)))


class FreeAPIClient(_BaseClient):
    """Last-resort freeapi.pro/transcribe link transcriber (small daily cap)."""

    source = "freeapi"

    def __init__(self, state: CaptionAPIState, *, url: str = FREEAPI_URL, **kwargs: Any):
        super().__init__(state, **kwargs)
        self.url = url

    def fetch(self, video_id: str, *, lang: str = "en", duration: float | None = None) -> dict[str, Any]:
        now = self.state.now()
        ok, reason = self.state.reserve(self.source, now)
        if not ok:
            return self._limited(reason)
        watch_url = YOUTUBE_WATCH_URL.format(video_id=video_id)
        body = json.dumps({"youtube": watch_url}, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        try:
            status, response_headers, response_body = self._call("POST", self.url, headers, body)
        except CaptionAPIError as exc:
            self.state.record_error(self.source, str(exc), now=self.state.now(), status="network")
            return {"status": "failed", "error": str(exc)}
        payload = _decode_json(response_body)
        if int(status) == 429:
            retry_after = _retry_after_value(payload, response_headers)
            if retry_after is None:
                retry_after = DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS
            error = f"HTTP 429 RATE_LIMITED retryAfter {retry_after:g}s"
            self.state.record_error(
                self.source,
                error,
                now=self.state.now(),
                cooldown_seconds=retry_after,
                status="rate_limited",
            )
            return {"status": "rate_limited", "retry_after": retry_after, "error": error}
        if not (200 <= int(status) < 300):
            error = f"HTTP {status}: {_error_message(payload, int(status))}"
            self.state.record_error(self.source, error, now=self.state.now(), status="error")
            return {"status": "failed", "error": error}
        if not isinstance(payload, dict):
            error = f"HTTP {status}: invalid JSON from freeapi.pro"
            self.state.record_error(self.source, error, now=self.state.now(), status="protocol")
            return {"status": "failed", "error": error}
        result = parse_freeapi_payload(payload, lang=lang, duration=duration)
        if result.get("status") == "ok":
            self.state.record_success(self.source, now=self.state.now())
            return result
        error = str(result.get("error") or result.get("reason") or "no transcript")
        self.state.record_error(self.source, error, now=self.state.now(), status="no_transcript")
        return result


class FreeCaptionRouter:
    """Try the four keyless caption/transcription APIs in fixed order, then fall back."""

    def __init__(
        self,
        data_dir: str | Path,
        *,
        state: CaptionAPIState | None = None,
        transport: Transport | None = None,
        sleep: Sleep = time.sleep,
        now_fn: NowFn | None = None,
        timeout: float = CAPTION_API_TIMEOUT_SECONDS,
        log: Logger | None = None,
        order_by_remaining: bool = False,
        wait_for_minute: bool = True,
        wait_for_cooldown: bool = False,
        max_total_wait_seconds: float | None = None,
        max_single_wait_seconds: float = COOLDOWN_MAX_SINGLE_WAIT_SECONDS,
        sources: Iterable[str] | None = None,
    ):
        self.data_dir = Path(data_dir)
        self.state = state or CaptionAPIState(self.data_dir, now_fn=now_fn)
        self.transport = transport or _urllib_transport
        self.sleep = sleep
        self.log: Logger = log or (lambda msg: None)
        self.order_by_remaining = bool(order_by_remaining)
        self.wait_for_minute = bool(wait_for_minute)
        self.wait_for_cooldown = bool(wait_for_cooldown)
        self.max_total_wait_seconds = float(
            ROUTER_MAX_TOTAL_WAIT_SECONDS
            if max_total_wait_seconds is None
            else max_total_wait_seconds
        )
        self.max_single_wait_seconds = float(max_single_wait_seconds)
        chosen: list[str] = []
        for source in (sources if sources is not None else CAPTION_API_ORDER):
            source = str(source)
            if source not in CAPTION_API_ORDER:
                raise ValueError(f"unknown free caption source: {source}")
            if source not in chosen:
                chosen.append(source)
        self.sources = tuple(chosen)
        self._waited_seconds = 0.0
        common = {
            "transport": self.transport,
            "sleep": sleep,
            "timeout": timeout,
            "log": self.log,
        }
        self.clients: dict[str, _BaseClient] = {
            "transcribeyoutube": TranscribeYouTubeClient(self.state, **common),
            "socialtap": SocialTapClient(self.state, **common),
            "powerfetch": PowerfetchClient(self.state, **common),
            "freeapi": FreeAPIClient(self.state, **common),
        }

    @property
    def waited_seconds(self) -> float:
        return float(self._waited_seconds)

    def _cooldown_wait_seconds(self, result: dict[str, Any]) -> float | None:
        status = str(result.get("status") or "")
        if status == "rate_limited":
            retry_after = result.get("retry_after")
            if retry_after is None:
                retry_after = DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS
            try:
                return max(0.0, float(retry_after))
            except (TypeError, ValueError):
                return DEFAULT_RATE_LIMIT_COOLDOWN_SECONDS
        if status == "limited":
            reason = str(result.get("reason") or "")
            if reason.startswith("cooldown_until:"):
                until = parse_utc(reason.split(":", 1)[1])
                if until is not None:
                    return max(0.0, (until - self.state.now()).total_seconds())
        return None

    def try_video(
        self,
        video_id: str,
        *,
        lang: str = "en",
        duration: float | None = None,
    ) -> dict[str, Any]:
        attempts: list[dict[str, Any]] = []
        wait_budget_spent = False
        order = (
            route_order_by_remaining(self.state, sources=self.sources)
            if self.order_by_remaining
            else list(self.sources)
        )
        for source in order:
            while True:
                if self.wait_for_minute:
                    wait = self.state.minute_wait_seconds(source, self.state.now())
                    if wait > 0:
                        wait = min(float(wait), self.max_single_wait_seconds)
                        if self._waited_seconds + wait <= self.max_total_wait_seconds:
                            total_after = self._waited_seconds + wait
                            self.log(
                                f"[free-caption-apis:{source}] {video_id}: minute limit reached; "
                                f"waiting {wait:.1f}s before retry "
                                f"(total wait {total_after:.1f}/{self.max_total_wait_seconds:.1f}s)"
                            )
                            self.sleep(wait)
                            self._waited_seconds += wait
                            self.log(
                                f"[free-caption-apis:{source}] {video_id}: retrying {source} after {wait:.1f}s"
                            )
                result = self.clients[source].fetch(video_id, lang=lang, duration=duration)
                result["source"] = source
                result["route"] = source
                attempts.append(
                    {
                        "source": source,
                        "status": result.get("status"),
                        "error": result.get("error"),
                        "reason": result.get("reason"),
                        "retry_after": result.get("retry_after"),
                    }
                )
                if result.get("status") == "ok":
                    result["attempts"] = attempts
                    return result
                cooldown_wait = self._cooldown_wait_seconds(result) if self.wait_for_cooldown else None
                if cooldown_wait is not None and cooldown_wait > 0:
                    wait = min(cooldown_wait, self.max_single_wait_seconds)
                    remaining_budget = self.max_total_wait_seconds - self._waited_seconds
                    if wait > 0 and wait <= remaining_budget:
                        total_after = self._waited_seconds + wait
                        self.log(
                            f"[free-caption-apis:{source}] {video_id}: rate limited "
                            f"(wait {cooldown_wait:.1f}s, capped to {wait:.1f}s); "
                            f"waiting {wait:.1f}s before retry "
                            f"(total wait {total_after:.1f}/{self.max_total_wait_seconds:.1f}s)"
                        )
                        self.sleep(wait)
                        self._waited_seconds += wait
                        self.log(
                            f"[free-caption-apis:{source}] {video_id}: retrying {source} after {wait:.1f}s"
                        )
                        continue
                    self.log(
                        f"[free-caption-apis:{source}] {video_id}: cooldown wait "
                        f"{cooldown_wait:.1f}s exceeds wait budget "
                        f"({remaining_budget:.1f}s left); stopping free caption retries"
                    )
                    wait_budget_spent = True
                    break
                self.log(
                    f"[free-caption-apis:{source}] {video_id}: {result.get('status')}"
                    + (f" ({result.get('error')})" if result.get("error") else "")
                )
                break
            if wait_budget_spent:
                break
        statuses = [str(item.get("status") or "") for item in attempts]
        if statuses and all(status in ("limited", "rate_limited") for status in statuses):
            if wait_budget_spent:
                exhausted_reason = "wait_budget_spent"
            else:
                limited_reasons = [
                    str(item.get("reason") or "")
                    for item in attempts
                    if item.get("status") == "limited"
                ]
                has_rate_limited = any(
                    item.get("status") == "rate_limited" for item in attempts
                )
                if (
                    limited_reasons
                    and all(reason.startswith("day_limit") for reason in limited_reasons)
                    and not has_rate_limited
                ):
                    exhausted_reason = "all_sources_day_limit"
                else:
                    exhausted_reason = "all_sources_unavailable"
            return {
                "status": "exhausted",
                "reason": exhausted_reason,
                "attempts": attempts,
                "fallback_route": None,
            }
        if any(status == "failed" for status in statuses):
            final_status = "failed"
            final_reason = "existing_routes"
        elif any(status == "no_transcript" for status in statuses):
            final_status = "no_transcript"
            reasons = [
                str(item.get("reason") or "").lower().replace("-", "_")
                for item in attempts
                if item.get("status") == "no_transcript"
            ]
            final_reason = "audio_only" if any("audio_only" in value for value in reasons) else "no_captions"
        else:
            final_status = "exhausted"
            final_reason = "existing_routes"
        return {
            "status": final_status,
            "reason": final_reason,
            "attempts": attempts,
            "fallback_route": "existing",
        }
