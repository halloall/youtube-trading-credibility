#!/usr/bin/env python3
"""Fetch one compact day of options chains, raw gzip, and GEX summaries."""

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

from options_archive.archive import (  # noqa: E402
    DEFAULT_SYMBOLS,
    SIZE_LIMIT_BYTES,
    ArchiveSizeError,
    migrate_legacy_day,
    run_archive,
    update_gex_with_derived,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Store raw gzip source responses for SPY/QQQ/IWM/NDX and compact "
            "chains.parquet / gex.parquet tables for all symbols under "
            "data/options/YYYY-MM-DD/ with a per-day index. GEX columns are "
            "derived from stored CBOE chains; Bullflow total_net_gex is kept."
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
    parser.add_argument(
        "--max-day-bytes",
        type=int,
        default=SIZE_LIMIT_BYTES,
        help=f"Fail when stored content bytes for the day exceed this limit (default {SIZE_LIMIT_BYTES})",
    )
    parser.add_argument(
        "--migrate-legacy",
        action="store_true",
        help="Offline: convert an old flat raw JSON day at --date into the compact layout",
    )
    parser.add_argument(
        "--derive-gex",
        action="store_true",
        help=(
            "Offline: recompute CBOE-derived GEX columns in gex.parquet from "
            "chains.parquet for --date, preserving Bullflow total_gex"
        ),
    )
    parser.add_argument("--json", action="store_true", help="Print the full result JSON")
    return parser


def _parse_symbols(value: str) -> list[str] | None:
    parts = [part for part in re.split(r"[,\s]+", (value or "").strip()) if part]
    return parts or None


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.migrate_legacy and args.derive_gex:
            print(
                "options-archive: FAILED: use only one of --migrate-legacy or --derive-gex",
                file=sys.stderr,
            )
            return 1
        if args.derive_gex:
            if not args.date:
                print("options-archive: FAILED: --derive-gex needs --date YYYY-MM-DD", file=sys.stderr)
                return 1
            result = update_gex_with_derived(
                Path(args.data_dir),
                args.date,
                max_day_bytes=args.max_day_bytes,
            )
        elif args.migrate_legacy:
            if not args.date:
                print("options-archive: FAILED: --migrate-legacy needs --date YYYY-MM-DD", file=sys.stderr)
                return 1
            result = migrate_legacy_day(
                Path(args.data_dir),
                args.date,
                max_day_bytes=args.max_day_bytes,
            )
        else:
            result = run_archive(
                Path(args.data_dir),
                date_str=args.date,
                symbols=_parse_symbols(args.symbols),
                timeout=args.timeout,
                max_day_bytes=args.max_day_bytes,
            )
    except ArchiveSizeError as exc:
        print(
            f"options-archive: FAILED size limit exceeded date={exc.date} "
            f"stored_bytes={exc.stored_bytes} limit_bytes={exc.limit_bytes} "
            f"index={exc.index_path}",
            file=sys.stderr,
        )
        return 2
    except Exception as exc:  # noqa: BLE001 - unexpected setup/usage failure
        print(f"options-archive: FAILED: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"options-archive: date={result['date']} status={result['status']} "
            f"stored={result['stored']} failed={result['failed']} "
            f"total={result['total']} http_calls={result['http_calls']} "
            f"uncompressed_bytes={result['uncompressed_bytes']} "
            f"stored_bytes={result['stored_bytes']} "
            f"size_limit_bytes={result['size_limit_bytes']} "
            f"size_limit_ok={result['size_limit_ok']} "
            f"file_count={result['file_count']}"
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
