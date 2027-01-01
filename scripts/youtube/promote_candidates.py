#!/usr/bin/env python3
"""Promote discovery candidates and fill their last 12 months of uploads.

Free routes only:
- promotion reads/writes candidates.yaml and channels.yaml, and skips a channel
  already present in channels.yaml (no duplicate row);
- upload listings come from the cached yt-dlp /videos flat playlist;
- missing upload dates come from the public YouTube watch page publishDate
  field (the same free route as scripts/forward/fetch_video_dates.py);
- new videos join the whisper queue as pending/no_captions, deduped by video id.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from youtube.constants import default_data_dir  # noqa: E402
from youtube.history_backfill import backfill_last_months  # noqa: E402
from youtube.promotion import promote_candidates  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--channels-file", default=None)
    parser.add_argument("--promote", nargs="+", default=[], help="Candidate names/ids/handles to promote")
    parser.add_argument("--backfill-history", action="store_true", help="Fill last N months of uploads into the catalog")
    parser.add_argument("--channel", default="all", help="Channel id/handle/name or comma list for history")
    parser.add_argument("--months", type=int, default=12)
    parser.add_argument("--refresh-listings", action="store_true", help="Refresh /videos flat listing before dating")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between watch-page requests")
    parser.add_argument("--max-fetch", type=int, default=0, help="Optional cap on watch-page requests (0 = none)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    channels_file = Path(args.channels_file) if args.channels_file else data_dir / "channels.yaml"
    candidates_file = data_dir / "candidates.yaml"
    result: dict = {"data_dir": str(data_dir)}
    if args.promote:
        result["promotion"] = promote_candidates(
            candidates_file,
            channels_file,
            args.promote,
            dry_run=args.dry_run,
        )
    if args.backfill_history:
        result["history"] = backfill_last_months(
            data_dir=data_dir,
            channels_file=channels_file,
            channel_spec=args.channel,
            months=args.months,
            refresh_listings=args.refresh_listings,
            dry_run=args.dry_run,
            delay=args.delay,
            max_fetch=args.max_fetch,
            log=lambda msg: print(msg, file=sys.stderr, flush=True),
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
