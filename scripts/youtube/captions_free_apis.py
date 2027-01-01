#!/usr/bin/env python3
"""Drain the whisper queue through keyless free caption APIs.

Sources in fixed order: SocialTap, Powerfetch, transcribeyoutube.  Each source
has its own minute/hour/day counters in ``data/youtube/caption_api_state.json``.
Dry-run is the default; real HTTP calls need ``--live``.  At most 30 videos
per run manually; scheduled runs use the 16-video cap in
``caption_api_schedule.RUN_VIDEO_CAP``.  Failed rows stay on their existing
``whisper`` route for the existing free audio/whisper fallback; no paid API,
login, secret or proxy is used.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from youtube.caption_api_drain import MAX_VIDEOS_PER_RUN, drain_whisper_queue  # noqa: E402
from youtube.caption_api_schedule import (  # noqa: E402
    RUN_VIDEO_CAP,
    evaluate_guard,
    format_status_line,
    record_run,
    skip_result,
)
from youtube.constants import default_data_dir  # noqa: E402
from youtube.free_caption_apis import CAPTION_API_ORDER  # noqa: E402


def _log(msg: str) -> None:
    print(msg, flush=True)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Drain the whisper queue through keyless free caption APIs "
        "(SocialTap -> Powerfetch -> transcribeyoutube, then existing routes).",
    )
    p.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    p.add_argument("--channels-file", default=None, help="Channel registry (default: <data-dir>/channels.yaml)")
    p.add_argument(
        "--limit",
        type=int,
        default=MAX_VIDEOS_PER_RUN,
        help=f"Videos in this run (1..{MAX_VIDEOS_PER_RUN}; default {MAX_VIDEOS_PER_RUN})",
    )
    p.add_argument("--language", default="en", help="Caption language requested from the APIs (default: en)")
    p.add_argument("--live", action="store_true", help="Make real HTTP calls (default is dry-run, no request)")
    p.add_argument(
        "--scheduled",
        action="store_true",
        help=f"Scheduler mode: guard early exit, cap at {RUN_VIDEO_CAP} videos, record the run outcome",
    )
    p.add_argument(
        "--force",
        action="store_true",
        help="With --scheduled: bypass the repeated-failure guard (not the queue/budget guards)",
    )
    p.add_argument("--json", action="store_true", help="Print the full run result as JSON")
    return p


def _print_summary(result: dict, *, log=_log) -> None:
    log(
        f"[free-caption-apis] {result.get('status')}: queue "
        f"{result.get('queue_before')} -> {result.get('queue_after')} | "
        f"selected {result.get('videos_selected')} | attempted {result.get('videos_attempted')} | "
        f"transcribed {result.get('videos_transcribed')} | no_transcript {result.get('videos_no_transcript')} | "
        f"failed {result.get('videos_failed')} | chars {result.get('chars_written')} | "
        f"remaining effective {result.get('remaining_effective_minutes_after')} min "
        f"(was {result.get('remaining_effective_minutes_before')} min)"
    )
    if result.get("stop_reason"):
        log(f"[free-caption-apis] stop/reason: {result.get('stop_reason')}")
    by_source = result.get("transcripts_by_source") or {}
    log(
        "[free-caption-apis] transcripts by source: "
        + ", ".join(f"{source}={int(by_source.get(source) or 0)}" for source in CAPTION_API_ORDER)
    )
    state = result.get("state") or {}
    sources = state.get("sources") or {}
    for source in CAPTION_API_ORDER:
        info = sources.get(source) or {}
        counters = info.get("counters") or {}
        limits = info.get("limits") or {}
        remaining = info.get("remaining") or {}
        log(
            f"[free-caption-apis] {source}: day {counters.get('day', 0)}/{limits.get('day')} "
            f"(left {remaining.get('day')}), hour {counters.get('hour', 0)}/{limits.get('hour')} "
            f"(left {remaining.get('hour')}), minute {counters.get('minute', 0)}/{limits.get('minute')} "
            f"(left {remaining.get('minute')}), available={info.get('available')}"
            + (f", blocked_until={info.get('blocked_until')}" if info.get("blocked_until") else "")
            + (
                f", last_error={str(info.get('last_error'))[:160]}"
                if info.get("last_error")
                else ""
            )
        )
    selected = result.get("selected_video_ids") or []
    stored = result.get("stored") or []
    if result.get("status") == "dry_run":
        log(f"[free-caption-apis] dry-run selected {len(selected)} videos: {', '.join(selected[:10])}")
    if stored:
        log(
            "[free-caption-apis] stored: "
            + ", ".join(f"{item['video_id']}={item['source']}" for item in stored[:30])
        )
    log(format_status_line(result))


def run(
    args: argparse.Namespace,
    *,
    transport=None,
    sleep=time.sleep,
    now_fn=None,
    log=_log,
) -> int:
    data_dir = Path(args.data_dir) if getattr(args, "data_dir", None) else default_data_dir()
    scheduled = bool(getattr(args, "scheduled", False))
    force = bool(getattr(args, "force", False))
    execute = bool(getattr(args, "live", False))
    requested_limit = int(getattr(args, "limit", MAX_VIDEOS_PER_RUN))
    if scheduled:
        run_cap = min(requested_limit, RUN_VIDEO_CAP)
        if run_cap < 1:
            log("[free-caption-apis] error: --limit must be at least 1")
            return 1
        guard = evaluate_guard(
            data_dir,
            now_fn=now_fn,
            run_cap=run_cap,
            force=force,
        )
        if guard.get("skip"):
            result = skip_result(guard)
            if getattr(args, "json", False):
                print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
            _print_summary(result, log=log)
            log(f"[free-caption-apis] guard skip: {result.get('stop_reason')}")
            return 0
        requested_limit = int(guard.get("effective_limit") or 0)
        log(
            f"[free-caption-apis] scheduled run: cap {run_cap}, effective limit "
            f"{requested_limit} (remaining daily budget)"
        )
    try:
        result = drain_whisper_queue(
            data_dir,
            limit=requested_limit,
            lang=getattr(args, "language", "en"),
            execute=execute,
            channels_file=getattr(args, "channels_file", None),
            transport=transport,
            sleep=sleep,
            now_fn=now_fn,
            log=log,
        )
    except Exception as exc:  # noqa: BLE001 - scheduled guard records the failure
        log(f"[free-caption-apis] error: {exc}")
        if scheduled and execute:
            record_run(
                data_dir,
                {
                    "status": "error",
                    "error": f"{type(exc).__name__}: {exc}",
                    "updated_at": None,
                },
                now_fn=now_fn,
            )
        return 1
    if execute and result.get("status") != "dry_run":
        record_run(data_dir, result, now_fn=now_fn)
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    _print_summary(result, log=log)
    return 1 if result.get("status") == "error" else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
