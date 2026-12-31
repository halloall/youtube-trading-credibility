#!/usr/bin/env python3
"""Fetch missing free 1h series: crypto (Binance full history) and DXY/VIX/VIX3M (Yahoo 2y).

Run with no arguments to fill every missing series; use ``--only`` to retry a
subset. Existing files are never overwritten (no duplicate series). Sources
are free, with no key and no login.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.fetch_free_1h import CRYPTO_1H, YAHOO_INDEX_1H, build_free_1h  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--only",
        default=None,
        help=f"comma-separated subset of {','.join(list(CRYPTO_1H) + list(YAHOO_INDEX_1H))} (default: all)",
    )
    args = parser.parse_args(argv)
    only = None
    if args.only:
        only = [item.strip() for item in args.only.split(",") if item.strip()]
        known = set(CRYPTO_1H) | set(YAHOO_INDEX_1H)
        bad = sorted(set(only) - known)
        if bad:
            parser.error(f"unknown --only item(s): {', '.join(bad)}")
    result = build_free_1h(args.repo_root.resolve(), only=only)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
