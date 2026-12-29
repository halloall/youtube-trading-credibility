#!/usr/bin/env python3
"""Fill missing video upload dates for undated forward calls.

Reads data/forward/excluded_claims.json for video claims excluded with reason
no_date, fetches the public YouTube watch page for each unique video id, reads
the real publishDate value from the page, and stores it in
data/forward/video_dates.json. No date is guessed; a page without a date stays
out and is reported.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from forward.scorer import utc_date  # noqa: E402

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)
_SIMPLE = re.compile(r'"publishDate":\{"simpleText":"([^"]+)"\}')
_ISO = re.compile(r'"publishDate":"(20\d{2}-\d{2}-\d{2})')
_META = re.compile(r'itemprop="datePublished"\s+content="([^"]+)"')


def parse_publish_date(html_text: str) -> str | None:
    """Read a video publish date from YouTube watch page HTML, if present."""
    for pattern in (_ISO, _META):
        match = pattern.search(html_text or "")
        if match:
            parsed = utc_date(match.group(1))
            if parsed:
                return parsed.isoformat()
    match = _SIMPLE.search(html_text or "")
    if match:
        for fmt in ("%b %d, %Y", "%B %d, %Y"):
            try:
                parsed = datetime.strptime(match.group(1).strip(), fmt)
                return parsed.date().isoformat()
            except ValueError:
                continue
    return None


def fetch_missing_video_dates(
    root: Path,
    *,
    delay: float = 1.0,
    max_videos: int = 0,
    session: requests.Session | None = None,
) -> dict:
    excluded_path = root / "data" / "forward" / "excluded_claims.json"
    dates_path = root / "data" / "forward" / "video_dates.json"
    if excluded_path.is_file():
        excluded = json.loads(excluded_path.read_text(encoding="utf-8"))
    else:
        excluded = []
    video_ids: list[str] = []
    for row in excluded:
        if not isinstance(row, dict):
            continue
        if row.get("reason") != "no_date" or row.get("source_type") not in ("video", "youtube"):
            continue
        video_id = str(row.get("source_id") or "")
        if video_id and video_id not in video_ids:
            video_ids.append(video_id)
    if max_videos > 0:
        video_ids = video_ids[:max_videos]
    existing: dict = {}
    if dates_path.is_file():
        try:
            loaded = json.loads(dates_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing = loaded
        except (OSError, json.JSONDecodeError):
            existing = {}
    requester = session or requests.Session()
    headers = {"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"}
    fetched = 0
    failed: list[str] = []
    for index, video_id in enumerate(video_ids):
        if video_id in existing:
            continue
        url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            response = requester.get(url, headers=headers, timeout=30)
            date_iso = parse_publish_date(response.text) if response.status_code == 200 else None
        except requests.RequestException:
            date_iso = None
        if date_iso:
            existing[video_id] = {
                "date": date_iso,
                "published_at": f"{date_iso}T00:00:00Z",
                "source": "YouTube watch page publishDate",
            }
            fetched += 1
        else:
            failed.append(video_id)
        if delay and index < len(video_ids) - 1:
            time.sleep(delay)
    dates_path.parent.mkdir(parents=True, exist_ok=True)
    dates_path.write_text(
        json.dumps(dict(sorted(existing.items())), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "requested_video_ids": len(video_ids),
        "fetched": fetched,
        "failed": failed,
        "stored_total": len(existing),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--delay", type=float, default=1.0)
    parser.add_argument("--max-videos", type=int, default=0)
    args = parser.parse_args(argv)
    result = fetch_missing_video_dates(
        Path(args.root).resolve(), delay=args.delay, max_videos=args.max_videos
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
