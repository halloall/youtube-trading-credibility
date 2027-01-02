#!/usr/bin/env python3
"""Write the stored in-range native-caption backlog for the promoted channels."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.backlog import write_promoted_caption_backlog  # noqa: E402
from youtube.constants import default_data_dir  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default=None, help="YouTube data directory (default: data/youtube)")
    parser.add_argument(
        "--out",
        default=None,
        help="Output JSON (default: <data-dir>/promoted_caption_backlog.json)",
    )
    parser.add_argument("--months", type=int, default=12, help="Month window for in-range rows (default: 12)")
    args = parser.parse_args(argv)
    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    target = Path(args.out) if args.out else data_dir / "promoted_caption_backlog.json"
    payload = write_promoted_caption_backlog(target, data_dir=data_dir, months=args.months)
    total = payload["totals"]
    print(
        f"Wrote promoted caption backlog: {total['rows']} rows across {total['channels']} channels "
        f"(dated {total['dated_rows']}, undated {total['undated_rows']}, "
        f"cached no_captions excluded {total['cached_no_captions_excluded']}) -> {target}"
    )
    for channel in payload["channels"]:
        date_range = channel["date_range"]
        if date_range["dated_rows"] and date_range["undated_rows"]:
            span = f"{date_range['earliest'][:10]}..{date_range['latest'][:10]} + {date_range['undated_rows']} undated"
        elif date_range["dated_rows"]:
            span = f"{date_range['earliest'][:10]}..{date_range['latest'][:10]}"
        elif channel["count"]:
            span = f"undated ({date_range['undated_rows']})"
        else:
            span = "none"
        print(f"  {channel['channel_name']}: {channel['count']} rows | {span}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
