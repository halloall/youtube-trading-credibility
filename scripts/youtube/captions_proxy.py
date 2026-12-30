#!/usr/bin/env python3
"""Free captions-through-proxy route for the whisper queue.

Tries each queue row through youtube-transcript-api 1.2.6 and a small pool of
free live HTTP proxies (max 8 per video, short per-proxy timeout, stop at the
first transcript).  Run it before the audio + whisper route; rows that stay
blocked remain in the queue for that existing route.

See ``docs/youtube-proxy-captions.md`` for how it works and the exact commands.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from youtube.catalog import catalog_path, load_catalog, merge_catalog, save_catalog  # noqa: E402
from youtube.captions_from_ytdlp import caption_language_keys  # noqa: E402
from youtube.captions_proxy import (  # noqa: E402
    ProxyCaptionsClient,
    classify_captions_error,
    load_captions_pool,
    refresh_captions_pool,
    retest_captions_pool,
    save_captions_pool,
    short_error,
    transcript_from_fetched,
    usable_captions_proxies,
)
from youtube.channels import load_channels  # noqa: E402
from youtube.constants import (  # noqa: E402
    CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
    CAPTIONS_PROXY_ALIVE_WORKERS,
    CAPTIONS_PROXY_PER_VIDEO_DEFAULT,
    CAPTIONS_PROXY_PER_VIDEO_MAX,
    CAPTIONS_PROXY_PROBE_LIMIT_DEFAULT,
    CAPTIONS_PROXY_ROUTE,
    CAPTIONS_PROXY_TIMEOUT_SECONDS,
    default_channels_file,
    default_data_dir,
)
from youtube.manifest import build_manifest, save_manifest  # noqa: E402
from youtube.report import (  # noqa: E402
    update_whisper_status,
    whisper_effective_seconds,
    whisper_work_rows,
    write_whisper_queue,
)
from youtube.storage import upsert_transcript  # noqa: E402
from youtube.transcript import build_transcript_row, normalize_language  # noqa: E402
from youtube.util import utcnow_iso  # noqa: E402


def _log(msg: str) -> None:
    print(msg, flush=True)


def _channel_langs(data_dir: Path, channels_file: str | None = None) -> dict[str, str]:
    """Map channel_id -> channel language from channels.yaml (best effort)."""
    candidate = Path(channels_file) if channels_file else None
    if candidate is None:
        local = data_dir / "channels.yaml"
        candidate = local if local.exists() else default_channels_file()
    try:
        channels = load_channels(candidate)
    except Exception:  # noqa: BLE001 - channel registry is optional for explicit ids
        return {}
    return {str(ch.id): str(getattr(ch, "lang", "") or "") for ch in channels}


def _new_entry(stamp: str) -> dict:
    return {
        "alive": True,
        "last_ok": stamp,
        "last_checked": stamp,
        "successes": 0,
        "failures": 0,
        "consecutive_failures": 0,
        "caption_successes": 0,
        "caption_failures": 0,
    }


def _mark_proxy_ok(pool: dict, proxy: str, stamp: str, *, caption: bool) -> None:
    entries = pool.setdefault("proxies", {})
    entry = entries.get(proxy) if isinstance(entries.get(proxy), dict) else _new_entry(stamp)
    entry["alive"] = True
    entry["last_ok"] = stamp
    entry["last_checked"] = stamp
    entry["successes"] = int(entry.get("successes") or 0) + 1
    entry["consecutive_failures"] = 0
    entry.pop("last_error", None)
    if caption:
        entry["caption_successes"] = int(entry.get("caption_successes") or 0) + 1
    entries[proxy] = entry


def _mark_proxy_failure(pool: dict, proxy: str, stamp: str, reason: str) -> None:
    entries = pool.setdefault("proxies", {})
    entry = entries.get(proxy) if isinstance(entries.get(proxy), dict) else _new_entry(stamp)
    entry["last_checked"] = stamp
    entry["failures"] = int(entry.get("failures") or 0) + 1
    entry["consecutive_failures"] = int(entry.get("consecutive_failures") or 0) + 1
    entry["caption_failures"] = int(entry.get("caption_failures") or 0) + 1
    entry["last_error"] = str(reason)[:200]
    entries[proxy] = entry


def _prepare_pool(
    data_dir: Path,
    args: argparse.Namespace,
    *,
    alive_fn=None,
    list_fetcher=None,
    log=_log,
) -> tuple[dict, dict, bool]:
    """Re-test the saved pool (and refresh from the lists when asked or empty)."""
    probe_limit = int(getattr(args, "probe_limit", CAPTIONS_PROXY_PROBE_LIMIT_DEFAULT) or 0)
    probe_workers = max(1, int(getattr(args, "probe_workers", CAPTIONS_PROXY_ALIVE_WORKERS) or CAPTIONS_PROXY_ALIVE_WORKERS))
    probe_timeout = float(getattr(args, "probe_timeout", CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS) or CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS)

    def refresh() -> dict:
        return refresh_captions_pool(
            data_dir,
            list_fetcher=list_fetcher,
            probe_limit=probe_limit,
            workers=probe_workers,
            timeout=probe_timeout,
            alive_fn=alive_fn,
            log=log,
        )

    refreshed = False
    if getattr(args, "pool_only", False) or getattr(args, "refresh_pool", False):
        stats = refresh()
        refreshed = True
    else:
        stats = retest_captions_pool(
            data_dir,
            workers=probe_workers,
            timeout=probe_timeout,
            alive_fn=alive_fn,
            log=log,
        )
        pool = load_captions_pool(data_dir)
        if not usable_captions_proxies(pool):
            log("[proxy-captions] no live proxies after re-test; refreshing pool from the free lists")
            stats = refresh()
            refreshed = True
    pool = load_captions_pool(data_dir)
    return pool, stats, refreshed


def run(
    args: argparse.Namespace,
    *,
    client=None,
    alive_fn=None,
    list_fetcher=None,
    log=_log,
) -> int:
    data_dir = Path(args.data_dir) if getattr(args, "data_dir", None) else default_data_dir()
    limit = int(getattr(args, "limit", 0) or 0)
    if limit < 0:
        log("[proxy-captions] error: --limit must be 0 (whole queue) or above")
        return 1
    max_proxies = int(getattr(args, "max_proxies_per_video", CAPTIONS_PROXY_PER_VIDEO_DEFAULT))
    if max_proxies < 1:
        log("[proxy-captions] error: --max-proxies-per-video must be at least 1")
        return 1
    if max_proxies > CAPTIONS_PROXY_PER_VIDEO_MAX:
        log(
            f"[proxy-captions] --max-proxies-per-video {max_proxies} capped at "
            f"{CAPTIONS_PROXY_PER_VIDEO_MAX} (hard limit)"
        )
        max_proxies = CAPTIONS_PROXY_PER_VIDEO_MAX
    timeout = float(getattr(args, "timeout", CAPTIONS_PROXY_TIMEOUT_SECONDS) or CAPTIONS_PROXY_TIMEOUT_SECONDS)
    if timeout <= 0:
        log("[proxy-captions] error: --timeout must be above 0")
        return 1

    pool, pool_stats, refreshed = _prepare_pool(
        data_dir, args, alive_fn=alive_fn, list_fetcher=list_fetcher, log=log
    )
    usable_start = usable_captions_proxies(pool)
    pool_tested = int(pool_stats.get("tested") or 0)
    pool_alive = int(pool_stats.get("alive") or 0)
    log(
        f"[proxy-captions] pool ready: usable {len(usable_start)} | tested {pool_tested} | "
        f"alive {pool_alive} | refreshed {refreshed}"
    )
    if getattr(args, "pool_only", False):
        result = {"status": "pool_only", "pool": pool_stats, "usable": len(usable_start)}
        if getattr(args, "json", False):
            print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
        return 0
    if not usable_start:
        log("[proxy-captions] no live proxies in pool; nothing to do")
        return 1

    catalog = load_catalog(catalog_path(data_dir))
    explicit = [str(v) for v in (getattr(args, "video_id", None) or [])]
    if explicit:
        rows = []
        for vid in explicit:
            row = catalog.get(vid)
            if row is not None:
                rows.append(row)
            else:
                log(f"[proxy-captions] skip {vid}: not in catalog")
        if limit > 0:
            rows = rows[:limit]
        log(f"[proxy-captions] explicit list: {len(rows)} videos | max_proxies_per_video {max_proxies} | timeout {timeout:g}s")
    else:
        queue_rows = whisper_work_rows(catalog)
        rows = queue_rows if limit <= 0 else queue_rows[:limit]
        log(
            f"[proxy-captions] queue: {len(queue_rows)} videos queued | selected {len(rows)} "
            f"shortest first | max_proxies_per_video {max_proxies} | timeout {timeout:g}s"
        )
    if not rows:
        log("[proxy-captions] no queue rows selected; nothing to do")
        return 0

    client = client or ProxyCaptionsClient(timeout=timeout)
    channel_langs = _channel_langs(data_dir, getattr(args, "channels_file", None))
    rows_tried = 0
    captions_found = 0
    no_transcript_count = 0
    rows_blocked = 0
    proxy_attempts = 0
    changed = False
    batch_started = time.monotonic()

    for row in rows:
        vid = str(row.get("video_id") or "").strip()
        if not vid:
            continue
        candidates = usable_captions_proxies(pool)[:max_proxies]
        if not candidates:
            log(f"[proxy-captions] no usable proxies left; stopping after {rows_tried} rows")
            break
        rows_tried += 1
        channel_lang = channel_langs.get(str(row.get("channel_id") or "")) or row.get("language")
        languages = caption_language_keys(channel_lang)
        outcome: dict | None = None
        row_last_error: str | None = None
        attempts = 0
        for proxy in candidates:
            attempts += 1
            proxy_attempts += 1
            stamp = utcnow_iso()
            try:
                fetched = client.fetch(vid, proxy, languages=languages, timeout=timeout)
            except Exception as exc:  # noqa: BLE001 - classify every transport/library error
                kind = classify_captions_error(exc)
                message = short_error(exc)
                if kind == "no_transcript":
                    _mark_proxy_ok(pool, proxy, stamp, caption=False)
                    outcome = {"status": "no_transcript", "proxy": proxy}
                    break
                _mark_proxy_failure(pool, proxy, stamp, f"{kind}: {message}")
                row_last_error = f"{kind}: {message}"
                log(f"[proxy-captions] {vid} via {proxy}: {kind}: {message[:160]}")
                continue
            if not isinstance(fetched, dict):
                fetched = transcript_from_fetched(fetched)
            status = str(fetched.get("status") or ("ok" if fetched.get("text") else "no_transcript"))
            if status == "ok" and str(fetched.get("text") or "").strip():
                _mark_proxy_ok(pool, proxy, stamp, caption=True)
                outcome = {"status": "ok", "proxy": proxy, "fetched": fetched}
                break
            if status == "no_transcript":
                _mark_proxy_ok(pool, proxy, stamp, caption=False)
                outcome = {"status": "no_transcript", "proxy": proxy}
                break
            _mark_proxy_failure(pool, proxy, stamp, "empty transcript")
            row_last_error = "empty transcript"
            log(f"[proxy-captions] {vid} via {proxy}: empty transcript")

        now = utcnow_iso()
        if outcome and outcome["status"] == "ok":
            fetched = outcome["fetched"]
            channel_id = str(row.get("channel_id") or "").strip()
            if not channel_id:
                rows_blocked += 1
                log(f"[proxy-captions] {vid}: missing channel_id; leaving row queued")
            else:
                channel_name = str(row.get("channel_name") or "")
                language = (
                    fetched.get("language")
                    or normalize_language(fetched.get("language_code") or "")
                    or row.get("language")
                )
                source = "auto" if bool(fetched.get("auto_generated")) else "manual"
                text = str(fetched.get("text") or "")
                segments = list(fetched.get("segments") or [])
                transcript_row = build_transcript_row(
                    video_id=vid,
                    channel_id=channel_id,
                    channel_name=channel_name,
                    title=row.get("title") or "",
                    published_at=row.get("published_at"),
                    duration=row.get("duration"),
                    url=row.get("url"),
                    description=row.get("description"),
                    language=language,
                    transcript_source=source,
                    transcript_reason=None,
                    fetched_at=now,
                    text=text,
                    segments=segments,
                )
                upsert_transcript(data_dir, transcript_row)
                catalog, _ = merge_catalog(
                    catalog,
                    [
                        {
                            "video_id": vid,
                            "channel_id": channel_id,
                            "channel_name": channel_name,
                            "transcript_status": "ok",
                            "transcript_source": source,
                            "language": language,
                            "transcript_reason": None,
                            "route": CAPTIONS_PROXY_ROUTE,
                            "fetched_at": now,
                            "updated_at": now,
                        }
                    ],
                )
                save_catalog(catalog_path(data_dir), catalog)
                write_whisper_queue(data_dir, catalog)
                changed = True
                captions_found += 1
                log(
                    f"[stored] {channel_name or channel_id} | {vid} | {source} | {language} | "
                    f"{len(text)} chars | route {CAPTIONS_PROXY_ROUTE} | proxy {outcome.get('proxy')}"
                )
        elif outcome and outcome["status"] == "no_transcript":
            channel_id = str(row.get("channel_id") or "").strip()
            catalog, _ = merge_catalog(
                catalog,
                [
                    {
                        "video_id": vid,
                        "channel_id": channel_id,
                        "channel_name": str(row.get("channel_name") or ""),
                        "transcript_status": "unavailable",
                        "transcript_reason": "no_transcript_found",
                        "route": None,
                        "updated_at": now,
                    }
                ],
            )
            save_catalog(catalog_path(data_dir), catalog)
            write_whisper_queue(data_dir, catalog)
            changed = True
            no_transcript_count += 1
            log(f"[no-transcript] {vid}: terminal unavailable/no_transcript_found (proxy {outcome.get('proxy')})")
        else:
            rows_blocked += 1
            log(
                f"[blocked] {vid}: left pending for the audio route after {attempts} proxies"
                + (f" | last error {row_last_error[:160]}" if row_last_error else "")
            )
        save_captions_pool(data_dir, pool)

    elapsed = max(0.0, time.monotonic() - batch_started)
    avg_seconds = round(elapsed / rows_tried, 2) if rows_tried else 0.0
    remaining_rows = whisper_work_rows(catalog)
    remaining_eff = round(
        sum(float(whisper_effective_seconds(r) or 0) for r in remaining_rows) / 60.0, 1
    )
    usable_after = usable_captions_proxies(pool)
    now = utcnow_iso()
    run_id = os.environ.get("GITHUB_RUN_ID") or ""

    if changed:
        channels_file = getattr(args, "channels_file", None)
        if not channels_file:
            candidate = data_dir / "channels.yaml"
            channels_file = str(candidate) if candidate.exists() else None
        try:
            all_channels = load_channels(channels_file or default_channels_file())
        except Exception:  # noqa: BLE001 - manifest is best effort when channels.yaml is absent
            all_channels = []
        if all_channels:
            manifest = build_manifest(
                data_dir,
                all_channels,
                last_run={
                    "command": "proxy_captions",
                    "finished_at": now,
                    "source": CAPTIONS_PROXY_ROUTE,
                    "status": "ok",
                    "rows_tried": rows_tried,
                    "captions_found": captions_found,
                    "no_transcript": no_transcript_count,
                    "rows_blocked": rows_blocked,
                    "proxy_attempts": proxy_attempts,
                    "proxies_tested": pool_tested,
                    "proxies_alive": pool_alive,
                    "avg_seconds_per_row": avg_seconds,
                    "queue_size": len(remaining_rows),
                },
            )
            save_manifest(data_dir, manifest)

    status_fields = {
        "updated_at": now,
        "queue_size": len(remaining_rows),
        "remaining_effective_minutes": remaining_eff,
        "rows_tried": rows_tried,
        "captions_found": captions_found,
        "proxies_tested": pool_tested,
        "proxies_alive": pool_alive,
        "avg_seconds_per_row": avg_seconds,
        "proxy_captions": {
            "updated_at": now,
            "run_id": run_id,
            "status": "ok",
            "route": CAPTIONS_PROXY_ROUTE,
            "rows_tried": rows_tried,
            "captions_found": captions_found,
            "no_transcript": no_transcript_count,
            "rows_blocked": rows_blocked,
            "proxy_attempts": proxy_attempts,
            "proxies_tested": pool_tested,
            "proxies_alive": pool_alive,
            "avg_seconds_per_row": avg_seconds,
            "elapsed_seconds": round(elapsed, 2),
            "max_proxies_per_video": max_proxies,
            "timeout_seconds": timeout,
            "pool_refreshed": bool(refreshed),
            "pool_usable": len(usable_after),
            "queue_size": len(remaining_rows),
        },
    }
    update_whisper_status(data_dir, status_fields)
    result = {
        "status": "ok",
        "route": CAPTIONS_PROXY_ROUTE,
        "rows_tried": rows_tried,
        "captions_found": captions_found,
        "no_transcript": no_transcript_count,
        "rows_blocked": rows_blocked,
        "proxy_attempts": proxy_attempts,
        "proxies_tested": pool_tested,
        "proxies_alive": pool_alive,
        "avg_seconds_per_row": avg_seconds,
        "elapsed_seconds": round(elapsed, 2),
        "queue_size": len(remaining_rows),
        "remaining_effective_minutes": remaining_eff,
        "pool": pool_stats,
    }
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    log(
        f"[proxy-captions] rows tried {rows_tried} | captions found {captions_found} | "
        f"no transcript {no_transcript_count} | blocked {rows_blocked} | proxies tested {pool_tested} | "
        f"alive {pool_alive} | avg {avg_seconds:.2f}s/row | queue left {len(remaining_rows)}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Free captions-through-proxy route: youtube-transcript-api through free HTTP proxies.",
    )
    p.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    p.add_argument("--channels-file", default=None, help="Channel registry (default: <data-dir>/channels.yaml)")
    p.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Queue rows to try this run, shortest first (default 0 = whole queue)",
    )
    p.add_argument("--video-id", action="append", default=[], help="Try these video ids instead of the queue (repeatable)")
    p.add_argument(
        "--refresh-pool",
        action="store_true",
        help="Download the three free proxy lists, de-duplicate, alive-test and refresh the pool before the batch",
    )
    p.add_argument("--pool-only", action="store_true", help="Refresh/re-test the proxy pool and exit (no videos)")
    p.add_argument(
        "--probe-limit",
        type=int,
        default=CAPTIONS_PROXY_PROBE_LIMIT_DEFAULT,
        help="Max de-duplicated list proxies to alive-test on refresh (default 0 = all)",
    )
    p.add_argument(
        "--probe-workers",
        type=int,
        default=CAPTIONS_PROXY_ALIVE_WORKERS,
        help=f"Concurrent alive probes (default {CAPTIONS_PROXY_ALIVE_WORKERS})",
    )
    p.add_argument(
        "--probe-timeout",
        type=float,
        default=CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
        help=f"Alive probe timeout seconds (default {CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS:g})",
    )
    p.add_argument(
        "--max-proxies-per-video",
        type=int,
        default=CAPTIONS_PROXY_PER_VIDEO_DEFAULT,
        help=f"Live proxies to try per video (default and max {CAPTIONS_PROXY_PER_VIDEO_MAX})",
    )
    p.add_argument(
        "--timeout",
        type=float,
        default=CAPTIONS_PROXY_TIMEOUT_SECONDS,
        help=f"Per-proxy transcript timeout seconds (default {CAPTIONS_PROXY_TIMEOUT_SECONDS:g})",
    )
    p.add_argument("--json", action="store_true", help="Print the run result as JSON")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
