#!/usr/bin/env python3
"""Refresh or inspect the free proxy pool (data/youtube/proxy_pool.json).

Examples:
  uv run python scripts/youtube/proxy_pool.py --refresh
  uv run python scripts/youtube/proxy_pool.py --refresh --verify-audio --probe-limit 200
  uv run python scripts/youtube/proxy_pool.py --status
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.constants import (  # noqa: E402
    PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
    PROXY_AUDIO_TEST_VIDEO_ID,
    PROXY_AUDIO_TEST_WORKERS,
    PROXY_POOL_MAX_ENTRIES,
    PROXY_POOL_SIZE_DEFAULT,
    default_data_dir,
)
from youtube.proxy_pool import (  # noqa: E402
    load_pool,
    refresh_pool,
    usable_proxies,
)
from youtube.util import utcnow  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Refresh or inspect the free proxy pool")
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    parser.add_argument("--refresh", action="store_true", help="Probe the source lists and save the pool")
    parser.add_argument("--status", action="store_true", help="Print the saved pool health summary")
    parser.add_argument("--probe-limit", type=int, default=PROXY_POOL_SIZE_DEFAULT, help="Probe only the first N entries of each source list")
    parser.add_argument("--max-entries", type=int, default=PROXY_POOL_MAX_ENTRIES, help="Maximum pool entries kept on disk (default 200)")
    parser.add_argument("--probe-workers", type=int, default=30, help="Parallel probe workers")
    parser.add_argument("--probe-timeout", type=float, default=7.0, help="Probe timeout in seconds")
    parser.add_argument(
        "--verify-audio",
        action="store_true",
        help="One real yt-dlp audio try per watch-alive proxy; keep only proxies that deliver audio",
    )
    parser.add_argument(
        "--audio-video-id",
        default=PROXY_AUDIO_TEST_VIDEO_ID,
        help=f"Public test video for the audio try (default {PROXY_AUDIO_TEST_VIDEO_ID})",
    )
    parser.add_argument(
        "--audio-timeout",
        type=float,
        default=PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
        help=f"Timeout per yt-dlp audio try in seconds (default {PROXY_AUDIO_TEST_TIMEOUT_SECONDS:g})",
    )
    parser.add_argument(
        "--audio-workers",
        type=int,
        default=PROXY_AUDIO_TEST_WORKERS,
        help=f"Parallel audio tries (default {PROXY_AUDIO_TEST_WORKERS})",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    if args.refresh:
        stats = refresh_pool(
            data_dir,
            max_entries=args.max_entries,
            probe_limit=args.probe_limit,
            probe_workers=args.probe_workers,
            probe_timeout=args.probe_timeout,
            log=lambda msg: print(msg, flush=True),
            verify_audio=args.verify_audio,
            audio_test_workers=args.audio_workers,
            audio_test_timeout=args.audio_timeout,
            audio_video_id=args.audio_video_id,
        )
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return 0
    pool = load_pool(data_dir)
    now = utcnow()
    usable = usable_proxies(pool, now, limit=args.max_entries)
    failure_reasons: dict[str, int] = {}
    for entry in (pool.get("proxies") or {}).values():
        counts = entry.get("failures_by_reason") if isinstance(entry, dict) else None
        if not isinstance(counts, dict):
            continue
        for reason, count in counts.items():
            if int(count or 0):
                failure_reasons[str(reason)] = failure_reasons.get(str(reason), 0) + int(count or 0)
    last_refresh = pool.get("last_refresh") if isinstance(pool.get("last_refresh"), dict) else {}
    summary = {
        "path": str(data_dir / "proxy_pool.json"),
        "updated_at": pool.get("updated_at"),
        "last_refresh_wall_seconds": last_refresh.get("wall_seconds"),
        "by_source": last_refresh.get("by_source") or {},
        "last_refresh": pool.get("last_refresh"),
        "entries": len(pool.get("proxies") or {}),
        "usable_now": len(usable),
        "failure_reasons": dict(sorted(failure_reasons.items())),
        "top": usable[:10],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
