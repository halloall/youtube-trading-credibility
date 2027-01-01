"""Fill the last N months of uploads into the catalog using only free routes.

The listing comes from the cached yt-dlp ``/videos`` flat playlist (the same
free route as ``scripts/youtube/list_uploads.py``).  Missing upload dates come
from the public YouTube watch page ``publishDate`` field, the same free route
already used by ``scripts/forward/fetch_video_dates.py``.  Videos inside the
window are added as ``pending`` / ``route: whisper`` / ``no_captions`` and sent
through the existing whisper queue builder, with no duplicate video ids.
"""

from __future__ import annotations

import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import requests

from .catalog import catalog_path, load_catalog, save_catalog
from .channels import load_channels, select_channels
from .constants import default_channels_file, default_data_dir
from .manifest import build_manifest, load_uploads_cache, manifest_path, save_manifest, save_uploads_cache
from .promotion import enqueue_whisper_rows
from .report import write_whisper_queue
from .util import months_ago, parse_utc, to_utc_iso, utcnow, utcnow_iso

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)
_SIMPLE = re.compile(r'"publishDate":\{"simpleText":"([^"]+)"\}')
_ISO = re.compile(r'"publishDate":"(20\d{2}-\d{2}-\d{2})')
_META = re.compile(r'itemprop="datePublished"\s+content="([^"]+)"')

Logger = Callable[[str], None]


def parse_publish_date(html_text: str) -> str | None:
    """Read a video publish date (YYYY-MM-DD) from YouTube watch page HTML."""
    for pattern in (_ISO, _META):
        match = pattern.search(html_text or "")
        if match:
            text = match.group(1)[:10]
            try:
                return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
            except ValueError:
                pass
    match = _SIMPLE.search(html_text or "")
    if match:
        raw = match.group(1).strip()
        # Premieres and streams prefix the date, e.g. "Premiered Oct 7, 2026".
        dated = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})", raw)
        candidate = dated.group(1) if dated else raw
        for fmt in ("%b %d, %Y", "%B %d, %Y"):
            try:
                return datetime.strptime(candidate, fmt).date().isoformat()
            except ValueError:
                continue
    return None


def _date_part(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    parsed = parse_utc(text)
    if parsed is not None:
        return parsed.date().isoformat()
    return text[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", text) else None


def _fetch_watch_date(
    video_id: str,
    session: requests.Session,
    *,
    timeout: float = 30.0,
) -> str | None:
    response = session.get(
        f"https://www.youtube.com/watch?v={video_id}",
        timeout=timeout,
    )
    if response.status_code != 200:
        return None
    return parse_publish_date(response.text)


def _refresh_listing(
    data_dir: Path,
    channels_file: str | Path | None,
    channel_spec: str,
    log: Logger,
) -> None:
    """Refresh the flat /videos cache through the existing list-uploads route."""
    from .runner import run_list_uploads

    rows, _ = run_list_uploads(
        data_dir=data_dir,
        channels_file=channels_file,
        channel_spec=channel_spec,
        months=12,
        limit=500,
        no_date_filter=True,
        log=log,
    )
    log(f"[history] refreshed listing: {len(rows)} uploads")


def backfill_last_months(
    data_dir: str | Path | None = None,
    *,
    channels_file: str | Path | None = None,
    channel_spec: str = "all",
    months: int = 12,
    refresh_listings: bool = False,
    dry_run: bool = False,
    delay: float = 1.0,
    max_fetch: int = 0,
    session: requests.Session | None = None,
    now_fn: Callable[[], datetime] | None = None,
    log: Logger | None = None,
) -> dict[str, Any]:
    """Merge last-``months`` uploads into the catalog and whisper queue.

    Dates already in the catalog are reused.  Missing dates are fetched from the
    public watch page one request at a time (``delay`` seconds between requests).
    No date is guessed; a missing date is reported in ``failures``.
    """
    data_path = Path(data_dir) if data_dir else default_data_dir()
    logger = log or (lambda msg: None)
    ch_file = Path(channels_file) if channels_file else (data_path / "channels.yaml")
    if not ch_file.exists():
        ch_file = default_channels_file()
    all_channels = load_channels(ch_file)
    selected = select_channels(all_channels, channel_spec)
    now = now_fn() if now_fn else utcnow()
    stamp = to_utc_iso(now) or utcnow_iso()
    cutoff_date = months_ago(now, int(months)).date().isoformat()
    catalog = load_catalog(catalog_path(data_path))
    catalog_before = len(catalog)

    if refresh_listings and not dry_run:
        for channel in selected:
            _refresh_listing(data_path, ch_file, channel.name, logger)

    requester = session or requests.Session()
    if session is None:
        requester.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"})
    fetched = 0
    failures: list[dict[str, str]] = []
    per_channel: dict[str, dict[str, Any]] = {}
    new_rows: list[dict[str, Any]] = []
    queue_before = sum(
        1
        for row in catalog.values()
        if row.get("transcript_status") in ("pending", "failed") and row.get("route") == "whisper"
    )

    for channel in selected:
        cache = load_uploads_cache(data_path, channel.id) or {}
        uploads = [item for item in (cache.get("uploads") or []) if isinstance(item, dict)]
        stats: dict[str, Any] = {
            "uploads_total": len(uploads),
            "in_window_existing": 0,
            "in_window_new": 0,
            "older_stop": None,
            "failures": 0,
            "cutoff": cutoff_date,
        }
        for index, entry in enumerate(uploads):
            video_id = str(entry.get("video_id") or "").strip()
            if not video_id:
                continue
            current = catalog.get(video_id)
            date_iso = _date_part((current or {}).get("published_at"))
            if not date_iso:
                if dry_run:
                    continue
                if max_fetch and fetched >= max_fetch:
                    stats["max_fetch_reached"] = True
                    break
                try:
                    date_iso = _fetch_watch_date(video_id, requester)
                except requests.RequestException as exc:
                    date_iso = None
                    logger(f"[history] {channel.name} | {video_id}: watch page error {exc}")
                fetched += 1
                if delay and delay > 0:
                    time.sleep(delay)
            if not date_iso:
                failures.append({"channel": channel.name, "video_id": video_id, "error": "no_date"})
                stats["failures"] += 1
                continue
            if date_iso < cutoff_date:
                stats["older_stop"] = {"index": index, "video_id": video_id, "date": date_iso}
                break
            if current is not None:
                stats["in_window_existing"] += 1
                continue
            new_rows.append(
                {
                    "video_id": video_id,
                    "channel_id": channel.id,
                    "channel_name": channel.name,
                    "title": entry.get("title") or "",
                    "published_at": f"{date_iso}T00:00:00Z",
                    "duration": entry.get("duration"),
                    "url": entry.get("url") or f"https://www.youtube.com/watch?v={video_id}",
                    "transcript_status": "pending",
                    "route": "whisper",
                    "transcript_reason": "no_captions",
                    "updated_at": stamp,
                }
            )
            stats["in_window_new"] += 1
        per_channel[channel.name] = stats
        logger(
            f"[history] {channel.name}: uploads={stats['uploads_total']} "
            f"in_window_existing={stats['in_window_existing']} "
            f"new={stats['in_window_new']} older_stop={stats['older_stop']} "
            f"failures={stats['failures']}"
        )

    catalog, added_ids = enqueue_whisper_rows(catalog, new_rows, reason="no_captions", now=stamp)
    queue_after = sum(
        1
        for row in catalog.values()
        if row.get("transcript_status") in ("pending", "failed") and row.get("route") == "whisper"
    )
    summary: dict[str, Any] = {
        "command": "promote_candidates_backfill_history",
        "updated_at": stamp,
        "dry_run": bool(dry_run),
        "months": int(months),
        "cutoff": cutoff_date,
        "catalog_before": catalog_before,
        "catalog_after": len(catalog),
        "new_catalog_rows": len(added_ids),
        "added_video_ids": added_ids,
        "queue_before": queue_before,
        "queue_after": queue_after,
        "new_queue_rows": queue_after - queue_before,
        "watch_pages_fetched": fetched,
        "failures": failures,
        "per_channel": per_channel,
    }
    if dry_run:
        return summary

    save_catalog(catalog_path(data_path), catalog)
    write_whisper_queue(data_path, catalog)
    last_run = None
    existing_manifest = manifest_path(data_path)
    if existing_manifest.exists():
        try:
            import json

            last_run = json.loads(existing_manifest.read_text(encoding="utf-8")).get("last_run")
        except (OSError, ValueError):
            last_run = None
    manifest = build_manifest(data_path, all_channels, last_run=last_run)
    save_manifest(data_path, manifest)
    summary["manifest_totals"] = manifest.get("totals")
    return summary
