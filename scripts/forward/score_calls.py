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

from forward.scorer import ForwardError, run_forward_scoring  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score forward returns for dated channel calls.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    args = parser.parse_args(argv)
    try:
        result = run_forward_scoring(args.root)
    except (ForwardError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    counts = result["counts"]
    print("forward " + " ".join(f"{key}={value}" for key, value in counts.items()))
    print(
        f"Wrote data/forward/calls.json ({counts['eligible_calls']} calls), "
        f"summary.json and summary.md for {counts['channels']} channels"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
