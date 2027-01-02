"""Drain the whisper queue through the keyless free caption APIs.

The router tries sources in fixed order: SocialTap, Powerfetch,
transcribeyoutube (paced across UTC minute windows), then freeapi.pro as the
last-resort audio transcriber (10 requests/day cap).  This module stores
successful transcripts with the same transcript row schema and catalog fields
as the Apify/Supadata routes.  The catalog ``route`` field records which free
source produced the transcript (``socialtap``, ``powerfetch``,
``transcribeyoutube`` or ``freeapi``).  Failed/no-transcript rows are left
untouched on their existing ``whisper`` route for the existing audio/whisper
fallback.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any, Callable

from .catalog import catalog_path, load_catalog, merge_catalog, save_catalog
from .channels import load_channels
from .constants import WHISPER_PARTS_DIRNAME, default_channels_file
from .free_caption_apis import (
    CAPTION_API_ORDER,
    FreeCaptionRouter,
    Transport,
    _iso,
    _utc,
)
from .manifest import build_manifest, save_manifest
from .report import (
    update_whisper_status,
    whisper_effective_seconds,
    whisper_work_rows,
    write_whisper_queue,
)
from .storage import load_transcript_index, upsert_transcript
from .transcript import build_transcript_row
from .util import utcnow

Logger = Callable[[str], None]
MAX_VIDEOS_PER_RUN = 30
TERMINAL_STATUSES = ("ok", "unavailable")

_META_FIELDS = (
    "channel_id",
    "channel_name",
    "title",
    "published_at",
    "duration",
    "url",
    "description",
    "view_count",
    "tags",
    "was_live",
)


def _remaining_effective_minutes(rows: list[dict[str, Any]]) -> float:
    total = sum(float(whisper_effective_seconds(row) or 0) for row in rows)
    return round(total / 60.0, 1)


def select_queue_rows(
    catalog: dict[str, dict[str, Any]],
    transcript_index: dict[str, dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    """Eligible whisper-queue rows, shortest first; never terminal or already stored."""
    eligible: list[dict[str, Any]] = []
    for row in whisper_work_rows(catalog):
        video_id = str(row.get("video_id") or "").strip()
        if not video_id:
            continue
        if row.get("transcript_status") in TERMINAL_STATUSES:
            continue
        if row.get("transcript_status") not in ("pending", "failed"):
            continue
        if row.get("route") != "whisper":
            continue
        if video_id in transcript_index:
            continue
        eligible.append(row)
        if len(eligible) >= int(limit):
            break
    return eligible


def store_caption_transcript(
    data_dir: str | Path,
    catalog: dict[str, dict[str, Any]],
    row: dict[str, Any],
    result: dict[str, Any],
    *,
    now_iso: str,
    log: Logger | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Store one successful transcript using the normal transcript/catalog writers."""
    video_id = str(row.get("video_id") or "").strip()
    channel_id = str(row.get("channel_id") or "").strip()
    if not video_id or not channel_id:
        raise ValueError(f"catalog row {video_id or '?'} has no channel_id")
    source = str(result.get("source") or result.get("route") or "").strip()
    if source not in CAPTION_API_ORDER:
        raise ValueError(f"unexpected free caption source: {source or '?'}")
    transcript_source = result.get("transcript_source")
    if transcript_source not in ("manual", "auto"):
        transcript_source = "auto"
    language = result.get("language") or row.get("language") or result.get("language_code") or "en"
    text = str(result.get("text") or "")
    segments = list(result.get("segments") or [])
    transcript_row = build_transcript_row(
        video_id=video_id,
        channel_id=channel_id,
        channel_name=str(row.get("channel_name") or ""),
        title=str(row.get("title") or ""),
        published_at=row.get("published_at"),
        duration=row.get("duration"),
        url=row.get("url"),
        description=row.get("description"),
        language=language,
        transcript_source=transcript_source,
        transcript_reason=None,
        fetched_at=now_iso,
        text=text,
        segments=segments,
    )
    upsert_transcript(data_dir, transcript_row)
    try:
        (Path(data_dir) / WHISPER_PARTS_DIRNAME / f"{video_id}.json").unlink(missing_ok=True)
    except OSError:
        pass
    meta = {
        key: row.get(key)
        for key in _META_FIELDS
        if row.get(key) not in (None, "")
    }
    catalog, _ = merge_catalog(
        catalog,
        [
            {
                **meta,
                "video_id": video_id,
                "channel_id": channel_id,
                "channel_name": str(row.get("channel_name") or ""),
                "transcript_status": "ok",
                "transcript_source": transcript_source,
                "language": language,
                "transcript_reason": None,
                "transcript_error": None,
                "route": source,
                "fetched_at": now_iso,
                "updated_at": now_iso,
            }
        ],
    )
    if log is not None:
        log(
            f"[stored] {row.get('channel_name') or channel_id} | {video_id} | "
            f"{transcript_source} | {language} | {len(text)} chars | route {source}"
        )
    return catalog, transcript_row


def _save_manifest(
    data_dir: Path,
    *,
    channels_file: str | Path | None,
    last_run: dict[str, Any],
    log: Logger,
) -> None:
    candidate = channels_file or (data_dir / "channels.yaml")
    try:
        channels = load_channels(candidate if Path(candidate).exists() else default_channels_file())
    except Exception as exc:  # noqa: BLE001 - manifest is best effort
        log(f"[free-caption-apis] manifest skipped: {exc}")
        return
    if not channels:
        return
    manifest = build_manifest(data_dir, channels, last_run=last_run)
    save_manifest(data_dir, manifest)


def drain_whisper_queue(
    data_dir: str | Path,
    *,
    limit: int = MAX_VIDEOS_PER_RUN,
    lang: str = "en",
    execute: bool = False,
    channels_file: str | Path | None = None,
    transport: Transport | None = None,
    sleep: Callable[[float], None] = time.sleep,
    now_fn: Callable[[], Any] | None = None,
    log: Logger | None = None,
    timeout: float | None = None,
) -> dict[str, Any]:
    """Run one drain pass (at most 30 videos).  ``execute=False`` is a dry run."""
    limit = int(limit)
    if limit < 1:
        raise ValueError("--limit must be at least 1")
    if limit > MAX_VIDEOS_PER_RUN:
        raise ValueError(f"--limit {limit} exceeds the per-run ceiling {MAX_VIDEOS_PER_RUN}")
    data_path = Path(data_dir)
    logger: Logger = log or (lambda msg: None)
    clock = now_fn or utcnow
    router_kwargs: dict[str, Any] = {
        "transport": transport,
        "sleep": sleep,
        "now_fn": clock,
        "log": logger,
    }
    if timeout is not None:
        router_kwargs["timeout"] = timeout
    router = FreeCaptionRouter(data_path, **router_kwargs)
    state = router.state

    catalog = load_catalog(catalog_path(data_path))
    transcript_index = load_transcript_index(data_path)
    queue_before = whisper_work_rows(catalog)
    before_effective = _remaining_effective_minutes(queue_before)
    selected = select_queue_rows(catalog, transcript_index, limit)
    now_start = _utc(state.now())
    selected_ids = [str(row.get("video_id")) for row in selected]

    if not execute:
        return {
            "status": "dry_run",
            "stop_reason": None,
            "queue_before": len(queue_before),
            "queue_after": len(queue_before),
            "remaining_effective_minutes_before": before_effective,
            "remaining_effective_minutes_after": before_effective,
            "videos_selected": len(selected),
            "videos_attempted": 0,
            "videos_transcribed": 0,
            "videos_no_transcript": 0,
            "videos_failed": 0,
            "videos_kept_for_existing_route": 0,
            "skipped_terminal": 0,
            "transcripts_by_source": {source: 0 for source in CAPTION_API_ORDER},
            "source_attempts": {source: 0 for source in CAPTION_API_ORDER},
            "selected_video_ids": selected_ids,
            "chars_written": 0,
            "language": lang,
            "state": state.summary(now_start),
            "updated_at": _iso(now_start),
        }

    attempted = 0
    transcribed = 0
    no_transcript_videos = 0
    failed_videos = 0
    kept_for_existing = 0
    skipped_terminal = 0
    chars_written = 0
    by_source: dict[str, int] = {source: 0 for source in CAPTION_API_ORDER}
    source_attempts: dict[str, int] = {source: 0 for source in CAPTION_API_ORDER}
    stored_items: list[dict[str, Any]] = []
    status = "ok"
    stop_reason: str | None = None

    if not selected:
        status = "queue_empty"
        stop_reason = "no eligible whisper-queue rows"
    else:
        all_out, reasons = state.all_exhausted(state.now())
        if all_out:
            status = "all_sources_exhausted"
            stop_reason = "all sources unavailable: " + ", ".join(
                f"{source}={reason}" for source, reason in reasons.items()
            )

    for row in selected if status == "ok" else []:
        video_id = str(row.get("video_id") or "").strip()
        if not video_id:
            continue
        current = catalog.get(video_id) or row
        if (
            video_id in transcript_index
            or str(current.get("transcript_status") or "") in TERMINAL_STATUSES
        ):
            skipped_terminal += 1
            continue
        all_out, reasons = state.all_exhausted(state.now())
        if all_out:
            status = "all_sources_exhausted"
            stop_reason = "all sources unavailable: " + ", ".join(
                f"{source}={reason}" for source, reason in reasons.items()
            )
            break
        if not str(current.get("channel_id") or "").strip():
            logger(f"[free-caption-apis] skip {video_id}: no channel_id")
            failed_videos += 1
            kept_for_existing += 1
            continue
        result = router.try_video(video_id, lang=lang, duration=current.get("duration"))
        attempted += 1
        for attempt in result.get("attempts") or []:
            source = str(attempt.get("source") or "")
            if source in source_attempts:
                source_attempts[source] += 1
        result_status = str(result.get("status") or "")
        if result_status == "ok":
            source = str(result.get("source") or "")
            now_iso = _iso(state.now())
            try:
                catalog, transcript_row = store_caption_transcript(
                    data_path,
                    catalog,
                    current,
                    result,
                    now_iso=now_iso,
                    log=logger,
                )
            except ValueError as exc:
                logger(f"[free-caption-apis] store failed {video_id}: {exc}")
                failed_videos += 1
                kept_for_existing += 1
                continue
            transcript_index[video_id] = {
                "transcript_source": transcript_row.get("transcript_source"),
                "language": transcript_row.get("language"),
            }
            save_catalog(catalog_path(data_path), catalog)
            write_whisper_queue(data_path, catalog)
            transcribed += 1
            if source in by_source:
                by_source[source] += 1
            text_len = len(str(result.get("text") or ""))
            chars_written += text_len
            stored_items.append(
                {
                    "video_id": video_id,
                    "source": source,
                    "language": transcript_row.get("language"),
                    "transcript_source": transcript_row.get("transcript_source"),
                    "chars": text_len,
                }
            )
        elif result_status == "exhausted":
            status = "all_sources_exhausted"
            stop_reason = "all sources unavailable after " + video_id
            kept_for_existing += 1
            break
        elif result_status == "no_transcript":
            no_transcript_videos += 1
            kept_for_existing += 1
            logger(
                f"[free-caption-apis] {video_id}: no transcript from free sources; "
                "kept on existing whisper route"
            )
        else:
            failed_videos += 1
            kept_for_existing += 1
            logger(
                f"[free-caption-apis] {video_id}: free sources failed; "
                "kept on existing whisper route"
            )

    if transcribed:
        # Reload so the in-memory catalog matches the deterministic saved file.
        catalog = load_catalog(catalog_path(data_path))
    queue_after = whisper_work_rows(catalog)
    after_effective = _remaining_effective_minutes(queue_after)
    finished = _utc(state.now())
    now_iso = _iso(finished)
    state.save(finished)
    state_summary = state.summary(finished)
    if not status:
        status = "ok"
    if status == "ok":
        all_out, reasons = state.all_exhausted(finished)
        if all_out:
            stop_reason = "all sources unavailable after run: " + ", ".join(
                f"{source}={reason}" for source, reason in reasons.items()
            )

    summary: dict[str, Any] = {
        "status": status,
        "stop_reason": stop_reason,
        "queue_before": len(queue_before),
        "queue_after": len(queue_after),
        "remaining_effective_minutes_before": before_effective,
        "remaining_effective_minutes_after": after_effective,
        "videos_selected": len(selected),
        "videos_attempted": attempted,
        "videos_transcribed": transcribed,
        "videos_no_transcript": no_transcript_videos,
        "videos_failed": failed_videos,
        "videos_kept_for_existing_route": kept_for_existing,
        "skipped_terminal": skipped_terminal,
        "transcripts_by_source": by_source,
        "source_attempts": source_attempts,
        "selected_video_ids": selected_ids,
        "stored": stored_items,
        "chars_written": chars_written,
        "language": lang,
        "state": state_summary,
        "updated_at": now_iso,
        "run_id": os.environ.get("GITHUB_RUN_ID") or "",
    }

    write_whisper_queue(data_path, catalog)
    update_whisper_status(
        data_path,
        {
            "updated_at": now_iso,
            "queue_size": len(queue_after),
            "remaining_effective_minutes": after_effective,
            "videos_requested": attempted,
            "videos_succeeded": transcribed,
            "videos_no_transcript": no_transcript_videos,
            "videos_failed": failed_videos,
            "free_caption_apis": {
                "updated_at": now_iso,
                "run_id": summary["run_id"],
                "status": status,
                "reason": stop_reason,
                "route_order": list(CAPTION_API_ORDER),
                "queue_before": len(queue_before),
                "queue_after": len(queue_after),
                "remaining_effective_minutes_before": before_effective,
                "remaining_effective_minutes_after": after_effective,
                "videos_requested": attempted,
                "videos_succeeded": transcribed,
                "videos_no_transcript": no_transcript_videos,
                "videos_failed": failed_videos,
                "videos_kept_for_existing_route": kept_for_existing,
                "transcripts_by_source": by_source,
                "source_attempts": source_attempts,
                "chars_written": chars_written,
                "state": state_summary,
            },
        },
    )
    _save_manifest(
        data_path,
        channels_file=channels_file,
        last_run={
            "command": "free_caption_apis_drain",
            "finished_at": now_iso,
            "run_id": summary["run_id"],
            "source": "free_caption_apis",
            "status": status,
            "reason": stop_reason,
            "queue_before": len(queue_before),
            "queue_after": len(queue_after),
            "remaining_effective_minutes_after": after_effective,
            "videos_requested": attempted,
            "videos_succeeded": transcribed,
            "transcripts_by_source": by_source,
            "source_attempts": source_attempts,
            "chars_written": chars_written,
            "state": state_summary,
        },
        log=logger,
    )
    return summary
