"""TubeAlfred transcript fallback and credit ledger.

TubeAlfred (https://tubealfred.com/docs) is a read-only YouTube REST API that
returns transcripts from cloud IPs where yt-dlp is blocked.  Auth is a bearer
API key from the ``TUBEALFRED_API_KEY`` environment variable.

Cost model (https://tubealfred.com/pricing.md):
- available transcript: 1 credit
- unavailable transcript (no captions): 0 credits
- validation / auth / rate-limit / server errors: 0 credits

The free plan has 50 credits per month, so every call goes through a
``TubeAlfredBudget`` backed by the git-tracked ledger
``data/youtube/tubealfred_usage.json``: a per-run cap, a monthly cap (UTC
calendar month) and a hard stop once the cap is reached.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .constants import (
    TUBEALFRED_API_KEY_ENV,
    TUBEALFRED_BACKOFF_BASE,
    TUBEALFRED_BACKOFF_MAX,
    TUBEALFRED_BASE_URL,
    TUBEALFRED_DEFAULT_MONTHLY_CAP,
    TUBEALFRED_MAX_RETRIES,
    TUBEALFRED_TIMEOUT_SECONDS,
    TUBEALFRED_TRANSCRIPT_PATH,
    TUBEALFRED_USAGE_FILENAME,
    USER_AGENT,
)
from .transcript import normalize_language
from .util import atomic_write_json, to_utc_iso, utcnow, utcnow_iso

Logger = Callable[[str], None]
Transport = Callable[[str, dict[str, str], float], tuple[int, dict[str, str], bytes]]

# Tried in this order on a single video by the runner: yt-dlp, then TubeAlfred, then whisper.
SOURCES = ("auto", "ytdlp", "tubealfred", "whisper")

# Errors that will not get better by retrying the same request.
NON_RETRYABLE_KINDS = ("auth", "credits", "forbidden", "not_found", "client", "protocol")
# Errors that stop TubeAlfred for the rest of the run (configuration / wallet problems).
STOP_KINDS = ("auth", "credits", "forbidden")

LANGS_FOR_REQUEST = ("en", "zh-Hans", "zh-Hant")


class TubeAlfredError(RuntimeError):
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
    """Map an HTTP status code to an error kind."""
    if status == 401:
        return "auth"
    if status == 402:
        return "credits"
    if status == 403:
        return "forbidden"
    if status == 404:
        return "not_found"
    if status == 429:
        return "rate_limited"
    if status >= 500:
        return "server"
    return "client"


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


def _error_message(body: bytes, status: int) -> str:
    text = body.decode("utf-8", errors="replace").strip() if body else ""
    if text:
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
        if isinstance(payload, dict) and payload.get("message"):
            return str(payload["message"])[:300]
        return text[:300]
    return f"HTTP {status}"


def _to_seconds(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value) / 1000.0
    except (TypeError, ValueError):
        return None


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes")
    return bool(value)


def parse_transcript_payload(payload: Any, *, video_id: str | None = None) -> dict:
    """Map a TubeAlfred ``transcript/fast`` response to an internal result.

    Returns one of:
    - ``{"result": "transcript", "text", "segments", "language", "language_code",
       "is_auto_generated", "source": "manual"|"auto", ...}``
    - ``{"result": "no_captions", "reason": ...}`` (unavailable or empty result; 0 credits)
    """
    if not isinstance(payload, dict) or str(payload.get("status") or "") != "success":
        raise TubeAlfredError("protocol", "TubeAlfred response has no success envelope")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise TubeAlfredError("protocol", "TubeAlfred response data is not an object")

    availability = data.get("availability")
    if not isinstance(availability, dict):
        availability = payload.get("availability") if isinstance(payload.get("availability"), dict) else {}
    avail_status = str(availability.get("status") or "").strip().lower()
    reason = str(availability.get("reason") or "").strip().lower()

    language_code = str(data.get("language_code") or "").strip() or None
    language = normalize_language(language_code) if language_code else None
    is_auto = _as_bool(data.get("is_auto_generated"))
    resolved_video_id = str(data.get("video_id") or video_id or "").strip() or None

    if avail_status == "unavailable" or "no_caption" in reason:
        return {
            "result": "no_captions",
            "reason": reason or "no_captions",
            "video_id": resolved_video_id,
            "language": language,
            "language_code": language_code,
            "is_auto_generated": is_auto,
        }

    raw_segments = data.get("transcript")
    if raw_segments is None:
        raw_segments = data.get("segments")
    segments: list[dict] = []
    if isinstance(raw_segments, list):
        for item in raw_segments:
            if not isinstance(item, dict):
                continue
            text = " ".join(str(item.get("text") or "").split())
            if not text:
                continue
            start = _to_seconds(item.get("start_ms"))
            end = _to_seconds(item.get("end_ms"))
            if start is None:
                start = segments[-1]["end"] if segments else 0.0
            if end is None or end < start:
                end = start
            segments.append({"start": round(start, 3), "end": round(end, 3), "text": text})

    text = " ".join(str(data.get("transcript_only_text") or "").split())
    if not text and isinstance(raw_segments, str):
        text = " ".join(raw_segments.split())
    if not text and segments:
        text = " ".join(seg["text"] for seg in segments)

    if not segments and not text:
        # Empty transcript: TubeAlfred does not charge for this.
        return {
            "result": "no_captions",
            "reason": reason or "no_captions",
            "video_id": resolved_video_id,
            "language": language,
            "language_code": language_code,
            "is_auto_generated": is_auto,
        }
    if not segments:
        segments = [{"start": 0.0, "end": 0.0, "text": text}]

    return {
        "result": "transcript",
        "video_id": resolved_video_id,
        "text": text,
        "segments": segments,
        "language": language,
        "language_code": language_code,
        "is_auto_generated": is_auto,
        "source": "auto" if is_auto else "manual",
    }


def _urllib_get(url: str, headers: dict[str, str], timeout: float) -> tuple[int, dict[str, str], bytes]:
    """Default HTTP transport: one GET with urllib; HTTP errors are returned, not raised."""
    request = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return (
                int(response.status),
                {str(k).lower(): str(v) for k, v in response.headers.items()},
                response.read(),
            )
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read() or b""
        except Exception:  # noqa: BLE001
            body = b""
        response_headers = {str(k).lower(): str(v) for k, v in (exc.headers.items() if exc.headers else [])}
        return int(exc.code), response_headers, body
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise TubeAlfredError("network", f"TubeAlfred request failed: {exc}") from exc


class TubeAlfredClient:
    """Minimal REST client for the transcript endpoint (injectable transport for tests)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = TUBEALFRED_BASE_URL,
        timeout: float = TUBEALFRED_TIMEOUT_SECONDS,
        max_retries: int = TUBEALFRED_MAX_RETRIES,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        log: Logger | None = None,
    ):
        self.api_key = (api_key if api_key is not None else os.environ.get(TUBEALFRED_API_KEY_ENV, "")).strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = float(timeout)
        self.max_retries = max(0, int(max_retries))
        self.transport: Transport = transport or _urllib_get
        self.sleep = sleep
        self.log: Logger = log or (lambda msg: None)

    def transcript_url(self, video_id: str, *, language: str | None = None) -> str:
        path = TUBEALFRED_TRANSCRIPT_PATH.format(video_id=urllib.parse.quote(str(video_id), safe=""))
        url = f"{self.base_url}{path}"
        if language:
            url += "?" + urllib.parse.urlencode({"language": language})
        return url

    def fetch_transcript(self, video_id: str, *, language: str | None = None) -> dict:
        """Fetch one transcript. Returns a ``parse_transcript_payload`` result.

        Retries 429 (honouring Retry-After), 5xx and network errors with
        exponential backoff.  401/402/403/404/4xx raise immediately (free).
        """
        if not self.api_key:
            raise TubeAlfredError("auth", "TUBEALFRED_API_KEY is not set")
        url = self.transcript_url(video_id, language=language)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        attempts = self.max_retries + 1
        last_error: TubeAlfredError | None = None
        for attempt in range(1, attempts + 1):
            try:
                status, response_headers, body = self.transport(url, headers, self.timeout)
            except TubeAlfredError as exc:
                if exc.kind != "network":
                    raise
                last_error = exc
            except Exception as exc:  # noqa: BLE001 - any transport failure is a network error
                last_error = TubeAlfredError("network", f"TubeAlfred request failed: {exc}")
            else:
                if 200 <= int(status) < 300:
                    try:
                        payload = json.loads(body.decode("utf-8", errors="replace"))
                    except ValueError as exc:
                        raise TubeAlfredError("protocol", f"invalid JSON from TubeAlfred: {exc}", status=int(status)) from exc
                    return parse_transcript_payload(payload, video_id=video_id)
                kind = classify_http_status(int(status))
                error = TubeAlfredError(
                    kind,
                    _error_message(body, int(status)),
                    status=int(status),
                    retry_after=_retry_after_seconds(response_headers),
                )
                if kind in NON_RETRYABLE_KINDS:
                    raise error
                last_error = error
            if attempt >= attempts:
                break
            delay = last_error.retry_after if (last_error is not None and last_error.retry_after is not None) else None
            if delay is None:
                delay = min(TUBEALFRED_BACKOFF_MAX, TUBEALFRED_BACKOFF_BASE * (2 ** (attempt - 1)))
            self.log(
                f"[tubealfred] {video_id}: {last_error.kind} (HTTP {last_error.status or 'n/a'}); "
                f"retry {attempt}/{attempts - 1} in {delay:.0f}s"
            )
            self.sleep(delay)
        if last_error is None:  # pragma: no cover - loop always sets an error before breaking
            last_error = TubeAlfredError("network", "TubeAlfred request failed")
        raise last_error


# --------------------------------------------------------------------------- credit ledger


def usage_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / TUBEALFRED_USAGE_FILENAME


def month_key(moment: datetime | None = None) -> str:
    """Ledger bucket: UTC calendar month (conservative vs. signup-anniversary resets)."""
    return (moment or utcnow()).strftime("%Y-%m")


def _empty_counts() -> dict:
    return {"credits_spent": 0, "transcripts": 0, "no_captions": 0, "errors": 0, "requests": 0, "runs": 0}


def load_usage(data_dir: str | Path) -> dict:
    """Load the TubeAlfred credit ledger (empty ledger when the file does not exist)."""
    path = usage_path(data_dir)
    usage: dict = {
        "schema": "TubeAlfred credit ledger: 1 credit per available transcript, 0 for unavailable transcripts (no_captions); buckets are UTC calendar months.",
        "updated_at": None,
        "monthly_cap": TUBEALFRED_DEFAULT_MONTHLY_CAP,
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
    months = raw.get("months")
    usage["months"] = months if isinstance(months, dict) else {}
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


class TubeAlfredBudget:
    """Per-run credit guard backed by the monthly ledger.

    Hard stops:
    - ``max_credits`` (run cap, ``--tubealfred-max-credits``; 0 disables the source)
    - ``monthly_cap`` (``--tubealfred-monthly-cap``, default 50) against the ledger
    """

    def __init__(
        self,
        data_dir: str | Path,
        *,
        max_credits: int,
        monthly_cap: int = TUBEALFRED_DEFAULT_MONTHLY_CAP,
        now: datetime | None = None,
        log: Logger | None = None,
    ):
        self.data_dir = Path(data_dir)
        self.max_credits = max(0, int(max_credits))
        self.monthly_cap = max(0, int(monthly_cap))
        self.month = month_key(now)
        self.started_at = utcnow_iso()
        self.usage = load_usage(self.data_dir)
        self.month_counts = self._ensure_month()
        self.run_credits = 0
        self.run_transcripts = 0
        self.run_no_captions = 0
        self.run_errors = 0
        self.run_requests = 0
        self.stop_reason = ""
        self.log: Logger = log or (lambda msg: None)

    def _ensure_month(self) -> dict:
        months = self.usage.setdefault("months", {})
        counts = months.get(self.month)
        if not isinstance(counts, dict):
            counts = {**_empty_counts(), "last_run_at": None}
            months[self.month] = counts
        for key in _empty_counts():
            counts[key] = int(counts.get(key) or 0)
        counts.setdefault("last_run_at", None)
        return counts

    @property
    def month_spent(self) -> int:
        return int(self.month_counts.get("credits_spent") or 0)

    @property
    def month_remaining(self) -> int:
        return max(0, self.monthly_cap - self.month_spent)

    @property
    def run_remaining(self) -> int:
        return max(0, min(self.max_credits - self.run_credits, self.month_remaining))

    def check(self) -> str | None:
        """Return why no further credit can be spent now, or None when a request is allowed."""
        if self.max_credits <= 0:
            return "max_credits_zero"
        if self.month_remaining <= 0:
            return "monthly_cap"
        if self.run_credits >= self.max_credits:
            return "run_cap"
        return None

    def can_spend(self) -> bool:
        return self.check() is None

    def note_request(self) -> None:
        """Count one transcript request (charged only if a transcript comes back)."""
        self.run_requests += 1
        self.month_counts["requests"] = int(self.month_counts.get("requests") or 0) + 1

    def record_transcript(self) -> None:
        """An available transcript was returned: 1 credit."""
        self.run_credits += 1
        self.run_transcripts += 1
        self.month_counts["credits_spent"] = self.month_spent + 1
        self.month_counts["transcripts"] = int(self.month_counts.get("transcripts") or 0) + 1
        self.save()

    def record_no_captions(self) -> None:
        """Unavailable transcript (no captions): 0 credits."""
        self.run_no_captions += 1
        self.month_counts["no_captions"] = int(self.month_counts.get("no_captions") or 0) + 1

    def record_error(self) -> None:
        """Failed request (4xx/5xx/network): 0 credits."""
        self.run_errors += 1
        self.month_counts["errors"] = int(self.month_counts.get("errors") or 0) + 1

    def save(self) -> Path:
        self.usage["monthly_cap"] = self.monthly_cap
        return save_usage(self.data_dir, self.usage)

    def summary(self) -> dict:
        return {
            "enabled": self.max_credits > 0,
            "month": self.month,
            "max_credits": self.max_credits,
            "monthly_cap": self.monthly_cap,
            "credits_spent": self.run_credits,
            "credits_spent_this_month": self.month_spent,
            "monthly_remaining": self.month_remaining,
            "run_remaining": self.run_remaining,
            "transcripts": self.run_transcripts,
            "no_captions": self.run_no_captions,
            "errors": self.run_errors,
            "requests": self.run_requests,
            "stop_reason": self.stop_reason,
        }

    def finish(self) -> dict:
        """Close the run: update month/totals/last_run in the ledger and return the summary."""
        finished_at = utcnow_iso()
        self.month_counts["runs"] = int(self.month_counts.get("runs") or 0) + 1
        self.month_counts["last_run_at"] = finished_at
        totals = _empty_counts()
        for counts in (self.usage.get("months") or {}).values():
            if not isinstance(counts, dict):
                continue
            for key in totals:
                totals[key] += int(counts.get(key) or 0)
        self.usage["totals"] = totals
        info = self.summary()
        info["month"] = self.month
        info["started_at"] = self.started_at
        info["finished_at"] = finished_at
        self.usage["last_run"] = info
        self.save()
        return info
