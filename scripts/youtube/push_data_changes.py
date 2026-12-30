#!/usr/bin/env python3
"""Commit data/youtube changes and push to main with fetch+rebase retry."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from youtube.push_data import (  # noqa: E402
    BASE_DELAY_DEFAULT,
    DATA_DIR_DEFAULT,
    JITTER_DEFAULT,
    MAX_ATTEMPTS_DEFAULT,
    MAX_DELAY_DEFAULT,
    POOL_FILE_DEFAULT,
    push_data_changes,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Commit data/youtube changes (pool sample separately) and push with fetch+rebase retry."
    )
    parser.add_argument("--repo", default=".", help="Repository root (default: current directory)")
    parser.add_argument("--data-dir", default=DATA_DIR_DEFAULT, help="Data directory (default: data/youtube)")
    parser.add_argument("--pool-file", default=POOL_FILE_DEFAULT, help="Proxy pool sample file committed separately")
    parser.add_argument("--message", required=True, help="Commit message for catalog/queue/other data changes")
    parser.add_argument(
        "--pool-message",
        default="data(youtube): proxy pool sample [skip ci]",
        help="Commit message for the proxy pool sample",
    )
    parser.add_argument("--remote", default="origin", help="Git remote (default: origin)")
    parser.add_argument("--branch", default="main", help="Target branch (default: main)")
    parser.add_argument("--max-attempts", type=int, default=MAX_ATTEMPTS_DEFAULT)
    parser.add_argument("--base-delay", type=float, default=BASE_DELAY_DEFAULT)
    parser.add_argument("--max-delay", type=float, default=MAX_DELAY_DEFAULT)
    parser.add_argument("--jitter", type=float, default=JITTER_DEFAULT)
    parser.add_argument("--json", action="store_true", help="Print the result JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = push_data_changes(
        args.repo,
        data_dir=args.data_dir,
        pool_file=args.pool_file,
        message=args.message,
        pool_message=args.pool_message,
        remote=args.remote,
        branch=args.branch,
        max_attempts=args.max_attempts,
        base_delay=args.base_delay,
        max_delay=args.max_delay,
        jitter=args.jitter,
    )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return 0 if result.get("status") in ("pushed", "no_changes") else 1


if __name__ == "__main__":
    raise SystemExit(main())
