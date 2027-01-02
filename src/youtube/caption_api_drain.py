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
from typing import Any, Callable, Iterable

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
    whisper_queue_sort_key,
    whisper_work_rows,
    write_whisper_queue,
)
from .storage import load_transcript_index, upsert_transcript
from .transcript import build_transcript_row
from .util import utcnow, utcnow_iso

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


CAPTION_SKIP_REASONS = {
    "no_captions": "no_captions",
    "captions_disabled": "no_captions",
    "captions_disabled_by_owner": "no_captions",
    "audio_only": "audio_only",
}


def caption_unavailable_reason(value: Any) -> str:
    """Normalise a provider/result reason to our two terminal skip reasons."""
    text = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    if text in ("audio_only", "audio", "only_audio"):
        return "audio_only"
    return "no_captions"


def unservable_queue_reason(row: dict[str, Any]) -> str | None:
    """Honest skip reason when the video is known audio-only or has captions disabled.

    A whisper-queue row with ``transcript_reason: no_captions`` already came from a
    captions-disabled answer (for example Apify ``TranscriptsDisabled`` / "Captions
    are disabled for this video.").  Rows where captions were only blocked keep
    ``captions_blocked`` and stay eligible.
    """
    if row.get("audio_only") is True:
        return "audio_only"
    reason = str(row.get("transcript_reason") or "").strip().lower().replace("-", "_")
    return CAPTION_SKIP_REASONS.get(reason)


def _channel_caption_stats(catalog: dict[str, dict[str, Any]]) -> dict[str, dict[str, int]]:
    stats: dict[str, dict[str, int]] = {}
    for row in catalog.values():
        channel_id = str(row.get("channel_id") or "")
        if not channel_id:
            continue
        item = stats.setdefault(channel_id, {"ok": 0, "unavailable": 0, "free_ok": 0})
        status = row.get("transcript_status")
        if status == "ok":
            item["ok"] += 1
            if row.get("route") in CAPTION_API_ORDER:
                item["free_ok"] += 1
        elif status == "unavailable":
            item["unavailable"] += 1
    return stats


def rank_queue_rows_for_captions(
    rows: Iterable[dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Rank whisper-queue rows most likely to be served by a caption route first.

    Order: captions-blocked rows before captions-disabled rows; channels with a
    prior free-caption transcript; higher stored-transcript yield for that channel
    (smoothed); known short duration; then the normal queue order.
    """
    stats = _channel_caption_stats(catalog)

    def key(row: dict[str, Any]) -> tuple:
        reason = str(row.get("transcript_reason") or "").strip().lower()
        blocked_rank = 0 if reason in ("captions_blocked", "captions_disabled") else 1
        channel_id = str(row.get("channel_id") or "")
        info = stats.get(channel_id) or {"ok": 0, "unavailable": 0, "free_ok": 0}
        free_rank = 0 if info["free_ok"] > 0 else 1
        yield_score = (info["ok"] + 1.0) / (info["ok"] + info["unavailable"] + 2.0)
        duration = whisper_effective_seconds(row)
        known_rank = 0 if duration is not None and int(duration) > 0 else 1
        return (
            blocked_rank,
            free_rank,
            -round(yield_score, 4),
            known_rank,
            int(duration or 0),
            whisper_queue_sort_key(row),
        )

    return sorted(list(rows), key=key)


def audio_unservable_queue_reason(row: dict[str, Any]) -> str | None:
    """Reason the whisper audio pass cannot use a row (audio-only remains skipped).

    Captions-disabled rows (``transcript_reason: no_captions``) still have audio,
    so they stay on route whisper for the free audio fallback.
    """
    if row.get("audio_only") is True:
        return "audio_only"
    reason = str(row.get("transcript_reason") or "").strip().lower().replace("-", "_")
    if reason == "audio_only":
        return "audio_only"
    return None


def mark_caption_unavailable(
    catalog: dict[str, dict[str, Any]],
    row: dict[str, Any],
    reason: str,
    *,
    error: str | None = None,
    now_iso: str | None = None,
    keep_for_audio: bool = False,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Record an honest no-captions/audio-only reason.

    With ``keep_for_audio=True`` the row keeps its pending/failed status and
    ``route: whisper`` so the free audio pass can still transcribe it; only the
    reason/error are recorded.  Without it the row becomes terminal unavailable.
    """
    video_id = str(row.get("video_id") or "").strip()
    if not video_id:
        return catalog, {}
    skip_reason = caption_unavailable_reason(reason)
    detail = (error or ("captions disabled" if skip_reason == "no_captions" else "audio only")).strip()[:500]
    if keep_for_audio:
        status = row.get("transcript_status")
        if status not in ("pending", "failed"):
            status = "pending"
        update = {
            "video_id": video_id,
            "channel_id": str(row.get("channel_id") or "").strip(),
            "channel_name": str(row.get("channel_name") or ""),
            "transcript_status": status,
            "transcript_source": None,
            "language": row.get("language"),
            "transcript_reason": skip_reason,
            "transcript_error": detail,
            "route": "whisper",
            "updated_at": now_iso or utcnow_iso(),
        }
    else:
        update = {
            "video_id": video_id,
            "channel_id": str(row.get("channel_id") or "").strip(),
            "channel_name": str(row.get("channel_name") or ""),
            "transcript_status": "unavailable",
            "transcript_source": None,
            "language": row.get("language"),
            "transcript_reason": skip_reason,
            "transcript_error": detail,
            "route": None,
            "updated_at": now_iso or utcnow_iso(),
        }
    merged, _ = merge_catalog(catalog, [update])
    return merged, update


def mark_unservable_queue_rows(
    data_dir: str | Path,
    catalog: dict[str, dict[str, Any]],
    *,
    channel_ids: set[str] | None = None,
    transcript_index: dict[str, dict[str, Any]] | None = None,
    now_iso: str | None = None,
    log: Logger | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, int]]:
    """Remove known audio-only rows from the whisper audio queue.

    Captions-disabled rows (``no_captions``) keep their reason and stay on
    ``route: whisper`` for the free audio fallback; they are only skipped by
    free caption API selection.  Audio-only rows are written unavailable with
    ``route: null``.  Returns the catalog and counts per reason.
    """
    data_path = Path(data_dir)
    index = transcript_index or {}
    stamp = now_iso or utcnow_iso()
    updates: dict[str, dict[str, Any]] = {}
    counts = {"no_captions": 0, "audio_only": 0}
    for row in catalog.values():
        if row.get("transcript_status") not in ("pending", "failed"):
            continue
        if row.get("route") != "whisper":
            continue
        video_id = str(row.get("video_id") or "").strip()
        if not video_id or video_id in index:
            continue
        channel_id = str(row.get("channel_id") or "").strip()
        if channel_ids is not None and channel_id not in channel_ids:
            continue
        reason = audio_unservable_queue_reason(row)
        if reason is None:
            continue
        detail = "audio only video (transcript_reason audio_only)"
        updates[video_id] = {
            "video_id": video_id,
            "channel_id": channel_id,
            "channel_name": str(row.get("channel_name") or ""),
            "transcript_status": "unavailable",
            "transcript_source": None,
            "language": row.get("language"),
            "transcript_reason": reason,
            "transcript_error": detail,
            "route": None,
            "updated_at": stamp,
        }
        counts[reason] += 1
    if not updates:
        return catalog, counts
    merged, _ = merge_catalog(catalog, updates.values())
    save_catalog(catalog_path(data_path), merged)
    parts_dir = data_path / WHISPER_PARTS_DIRNAME
    for video_id in updates:
        try:
            (parts_dir / f"{video_id}.json").unlink(missing_ok=True)
        except OSError:
            pass
    write_whisper_queue(data_path, merged)
    if log is not None:
        log(
            f"[caption-skip] skipped {counts['no_captions']} captions-disabled and "
            f"{counts['audio_only']} audio-only rows; audio queue now {len(whisper_work_rows(merged))}"
        )
    return merged, counts


def select_queue_rows(
    catalog: dict[str, dict[str, Any]],
    transcript_index: dict[str, dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    """Eligible whisper-queue rows ranked for caption routes first; never terminal or stored."""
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
        if unservable_queue_reason(row) is not None:
            continue
        if video_id in transcript_index:
            continue
        eligible.append(row)
    return rank_queue_rows_for_captions(eligible, catalog)[: int(limit)]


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
    skipped_counts = {"no_captions": 0, "audio_only": 0}
    now_start = _utc(state.now())
    if not execute:
        selected = select_queue_rows(catalog, transcript_index, limit)
        selected_ids = [str(row.get("video_id")) for row in selected]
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
            "skipped_captions_disabled": 0,
            "skipped_audio_only": 0,
            "transcripts_by_source": {source: 0 for source in CAPTION_API_ORDER},
            "source_attempts": {source: 0 for source in CAPTION_API_ORDER},
            "selected_video_ids": selected_ids,
            "chars_written": 0,
            "language": lang,
            "state": state.summary(now_start),
            "updated_at": _iso(now_start),
        }

    catalog, skipped_counts = mark_unservable_queue_rows(
        data_path,
        catalog,
        transcript_index=transcript_index,
        log=logger,
    )
    selected = select_queue_rows(catalog, transcript_index, limit)
    selected_ids = [str(row.get("video_id")) for row in selected]
    attempted = 0
    transcribed = 0
    no_transcript_videos = 0
    failed_videos = 0
    kept_for_existing = 0
    skipped_terminal = 0
    marked_unavailable = 0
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
            reason = caption_unavailable_reason(result.get("reason"))
            error_detail = ""
            for attempt in reversed(result.get("attempts") or []):
                detail = attempt.get("error") or attempt.get("reason")
                if detail:
                    error_detail = f"{attempt.get('source') or 'caption route'}: {detail}"
                    break
            catalog, _ = mark_caption_unavailable(
                catalog,
                current,
                reason,
                error=error_detail or None,
                now_iso=_iso(state.now()),
                keep_for_audio=True,
            )
            try:
                (data_path / WHISPER_PARTS_DIRNAME / f"{video_id}.json").unlink(missing_ok=True)
            except OSError:
                pass
            save_catalog(catalog_path(data_path), catalog)
            write_whisper_queue(data_path, catalog)
            kept_for_existing += 1
            logger(
                f"[free-caption-apis] {video_id}: no transcript from free sources; "
                f"kept reason {reason} on whisper audio route"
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
        "videos_marked_unavailable": marked_unavailable,
        "skipped_terminal": skipped_terminal,
        "skipped_captions_disabled": skipped_counts.get("no_captions", 0),
        "skipped_audio_only": skipped_counts.get("audio_only", 0),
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
                "videos_marked_unavailable": marked_unavailable,
                "skipped_captions_disabled": skipped_counts.get("no_captions", 0),
                "skipped_audio_only": skipped_counts.get("audio_only", 0),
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
