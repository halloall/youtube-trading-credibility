#!/usr/bin/env python3
"""Fetch missing equity/ETF 1h files (no total cap; optional per-run batch size).

Examples:
  .venv/bin/python scripts/data/build_equity_1h.py
  .venv/bin/python scripts/data/build_equity_1h.py --max-new 70
  .venv/bin/python scripts/data/build_equity_1h.py --symbols A MSFT NVDA

The default run fetches every stored daily equity/ETF symbol that has no 1h
file yet. ``--max-new`` only splits a large pull into smaller runs. Existing
1h files are skipped (no duplicates).
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.fetch_equity_1h import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
