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
    DATA_DIR_DEFAULT,
    JITTER_DEFAULT,
    MAX_DELAY_DEFAULT,
    MAX_RETRIES_DEFAULT,
    POOL_FILE_DEFAULT,
    RETRY_DELAY_DEFAULT,
    GitCommandError,
    push_data_changes,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Commit data/youtube changes (pool sample separately) and push to main. "
            "On a rejected push: fetch, rebase onto the new main, retry up to 3 times "
            "with a short backoff; then fail with a clear message. Prints every step."
        )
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
    parser.add_argument(
        "--max-retries",
        type=int,
        default=MAX_RETRIES_DEFAULT,
        help=f"Retries after a rejected push (default {MAX_RETRIES_DEFAULT}; 3 retries = 4 pushes)",
    )
    parser.add_argument(
        "--retry-delay",
        type=float,
        default=RETRY_DELAY_DEFAULT,
        help=f"First retry delay in seconds, doubled each retry (default {RETRY_DELAY_DEFAULT:g})",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=MAX_DELAY_DEFAULT,
        help=f"Largest retry delay in seconds (default {MAX_DELAY_DEFAULT:g})",
    )
    parser.add_argument("--jitter", type=float, default=JITTER_DEFAULT, help="Retry delay jitter (default 0.25)")
    parser.add_argument("--json", action="store_true", help="Print the result JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = push_data_changes(
            args.repo,
            data_dir=args.data_dir,
            pool_file=args.pool_file,
            message=args.message,
            pool_message=args.pool_message,
            remote=args.remote,
            branch=args.branch,
            max_retries=args.max_retries,
            retry_delay=args.retry_delay,
            max_delay=args.max_delay,
            jitter=args.jitter,
        )
    except GitCommandError as exc:
        print(f"[push-data] FAILED: {exc}", flush=True)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    status = result.get("status")
    if status not in ("pushed", "no_changes", "up_to_date"):
        print(
            f"[push-data] FAILED: {result.get('error') or status} "
            f"(after {result.get('attempts', 0)} attempt(s))",
            flush=True,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
