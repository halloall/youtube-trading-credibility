#!/usr/bin/env python3
"""Fetch new blog / written posts for tracked channels.

Examples:
  uv run python scripts/blog/fetch_blog.py --source blog --blog-max-items 10
  uv run python scripts/blog/fetch_blog.py --channel 罗尼交易指南 --blog-max-items 5
  uv run python scripts/blog/fetch_blog.py --source blog --blog-max-items 5 --export-parquet
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from blog.exporter import export_blog_parquet  # noqa: E402
from blog.http import FetchError  # noqa: E402
from blog.runner import run_fetch  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Fetch blog / written posts for tracked channels")
    parser.add_argument("--channel", default="all", help="all, or channel id/name/slug, comma-separated")
    parser.add_argument(
        "--source",
        default="blog",
        choices=["blog"],
        help="source mode: blog (written sources from data/youtube/sources.yaml)",
    )
    parser.add_argument("--blog-max-items", type=int, default=10, help="max new items per source per run")
    parser.add_argument("--months", type=int, default=0, help="only store posts newer than N months (0 = no limit)")
    parser.add_argument(
        "--include-candidates",
        action="store_true",
        help="also fetch free sources listed for candidate channels (tracked: false)",
    )
    parser.add_argument("--sources-file", default="data/youtube/sources.yaml")
    parser.add_argument("--data-dir", default="data", help="project data directory (writes data/blog)")
    parser.add_argument("--export-parquet", action="store_true", help="also write data/blog/parquet/blog.parquet")
    parser.add_argument("--out", default="", help="optional path to write the JSON summary")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        summary = run_fetch(
            sources_file=args.sources_file,
            data_dir=args.data_dir,
            channel_spec=args.channel,
            max_items=int(args.blog_max_items),
            include_candidates=bool(args.include_candidates),
            months=int(args.months),
        )
    except (ValueError, FetchError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.export_parquet:
        export = export_blog_parquet(args.data_dir)
        summary["parquet"] = export
    if args.out:
        Path(args.out).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
