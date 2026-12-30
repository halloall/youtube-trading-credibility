#!/usr/bin/env python3
"""Run one claims batch: written rule card -> spec -> backtest -> results index.

Usage:
    python scripts/incremental/run_batch.py
    python scripts/incremental/run_batch.py --max-wall-minutes 25
    python scripts/incremental/run_batch.py --cards-only

The runner finds written rule cards in ``docs/strategies/<claim_id>.md`` that
have no result yet, builds the spec when the card is complete, runs the
backtest with the existing engine and writes the result to
``data/backtest/<claim_id>.json``, ``data/backtest/summary.json``,
``data/backtest/results_index.parquet`` and the spec status files. A second run
does no work and changes nothing. Exit codes: 0 ok (including a no-op), 2 fatal
error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from incremental.runner import run_claims_batch  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one claims batch from written rule cards.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--max-wall-minutes",
        type=float,
        default=25.0,
        help="Wall-clock cap for this run in minutes; 0 = no cap (default 25)",
    )
    parser.add_argument("--random-runs", type=int, default=200, help="Random-entry control runs (default 200)")
    parser.add_argument("--seed", type=int, default=20261229, help="Random-entry control seed")
    parser.add_argument(
        "--cards-only",
        action="store_true",
        help="Build and write specs from pending cards only; do not run backtests",
    )
    args = parser.parse_args(argv)
    if args.max_wall_minutes < 0:
        print("error: --max-wall-minutes must be non-negative", file=sys.stderr)
        return 2
    try:
        result = run_claims_batch(
            root=args.root,
            max_wall_minutes=args.max_wall_minutes,
            random_runs=args.random_runs,
            seed=args.seed,
            cards_only=args.cards_only,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    summary = {
        key: result.get(key)
        for key in (
            "run_at",
            "no_op",
            "cards_only",
            "handled_claims",
            "claims_tested",
            "ran_claim_ids",
            "no_signal_claim_ids",
            "blocked_claim_ids",
            "ready_spec_claim_ids",
            "deferred_claim_ids",
            "errors",
            "new_results",
            "skipped_counts",
            "summary_counts",
            "specs_total",
            "results_index_rows",
            "wall_seconds",
        )
    }
    print("claims-batch summary: " + json.dumps(summary, ensure_ascii=False), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
