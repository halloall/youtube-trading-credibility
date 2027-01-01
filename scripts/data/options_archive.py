#!/usr/bin/env python3
"""Fetch one day of CBOE option chains and Bullflow closing GEX/flow summaries."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
# Put src first so this script's own name (options_archive.py) cannot shadow
# the options_archive package when PYTHONPATH=src is already set.
if str(SRC) in sys.path:
    sys.path.remove(str(SRC))
sys.path.insert(0, str(SRC))

from options_archive.archive import DEFAULT_SYMBOLS, run_archive  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Store raw CBOE delayed option chains and Bullflow closing GEX/flow "
            "summaries under data/options/YYYY-MM-DD/ with a per-day index."
        )
    )
    parser.add_argument("--date", default=None, help="Archive day YYYY-MM-DD (default: UTC today)")
    parser.add_argument(
        "--symbols",
        default="",
        help="Comma- or space-separated symbols (default: " + ",".join(DEFAULT_SYMBOLS) + ")",
    )
    parser.add_argument(
        "--data-dir",
        default="data/options",
        help="Archive root (default: data/options)",
    )
    parser.add_argument("--timeout", type=float, default=30.0, help="Per-request timeout in seconds")
    parser.add_argument("--json", action="store_true", help="Print the full result JSON")
    return parser


def _parse_symbols(value: str) -> list[str] | None:
    parts = [part for part in re.split(r"[,\s]+", (value or "").strip()) if part]
    return parts or None


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = run_archive(
            Path(args.data_dir),
            date_str=args.date,
            symbols=_parse_symbols(args.symbols),
            timeout=args.timeout,
        )
    except Exception as exc:  # noqa: BLE001 - unexpected setup/usage failure
        print(f"options-archive: FAILED: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"options-archive: date={result['date']} status={result['status']} "
            f"stored={result['stored']} failed={result['failed']} "
            f"total={result['total']} http_calls={result['http_calls']}"
        )
        if result["status"] == "skipped":
            print(f"options-archive: skipped ({result.get('reason', 'already_stored')})")
        for row in result.get("rows", []):
            if row.get("status") != "stored":
                print(
                    "options-archive: failed "
                    f"{row.get('source')}/{row.get('feed')}/{row.get('symbol')} "
                    f"http={row.get('http_status')} error={row.get('error')}"
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
