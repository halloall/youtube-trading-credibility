#!/usr/bin/env python3
"""Sharded whisper drain: prepare claims, run one shard, finalize one summary."""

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

from youtube.whisper_shards import (  # noqa: E402
    format_audit_summary,
    finalize_run,
    prepare_claims,
    run_shard,
)


def _log(message: str) -> None:
    print(message, flush=True)


def _write_github_output(path: str | None, values: dict[str, object]) -> None:
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        for key, value in values.items():
            if isinstance(value, bool):
                text = "true" if value else "false"
            else:
                text = str(value)
            handle.write(f"{key}={text}\n")


def cmd_prepare(args: argparse.Namespace) -> int:
    state = prepare_claims(
        args.data_dir,
        run_id=str(args.run_id),
        shard_count=args.shards,
        wall_minutes=args.wall_minutes,
        max_audio_minutes=args.max_audio_minutes,
        max_videos=args.max_videos,
        realtime_factor=args.realtime_factor,
        log=_log,
    )
    claims = state.get("claims") or {}
    shard_count = int(state.get("shard_count") or 1)
    _write_github_output(
        args.github_output,
        {
            "shard_count": shard_count,
            "shard_list": json.dumps(list(range(shard_count))),
            "has_work": bool(claims),
            "queue_before": state.get("queue_before"),
            "claimed_rows": len(claims),
            "planned_audio_minutes": state.get("planned_audio_minutes"),
        },
    )
    print(json.dumps({k: v for k, v in state.items() if k != "claims"}, ensure_ascii=False), flush=True)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    result = run_shard(
        args.data_dir,
        run_id=str(args.run_id),
        shard=args.shard,
        wall_minutes=args.wall_minutes,
        max_audio_minutes=args.max_audio_minutes,
        artifact_dir=args.artifact_dir,
        channels_file=args.channels_file or None,
        log=_log,
    )
    print(json.dumps(result, ensure_ascii=False), flush=True)
    if result.get("status") == "error":
        return int(result.get("exit_code") or 1) or 1
    return int(result.get("exit_code") or 0)


def cmd_finalize(args: argparse.Namespace) -> int:
    audit = finalize_run(
        args.data_dir,
        run_id=str(args.run_id),
        shard_count=args.shards,
        artifacts_dir=args.artifacts_dir,
        run_url=args.run_url,
        log=_log,
    )
    summary = format_audit_summary(audit)
    if args.summary_out:
        Path(args.summary_out).write_text(summary, encoding="utf-8")
    print(summary, flush=True)
    print(json.dumps(audit, ensure_ascii=False), flush=True)
    if not audit["queue"]["delta_equals_transcripts_written"]:
        _log(
            "[whisper-shards] ERROR: queue delta "
            f"{audit['queue']['delta']} != transcripts written {audit['totals']['transcripts_written']}"
        )
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "youtube"))
    sub = parser.add_subparsers(dest="command", required=True)

    prepare = sub.add_parser("prepare", help="Claim rows and assign each to exactly one shard")
    prepare.add_argument("--run-id", required=True)
    prepare.add_argument("--shards", type=int, default=8)
    prepare.add_argument("--wall-minutes", type=float, default=300.0)
    prepare.add_argument("--max-audio-minutes", type=float, default=0.0)
    prepare.add_argument("--max-videos", type=int, default=0)
    prepare.add_argument("--realtime-factor", type=float, default=0.0)
    prepare.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    prepare.set_defaults(func=cmd_prepare)

    run = sub.add_parser("run", help="Transcribe one shard's claimed rows into an artifact")
    run.add_argument("--run-id", required=True)
    run.add_argument("--shard", type=int, required=True)
    run.add_argument("--wall-minutes", type=float, default=300.0)
    run.add_argument("--max-audio-minutes", type=float, default=0.0)
    run.add_argument("--artifact-dir", default="shard_artifact")
    run.add_argument("--channels-file", default="")
    run.set_defaults(func=cmd_run)

    finalize = sub.add_parser("finalize", help="Merge all shard artifacts and write one summary")
    finalize.add_argument("--run-id", required=True)
    finalize.add_argument("--shards", type=int, default=8)
    finalize.add_argument("--artifacts-dir", default="shard_artifacts")
    finalize.add_argument("--run-url", default="")
    finalize.add_argument("--summary-out", default="whisper_shard_summary.md")
    finalize.set_defaults(func=cmd_finalize)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
