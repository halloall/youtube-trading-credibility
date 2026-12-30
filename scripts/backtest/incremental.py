#!/usr/bin/env python3
"""Run one incremental backtest batch and refresh the results index.

Usage:
    python scripts/backtest/incremental.py
    python scripts/backtest/incremental.py --max-wall-minutes 25

The script selects waiting claim clusters with the existing priority order and
caps (40 new specs per run, 8 per non-credible creator, credible creators
uncapped), builds specs with scripts/backtest/make_specs.py, runs the ready
specs, updates data/backtest/summary.json, data/backtest/incremental_state.json
and data/backtest/results_index.parquet, and refreshes scorecards when at least
one spec ran. Exit codes: 0 ok (including a no-op), 2 fatal error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from backtest.incremental import run_incremental_batch  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one incremental backtest batch.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--max-wall-minutes",
        type=float,
        default=25.0,
        help="Wall-clock cap for this run in minutes; 0 = no cap (default 25)",
    )
    parser.add_argument("--random-runs", type=int, default=200, help="Random-entry control runs (default 200)")
    parser.add_argument("--seed", type=int, default=20261229, help="Random-entry control seed")
    args = parser.parse_args(argv)
    if args.max_wall_minutes < 0:
        print("error: --max-wall-minutes must be non-negative", file=sys.stderr)
        return 2
    try:
        result = run_incremental_batch(
            root=args.root,
            max_wall_minutes=args.max_wall_minutes,
            random_runs=args.random_runs,
            seed=args.seed,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
