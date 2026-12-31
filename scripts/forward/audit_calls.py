#!/usr/bin/env python3
"""Recompute every stored forward call and write data/forward/call_audit.csv.

The audit uses the same entry, exit, realised-return and hit definition as
src/forward/scorer.py and docs/forward-returns.md. It reads the stored calls
and stored daily price files only; it never edits them.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from forward.audit import AUDIT_CSV_RELATIVE, write_call_audit  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Write the call-by-call forward audit CSV from stored daily data."
    )
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    args = parser.parse_args(argv)
    path, summary = write_call_audit(args.root)
    totals = summary.get("totals") or {}
    per_horizon = []
    for key, _label, _days in (
        ("1w", "1 week", 5),
        ("1m", "1 month", 21),
        ("1q", "1 quarter", 63),
        ("1y", "1 year", 252),
    ):
        horizon = (totals.get("horizons") or {}).get(key) or {}
        per_horizon.append(
            f"{key} n={horizon.get('n', 0)} no_data={horizon.get('no_data', 0)}"
        )
    print(
        f"wrote {AUDIT_CSV_RELATIVE.as_posix()} for {summary.get('calls_audited', 0)} calls; "
        f"calls with no stored data at any horizon: {summary.get('calls_with_no_stored_data', 0)}; "
        + ", ".join(per_horizon)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
