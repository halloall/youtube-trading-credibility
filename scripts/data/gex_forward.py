#!/usr/bin/env python3
"""Append stored options GEX snapshots and fill due forward returns.

Reads every stored ``data/options/YYYY-MM-DD/gex.parquet`` and
``chains.parquet`` plus the stored daily bars, then writes
``data/options/gex_forward.parquet``.  Offline only: no HTTP calls.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) in sys.path:
    sys.path.remove(str(SRC))
sys.path.insert(0, str(SRC))

from options_archive.gex_forward import update_gex_forward  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Write one forward row per stored options day and symbol into "
            "data/options/gex_forward.parquet, and fill next-day, 1-week, "
            "1-month and 1-quarter close-to-close returns when daily bars "
            "have reached each horizon."
        )
    )
    parser.add_argument(
        "--repo-root",
        default=".",
        help="Repository root containing data/options and data/daily (default: .)",
    )
    parser.add_argument(
        "--options-dir",
        default=None,
        help="Options archive root (default: <repo-root>/data/options)",
    )
    parser.add_argument(
        "--daily-dir",
        default=None,
        help="Daily bars root (default: <repo-root>/data/daily)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output Parquet path (default: <options-dir>/gex_forward.parquet)",
    )
    parser.add_argument("--json", action="store_true", help="Print the full result JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = update_gex_forward(
            Path(args.repo_root),
            options_dir=args.options_dir,
            daily_dir=args.daily_dir,
            output_path=args.output,
        )
    except Exception as exc:  # noqa: BLE001 - keep CLI failure readable
        print(f"gex-forward: FAILED: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        horizons = result["filled_by_horizon"]
        print(
            f"gex-forward: days={result['days']} rows={result['rows']} "
            f"returns_filled={result['returns_filled']} "
            f"next_day={horizons['return_next_day']} "
            f"1w={horizons['return_1w']} "
            f"1m={horizons['return_1m']} "
            f"1q={horizons['return_1q']} "
            f"base_close_missing={result['base_close_missing']} "
            f"path={result['path']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
