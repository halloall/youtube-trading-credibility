#!/usr/bin/env python3
"""Score dated, directional claims by forward returns vs a benchmark.

Reads data/claims/, data/youtube/catalog.jsonl, data/blog/index.jsonl and
data/daily/. Writes data/forward/calls.json, summary.json and summary.md.
No fees or slippage are applied.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from forward.scorer import (  # noqa: E402
    ForwardError,
    check_forward_price_freshness,
    format_stale_price_files,
    rebuild_summary_from_calls,
    run_forward_scoring,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score forward returns for dated channel calls.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--check-freshness",
        action="store_true",
        help="Check stored forward results against current price files and exit 1 when stale",
    )
    parser.add_argument(
        "--rebuild-from-calls",
        action="store_true",
        help="Rebuild summary.json and summary.md from stored calls.json without rescanning claims",
    )
    args = parser.parse_args(argv)
    if args.check_freshness:
        stale = check_forward_price_freshness(args.root)
        if stale:
            print(
                "FAIL: stale forward price inputs: "
                + format_stale_price_files(stale),
                file=sys.stderr,
            )
            return 1
        print("PASS: forward price inputs match stored forward results")
        return 0
    if args.rebuild_from_calls:
        try:
            result = rebuild_summary_from_calls(args.root)
        except (ForwardError, FileNotFoundError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        counts = result["counts"]
        print(
            "rebuilt forward summary from stored calls "
            + " ".join(f"{key}={value}" for key, value in counts.items())
        )
        print(
            f"Wrote data/forward/summary.json and summary.md from "
            f"{counts['eligible_calls']} stored calls for {counts['channels']} channels"
        )
        return 0
    try:
        result = run_forward_scoring(args.root)
    except (ForwardError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if result.get("stale_price_files"):
        print(
            "Stale forward price inputs detected and rescored: "
            + format_stale_price_files(result["stale_price_files"])
        )
    counts = result["counts"]
    print("forward " + " ".join(f"{key}={value}" for key, value in counts.items()))
    print(
        f"Wrote data/forward/calls.json ({counts['eligible_calls']} calls), "
        f"summary.json and summary.md for {counts['channels']} channels"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
