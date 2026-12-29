"""Uploads listing cache and manifest (row counts, date ranges, last run)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable

from .catalog import catalog_path, load_catalog
from .storage import load_all_transcripts
from .util import atomic_write_json, read_jsonl, utcnow_iso
from .channels import Channel


def uploads_path(data_dir: str | Path, channel_id: str) -> Path:
    return Path(data_dir) / "uploads" / f"{channel_id}.json"


def load_uploads_cache(data_dir: str | Path, channel_id: str) -> dict | None:
    import json

    path = uploads_path(data_dir, channel_id)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def save_uploads_cache(
    data_dir: str | Path,
    channel_id: str,
    channel_name: str,
    uploads: list[dict],
    *,
    limit: int,
) -> Path:
    path = uploads_path(data_dir, channel_id)
    truncated = bool(limit and len(uploads) >= limit)
    payload = {
        "channel_id": channel_id,
        "channel_name": channel_name,
        "listed_at": utcnow_iso(),
        "source": "yt-dlp flat playlist (/videos tab)",
        "limit": limit,
        "truncated": truncated,
        "count": len(uploads),
        "note": "Newest uploads first. Upload dates are filled in from the catalog or yt-dlp metadata.",
        "uploads": uploads,
    }
    atomic_write_json(path, payload)
    return path


def manifest_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / "manifest.json"


def build_manifest(data_dir: str | Path, channels: Iterable[Channel], last_run: dict | None = None) -> dict:
    data_dir = Path(data_dir)
    catalog = load_catalog(catalog_path(data_dir))
    transcripts = load_all_transcripts(data_dir)

    t_by_channel = Counter(str(r.get("channel_id") or "") for r in transcripts)
    src_by_channel: dict[str, Counter] = {}
    for row in transcripts:
        cid = str(row.get("channel_id") or "")
        src_by_channel.setdefault(cid, Counter())[str(row.get("transcript_source") or "unknown")] += 1

    per_channel: dict[str, dict] = {}
    totals = {
        "catalog_videos": 0,
        "catalog_dated": 0,
        "transcripts": 0,
        "manual": 0,
        "auto": 0,
        "whisper": 0,
        "pending": 0,
        "unavailable": 0,
        "failed": 0,
        "uploads_listed": 0,
    }
    for ch in channels:
        rows = [r for r in catalog.values() if str(r.get("channel_id") or "") == ch.id]
        status_counts = Counter(str(r.get("transcript_status") or "pending") for r in rows)
        published = sorted(str(r["published_at"]) for r in rows if r.get("published_at"))
        sources = src_by_channel.get(ch.id, Counter())
        cache = load_uploads_cache(data_dir, ch.id)
        entry = {
            "name": ch.name,
            "handle": ch.handle,
            "lang": ch.lang,
            "catalog_videos": len(rows),
            "catalog_dated": len(published),
            "earliest_published_at": published[0] if published else None,
            "latest_published_at": published[-1] if published else None,
            "transcripts": t_by_channel.get(ch.id, 0),
            "manual": sources.get("manual", 0),
            "auto": sources.get("auto", 0),
            "whisper": sources.get("whisper", 0),
            "pending": status_counts.get("pending", 0),
            "unavailable": status_counts.get("unavailable", 0),
            "failed": status_counts.get("failed", 0),
            "uploads_listed": cache.get("count", 0) if cache else 0,
            "uploads_listed_at": cache.get("listed_at") if cache else None,
            "uploads_listing_truncated": cache.get("truncated") if cache else None,
        }
        per_channel[ch.id] = entry
        totals["catalog_videos"] += entry["catalog_videos"]
        totals["catalog_dated"] += entry["catalog_dated"]
        totals["transcripts"] += entry["transcripts"]
        totals["manual"] += entry["manual"]
        totals["auto"] += entry["auto"]
        totals["whisper"] += entry["whisper"]
        totals["pending"] += entry["pending"]
        totals["unavailable"] += entry["unavailable"]
        totals["failed"] += entry["failed"]
        totals["uploads_listed"] += entry["uploads_listed"]

    return {
        "updated_at": utcnow_iso(),
        "schema": {
            "catalog": "data/youtube/catalog.jsonl (one JSON row per known video, no transcript text)",
            "transcripts": "data/youtube/transcripts/<channel_id>/<YYYY-MM>.jsonl (published month, UTC)",
            "uploads": "data/youtube/uploads/<channel_id>.json (flat playlist cache for backfill)",
            "transcript_sources": ["manual", "auto", "whisper"],
            "transcript_statuses": ["pending", "ok", "unavailable", "failed"],
        },
        "totals": totals,
        "channels": per_channel,
        "last_run": last_run,
    }


def save_manifest(data_dir: str | Path, manifest: dict) -> Path:
    path = manifest_path(data_dir)
    atomic_write_json(path, manifest)
    return path
