#!/usr/bin/env python3
"""Extract structured trading claims from stored transcripts and blog posts.

Examples:
  python3 scripts/claims/extract.py --source all --export-parquet
  python3 scripts/claims/extract.py --source blog --channel 罗尼交易指南 --limit 5
  python3 scripts/claims/extract.py --report
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from claims.exporter import export_claims_parquet  # noqa: E402
from claims.runner import build_report, format_report, run_extract  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Extract rule-based trading claims")
    parser.add_argument(
        "--source",
        default="all",
        choices=["youtube", "blog", "all"],
        help="input source: youtube transcripts, blog posts, or all",
    )
    parser.add_argument("--channel", default="all", help="all, or channel id/name/slug, comma-separated")
    parser.add_argument(
        "--ids",
        default="",
        help="only process these source ids (comma-separated, or a path to a file with one id per line or comma-separated)",
    )
    parser.add_argument("--limit", type=int, default=0, help="max sources to process this run (0 = no limit)")
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=0.0,
        help="skip claims below this confidence (default 0.0: store every candidate)",
    )
    parser.add_argument(
        "--view",
        default="testable",
        choices=["testable", "all"],
        help="report view: testable shows testable + partly_testable only; all shows every claim",
    )
    parser.add_argument("--force", action="store_true", help="reprocess already processed sources")
    parser.add_argument(
        "--window",
        default="strict",
        choices=["strict", "block"],
        help="written-post field window: strict (default) or block (3,000-char trade block)",
    )
    parser.add_argument("--dry-run", action="store_true", help="extract but do not write files")
    parser.add_argument(
        "--report", action="store_true", help="print counts per channel and per testability and exit"
    )
    parser.add_argument("--top", type=int, default=5, help="top claims to show in --report")
    parser.add_argument("--export-parquet", action="store_true", help="write data/claims/parquet/claims.parquet")
    parser.add_argument("--data-dir", default="data", help="project data directory")
    parser.add_argument("--sources-file", default="data/youtube/sources.yaml")
    parser.add_argument(
        "--sources-config",
        default="config/claims_sources.yaml",
        help="claim scan config (per-channel and per-source-type switches)",
    )
    parser.add_argument("--out", default="", help="optional path to write the JSON summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.report:
        report = build_report(args.data_dir, top=args.top, view=args.view)
        print(format_report(report))
        if args.out:
            Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0

    source_ids: list[str] = []
    if args.ids:
        raw_ids = args.ids.strip()
        ids_path = Path(raw_ids)
        if ids_path.is_file():
            text = ids_path.read_text(encoding="utf-8")
            source_ids = [part.strip() for part in text.replace(",", " ").split() if part.strip()]
        else:
            source_ids = [part.strip() for part in raw_ids.split(",") if part.strip()]

    try:
        summary = run_extract(
            source=args.source,
            channel_spec=args.channel,
            source_ids=source_ids or None,
            limit=int(args.limit),
            min_confidence=float(args.min_confidence),
            force=bool(args.force),
            dry_run=bool(args.dry_run),
            data_dir=args.data_dir,
            sources_file=args.sources_file,
            config_path=args.sources_config or None,
            window=args.window,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.export_parquet and not args.dry_run:
        summary["parquet"] = export_claims_parquet(args.data_dir)
    if args.out:
        Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
