#!/usr/bin/env python3
"""One command to rebuild the full local dataset, samples, manifest and run validation."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def run(script: str, *args: str) -> int:
    cmd = [sys.executable, str(REPO_ROOT / "scripts" / script), *args]
    print(f"\n=== {' '.join(cmd)} ===")
    return subprocess.run(cmd).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fork-dir", default=None, help="path to halloall/download/history")
    parser.add_argument("--skip-daily", action="store_true")
    parser.add_argument("--skip-intraday", action="store_true")
    parser.add_argument("--skip-binance", action="store_true")
    parser.add_argument("--skip-yahoo-intraday", action="store_true")
    args = parser.parse_args(argv)

    status = 0
    if not args.skip_daily:
        status |= run("build_daily.py")
    if not args.skip_intraday:
        extra = []
        if args.fork_dir:
            extra += ["--fork-dir", args.fork_dir]
        if args.skip_binance:
            extra.append("--skip-binance")
        if args.skip_yahoo_intraday:
            extra.append("--skip-yahoo")
        status |= run("build_intraday.py", *extra)
    status |= run("make_samples.py")
    status |= run("validate.py", "--samples")
    print(f"\n[build_all] exit status {status}")
    return 0 if status == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
