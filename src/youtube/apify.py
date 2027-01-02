"""Apify ``johnvc/YoutubeTranscripts`` transcript + metadata source and run ledger.

The actor is called with up to 100 YouTube URLs per run:

    POST https://api.apify.com/v2/acts/johnvc~YoutubeTranscripts/run-sync-get-dataset-items?token=$APIFY_TOKEN
    {"youtube_url": ["https://www.youtube.com/watch?v=<id>", ...],
     "languages": ["zh-Hans", "zh-Hant", "zh", "en"],
     "transcript_type": "any"}

``transcript_type: "any"`` reads the video's published native caption tracks
(manual and auto-generated) only; the actor does not run ASR or AI generation.
Each dataset row is one video.  A successful row carries the transcript
(``non_timestamped`` plain text, ``timestamped`` segments) plus video metadata
(title, description, channel id/name, duration, view count, tags, was_live,
upload date when available).  A video without captions returns an error row
(``error: true``, ``error_type: "TranscriptsDisabled"``, ``success: false``)
that is not charged.

Cost model: $0.00276 per successful transcript (one "run" unit in the ledger);
error rows are free.  The free plan gives $5 of monthly usage credit, about
1,800 successful transcripts per month.  Every call goes through an
``ApifyBudget`` backed by the git-tracked ledger ``data/youtube/apify_usage.json``
(per-run cap ``--apify-max-runs``, monthly cap ``--apify-monthly-cap``).

Results are cached in ``data/youtube/apify_cache.jsonl`` (transcripts and
no-captions rows) so a repeat run never pays for the same video twice.
"""

from __future__ import annotations

import json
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
    APIFY_ACTOR_ID,
    APIFY_BACKOFF_BASE,
    APIFY_BACKOFF_MAX,
    APIFY_BASE_URL,
    APIFY_BATCH_SIZE,
    APIFY_CACHE_FILENAME,
    APIFY_COST_PER_RUN_USD,
    APIFY_DEFAULT_MONTHLY_CAP,
    APIFY_LANGUAGES,
    APIFY_MAX_RETRIES,
    APIFY_RUN_SYNC_PATH,
    APIFY_TIMEOUT_SECONDS,
    APIFY_TRANSCRIPT_TYPE,
    APIFY_TOKEN_ENV,
    APIFY_USAGE_FILENAME,
    USER_AGENT,
    YOUTUBE_WATCH_URL,
)
from .transcript import normalize_language
from .util import atomic_write_text, dumps_jsonl_row, read_jsonl, to_utc_iso, utcnow, utcnow_iso

Logger = Callable[[str], None]
# (method, url, headers, body, timeout) -> (status, lower-case headers, body bytes)
Transport = Callable[[str, str, dict[str, str], bytes | None, float], tuple[int, dict[str, str], bytes]]

# Errors that will not get better by retrying the same request.
NON_RETRYABLE_KINDS = ("auth", "credits", "forbidden", "not_found", "client", "protocol", "timeout")
# Errors that stop Apify for the rest of the run (token / wallet problems).
STOP_KINDS = ("auth", "credits", "forbidden")

# Dataset error_type values.  TranscriptsDisabled = captions are off (Supadata candidate).
NO_CAPTIONS_ERROR_TYPES = ("transcriptsdisabled",)
TRANSIENT_ERROR_TYPES = ("ipblocked", "requestblocked", "timeout", "actorrunaborted", "ratelimit")

# Only these result kinds are cached; transient errors are retried on the next run.
CACHEABLE_RESULTS = ("transcript", "no_captions")


class ApifyError(RuntimeError):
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
    if status == 408:
        return "timeout"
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
        if isinstance(payload, dict):
            err = payload.get("error")
            if isinstance(err, dict) and err.get("message"):
                return str(err["message"])[:300]
            if payload.get("message"):
                return str(payload["message"])[:300]
        return text[:300]
    return f"HTTP {status}"


# --------------------------------------------------------------------------- payload mapping


def video_id_from_url(value: Any) -> str | None:
    """Extract an 11-character YouTube video id from a URL or bare id."""
    if not value:
        return None
    text = str(value).strip()
    match = re.search(r"(?:v=|/shorts/|/embed/|/live/|youtu\.be/)([A-Za-z0-9_-]{11})", text)
    if match:
        return match.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", text):
        return text
    return None


def _to_float(value: Any) -> float | None:
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


def _as_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("true", "1", "yes"):
            return True
        if low in ("false", "0", "no"):
            return False
        return None
    return bool(value)


def _snake(value: str) -> str:
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(value or "").strip())
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _is_auto(item: dict) -> bool:
    for key in ("is_generated", "isGenerated", "is_auto_generated", "isAutoGenerated"):
        val = _as_bool(item.get(key))
        if val is not None:
            return val
    for key in ("source_type", "sourceType"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            return "auto" in val.lower()
    return True


def extract_metadata(item: dict) -> dict:
    """Pull the catalog metadata fields out of one Apify dataset row."""
    meta: dict[str, Any] = {}
    title = item.get("title")
    if isinstance(title, str) and title.strip():
        meta["title"] = " ".join(title.split())
    description = item.get("description")
    if isinstance(description, str) and description.strip():
        meta["description"] = description
    for key in ("channel_id", "channelId"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            meta["channel_id"] = val.strip()
            break
    for key in ("channel_name", "channelName", "author", "channel"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            meta["channel_name"] = " ".join(val.split())
            break
    for key in ("video_duration_seconds", "videoDurationSeconds", "total_seconds", "totalSeconds", "duration"):
        val = _to_float(item.get(key))
        if val is not None and val > 0:
            meta["duration"] = int(round(val))
            break
    for key in ("view_count", "viewCount"):
        val = _to_int(item.get(key))
        if val is not None and val >= 0:
            meta["view_count"] = val
            break
    tags = item.get("tags")
    if isinstance(tags, str):
        tags = [part.strip() for part in tags.split(",")]
    if isinstance(tags, (list, tuple)):
        cleaned = [str(tag).strip() for tag in tags if str(tag).strip()]
        if cleaned:
            meta["tags"] = cleaned
    for key in ("was_live", "wasLive"):
        val = _as_bool(item.get(key))
        if val is not None:
            meta["was_live"] = val
            break
    for key in ("upload_date", "uploadDate", "published_at", "publishedAt", "publish_date", "publishDate", "date"):
        iso = to_utc_iso(item.get(key))
        if iso:
            meta["published_at"] = iso
            break
    for key in ("url", "video_url", "videoUrl"):
        val = item.get(key)
        if isinstance(val, str) and val.startswith("http"):
            meta["url"] = val.strip()
            break
    return meta


def parse_item(item: Any, *, requested_video_id: str | None = None) -> dict:
    """Map one Apify dataset row to an internal result.

    Result kinds:
    - ``transcript``: text, segments, language, source ("manual"/"auto"), meta
    - ``no_captions``: captions are off or the video is unavailable without captions;
      reason ``no_captions`` for TranscriptsDisabled (Supadata candidate), the
      error_type in snake_case otherwise.  Not charged.
    - ``error``: transient / protocol failure (retried on the next run).
    """
    if not isinstance(item, dict):
        return {"result": "error", "kind": "protocol", "video_id": requested_video_id, "message": "dataset row is not an object"}
    video_id: str | None = None
    for key in ("video_id", "videoId", "id"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            video_id = val.strip()
            break
    if video_id is None:
        for key in ("url", "inputUrl", "input_url", "videoUrl", "video_url", "link"):
            found = video_id_from_url(item.get(key))
            if found:
                video_id = found
                break
    if video_id is None:
        video_id = requested_video_id
    meta = extract_metadata(item)

    err_val = item.get("error")
    err_text = err_val.strip() if isinstance(err_val, str) and err_val.strip() else None
    is_error = item.get("success") is False or (err_val not in (None, False, "", 0))
    if is_error:
        error_type = str(item.get("error_type") or item.get("errorType") or "").strip()
        message = str(
            item.get("error_message") or item.get("errorMessage") or err_text or error_type or "Apify error row"
        )[:300]
        low_type = error_type.lower()
        if low_type in NO_CAPTIONS_ERROR_TYPES:
            return {
                "result": "no_captions",
                "reason": "no_captions",
                "error_type": error_type or "TranscriptsDisabled",
                "video_id": video_id,
                "message": message,
                "meta": meta,
            }
        permanent = _as_bool(item.get("is_permanent_error"))
        if low_type in TRANSIENT_ERROR_TYPES:
            permanent = False
        if permanent is None:
            permanent = low_type not in TRANSIENT_ERROR_TYPES
        if permanent:
            return {
                "result": "no_captions",
                "reason": _snake(error_type) or "unavailable",
                "error_type": error_type,
                "video_id": video_id,
                "message": message,
                "meta": meta,
            }
        return {
            "result": "error",
            "kind": "item",
            "error_type": error_type,
            "video_id": video_id,
            "message": message,
            "meta": meta,
        }

    raw_segments = item.get("timestamped")
    if raw_segments is None:
        raw_segments = item.get("transcript")
    if raw_segments is None:
        raw_segments = item.get("segments")
    segments: list[dict] = []
    if isinstance(raw_segments, list):
        for seg in raw_segments:
            if not isinstance(seg, dict):
                continue
            seg_text = " ".join(str(seg.get("text") or "").split())
            if not seg_text:
                continue
            start = _to_float(seg.get("start"))
            if start is None:
                start = segments[-1]["end"] if segments else 0.0
            end = _to_float(seg.get("end"))
            duration = _to_float(seg.get("duration"))
            if end is None:
                end = start + duration if duration is not None and duration >= 0 else start
            if end < start:
                end = start
            segments.append({"start": round(start, 3), "end": round(end, 3), "text": seg_text})

    text = ""
    for key in ("non_timestamped", "transcript_only_text", "transcript_text", "text"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            text = " ".join(val.split())
            break
    if not text and isinstance(raw_segments, str):
        text = " ".join(raw_segments.split())
    if not text and segments:
        text = " ".join(seg["text"] for seg in segments)
    if not text and not segments:
        return {"result": "error", "kind": "protocol", "video_id": video_id, "message": "Apify success row has no transcript text", "meta": meta}
    if not segments:
        duration_value = meta.get("duration") or 0
        segments = [{"start": 0.0, "end": float(duration_value), "text": text}]

    lang_code = item.get("language_code") or item.get("languageCode") or None
    language = normalize_language(lang_code) if lang_code else None
    is_auto = _is_auto(item)
    return {
        "result": "transcript",
        "video_id": video_id,
        "text": text,
        "segments": segments,
        "language": language,
        "language_code": lang_code,
        "is_auto_generated": is_auto,
        "source": "auto" if is_auto else "manual",
        "meta": meta,
    }


def parse_dataset_items(items: Any, requested_ids: list[str]) -> dict[str, dict]:
    """Map run-sync dataset items to ``{video_id: result}`` for the requested ids."""
    if not isinstance(items, list):
        raise ApifyError("protocol", "Apify run-sync response is not a dataset item list")
    requested = list(requested_ids)
    by_vid: dict[str, dict] = {}
    for raw in items:
        if not isinstance(raw, dict):
            continue
        res = parse_item(raw)
        vid = res.get("video_id")
        if vid is None and len(items) == len(requested):
            # Row without any id: fall back to input order.
            index = items.index(raw)
            vid = requested[index]
            res["video_id"] = vid
        if vid not in requested:
            continue
        current = by_vid.get(vid)
        if current is None or (current.get("result") != "transcript" and res.get("result") == "transcript"):
            by_vid[vid] = res
    if len(requested) == 1 and requested[0] not in by_vid and len(items) == 1 and isinstance(items[0], dict):
        only = parse_item(items[0], requested_video_id=requested[0])
        by_vid[requested[0]] = only
    out: dict[str, dict] = {}
    for vid in requested:
        out[vid] = by_vid.get(vid) or {
            "result": "error",
            "kind": "missing",
            "video_id": vid,
            "message": "Apify returned no dataset row for this video",
        }
    return out


# --------------------------------------------------------------------------- HTTP client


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
        raise ApifyError("network", f"Apify request failed: {exc}") from exc


class ApifyClient:
    """Apify ``run-sync-get-dataset-items`` client (injectable transport for tests)."""

    def __init__(
        self,
        token: str | None = None,
        *,
        actor_id: str = APIFY_ACTOR_ID,
        base_url: str = APIFY_BASE_URL,
        timeout: float = APIFY_TIMEOUT_SECONDS,
        max_retries: int = APIFY_MAX_RETRIES,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        log: Logger | None = None,
    ):
        self.token = (token if token is not None else os.environ.get(APIFY_TOKEN_ENV, "")).strip()
        self.actor_id = actor_id
        self.base_url = base_url.rstrip("/")
        self.timeout = float(timeout)
        self.max_retries = max(0, int(max_retries))
        self.transport: Transport = transport or _urllib_request
        self.sleep = sleep
        self.log: Logger = log or (lambda msg: None)

    def run_sync_url(self) -> str:
        path = APIFY_RUN_SYNC_PATH.format(actor=urllib.parse.quote(self.actor_id, safe="~"))
        return f"{self.base_url}{path}?token={urllib.parse.quote(self.token, safe='')}"

    def request_body(self, video_ids: list[str]) -> dict:
        return {
            "youtube_url": [YOUTUBE_WATCH_URL.format(video_id=vid) for vid in video_ids],
            "languages": list(APIFY_LANGUAGES),
            # Native published captions only (manual + auto); no ASR/AI mode.
            "transcript_type": APIFY_TRANSCRIPT_TYPE,
        }

    def fetch_items(self, video_ids: list[str]) -> list[dict]:
        """One actor run for up to 100 video ids. Returns the raw dataset rows."""
        if not self.token:
            raise ApifyError("auth", "APIFY_TOKEN is not set")
        if not video_ids:
            return []
        body = json.dumps(self.request_body(video_ids), ensure_ascii=False).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        url = self.run_sync_url()
        attempts = self.max_retries + 1
        last_error: ApifyError | None = None
        for attempt in range(1, attempts + 1):
            try:
                status, response_headers, response_body = self.transport("POST", url, headers, body, self.timeout)
            except ApifyError as exc:
                if exc.kind != "network":
                    raise
                last_error = exc
            except Exception as exc:  # noqa: BLE001 - any transport failure is a network error
                last_error = ApifyError("network", f"Apify request failed: {exc}")
            else:
                if 200 <= int(status) < 300:
                    try:
                        data = json.loads(response_body.decode("utf-8", errors="replace"))
                    except ValueError as exc:
                        raise ApifyError("protocol", f"invalid JSON from Apify: {exc}", status=int(status)) from exc
                    if isinstance(data, dict):
                        raise ApifyError(
                            "protocol",
                            f"Apify did not return dataset rows: {_error_message(response_body, int(status))}",
                            status=int(status),
                        )
                    if isinstance(data, list) and data and isinstance(data[0], dict):
                        first = data[0]
                        notice = str(first.get("notice") or "")
                        message = str(first.get("message") or "")
                        if notice in ("free_tier_limit_reached", "usage_limit_reached") or (
                            first.get("free_tier_notice") and "allowance" in message.lower()
                        ):
                            raise ApifyError(
                                "credits",
                                message or "Apify actor free monthly allowance reached",
                                status=int(status),
                            )
                    return data if isinstance(data, list) else []
                kind = classify_http_status(int(status))
                error = ApifyError(
                    kind,
                    _error_message(response_body, int(status)),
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
                delay = min(APIFY_BACKOFF_MAX, APIFY_BACKOFF_BASE * (2 ** (attempt - 1)))
            self.log(
                f"[apify] HTTP {last_error.status or 'n/a'} ({last_error.kind}); retry {attempt}/{attempts - 1} in {delay:.0f}s"
            )
            self.sleep(delay)
        if last_error is None:  # pragma: no cover
            last_error = ApifyError("network", "Apify request failed")
        raise last_error


def chunked(items: list[str], size: int = APIFY_BATCH_SIZE) -> list[list[str]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def fetch_batch(client: ApifyClient, video_ids: list[str]) -> dict[str, dict]:
    """Fetch parsed results for video ids, in actor runs of up to 100 ids each."""
    results: dict[str, dict] = {}
    for chunk in chunked(list(video_ids), APIFY_BATCH_SIZE):
        items = client.fetch_items(chunk)
        results.update(parse_dataset_items(items, chunk))
    return results


# --------------------------------------------------------------------------- result cache


def cache_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / APIFY_CACHE_FILENAME


def load_cache(data_dir: str | Path) -> dict[str, dict]:
    """Load cached Apify results (transcripts and no-captions rows) keyed by video id."""
    cache: dict[str, dict] = {}
    for row in read_jsonl(cache_path(data_dir)):
        vid = row.get("video_id")
        if vid and row.get("result") in CACHEABLE_RESULTS:
            cache[str(vid)] = row
    return cache


def save_cache(data_dir: str | Path, cache: dict[str, dict]) -> Path:
    path = cache_path(data_dir)
    rows = [cache[key] for key in sorted(cache)]
    atomic_write_text(path, "\n".join(dumps_jsonl_row(row) for row in rows) + ("\n" if rows else ""))
    return path


def prune_cache(data_dir: str | Path, catalog: dict[str, dict]) -> int:
    """Drop cached transcript rows whose catalog row is already ok (stored in transcripts/)."""
    cache = load_cache(data_dir)
    keep = {
        vid: entry
        for vid, entry in cache.items()
        if not (entry.get("result") == "transcript" and (catalog.get(vid) or {}).get("transcript_status") == "ok")
    }
    removed = len(cache) - len(keep)
    if removed:
        save_cache(data_dir, keep)
    return removed


# --------------------------------------------------------------------------- run ledger


def usage_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / APIFY_USAGE_FILENAME


def month_key(moment: datetime | None = None) -> str:
    """Ledger bucket: UTC calendar month."""
    return (moment or utcnow()).strftime("%Y-%m")


def _empty_counts() -> dict:
    return {"runs": 0, "transcripts": 0, "no_captions": 0, "errors": 0, "requests": 0, "batch_calls": 0, "invocations": 0}


def load_usage(data_dir: str | Path) -> dict:
    """Load the Apify run ledger (empty ledger when the file does not exist)."""
    path = usage_path(data_dir)
    usage: dict = {
        "schema": (
            "Apify run ledger: 1 run = 1 successful transcript ($0.00276); error rows "
            "(TranscriptsDisabled etc.) are free; buckets are UTC calendar months."
        ),
        "updated_at": None,
        "monthly_cap": APIFY_DEFAULT_MONTHLY_CAP,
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
    from .util import atomic_write_json

    path = usage_path(data_dir)
    usage["updated_at"] = utcnow_iso()
    atomic_write_json(path, usage)
    return path


class ApifyBudget:
    """Per-run budget guard backed by the monthly ledger.

    Hard stops:
    - ``max_runs`` (run cap, ``--apify-max-runs``; 0 disables the source)
    - ``monthly_cap`` (``--apify-monthly-cap``, default 1800 runs) against the ledger
    """

    def __init__(
        self,
        data_dir: str | Path,
        *,
        max_runs: int,
        monthly_cap: int = APIFY_DEFAULT_MONTHLY_CAP,
        now: datetime | None = None,
        log: Logger | None = None,
    ):
        self.data_dir = Path(data_dir)
        self.max_runs = max(0, int(max_runs))
        self.monthly_cap = max(0, int(monthly_cap))
        self.month = month_key(now)
        self.started_at = utcnow_iso()
        self.usage = load_usage(self.data_dir)
        self.month_counts = self._ensure_month()
        self.run_runs = 0
        self.run_transcripts = 0
        self.run_no_captions = 0
        self.run_errors = 0
        self.run_requests = 0
        self.run_batch_calls = 0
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
        return int(self.month_counts.get("runs") or 0)

    @property
    def month_remaining(self) -> int:
        return max(0, self.monthly_cap - self.month_spent)

    @property
    def run_remaining(self) -> int:
        return max(0, min(self.max_runs - self.run_runs, self.month_remaining))

    @property
    def estimated_cost_usd(self) -> float:
        return round(self.run_runs * APIFY_COST_PER_RUN_USD, 4)

    @property
    def estimated_cost_this_month_usd(self) -> float:
        return round(self.month_spent * APIFY_COST_PER_RUN_USD, 4)

    def check(self) -> str | None:
        if self.max_runs <= 0:
            return "max_runs_zero"
        if self.month_remaining <= 0:
            return "monthly_cap"
        if self.run_runs >= self.max_runs:
            return "run_cap"
        return None

    def can_spend(self) -> bool:
        return self.check() is None

    def note_batch(self, n_requests: int) -> None:
        """One actor run (batch call) carrying ``n_requests`` video ids."""
        self.run_batch_calls += 1
        self.month_counts["batch_calls"] = int(self.month_counts.get("batch_calls") or 0) + 1
        self.run_requests += int(n_requests)
        self.month_counts["requests"] = int(self.month_counts.get("requests") or 0) + int(n_requests)

    def record_transcript(self) -> None:
        """A successful transcript came back: 1 run ($0.00276)."""
        self.run_runs += 1
        self.run_transcripts += 1
        self.month_counts["runs"] = self.month_spent + 1
        self.month_counts["transcripts"] = int(self.month_counts.get("transcripts") or 0) + 1
        self.save()

    def record_no_captions(self) -> None:
        """Error row such as TranscriptsDisabled: 0 runs."""
        self.run_no_captions += 1
        self.month_counts["no_captions"] = int(self.month_counts.get("no_captions") or 0) + 1

    def record_error(self) -> None:
        """Transient / protocol failure: 0 runs."""
        self.run_errors += 1
        self.month_counts["errors"] = int(self.month_counts.get("errors") or 0) + 1

    def save(self) -> Path:
        self.usage["monthly_cap"] = self.monthly_cap
        return save_usage(self.data_dir, self.usage)

    def summary(self) -> dict:
        return {
            "enabled": self.max_runs > 0,
            "month": self.month,
            "max_runs": self.max_runs,
            "monthly_cap": self.monthly_cap,
            "runs_spent": self.run_runs,
            "runs_spent_this_month": self.month_spent,
            "monthly_remaining": self.month_remaining,
            "run_remaining": self.run_remaining,
            "batch_calls": self.run_batch_calls,
            "transcripts": self.run_transcripts,
            "no_captions": self.run_no_captions,
            "errors": self.run_errors,
            "requests": self.run_requests,
            "estimated_cost_usd": self.estimated_cost_usd,
            "estimated_cost_this_month_usd": self.estimated_cost_this_month_usd,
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
