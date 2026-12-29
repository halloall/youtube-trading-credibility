#!/usr/bin/env python3
"""Build data/scorecards/index.json and index.md from backtest results.

Rules are defined in docs/scoring.md. The script never edits a backtest spec or
result file. Use --dry-run to print the table without writing files.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from scoring.scorecard import (  # noqa: E402
    DEFAULT_MIN_CLAIMS,
    build_scorecards,
    render_markdown,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build channel scorecards from backtest results.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--min-claims",
        type=int,
        default=DEFAULT_MIN_CLAIMS,
        help=f"Minimum tested claims for a non-gray band (default {DEFAULT_MIN_CLAIMS})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute and print the scorecard table without writing files",
    )
    args = parser.parse_args(argv)
    if args.min_claims < 1:
        print("error: --min-claims must be at least 1", file=sys.stderr)
        return 2
    try:
        index = build_scorecards(root=args.root, min_claims=args.min_claims, dry_run=args.dry_run)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(render_markdown(index))
    else:
        print(
            f"wrote data/scorecards/index.json and data/scorecards/index.md "
            f"for {index.get('channel_count', 0)} channels"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
