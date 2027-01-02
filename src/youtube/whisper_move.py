"""Move blocked promoted-channel backlog rows to the free audio/whisper queue.

The move reads the stored Apify backlog (``promoted_caption_backlog.json``) and
the cached Apify ``no_captions`` rows for the promoted channels.  Rows that are
not already transcribed and not already on the whisper route get:

- ``route: whisper`` (the free audio route label)
- the existing ``transcript_reason`` kept unchanged (for example ``no_captions``)
- the existing ``transcript_status`` kept (pending/failed)

The Apify backlog file and its workflow input are read-only here; they stay in
place for the February Apify reset.  Running the move again adds no rows.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from .apify import load_cache
from .catalog import catalog_path, load_catalog, normalize_catalog_row, save_catalog
from .channels import load_channels
from .constants import PROMOTED_CHANNEL_IDS, default_channels_file, default_data_dir
from .manifest import build_manifest, manifest_path, save_manifest
from .report import (
    WHISPER_QUEUE_ROUTE,
    is_whisper_queue_row,
    plan_whisper_batch,
    read_whisper_status,
    whisper_effective_seconds,
    whisper_plan_realtime_factor,
    whisper_work_rows,
    write_whisper_queue,
)
from .storage import load_transcript_index
from .util import utcnow_iso

DEFAULT_BACKLOG_FILENAME = "promoted_caption_backlog.json"
DEFAULT_WALL_MINUTES = 300.0


def load_backlog_items(backlog_file: str | Path) -> list[dict[str, Any]]:
    """Read the stored promoted-channel backlog items (video_id plus channel)."""
    path = Path(backlog_file)
    payload = json.loads(path.read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = []
    for channel in payload.get("channels") or []:
        if not isinstance(channel, dict):
            continue
        channel_id = str(channel.get("channel_id") or "").strip()
        for item in channel.get("items") or []:
            if not isinstance(item, dict):
                continue
            video_id = str(item.get("video_id") or "").strip()
            if not video_id:
                continue
            items.append(
                {
                    "video_id": video_id,
                    "channel_id": str(item.get("channel_id") or channel_id).strip(),
                    "source": "backlog",
                    "backlog_transcript_reason": item.get("transcript_reason"),
                }
            )
    return items


def cached_no_captions_ids(catalog: dict[str, dict[str, Any]], cache: dict[str, dict[str, Any]]) -> list[str]:
    """Promoted-channel pending/failed rows whose cached Apify result is no_captions."""
    promoted = set(PROMOTED_CHANNEL_IDS)
    ids: list[str] = []
    for video_id, row in catalog.items():
        if str(row.get("channel_id") or "").strip() not in promoted:
            continue
        if row.get("transcript_status") not in ("pending", "failed"):
            continue
        cached = cache.get(str(video_id)) or {}
        if str(cached.get("result") or "") == "no_captions":
            ids.append(str(video_id))
    return ids


def _candidate_rows(
    data_dir: Path,
    backlog_file: Path,
    catalog: dict[str, dict[str, Any]],
    cache: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in load_backlog_items(backlog_file):
        video_id = item["video_id"]
        if video_id in seen:
            continue
        seen.add(video_id)
        candidates.append(item)
    for video_id in cached_no_captions_ids(catalog, cache):
        if video_id in seen:
            continue
        seen.add(video_id)
        candidates.append(
            {
                "video_id": video_id,
                "source": "cached_no_captions",
            }
        )
    return candidates


def _queue_ids(data_dir: Path) -> set[str]:
    path = data_dir / "whisper_queue.json"
    if not path.exists():
        return set()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    ids: set[str] = set()
    for item in payload.get("items") or []:
        if isinstance(item, dict) and item.get("video_id"):
            ids.add(str(item["video_id"]))
    return ids


def _effective_seconds(rows: Iterable[dict[str, Any]]) -> int:
    total = 0
    for row in rows:
        value = whisper_effective_seconds(row)
        if value is not None:
            total += int(value)
    return total


def move_blocked_to_whisper(
    data_dir: str | Path | None = None,
    *,
    backlog_file: str | Path | None = None,
    channels_file: str | Path | None = None,
    dry_run: bool = False,
    now_iso: str | None = None,
    log: Any = None,
) -> dict[str, Any]:
    """Move backlog + cached no_captions rows onto route whisper (idempotent)."""
    data_path = Path(data_dir) if data_dir else default_data_dir()
    backlog_path = Path(backlog_file) if backlog_file else data_path / DEFAULT_BACKLOG_FILENAME
    if not backlog_path.exists():
        raise FileNotFoundError(f"backlog file not found: {backlog_path}")
    catalog = load_catalog(catalog_path(data_path))
    cache = load_cache(data_path)
    transcript_index = load_transcript_index(data_path)
    queue_file_ids = _queue_ids(data_path)

    before_rows = whisper_work_rows(catalog)
    queue_before = len(before_rows)
    before_effective_seconds = _effective_seconds(before_rows)
    candidates = _candidate_rows(data_path, backlog_path, catalog, cache)
    stamp = now_iso or utcnow_iso()

    added_ids: list[str] = []
    added_by_source: dict[str, int] = {}
    reasons_kept: dict[str, int] = {}
    skipped_duplicates = 0
    skipped_already_transcribed = 0
    skipped_other: dict[str, int] = {}
    added_rows: list[dict[str, Any]] = []
    updated_catalog = {video_id: dict(row) for video_id, row in catalog.items()}

    def skip_other(reason: str) -> None:
        skipped_other[reason] = skipped_other.get(reason, 0) + 1

    for candidate in candidates:
        video_id = candidate["video_id"]
        row = catalog.get(video_id)
        if row is None:
            skip_other("missing_catalog_row")
            continue
        if row.get("transcript_status") == "ok" or video_id in transcript_index:
            skipped_already_transcribed += 1
            continue
        if video_id in queue_file_ids or is_whisper_queue_row(row):
            skipped_duplicates += 1
            continue
        if row.get("transcript_status") not in ("pending", "failed"):
            skip_other(f"status_{row.get('transcript_status') or 'unknown'}")
            continue
        if not str(row.get("channel_id") or "").strip():
            skip_other("missing_channel_id")
            continue

        updated = normalize_catalog_row(
            {
                **row,
                "route": WHISPER_QUEUE_ROUTE,
                "updated_at": stamp,
            }
        )
        updated_catalog[video_id] = updated
        added_rows.append(updated)
        added_ids.append(video_id)
        source = str(candidate.get("source") or "unknown")
        added_by_source[source] = added_by_source.get(source, 0) + 1
        reason_key = str(updated.get("transcript_reason") or "none")
        reasons_kept[reason_key] = reasons_kept.get(reason_key, 0) + 1

    after_rows = whisper_work_rows(updated_catalog)
    queue_after = len(after_rows)
    after_effective_seconds = _effective_seconds(after_rows)
    added_effective_seconds = _effective_seconds(added_rows)
    unknown_added = [
        str(row.get("video_id"))
        for row in added_rows
        if whisper_effective_seconds(row) is None
    ]
    known_added_count = len(added_rows) - len(unknown_added)

    if added_ids and not dry_run:
        save_catalog(catalog_path(data_path), updated_catalog)
        write_whisper_queue(data_path, updated_catalog)
        existing_last_run = None
        try:
            if manifest_path(data_path).exists():
                existing_manifest = json.loads(manifest_path(data_path).read_text(encoding="utf-8"))
                if isinstance(existing_manifest, dict):
                    existing_last_run = existing_manifest.get("last_run")
        except (OSError, ValueError):
            existing_last_run = None
        channels_path = (
            Path(channels_file)
            if channels_file
            else (data_path / "channels.yaml" if (data_path / "channels.yaml").exists() else default_channels_file())
        )
        channels = load_channels(channels_path)
        manifest = build_manifest(data_path, channels, last_run=existing_last_run)
        save_manifest(data_path, manifest)

    skipped_other_total = sum(skipped_other.values())
    summary: dict[str, Any] = {
        "dry_run": bool(dry_run),
        "data_dir": str(data_path),
        "backlog_file": str(backlog_path),
        "candidate_rows": len(candidates),
        "row_field": {
            "route_label": WHISPER_QUEUE_ROUTE,
            "reason_field": "transcript_reason",
            "reason_rule": "kept unchanged",
        },
        "queue_before": queue_before,
        "queue_after": queue_after,
        "rows_added": len(added_ids),
        "rows_skipped_duplicates": skipped_duplicates,
        "rows_skipped_already_transcribed": skipped_already_transcribed,
        "rows_skipped_other": skipped_other_total,
        "rows_skipped_other_by_reason": dict(sorted(skipped_other.items())),
        "added_by_source": dict(sorted(added_by_source.items())),
        "reasons_kept": dict(sorted(reasons_kept.items())),
        "added_video_ids": added_ids,
        "queue_effective_seconds_before": before_effective_seconds,
        "queue_effective_seconds_after": after_effective_seconds,
        "queue_effective_minutes_before": round(before_effective_seconds / 60.0, 2),
        "queue_effective_minutes_after": round(after_effective_seconds / 60.0, 2),
        "added_effective_seconds_known": added_effective_seconds,
        "added_effective_minutes_known": round(added_effective_seconds / 60.0, 2),
        "added_known_duration_rows": known_added_count,
        "added_unknown_duration_rows": len(unknown_added),
        "added_unknown_duration_ids": unknown_added,
        "unknown_duration_note": (
            "Unknown audio lengths are not estimated; effective totals sum known lengths only."
        ),
    }
    if log is not None:
        log(
            f"[blocked->whisper] candidates {len(candidates)} | queue {queue_before} -> {queue_after} | "
            f"added {len(added_ids)} | skipped duplicates {skipped_duplicates} | "
            f"skipped transcribed {skipped_already_transcribed} | skipped other {skipped_other_total} | "
            f"added effective {round(added_effective_seconds / 60.0, 2)} min "
            f"({known_added_count} known, {len(unknown_added)} unknown) | "
            f"queue effective {round(after_effective_seconds / 60.0, 2)} min"
        )
    return summary


def check_drain_pickup(
    data_dir: str | Path | None = None,
    *,
    added_ids: Iterable[str] = (),
    wall_minutes: float = DEFAULT_WALL_MINUTES,
) -> dict[str, Any]:
    """Non-destructive check of the next scheduled source=whisper planning pass.

    Mirrors the scheduled dispatch inputs (source whisper, no audio-minute cap,
    300-minute wall window, measured realtime factor) without downloading audio,
    calling a paid API, or changing any files.
    """
    data_path = Path(data_dir) if data_dir else default_data_dir()
    catalog = load_catalog(catalog_path(data_path))
    transcript_ids = set(load_transcript_index(data_path))
    status = read_whisper_status(data_path)
    realtime_factor = whisper_plan_realtime_factor(status)
    rows = whisper_work_rows(catalog)
    added_set = {str(video_id) for video_id in added_ids}
    # Pre-audio filter keeps all no_captions rows on route whisper for audio.
    try:
        from .caption_api_drain import audio_unservable_queue_reason

        audio_eligible = [row for row in rows if audio_unservable_queue_reason(row) is None]
    except ImportError:  # pragma: no cover - defensive for older imports
        audio_eligible = list(rows)
    planned, planned_seconds = plan_whisper_batch(
        audio_eligible,
        transcript_ids=transcript_ids,
        channel_ids=None,
        budget_seconds=0.0,
        wall_budget_seconds=float(wall_minutes) * 60.0,
        realtime_factor=realtime_factor,
    )
    queued_added = [str(row.get("video_id")) for row in rows if str(row.get("video_id")) in added_set]
    eligible_added = [
        str(row.get("video_id")) for row in audio_eligible if str(row.get("video_id")) in added_set
    ]
    planned_added = [
        str(row.get("video_id")) for row in planned if str(row.get("video_id")) in added_set
    ]
    return {
        "checked_at": utcnow_iso(),
        "dispatch": "youtube-backfill.yml schedule/manual source=whisper",
        "wall_minutes": float(wall_minutes),
        "realtime_factor_used": realtime_factor,
        "queue_rows": len(rows),
        "queue_effective_minutes": round(
            sum(float(whisper_effective_seconds(row) or 0) for row in rows) / 60.0, 2
        ),
        "added_ids_checked": len(added_set),
        "added_ids_in_queue": len(queued_added),
        "added_ids_after_audio_filter": len(eligible_added),
        "planned_batch_rows": len(planned),
        "planned_batch_effective_minutes": round(planned_seconds / 60.0, 2),
        "planned_added_count": len(planned_added),
        "planned_added_ids": planned_added,
        "note": (
            "Non-destructive planner check only; no whisper drain, download or network call was run. "
            "Rows outside the next 300-minute window stay queued for following cycles."
        ),
    }
