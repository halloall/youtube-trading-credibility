#!/usr/bin/env python3
"""Run the independent read-only backtest and forward-call audit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from . import audit_backtests, audit_forward
except ImportError:  # direct script execution
    import audit_backtests  # type: ignore
    import audit_forward  # type: ignore

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the independent audit.")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--json", default="", help="Optional path to write full JSON results")
    args = parser.parse_args(argv)
    root = Path(args.root)
    backtests = audit_backtests.run_backtest_audit(root)
    forward = audit_forward.run_forward_audit(root)
    combined = {"backtests": backtests, "forward": forward}
    if args.json:
        Path(args.json).write_text(json.dumps(combined, indent=2), encoding="utf-8")
    print("BACKTEST TOTALS")
    print(json.dumps(backtests["totals"], indent=2))
    print("FORWARD TOTALS")
    print(json.dumps(forward["totals"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
