#!/usr/bin/env python3
"""Fill missing daily close bars for the ten GEX forward option symbols.

Checks the last 60 stored trading sessions of the stored NDX index daily
series and fetches missing dates from free Yahoo Finance via yfinance through
the existing marketdb source fetcher.  Only missing dates are merged; existing
rows are kept unchanged.  No paid data, login or key.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.daily_close_gap import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
