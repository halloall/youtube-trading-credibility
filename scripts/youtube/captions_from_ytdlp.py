#!/usr/bin/env python3
"""Backfill free captions through the proxy pool for tracked channels with no text.

Uses the repo's free sources only: RSS feeds, cached /videos upload listings and
yt-dlp metadata/subtitles through the free proxy pool.  No Apify, Supadata,
TubeAlfred, savenow or other paid route is called.  New transcripts use catalog
route ``ytdlp_proxy``; videos with no captions are queued as pending/whisper.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from youtube.captions_from_ytdlp import CAPTION_ROUTE, fetch_captions_from_ytdlp  # noqa: E402
from youtube.catalog import catalog_path, load_catalog, merge_catalog, save_catalog  # noqa: E402
from youtube.channels import load_channels, select_channels  # noqa: E402
from youtube.constants import (  # noqa: E402
    PROXY_MAX_TRIES_DEFAULT,
    PROXY_POOL_SIZE_DEFAULT,
    default_channels_file,
    default_data_dir,
)
from youtube.manifest import build_manifest, load_uploads_cache, save_manifest  # noqa: E402
from youtube.proxy_pool import ProxyPool  # noqa: E402
from youtube.rss import fetch_channel_rss  # noqa: E402
from youtube.runner import rss_row_to_catalog  # noqa: E402
from youtube.storage import load_transcript_index, upsert_transcript  # noqa: E402
from youtube.transcript import build_transcript_row  # noqa: E402
from youtube.util import months_ago, parse_utc, utcnow, utcnow_iso  # noqa: E402


def _log(msg: str) -> None:
    print(msg, flush=True)


def _is_zero_transcript_channel(channel_id: str, catalog: dict[str, dict], uploads: list[dict]) -> bool:
    rows = [r for r in catalog.values() if str(r.get("channel_id") or "") == channel_id]
    if any(r.get("transcript_status") == "ok" for r in rows):
        return False
    if any(r.get("transcript_status") == "ok" for r in uploads if isinstance(r, dict)):
        return False
    return True


def _channel_order(channel_id: str, rss_rows: list[dict], uploads: list[dict], catalog: dict[str, dict]) -> list[str]:
    """Newest-first order: RSS (latest 15) first, then /videos listing order."""
    ids: list[str] = []
    seen: set[str] = set()
    for row in rss_rows:
        vid = str(row.get("video_id") or "").strip()
        if vid and vid not in seen:
            ids.append(vid)
            seen.add(vid)
    for row in uploads:
        vid = str(row.get("video_id") or "").strip()
        if vid and vid not in seen:
            ids.append(vid)
            seen.add(vid)
    return ids


def _skip_for_queue(row: dict | None) -> bool:
    if not row:
        return False
    if row.get("transcript_status") == "ok":
        return True
    if row.get("transcript_status") == "unavailable" and row.get("transcript_reason") == "members_only":
        return True
    if row.get("route") == "whisper" and row.get("transcript_reason") == "no_captions":
        return True
    return False


def run(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir)
    all_channels = load_channels(args.channels_file or default_channels_file())
    selected = select_channels(all_channels, args.channel)
    cutoff_dt = months_ago(utcnow(), int(args.months))
    cutoff_iso = cutoff_dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    catalog = load_catalog(catalog_path(data_dir))
    transcript_index = load_transcript_index(data_dir)

    # Free upload listing inputs: RSS + cached /videos listing.
    rss_by_channel: dict[str, list[dict]] = {}
    uploads_by_channel: dict[str, list[dict]] = {}
    stats: dict[str, dict] = {}
    for ch in selected:
        ch_rows = [r for r in catalog.values() if str(r.get("channel_id") or "") == ch.id]
        rss_rows: list[dict] = []
        try:
            rss_rows = fetch_channel_rss(ch.id)
        except Exception as exc:  # noqa: BLE001
            _log(f"[rss] {ch.name}: ERROR {exc}")
        rss_by_channel[ch.id] = rss_rows
        incoming = [rss_row_to_catalog(r, ch) for r in rss_rows if r.get("video_id")]
        catalog, added = merge_catalog(catalog, incoming)
        _log(f"[rss] {ch.name}: {len(rss_rows)} entries, {len(added)} new")
        cache = load_uploads_cache(data_dir, ch.id) or {}
        uploads = [u for u in (cache.get("uploads") or []) if isinstance(u, dict)]
        uploads_by_channel[ch.id] = uploads
        stats[ch.id] = {
            "name": ch.name,
            "uploads_listed": len(uploads),
            "rss_entries": len(rss_rows),
            "listed_ids": _channel_order(ch.id, rss_rows, uploads, catalog),
            "inspected": 0,
            "transcripts": 0,
            "manual": 0,
            "auto": 0,
            "no_captions": 0,
            "proxy_failed": 0,
            "unavailable": 0,
            "old": 0,
            "skipped_already": 0,
            "errors": 0,
            "done": False,
        }
        _log(f"[list] {ch.name}: {len(uploads)} uploads (cache) + {len(rss_rows)} RSS entries")

    # Only channels with 0 transcripts in the catalog are eligible.
    eligible = []
    for ch in selected:
        rows = [r for r in catalog.values() if str(r.get("channel_id") or "") == ch.id]
        ok_count = sum(1 for r in rows if r.get("transcript_status") == "ok")
        if ok_count:
            stats[ch.id]["done"] = True
            _log(f"[skip] {ch.name}: already has {ok_count} transcripts")
        else:
            eligible.append(ch)

    pool = ProxyPool(
        data_dir,
        max_tries=int(args.max_proxy_tries),
        pool_size=int(args.proxy_pool_size),
        log=_log,
    )

    cursors = {ch.id: 0 for ch in eligible}
    inspected_total = 0
    stop_reason = ""
    proxy_success = 0
    while inspected_total < int(args.max_videos):
        if pool.exhausted:
            stop_reason = "proxy_pool_exhausted"
            _log("[stop] proxy pool exhausted")
            break
        made_progress = False
        for ch in eligible:
            if inspected_total >= int(args.max_videos):
                break
            st = stats[ch.id]
            if st["done"]:
                continue
            order = st["listed_ids"]
            cursor = cursors[ch.id]
            # Find the next candidate to inspect.
            video_id = ""
            while cursor < len(order):
                vid = order[cursor]
                cursor += 1
                row = catalog.get(vid)
                if _skip_for_queue(row):
                    st["skipped_already"] += 1
                    continue
                if vid in transcript_index:
                    st["skipped_already"] += 1
                    continue
                published = parse_utc(str((row or {}).get("published_at") or ""))
                if published is not None and published < cutoff_dt:
                    st["old"] += 1
                    st["done"] = True
                    _log(f"[old] {ch.name}: reached uploads older than cutoff")
                    break
                video_id = vid
                break
            cursors[ch.id] = cursor
            if st["done"]:
                continue
            if not video_id:
                st["done"] = True
                _log(f"[done] {ch.name}: no more uploads")
                continue

            made_progress = True
            row = catalog.get(video_id) or {"video_id": video_id, "channel_id": ch.id, "channel_name": ch.name}
            workdir = Path(tempfile.mkdtemp(prefix="ytdlp-proxy-captions-"))
            try:
                result = fetch_captions_from_ytdlp(
                    video_id,
                    ch.lang,
                    pool=pool,
                    max_tries=int(args.max_proxy_tries),
                    workdir=workdir,
                    log=_log,
                )
            finally:
                shutil.rmtree(workdir, ignore_errors=True)

            status = str(result.get("status") or "")
            if status == "pool_exhausted":
                stop_reason = "proxy_pool_exhausted"
                _log(f"[stop] proxy pool exhausted at {ch.name} | {video_id}")
                break
            st["inspected"] += 1
            inspected_total += 1
            now = utcnow_iso()
            if status in ("transcript", "no_captions"):
                meta = result.get("metadata") or {}
                published = meta.get("published_at")
                # Merge metadata, then apply the transcript/queue state.
                catalog, _ = merge_catalog(catalog, [{**meta, "video_id": video_id, "channel_id": ch.id, "channel_name": ch.name}])
                row = catalog.get(video_id) or row
                if published and parse_utc(str(published)) and parse_utc(str(published)) < cutoff_dt:
                    st["old"] += 1
                    st["done"] = True
                    save_catalog(catalog_path(data_dir), catalog)
                    _log(f"[old] {ch.name} | {video_id} | {published} is older than cutoff")
                    continue
                if status == "transcript":
                    transcript_row = build_transcript_row(
                        video_id=video_id,
                        channel_id=ch.id,
                        channel_name=row.get("channel_name") or ch.name,
                        title=row.get("title") or "",
                        published_at=row.get("published_at"),
                        duration=row.get("duration"),
                        url=row.get("url"),
                        description=row.get("description"),
                        language=result.get("language"),
                        transcript_source=str(result.get("source") or "auto"),
                        fetched_at=now,
                        text=str(result.get("text") or ""),
                        segments=list(result.get("segments") or []),
                    )
                    upsert_transcript(data_dir, transcript_row)
                    transcript_index[video_id] = {
                        "transcript_source": transcript_row.get("transcript_source"),
                        "language": transcript_row.get("language"),
                    }
                    catalog, _ = merge_catalog(
                        catalog,
                        [
                            {
                                "video_id": video_id,
                                "channel_id": ch.id,
                                "channel_name": row.get("channel_name") or ch.name,
                                "transcript_status": "ok",
                                "transcript_source": result.get("source") or "auto",
                                "language": result.get("language"),
                                "transcript_reason": None,
                                "route": CAPTION_ROUTE,
                                "fetched_at": now,
                                "updated_at": now,
                            }
                        ],
                    )
                    save_catalog(catalog_path(data_dir), catalog)
                    st["transcripts"] += 1
                    st["manual" if (result.get("source") == "manual") else "auto"] += 1
                    proxy_success += 1
                    _log(
                        f"[stored] {ch.name} | {video_id} | {result.get('source')} | "
                        f"{result.get('language')} | {len(result.get('text') or '')} chars"
                    )
                else:
                    catalog, _ = merge_catalog(
                        catalog,
                        [
                            {
                                "video_id": video_id,
                                "channel_id": ch.id,
                                "channel_name": row.get("channel_name") or ch.name,
                                "transcript_status": "pending",
                                "transcript_reason": "no_captions",
                                "route": "whisper",
                                "transcript_source": None,
                                "language": None,
                                "fetched_at": None,
                                "updated_at": now,
                            }
                        ],
                    )
                    save_catalog(catalog_path(data_dir), catalog)
                    st["no_captions"] += 1
                    _log(f"[whisper] {ch.name} | {video_id} | no captions; queued route whisper")
            elif status == "unavailable":
                catalog, _ = merge_catalog(
                    catalog,
                    [
                        {
                            "video_id": video_id,
                            "channel_id": ch.id,
                            "channel_name": row.get("channel_name") or ch.name,
                            "transcript_status": "unavailable",
                            "transcript_reason": "unavailable",
                            "route": None,
                            "updated_at": now,
                        }
                    ],
                )
                save_catalog(catalog_path(data_dir), catalog)
                st["unavailable"] += 1
            else:
                st["proxy_failed"] += 1
                _log(f"[proxy-failed] {ch.name} | {video_id} | {result.get('reason')}")
            if args.sleep_max > 0:
                time.sleep(max(0.0, float(args.sleep_max) if args.sleep_max <= args.sleep_min else (args.sleep_min + args.sleep_max) / 2))

            if inspected_total >= int(args.max_videos):
                stop_reason = "video_cap_reached"
                _log(f"[stop] video cap reached: {inspected_total}/{args.max_videos} inspected")
                break
        if not made_progress:
            stop_reason = stop_reason or "no_more_candidates"
            break
        if inspected_total >= int(args.max_videos):
            stop_reason = stop_reason or "video_cap_reached"
            break

    save_catalog(catalog_path(data_dir), catalog)
    proxy_summary = pool.summary()
    proxy_summary["caption_transcripts"] = proxy_success
    proxy_summary["attempts_this_run"] = int(pool.tried)
    proxy_summary["success_rate"] = round(proxy_success / pool.tried, 4) if pool.tried else None
    proxy_summary["stop_reason"] = stop_reason
    per_channel = {cid: {k: v for k, v in st.items() if k not in ("listed_ids",)} for cid, st in stats.items()}
    summary = {
        "started_at": None,
        "finished_at": utcnow_iso(),
        "source": "ytdlp_proxy",
        "months": int(args.months),
        "cutoff": cutoff_iso,
        "max_videos": int(args.max_videos),
        "inspected_total": inspected_total,
        "stop_reason": stop_reason,
        "proxy": proxy_summary,
        "per_channel": per_channel,
    }
    manifest = build_manifest(
        data_dir,
        all_channels,
        last_run={
            "command": "captions_from_ytdlp",
            "started_at": summary["started_at"],
            "finished_at": summary["finished_at"],
            "params": vars(args),
            "stop_kind": stop_reason,
            "stop_reason": stop_reason,
            "proxy": proxy_summary,
            "channels": per_channel,
        },
    )
    save_manifest(data_dir, manifest)
    out_path = data_dir / "captions_from_ytdlp_summary.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _log("=== captions_from_ytdlp summary ===")
    _log(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Backfill free YouTube captions via yt-dlp and the proxy pool")
    p.add_argument("--data-dir", default=str(default_data_dir()))
    p.add_argument("--channels-file", default=str(default_channels_file()))
    p.add_argument("--channel", default="all")
    p.add_argument("--months", type=int, default=12)
    p.add_argument("--max-videos", type=int, default=120, help="Max videos inspected this run (newest first per channel)")
    p.add_argument("--max-proxy-tries", type=int, default=PROXY_MAX_TRIES_DEFAULT)
    p.add_argument("--proxy-pool-size", type=int, default=PROXY_POOL_SIZE_DEFAULT)
    p.add_argument("--sleep-min", type=float, default=0.0)
    p.add_argument("--sleep-max", type=float, default=0.0)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
