#!/usr/bin/env python3
"""Build free target data-gap series (2027-01-02): GLD 5m and PEOPLE bars.

Free sources only: Yahoo GLD 5m (60d) + HF syncster GLD 1m derived older 5m
bars (derived only, raw 1m not stored), and Binance PEOPLEUSDT klines
(1d/5m/15m/1h/4h). No key, login or paid data. No bars are filled.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.fetch_target_gap_fill import BUILD_KEYS, build_target_gap_fill  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--only",
        default=None,
        help=f"comma-separated subset of {','.join(BUILD_KEYS)} (default: all)",
    )
    args = parser.parse_args(argv)
    only = None
    if args.only:
        only = [item.strip() for item in args.only.split(",") if item.strip()]
        bad = sorted(set(only) - set(BUILD_KEYS))
        if bad:
            parser.error(f"unknown --only item(s): {', '.join(bad)}")
    built = build_target_gap_fill(args.repo_root.resolve(), only=only)
    for key, info in built.items():
        summary = {k: info[k] for k in ("path", "rows", "first", "last", "size_bytes", "row_count_check") if k in info}
        print(f"[target-gap] {key}: {json.dumps(summary)}")
    print("[target-gap] done; manifest updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
