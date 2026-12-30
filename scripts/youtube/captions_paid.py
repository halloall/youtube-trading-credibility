#!/usr/bin/env python3
"""Drain the whisper queue through the optional paid Apify captions route.

Actor: ``tubetext/youtube-transcript-fast`` (input field ``urls``; clean caption
text, no proxy).  Price: $2.00 per 1,000 transcripts = $0.002 per requested
video.  The route is OFF by default behind ``config/youtube_paid_captions.yaml``.
Dry-run is the default; a real call needs ``--live`` AND a monthly cap above 0.
No request is made while the config switch is false.

See ``docs/youtube.md`` for turn-on steps and the exact commands.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from youtube.catalog import catalog_path, load_catalog, merge_catalog, save_catalog  # noqa: E402
from youtube.channels import load_channels  # noqa: E402
from youtube.constants import (  # noqa: E402
    PAID_CAPTIONS_CONFIG_FILE,
    PAID_CAPTIONS_MAX_VIDEOS_PER_RUN,
    PAID_CAPTIONS_ROUTE,
    default_channels_file,
    default_data_dir,
)
from youtube.manifest import build_manifest, save_manifest  # noqa: E402
from youtube.paid_captions import PaidCaptionsProvider, load_paid_captions_config  # noqa: E402
from youtube.report import (  # noqa: E402
    update_whisper_status,
    whisper_effective_seconds,
    whisper_work_rows,
    write_whisper_queue,
)
from youtube.storage import load_transcript_index, upsert_transcript  # noqa: E402
from youtube.transcript import build_transcript_row  # noqa: E402
from youtube.util import utcnow_iso  # noqa: E402

_META_KEYS = (
    ("title", "title"),
    ("channel_id", "channel_id"),
    ("channel_name", "channel_name"),
    ("duration", "duration"),
    ("published_at", "published_at"),
    ("view_count", "view_count"),
    ("description", "description"),
)


def _log(msg: str) -> None:
    print(msg, flush=True)


def _read_videos(path: Path) -> list[str]:
    """Read video ids or URLs from a text/JSONL file or a whisper_queue.json export."""
    text = path.read_text(encoding="utf-8")
    stripped = text.strip()
    if not stripped:
        return []
    if stripped[0] in "[{":
        try:
            data = json.loads(stripped)
        except ValueError:
            data = None
        if data is not None:
            items = data.get("items") if isinstance(data, dict) else data
            values: list[str] = []
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, str) and item.strip():
                        values.append(item.strip())
                    elif isinstance(item, dict):
                        vid = item.get("video_id") or item.get("videoId") or item.get("url")
                        if vid:
                            values.append(str(vid))
            return values
    values = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("{"):
            try:
                obj = json.loads(line)
            except ValueError:
                obj = None
            if isinstance(obj, dict):
                vid = obj.get("video_id") or obj.get("videoId") or obj.get("url")
                if vid:
                    values.append(str(vid))
                    continue
        values.append(line.split()[0])
    return values


def _apply_results(
    data_dir: Path,
    catalog: dict[str, dict],
    result: dict,
    *,
    now: str,
    log=_log,
) -> tuple[dict[str, dict], int, int]:
    """Store paid transcripts in the catalog + transcripts/; return (catalog, stored, no_transcript)."""
    transcript_index = load_transcript_index(data_dir)
    stored = 0
    marked_no_transcript = 0
    for entry in result.get("results") or []:
        vid = str(entry.get("video_id") or "").strip()
        if not vid:
            continue
        row = catalog.get(vid) or {}
        status = str(entry.get("status") or "")
        meta = {
            dst: entry.get(src)
            for src, dst in _META_KEYS
            if entry.get(src) not in (None, "")
        }
        if status == "ok":
            ch_id = str(row.get("channel_id") or meta.get("channel_id") or "").strip()
            if not ch_id:
                log(f"[paid-captions] skip {vid}: no channel_id in catalog or result")
                continue
            ch_name = str(row.get("channel_name") or meta.get("channel_name") or "").strip()
            source = entry.get("transcript_source") if entry.get("transcript_source") in ("manual", "auto") else "auto"
            language = entry.get("language") or row.get("language")
            text = str(entry.get("text") or "")
            transcript_row = build_transcript_row(
                video_id=vid,
                channel_id=ch_id,
                channel_name=ch_name,
                title=row.get("title") or meta.get("title") or "",
                published_at=row.get("published_at") or meta.get("published_at"),
                duration=row.get("duration") if row.get("duration") is not None else meta.get("duration"),
                url=row.get("url") or entry.get("url"),
                description=row.get("description") or meta.get("description"),
                language=language,
                transcript_source=source,
                fetched_at=now,
                text=text,
                segments=list(entry.get("segments") or []),
            )
            upsert_transcript(data_dir, transcript_row)
            transcript_index[vid] = {"transcript_source": source, "language": language}
            catalog, _ = merge_catalog(
                catalog,
                [
                    {
                        **meta,
                        "video_id": vid,
                        "channel_id": ch_id,
                        "channel_name": ch_name,
                        "transcript_status": "ok",
                        "transcript_source": source,
                        "language": language,
                        "transcript_reason": None,
                        "route": PAID_CAPTIONS_ROUTE,
                        "fetched_at": now,
                        "updated_at": now,
                    }
                ],
            )
            stored += 1
            log(
                f"[stored] {ch_name or ch_id} | {vid} | {source} | {language} | "
                f"{len(text)} chars | route {PAID_CAPTIONS_ROUTE}"
            )
        elif status == "no_transcript":
            ch_id = str(row.get("channel_id") or meta.get("channel_id") or "").strip()
            if not row and not ch_id:
                log(f"[no-transcript] {vid}: not in catalog, skipped")
                continue
            ch_name = str(row.get("channel_name") or meta.get("channel_name") or "").strip()
            catalog, _ = merge_catalog(
                catalog,
                [
                    {
                        **meta,
                        "video_id": vid,
                        "channel_id": ch_id,
                        "channel_name": ch_name,
                        "transcript_status": "unavailable",
                        "transcript_reason": "no_transcript_found",
                        "route": None,
                        "updated_at": now,
                    }
                ],
            )
            marked_no_transcript += 1
            log(f"[no-transcript] {vid}: terminal unavailable/no_transcript_found")
        else:
            log(f"[error] {vid}: {str(entry.get('message') or 'error')[:200]}")
    return catalog, stored, marked_no_transcript


def run(args: argparse.Namespace, *, transport=None, log=_log) -> int:
    data_dir = Path(args.data_dir) if getattr(args, "data_dir", None) else default_data_dir()
    config = load_paid_captions_config(getattr(args, "config", None))
    provider = PaidCaptionsProvider(
        data_dir,
        config=config,
        monthly_cap_usd=getattr(args, "monthly_cap_usd", None),
        execute=bool(getattr(args, "live", False)),
        transport=transport,
        log=log,
    )
    cap = provider.max_videos_per_run
    limit = int(args.limit) if getattr(args, "limit", None) is not None else cap
    if limit < 1:
        log("[paid-captions] error: --limit must be at least 1")
        return 1
    if limit > cap:
        log(
            f"[paid-captions] error: --limit {limit} exceeds the per-run video cap {cap} "
            f"(config max_videos_per_run, hard ceiling {PAID_CAPTIONS_MAX_VIDEOS_PER_RUN})"
        )
        return 1

    catalog = load_catalog(catalog_path(data_dir))
    explicit: list[str] = [str(v) for v in (getattr(args, "video_id", None) or [])]
    from_file = getattr(args, "from_file", None)
    if from_file:
        explicit.extend(_read_videos(Path(from_file)))
    queue_mode = not explicit
    if queue_mode:
        queue_rows = whisper_work_rows(catalog)
        log(
            f"[paid-captions] config: {config.get('config_path')} | enabled: {provider.enabled} | "
            f"actor: {provider.actor} | dry-run default: {not provider.execute}"
        )
        log(
            f"[paid-captions] target: whisper queue | {len(queue_rows)} videos queued | "
            f"selecting {min(limit, len(queue_rows))} shortest first"
        )
        videos = [str(row.get("video_id") or "") for row in queue_rows[:limit] if row.get("video_id")]
        if not videos:
            log("[paid-captions] whisper queue is empty; nothing to do")
            return 0
    else:
        videos = explicit[:limit]
        log(
            f"[paid-captions] config: {config.get('config_path')} | enabled: {provider.enabled} | "
            f"actor: {provider.actor} | dry-run default: {not provider.execute}"
        )
        log(f"[paid-captions] target: explicit list | {len(explicit)} videos | selecting {len(videos)}")

    result = provider.run(videos)
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)

    status = str(result.get("status") or "")
    if status == "disabled":
        return 0

    now = utcnow_iso()
    if status == "ok":
        catalog, stored, marked_no_transcript = _apply_results(data_dir, catalog, result, now=now, log=log)
        save_catalog(catalog_path(data_dir), catalog)
        write_whisper_queue(data_dir, catalog)
        channels_file = getattr(args, "channels_file", None)
        if not channels_file:
            candidate = data_dir / "channels.yaml"
            channels_file = candidate if candidate.exists() else None
        try:
            all_channels = load_channels(channels_file or default_channels_file())
        except Exception:  # noqa: BLE001 - manifest is best effort when channels.yaml is absent
            all_channels = []
        if all_channels:
            manifest = build_manifest(
                data_dir,
                all_channels,
                last_run={
                    "command": "paid_captions",
                    "finished_at": now,
                    "source": PAID_CAPTIONS_ROUTE,
                    "status": status,
                    "totals": result.get("totals"),
                    "estimate": result.get("estimate"),
                    "budget": result.get("budget"),
                    "stored": stored,
                    "no_transcript": marked_no_transcript,
                },
            )
            save_manifest(data_dir, manifest)

    queue_after = whisper_work_rows(catalog)
    remaining_effective = round(
        sum(float(whisper_effective_seconds(row) or 0) for row in queue_after) / 60.0, 1
    )
    totals = result.get("totals") or {}
    estimate = result.get("estimate") or {}
    budget = result.get("budget") or {}
    paid = {
        "updated_at": now,
        "run_id": os.environ.get("GITHUB_RUN_ID") or "",
        "status": status,
        "reason": result.get("reason"),
        "route": PAID_CAPTIONS_ROUTE,
        "actor": result.get("actor"),
        "dry_run": not bool(result.get("execute")),
        "videos_requested": int(totals.get("requested") or 0),
        "videos_succeeded": int(totals.get("succeeded") or 0),
        "videos_no_transcript": int(totals.get("no_transcript") or 0),
        "videos_failed": int(totals.get("failed") or 0),
        "estimated_cost_usd": float(estimate.get("estimated_cost_usd") or 0.0),
        "cost_per_video_usd": float(estimate.get("cost_per_video_usd") or 0.0),
        "monthly_cap_usd": float(estimate.get("monthly_cap_usd") or 0.0),
        "spent_this_month_usd": float(budget.get("spent_this_month_usd", estimate.get("spent_this_month_usd") or 0.0)),
        "remaining_this_month_usd": float(
            budget.get("remaining_this_month_usd", estimate.get("remaining_this_month_usd") or 0.0)
        ),
    }
    update_whisper_status(
        data_dir,
        {
            "updated_at": now,
            "queue_size": len(queue_after),
            "remaining_effective_minutes": remaining_effective,
            "videos_requested": paid["videos_requested"],
            "videos_succeeded": paid["videos_succeeded"],
            "videos_no_transcript": paid["videos_no_transcript"],
            "videos_failed": paid["videos_failed"],
            "estimated_cost_usd": paid["estimated_cost_usd"],
            "paid_captions": paid,
        },
    )
    log(
        f"[paid-captions] {status}: requested {paid['videos_requested']} | ok {paid['videos_succeeded']} | "
        f"no_transcript {paid['videos_no_transcript']} | error {paid['videos_failed']} | "
        f"estimated cost ${paid['estimated_cost_usd']:.4f} | queue left {len(queue_after)}"
        + (f" | reason: {result.get('reason')}" if result.get("reason") else "")
    )
    return 1 if status == "error" else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Drain the whisper queue through the paid Apify captions route (tubetext/youtube-transcript-fast).",
    )
    p.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    p.add_argument("--channels-file", default=None, help="Channel registry (default: <data-dir>/channels.yaml)")
    p.add_argument(
        "--config",
        default=None,
        help=f"Route config switch (default: {PAID_CAPTIONS_CONFIG_FILE})",
    )
    p.add_argument("--live", action="store_true", help="Make the real Apify call (default is dry-run, no request)")
    p.add_argument(
        "--limit",
        type=int,
        default=None,
        help=f"Videos in this run (default and max: config max_videos_per_run, hard ceiling {PAID_CAPTIONS_MAX_VIDEOS_PER_RUN})",
    )
    p.add_argument(
        "--monthly-cap-usd",
        type=float,
        default=None,
        help="Monthly USD cap (default: config value, 5.00; must be above 0 for a real call)",
    )
    p.add_argument(
        "--video-id",
        action="append",
        default=[],
        help="Fetch these video ids/URLs instead of the whisper queue (repeatable)",
    )
    p.add_argument(
        "--from-file",
        default=None,
        help="File with video ids/URLs (one per line, JSONL, or whisper_queue.json)",
    )
    p.add_argument("--json", action="store_true", help="Print the full run result as JSON")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
