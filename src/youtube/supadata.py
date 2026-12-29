"""Supadata AI transcript generation fallback and credit ledger.

Used only for videos the Apify actor reports as ``TranscriptsDisabled`` (captions
off): Apify's error row is free, Supadata generates the transcript with AI.

    GET https://api.supadata.ai/v1/transcript?url=<encoded watch URL>&text=true&mode=generate
    x-api-key: $SUPADATA_API_KEY

The API answers with the transcript directly (HTTP 200: ``content``, ``lang``)
or with a job id (HTTP 202: ``{"jobId": ...}``) that is polled at
``GET /v1/transcript/<jobId>`` until ``status`` is ``completed`` or ``failed``.

Cost: 2 credits per minute of generated video (100 credits per month on the
free plan).  The ``x-billable-requests`` response header carries the credit
amount when present; otherwise the cost is estimated from the video duration.
Every request goes through a ``SupadataBudget`` backed by the git-tracked
ledger ``data/youtube/supadata_usage.json`` (per-run cap
``--supadata-max-credits``, monthly cap ``--supadata-monthly-cap``).
"""

from __future__ import annotations

import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .constants import (
    SUPADATA_API_KEY_ENV,
    SUPADATA_BACKOFF_BASE,
    SUPADATA_BACKOFF_MAX,
    SUPADATA_BASE_URL,
    SUPADATA_CREDITS_PER_MINUTE,
    SUPADATA_DEFAULT_MONTHLY_CAP,
    SUPADATA_MAX_RETRIES,
    SUPADATA_MIN_REQUEST_INTERVAL,
    SUPADATA_POLL_INTERVAL_SECONDS,
    SUPADATA_POLL_MAX_ATTEMPTS,
    SUPADATA_POLL_TIMEOUT_SECONDS,
    SUPADATA_RATE_LIMIT_BACKOFF,
    SUPADATA_TIMEOUT_SECONDS,
    SUPADATA_TRANSCRIPT_PATH,
    SUPADATA_UNKNOWN_DURATION_ESTIMATE,
    SUPADATA_USAGE_FILENAME,
    USER_AGENT,
    YOUTUBE_WATCH_URL,
)
from .transcript import normalize_language
from .util import atomic_write_json, utcnow, utcnow_iso

Logger = Callable[[str], None]
# (method, url, headers, body, timeout) -> (status, lower-case headers, body bytes)
Transport = Callable[[str, str, dict[str, str], bytes | None, float], tuple[int, dict[str, str], bytes]]

NON_RETRYABLE_KINDS = ("auth", "credits", "forbidden", "limit", "not_found", "client", "protocol", "job_failed", "timeout")
RETRYABLE_KINDS = ("server", "network")
# Errors that stop Supadata for the rest of the run (key / plan quota problems).
STOP_KINDS = ("auth", "credits", "forbidden", "limit")

# CJK ideographs, kana, hangul, CJK punctuation and full-width forms.
_CJK_RANGE = r"\u3000-\u303f\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef"
_CJK_SPACE_RE = re.compile(rf"(?<=[{_CJK_RANGE}])[ \t]+(?=[{_CJK_RANGE}])")
_CJK_CHAR_RE = re.compile(rf"[{_CJK_RANGE}]")
# Two or more short ALL-CAPS tokens separated by single spaces, e.g. "M AC D" or "A I".
_ACRONYM_RUN_RE = re.compile(r"(?<![A-Za-z])([A-Z]{1,3}(?: [A-Z]{1,3})+)(?![A-Za-z])")
_ENGLISH_PHRASES = {"I AM A", "I AM", "A I AM", "I A"}


def estimate_credits(duration_seconds: float | int | None) -> int:
    """Estimated Supadata credits for one generated transcript: 2 credits per minute."""
    try:
        duration = float(duration_seconds) if duration_seconds is not None else 0.0
    except (TypeError, ValueError):
        duration = 0.0
    if duration <= 0:
        return int(SUPADATA_UNKNOWN_DURATION_ESTIMATE)
    return max(1, int(math.ceil(SUPADATA_CREDITS_PER_MINUTE * duration / 60.0)))


def _near_cjk(text: str, start: int, end: int) -> bool:
    """True when the nearest non-space character before or after the match is CJK."""
    i = start - 1
    while i >= 0 and text[i] in " \t":
        i -= 1
    if i >= 0 and _CJK_CHAR_RE.match(text[i]):
        return True
    j = end
    while j < len(text) and text[j] in " \t":
        j += 1
    return j < len(text) and bool(_CJK_CHAR_RE.match(text[j]))


def clean_supadata_text(text: str | None, *, lang: str | None = None) -> str:
    """Clean Supadata text: remove the spaces Supadata puts between CJK characters
    and join split Latin acronyms ("M AC D" -> "MACD") in CJK context."""
    if not text:
        return ""
    cleaned = str(text).replace("\r\n", "\n").replace("\r", "\n")
    previous = None
    while previous != cleaned:
        previous = cleaned
        cleaned = _CJK_SPACE_RE.sub("", cleaned)
    cjk_lang = str(lang or "").strip().lower().startswith(("zh", "ja", "ko"))

    def _join_run(match: re.Match) -> str:
        run = match.group(1)
        tokens = run.split(" ")
        if not any(len(token) == 1 for token in tokens):
            return run  # plain English words / already joined acronyms
        if run in _ENGLISH_PHRASES:
            return run
        if not (cjk_lang or _near_cjk(cleaned, match.start(1), match.end(1))):
            return run
        return "".join(tokens)

    cleaned = _ACRONYM_RUN_RE.sub(_join_run, cleaned)
    lines = [" ".join(line.split()) for line in cleaned.split("\n")]
    return "\n".join(line for line in lines if line).strip()


def classify_http_status(status: int) -> str:
    if status == 400:
        return "client"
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
    if status == 408:
        return "timeout"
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


def _billed_credits(headers: dict[str, str] | None) -> int | None:
    """Credits reported by the ``x-billable-requests`` response header, when present."""
    if not headers:
        return None
    for key, value in headers.items():
        if str(key).lower() == "x-billable-requests":
            try:
                return max(0, int(float(str(value).strip())))
            except ValueError:
                return None
    return None


def is_rate_limit_response(body: bytes) -> bool:
    """True for a 429 caused by the request-rate limit (retry later), False for quota
    exhaustion (``Plan usage limit was exceeded.`` / ``upgradeUrl``) and unknown bodies."""
    text = body.decode("utf-8", errors="replace").strip() if body else ""
    payload: Any = None
    if text:
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
    if isinstance(payload, dict):
        if payload.get("upgradeUrl"):
            return False
        details = " ".join(str(payload.get(key) or "") for key in ("details", "message")).lower()
    else:
        details = text.lower()
    if any(word in details for word in ("plan usage", "quota", "monthly")):
        return False
    return "rate limit" in details or "too many requests" in details


def _error_message(body: bytes, status: int) -> str:
    text = body.decode("utf-8", errors="replace").strip() if body else ""
    if text:
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            for key in ("message", "error", "details"):
                val = payload.get(key)
                if isinstance(val, str) and val.strip():
                    return f"{val.strip()} ({payload.get('error')})"[:300] if key != "error" else val.strip()[:300]
        return text[:300]
    return f"HTTP {status}"


class SupadataError(RuntimeError):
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
        raise SupadataError("network", f"Supadata request failed: {exc}") from exc


def parse_transcript_payload(payload: Any, *, lang: str | None = None, duration_seconds: float | None = None) -> dict:
    """Map a Supadata transcript payload (200 or completed job) to an internal result."""
    if not isinstance(payload, dict):
        raise SupadataError("protocol", "Supadata response is not an object")
    raw = payload.get("content")
    lang_value = payload.get("lang") or lang
    segments: list[dict] = []
    if isinstance(raw, list):
        for chunk in raw:
            if not isinstance(chunk, dict):
                continue
            if chunk.get("lang") and not lang_value:
                lang_value = chunk.get("lang")
            text = " ".join(str(chunk.get("text") or "").split())
            if not text:
                continue
            offset = chunk.get("offset")
            duration = chunk.get("duration")
            start = float(offset) / 1000.0 if isinstance(offset, (int, float)) else 0.0
            end = start + float(duration) / 1000.0 if isinstance(duration, (int, float)) else start
            segments.append({"start": round(start, 3), "end": round(max(start, end), 3), "text": text})
        text = "\n".join(seg["text"] for seg in segments)
    else:
        text = str(raw or "")
    cleaned = clean_supadata_text(text, lang=lang_value)
    language_code = str(lang_value).strip() if lang_value else None
    language = normalize_language(language_code) if language_code else None
    if not cleaned and not segments:
        return {"result": "no_captions", "reason": "empty_content", "language": language, "language_code": language_code}
    if segments:
        for seg in segments:
            seg["text"] = clean_supadata_text(seg["text"], lang=lang_value)
    else:
        end = float(duration_seconds) if duration_seconds else 0.0
        segments = [{"start": 0.0, "end": round(end, 3), "text": cleaned}]
    return {
        "result": "transcript",
        "text": cleaned,
        "segments": segments,
        "language": language,
        "language_code": language_code,
        "is_auto_generated": True,
        "source": "auto",
    }


class SupadataClient:
    """Supadata ``/v1/transcript`` client with bounded job polling (injectable transport)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = SUPADATA_BASE_URL,
        timeout: float = SUPADATA_TIMEOUT_SECONDS,
        max_retries: int = SUPADATA_MAX_RETRIES,
        poll_interval: float = SUPADATA_POLL_INTERVAL_SECONDS,
        poll_timeout: float = SUPADATA_POLL_TIMEOUT_SECONDS,
        poll_max_attempts: int = SUPADATA_POLL_MAX_ATTEMPTS,
        min_request_interval: float = SUPADATA_MIN_REQUEST_INTERVAL,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        log: Logger | None = None,
    ):
        self.api_key = (api_key if api_key is not None else os.environ.get(SUPADATA_API_KEY_ENV, "")).strip()
        self.base_url = base_url.rstrip("/")
        self.timeout = float(timeout)
        self.max_retries = max(0, int(max_retries))
        self.poll_interval = float(poll_interval)
        self.poll_timeout = float(poll_timeout)
        self.poll_max_attempts = max(1, int(poll_max_attempts))
        self.min_request_interval = max(0.0, float(min_request_interval))
        self.transport: Transport = transport or _urllib_request
        self.sleep = sleep
        self.clock = clock
        self.log: Logger = log or (lambda msg: None)
        self._last_request_at: float | None = None

    def _throttle(self) -> None:
        """Keep at least ``min_request_interval`` seconds between HTTP requests
        (the free plan allows 1 request per second)."""
        if self.min_request_interval <= 0:
            return
        now = self.clock()
        if self._last_request_at is not None:
            wait = self.min_request_interval - (now - self._last_request_at)
            if wait > 0:
                self.sleep(wait)
        self._last_request_at = self.clock()

    def transcript_url(self, video_id: str, *, mode: str = "generate") -> str:
        query = urllib.parse.urlencode(
            {"url": YOUTUBE_WATCH_URL.format(video_id=video_id), "text": "true", "mode": mode}
        )
        return f"{self.base_url}{SUPADATA_TRANSCRIPT_PATH}?{query}"

    def job_url(self, job_id: str) -> str:
        return f"{self.base_url}{SUPADATA_TRANSCRIPT_PATH}/{urllib.parse.quote(str(job_id), safe='')}"

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.api_key, "Accept": "application/json", "User-Agent": USER_AGENT}

    def _json(self, body: bytes, status: int) -> Any:
        try:
            return json.loads(body.decode("utf-8", errors="replace"))
        except ValueError as exc:
            raise SupadataError("protocol", f"invalid JSON from Supadata: {exc}", status=status) from exc

    def _request(self, url: str, video_id: str) -> tuple[int, dict[str, str], bytes]:
        """Initial transcript GET with backoff on 5xx / network errors."""
        headers = self._headers()
        attempts = self.max_retries + 1
        last_error: SupadataError | None = None
        for attempt in range(1, attempts + 1):
            self._throttle()
            try:
                status, response_headers, body = self.transport("GET", url, headers, None, self.timeout)
            except SupadataError as exc:
                if exc.kind != "network":
                    raise
                last_error = exc
            except Exception as exc:  # noqa: BLE001 - any transport failure is a network error
                last_error = SupadataError("network", f"Supadata request failed: {exc}")
            else:
                if 200 <= int(status) < 300:
                    return int(status), response_headers, body
                kind = classify_http_status(int(status))
                error = SupadataError(
                    kind,
                    _error_message(body, int(status)),
                    status=int(status),
                    retry_after=_retry_after_seconds(response_headers),
                )
                rate_limited = int(status) == 429 and is_rate_limit_response(body)
                if kind not in RETRYABLE_KINDS and not rate_limited:
                    raise error
                last_error = error
            if attempt >= attempts:
                break
            delay = last_error.retry_after if (last_error is not None and last_error.retry_after is not None) else None
            if delay is None and last_error is not None and last_error.status == 429:
                delay = SUPADATA_RATE_LIMIT_BACKOFF
            elif delay is None:
                delay = min(SUPADATA_BACKOFF_MAX, SUPADATA_BACKOFF_BASE * (2 ** (attempt - 1)))
            self.log(
                f"[supadata] {video_id}: {last_error.kind} (HTTP {last_error.status or 'n/a'}); "
                f"retry {attempt}/{attempts - 1} in {delay:.0f}s"
            )
            self.sleep(delay)
        if last_error is None:  # pragma: no cover
            last_error = SupadataError("network", "Supadata request failed")
        raise last_error

    def fetch_transcript(self, video_id: str, *, lang: str | None = None, duration_seconds: float | None = None) -> dict:
        """Get a generated transcript for one video (200 direct, or 202 job + polling).

        Returns ``{"result": "transcript"|"no_captions", ..., "credits": int|None,
        "credits_source": "header"|"fixed_206"|None, "job_id": str|None}``.
        """
        if not self.api_key:
            raise SupadataError("auth", "SUPADATA_API_KEY is not set")
        url = self.transcript_url(video_id)
        status, response_headers, body = self._request(url, video_id)
        if status == 206:
            header_credits = _billed_credits(response_headers)
            return {
                "result": "no_captions",
                "reason": "transcript_unavailable",
                "language": None,
                "language_code": None,
                "credits": header_credits if header_credits is not None else 1,
                "credits_source": "header" if header_credits is not None else "fixed_206",
                "job_id": None,
            }
        payload = self._json(body, status)
        if not isinstance(payload, dict):
            raise SupadataError("protocol", "Supadata response is not an object", status=status)
        job_id = payload.get("jobId") or payload.get("job_id")
        if status == 202 or (job_id and "content" not in payload):
            if not job_id:
                raise SupadataError("protocol", "Supadata 202 response has no jobId", status=status)
            return self._poll_job(str(job_id), video_id, precharge=_billed_credits(response_headers), duration_seconds=duration_seconds)
        credits = _billed_credits(response_headers)
        result = parse_transcript_payload(payload, lang=lang, duration_seconds=duration_seconds)
        result["credits"] = credits
        result["credits_source"] = "header" if credits is not None else None
        result["job_id"] = None
        return result

    def _poll_job(
        self, job_id: str, video_id: str, *, precharge: int | None, duration_seconds: float | None
    ) -> dict:
        headers = self._headers()
        deadline = self.clock() + self.poll_timeout
        polls = 0
        last_status = "unknown"
        while polls < self.poll_max_attempts:
            if self.clock() >= deadline:
                break
            self.sleep(self.poll_interval)
            polls += 1
            self._throttle()
            try:
                status, _response_headers, body = self.transport("GET", self.job_url(job_id), headers, None, self.timeout)
            except SupadataError as exc:
                if exc.kind != "network":
                    raise
                last_status = "network error"
                continue
            except Exception as exc:  # noqa: BLE001
                last_status = f"network error: {exc}"
                continue
            if 200 <= int(status) < 300:
                payload = self._json(body, int(status))
                if not isinstance(payload, dict):
                    raise SupadataError("protocol", "Supadata job response is not an object", status=int(status))
                state = str(payload.get("status") or "").strip().lower()
                last_status = state or last_status
                if state == "completed":
                    result = parse_transcript_payload(payload, duration_seconds=duration_seconds)
                    result["credits"] = precharge
                    result["credits_source"] = "header" if precharge is not None else None
                    result["job_id"] = job_id
                    result["polls"] = polls
                    return result
                if state == "failed":
                    err = payload.get("error")
                    if isinstance(err, dict):
                        message = str(err.get("message") or err.get("error") or err)[:300]
                    else:
                        message = str(err or "job failed")[:300]
                    raise SupadataError("job_failed", f"Supadata job {job_id} failed: {message}", status=int(status))
                continue  # queued / active: keep polling
            kind = classify_http_status(int(status))
            if int(status) == 429 and is_rate_limit_response(body):
                last_status = "HTTP 429 rate limit"
                continue  # next poll waits poll_interval (>= 1 s)
            if kind in RETRYABLE_KINDS:
                last_status = f"HTTP {status}"
                continue
            raise SupadataError(
                kind, _error_message(body, int(status)), status=int(status), retry_after=_retry_after_seconds(_response_headers)
            )
        raise SupadataError(
            "timeout",
            f"Supadata job {job_id} for {video_id} not completed after {polls} polls "
            f"({self.poll_timeout:.0f}s timeout, last status: {last_status})",
        )


# --------------------------------------------------------------------------- credit ledger


def usage_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / SUPADATA_USAGE_FILENAME


def month_key(moment: datetime | None = None) -> str:
    """Ledger bucket: UTC calendar month."""
    return (moment or utcnow()).strftime("%Y-%m")


def _empty_counts() -> dict:
    return {"credits_spent": 0, "transcripts": 0, "no_captions": 0, "errors": 0, "requests": 0, "invocations": 0}


def load_usage(data_dir: str | Path) -> dict:
    """Load the Supadata credit ledger (empty ledger when the file does not exist)."""
    path = usage_path(data_dir)
    usage: dict = {
        "schema": (
            "Supadata credit ledger: 2 credits per minute of generated transcript "
            "(x-billable-requests header when present); buckets are UTC calendar months."
        ),
        "updated_at": None,
        "monthly_cap": SUPADATA_DEFAULT_MONTHLY_CAP,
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


class SupadataBudget:
    """Per-run credit guard backed by the monthly ledger.

    Hard stops:
    - ``max_credits`` (run cap, ``--supadata-max-credits``; 0 disables the source)
    - ``monthly_cap`` (``--supadata-monthly-cap``, default 100) against the ledger

    Before a request the estimated cost (2 credits per minute from the known
    video duration) is reserved against both caps; after the response the
    actual cost (``x-billable-requests`` header when present) settles the
    reservation.
    """

    def __init__(
        self,
        data_dir: str | Path,
        *,
        max_credits: int,
        monthly_cap: int = SUPADATA_DEFAULT_MONTHLY_CAP,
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
        self.reserved = 0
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
        if self.max_credits <= 0:
            return "max_credits_zero"
        if self.month_remaining <= 0:
            return "monthly_cap"
        if self.run_credits >= self.max_credits:
            return "run_cap"
        return None

    def can_spend(self, estimate: int | None = None) -> bool:
        return self.check_for(estimate) is None

    def check_for(self, estimate: int | None) -> str | None:
        """Return why a request with the given estimated cost is not allowed, or None."""
        base = self.check()
        if base is not None:
            return base
        cost = max(0, int(estimate or 0))
        if self.month_remaining < cost:
            return "monthly_cap"
        if self.run_credits + cost > self.max_credits:
            return "run_cap"
        return None

    def note_request(self, estimate: int) -> None:
        """Count one request and reserve its estimated credits until it settles."""
        self.run_requests += 1
        self.month_counts["requests"] = int(self.month_counts.get("requests") or 0) + 1
        self.reserved = max(0, int(estimate))

    def _settle(self, credits: int) -> None:
        amount = max(0, int(credits or 0))
        self.reserved = 0
        self.run_credits += amount
        self.month_counts["credits_spent"] = self.month_spent + amount

    def record_transcript(self, credits: int) -> None:
        self._settle(credits)
        self.run_transcripts += 1
        self.month_counts["transcripts"] = int(self.month_counts.get("transcripts") or 0) + 1
        self.save()

    def record_no_captions(self, credits: int) -> None:
        self._settle(credits)
        self.run_no_captions += 1
        self.month_counts["no_captions"] = int(self.month_counts.get("no_captions") or 0) + 1

    def record_error(self) -> None:
        """Failed request (5xx / network / job failure): release the reservation, 0 credits."""
        self.reserved = 0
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
