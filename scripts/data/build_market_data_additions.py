#!/usr/bin/env python3
"""Build the three new free market series: TQQQ daily, BTC-USD 4h, NIFTY 50 1m.

Sources (free, no login, no key, no paid data):
- TQQQ daily: Yahoo Finance via yfinance, full history, split and dividend
  adjusted like the other daily series (Hugging Face checked first).
- BTC-USD 4h: Binance public klines BTCUSDT 4h via data-api.binance.vision,
  full history from the first kline.
- NIFTY 50 1m: Hugging Face Juhimishra/msx-india-nifty50 (CC0 1.0), NIFTY 50
  index rows only, IST to UTC, paise / 100, volume 0.

Outputs use Parquet zstd level 17 and update data/manifest.json. No bars are
filled or invented. These three series do not use or change the 40-symbol
1-hour equity cap.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.fetch_market_data import build_additions  # noqa: E402

CHOICES = ("tqqq", "btc_4h", "nifty_1m")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--only",
        default=None,
        help="comma-separated subset of tqqq,btc_4h,nifty_1m (default: all three)",
    )
    parser.add_argument(
        "--btc-end-utc",
        default=None,
        help="optional inclusive Binance fetch end (ISO UTC, e.g. 2026-12-31T04:00:00Z)",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=None,
        help="cache dir for NIFTY 50 day files (default: <repo>/data/_cache/market_data_additions)",
    )
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    only = None
    if args.only:
        only = [item.strip() for item in args.only.split(",") if item.strip()]
        bad = sorted(set(only) - set(CHOICES))
        if bad:
            parser.error(f"unknown --only item(s): {', '.join(bad)}; choices are {', '.join(CHOICES)}")
    built = build_additions(
        root,
        only=only,
        btc_end_utc=args.btc_end_utc,
        cache_dir=args.cache_dir,
    )
    for key, info in built.items():
        summary = {k: info[k] for k in ("path", "rows", "first", "last", "size_bytes") if k in info}
        print(f"[market-data] {key}: {json.dumps(summary)}")
    print("[market-data] done; manifest updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
