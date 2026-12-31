#!/usr/bin/env python3
"""Build the price series named by the 40 data-blocked claims (2026-12-31).

Every source is free and needs no login or key: Binance public klines, Yahoo
Finance via yfinance, and Hugging Face syncster 1m files resampled to derived
bars (the raw 1m file is never stored). Outputs use the normal data layout,
Parquet zstd level 17, and the normal manifest entries. No bars are filled or
invented. The existing 40-symbol 1-hour equity cap is not used or changed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.fetch_data_block import BUILD_KEYS, build_data_block  # noqa: E402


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
    built = build_data_block(args.repo_root.resolve(), only=only)
    for key, info in built.items():
        summary = {k: info[k] for k in ("path", "rows", "first", "last", "size_bytes") if k in info}
        print(f"[data-block] {key}: {json.dumps(summary)}")
    print("[data-block] done; manifest updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
