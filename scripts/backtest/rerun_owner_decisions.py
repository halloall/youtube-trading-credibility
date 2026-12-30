#!/usr/bin/env python3
"""Rerun the specs selected by the 2026-12-30 owner decisions.

Reasons recorded in each result JSON under `meta.rerun_reason`:
- 5 close-only specs (AAPL x3, MLM, ES): close-only skip + DEFAULT_OHLC_START.
- 4 SPY 5m specs: 5m SPY history filled to 2016-01-04.
- 5 QQQ intraday specs: 5m QQQ early-close bars removed (and history filled).
- 5 IWM 1h specs: 1h IWM gaps filled.

Usage:
    python scripts/backtest/rerun_owner_decisions.py [--ids id1,id2]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from backtest.runner import build_result, update_summary, write_result  # noqa: E402
from backtest.spec import SpecError, load_spec  # noqa: E402

CLOSE_ONLY_REASON = (
    "close-only skip + DEFAULT_OHLC_START=2000-01-01 (owner decision 2026-12-30); "
    "pre-2000 close-only rows excluded from OHLC blocks"
)
SPY_REASON = (
    "5m SPY history filled 2016-01-04..2026-10-01 (+209,986 derived syncster bars; "
    "owner decision rerun 2026-12-30)"
)
QQQ_REASON = (
    "5m QQQ off-grid 18:00Z early-close bars removed (2025-11-28, 2025-12-24; "
    "owner decision rerun 2026-12-30)"
)
QQQ_DAILY_REASON = (
    "5m QQQ history filled 2025-10-28..2026-12-28 (derived syncster + Yahoo) and "
    "2 early-close bars removed; owner decision rerun 2026-12-30"
)
IWM_REASON = (
    "1h IWM gaps filled (+33 derived syncster bars; Yahoo refresh +4 bars for 2026-12-29; "
    "owner decision rerun 2026-12-30)"
)

RERUN_REASONS = {
    # Close-only daily OHLC specs (5).
    "066299cf3dc5d91d": CLOSE_ONLY_REASON,
    "1f8dcaf0f4b7d1c0": CLOSE_ONLY_REASON,
    "35f79339ad39c787": CLOSE_ONLY_REASON,
    "3ace55e26575b86a": CLOSE_ONLY_REASON,
    "acac1e17008be39c": CLOSE_ONLY_REASON,
    # SPY from 5m (4).
    "06844373f85010dc": SPY_REASON,
    "59e8a56be6858dfd": SPY_REASON,
    "709048237771f867": SPY_REASON,
    "b7a254a0e673c208": SPY_REASON,
    # QQQ from 5m (5): 2 1d no-signal caches plus 15m/5m/1h ready specs.
    "36b0616e442cdbe1": QQQ_DAILY_REASON,
    "a705487a122f33fb": QQQ_DAILY_REASON,
    "c00eaa4cf140ac2b": QQQ_REASON,
    "cab3112311184766": QQQ_REASON,
    "f5f88f2fee09ca7b": QQQ_REASON,
    # IWM 1h (5).
    "09596bba17a1f4d2": IWM_REASON,
    "76c09414158d2a6f": IWM_REASON,
    "c6efdd89a6679b01": IWM_REASON,
    "ce2bc9c136c8978f": IWM_REASON,
    "d214beb0af74c2c3": IWM_REASON,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--random-runs", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261229)
    parser.add_argument("--ids", default=None, help="Comma-separated subset of claim ids")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    ids = (
        [x.strip() for x in args.ids.split(",") if x.strip()]
        if args.ids
        else list(RERUN_REASONS)
    )
    unknown = [cid for cid in ids if cid not in RERUN_REASONS]
    if unknown:
        print(f"error: no rerun reason for {unknown}", file=sys.stderr)
        return 2
    for cid in ids:
        spec_path = root / "specs" / f"{cid}.yaml"
        try:
            spec = load_spec(spec_path)
            result = build_result(
                spec_path,
                root=root,
                random_runs=args.random_runs,
                seed=args.seed,
                rerun_reason=RERUN_REASONS[cid],
            )
            write_result(result, root=root)
        except (SpecError, FileNotFoundError, ValueError) as exc:
            print(f"error: {cid}: {exc}", file=sys.stderr)
            return 2
        m = result["metrics"]
        low = (result.get("cost_scenarios") or {}).get("2", {}).get("metrics", {})
        print(
            f"{cid} status={spec.get('status')} trades={m.get('trades')} "
            f"5bp_ret={m.get('total_return')} pf={m.get('profit_factor')} "
            f"2bp_ret={low.get('total_return')} window={result['meta']['window']['start']}",
            flush=True,
        )
    summary = update_summary(root)
    print(
        f"summary: count={summary.get('count')} done={summary.get('done_count')} "
        f"no_signal={summary.get('no_signal_count')} blocked={summary.get('blocked_count')} "
        f"not_run={summary.get('not_run_count')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
