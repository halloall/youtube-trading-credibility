#!/usr/bin/env python3
"""Move the blocked promoted backlog + cached no_captions rows to route whisper.

Idempotent: rows already on the whisper queue or already transcribed are skipped.
The stored Apify backlog file is read only and stays intact for the February reset.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from youtube.whisper_move import (  # noqa: E402
    DEFAULT_WALL_MINUTES,
    check_drain_pickup,
    move_blocked_to_whisper,
)


def _log(message: str) -> None:
    print(message, flush=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Move promoted-channel Apify backlog rows and cached no_captions rows "
            "onto the free audio/whisper queue (route: whisper, reason kept)."
        )
    )
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    parser.add_argument(
        "--backlog-file",
        default=None,
        help="Stored backlog JSON (default: <data-dir>/promoted_caption_backlog.json)",
    )
    parser.add_argument("--channels-file", default=None, help="Channel registry (default: <data-dir>/channels.yaml)")
    parser.add_argument("--dry-run", action="store_true", help="Report counts without writing files")
    parser.add_argument(
        "--check-drain",
        action="store_true",
        help="Also run a non-destructive planner check for the next source=whisper dispatch",
    )
    parser.add_argument(
        "--wall-minutes",
        type=float,
        default=DEFAULT_WALL_MINUTES,
        help=f"Wall window for --check-drain (default: {DEFAULT_WALL_MINUTES:g})",
    )
    parser.add_argument("--json", action="store_true", help="Print the full result as JSON")
    return parser


def run(args: argparse.Namespace, *, log=_log) -> int:
    summary = move_blocked_to_whisper(
        args.data_dir,
        backlog_file=args.backlog_file,
        channels_file=args.channels_file,
        dry_run=bool(args.dry_run),
        log=log,
    )
    if args.check_drain:
        summary["drain_check"] = check_drain_pickup(
            args.data_dir,
            added_ids=summary.get("added_video_ids") or [],
            wall_minutes=float(args.wall_minutes),
        )
        check = summary["drain_check"]
        log(
            f"[drain-check] queue rows {check['queue_rows']} | added ids in queue "
            f"{check['added_ids_in_queue']}/{check['added_ids_checked']} | "
            f"after audio filter {check['added_ids_after_audio_filter']}/{check['added_ids_checked']} | "
            f"next {int(check['wall_minutes'])}-min plan: {check['planned_batch_rows']} rows, "
            f"includes {check['planned_added_count']} added row(s)"
            + (
                f" ({', '.join(check['planned_added_ids'])})"
                if check["planned_added_ids"]
                else ""
            )
        )
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
