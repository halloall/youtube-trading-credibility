"""Catalog of known videos (one JSON row per video, without transcript text)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from .constants import DESCRIPTION_MAX_CHARS, YOUTUBE_WATCH_URL
from .util import read_jsonl, to_utc_iso, truncate_description, utcnow_iso, write_jsonl

CATALOG_FIELDS = (
    "video_id",
    "channel_id",
    "channel_name",
    "title",
    "published_at",
    "duration",
    "url",
    "description",
    "view_count",
    "tags",
    "was_live",
    "language",
    "transcript_source",
    "transcript_status",
    "transcript_reason",
    "transcript_error",
    "route",
    "audio_failure_count",
    "audio_failure_reason",
    "fetched_at",
    "updated_at",
)

TRANSCRIPT_STATUSES = ("pending", "ok", "unavailable", "failed")
TRANSCRIPT_SOURCES = ("manual", "auto", "whisper")
# Route for a pending/failed row: which pass picks it up next.
#   captions  - normal captions path (yt-dlp / Apify batch by video id)
#   supadata  - captions-off row queued for Supadata AI transcript
#   whisper   - captions-off row queued for the free audio route (yt-dlp via free proxies, then whisper)
#   ytdlp_proxy - transcript fetched through the free yt-dlp proxy captions route
#   paid_captions - transcript fetched through the optional paid Apify captions route (config switch, off by default)
#   proxy_captions - transcript fetched through the free captions-through-proxy route (youtube-transcript-api)
#   transcribeyoutube / socialtap / powerfetch / freeapi - keyless free caption/transcription APIs
TRANSCRIPT_ROUTES = (
    "transcribeyoutube",
    "socialtap",
    "powerfetch",
    "freeapi",
    "captions",
    "supadata",
    "whisper",
    "ytdlp_proxy",
    "paid_captions",
    "proxy_captions",
)

_METADATA_FIELDS = (
    "channel_id",
    "channel_name",
    "title",
    "published_at",
    "duration",
    "url",
    "description",
    "view_count",
    "tags",
    "was_live",
)


def catalog_path(data_dir: Path) -> Path:
    return Path(data_dir) / "catalog.jsonl"


def normalize_catalog_row(row: dict) -> dict:
    """Return a row with only catalog fields, cleaned types and defaults."""
    out: dict[str, Any] = {}
    for field in CATALOG_FIELDS:
        out[field] = row.get(field)

    out["video_id"] = str(out.get("video_id") or "").strip()
    for field in ("channel_id", "channel_name", "title", "url", "language", "transcript_source", "transcript_reason", "transcript_error", "route", "audio_failure_reason", "fetched_at", "updated_at"):
        if out.get(field) is not None:
            out[field] = str(out[field]).strip()
        if out.get(field) == "":
            out[field] = None if field in ("language", "transcript_source", "transcript_reason", "transcript_error", "route", "audio_failure_reason", "fetched_at", "updated_at") else ""
    if out.get("transcript_error"):
        out["transcript_error"] = out["transcript_error"][:500]
    if out.get("audio_failure_reason"):
        out["audio_failure_reason"] = out["audio_failure_reason"][:60]
    try:
        failure_count = int(out.get("audio_failure_count") or 0)
    except (TypeError, ValueError):
        failure_count = 0
    out["audio_failure_count"] = max(0, failure_count)

    out["published_at"] = to_utc_iso(out.get("published_at")) if out.get("published_at") else None
    out["fetched_at"] = to_utc_iso(out.get("fetched_at")) if out.get("fetched_at") else None
    out["updated_at"] = to_utc_iso(out.get("updated_at")) if out.get("updated_at") else None

    duration = out.get("duration")
    if duration is not None and duration != "":
        try:
            out["duration"] = int(round(float(duration)))
        except (TypeError, ValueError):
            out["duration"] = None
    else:
        out["duration"] = None

    out["description"] = truncate_description(out.get("description"), DESCRIPTION_MAX_CHARS)

    view_count = out.get("view_count")
    if view_count is not None and view_count != "" and not isinstance(view_count, bool):
        try:
            out["view_count"] = int(round(float(view_count)))
        except (TypeError, ValueError):
            out["view_count"] = None
    else:
        out["view_count"] = None

    tags = out.get("tags")
    if isinstance(tags, str):
        tags = [part.strip() for part in tags.split(",")]
    if isinstance(tags, (list, tuple)):
        cleaned_tags = [str(tag).strip() for tag in tags if str(tag).strip()]
        out["tags"] = cleaned_tags or None
    else:
        out["tags"] = None

    was_live = out.get("was_live")
    if isinstance(was_live, str):
        out["was_live"] = was_live.strip().lower() in ("true", "1", "yes")
    elif was_live is None or was_live == "":
        out["was_live"] = None
    else:
        out["was_live"] = bool(was_live)

    if not out.get("url") and out["video_id"]:
        out["url"] = YOUTUBE_WATCH_URL.format(video_id=out["video_id"])

    status = out.get("transcript_status")
    if status not in TRANSCRIPT_STATUSES:
        out["transcript_status"] = "ok" if out.get("transcript_source") else "pending"
    source = out.get("transcript_source")
    if source not in TRANSCRIPT_SOURCES:
        out["transcript_source"] = None
    if out.get("route") not in TRANSCRIPT_ROUTES:
        out["route"] = None
    return out


def catalog_sort_key(row: dict) -> tuple:
    """Sort by channel, then newest first (undated rows last), then video_id."""
    published = row.get("published_at")
    published_group = 1
    neg_epoch = 0.0
    if published:
        try:
            dt = datetime.fromisoformat(str(published).replace("Z", "+00:00"))
            published_group = 0
            neg_epoch = -dt.timestamp()
        except ValueError:
            published_group = 1
    return (str(row.get("channel_id") or ""), published_group, neg_epoch, str(row.get("video_id") or ""))


def load_catalog(path: str | Path) -> dict[str, dict]:
    """Load catalog.jsonl as an ordered dict keyed by video_id (file order)."""
    rows = read_jsonl(Path(path))
    catalog: dict[str, dict] = {}
    for raw in rows:
        row = normalize_catalog_row(raw)
        vid = row["video_id"]
        if vid and vid not in catalog:
            catalog[vid] = row
    return catalog


def save_catalog(path: str | Path, catalog: dict[str, dict] | Iterable[dict]) -> None:
    rows = list(catalog.values()) if isinstance(catalog, dict) else list(catalog)
    # Deduplicate by video_id (same rules as merge_catalog), drop empty ids, sort deterministically.
    merged, _ = merge_catalog({}, rows)
    normalized = [row for row in merged.values() if row["video_id"]]
    normalized.sort(key=catalog_sort_key)
    write_jsonl(Path(path), normalized)


def merge_catalog(existing: dict[str, dict], incoming: Iterable[dict]) -> tuple[dict[str, dict], list[str]]:
    """Merge incoming rows into the catalog, deduplicating by video_id.

    New non-empty metadata wins over old metadata. Existing transcript results
    are kept: a plain metadata refresh never downgrades an existing transcript,
    and transcript fields are only replaced by a row that carries transcript
    information (or by a whisper/metadata update with a new source).
    Returns (merged_catalog, list_of_new_video_ids).
    """
    merged: dict[str, dict] = {}
    for vid, row in existing.items():
        norm = normalize_catalog_row(row)
        if norm["video_id"]:
            merged[norm["video_id"]] = norm

    new_ids: list[str] = []
    now = utcnow_iso()
    for raw in incoming:
        row = normalize_catalog_row(raw)
        vid = row["video_id"]
        if not vid:
            continue
        incoming_has_failure_fields = any(
            key in raw for key in ("audio_failure_count", "audio_failure_reason")
        )
        if vid not in merged:
            if not row.get("updated_at"):
                row["updated_at"] = now
            merged[vid] = row
            new_ids.append(vid)
            continue

        cur = merged[vid]
        for field in _METADATA_FIELDS:
            value = row.get(field)
            if value not in (None, ""):
                cur[field] = value

        incoming_status = row.get("transcript_status")
        old_status = cur.get("transcript_status")
        pending_no_captions = incoming_status == "pending" and row.get("transcript_reason") == "no_captions"
        has_transcript_update = (
            bool(row.get("transcript_source")) or incoming_status in ("ok", "unavailable", "failed") or pending_no_captions
        )
        if has_transcript_update:
            if old_status == "ok" and not row.get("transcript_source"):
                pass  # never downgrade an existing transcript without a replacement
            elif incoming_status == "pending" and old_status in ("ok", "unavailable", "failed") and row.get("transcript_reason") != "no_captions":
                pass
            else:
                for field in ("transcript_status", "transcript_source", "language", "fetched_at", "transcript_error"):
                    value = row.get(field)
                    if value not in (None, ""):
                        cur[field] = value
                    elif field == "transcript_source" and incoming_status in ("ok", "pending"):
                        cur[field] = None
                    elif field == "transcript_error":
                        cur[field] = None
                # transcript_reason and route are replaced together with the transcript fields
                # (for example route whisper on pending/no_captions, cleared again on ok).
                cur["transcript_reason"] = row.get("transcript_reason") or None
                cur["route"] = row.get("route") if row.get("route") in TRANSCRIPT_ROUTES else None
        if incoming_has_failure_fields:
            cur["audio_failure_count"] = row.get("audio_failure_count") or 0
            cur["audio_failure_reason"] = row.get("audio_failure_reason") or None
        if row.get("updated_at"):
            cur["updated_at"] = row["updated_at"]

    return merged, new_ids
