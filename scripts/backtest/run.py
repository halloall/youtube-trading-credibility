#!/usr/bin/env python3
"""Run one YAML strategy spec through the general backtest engine.

Usage:
    python scripts/backtest/run.py --spec specs/<claim_id>.yaml

Writes docs/strategies/<claim_id>.md, data/backtest/<claim_id>.json and
refreshes data/backtest/summary.json. Exit codes: 0 ok, 2 invalid spec/data,
3 blocked spec (no fake results).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from backtest.runner import BlockedSpecError, run_and_write  # noqa: E402
from backtest.spec import SpecError  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one YAML backtest spec.")
    parser.add_argument("--spec", required=True, help="Path to specs/<claim_id>.yaml")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument("--random-runs", type=int, default=200, help="Random-entry control runs (default 200)")
    parser.add_argument("--seed", type=int, default=20261229, help="Random-entry control seed")
    parser.add_argument("--rerun-reason", default=None, help="Why this spec is rerun; stored in result meta")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    spec_path = Path(args.spec)
    if not spec_path.is_absolute():
        candidate = root / spec_path
        spec_path = candidate if candidate.exists() else Path.cwd() / spec_path
    try:
        result = run_and_write(
            spec_path,
            root=root,
            random_runs=args.random_runs,
            seed=args.seed,
            rerun_reason=args.rerun_reason,
        )
    except BlockedSpecError as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except (SpecError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    m = result["metrics"]
    b = result["benchmark"]
    rc = result["random_control"].get("total_return", {})
    cid = result["claim_id"]
    print(f"claim_id: {cid}")
    print(f"wrote: docs/strategies/{cid}.md")
    print(f"wrote: data/backtest/{cid}.json")
    print("wrote: data/backtest/summary.json")
    print(
        f"trades={m['trades']} win_rate={m.get('win_rate')} profit_factor={m.get('profit_factor')} "
        f"expectancy_R={m.get('expectancy_R')} total_return={m.get('total_return')} "
        f"benchmark_return={b.get('total_return')} max_drawdown={m.get('max_drawdown')}"
    )
    print(
        f"random_control_runs={result['random_control'].get('runs')} "
        f"random_median_return={rc.get('median')} actual_percentile={rc.get('percentile')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
