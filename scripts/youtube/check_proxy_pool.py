#!/usr/bin/env python3
"""Check the scored free proxy pool against YouTube's audio endpoint.

Each proxy in data/youtube/proxy_pool.json gets one real yt-dlp audio try with a
short timeout (default 25 s).  Working proxies stay in the pool with fresh health
and a new score; failed proxies are dropped and their reason is recorded.

Examples:
  uv run python scripts/youtube/check_proxy_pool.py
  uv run python scripts/youtube/check_proxy_pool.py --timeout 20 --workers 8
  uv run python scripts/youtube/check_proxy_pool.py --keep-failed
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.constants import (  # noqa: E402
    PROXY_AUDIO_CHECK_TIMEOUT_SECONDS,
    PROXY_AUDIO_TEST_VIDEO_ID,
    PROXY_AUDIO_TEST_WORKERS,
    PROXY_POOL_MAX_ENTRIES,
    default_data_dir,
)
from youtube.proxy_pool import check_pool  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check the scored free proxy pool against YouTube audio")
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    parser.add_argument(
        "--timeout",
        type=float,
        default=PROXY_AUDIO_CHECK_TIMEOUT_SECONDS,
        help=f"Timeout per audio try in seconds (default {PROXY_AUDIO_CHECK_TIMEOUT_SECONDS:g})",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=PROXY_AUDIO_TEST_WORKERS,
        help=f"Parallel audio tries (default {PROXY_AUDIO_TEST_WORKERS})",
    )
    parser.add_argument(
        "--video-id",
        default=PROXY_AUDIO_TEST_VIDEO_ID,
        help=f"Short public test video (default {PROXY_AUDIO_TEST_VIDEO_ID})",
    )
    parser.add_argument(
        "--keep-failed",
        action="store_true",
        help="Keep failed proxies in the pool (marked audio_ok=false) instead of dropping them",
    )
    parser.add_argument(
        "--max-entries",
        type=int,
        default=PROXY_POOL_MAX_ENTRIES,
        help=f"Maximum pool entries kept on disk (default {PROXY_POOL_MAX_ENTRIES})",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    stats = check_pool(
        data_dir,
        timeout=args.timeout,
        workers=args.workers,
        video_id=args.video_id,
        keep_failed=args.keep_failed,
        max_entries=args.max_entries,
        log=lambda msg: print(msg, flush=True),
    )
    summary = {key: value for key, value in stats.items() if key != "results"}
    summary["path"] = str(data_dir / "proxy_pool.json")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
