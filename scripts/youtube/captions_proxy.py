#!/usr/bin/env python3
"""Free captions-through-proxy route for the whisper queue (parallel).

Tries each queue row through youtube-transcript-api 1.2.6 and a small pool of
free live HTTP proxies.  Rows run concurrently with a bounded worker count, and
each worker has its own disjoint slice of the pool so two workers never use the
same proxy.  A row tries a first wave of 3 proxies and widens to at most 8 only
when those fail; it stops at the first transcript.

The full proxy pool is reused across the batch (and across runs on disk); only
proxies marked dead by a run are alive-tested before the next batch.  Run this
route before the audio + whisper route; rows that stay blocked remain in the
queue for that existing route.

See ``docs/youtube-proxy-captions.md`` for how it works and the exact commands.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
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
    is_terminal_proxy_captions_row,
    load_captions_pool,
    refresh_captions_pool,
    retest_captions_pool,
    save_captions_pool,
    short_error,
    slice_captions_proxies,
    transcript_from_fetched,
    usable_captions_proxies,
    write_captions_pool_sample,
)
from youtube.channels import load_channels  # noqa: E402
from youtube.constants import (  # noqa: E402
    CAPTIONS_PROXY_ALIVE_TIMEOUT_SECONDS,
    CAPTIONS_PROXY_ALIVE_WORKERS,
    CAPTIONS_PROXY_FIRST_WAVE_DEFAULT,
    CAPTIONS_PROXY_LIMIT_DEFAULT,
    CAPTIONS_PROXY_PER_VIDEO_DEFAULT,
    CAPTIONS_PROXY_PER_VIDEO_MAX,
    CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES,
    CAPTIONS_PROXY_PROBE_LIMIT_DEFAULT,
    CAPTIONS_PROXY_ROUTE,
    CAPTIONS_PROXY_TIMEOUT_SECONDS,
    CAPTIONS_PROXY_WORKERS_DEFAULT,
    CAPTIONS_PROXY_WORKERS_MAX,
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

_LOG_LOCK = threading.Lock()


def _log(msg: str) -> None:
    with _LOG_LOCK:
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
    """Mark a failed proxy dead for the rest of this batch; drop it at 3 failures."""
    entries = pool.setdefault("proxies", {})
    entry = entries.get(proxy) if isinstance(entries.get(proxy), dict) else _new_entry(stamp)
    entry["alive"] = False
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
    """Reuse the saved pool; re-test only dead-marked proxies, refresh when asked."""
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
            log("[proxy-captions] no live proxies after dead-only re-test; refreshing pool from the free lists")
            stats = refresh()
            refreshed = True
    pool = load_captions_pool(data_dir)
    return pool, stats, refreshed


def _fetch_row_with_slice(
    vid: str,
    *,
    client,
    slice_proxies: list[str],
    cursor: int,
    dead_local: set[str],
    first_wave: int,
    max_proxies: int,
    languages: list[str],
    timeout: float,
    log=_log,
) -> dict:
    """Try a row on one worker slice: first wave of 3, then widen up to 8 on failure."""
    live = [proxy for proxy in slice_proxies if proxy not in dead_local]
    if not live:
        return {
            "status": "no_proxy",
            "outcome": None,
            "attempts": 0,
            "wave1_attempts": 0,
            "wider_attempts": 0,
            "health": [],
            "last_error": None,
            "next_cursor": cursor,
        }
    start = cursor % len(live)
    rotated = live[start:] + live[:start]
    candidates = rotated[:max_proxies]
    wave1 = candidates[: min(first_wave, len(candidates))]
    wave2 = candidates[len(wave1):]

    health: list[dict] = []
    outcome: dict | None = None
    last_error: str | None = None
    attempts = 0
    wave1_attempts = 0
    wider_attempts = 0

    for wave_index, wave in enumerate((wave1, wave2), start=1):
        if outcome is not None:
            break
        for proxy in wave:
            attempts += 1
            if wave_index == 1:
                wave1_attempts += 1
            else:
                wider_attempts += 1
            stamp = utcnow_iso()
            try:
                fetched = client.fetch(vid, proxy, languages=languages, timeout=timeout)
            except Exception as exc:  # noqa: BLE001 - classify every transport/library error
                kind = classify_captions_error(exc)
                message = short_error(exc)
                if kind == "no_transcript":
                    health.append({"proxy": proxy, "ok": True, "caption": False, "stamp": stamp})
                    outcome = {"status": "no_transcript", "proxy": proxy}
                    break
                health.append(
                    {
                        "proxy": proxy,
                        "ok": False,
                        "caption": False,
                        "stamp": stamp,
                        "reason": f"{kind}: {message}",
                    }
                )
                dead_local.add(proxy)
                last_error = f"{kind}: {message}"
                log(f"[proxy-captions] {vid} via {proxy}: {kind}: {message[:160]}")
                continue
            if not isinstance(fetched, dict):
                fetched = transcript_from_fetched(fetched)
            status = str(fetched.get("status") or ("ok" if fetched.get("text") else "no_transcript"))
            if status == "ok" and str(fetched.get("text") or "").strip():
                health.append({"proxy": proxy, "ok": True, "caption": True, "stamp": stamp})
                outcome = {"status": "ok", "proxy": proxy, "fetched": fetched}
                break
            if status == "no_transcript":
                health.append({"proxy": proxy, "ok": True, "caption": False, "stamp": stamp})
                outcome = {"status": "no_transcript", "proxy": proxy}
                break
            health.append(
                {
                    "proxy": proxy,
                    "ok": False,
                    "caption": False,
                    "stamp": stamp,
                    "reason": "empty transcript",
                }
            )
            dead_local.add(proxy)
            last_error = "empty transcript"
            log(f"[proxy-captions] {vid} via {proxy}: empty transcript")

    next_cursor = (start + max(1, first_wave)) % len(live)
    return {
        "status": outcome["status"] if outcome else "blocked",
        "outcome": outcome,
        "attempts": attempts,
        "wave1_attempts": wave1_attempts,
        "wider_attempts": wider_attempts,
        "health": health,
        "last_error": last_error,
        "next_cursor": next_cursor,
    }


def _worker_loop(
    slice_proxies: list[str],
    row_queue: "queue.Queue",
    results: "queue.Queue",
    *,
    client,
    first_wave: int,
    max_proxies: int,
    timeout: float,
    log=_log,
) -> None:
    """One worker: pulls rows from the shared queue and only uses its own slice."""
    cursor = 0
    dead_local: set[str] = set()
    try:
        while True:
            if not any(proxy not in dead_local for proxy in slice_proxies):
                break
            try:
                item = row_queue.get_nowait()
            except queue.Empty:
                break
            vid, row, languages = item
            try:
                result = _fetch_row_with_slice(
                    vid,
                    client=client,
                    slice_proxies=slice_proxies,
                    cursor=cursor,
                    dead_local=dead_local,
                    first_wave=first_wave,
                    max_proxies=max_proxies,
                    languages=languages,
                    timeout=timeout,
                    log=log,
                )
            except Exception as exc:  # noqa: BLE001 - one bad row must not stop the batch
                result = {
                    "status": "blocked",
                    "outcome": None,
                    "attempts": 0,
                    "wave1_attempts": 0,
                    "wider_attempts": 0,
                    "health": [],
                    "last_error": short_error(exc),
                    "next_cursor": cursor,
                }
            if result.get("status") != "no_proxy":
                cursor = int(result.get("next_cursor", cursor))
                results.put((vid, row, languages, result))
    finally:
        results.put(("__worker_done__", None, None, None))


def run(
    args: argparse.Namespace,
    *,
    client=None,
    alive_fn=None,
    list_fetcher=None,
    log=_log,
) -> int:
    data_dir = Path(args.data_dir) if getattr(args, "data_dir", None) else default_data_dir()
    limit = int(getattr(args, "limit", CAPTIONS_PROXY_LIMIT_DEFAULT) or 0)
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
    workers = int(getattr(args, "workers", CAPTIONS_PROXY_WORKERS_DEFAULT) or CAPTIONS_PROXY_WORKERS_DEFAULT)
    if workers < 1:
        log("[proxy-captions] error: --workers must be at least 1")
        return 1
    if workers > CAPTIONS_PROXY_WORKERS_MAX:
        log(f"[proxy-captions] --workers {workers} capped at {CAPTIONS_PROXY_WORKERS_MAX}")
        workers = CAPTIONS_PROXY_WORKERS_MAX
    first_wave = int(getattr(args, "first_wave", CAPTIONS_PROXY_FIRST_WAVE_DEFAULT) or CAPTIONS_PROXY_FIRST_WAVE_DEFAULT)
    if first_wave < 1:
        log("[proxy-captions] error: --first-wave must be at least 1")
        return 1
    if first_wave > max_proxies:
        log(f"[proxy-captions] --first-wave {first_wave} capped at --max-proxies-per-video {max_proxies}")
        first_wave = max_proxies
    sample_size = int(
        getattr(args, "sample_size", CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES) or CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES
    )
    if sample_size < 1:
        log("[proxy-captions] error: --sample-size must be at least 1")
        return 1
    sample_size = min(sample_size, 50)

    run_started = time.monotonic()
    if getattr(args, "sample_only", False):
        path = write_captions_pool_sample(data_dir, limit=sample_size)
        result = {"status": "sample_only", "path": str(path), "sample_size": sample_size}
        if getattr(args, "json", False):
            print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
        log(f"[proxy-captions] wrote pool sample: {sample_size} entries -> {path}")
        return 0

    pool, pool_stats, refreshed = _prepare_pool(
        data_dir, args, alive_fn=alive_fn, list_fetcher=list_fetcher, log=log
    )
    pool_seconds = time.monotonic() - run_started
    usable_start = usable_captions_proxies(pool)
    pool_tested = int(pool_stats.get("tested") or 0)
    pool_alive = int(pool_stats.get("alive") or 0)
    log(
        f"[proxy-captions] pool ready: usable {len(usable_start)} | tested {pool_tested} | "
        f"alive {pool_alive} | refreshed {refreshed} | pool time {pool_seconds:.1f}s"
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
    terminal_skipped = 0
    if explicit:
        rows = []
        for vid in explicit:
            row = catalog.get(vid)
            if row is None:
                log(f"[proxy-captions] skip {vid}: not in catalog")
            elif is_terminal_proxy_captions_row(row):
                terminal_skipped += 1
                log(f"[proxy-captions] skip {vid}: already terminal")
            else:
                rows.append(row)
        if limit > 0:
            rows = rows[:limit]
        log(
            f"[proxy-captions] explicit list: {len(rows)} videos | workers {workers} | "
            f"first wave {first_wave} | max proxies {max_proxies} | timeout {timeout:g}s"
        )
    else:
        queue_rows = [row for row in whisper_work_rows(catalog) if not is_terminal_proxy_captions_row(row)]
        rows = queue_rows if limit <= 0 else queue_rows[:limit]
        log(
            f"[proxy-captions] queue: {len(queue_rows)} non-terminal videos queued | selected {len(rows)} "
            f"shortest first | workers {workers} | first wave {first_wave} | "
            f"max proxies {max_proxies} | timeout {timeout:g}s"
        )
    if not rows:
        log("[proxy-captions] no queue rows selected; nothing to do")
        return 0

    slices = [chunk for chunk in slice_captions_proxies(usable_start, workers) if chunk]
    active_workers = len(slices)
    client = client or ProxyCaptionsClient(timeout=timeout)
    channel_langs = _channel_langs(data_dir, getattr(args, "channels_file", None))
    rows_tried = 0
    captions_found = 0
    no_transcript_count = 0
    rows_blocked = 0
    proxy_attempts = 0
    wave1_attempts_total = 0
    wider_attempts_total = 0
    changed = False
    batch_started = time.monotonic()

    row_queue: "queue.Queue" = queue.Queue()
    for row in rows:
        vid = str(row.get("video_id") or "").strip()
        if not vid:
            continue
        channel_lang = channel_langs.get(str(row.get("channel_id") or "")) or row.get("language")
        row_queue.put((vid, row, caption_language_keys(channel_lang)))
    if row_queue.empty():
        log("[proxy-captions] no valid video ids selected; nothing to do")
        return 0

    results: "queue.Queue" = queue.Queue()
    with ThreadPoolExecutor(max_workers=active_workers) as executor:
        futures = [
            executor.submit(
                _worker_loop,
                slice_proxies,
                row_queue,
                results,
                client=client,
                first_wave=first_wave,
                max_proxies=max_proxies,
                timeout=timeout,
                log=log,
            )
            for slice_proxies in slices
        ]
        done_workers = 0
        while done_workers < len(futures):
            vid, row, _languages, result = results.get()
            if vid == "__worker_done__":
                done_workers += 1
                continue
            if result.get("status") == "no_proxy":
                continue
            if int(result.get("attempts") or 0) <= 0:
                continue

            rows_tried += 1
            attempts = int(result.get("attempts") or 0)
            proxy_attempts += attempts
            wave1_attempts_total += int(result.get("wave1_attempts") or 0)
            wider_attempts_total += int(result.get("wider_attempts") or 0)
            for event in result.get("health") or []:
                proxy = str(event.get("proxy") or "")
                if not proxy:
                    continue
                if event.get("ok"):
                    _mark_proxy_ok(pool, proxy, str(event.get("stamp") or utcnow_iso()), caption=bool(event.get("caption")))
                else:
                    _mark_proxy_failure(
                        pool,
                        proxy,
                        str(event.get("stamp") or utcnow_iso()),
                        str(event.get("reason") or "error"),
                    )

            outcome = result.get("outcome")
            row_last_error = result.get("last_error")
            now = utcnow_iso()
            if outcome and outcome.get("status") == "ok":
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
            elif outcome and outcome.get("status") == "no_transcript":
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
        for future in futures:
            future.result()

    elapsed = max(0.0, time.monotonic() - batch_started)
    total_elapsed = max(0.0, time.monotonic() - run_started)
    avg_seconds = round(elapsed / rows_tried, 2) if rows_tried else 0.0
    remaining_rows = whisper_work_rows(catalog)
    remaining_eff = round(
        sum(float(whisper_effective_seconds(r) or 0) for r in remaining_rows) / 60.0, 1
    )
    usable_after = usable_captions_proxies(pool)
    rows_cleared = captions_found + no_transcript_count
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
                    "rows_cleared": rows_cleared,
                    "proxy_attempts": proxy_attempts,
                    "wave1_attempts": wave1_attempts_total,
                    "wider_attempts": wider_attempts_total,
                    "proxies_tested": pool_tested,
                    "proxies_alive": pool_alive,
                    "avg_seconds_per_row": avg_seconds,
                    "workers": active_workers,
                    "first_wave": first_wave,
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
        "rows_cleared": rows_cleared,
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
            "rows_cleared": rows_cleared,
            "terminal_rows_skipped": terminal_skipped,
            "proxy_attempts": proxy_attempts,
            "wave1_attempts": wave1_attempts_total,
            "wider_attempts": wider_attempts_total,
            "proxies_tested": pool_tested,
            "proxies_alive": pool_alive,
            "avg_seconds_per_row": avg_seconds,
            "elapsed_seconds": round(elapsed, 2),
            "pool_seconds": round(pool_seconds, 2),
            "total_seconds": round(total_elapsed, 2),
            "workers_requested": workers,
            "workers_active": active_workers,
            "first_wave_proxies": first_wave,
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
        "rows_cleared": rows_cleared,
        "terminal_rows_skipped": terminal_skipped,
        "proxy_attempts": proxy_attempts,
        "wave1_attempts": wave1_attempts_total,
        "wider_attempts": wider_attempts_total,
        "proxies_tested": pool_tested,
        "proxies_alive": pool_alive,
        "avg_seconds_per_row": avg_seconds,
        "elapsed_seconds": round(elapsed, 2),
        "pool_seconds": round(pool_seconds, 2),
        "total_seconds": round(total_elapsed, 2),
        "workers_requested": workers,
        "workers_active": active_workers,
        "first_wave_proxies": first_wave,
        "queue_size": len(remaining_rows),
        "remaining_effective_minutes": remaining_eff,
        "pool": pool_stats,
    }
    if getattr(args, "json", False):
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    log(
        f"[proxy-captions] rows tried {rows_tried} | captions found {captions_found} | "
        f"no transcript {no_transcript_count} | blocked {rows_blocked} | cleared {rows_cleared} | "
        f"workers {active_workers}/{workers} | wave attempts {wave1_attempts_total}+{wider_attempts_total} | "
        f"proxies tested {pool_tested} | alive {pool_alive} | avg {avg_seconds:.2f}s/row | "
        f"queue left {len(remaining_rows)}"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Free captions-through-proxy route: parallel workers, free HTTP proxies, first wave 3 then at most 8.",
    )
    p.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    p.add_argument("--channels-file", default=None, help="Channel registry (default: <data-dir>/channels.yaml)")
    p.add_argument(
        "--limit",
        type=int,
        default=CAPTIONS_PROXY_LIMIT_DEFAULT,
        help=f"Queue rows to try this run, shortest first (default {CAPTIONS_PROXY_LIMIT_DEFAULT}; 0 = whole queue)",
    )
    p.add_argument("--video-id", action="append", default=[], help="Try these video ids instead of the queue (repeatable)")
    p.add_argument(
        "--workers",
        type=int,
        default=CAPTIONS_PROXY_WORKERS_DEFAULT,
        help=f"Concurrent row workers (default {CAPTIONS_PROXY_WORKERS_DEFAULT}, max {CAPTIONS_PROXY_WORKERS_MAX})",
    )
    p.add_argument(
        "--first-wave",
        type=int,
        default=CAPTIONS_PROXY_FIRST_WAVE_DEFAULT,
        help=f"Proxies in the first short wave before widening (default {CAPTIONS_PROXY_FIRST_WAVE_DEFAULT})",
    )
    p.add_argument(
        "--refresh-pool",
        action="store_true",
        help="Download the free proxy lists (monosans, roosterkid, proxifly, iplocate), de-duplicate, alive-probe and refresh the full pool before the batch",
    )
    p.add_argument("--pool-only", action="store_true", help="Refresh/re-test the proxy pool and exit (no videos)")
    p.add_argument(
        "--sample-only",
        action="store_true",
        help="Write the small committed pool sample from the full on-disk pool and exit (no network, no videos)",
    )
    p.add_argument(
        "--sample-size",
        type=int,
        default=CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES,
        help=f"Entries in the committed pool sample (default {CAPTIONS_PROXY_POOL_SAMPLE_ENTRIES}, max 50)",
    )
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
        help=f"Max live proxies tried per video (default and max {CAPTIONS_PROXY_PER_VIDEO_MAX})",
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
