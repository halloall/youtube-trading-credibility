#!/usr/bin/env python3
"""Check stored YouTube transcript quality for CI.

Reads data/youtube/transcripts, compares characters, words and CJK characters
with video duration, and flags empty, too_short, truncated and repetitive
transcripts. Writes data/youtube/quality_report.json, quality_report.md and
quality_flags.json. Never edits, moves or deletes a transcript.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from youtube.quality import (  # noqa: E402
    DEFAULT_CJK_MIN_CHARS_PER_MINUTE,
    DEFAULT_EMPTY_MIN_CHARS,
    DEFAULT_LATIN_MIN_CHARS_PER_60_SECONDS,
    DEFAULT_REPEAT_MIN_COUNT,
    DEFAULT_TOP_N,
    DEFAULT_TRUNCATED_GAP_SECONDS,
    check_quality,
    render_report_markdown,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check stored YouTube transcript quality")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=REPO_ROOT / "data" / "youtube",
        help="YouTube data directory (holds transcripts/ and catalog.jsonl)",
    )
    parser.add_argument(
        "--cjk-chars-per-minute",
        type=float,
        default=DEFAULT_CJK_MIN_CHARS_PER_MINUTE,
        help="Minimum characters per minute for CJK text",
    )
    parser.add_argument(
        "--latin-chars-per-60s",
        type=float,
        default=DEFAULT_LATIN_MIN_CHARS_PER_60_SECONDS,
        help="Minimum characters per 60 seconds for Latin text",
    )
    parser.add_argument(
        "--empty-min-chars",
        type=int,
        default=DEFAULT_EMPTY_MIN_CHARS,
        help="Fewer characters than this flags empty",
    )
    parser.add_argument(
        "--truncated-gap-seconds",
        type=float,
        default=DEFAULT_TRUNCATED_GAP_SECONDS,
        help="Flag truncated when the last segment ends this many seconds before duration",
    )
    parser.add_argument(
        "--repeat-min-count",
        type=int,
        default=DEFAULT_REPEAT_MIN_COUNT,
        help="Flag repetitive when the same sentence appears this many times",
    )
    parser.add_argument("--top", type=int, default=DEFAULT_TOP_N, help="Worst offenders to list")
    parser.add_argument(
        "--since",
        default=None,
        help="Only check transcripts stored on or after this UTC date (YYYY-MM-DD)",
    )
    parser.add_argument("--now", default=None, help="Reference UTC time (ISO 8601), for tests")
    parser.add_argument("--no-write", action="store_true", help="Print the report but write no files")
    parser.add_argument("--out", default="", help="Optional path to write the JSON report summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = check_quality(
        args.data_dir,
        cjk_chars_per_minute=float(args.cjk_chars_per_minute),
        latin_chars_per_60s=float(args.latin_chars_per_60s),
        empty_min_chars=int(args.empty_min_chars),
        truncated_gap_seconds=float(args.truncated_gap_seconds),
        repeat_min_count=int(args.repeat_min_count),
        top_n=int(args.top),
        since=args.since,
        now=args.now,
        write=not args.no_write,
    )
    print(render_report_markdown(report))
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
