#!/usr/bin/env python3
"""Match stored blog posts to YouTube videos on the same topic (offline)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from claims.matching import (  # noqa: E402
    DEFAULT_DATE_WINDOW_DAYS,
    DEFAULT_SCORE_THRESHOLD,
    DEFAULT_TEXT_MIN,
    DEFAULT_TITLE_MIN,
    run_matching,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Match stored blog posts to YouTube videos.")
    parser.add_argument("--data-dir", default="data", help="project data directory (default: data)")
    parser.add_argument("--score-threshold", type=float, default=DEFAULT_SCORE_THRESHOLD)
    parser.add_argument("--title-min", type=float, default=DEFAULT_TITLE_MIN)
    parser.add_argument("--text-min", type=float, default=DEFAULT_TEXT_MIN)
    parser.add_argument("--date-window-days", type=int, default=DEFAULT_DATE_WINDOW_DAYS)
    args = parser.parse_args(argv)
    doc = run_matching(
        args.data_dir,
        score_threshold=args.score_threshold,
        title_min=args.title_min,
        text_min=args.text_min,
        date_window_days=args.date_window_days,
    )
    summary = {
        "rule": doc["rule"],
        "counts": doc["counts"],
        "matched_by_channel": {
            slug: row["matched_pairs"]
            for slug, row in doc["by_channel"].items()
            if row.get("matched_pairs")
        },
        "matches_json": "data/claims/blog_video_matches.json",
        "matches_md": "data/claims/blog_video_matches.md",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
