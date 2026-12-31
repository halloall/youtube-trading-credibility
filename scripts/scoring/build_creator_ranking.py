#!/usr/bin/env python3
"""Build data/scorecards/creator_rank.csv from stored data only.

Reads data/scorecards/index.json, data/backtest/summary.json,
data/forward/summary.json, data/claims/index.jsonl and the tracked channel
lists. Never rewrites an existing scorecard or backtest input.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from scoring.creator_ranking import (  # noqa: E402
    build_creator_ranking,
    label_agreement,
    write_creator_ranking_csv,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the creator evidence ranking CSV.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--output",
        default=None,
        help="Output CSV (default: <root>/data/scorecards/creator_rank.csv)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the ranking without writing the CSV.",
    )
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    output = (
        Path(args.output).resolve()
        if args.output
        else root / "data" / "scorecards" / "creator_rank.csv"
    )
    rows = build_creator_ranking(root)
    if not args.dry_run:
        write_creator_ranking_csv(rows, output)
    agreement = label_agreement(rows)
    main_rows = [row for row in rows if row.get("evidence_gate") == "main"]
    top = ", ".join(
        f"{row['rank']}. {row['channel']}" for row in main_rows[:3]
    )
    action = "would write" if args.dry_run else f"wrote {output}"
    print(
        f"creator ranking: {len(rows)} channels "
        f"({len(main_rows)} main, {agreement['too_little_count']} too little evidence); "
        f"top: {top}; {action}"
    )
    print(
        "labels: "
        f"red={agreement['label_counts']['red']} "
        f"gray={agreement['label_counts']['gray']} "
        f"black={agreement['label_counts']['black']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
