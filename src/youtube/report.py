"""Catalog report views: the whisper queue table and its JSON export.

The whisper queue is the set of catalog rows with ``route: whisper`` (captions-off
videos waiting for the free audio pass: yt-dlp via free proxies, then whisper).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

from .catalog import catalog_path, catalog_sort_key, load_catalog
from .constants import (
    WHISPER_LONG_VIDEO_SECONDS,
    WHISPER_MAX_CLIP_SECONDS,
    WHISPER_REALTIME_FACTOR_DEFAULT,
    WEBDL_MONTHLY_SAFETY_MARGIN,
    WHISPER_STATUS_FILENAME,
    default_data_dir,
)
from .util import atomic_write_json, utcnow_iso

WHISPER_QUEUE_ROUTE = "whisper"
# Size estimate for the audio download: 64 kbps audio only (~8 KB per second).
WHISPER_AUDIO_KBPS = 64

Logger = Callable[[str], None]


def estimate_audio_bytes(duration: int | float | None, *, kbps: int = WHISPER_AUDIO_KBPS) -> int | None:
    """Estimated audio download size in bytes for a video duration in seconds."""
    if duration is None:
        return None
    try:
        seconds = float(duration)
    except (TypeError, ValueError):
        return None
    if seconds <= 0:
        return 0
    return int(round(seconds * kbps * 1000 / 8))


def _megabytes(num_bytes: int | None) -> float | None:
    if num_bytes is None:
        return None
    return round(num_bytes / (1024 * 1024), 2)


def is_whisper_queue_row(row: dict) -> bool:
    """True when the row is in the whisper audio queue (route: whisper).

    Only pending/failed rows routed to whisper are in the queue.  Terminal rows
    (``ok``, ``unavailable/no_captions``, other unavailable reasons) stay out of
    the queue; the handoff keeps each row's route and transcript_reason.
    """
    status = row.get("transcript_status")
    if status not in ("pending", "failed"):
        return False
    return row.get("route") == WHISPER_QUEUE_ROUTE


def whisper_effective_seconds(row: dict) -> int | None:
    """Audio seconds this row will be transcribed for the whisper batch.

    Videos longer than 90 minutes are clipped to the first 45 minutes, so the
    batch budget counts the clipped length.
    """
    duration = row.get("duration")
    if duration is None:
        return None
    try:
        seconds = float(duration)
    except (TypeError, ValueError):
        return None
    if seconds <= 0:
        return 0
    if seconds > WHISPER_LONG_VIDEO_SECONDS:
        return int(WHISPER_MAX_CLIP_SECONDS)
    return int(round(seconds))


def whisper_duration_sort_key(row: dict) -> tuple:
    """Shortest effective audio first (unknown duration last), then newest, then video id.

    Videos longer than the long-video threshold count as the clipped audio length,
    so a 3-hour video and a 2-hour video tie at the 45-minute clip instead of
    ordering by raw duration.
    """
    duration = row.get("duration")
    known = 0
    seconds = 0.0
    if duration is not None:
        try:
            raw = float(duration)
            known = 1 if raw >= 0 else 0
            if known:
                seconds = float(whisper_effective_seconds(row) or 0)
        except (TypeError, ValueError):
            known = 0
    published = str(row.get("published_at") or "")
    # higher ISO timestamp first for ties -> invert by using a negated marker
    return (0 if known else 1, seconds, tuple(-ord(ch) for ch in published), str(row.get("video_id") or ""))


def whisper_work_rows(catalog: dict[str, dict]) -> list[dict]:
    """Remaining whisper queue rows in processing order: shortest first."""
    rows = [row for row in catalog.values() if is_whisper_queue_row(row)]
    rows.sort(key=whisper_duration_sort_key)
    return rows


def whisper_queue_rows(catalog: dict[str, dict]) -> list[dict]:
    """Catalog rows in the whisper queue, grouped view sorted by channel."""
    rows = [row for row in catalog.values() if is_whisper_queue_row(row)]
    rows.sort(key=catalog_sort_key)
    return rows


def whisper_queue_item(row: dict) -> dict:
    duration = row.get("duration")
    audio_bytes = estimate_audio_bytes(duration)
    effective = whisper_effective_seconds(row)
    return {
        "video_id": row.get("video_id"),
        "channel_id": row.get("channel_id"),
        "channel_name": row.get("channel_name") or "",
        "title": row.get("title") or "",
        "published_at": row.get("published_at"),
        "duration": duration,
        "effective_duration_seconds": effective,
        "partial_clip_seconds": effective if duration is not None and int(duration) > WHISPER_LONG_VIDEO_SECONDS else None,
        "transcript_status": row.get("transcript_status"),
        "route": row.get("route"),
        "transcript_reason": row.get("transcript_reason"),
        "url": row.get("url") or "",
        "audio_size_estimate_bytes": audio_bytes,
        "audio_size_estimate_mb": _megabytes(audio_bytes),
    }


def build_whisper_queue(catalog: dict[str, dict], *, generated_at: str | None = None) -> dict[str, Any]:
    """Build the whisper queue view (grouped by channel) for table printing or JSON export."""
    groups: dict[str, dict[str, Any]] = {}
    for row in whisper_queue_rows(catalog):
        channel_id = str(row.get("channel_id") or "")
        group = groups.setdefault(
            channel_id,
            {
                "channel_id": channel_id,
                "channel_name": row.get("channel_name") or "",
                "videos": 0,
                "duration_seconds": 0,
                "duration_known_videos": 0,
                "audio_size_estimate_bytes": 0,
                "items": [],
            },
        )
        item = whisper_queue_item(row)
        group["items"].append(item)
        group["videos"] += 1
        duration = item.get("duration")
        if duration is not None:
            group["duration_seconds"] += int(duration)
            group["duration_known_videos"] += 1
        if item.get("audio_size_estimate_bytes") is not None:
            group["audio_size_estimate_bytes"] += int(item["audio_size_estimate_bytes"])

    channels = list(groups.values())
    for group in channels:
        group["audio_size_estimate_mb"] = _megabytes(group["audio_size_estimate_bytes"])

    total_bytes = sum(group["audio_size_estimate_bytes"] for group in channels)
    total_duration = sum(group["duration_seconds"] for group in channels)
    known_durations = sum(group["duration_known_videos"] for group in channels)
    ordered_items = [whisper_queue_item(row) for row in whisper_work_rows(catalog)]
    effective_total = sum(int(item["effective_duration_seconds"] or 0) for item in ordered_items)
    return {
        "generated_at": generated_at or utcnow_iso(),
        "route": WHISPER_QUEUE_ROUTE,
        "order": "shortest_first",
        "items": ordered_items,
        "audio_size_estimate": {
            "assumed_bitrate_kbps": WHISPER_AUDIO_KBPS,
            "bytes_per_second": WHISPER_AUDIO_KBPS * 1000 // 8,
            "note": f"estimate = duration_seconds * {WHISPER_AUDIO_KBPS} kbps / 8 (audio only)",
        },
        "totals": {
            "videos": sum(group["videos"] for group in channels),
            "duration_seconds": total_duration,
            "duration_known_videos": known_durations,
            "audio_size_estimate_bytes": total_bytes,
            "audio_size_estimate_mb": _megabytes(total_bytes),
            "effective_duration_seconds": effective_total,
            "partial_clip_seconds": int(WHISPER_MAX_CLIP_SECONDS),
            "long_video_threshold_seconds": int(WHISPER_LONG_VIDEO_SECONDS),
        },
        "channels": channels,
    }


def whisper_plan_realtime_factor(status: dict | None, override: float = 0.0) -> float:
    """Measured realtime factor for batch sizing: explicit override, then last status, then fallback."""
    if override is not None:
        try:
            value = float(override)
        except (TypeError, ValueError):
            value = 0.0
        if value > 0:
            return value
    if isinstance(status, dict):
        try:
            value = float(status.get("realtime_factor"))
        except (TypeError, ValueError):
            value = 0.0
        if value > 0:
            return value
    return float(WHISPER_REALTIME_FACTOR_DEFAULT)


def whisper_audio_budget_seconds(
    budget_seconds: float = 0.0,
    *,
    wall_budget_seconds: float = 0.0,
    realtime_factor: float = 0.0,
) -> float:
    """Audio seconds allowed in one batch: min(audio cap, wall window / realtime factor)."""
    audio_budget = max(0.0, float(budget_seconds or 0.0))
    if wall_budget_seconds and wall_budget_seconds > 0 and realtime_factor and realtime_factor > 0:
        wall_audio = float(wall_budget_seconds) / float(realtime_factor)
        audio_budget = min(audio_budget, wall_audio) if audio_budget > 0 else wall_audio
    return audio_budget


def whisper_wall_window_too_small(
    queue_rows: list[dict],
    *,
    transcript_ids: set[str] | None = None,
    channel_ids: set[str] | None = None,
    wall_budget_seconds: float = 0.0,
    realtime_factor: float = 0.0,
) -> bool:
    """True when the shortest eligible row alone cannot fit the wall window."""
    if wall_budget_seconds <= 0 or realtime_factor <= 0:
        return False
    skip_ids = transcript_ids or set()
    for row in queue_rows:
        video_id = str(row.get("video_id") or "")
        if not video_id or video_id in skip_ids or row.get("transcript_status") == "ok":
            continue
        if channel_ids is not None and str(row.get("channel_id") or "") not in channel_ids:
            continue
        effective = float(whisper_effective_seconds(row) or 0)
        return effective * float(realtime_factor) > float(wall_budget_seconds)
    return False


def plan_whisper_batch(
    queue_rows: list[dict],
    *,
    transcript_ids: set[str] | None = None,
    channel_ids: set[str] | None = None,
    budget_seconds: float = 0.0,
    wall_budget_seconds: float = 0.0,
    realtime_factor: float = 0.0,
) -> tuple[list[dict], float]:
    """Select the next whisper batch from shortest-first queue rows.

    Skips rows already in the transcript index or outside the selected channels.
    Adds videos until the next one would push effective audio past the audio cap
    (``budget_seconds``) or the wall window (``wall_budget_seconds`` divided by the
    measured ``realtime_factor``).  A row that alone cannot fit the wall window is
    never started; returns ([], 0.0) so the caller can report wall_window_too_small.
    Returns (rows, effective_seconds).
    """
    skip_ids = transcript_ids or set()
    planned: list[dict] = []
    total = 0.0
    audio_budget = whisper_audio_budget_seconds(
        budget_seconds,
        wall_budget_seconds=wall_budget_seconds,
        realtime_factor=realtime_factor,
    )
    wall_enabled = bool(wall_budget_seconds and wall_budget_seconds > 0 and realtime_factor and realtime_factor > 0)
    for row in queue_rows:
        video_id = str(row.get("video_id") or "")
        if not video_id or video_id in skip_ids or row.get("transcript_status") == "ok":
            continue
        if channel_ids is not None and str(row.get("channel_id") or "") not in channel_ids:
            continue
        effective = float(whisper_effective_seconds(row) or 0)
        if wall_enabled and (total + effective) * float(realtime_factor) > float(wall_budget_seconds):
            if not planned:
                return [], 0.0
            break
        if audio_budget > 0 and planned and total + effective > audio_budget:
            break
        planned.append(row)
        total += effective
    return planned, total


def webdl_monthly_guard_reason(budget: Any, next_batch_videos: int, *, margin: int = WEBDL_MONTHLY_SAFETY_MARGIN) -> str | None:
    """Return a skip reason when the next batch could cross the monthly ledger cap + margin.

    One video can spend at most one savenow MP3 request, so the planned batch size
    is the worst-case request count for that batch.
    """
    if budget is None:
        return None
    cap = max(0, int(getattr(budget, "monthly_cap", 0) or 0))
    spent = int(getattr(budget, "month_spent", 0) or 0)
    needed = max(0, int(next_batch_videos))
    safe_margin = max(0, int(margin))
    if spent + needed + safe_margin > cap:
        return (
            f"monthly_cap_margin: spent {spent} + next batch {needed} + margin {safe_margin} "
            f"> cap {cap}"
        )
    return None


def whisper_status_payload(
    summary: dict,
    *,
    run_id: str | None = None,
) -> dict:
    """Build the small status file written after each whisper run."""
    batch = summary.get("whisper_batch") if isinstance(summary.get("whisper_batch"), dict) else {}
    return {
        "updated_at": utcnow_iso(),
        "run_id": str(run_id or ""),
        "status": summary.get("status") or batch.get("status") or "ok",
        "skip_reason": summary.get("skip_reason") or batch.get("skip_reason"),
        "queue_size": int(batch.get("remaining") or 0),
        "videos_done": int(batch.get("videos_done") or 0),
        "audio_minutes": float(batch.get("audio_minutes") or 0.0),
        "wall_minutes": float(batch.get("wall_minutes") or 0.0),
        "realtime_factor": batch.get("realtime_factor"),
        "chars_written": int(batch.get("chars_written") or 0),
        "partial_transcripts": int(batch.get("partial_transcripts") or 0),
        "route_used": batch.get("route_used") or "none",
        "max_audio_minutes": batch.get("max_audio_minutes"),
        "max_wall_minutes": batch.get("max_wall_minutes"),
        "realtime_factor_used": batch.get("realtime_factor_used"),
        "planned_audio_minutes": batch.get("planned_audio_minutes"),
        "predicted_wall_minutes": batch.get("predicted_wall_minutes"),
        "remaining_effective_minutes": batch.get("remaining_effective_minutes"),
    }


def write_whisper_status(data_dir: str | Path, payload: dict) -> Path:
    """Write data_dir/whisper_status.json (compact JSON)."""
    target = Path(data_dir) / WHISPER_STATUS_FILENAME
    atomic_write_json(target, payload, indent=None)
    return target


def read_whisper_status(data_dir: str | Path) -> dict:
    """Load data_dir/whisper_status.json (empty dict when missing or unreadable)."""
    path = Path(data_dir) / WHISPER_STATUS_FILENAME
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def update_whisper_status(data_dir: str | Path, fields: dict) -> Path:
    """Merge fields into data_dir/whisper_status.json, keeping the existing whisper fields."""
    target = Path(data_dir) / WHISPER_STATUS_FILENAME
    payload = {**read_whisper_status(data_dir), **fields}
    atomic_write_json(target, payload, indent=None)
    return target


def write_whisper_queue(data_dir: str | Path, catalog: dict[str, dict]) -> Path:
    """Write the remaining whisper queue (shortest first) to data_dir/whisper_queue.json.

    Compact JSON keeps the file small (it is rewritten after every transcript).
    """
    target = Path(data_dir) / "whisper_queue.json"
    atomic_write_json(target, build_whisper_queue(catalog), indent=None)
    return target


def format_duration(seconds: int | float | None) -> str:
    """Format a duration as m:ss or h:mm:ss ('?' when unknown)."""
    if seconds is None:
        return "?"
    total = max(0, int(round(float(seconds))))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_duration_long(seconds: int | float | None) -> str:
    """Compact human duration such as '12h 05m' or '45m 10s'."""
    if seconds is None:
        return "?"
    total = max(0, int(round(float(seconds))))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    if minutes:
        return f"{minutes}m {secs:02d}s"
    return f"{secs}s"


def format_size(num_bytes: int | None) -> str:
    """Format a byte estimate as MB or GB ('?' when unknown)."""
    if num_bytes is None:
        return "?"
    mb = num_bytes / (1024 * 1024)
    if mb >= 1024:
        return f"{mb / 1024:.2f} GB"
    return f"{mb:.1f} MB"


def _short_title(title: str, width: int) -> str:
    cleaned = " ".join(str(title or "").split())
    if len(cleaned) <= width:
        return cleaned
    return cleaned[: max(0, width - 1)].rstrip() + "…"


def render_whisper_queue(queue: dict[str, Any], *, title_width: int = 72) -> str:
    """Render the whisper queue as a short table grouped by channel."""
    totals = queue["totals"]
    kbps = queue["audio_size_estimate"]["assumed_bitrate_kbps"]
    header = (
        f"Whisper queue (route: {queue['route']}): {totals['videos']} videos in {len(queue['channels'])} channels "
        f"| duration {format_duration_long(totals['duration_seconds'])} "
        f"| audio estimate {format_size(totals['audio_size_estimate_bytes'])} at {kbps} kbps"
    )
    missing = totals["videos"] - totals["duration_known_videos"]
    if missing > 0:
        header += f" ({missing} without duration)"
    lines = [header]
    if not queue["channels"]:
        lines.append("(empty: no catalog rows have route: whisper)")
        return "\n".join(lines)
    for group in queue["channels"]:
        lines.append("")
        lines.append(
            f"{group['channel_name'] or group['channel_id']} ({group['videos']} videos, "
            f"{format_duration_long(group['duration_seconds'])}, {format_size(group['audio_size_estimate_bytes'])})"
        )
        lines.append(f"  {'video_id':<11}  {'duration':>8}  {'audio':>10}  title")
        for item in group["items"]:
            lines.append(
                f"  {str(item['video_id']):<11}  {format_duration(item.get('duration')):>8}  "
                f"{format_size(item.get('audio_size_estimate_bytes')):>10}  {_short_title(item.get('title') or '', title_width)}"
            )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="report.py",
        description="Catalog report views: print the whisper queue (route: whisper) and export it as JSON.",
    )
    parser.add_argument(
        "--data-dir",
        default=None,
        help="Directory that holds catalog.jsonl (default: data/youtube or $YOUTUBE_DATA_DIR)",
    )
    parser.add_argument(
        "--export-whisper-queue",
        metavar="PATH",
        default=None,
        help="Write the whisper queue JSON to PATH (for example data/youtube/whisper_queue.json)",
    )
    parser.add_argument("--no-table", action="store_true", help="Do not print the table (use with --export-whisper-queue)")
    return parser


def main(argv: list[str] | None = None, *, log: Logger = print) -> int:
    args = build_parser().parse_args(argv)
    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    catalog = load_catalog(catalog_path(data_dir))
    queue = build_whisper_queue(catalog)
    if not args.no_table:
        log(render_whisper_queue(queue))
    if args.export_whisper_queue:
        target = Path(args.export_whisper_queue)
        atomic_write_json(target, queue)
        totals = queue["totals"]
        log(
            f"Wrote whisper queue: {totals['videos']} videos in {len(queue['channels'])} channels, "
            f"audio estimate {format_size(totals['audio_size_estimate_bytes'])} -> {target}"
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
