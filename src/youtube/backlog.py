"""Stored pre-run caption backlog for the promoted channels.

The backlog list is an explicit snapshot: pending/failed catalog rows in the
promoted channels that are inside the month window (or undated listing rows)
and have no cached Apify ``no_captions`` result yet, so a native-caption
Apify batch can still try them.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .apify import load_cache
from .catalog import catalog_path, load_catalog
from .channels import load_channels
from .constants import PROMOTED_CHANNEL_IDS, default_channels_file, default_data_dir
from .util import months_ago, to_utc_iso, utcnow, utcnow_iso


def _is_in_range(published_at: str | None, cutoff) -> bool:
    if not published_at:
        return True
    from .util import parse_utc

    moment = parse_utc(published_at)
    return moment is None or moment >= cutoff


def build_promoted_caption_backlog(
    data_dir: str | Path | None = None,
    *,
    channels_file: str | Path | None = None,
    months: int = 12,
    now=None,
) -> dict[str, Any]:
    """Build the in-range native-caption backlog for every promoted channel."""
    data_dir = Path(data_dir) if data_dir else default_data_dir()
    channels = load_channels(channels_file or default_channels_file())
    by_id = {ch.id: ch for ch in channels}
    catalog = load_catalog(catalog_path(data_dir))
    cache = load_cache(data_dir)
    moment = now or utcnow()
    cutoff = months_ago(moment, months)
    cutoff_iso = to_utc_iso(cutoff) or ""
    through_iso = to_utc_iso(moment) or ""

    channel_entries: list[dict[str, Any]] = []
    total_rows = 0
    total_dated = 0
    total_undated = 0
    total_cached_no_captions = 0
    for channel_id in PROMOTED_CHANNEL_IDS:
        channel = by_id.get(channel_id)
        if channel is None:
            continue
        rows = [
            row
            for row in catalog.values()
            if row.get("channel_id") == channel_id
            and row.get("transcript_status") in ("pending", "failed")
        ]
        cached_no_captions = [
            row
            for row in rows
            if str((cache.get(str(row.get("video_id") or "")) or {}).get("result") or "") == "no_captions"
        ]
        cached_ids = {str(row.get("video_id") or "") for row in cached_no_captions}
        backlog = [
            row
            for row in rows
            if str(row.get("video_id") or "") not in cached_ids
            and _is_in_range(row.get("published_at"), cutoff)
        ]
        backlog.sort(key=lambda row: (0 if row.get("published_at") else 1, str(row.get("published_at") or ""), str(row.get("video_id") or "")))
        dates = sorted(str(row["published_at"]) for row in backlog if row.get("published_at"))
        undated = len(backlog) - len(dates)
        items = [
            {
                "video_id": row.get("video_id"),
                "title": row.get("title") or "",
                "url": row.get("url") or "",
                "published_at": row.get("published_at"),
                "duration": row.get("duration"),
                "transcript_status": row.get("transcript_status"),
                "transcript_reason": row.get("transcript_reason"),
                "route": row.get("route"),
            }
            for row in backlog
        ]
        channel_entries.append(
            {
                "channel_id": channel_id,
                "channel_name": channel.name,
                "count": len(backlog),
                "date_range": {
                    "earliest": dates[0] if dates else None,
                    "latest": dates[-1] if dates else None,
                    "dated_rows": len(dates),
                    "undated_rows": undated,
                },
                "cached_no_captions_excluded": len(cached_no_captions),
                "items": items,
            }
        )
        total_rows += len(backlog)
        total_dated += len(dates)
        total_undated += undated
        total_cached_no_captions += len(cached_no_captions)

    return {
        "generated_at": utcnow_iso(),
        "scope": "promoted channels (PROMOTED_CHANNEL_IDS, first batch)",
        "definition": (
            "in-range pending/failed catalog rows in promoted channels without a cached Apify "
            "no_captions result (native-caption candidates); published_at >= cutoff or undated listing row"
        ),
        "months": months,
        "in_range_window": {
            "cutoff": cutoff_iso,
            "through": through_iso,
            "rule": "published_at >= cutoff; undated rows are kept and reported as undated",
        },
        "totals": {
            "channels": len(channel_entries),
            "rows": total_rows,
            "dated_rows": total_dated,
            "undated_rows": total_undated,
            "cached_no_captions_excluded": total_cached_no_captions,
        },
        "channels": channel_entries,
    }


def write_promoted_caption_backlog(
    target: str | Path,
    *,
    data_dir: str | Path | None = None,
    channels_file: str | Path | None = None,
    months: int = 12,
) -> dict[str, Any]:
    payload = build_promoted_caption_backlog(data_dir, channels_file=channels_file, months=months)
    path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload
