#!/usr/bin/env python3
"""Build data/claims/clusters.json and clusters.md from testable claims."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from claims.cluster import run_cluster  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cluster testable claims by rule similarity.")
    parser.add_argument("--data-dir", default="data", help="project data directory (default: data)")
    parser.add_argument("--shingle-jaccard", type=float, default=0.55)
    parser.add_argument("--field-overlap", type=float, default=0.5)
    parser.add_argument(
        "--idea-window-days",
        type=int,
        default=14,
        help="Rolling window in days for cross-video idea dedup (default: 14)",
    )
    args = parser.parse_args(argv)
    doc = run_cluster(
        args.data_dir,
        jaccard_threshold=args.shingle_jaccard,
        field_threshold=args.field_overlap,
        idea_window_days=args.idea_window_days,
    )
    summary = {
        "testable_claims": doc["testable_claims"],
        "cluster_count": doc["cluster_count"],
        "blog_video_matches": doc.get("blog_video_matches"),
        "by_channel": doc["by_channel"],
        "clusters_json": "data/claims/clusters.json",
        "clusters_md": "data/claims/clusters.md",
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
