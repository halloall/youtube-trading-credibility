"""High-level pipelines: RSS monitor, upload listing, backfill, transcript fetch."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Callable, Iterable

from .catalog import catalog_path, load_catalog, merge_catalog, save_catalog
from .channels import Channel, load_channels, select_channels
from .constants import (
    APIFY_BATCH_SIZE,
    APIFY_DEFAULT_MONTHLY_CAP,
    APIFY_TOKEN_ENV,
    BLOCKED_THRESHOLD,
    DEFAULT_MAX_LIST,
    DEFAULT_MAX_TRANSCRIPTS,
    DEFAULT_MONITOR_MAX_TRANSCRIPTS,
    FAILURE_THRESHOLD,
    MAX_RETRIES,
    PERMANENT_AUDIO_FAILURE_REASONS,
    PROMOTED_CHANNEL_IDS,
    SLEEP_MAX_SECONDS,
    SLEEP_MIN_SECONDS,
    SUPADATA_API_KEY_ENV,
    SUPADATA_DEFAULT_MONTHLY_CAP,
    PROXY_MAX_TRIES_DEFAULT,
    PROXY_POOL_SIZE_DEFAULT,
    TUBEALFRED_DEFAULT_MONTHLY_CAP,
    WEBDL_API_KEY_ENV,
    WEBDL_DEFAULT_MONTHLY_CAP,
    WEBDL_MONTHLY_SAFETY_MARGIN,
    WHISPER_COMPUTE_TYPE,
    WHISPER_LONG_VIDEO_SECONDS,
    WHISPER_MAX_CONSECUTIVE_AUDIO_FAILURES,
    WHISPER_MAX_AUDIO_MINUTES_DEFAULT,
    WHISPER_MAX_WALL_MINUTES_DEFAULT,
    WHISPER_MAX_CLIP_SECONDS,
    WHISPER_MAX_PER_RUN,
    WHISPER_MODEL,
    WHISPER_PARTS_DIRNAME,
    WHISPER_PERMANENT_FAILURE_LIMIT,
    YOUTUBE_WATCH_URL,
    YTDLP_PINNED_VERSION,
    default_channels_file,
    default_data_dir,
)
from .caption_api_drain import (
    caption_unavailable_reason,
    mark_caption_unavailable,
    mark_unservable_queue_rows,
    rank_queue_rows_for_captions,
    store_caption_transcript,
    unservable_queue_reason,
)
from .free_caption_apis import (
    CAPTION_API_ORDER,
    COOLDOWN_MAX_SINGLE_WAIT_SECONDS,
    CREDIT_CAPTION_SOURCES,
    FREE_PHASE_MAX_TOTAL_WAIT_SECONDS,
    FreeCaptionRouter,
)
from .apify import (
    STOP_KINDS as APIFY_STOP_KINDS,
    ApifyBudget,
    ApifyClient,
    ApifyError,
    fetch_batch as apify_fetch_batch,
    load_cache as load_apify_cache,
    prune_cache as prune_apify_cache,
    save_cache as save_apify_cache,
)
from .supadata import (
    STOP_KINDS as SUPADATA_STOP_KINDS,
    SupadataBudget,
    SupadataClient,
    SupadataError,
    estimate_credits as supadata_estimate_credits,
)
from .proxy_pool import PROXY_POOL_MAX_ENTRIES, ProxyPool, media_duration_seconds
from .webdl import (
    STOP_KINDS as WEBDL_STOP_KINDS,
    DownloadClient as WebdlClient,
    WebdlBudget,
    WebdlError,
)
from .manifest import build_manifest, load_uploads_cache, save_manifest, save_uploads_cache
from .report import (
    plan_whisper_batch,
    whisper_audio_budget_seconds,
    whisper_job_wall_budget_seconds,
    read_whisper_status,
    webdl_monthly_guard_reason,
    whisper_effective_seconds,
    whisper_plan_realtime_factor,
    whisper_status_payload,
    whisper_work_rows,
    write_whisper_queue,
    write_whisper_status,
)
from .rss import fetch_channel_rss
from .storage import load_transcript_index, upsert_transcript
from .transcript import build_transcript_row, select_track_from_metadata
from .tubealfred import (
    LANGS_FOR_REQUEST,
    STOP_KINDS as TUBEALFRED_STOP_KINDS,
    TubeAlfredBudget,
    TubeAlfredClient,
    TubeAlfredError,
)
from .util import (
    atomic_write_json,
    months_ago,
    parse_utc,
    to_utc_iso,
    truncate_description,
    utcnow,
    utcnow_iso,
)
from .vtt import clean_vtt
from .whisper import WhisperError, transcribe_audio
from .ytdlp import YtdlpClient, YtdlpError

Logger = Callable[[str], None]

# Transcript sources accepted by --source. auto = yt-dlp, then Apify (batch), Supadata
# for Apify TranscriptsDisabled ids, whisper last. TubeAlfred stays an extra option.
SOURCES = ("auto", "ytdlp", "apify", "supadata", "tubealfred", "whisper")


def _new_channel_stats() -> dict:
    return {
        "rss_entries": 0,
        "rss_new": 0,
        "uploads_listed": 0,
        "transcripts_new": 0,
        "free_caption_transcripts": 0,
        "manual": 0,
        "auto": 0,
        "whisper": 0,
        "apify_transcripts": 0,
        "apify_no_captions": 0,
        "apify_errors": 0,
        "supadata_transcripts": 0,
        "supadata_no_captions": 0,
        "supadata_errors": 0,
        "webdl_transcripts": 0,
        "webdl_errors": 0,
        "proxy_transcripts": 0,
        "mihomo_transcripts": 0,
        "cache_transcripts": 0,
        "tubealfred_transcripts": 0,
        "tubealfred_no_captions": 0,
        "tubealfred_errors": 0,
        "no_captions": 0,
        "unavailable_videos": 0,
        "failed": 0,
        "blocked_errors": 0,
        "rate_limited_errors": 0,
        "skipped_cached": 0,
        "skipped_old": 0,
        "attempts": 0,
        "remaining_backlog": None,
        "done_scanning": False,
    }


def rss_row_to_catalog(rss_row: dict, channel: Channel, *, route: str = "captions") -> dict:
    return {
        "video_id": rss_row.get("video_id"),
        "channel_id": channel.id,
        "channel_name": rss_row.get("channel_name") or channel.name,
        "title": rss_row.get("title") or "",
        "published_at": rss_row.get("published_at"),
        "duration": None,
        "url": rss_row.get("url"),
        "description": truncate_description(rss_row.get("description") or ""),
        "transcript_status": "pending",
        "route": route,
        "updated_at": utcnow_iso(),
    }


def _listing_entry_to_whisper_row(entry: dict, channel: Channel) -> dict:
    """Catalog row from a real channel upload listing entry (no invented dates)."""
    video_id = str(entry.get("video_id") or "").strip()
    return {
        "video_id": video_id,
        "channel_id": channel.id,
        "channel_name": channel.name,
        "title": str(entry.get("title") or ""),
        "published_at": None,
        "duration": entry.get("duration"),
        "url": entry.get("url") or YOUTUBE_WATCH_URL.format(video_id=video_id),
        "description": None,
        "transcript_status": "pending",
        "transcript_source": None,
        "language": None,
        "transcript_reason": None,
        "transcript_error": None,
        "route": "whisper",
        "updated_at": utcnow_iso(),
    }


def _refill_whisper_queue_from_listings(
    channels: list[Channel],
    listings: dict[str, list[dict]],
    catalog: dict[str, dict],
    *,
    log: Logger,
) -> tuple[dict[str, dict], int]:
    """Add missing real upload-listing entries to the whisper queue as pending rows.

    The upload cache is a flat playlist, so entries carry title, duration and URL
    but no upload date.  Rows keep ``published_at: null`` instead of inventing a
    date.  Existing catalog rows are never changed here.
    """
    incoming: list[dict] = []
    seen: set[str] = set()
    for channel in channels:
        added_channel = 0
        for entry in listings.get(channel.id) or []:
            video_id = str(entry.get("video_id") or "").strip()
            if not video_id or video_id in catalog or video_id in seen:
                continue
            seen.add(video_id)
            incoming.append(_listing_entry_to_whisper_row(entry, channel))
            added_channel += 1
        if added_channel:
            log(f"[refill] {channel.name}: {added_channel} listing rows added to whisper queue")
    if not incoming:
        return catalog, 0
    catalog, added = merge_catalog(catalog, incoming)
    log(f"[refill] {len(added)} real upload-listing rows added to whisper queue")
    return catalog, len(added)


def _is_older_than(published_at: str | None, cutoff) -> bool:
    if cutoff is None or not published_at:
        return False
    dt = parse_utc(published_at)
    return bool(dt is not None and dt < cutoff)


def _apify_promoted_work_channels(channels: list[Channel], log: Logger) -> list[Channel]:
    """Restrict Apify batch work to the promoted channels without touching RSS/listings."""
    promoted = set(PROMOTED_CHANNEL_IDS)
    selected = [ch for ch in channels if ch.id in promoted]
    log(
        f"[apify] promoted-only: {len(selected)}/{len(channels)} channels selected for "
        "Apify batch work (RSS and upload listings still cover the full selection)"
    )
    return selected


def _meta_to_catalog_update(meta: dict, channel: Channel, *, mark_pending_if_new: bool) -> dict:
    update = {
        "video_id": meta.get("video_id"),
        "channel_id": channel.id,
        "channel_name": meta.get("channel_name") or channel.name,
        "title": meta.get("title") or "",
        "published_at": meta.get("published_at"),
        "duration": meta.get("duration"),
        "url": meta.get("url"),
        "description": meta.get("description"),
        "updated_at": utcnow_iso(),
    }
    if mark_pending_if_new:
        update["transcript_status"] = "pending"
        update["route"] = "captions"
    return update


class Fetcher:
    """Fetch metadata + one caption track (or whisper) for individual videos."""

    def __init__(
        self,
        data_dir: Path,
        client: YtdlpClient,
        catalog: dict[str, dict],
        transcript_index: dict[str, dict],
        stats: dict[str, dict],
        *,
        source: str = "auto",
        whisper: bool = False,
        whisper_max: int = WHISPER_MAX_PER_RUN,
        whisper_model: str = WHISPER_MODEL,
        whisper_compute_type: str = WHISPER_COMPUTE_TYPE,
        tubealfred: TubeAlfredClient | None = None,
        tubealfred_budget: TubeAlfredBudget | None = None,
        apify: ApifyClient | None = None,
        apify_budget: ApifyBudget | None = None,
        apify_cache: dict[str, dict] | None = None,
        supadata: SupadataClient | None = None,
        supadata_budget: SupadataBudget | None = None,
        webdl: WebdlClient | None = None,
        webdl_budget: WebdlBudget | None = None,
        proxy_pool: ProxyPool | None = None,
        blocked_threshold: int = BLOCKED_THRESHOLD,
        failure_threshold: int = FAILURE_THRESHOLD,
        keep_failed_in_queue: bool = False,
        log: Logger = print,
    ):
        self.data_dir = Path(data_dir)
        self.keep_failed_in_queue = bool(keep_failed_in_queue)
        self.client = client
        self.catalog = catalog
        self.transcript_index = transcript_index
        self.stats = stats
        self.source = source if source in SOURCES else "auto"
        uses_webdl = self.source in ("auto", "apify", "whisper")
        self.webdl = (
            webdl
            if uses_webdl and webdl is not None and webdl_budget is not None and webdl_budget.max_requests > 0
            else None
        )
        self.webdl_budget = webdl_budget if self.webdl is not None else None
        self.webdl_stopped = False
        self.webdl_stop_kind = ""
        # webdl is the audio source for whisper, so enabling it activates whisper too.
        self.whisper_active = (
            (bool(whisper) or self.source == "whisper" or self.webdl is not None)
            and self.source not in ("tubealfred", "supadata")
        )
        self.whisper_enabled = self.whisper_active
        self.proxy_pool = (
            proxy_pool
            if uses_webdl and self.whisper_active and proxy_pool is not None and proxy_pool.max_tries > 0
            else None
        )
        # Dedicated whisper batches are bounded by audio time, not by video count.
        if self.whisper_active:
            self.whisper_remaining = 10**9 if self.source == "whisper" else max(0, int(whisper_max))
        else:
            self.whisper_remaining = 0
        self.whisper_used = 0
        self.whisper_chars_run = 0
        self.whisper_audio_seconds = 0.0
        self.whisper_download_seconds = 0.0
        self.whisper_transcribe_seconds = 0.0
        self.whisper_partial = 0
        self.whisper_model = whisper_model
        self.whisper_compute_type = whisper_compute_type
        self.whisper_broken = False
        self.whisper_error = ""
        self.whisper_download_deadline: float | None = None
        self.whisper_chunk_limit: float | None = None
        self.whisper_audio_routes: set[str] = set()
        self.whisper_chunks_run = 0
        self.whisper_failure_reasons: dict[str, int] = {}
        self.whisper_last_failure_reason: str | None = None
        self.blocked_threshold = max(1, int(blocked_threshold))
        self.failure_threshold = max(1, int(failure_threshold))
        self.consecutive_blocks = 0
        self.consecutive_failures = 0
        self.last_block_message = ""
        self.last_failure_message = ""
        self.stopped = False
        self.stop_kind = ""
        self.stop_reason = ""
        self.log = log
        uses_apify = self.source in ("auto", "apify")
        self.apify = (
            apify
            if uses_apify and apify is not None and apify_budget is not None and apify_budget.max_runs > 0
            else None
        )
        self.apify_budget = apify_budget if self.apify is not None else None
        self.apify_cache = (
            apify_cache if apify_cache is not None else (load_apify_cache(self.data_dir) if self.apify is not None else {})
        )
        self.apify_cache_dirty = False
        self.apify_stopped = False
        self.apify_stop_kind = ""
        uses_supadata = self.source in ("auto", "apify", "supadata")
        self.supadata = (
            supadata
            if uses_supadata and supadata is not None and supadata_budget is not None and supadata_budget.max_credits > 0
            else None
        )
        self.supadata_budget = supadata_budget if self.supadata is not None else None
        self.supadata_stopped = False
        self.supadata_stop_kind = ""
        uses_tubealfred = self.source in ("auto", "tubealfred") and not (self.source == "auto" and self.apify is not None)
        self.tubealfred = (
            tubealfred
            if uses_tubealfred and tubealfred is not None and tubealfred_budget is not None and tubealfred_budget.max_credits > 0
            else None
        )
        self.tubealfred_budget = tubealfred_budget if self.tubealfred is not None else None
        self.tubealfred_stopped = False
        self.tubealfred_stop_kind = ""

    def stats_for(self, channel_id: str) -> dict:
        return self.stats.setdefault(channel_id, _new_channel_stats())

    def _merge(self, rows: Iterable[dict]) -> list[str]:
        self.catalog, new_ids = merge_catalog(self.catalog, rows)
        return new_ids

    def _persist_after_transcript(self) -> None:
        """Save catalog + queue immediately after a transcript write.

        A canceled job must not lose the catalog row for a transcript that is
        already on disk.
        """
        save_catalog(catalog_path(self.data_dir), self.catalog)
        try:
            write_whisper_queue(self.data_dir, self.catalog)
        except OSError:
            pass

    # ------------------------------------------------------------------ errors
    def _record_failure(self, message: str, video_id: str, channel: Channel, stats: dict, *, kind: str = "") -> str:
        stats["failed"] += 1
        self.consecutive_blocks = 0
        self.consecutive_failures += 1
        self._merge(
            [
                {
                    "video_id": video_id,
                    "channel_id": channel.id,
                    "channel_name": channel.name,
                    "transcript_status": "failed",
                    "route": "captions",
                    "updated_at": utcnow_iso(),
                }
            ]
        )
        self.last_failure_message = str(message)
        self.log(f"[failed:{kind or 'error'}] {channel.name} | {video_id}: {str(message)[:220]}")
        # The streak is turned into an early stop by _activate_failure_stop() only when
        # another video or batch is about to be fetched.  A streak that reaches the
        # threshold on the last candidate of the run does not stop or fail it.
        return "failed"

    def _activate_failure_stop(self) -> bool:
        """Turn a consecutive-failure streak into the early stop, right before more work.

        Returns True when the stop blocks the next fetch, False when the streak is below
        the threshold or the fetcher is already stopped.  A streak that ended the run
        (no further candidate) never reaches this check, so the run stays exit 0.
        """
        if self.stopped or self.consecutive_failures < self.failure_threshold:
            return False
        self.stopped = True
        self.stop_kind = "failures"
        self.stop_reason = (
            f"Stopped after {self.consecutive_failures} consecutive failures "
            f"({self.last_failure_message[:160]})"
        )
        return True

    def _handle_error(self, exc: YtdlpError, video_id: str, channel: Channel, stats: dict, *, stage: str) -> str:
        self.log(f"[{exc.kind}] {stage} {video_id}: {exc.message}")
        if exc.kind == "blocked":
            stats["blocked_errors"] += 1
            self.consecutive_blocks += 1
            self.last_block_message = exc.message
            if self.consecutive_blocks >= self.blocked_threshold:
                self.stopped = True
                self.stop_kind = "blocked"
                self.stop_reason = f"YouTube blocked yt-dlp requests ({exc.message})"
            return "blocked"
        if exc.kind == "rate_limited":
            stats["rate_limited_errors"] += 1
            self.stopped = True
            self.stop_kind = "rate_limited"
            self.stop_reason = f"YouTube rate limit (HTTP 429) persisted after retries ({exc.message})"
            return "rate_limited"
        if exc.kind == "unavailable":
            self.consecutive_blocks = 0
            self.consecutive_failures = 0
            stats["unavailable_videos"] += 1
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": channel.name,
                        "transcript_status": "unavailable",
                        "updated_at": utcnow_iso(),
                    }
                ]
            )
            return "unavailable"
        return self._record_failure(exc.message, video_id, channel, stats, kind=exc.kind)

    # ------------------------------------------------------------------ tubealfred
    def _mark_tubealfred_stopped(self, kind: str, reason: str) -> None:
        self.tubealfred_stopped = True
        if not self.tubealfred_stop_kind:
            self.tubealfred_stop_kind = kind
        if self.tubealfred_budget is not None and not self.tubealfred_budget.stop_reason:
            self.tubealfred_budget.stop_reason = reason

    def _tubealfred_request(self, video_id: str, channel: Channel, row: dict, stats: dict) -> tuple[str, str]:
        """Call TubeAlfred once for one video.

        Returns (outcome, detail) with outcome one of: 'transcript', 'unavailable'
        (no captions, terminal, 0 credits), 'credits' (budget/source stopped),
        'error' (request failed; caller decides), 'disabled'.
        """
        client = self.tubealfred
        budget = self.tubealfred_budget
        if client is None or budget is None:
            return "disabled", ""
        if self.tubealfred_stopped:
            return "credits", self.tubealfred_stop_kind or "stopped"
        reason = budget.check()
        if reason is not None:
            self._mark_tubealfred_stopped("credits", reason)
            self.log(
                f"[tubealfred] stopped for this run ({reason}): credits this run {budget.run_credits}/{budget.max_credits}, "
                f"this month {budget.month_spent}/{budget.monthly_cap}"
            )
            return "credits", reason
        language = channel.lang if channel.lang in LANGS_FOR_REQUEST else None
        budget.note_request()
        try:
            result = client.fetch_transcript(video_id, language=language)
        except TubeAlfredError as exc:
            budget.record_error()
            stats["tubealfred_errors"] += 1
            self.log(f"[tubealfred:{exc.kind}] {video_id}: {exc.message[:200]}")
            if exc.kind in TUBEALFRED_STOP_KINDS:
                self._mark_tubealfred_stopped(exc.kind, f"{exc.kind}: {exc.message[:160]}")
                self.log(f"[tubealfred] disabled for this run: {exc.kind} ({exc.message[:160]})")
            return "error", exc.message
        fetched_at = utcnow_iso()
        row = row or {}
        channel_name = row.get("channel_name") or channel.name
        if result.get("result") == "no_captions":
            # Unavailable transcript: 0 credits, recorded as a terminal no_captions state.
            budget.record_no_captions()
            stats["tubealfred_no_captions"] += 1
            stats["no_captions"] += 1
            self.consecutive_failures = 0
            self.consecutive_blocks = 0
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": channel_name,
                        "transcript_status": "unavailable",
                        "transcript_reason": "no_captions",
                        "updated_at": fetched_at,
                    }
                ]
            )
            title = str(row.get("title") or "")[:70]
            self.log(f"[no-captions:tubealfred] {channel.name} | {video_id} | {title}")
            return "unavailable", "no_captions"
        # Available transcript: 1 credit.
        budget.record_transcript()
        source = result.get("source") if result.get("source") in ("manual", "auto") else "auto"
        transcript_lang = result.get("language") or language
        transcript_row = build_transcript_row(
            video_id=video_id,
            channel_id=channel.id,
            channel_name=channel_name,
            title=row.get("title") or "",
            published_at=row.get("published_at"),
            duration=row.get("duration"),
            url=row.get("url"),
            description=row.get("description"),
            language=transcript_lang,
            transcript_source=source,
            fetched_at=fetched_at,
            text=result["text"],
            segments=result["segments"],
        )
        upsert_transcript(self.data_dir, transcript_row)
        self.transcript_index[video_id] = {"transcript_source": source, "language": transcript_lang}
        self._merge(
            [
                {
                    "video_id": video_id,
                    "channel_id": channel.id,
                    "channel_name": channel_name,
                    "transcript_status": "ok",
                    "transcript_source": source,
                    "language": transcript_lang,
                    "fetched_at": fetched_at,
                    "updated_at": fetched_at,
                }
            ]
        )
        self._persist_after_transcript()
        stats["transcripts_new"] += 1
        stats[source] += 1
        stats["tubealfred_transcripts"] += 1
        self.consecutive_failures = 0
        self.consecutive_blocks = 0
        self.log(
            f"[ok:tubealfred] {channel.name} | {video_id} | {source} | {transcript_lang} | "
            f"{len(result['text'])} chars | {len(result['segments'])} segments | "
            f"credits this run {budget.run_credits}/{budget.max_credits}, this month {budget.month_spent}/{budget.monthly_cap}"
        )
        return "transcript", ""

    def _process_tubealfred_only(self, video_id: str, channel: Channel, row: dict | None, stats: dict, *, cutoff=None) -> str:
        """--source tubealfred: TubeAlfred only; no yt-dlp metadata/subtitle/audio calls."""
        row = row or {}
        published = row.get("published_at")
        if cutoff is not None and not published:
            # Upload date unknown without yt-dlp metadata; pause scanning this channel.
            return "needs_metadata"
        if _is_older_than(published, cutoff):
            return "old"
        outcome, detail = self._tubealfred_request(video_id, channel, row, stats)
        if outcome in ("transcript", "unavailable"):
            return outcome
        budget = self.tubealfred_budget
        if outcome == "credits":
            self.stopped = True
            self.stop_kind = "credits"
            if budget is not None:
                self.stop_reason = (
                    f"TubeAlfred credit budget reached ({detail}): spent {budget.run_credits}/{budget.max_credits} this run, "
                    f"{budget.month_spent}/{budget.monthly_cap} this month"
                )
            else:
                self.stop_reason = f"TubeAlfred stopped ({detail})"
            return "credits"
        if outcome == "disabled":
            return "cached"
        # outcome == "error": auth/forbidden/wallet errors stop the source; other errors mark the video failed.
        if self.tubealfred_stopped:
            self.stopped = True
            self.stop_kind = f"tubealfred_{self.tubealfred_stop_kind or 'error'}"
            self.stop_reason = f"TubeAlfred stopped ({self.tubealfred_stop_kind}): {detail[:200]}"
            return "credits"
        return self._record_failure(f"tubealfred error: {detail}", video_id, channel, stats, kind="tubealfred")

    def _fallback_after_ytdlp_error(
        self, exc: YtdlpError, video_id: str, channel: Channel, row: dict | None, stats: dict, *, cutoff=None
    ) -> str | None:
        """auto mode: try TubeAlfred after a yt-dlp error; None means keep normal yt-dlp error handling."""
        if self.source != "auto" or self.tubealfred is None or self.apify is not None:
            return None
        row = row or {}
        if cutoff is not None:
            if not row.get("published_at"):
                return None  # date window cannot be checked without metadata
            if _is_older_than(row.get("published_at"), cutoff):
                return "old"
        outcome, _detail = self._tubealfred_request(video_id, channel, row, stats)
        if outcome in ("transcript", "unavailable"):
            self.log(f"[tubealfred] fallback after yt-dlp {exc.kind} on {video_id}: {outcome}")
            return outcome
        return None

    # ------------------------------------------------------------------ apify + supadata
    def _mark_apify_stopped(self, kind: str, reason: str) -> None:
        self.apify_stopped = True
        if not self.apify_stop_kind:
            self.apify_stop_kind = kind
        if self.apify_budget is not None and not self.apify_budget.stop_reason:
            self.apify_budget.stop_reason = reason

    def _save_apify_cache(self) -> None:
        if self.apify_cache_dirty and self.apify is not None:
            save_apify_cache(self.data_dir, self.apify_cache)
            self.apify_cache_dirty = False

    def apify_capacity(self) -> int:
        """How many video ids the next Apify batch may carry (<= 100, inside the run budget)."""
        if self.apify is None or self.apify_budget is None or self.apify_stopped:
            return 0
        budget = self.apify_budget
        if budget.check() is not None:
            return 0
        return max(0, min(APIFY_BATCH_SIZE, budget.run_remaining, budget.month_remaining))

    def stop_apify_budget(self) -> str:
        budget = self.apify_budget
        if budget is None:
            return ""
        if self.apify_stopped and self.stop_kind == "apify_credits":
            return self.stop_reason
        reason = budget.stop_reason or budget.check() or "run_cap"
        text = (
            f"Apify run budget reached ({reason}): spent {budget.run_runs}/{budget.max_runs} runs this run, "
            f"{budget.month_spent}/{budget.monthly_cap} this month; remaining rows stay queued"
        )
        self._mark_apify_stopped("credits", text)
        self.stopped = True
        self.stop_kind = "apify_credits"
        self.stop_reason = text
        self.log(f"[apify] stopped for this run: {text}")
        return text

    def _mark_supadata_stopped(self, kind: str, reason: str) -> None:
        self.supadata_stopped = True
        if not self.supadata_stop_kind:
            self.supadata_stop_kind = kind
        if self.supadata_budget is not None and not self.supadata_budget.stop_reason:
            self.supadata_budget.stop_reason = reason

    def _supadata_request(self, video_id: str, channel: Channel, row: dict, stats: dict) -> tuple[str, str]:
        """Call Supadata once for a captions-disabled video (AI generation, mode=generate).

        Returns (outcome, detail): 'transcript', 'unavailable' (no speech / 206),
        'credits' (budget or plan limit reached), 'error', 'disabled'.
        """
        client = self.supadata
        budget = self.supadata_budget
        if client is None or budget is None:
            return "disabled", ""
        if self.supadata_stopped:
            return "credits", self.supadata_stop_kind or "stopped"
        estimate = supadata_estimate_credits(row.get("duration"))
        reason = budget.check_for(estimate)
        if reason is not None:
            text = (
                f"Supadata credit budget reached ({reason}): spent {budget.run_credits}/{budget.max_credits} this run, "
                f"{budget.month_spent}/{budget.monthly_cap} this month; next video needs ~{estimate} credits"
            )
            self._mark_supadata_stopped("credits", text)
            self.log(f"[supadata] stopped for this run: {text}")
            return "credits", reason
        language = channel.lang if channel.lang in LANGS_FOR_REQUEST else None
        budget.note_request(estimate)
        try:
            result = client.fetch_transcript(video_id, lang=language, duration_seconds=row.get("duration"))
        except SupadataError as exc:
            budget.record_error()
            stats["supadata_errors"] += 1
            self.log(f"[supadata:{exc.kind}] {video_id}: {exc.message[:200]}")
            if exc.kind in SUPADATA_STOP_KINDS:
                self._mark_supadata_stopped(exc.kind, f"{exc.kind}: {exc.message[:160]}")
                self.log(f"[supadata] disabled for this run: {exc.kind} ({exc.message[:160]})")
            return "error", exc.message
        fetched_at = utcnow_iso()
        row = row or {}
        credits_value = result.get("credits")
        credits = int(credits_value) if credits_value is not None else estimate
        credits_source = result.get("credits_source") or ("estimate" if credits_value is None else "header")
        channel_name = row.get("channel_name") or channel.name
        if result.get("result") == "no_captions":
            budget.record_no_captions(credits)
            stats["supadata_no_captions"] += 1
            stats["no_captions"] += 1
            self.log(
                f"[no-captions:supadata] {channel.name} | {video_id} | {result.get('reason') or 'empty'} | {credits} credits "
                f"({credits_source}) | this run {budget.run_credits}/{budget.max_credits}, "
                f"this month {budget.month_spent}/{budget.monthly_cap}"
            )
            return "unavailable", result.get("reason") or "empty_content"
        budget.record_transcript(credits)
        source = "auto"
        transcript_lang = result.get("language") or language
        transcript_row = build_transcript_row(
            video_id=video_id,
            channel_id=channel.id,
            channel_name=channel_name,
            title=row.get("title") or "",
            published_at=row.get("published_at"),
            duration=row.get("duration"),
            url=row.get("url"),
            description=row.get("description"),
            language=transcript_lang,
            transcript_source=source,
            fetched_at=fetched_at,
            text=result["text"],
            segments=result["segments"],
        )
        upsert_transcript(self.data_dir, transcript_row)
        self.transcript_index[video_id] = {"transcript_source": source, "language": transcript_lang}
        self._merge(
            [
                {
                    "video_id": video_id,
                    "channel_id": channel.id,
                    "channel_name": channel_name,
                    "transcript_status": "ok",
                    "transcript_source": source,
                    "language": transcript_lang,
                    "fetched_at": fetched_at,
                    "transcript_reason": None,
                    "updated_at": fetched_at,
                }
            ]
        )
        self._persist_after_transcript()
        stats["transcripts_new"] += 1
        stats[source] += 1
        stats["supadata_transcripts"] += 1
        self.consecutive_failures = 0
        self.consecutive_blocks = 0
        self.log(
            f"[ok:supadata] {channel.name} | {video_id} | {transcript_lang} | {len(result['text'])} chars | "
            f"{credits} credits ({credits_source}) | this run {budget.run_credits}/{budget.max_credits}, "
            f"this month {budget.month_spent}/{budget.monthly_cap}"
        )
        return "transcript", ""

    def _process_supadata_only(self, video_id: str, channel: Channel, row: dict | None, stats: dict, *, cutoff=None) -> str:
        """--source supadata: Supadata only; no yt-dlp metadata/subtitle/audio calls."""
        row = row or {}
        published = row.get("published_at")
        if cutoff is not None and not published:
            return "needs_metadata"
        if _is_older_than(published, cutoff):
            return "old"
        outcome, detail = self._supadata_request(video_id, channel, row, stats)
        if outcome in ("transcript", "unavailable"):
            return outcome
        budget = self.supadata_budget
        if outcome == "credits":
            self.stopped = True
            self.stop_kind = "supadata_credits"
            if budget is not None:
                self.stop_reason = (
                    f"Supadata credit budget reached ({detail}): spent {budget.run_credits}/{budget.max_credits} this run, "
                    f"{budget.month_spent}/{budget.monthly_cap} this month"
                )
            else:
                self.stop_reason = f"Supadata stopped ({detail})"
            return "credits"
        if outcome == "disabled":
            return "cached"
        if self.supadata_stopped:
            self.stopped = True
            self.stop_kind = f"supadata_{self.supadata_stop_kind or 'error'}"
            self.stop_reason = f"Supadata stopped ({self.supadata_stop_kind}): {detail[:200]}"
            return "credits"
        return self._record_failure(f"supadata error: {detail}", video_id, channel, stats, kind="supadata")

    def _captions_off_route(self, row: dict) -> str:
        """Route for a captions-off row that stays pending.

        ``supadata`` while this month's credits can still cover the video estimate,
        otherwise ``whisper`` (the free audio route: yt-dlp via free proxies, then whisper).
        """
        budget = self.supadata_budget
        if budget is None:
            return "whisper"
        if budget.month_remaining >= supadata_estimate_credits((row or {}).get("duration")):
            return "supadata"
        return "whisper"

    def _apply_apify_result(
        self,
        video_id: str,
        channel: Channel,
        result: dict,
        stats: dict,
        *,
        from_cache: bool = False,
        cutoff=None,
    ) -> str:
        """Apply one Apify result: catalog metadata, transcript or no_captions, then Supadata / whisper."""
        fetched_at = utcnow_iso()
        row = self.catalog.get(video_id) or {}
        meta = result.get("meta") or {}
        update: dict = {
            "video_id": video_id,
            "channel_id": channel.id,
            "channel_name": meta.get("channel_name") or row.get("channel_name") or channel.name,
            "title": meta.get("title") or row.get("title") or "",
            "url": row.get("url") or YOUTUBE_WATCH_URL.format(video_id=video_id),
            "updated_at": fetched_at,
        }
        for key in ("description", "published_at", "duration", "view_count", "tags", "was_live"):
            if meta.get(key) not in (None, ""):
                update[key] = meta[key]
        self._merge([update])
        row = self.catalog.get(video_id) or {}
        old = _is_older_than(row.get("published_at"), cutoff)
        channel_name = row.get("channel_name") or channel.name
        kind = result.get("result")
        if kind == "transcript":
            source = result.get("source") if result.get("source") in ("manual", "auto") else "auto"
            transcript_lang = result.get("language") or (channel.lang or None)
            transcript_row = build_transcript_row(
                video_id=video_id,
                channel_id=channel.id,
                channel_name=channel_name,
                title=row.get("title") or "",
                published_at=row.get("published_at"),
                duration=row.get("duration"),
                url=row.get("url"),
                description=row.get("description"),
                language=transcript_lang,
                transcript_source=source,
                fetched_at=fetched_at,
                text=result["text"],
                segments=result["segments"],
            )
            upsert_transcript(self.data_dir, transcript_row)
            self.transcript_index[video_id] = {"transcript_source": source, "language": transcript_lang}
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": channel_name,
                        "transcript_status": "ok",
                        "transcript_source": source,
                        "language": transcript_lang,
                        "fetched_at": fetched_at,
                        "transcript_reason": None,
                        "updated_at": fetched_at,
                    }
                ]
            )
            self._persist_after_transcript()
            stats["transcripts_new"] += 1
            stats[source] += 1
            stats["apify_transcripts"] += 1
            self.consecutive_failures = 0
            self.consecutive_blocks = 0
            budget = self.apify_budget
            cost = (
                f"runs this run {budget.run_runs}/{budget.max_runs}, this month {budget.month_spent}/{budget.monthly_cap}, "
                f"est ${budget.estimated_cost_usd:.4f}"
                if budget is not None
                else "no budget"
            )
            self.log(
                f"[ok:apify] {channel.name} | {video_id} | {source} | {transcript_lang} | {len(result['text'])} chars | "
                f"{len(result['segments'])} segments{' | cached' if from_cache else ''} | {cost}"
            )
            return "old" if old else "transcript"
        if kind == "no_captions":
            reason = str(result.get("reason") or "no_captions")
            stats["apify_no_captions"] += 1
            title = str(row.get("title") or "")[:70]
            self.log(
                f"[no-captions:apify] {channel.name} | {video_id} | {result.get('error_type') or reason} | {title}"
                f"{' | cached' if from_cache else ''}"
            )
            if old:
                self._merge(
                    [
                        {
                            "video_id": video_id,
                            "channel_id": channel.id,
                            "channel_name": channel_name,
                            "transcript_status": "unavailable",
                            "transcript_reason": reason,
                            "updated_at": fetched_at,
                        }
                    ]
                )
                return "old"
            if reason == "no_captions" and self.supadata is None:
                # Captions are off and Supadata is disabled/out of budget: queue the free whisper
                # route instead of spending paid credits or marking the row terminal.
                self._merge(
                    [
                        {
                            "video_id": video_id,
                            "channel_id": channel.id,
                            "channel_name": channel_name,
                            "transcript_status": "pending",
                            "transcript_reason": "no_captions",
                            "route": "whisper",
                            "updated_at": fetched_at,
                        }
                    ]
                )
                self._persist_after_transcript()
                stats["no_captions"] += 1
                self.consecutive_failures = 0
                self.consecutive_blocks = 0
                return "unavailable"
            if reason == "no_captions" and self.supadata is not None:
                # TranscriptsDisabled: AI generation (Supadata) first, then savenow API audio
                # + whisper (savenow first, free proxy pool fallback) when Supadata is capped /
                # out of budget / stopped.  When none can run right now the row stays pending: the
                # Apify result is cached (free), so a later run retries without a new Apify run.
                # route says which pass picks the row up next: 'supadata' while this month's
                # credits cover the estimate, else 'whisper'.  Rows already routed to whisper are
                # never sent to Supadata (no credits spent on them).
                routed_whisper = row.get("route") == "whisper"
                pending_route = "whisper" if routed_whisper else self._captions_off_route(row)
                pending_update = {
                    "video_id": video_id,
                    "channel_id": channel.id,
                    "channel_name": channel_name,
                    "transcript_status": "pending",
                    "transcript_reason": "no_captions",
                    "route": pending_route,
                    "updated_at": fetched_at,
                }
                if routed_whisper or self.supadata_stopped:
                    whisper_outcome = self._webdl_whisper_attempt(video_id, channel, row, stats)
                    if whisper_outcome == "transcript":
                        return "transcript"
                    self._merge([pending_update])
                    return "unavailable"
                sd_outcome, sd_detail = self._supadata_request(video_id, channel, row, stats)
                if sd_outcome == "transcript":
                    return "old" if old else "transcript"
                if sd_outcome == "credits":
                    whisper_outcome = self._webdl_whisper_attempt(video_id, channel, row, stats)
                    if whisper_outcome == "transcript":
                        return "transcript"
                    self._merge([pending_update])
                    return "unavailable"
                if sd_outcome == "error":
                    if self.supadata_stopped:
                        # 429 limit / auth: Supadata did not decide on this video; try webdl+whisper, else retry later.
                        whisper_outcome = self._webdl_whisper_attempt(video_id, channel, row, stats)
                        if whisper_outcome == "transcript":
                            return "transcript"
                        self._merge([pending_update])
                        return "unavailable"
                    return self._record_failure(f"supadata error: {sd_detail}", video_id, channel, stats, kind="supadata")
                # Supadata answered (206 / empty content): terminal, not a no_captions retry.
                terminal_reason = str(sd_detail or "transcript_unavailable")
            else:
                terminal_reason = reason
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": channel_name,
                        "transcript_status": "unavailable",
                        "transcript_reason": terminal_reason,
                        "updated_at": fetched_at,
                    }
                ]
            )
            can_whisper = self.whisper_active and self.whisper_remaining > 0 and not self.whisper_broken
            if can_whisper:
                whisper_outcome = self._webdl_whisper_attempt(video_id, channel, row, stats) if self.webdl is not None else None
                if whisper_outcome is None:
                    whisper_outcome = self._whisper_video(video_id, channel, row, stats, first_request=False)
                if whisper_outcome == "transcript":
                    return "transcript"
            stats["no_captions"] += 1
            self.consecutive_failures = 0
            self.consecutive_blocks = 0
            return "unavailable"
        # kind == "error": transient per-video error; not cached, retried on the next run.
        # Exception: members-only / channel-join videos are unplayable for this pipeline
        # forever, so they become terminal unavailable/members_only (never retried, never
        # counted as failed) instead of joining the failure streak.
        stats["apify_errors"] += 1
        message = str(result.get("message") or result.get("error_type") or "Apify item error")
        if result.get("kind") == "missing":
            # The actor returned no dataset row for this id (for example a Short or live row
            # from RSS that is not in the /videos listing). Mark it unavailable without a
            # failure streak so the remaining batches are not stopped.
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": channel_name,
                        "transcript_status": "unavailable",
                        "transcript_reason": "no_transcript_found",
                        "route": None,
                        "updated_at": fetched_at,
                    }
                ]
            )
            stats["unavailable_videos"] += 1
            self.consecutive_failures = 0
            self.consecutive_blocks = 0
            self.log(f"[missing:apify] {channel.name} | {video_id} | no dataset row")
            return "old" if old else "unavailable"
        if _is_members_only_message(message):
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": channel_name,
                        "transcript_status": "unavailable",
                        "transcript_reason": "members_only",
                        "route": None,
                        "updated_at": fetched_at,
                    }
                ]
            )
            stats["unavailable_videos"] += 1
            self.consecutive_failures = 0
            self.consecutive_blocks = 0
            self.log(f"[members-only] {channel.name} | {video_id} | terminal unavailable/members_only")
            return "old" if old else "unavailable"
        return self._record_failure(f"apify error: {message}", video_id, channel, stats, kind="apify")

    def process_apify_batch(self, items: list[tuple[str, Channel]], *, cutoff=None) -> list[tuple[str, str]]:
        """Process up to 100 (video_id, channel) pairs through Apify in one actor run.

        Uses the result cache first (never pays twice), charges the run budget only
        for successful transcripts, then falls back to Supadata for TranscriptsDisabled
        ids (when enabled) and whisper last (when enabled).  Returns [(video_id, outcome)]
        in input order; outcomes: 'transcript', 'unavailable', 'failed', 'old',
        'skipped_cached', 'credits' (budget exhausted), 'batch_error' (actor call failed,
        rows stay pending), 'disabled', 'stopped' (failure-streak stop before this batch).
        """
        outcome_map: dict[str, str] = {}
        if self.apify is None or self.apify_budget is None:
            return [(vid, "disabled") for vid, _ in items]
        if self._activate_failure_stop():
            # A failure streak from the previous batch stops before spending another call.
            return [(vid, "stopped") for vid, _ in items]
        client, budget = self.apify, self.apify_budget
        pending: list[tuple[str, Channel]] = []
        for video_id, channel in items:
            row = self.catalog.get(video_id)
            if video_id in self.transcript_index or (row and row.get("transcript_status") == "ok"):
                info = self.transcript_index.get(video_id)
                if info and row and row.get("transcript_status") != "ok":
                    # Transcript already on disk but the catalog row was not marked yet.
                    self._merge(
                        [
                            {
                                "video_id": video_id,
                                "channel_id": channel.id,
                                "channel_name": row.get("channel_name") or channel.name,
                                "transcript_status": "ok",
                                "transcript_source": info.get("transcript_source") or "auto",
                                "language": info.get("language"),
                            }
                        ]
                    )
                self.stats_for(channel.id)["skipped_cached"] += 1
                outcome_map[video_id] = "skipped_cached"
                continue
            pending.append((video_id, channel))
        if not pending:
            return [(vid, outcome_map.get(vid, "skipped_cached")) for vid, _ in items]

        reason = budget.check()
        if self.apify_stopped or reason is not None:
            if not self.apify_stopped:
                self.stop_apify_budget()
            for vid, _ in pending:
                outcome_map[vid] = "credits"
            return [(vid, outcome_map.get(vid, "credits")) for vid, _ in items]

        fresh: dict[str, dict] = {}
        missing = [vid for vid, _ in pending if vid not in self.apify_cache]
        if missing:
            room = min(len(missing), budget.run_remaining, budget.month_remaining, APIFY_BATCH_SIZE)
            to_send = missing[:room]
            deferred = missing[room:]
            if to_send:
                budget.note_batch(len(to_send))
                try:
                    fetched = apify_fetch_batch(client, to_send)
                except ApifyError as exc:
                    budget.record_error()
                    self.log(
                        f"[apify:{exc.kind}] batch of {len(to_send)} failed: {exc.message[:200]} "
                        "(0 runs charged; videos stay pending)"
                    )
                    pending_by_id = dict(pending)
                    for vid in to_send:
                        self.stats_for(pending_by_id[vid].id)["apify_errors"] += 1
                        outcome_map[vid] = "batch_error"
                    # Any failed actor call stops Apify for this run: auth/wallet problems will not
                    # get better, and timeouts/5xx/network errors would just repeat on a smaller
                    # batch. Per-video problems come back as dataset rows, not as ApifyError.
                    self._mark_apify_stopped(exc.kind, f"{exc.kind}: {exc.message}")
                    self.log(f"[apify] disabled for this run: {exc.kind} ({exc.message[:160]})")
                else:
                    for vid in to_send:
                        result = fetched.get(vid) or {"result": "error", "kind": "missing", "message": "no result"}
                        kind = result.get("result")
                        if kind == "transcript":
                            budget.record_transcript()
                            entry = {**result, "cached_at": utcnow_iso()}
                            self.apify_cache[vid] = entry
                            fresh[vid] = entry
                            self.apify_cache_dirty = True
                        elif kind == "no_captions":
                            budget.record_no_captions()
                            entry = {**result, "cached_at": utcnow_iso()}
                            self.apify_cache[vid] = entry
                            fresh[vid] = entry
                            self.apify_cache_dirty = True
                        else:
                            budget.record_error()
                            fresh[vid] = result
                    self._save_apify_cache()
            for vid in deferred:
                outcome_map[vid] = "credits"
            if deferred:
                self.stop_apify_budget()

        for video_id, channel in pending:
            if video_id in outcome_map:
                continue
            stats = self.stats_for(channel.id)
            if video_id in fresh:
                result, from_cache = fresh[video_id], False
            elif video_id in self.apify_cache:
                result, from_cache = self.apify_cache[video_id], True
            else:
                outcome_map[video_id] = "credits" if self.apify_stopped else "batch_error"
                continue
            outcome_map[video_id] = self._apply_apify_result(
                video_id,
                channel,
                result,
                stats,
                from_cache=from_cache,
                cutoff=cutoff,
            )
        # A Supadata stop (429 limit, auth, budget) only switches Supadata off for the rest of
        # this run; Apify batches keep going and captions-off rows stay pending for a later run.
        self._save_apify_cache()
        return [(vid, outcome_map.get(vid, "batch_error")) for vid, _ in items]

    # ------------------------------------------------------------------ processing
    def process_video(self, video_id: str, channel: Channel, *, cutoff=None) -> str:
        """Fetch transcript for one video.

        Returns one of: 'transcript', 'unavailable', 'old', 'cached', 'failed',
        'blocked', 'rate_limited', 'needs_metadata', 'credits', 'stopped' (failure streak
        stop reached before this video; nothing was fetched).
        """
        stats = self.stats_for(channel.id)
        row = self.catalog.get(video_id)

        if video_id in self.transcript_index or (row and row.get("transcript_status") == "ok"):
            stats["skipped_cached"] += 1
            return "cached"

        can_whisper = self.whisper_active and self.whisper_remaining > 0 and not self.whisper_broken
        terminal_no_captions = bool(
            row
            and row.get("transcript_reason") == "no_captions"
            and row.get("transcript_status") in ("unavailable", "pending")
        )
        if terminal_no_captions and not can_whisper:
            # Captions-off video already known from Apify (unavailable, or pending Supadata retry):
            # never spend a yt-dlp request on it again.
            stats["skipped_cached"] += 1
            return "cached"

        if self._activate_failure_stop():
            return "stopped"

        if self.source == "tubealfred":
            return self._process_tubealfred_only(video_id, channel, row, stats, cutoff=cutoff)
        if self.source == "supadata":
            return self._process_supadata_only(video_id, channel, row, stats, cutoff=cutoff)

        whisper_only = self.source == "whisper" or bool(
            row
            and row.get("transcript_status") in ("unavailable", "pending")
            and row.get("transcript_reason") == "no_captions"
            and can_whisper
            and self.webdl is not None
        ) or bool(row and row.get("transcript_status") == "unavailable" and can_whisper)

        meta: dict | None = None
        if not whisper_only:
            self.client.sleep_between_videos()
            try:
                meta = self.client.fetch_metadata(video_id)
            except YtdlpError as exc:
                fallback = self._fallback_after_ytdlp_error(exc, video_id, channel, row, stats, cutoff=cutoff)
                if fallback is not None:
                    return fallback
                return self._handle_error(exc, video_id, channel, stats, stage="metadata")
            except Exception as exc:  # noqa: BLE001
                return self._record_failure(f"metadata error: {exc}", video_id, channel, stats, kind="metadata")
            self.consecutive_blocks = 0
            self.consecutive_failures = 0

            published = meta.get("published_at")
            if _is_older_than(published, cutoff):
                return "old"

            self._merge([_meta_to_catalog_update(meta, channel, mark_pending_if_new=row is None)])
            row = self.catalog.get(video_id) or {}

        row = row or {}
        track = None
        if not whisper_only and meta is not None:
            track = select_track_from_metadata(meta, channel.lang)

        if track is not None:
            self.client.sleep_short()
            workdir = tempfile.mkdtemp(prefix="yt-sub-")
            try:
                vtt_path = self.client.download_subtitle(video_id, track["key"], bool(track["auto"]), workdir)
                vtt_text = Path(vtt_path).read_text(encoding="utf-8", errors="replace")
                plain, segments = clean_vtt(vtt_text)
            except YtdlpError as exc:
                fallback = self._fallback_after_ytdlp_error(exc, video_id, channel, row, stats, cutoff=cutoff)
                if fallback is not None:
                    return fallback
                return self._handle_error(exc, video_id, channel, stats, stage="subtitle")
            except Exception as exc:  # noqa: BLE001
                return self._record_failure(f"subtitle processing error: {exc}", video_id, channel, stats, kind="subtitle")
            finally:
                shutil.rmtree(workdir, ignore_errors=True)

            if plain and segments:
                fetched_at = utcnow_iso()
                source = "auto" if track["auto"] else "manual"
                transcript_row = build_transcript_row(
                    video_id=video_id,
                    channel_id=channel.id,
                    channel_name=row.get("channel_name") or channel.name,
                    title=row.get("title") or "",
                    published_at=row.get("published_at"),
                    duration=row.get("duration"),
                    url=row.get("url"),
                    description=row.get("description"),
                    language=track["language"],
                    transcript_source=source,
                    fetched_at=fetched_at,
                    text=plain,
                    segments=segments,
                )
                upsert_transcript(self.data_dir, transcript_row)
                self.transcript_index[video_id] = {
                    "transcript_source": source,
                    "language": track["language"],
                }
                self._merge(
                    [
                        {
                            "video_id": video_id,
                            "channel_id": channel.id,
                            "transcript_status": "ok",
                            "transcript_source": source,
                            "transcript_error": None,
                            "language": track["language"],
                            "fetched_at": fetched_at,
                            "updated_at": fetched_at,
                        }
                    ]
                )
                self._persist_after_transcript()
                stats["transcripts_new"] += 1
                stats[source] += 1
                self.consecutive_failures = 0
                self.log(
                    f"[ok] {channel.name} | {video_id} | {source} | {track['language']} | "
                    f"{len(plain)} chars | {len(segments)} segments"
                )
                return "transcript"
            # Empty captions: no yt-dlp transcript; try the fallbacks below.

        # auto mode: yt-dlp gave no transcript -> TubeAlfred (if enabled), then whisper, then no-captions.
        if self.source == "auto" and self.tubealfred is not None and not terminal_no_captions:
            ta_outcome, _ta_detail = self._tubealfred_request(video_id, channel, row, stats)
            if ta_outcome in ("transcript", "unavailable"):
                return ta_outcome

        can_whisper = self.whisper_active and self.whisper_remaining > 0 and not self.whisper_broken
        if can_whisper:
            outcome = self._whisper_video(video_id, channel, row, stats, first_request=whisper_only)
            if outcome is not None:
                return outcome

        fetched_at = utcnow_iso()
        keep_no_captions = terminal_no_captions or (
            self.source == "whisper"
            and (
                row.get("transcript_reason") in ("no_captions", "captions_blocked")
                or row.get("route") == "whisper"
            )
        )
        if keep_no_captions:
            # Audio download or whisper gave no transcript this time (for example the free
            # proxy pool found no working proxy).  Keep the captions-off or blocked row
            # queued so a later run retries it; do not turn it into a terminal unavailable row.
            if row.get("transcript_reason") == "no_captions":
                kept_status = row.get("transcript_status") if row.get("transcript_status") in ("pending", "unavailable") else "unavailable"
            else:
                kept_status = row.get("transcript_status") if row.get("transcript_status") in ("pending", "failed") else "pending"
            update = {
                "video_id": video_id,
                "channel_id": channel.id,
                "channel_name": row.get("channel_name") or channel.name,
                "transcript_status": kept_status,
                "transcript_reason": row.get("transcript_reason") or "no_captions",
                "route": "whisper" if self.source == "whisper" or row.get("route") == "whisper" else row.get("route"),
                "updated_at": fetched_at,
            }
        else:
            update = {
                "video_id": video_id,
                "channel_id": channel.id,
                "channel_name": row.get("channel_name") or channel.name,
                "transcript_status": "unavailable",
                "updated_at": fetched_at,
            }
        self._merge([update])
        stats["no_captions"] += 1
        title = str(row.get("title") or "")[:70]
        self.log(f"[no-captions] {channel.name} | {video_id} | {title}")
        return "unavailable"

    def disable_whisper(self, reason: str) -> None:
        if self.whisper_active:
            self.whisper_active = False
            self.whisper_error = reason
            self.log(f"[whisper] disabled for this run: {reason}")

    def _mark_webdl_stopped(self, kind: str, reason: str) -> None:
        self.webdl_stopped = True
        if not self.webdl_stop_kind:
            self.webdl_stop_kind = kind
        if self.webdl_budget is not None and not self.webdl_budget.stop_reason:
            self.webdl_budget.stop_reason = reason

    def _webdl_whisper_attempt(self, video_id: str, channel: Channel, row: dict, stats: dict) -> str | None:
        """Try the savenow-first audio + whisper path; None when webdl is off, stopped or not ready."""
        if self.webdl is None or self.webdl_budget is None or self.webdl_stopped:
            return None
        if not (self.whisper_active and self.whisper_remaining > 0 and not self.whisper_broken):
            return None
        return self._whisper_video(video_id, channel, row, stats, first_request=False)

    def _whisper_part_path(self, video_id: str) -> Path:
        return self.data_dir / WHISPER_PARTS_DIRNAME / f"{video_id}.json"

    def _load_whisper_part(self, video_id: str) -> dict:
        path = self._whisper_part_path(video_id)
        if not path.is_file():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _save_whisper_part(self, video_id: str, payload: dict) -> Path:
        path = self._whisper_part_path(video_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(path, payload, indent=None)
        return path

    def _clear_whisper_part(self, video_id: str) -> None:
        try:
            self._whisper_part_path(video_id).unlink(missing_ok=True)
        except OSError:
            pass

    def _whisper_failure(
        self,
        video_id: str,
        channel: Channel,
        row: dict,
        stats: dict,
        *,
        reason: str,
        message: str,
    ) -> str:
        """Record one audio/whisper failure; a permanent reason is marked after 3 attempts."""
        limit = WHISPER_PERMANENT_FAILURE_LIMIT
        self.whisper_last_failure_reason = reason
        self.whisper_failure_reasons[reason] = int(self.whisper_failure_reasons.get(reason) or 0) + 1
        countable = reason in PERMANENT_AUDIO_FAILURE_REASONS or reason == "audio_unavailable"
        prior = int(row.get("audio_failure_count") or 0)
        if row.get("audio_failure_reason") != reason:
            prior = 0
        count = prior + 1 if countable else prior
        stamp = utcnow_iso()
        detail = str(message or reason).strip()
        error_text = (
            f"{reason} ({count}/{limit}): {detail}" if countable else f"{reason}: {detail}"
        )[:400]
        if countable and count >= limit:
            if self.keep_failed_in_queue:
                # Sharded drain: the queue count must move only by real transcripts
                # written.  Keep the row on route whisper with its failure detail so
                # it stays counted in the queue and can be retried later.
                self._merge(
                    [
                        {
                            "video_id": video_id,
                            "channel_id": channel.id,
                            "channel_name": row.get("channel_name") or channel.name,
                            "transcript_status": "failed",
                            "transcript_reason": row.get("transcript_reason") or "no_captions",
                            "transcript_error": error_text,
                            "route": "whisper",
                            "audio_failure_count": count,
                            "audio_failure_reason": reason,
                            "updated_at": stamp,
                        }
                    ]
                )
                self._persist_after_transcript()
                stats["failed"] = int(stats.get("failed") or 0) + 1
                self.log(
                    f"[failed] {channel.name} | {video_id} | {reason} after {count}/{limit} (kept in queue) | {detail[:160]}"
                )
                return "failed"
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": row.get("channel_name") or channel.name,
                        "transcript_status": "unavailable",
                        "transcript_reason": reason,
                        "transcript_error": error_text,
                        "route": None,
                        "audio_failure_count": count,
                        "audio_failure_reason": reason,
                        "updated_at": stamp,
                    }
                ]
            )
            self._persist_after_transcript()
            self._clear_whisper_part(video_id)
            stats["unavailable_videos"] = int(stats.get("unavailable_videos") or 0) + 1
            self.consecutive_failures = 0
            self.consecutive_blocks = 0
            self.log(
                f"[unavailable] {channel.name} | {video_id} | {reason} after {count}/{limit} | {detail[:160]}"
            )
            return "unavailable"
        kept_status = row.get("transcript_status")
        if kept_status not in ("pending", "failed"):
            kept_status = "pending"
        update = {
            "video_id": video_id,
            "channel_id": channel.id,
            "channel_name": row.get("channel_name") or channel.name,
            "transcript_status": kept_status,
            "transcript_reason": row.get("transcript_reason") or "no_captions",
            "transcript_error": error_text,
            "route": "whisper" if self.source == "whisper" or row.get("route") == "whisper" else row.get("route"),
            "updated_at": stamp,
        }
        if countable:
            update["audio_failure_count"] = count
            update["audio_failure_reason"] = reason
        self._merge([update])
        self._persist_after_transcript()
        stats["failed"] = int(stats.get("failed") or 0) + 1
        self.log(
            f"[audio-failure] {channel.name} | {video_id} | {reason} ({count}/{limit}) | {detail[:160]}"
            if countable
            else f"[audio-failure] {channel.name} | {video_id} | {reason} | {detail[:160]}"
        )
        return "unavailable"

    def _whisper_video(
        self,
        video_id: str,
        channel: Channel,
        row: dict,
        stats: dict,
        *,
        first_request: bool,
        chunk_limit: float | None = None,
    ) -> str | None:
        if chunk_limit is None:
            chunk_limit = self.whisper_chunk_limit
        if first_request:
            self.client.sleep_between_videos()
        else:
            self.client.sleep_short()
        audio_cache_root = self.data_dir / "audio_cache"
        workdir = audio_cache_root / video_id
        workdir.mkdir(parents=True, exist_ok=True)
        existing_audio = sorted(
            p
            for p in workdir.glob(f"{video_id}*")
            if p.is_file()
            and p.suffix.lower() in (".m4a", ".webm", ".mp3", ".opus", ".ogg", ".aac", ".mp4", ".mkv")
            and p.stat().st_size > 0
        )
        used_webdl = False
        used_proxy = False
        used_mihomo = False
        used_cache = False
        keep_audio = False
        duration_seconds = row.get("duration")
        video_clipped = False
        target_end: float | None = None
        try:
            if duration_seconds is not None and float(duration_seconds) > 0:
                raw_duration = float(duration_seconds)
                video_clipped = raw_duration > WHISPER_LONG_VIDEO_SECONDS
                target_end = float(WHISPER_MAX_CLIP_SECONDS) if video_clipped else raw_duration
        except (TypeError, ValueError):
            target_end = None
        result: dict | None = None
        chunk_seconds = 0.0
        complete = False
        route_label = "direct"
        start = 0.0
        acc_segments: list[dict] = []
        acc_text = ""
        acc_language: str | None = None
        acc_route: str | None = None
        try:
            audio_path = existing_audio[0] if existing_audio else None
            used_cache = audio_path is not None
            # Audio sources in order: the savenow API first when enabled, then the free proxy
            # pool as the fallback when savenow fails or is off.
            if audio_path is None and self.webdl is not None:
                budget = self.webdl_budget
                if budget is None:  # pragma: no cover - guarded by Fetcher.__init__
                    shutil.rmtree(workdir, ignore_errors=True)
                    return None
                reason = budget.check()
                if self.webdl_stopped or reason is not None:
                    why = self.webdl_stop_kind or reason or "stopped"
                    text = (
                        f"webdl request budget reached ({why}): spent {budget.run_requests}/{budget.max_requests} requests this run, "
                        f"{budget.month_spent}/{budget.monthly_cap} this month"
                    )
                    self._mark_webdl_stopped(self.webdl_stop_kind or "credits", text)
                    self.stopped = True
                    self.stop_kind = "webdl_requests"
                    self.stop_reason = self.stop_reason or text
                    self.log(f"[webdl] stopped for this run: {text}")
                else:
                    fetch_started = time.monotonic()
                    try:
                        audio_path = self.webdl.fetch_audio_file(video_id, workdir)
                    except WebdlError as exc:
                        budget.record_call(video_id, "mp3", row.get("title") or "", False, error=exc.message)
                        stats["webdl_errors"] += 1
                        self.log(f"[webdl:{exc.kind}] {video_id}: {exc.message[:200]}")
                        if exc.kind in WEBDL_STOP_KINDS:
                            self._mark_webdl_stopped(exc.kind, f"{exc.kind}: {exc.message[:160]}")
                            self.stopped = True
                            self.stop_kind = "webdl_requests"
                            self.stop_reason = f"webdl stopped ({exc.kind}): {exc.message[:160]}"
                            self.log(f"[webdl] stopped for this run: {exc.kind} ({exc.message[:160]})")
                    else:
                        title = str((getattr(self.webdl, "last_result", None) or {}).get("title") or row.get("title") or "")
                        budget.record_call(video_id, "mp3", title, True)
                        used_webdl = True
                    finally:
                        self.whisper_download_seconds += max(0.0, time.monotonic() - fetch_started)
            if audio_path is None and self.proxy_pool is not None and not self.proxy_pool.exhausted:
                proxy_started = time.monotonic()
                audio_path = self.proxy_pool.download_audio(
                    video_id,
                    workdir,
                    expected_duration=row.get("duration"),
                    deadline=getattr(self, "whisper_download_deadline", None),
                )
                self.whisper_download_seconds += max(0.0, time.monotonic() - proxy_started)
                if audio_path is not None:
                    used_proxy = True
                    used_mihomo = bool(getattr(self.proxy_pool, "last_used_preferred", False))
                    # Keep the verified audio at the top of the cache workdir so a
                    # later run can reuse it after an interrupted transcription.
                    src = Path(audio_path)
                    if src.parent != workdir:
                        target = workdir / src.name
                        try:
                            shutil.move(str(src), str(target))
                            shutil.rmtree(src.parent, ignore_errors=True)
                            audio_path = target
                        except OSError:
                            pass
                else:
                    last_proxy_error = str(getattr(self.proxy_pool, "last_error", "") or "").strip()
                    last_proxy_kind = str(getattr(self.proxy_pool, "last_error_kind", "") or "").strip()
                    proxy_attempts = int(getattr(self.proxy_pool, "attempts_per_proxy", 1) or 1)
                    if last_proxy_kind in PERMANENT_AUDIO_FAILURE_REASONS:
                        return self._whisper_failure(
                            video_id,
                            channel,
                            row,
                            stats,
                            reason=last_proxy_kind,
                            message=last_proxy_error or last_proxy_kind,
                        )
                    proxy_attempts_total = max(1, int(getattr(self.proxy_pool, "max_tries", 1) or 1))
                    wall_guard_stopped = bool(getattr(self.proxy_pool, "wall_guard_stopped", False))
                    last_attempts = int(getattr(self.proxy_pool, "last_attempts", 0) or 0)
                    no_fresh_left = False
                    fresh_fn = getattr(self.proxy_pool, "fresh_proxies", None)
                    if callable(fresh_fn):
                        try:
                            no_fresh_left = last_attempts > 0 and not fresh_fn()
                        except Exception:  # noqa: BLE001
                            no_fresh_left = False
                    if (
                        self.source == "whisper"
                        and not wall_guard_stopped
                        and last_attempts > 0
                        and (last_attempts >= proxy_attempts_total or no_fresh_left)
                    ):
                        error_text = (
                            f"no audio after {self.proxy_pool.last_attempts} proxies "
                            f"x {proxy_attempts} tries each"
                            + (f": {last_proxy_error}" if last_proxy_error else "")
                        )
                        return self._whisper_failure(
                            video_id,
                            channel,
                            row,
                            stats,
                            reason="audio_unavailable",
                            message=error_text,
                        )
            if audio_path is None and self.proxy_pool is None and self.webdl is None:
                direct_started = time.monotonic()
                audio_path = self.client.download_audio(video_id, workdir)
                self.whisper_download_seconds += max(0.0, time.monotonic() - direct_started)
            if audio_path is None:
                return None
            keep_audio = True
            route_label = (
                "cache" if used_cache else "mihomo" if used_mihomo else "proxy" if used_proxy else "webdl" if used_webdl else "direct"
            )
            self.whisper_audio_routes.add(route_label)
            if target_end is None:
                probed = media_duration_seconds(audio_path)
                if probed is not None and probed > 0:
                    video_clipped = probed > WHISPER_LONG_VIDEO_SECONDS
                    target_end = float(WHISPER_MAX_CLIP_SECONDS) if video_clipped else float(probed)
            part = self._load_whisper_part(video_id)
            if part:
                start = max(0.0, float(part.get("next_start_seconds") or 0.0))
                acc_segments = list(part.get("segments") or [])
                acc_text = str(part.get("text") or "")
                acc_language = str(part.get("language") or "") or None
                acc_route = str(part.get("audio_route") or "") or None
            remaining_target = (target_end - start) if target_end is not None else None
            if target_end is not None and remaining_target is not None and remaining_target <= 0.5 and acc_segments:
                result = {
                    "text": "",
                    "segments": [],
                    "language": acc_language,
                    "partial": False,
                    "chunk_seconds": 0.0,
                    "transcribed_seconds": start,
                }
                chunk_seconds = 0.0
                complete = True
            else:
                call_limit: float | None = None
                chunk_partial = False
                if (
                    chunk_limit is not None
                    and float(chunk_limit) > 0
                    and (remaining_target is None or float(chunk_limit) < remaining_target - 0.5)
                ):
                    call_limit = float(chunk_limit)
                    chunk_partial = True
                elif target_end is not None and (start > 0 or video_clipped):
                    call_limit = remaining_target
                transcribe_kwargs: dict = {
                    "model_name": self.whisper_model,
                    "compute_type": self.whisper_compute_type,
                    "language_hint": channel.lang or None,
                    "channel_lang": channel.lang or None,
                    "max_seconds": call_limit,
                    "log": self.log,
                }
                if start > 0:
                    transcribe_kwargs["start_seconds"] = start
                transcribe_started = time.monotonic()
                try:
                    result = transcribe_audio(audio_path, workdir, **transcribe_kwargs)
                finally:
                    self.whisper_transcribe_seconds += max(0.0, time.monotonic() - transcribe_started)
                raw_chunk = result.get("chunk_seconds")
                if raw_chunk is not None:
                    chunk_seconds = max(0.0, float(raw_chunk))
                else:
                    end_abs = result.get("transcribed_seconds")
                    if end_abs is not None:
                        chunk_seconds = max(0.0, float(end_abs) - start)
                    elif call_limit is not None:
                        chunk_seconds = float(call_limit)
                    elif target_end is not None:
                        chunk_seconds = max(0.0, target_end - start)
                end_pos = start + chunk_seconds
                if chunk_seconds <= 0 and call_limit is not None:
                    chunk_seconds = float(call_limit)
                    end_pos = start + chunk_seconds
                if target_end is not None:
                    complete = end_pos >= target_end - max(1.0, 0.005 * target_end)
                elif chunk_partial and call_limit is not None:
                    complete = chunk_seconds < float(call_limit) - 1.0
                else:
                    complete = True
        except YtdlpError as exc:
            return self._handle_error(exc, video_id, channel, stats, stage="audio")
        except WhisperError as exc:
            self.whisper_broken = True
            self.whisper_error = str(exc)
            self.log(f"[whisper] disabled for this run: {exc}")
            if self.source == "whisper":
                return self._whisper_failure(
                    video_id, channel, row, stats, reason="whisper_error", message=str(exc)
                )
            return self._record_failure(str(exc), video_id, channel, stats, kind="whisper")
        except Exception as exc:  # noqa: BLE001
            if self.source == "whisper":
                return self._whisper_failure(
                    video_id, channel, row, stats, reason="whisper_error", message=f"whisper error: {exc}"
                )
            return self._record_failure(f"whisper error: {exc}", video_id, channel, stats, kind="whisper")
        finally:
            if not keep_audio:
                shutil.rmtree(workdir, ignore_errors=True)

        assert result is not None
        if chunk_seconds > 0:
            self.whisper_audio_seconds += float(chunk_seconds)
        new_segments = list(result.get("segments") or [])
        new_text = str(result.get("text") or "").strip()
        merged_segments = acc_segments + new_segments
        merged_text = " ".join(part for part in (acc_text.strip(), new_text) if part).strip()
        language = str(result.get("language") or acc_language or channel.lang or "").strip() or None
        end_pos = start + chunk_seconds
        route_used = acc_route or route_label
        if not complete:
            part_payload = {
                "video_id": video_id,
                "next_start_seconds": round(end_pos, 3),
                "target_end_seconds": round(target_end, 3) if target_end is not None else None,
                "segments": merged_segments,
                "text": merged_text,
                "language": language,
                "audio_route": route_used,
                "updated_at": utcnow_iso(),
            }
            self._save_whisper_part(video_id, part_payload)
            kept_status = row.get("transcript_status")
            if kept_status not in ("pending", "failed"):
                kept_status = "pending"
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": row.get("channel_name") or channel.name,
                        "transcript_status": kept_status,
                        "transcript_reason": row.get("transcript_reason") or "no_captions",
                        "transcript_error": None,
                        "route": "whisper" if self.source == "whisper" or row.get("route") == "whisper" else row.get("route"),
                        "audio_failure_count": 0,
                        "audio_failure_reason": None,
                        "updated_at": utcnow_iso(),
                    }
                ]
            )
            self._persist_after_transcript()
            self.whisper_chunks_run += 1
            self.consecutive_failures = 0
            target_text = f"/{int(target_end)}s" if target_end is not None else ""
            self.log(
                f"[chunk] {channel.name} | {video_id} | {route_used} | "
                f"{int(end_pos)}s{target_text} | {len(merged_text)} chars so far"
            )
            return "partial"

        if not merged_text or not merged_segments:
            # Whisper ran on real audio and found no speech (for example a silent
            # chart-only example video).  Mark the row terminal so it leaves the
            # whisper queue instead of being retried at the head on every batch.
            fetched_at = utcnow_iso()
            if self.keep_failed_in_queue:
                self.whisper_failure_reasons["no_speech"] = int(self.whisper_failure_reasons.get("no_speech") or 0) + 1
                self.whisper_last_failure_reason = "no_speech"
                self._merge(
                    [
                        {
                            "video_id": video_id,
                            "channel_id": channel.id,
                            "channel_name": row.get("channel_name") or channel.name,
                            "transcript_status": "failed",
                            "transcript_reason": row.get("transcript_reason") or "no_captions",
                            "transcript_error": f"whisper found no speech in audio ({route_used})",
                            "route": "whisper",
                            "audio_failure_count": 0,
                            "audio_failure_reason": None,
                            "updated_at": fetched_at,
                        }
                    ]
                )
                self._persist_after_transcript()
                self._clear_whisper_part(video_id)
                shutil.rmtree(workdir, ignore_errors=True)
                stats["failed"] = int(stats.get("failed") or 0) + 1
                self.consecutive_failures = 0
                self.consecutive_blocks = 0
                self.log(
                    f"[no-speech] {channel.name} | {video_id} | whisper found no speech "
                    f"({route_used}, {int(end_pos)}s) (kept in queue)"
                )
                return "failed"
            self._merge(
                [
                    {
                        "video_id": video_id,
                        "channel_id": channel.id,
                        "channel_name": row.get("channel_name") or channel.name,
                        "transcript_status": "unavailable",
                        "transcript_reason": "no_speech",
                        "transcript_error": f"whisper found no speech in audio ({route_used})",
                        "route": None,
                        "audio_failure_count": 0,
                        "audio_failure_reason": None,
                        "updated_at": fetched_at,
                    }
                ]
            )
            self._persist_after_transcript()
            self._clear_whisper_part(video_id)
            shutil.rmtree(workdir, ignore_errors=True)
            stats["unavailable_videos"] = int(stats.get("unavailable_videos") or 0) + 1
            self.consecutive_failures = 0
            self.consecutive_blocks = 0
            self.log(
                f"[no-speech] {channel.name} | {video_id} | whisper found no speech "
                f"({route_used}, {int(end_pos)}s)"
            )
            return "unavailable"

        fetched_at = utcnow_iso()
        partial = bool(video_clipped)
        transcribed_seconds = round(end_pos, 3) if end_pos > 0 else (round(target_end, 3) if target_end is not None else None)
        reason = "generated_from_audio" if (used_webdl or used_proxy or used_cache or acc_route) else None
        transcript_row = build_transcript_row(
            video_id=video_id,
            channel_id=channel.id,
            channel_name=row.get("channel_name") or channel.name,
            title=row.get("title") or "",
            published_at=row.get("published_at"),
            duration=row.get("duration"),
            url=row.get("url"),
            description=row.get("description"),
            language=language,
            transcript_source="whisper",
            transcript_reason=reason,
            fetched_at=fetched_at,
            text=merged_text,
            segments=merged_segments,
            partial=partial,
            transcribed_seconds=transcribed_seconds,
        )
        upsert_transcript(self.data_dir, transcript_row)
        self.transcript_index[video_id] = {"transcript_source": "whisper", "language": language}
        self._merge(
            [
                {
                    "video_id": video_id,
                    "channel_id": channel.id,
                    "transcript_status": "ok",
                    "transcript_source": "whisper",
                    "transcript_reason": reason,
                    "transcript_error": None,
                    "language": language,
                    "fetched_at": fetched_at,
                    "audio_failure_count": 0,
                    "audio_failure_reason": None,
                    "updated_at": fetched_at,
                }
            ]
        )
        self._persist_after_transcript()
        self._clear_whisper_part(video_id)
        shutil.rmtree(workdir, ignore_errors=True)
        self.whisper_remaining -= 1
        self.whisper_used += 1
        self.whisper_chars_run += len(merged_text)
        stats["transcripts_new"] += 1
        stats["whisper"] += 1
        if used_webdl:
            stats["webdl_transcripts"] += 1
            if self.webdl_budget is not None:
                self.webdl_budget.record_transcript()
        if used_proxy:
            if used_mihomo:
                stats["mihomo_transcripts"] += 1
            else:
                stats["proxy_transcripts"] += 1
        if used_cache:
            stats["cache_transcripts"] += 1
        if partial:
            self.whisper_partial += 1
        self.consecutive_failures = 0
        source_tag = (
            "whisper:cache" if used_cache else "whisper:mihomo" if used_mihomo else "whisper:proxy" if used_proxy else "whisper:webdl" if used_webdl else "whisper"
        )
        self.log(
            f"[ok] {channel.name} | {video_id} | {source_tag} | {language} | {len(merged_text)} chars"
            + (f" | partial {int(transcribed_seconds or 0)}s" if partial and transcribed_seconds is not None else f" | full {int(transcribed_seconds or 0)}s" if transcribed_seconds is not None else "")
            + (
                f" | webdl {self.webdl_budget.run_requests}/{self.webdl_budget.max_requests} this run, "
                f"{self.webdl_budget.month_spent}/{self.webdl_budget.monthly_cap} this month"
                if used_webdl and self.webdl_budget is not None
                else ""
            )
        )
        return "transcript"

# --------------------------------------------------------------------------- summary


def _base_summary(command: str, started_at: str, params: dict, stats: dict[str, dict], notes: list[str]) -> dict:
    total_keys = (
        "transcripts_new", "free_caption_transcripts", "manual", "auto", "whisper", "apify_transcripts", "apify_no_captions", "apify_errors",
        "supadata_transcripts", "supadata_no_captions", "supadata_errors", "webdl_transcripts", "webdl_errors",
        "proxy_transcripts",
        "mihomo_transcripts",
        "cache_transcripts",
        "tubealfred_transcripts", "tubealfred_no_captions", "tubealfred_errors", "no_captions", "unavailable_videos", "failed",
        "blocked_errors", "rate_limited_errors", "attempts", "rss_new",
    )
    totals = {key: sum(int(s.get(key) or 0) for s in stats.values()) for key in total_keys}
    totals["remaining_backlog"] = sum(int(s.get("remaining_backlog") or 0) for s in stats.values())
    return {
        "command": command,
        "started_at": started_at,
        "finished_at": utcnow_iso(),
        "params": params,
        "totals": totals,
        "blocked": False,
        "rate_limited": False,
        "stop_kind": "",
        "stop_reason": "",
        "channels": stats,
        "notes": notes,
    }


def format_summary(summary: dict, channel_names: dict[str, str] | None = None) -> str:
    names = channel_names or {}
    t = summary.get("totals", {})
    lines = ["", "=" * 72, f"YouTube {summary.get('command')} summary ({summary.get('finished_at')})"]
    params = summary.get("params") or {}
    if params:
        lines.append("params: " + json.dumps(params, ensure_ascii=False))
    lines.append(
        "transcripts new: {tn} (manual {m}, auto {a}, whisper {w}) | videos attempted: {at}".format(
            tn=t.get("transcripts_new", 0),
            m=t.get("manual", 0),
            a=t.get("auto", 0),
            w=t.get("whisper", 0),
            at=t.get("attempts", 0),
        )
    )
    lines.append(
        "no captions: {nc} | unavailable videos: {uv} | failed: {f} | blocked errors: {b} | rate-limited errors: {r}".format(
            nc=t.get("no_captions", 0),
            uv=t.get("unavailable_videos", 0),
            f=t.get("failed", 0),
            b=t.get("blocked_errors", 0),
            r=t.get("rate_limited_errors", 0),
        )
    )
    wb = summary.get("whisper_batch")
    if isinstance(wb, dict):
        lines.append(
            "whisper batch: status {st} | videos {v} | audio {a:.1f} min | wall {w:.1f} min | realtime {rt}x | "
            "chars {ch} | partial {p} | route {route} | remaining {rem} ({rem_eff:.1f} effective audio min, {rem_raw:.1f} raw min){reason}".format(
                st=wb.get("status") or summary.get("status") or "ok",
                v=wb.get("videos_done", 0),
                a=float(wb.get("audio_minutes") or 0.0),
                w=float(wb.get("wall_minutes") or 0.0),
                rt=(f"{wb.get('realtime_factor'):.2f}" if wb.get("realtime_factor") is not None else "n/a"),
                ch=wb.get("chars_written", 0),
                p=wb.get("partial_transcripts", 0),
                route=wb.get("route_used") or "none",
                rem=wb.get("remaining", 0),
                rem_eff=float(wb.get("remaining_effective_minutes") or 0.0),
                rem_raw=float(wb.get("remaining_raw_minutes") or 0.0),
                reason=(f" | reason: {wb.get('skip_reason')}" if wb.get("skip_reason") else ""),
            )
        )
    ta = summary.get("tubealfred")
    if isinstance(ta, dict):
        if ta.get("enabled"):
            lines.append(
                "TubeAlfred credits: this run {run}/{mx} | this month {month}/{cap} (remaining {rem}) | "
                "transcripts {tr} | no captions {nc} | errors {err} | requests {req} | state: {state}".format(
                    run=ta.get("credits_spent", 0),
                    mx=ta.get("max_credits", 0),
                    month=ta.get("credits_spent_this_month", 0),
                    cap=ta.get("monthly_cap", 0),
                    rem=ta.get("monthly_remaining", 0),
                    tr=ta.get("transcripts", 0),
                    nc=ta.get("no_captions", 0),
                    err=ta.get("errors", 0),
                    req=ta.get("requests", 0),
                    state=("stopped: " + str(ta.get("stop_reason"))) if ta.get("stop_reason") else "ok",
                )
            )
        else:
            lines.append(f"TubeAlfred: off ({ta.get('disabled_reason') or 'not enabled'})")
    apify = summary.get("apify")
    if isinstance(apify, dict):
        if apify.get("enabled"):
            lines.append(
                "Apify runs: this run {run}/{mx} | this month {month}/{cap} (remaining {rem}) | batch calls {bc} | "
                "transcripts {tr} | no captions {nc} | errors {err} | requests {req} | est. cost ${cost:.4f} | state: {state}".format(
                    run=apify.get("runs_spent", 0),
                    mx=apify.get("max_runs", 0),
                    month=apify.get("runs_spent_this_month", 0),
                    cap=apify.get("monthly_cap", 0),
                    rem=apify.get("monthly_remaining", 0),
                    bc=apify.get("batch_calls", 0),
                    tr=apify.get("transcripts", 0),
                    nc=apify.get("no_captions", 0),
                    err=apify.get("errors", 0),
                    req=apify.get("requests", 0),
                    cost=float(apify.get("estimated_cost_usd") or 0.0),
                    state=("stopped: " + str(apify.get("stop_reason"))) if apify.get("stop_reason") else "ok",
                )
            )
        else:
            lines.append(f"Apify: off ({apify.get('disabled_reason') or 'not enabled'})")
    supadata = summary.get("supadata")
    if isinstance(supadata, dict):
        if supadata.get("enabled"):
            lines.append(
                "Supadata credits: this run {run}/{mx} | this month {month}/{cap} (remaining {rem}) | "
                "transcripts {tr} | no captions {nc} | errors {err} | requests {req} | state: {state}".format(
                    run=supadata.get("credits_spent", 0),
                    mx=supadata.get("max_credits", 0),
                    month=supadata.get("credits_spent_this_month", 0),
                    cap=supadata.get("monthly_cap", 0),
                    rem=supadata.get("monthly_remaining", 0),
                    tr=supadata.get("transcripts", 0),
                    nc=supadata.get("no_captions", 0),
                    err=supadata.get("errors", 0),
                    req=supadata.get("requests", 0),
                    state=("stopped: " + str(supadata.get("stop_reason"))) if supadata.get("stop_reason") else "ok",
                )
            )
        else:
            lines.append(f"Supadata: off ({supadata.get('disabled_reason') or 'not enabled'})")
    proxy = summary.get("proxy")
    if isinstance(proxy, dict):
        if proxy.get("enabled"):
            lines.append(
                "proxy pool: probe limit {ps} | max tries {mt} | entries {pe}/{me} | tested {ts} | worked {wk} | "
                "fresh usable {ok} | tried {tr} | downloads {dl} | failures {fl} | state: {state}".format(
                    ps=proxy.get("pool_size", 0),
                    mt=proxy.get("max_tries", 0),
                    pe=proxy.get("pool_entries", 0),
                    me=proxy.get("max_entries", PROXY_POOL_MAX_ENTRIES),
                    ts=proxy.get("tested", 0),
                    wk=proxy.get("worked", 0),
                    ok=proxy.get("probed_working", 0),
                    tr=proxy.get("tried", 0),
                    dl=proxy.get("downloads", 0),
                    fl=proxy.get("failures", 0),
                    state="exhausted" if proxy.get("exhausted") else "ok",
                )
            )
        else:
            lines.append(f"proxy pool: off ({proxy.get('disabled_reason') or 'not enabled'})")
    webdl = summary.get("webdl")
    if isinstance(webdl, dict):
        if webdl.get("enabled"):
            lines.append(
                "webdl requests: this run {run}/{mx} | this month {month}/{cap} (remaining {rem}) | "
                "successes {ok} | errors {err} | whisper transcripts {tr} | state: {state}".format(
                    run=webdl.get("requests", 0),
                    mx=webdl.get("max_requests", 0),
                    month=webdl.get("requests_this_month", 0),
                    cap=webdl.get("monthly_cap", 0),
                    rem=webdl.get("monthly_remaining", 0),
                    ok=webdl.get("successes", 0),
                    err=webdl.get("errors", 0),
                    tr=webdl.get("transcripts", 0),
                    state=("stopped: " + str(webdl.get("stop_reason"))) if webdl.get("stop_reason") else "ok",
                )
            )
        else:
            lines.append(f"webdl: off ({webdl.get('disabled_reason') or 'not enabled'})")
    if summary.get("blocked") or summary.get("rate_limited") or summary.get("stop_reason"):
        lines.append(f"STATUS: STOPPED ({summary.get('stop_kind') or 'error'}) - {summary.get('stop_reason')}")
    else:
        lines.append("STATUS: OK")
    lines.append("per channel:")
    for cid, s in (summary.get("channels") or {}).items():
        label = names.get(cid, cid)
        extra = ""
        if s.get("listing_error"):
            extra += f" | listing error: {str(s['listing_error'])[:80]}"
        if s.get("rss_error"):
            extra += f" | rss error: {str(s['rss_error'])[:80]}"
        remaining = s.get("remaining_backlog")
        lines.append(
            "  - {label} [{cid}]: rss {rss} (new {new}) | listed {listed} | transcripts {tn} "
            "(manual {m}, auto {a}, whisper {w}) | apify {ap} | supadata {sd} | no-captions {nc} | failed {f} | blocked {b} | "
            "attempts {at} | remaining backlog {rem}{extra}".format(
                label=label,
                cid=cid,
                rss=s.get("rss_entries", 0),
                new=s.get("rss_new", 0),
                listed=s.get("uploads_listed", 0),
                tn=s.get("transcripts_new", 0),
                m=s.get("manual", 0),
                a=s.get("auto", 0),
                w=s.get("whisper", 0),
                ap=s.get("apify_transcripts", 0),
                sd=s.get("supadata_transcripts", 0),
                nc=s.get("no_captions", 0) + s.get("unavailable_videos", 0),
                f=s.get("failed", 0),
                b=s.get("blocked_errors", 0),
                at=s.get("attempts", 0),
                rem=remaining if remaining is not None else "n/a",
                extra=extra,
            )
        )
    for note in summary.get("notes") or []:
        lines.append(f"note: {note}")
    lines.append("=" * 72)
    return "\n".join(lines)


_MEMBERS_ONLY_MARKERS = ("members-only", "members only", "join this channel to get access")


def _is_members_only_message(message: str) -> bool:
    """True for Apify/YouTube errors that mean the video is members-only (terminal)."""
    low = str(message or "").lower()
    return any(marker in low for marker in _MEMBERS_ONLY_MARKERS)


def _fetcher_exit_code(fetcher: Fetcher) -> int:
    """Exit 3 = stopped early by a YouTube block / rate limit / failure streak (data saved).

    A planned stop (TubeAlfred credit budget reached) or a TubeAlfred auth/wallet
    stop keeps exit code 0 so the workflow stays green and the summary explains it.
    """
    if not fetcher.stopped:
        return 0
    if fetcher.stop_kind == "credits" or fetcher.stop_kind.startswith(("tubealfred_", "apify_", "supadata_", "webdl_")):
        return 0
    return 3


def _setup_tubealfred(
    data_dir: Path,
    *,
    source: str,
    max_credits: int,
    monthly_cap: int,
    api_key: str | None,
    log: Logger,
) -> tuple[TubeAlfredClient | None, TubeAlfredBudget | None, dict]:
    """Create the TubeAlfred client + credit ledger when the source is enabled.

    Off by default: --tubealfred-max-credits 0 (default) keeps TubeAlfred off.
    A missing TUBEALFRED_API_KEY logs a warning and skips the source without failing.
    """
    info: dict = {
        "enabled": False,
        "source": source,
        "max_credits": max(0, int(max_credits)),
        "monthly_cap": max(0, int(monthly_cap)),
        "credits_spent": 0,
        "credits_spent_this_month": 0,
        "monthly_remaining": max(0, int(monthly_cap)),
        "transcripts": 0,
        "no_captions": 0,
        "errors": 0,
        "requests": 0,
        "stop_reason": "",
    }
    if source not in ("auto", "tubealfred"):
        info["disabled_reason"] = f"source={source} does not use TubeAlfred"
        return None, None, info
    if int(max_credits) <= 0:
        info["disabled_reason"] = "--tubealfred-max-credits is 0 (source is off)"
        if source == "tubealfred":
            log("[tubealfred] WARNING: --tubealfred-max-credits is 0, so TubeAlfred is off; pass --tubealfred-max-credits N to enable it")
        return None, None, info
    key = (api_key if api_key is not None else os.environ.get(TUBEALFRED_API_KEY_ENV, "")).strip()
    if not key:
        reason = "TUBEALFRED_API_KEY is not set; TubeAlfred skipped"
        info["disabled_reason"] = reason
        log(f"[tubealfred] WARNING: {reason}")
        return None, None, info
    budget = TubeAlfredBudget(data_dir, max_credits=max_credits, monthly_cap=monthly_cap, log=log)
    client = TubeAlfredClient(api_key=key, log=log)
    info["enabled"] = True
    if budget.month_remaining <= 0:
        log(
            f"[tubealfred] WARNING: monthly cap reached ({budget.month_spent}/{budget.monthly_cap} credits in {budget.month}); "
            "no TubeAlfred credits can be spent this run"
        )
    return client, budget, info


def _setup_apify(
    data_dir: Path,
    *,
    source: str,
    max_runs: int,
    monthly_cap: int,
    api_key: str | None,
    log: Logger,
) -> tuple[ApifyClient | None, ApifyBudget | None, dict]:
    """Create the Apify client + run ledger when the source is enabled.

    Off by default: --apify-max-runs 0 (default) keeps Apify off.  A missing
    APIFY_TOKEN logs a warning and skips the source without failing the run.
    """
    info: dict = {
        "enabled": False,
        "source": source,
        "max_runs": max(0, int(max_runs)),
        "monthly_cap": max(0, int(monthly_cap)),
        "runs_spent": 0,
        "runs_spent_this_month": 0,
        "monthly_remaining": max(0, int(monthly_cap)),
        "batch_calls": 0,
        "transcripts": 0,
        "no_captions": 0,
        "errors": 0,
        "requests": 0,
        "estimated_cost_usd": 0.0,
        "estimated_cost_this_month_usd": 0.0,
        "stop_reason": "",
    }
    if source not in ("auto", "apify"):
        info["disabled_reason"] = f"source={source} does not use Apify"
        return None, None, info
    if int(max_runs) <= 0:
        info["disabled_reason"] = "--apify-max-runs is 0 (source is off)"
        if source == "apify":
            log("[apify] WARNING: --apify-max-runs is 0, so Apify is off; pass --apify-max-runs N to enable it")
        return None, None, info
    key = (api_key if api_key is not None else os.environ.get(APIFY_TOKEN_ENV, "")).strip()
    if not key:
        reason = "APIFY_TOKEN is not set; Apify skipped"
        info["disabled_reason"] = reason
        log(f"[apify] WARNING: {reason}")
        return None, None, info
    budget = ApifyBudget(data_dir, max_runs=max_runs, monthly_cap=monthly_cap, log=log)
    client = ApifyClient(token=key, log=log)
    info["enabled"] = True
    if budget.month_remaining <= 0:
        log(
            f"[apify] WARNING: monthly cap reached ({budget.month_spent}/{budget.monthly_cap} runs in {budget.month}); "
            "no Apify runs can be spent this run"
        )
    return client, budget, info


def _setup_supadata(
    data_dir: Path,
    *,
    source: str,
    max_credits: int,
    monthly_cap: int,
    api_key: str | None,
    log: Logger,
) -> tuple[SupadataClient | None, SupadataBudget | None, dict]:
    """Create the Supadata client + credit ledger when the source is enabled.

    Off by default: --supadata-max-credits 0 keeps Supadata off.  A missing
    SUPADATA_API_KEY logs a warning and skips the source without failing the run.
    """
    info: dict = {
        "enabled": False,
        "source": source,
        "max_credits": max(0, int(max_credits)),
        "monthly_cap": max(0, int(monthly_cap)),
        "credits_spent": 0,
        "credits_spent_this_month": 0,
        "monthly_remaining": max(0, int(monthly_cap)),
        "transcripts": 0,
        "no_captions": 0,
        "errors": 0,
        "requests": 0,
        "stop_reason": "",
    }
    if source not in ("auto", "apify", "supadata"):
        info["disabled_reason"] = f"source={source} does not use Supadata"
        return None, None, info
    if int(max_credits) <= 0:
        info["disabled_reason"] = "--supadata-max-credits is 0 (source is off)"
        if source == "supadata":
            log("[supadata] WARNING: --supadata-max-credits is 0, so Supadata is off; pass --supadata-max-credits N to enable it")
        return None, None, info
    key = (api_key if api_key is not None else os.environ.get(SUPADATA_API_KEY_ENV, "")).strip()
    if not key:
        reason = "SUPADATA_API_KEY is not set; Supadata skipped"
        info["disabled_reason"] = reason
        log(f"[supadata] WARNING: {reason}")
        return None, None, info
    budget = SupadataBudget(data_dir, max_credits=max_credits, monthly_cap=monthly_cap, log=log)
    client = SupadataClient(api_key=key, log=log)
    info["enabled"] = True
    if budget.month_remaining <= 0:
        log(
            f"[supadata] WARNING: monthly cap reached ({budget.month_spent}/{budget.monthly_cap} credits in {budget.month}); "
            "no Supadata credits can be spent this run"
        )
    return client, budget, info


def _auto_tubealfred_off(
    source: str,
    tubealfred_client: TubeAlfredClient | None,
    tubealfred_budget: TubeAlfredBudget | None,
    ta_info: dict,
    apify_client: ApifyClient | None,
    log: Logger,
) -> tuple[TubeAlfredClient | None, TubeAlfredBudget | None, dict]:
    """In auto mode Apify is the fallback; TubeAlfred stays off unless --source tubealfred."""
    if source != "auto" or apify_client is None or tubealfred_client is None:
        return tubealfred_client, tubealfred_budget, ta_info
    log("[tubealfred] off in auto mode while Apify is enabled (use --source tubealfred to force it)")
    info = {**ta_info, "enabled": False, "disabled_reason": "auto mode uses Apify as the fallback; TubeAlfred is off"}
    return None, None, info


def _setup_webdl(
    data_dir: Path,
    *,
    source: str,
    max_requests: int,
    monthly_cap: int,
    api_key: str | None,
    log: Logger,
) -> tuple[WebdlClient | None, WebdlBudget | None, dict]:
    """Create the webdl download client + request ledger when enabled.

    Off by default: --webdl-max-requests 0 keeps webdl off.  A missing
    VIDEODOWNLOADAPI_KEY logs a warning and skips the path without failing the run.
    """
    info: dict = {
        "enabled": False,
        "source": source,
        "max_requests": max(0, int(max_requests)),
        "monthly_cap": max(0, int(monthly_cap)),
        "requests": 0,
        "successes": 0,
        "errors": 0,
        "transcripts": 0,
        "requests_this_month": 0,
        "monthly_remaining": max(0, int(monthly_cap)),
        "stop_reason": "",
    }
    if source == "whisper":
        info["disabled_reason"] = "source=whisper uses the free yt-dlp proxy audio route only"
        return None, None, info
    if source not in ("auto", "apify"):
        info["disabled_reason"] = f"source={source} does not use webdl"
        return None, None, info
    if int(max_requests) <= 0:
        info["disabled_reason"] = "--webdl-max-requests is 0 (source is off)"
        return None, None, info
    key = (api_key if api_key is not None else os.environ.get(WEBDL_API_KEY_ENV, "")).strip()
    if not key:
        reason = "VIDEODOWNLOADAPI_KEY is not set; webdl skipped"
        info["disabled_reason"] = reason
        log(f"[webdl] WARNING: {reason}")
        return None, None, info
    budget = WebdlBudget(data_dir, max_requests=max_requests, monthly_cap=monthly_cap, log=log)
    client = WebdlClient(api_key=key, log=log)
    info["enabled"] = True
    if budget.month_remaining <= 0:
        log(
            f"[webdl] WARNING: monthly cap reached ({budget.month_spent}/{budget.monthly_cap} requests in {budget.month}); "
            "no webdl requests can be spent this run"
        )
    return client, budget, info


def _setup_proxy_pool(
    data_dir: Path,
    *,
    source: str,
    max_tries: int,
    pool_size: int,
    log: Logger,
) -> tuple[ProxyPool | None, dict]:
    """Create the free proxy pool for yt-dlp audio when enabled (no key needed)."""
    info: dict = {
        "enabled": False,
        "source": source,
        "max_tries": max(0, int(max_tries)),
        "pool_size": max(0, int(pool_size)),
        "max_entries": PROXY_POOL_MAX_ENTRIES,
        "pool_file": str(Path(data_dir) / "proxy_pool.json"),
        "probed_working": 0,
        "tested": 0,
        "worked": 0,
        "tried": 0,
        "downloads": 0,
        "failures": 0,
        "exhausted": False,
    }
    if source not in ("auto", "apify", "whisper"):
        info["disabled_reason"] = f"source={source} does not use the proxy pool"
        return None, info
    if int(max_tries) <= 0 or int(pool_size) <= 0:
        info["disabled_reason"] = "--proxy-max-tries or --proxy-pool-size is 0 (proxy pool is off)"
        return None, info
    pool = ProxyPool(data_dir, max_tries=max_tries, pool_size=pool_size, log=log, verify_audio=True)
    info["enabled"] = True
    return pool, info


def _setup_paid_sources(
    data_dir: Path,
    *,
    source: str,
    tubealfred_max_credits: int,
    tubealfred_monthly_cap: int,
    tubealfred_api_key: str | None,
    apify_max_runs: int,
    apify_monthly_cap: int,
    apify_api_key: str | None,
    supadata_max_credits: int,
    supadata_monthly_cap: int,
    supadata_api_key: str | None,
    webdl_max_requests: int = 0,
    webdl_monthly_cap: int = WEBDL_DEFAULT_MONTHLY_CAP,
    webdl_api_key: str | None = None,
    proxy_max_tries: int = PROXY_MAX_TRIES_DEFAULT,
    proxy_pool_size: int = PROXY_POOL_SIZE_DEFAULT,
    log: Logger,
) -> dict:
    """Set up TubeAlfred, Apify, Supadata, webdl and proxy pool clients, budgets, summary dicts and notes."""
    tubealfred_client, tubealfred_budget, ta_info = _setup_tubealfred(
        data_dir,
        source=source,
        max_credits=tubealfred_max_credits,
        monthly_cap=tubealfred_monthly_cap,
        api_key=tubealfred_api_key,
        log=log,
    )
    apify_client, apify_budget, apify_info = _setup_apify(
        data_dir,
        source=source,
        max_runs=apify_max_runs,
        monthly_cap=apify_monthly_cap,
        api_key=apify_api_key,
        log=log,
    )
    supadata_client, supadata_budget, supadata_info = _setup_supadata(
        data_dir,
        source=source,
        max_credits=supadata_max_credits,
        monthly_cap=supadata_monthly_cap,
        api_key=supadata_api_key,
        log=log,
    )
    webdl_client, webdl_budget, webdl_info = _setup_webdl(
        data_dir,
        source=source,
        max_requests=webdl_max_requests,
        monthly_cap=webdl_monthly_cap,
        api_key=webdl_api_key,
        log=log,
    )
    proxy_pool, proxy_info = _setup_proxy_pool(
        data_dir,
        source=source,
        max_tries=proxy_max_tries,
        pool_size=proxy_pool_size,
        log=log,
    )
    tubealfred_client, tubealfred_budget, ta_info = _auto_tubealfred_off(
        source, tubealfred_client, tubealfred_budget, ta_info, apify_client, log
    )
    notes: list[str] = []
    if supadata_client is not None and apify_client is None and source in ("auto", "apify"):
        note = "Supadata in auto/apify mode is only used for Apify TranscriptsDisabled videos; Apify is off, so Supadata is idle"
        log(f"[supadata] WARNING: {note}")
        notes.append(note)
    for label, src, client_obj, src_info in (
        ("TubeAlfred", "tubealfred", tubealfred_client, ta_info),
        ("Apify", "apify", apify_client, apify_info),
        ("Supadata", "supadata", supadata_client, supadata_info),
    ):
        if source == src and client_obj is None:
            notes.append(f"{label} source skipped: {src_info.get('disabled_reason')}")
            log(f"[{src}] source skipped: {src_info.get('disabled_reason')}")
    return {
        "tubealfred": (tubealfred_client, tubealfred_budget, ta_info),
        "apify": (apify_client, apify_budget, apify_info),
        "supadata": (supadata_client, supadata_budget, supadata_info),
        "webdl": (webdl_client, webdl_budget, webdl_info),
        "proxy": (proxy_pool, proxy_info),
        "notes": notes,
        "transcripts_off": (source in ("tubealfred", "apify", "supadata") and (tubealfred_client, apify_client, supadata_client)[("tubealfred", "apify", "supadata").index(source)] is None),
    }


def _whisper_allowed(fetcher: Fetcher) -> bool:
    return fetcher.whisper_active and fetcher.whisper_remaining > 0 and not fetcher.whisper_broken


def _supadata_allowed(fetcher: Fetcher) -> bool:
    return fetcher.supadata is not None and not fetcher.supadata_stopped


def _supadata_remaining_credits(fetcher: Fetcher) -> int:
    """Credits Supadata could still spend on one video this run (0 when off or stopped)."""
    budget = fetcher.supadata_budget
    if fetcher.supadata is None or budget is None or fetcher.supadata_stopped:
        return 0
    return budget.run_remaining


def _take_next_candidate(
    channels: list[Channel],
    listings: dict[str, list[dict]],
    cursors: dict[str, int],
    done: dict[str, bool],
    catalog: dict[str, dict],
    cutoff,
    whisper_allowed: bool,
    supadata_allowed: bool = False,
    supadata_remaining: int | None = None,
) -> tuple[Channel, dict, int] | None:
    """Take the next candidate upload in round-robin order across the active channels."""
    for ch in list(channels):
        if done.get(ch.id):
            continue
        uploads = listings.get(ch.id)
        if not uploads:
            done[ch.id] = True
            continue
        cursor, entry, is_done = _next_candidate(
            uploads, cursors.get(ch.id, 0), catalog, cutoff, whisper_allowed, supadata_allowed, supadata_remaining
        )
        cursors[ch.id] = cursor
        if is_done or entry is None:
            done[ch.id] = True
            continue
        # Round-robin: the served channel moves to the back of the queue.
        channels.remove(ch)
        channels.append(ch)
        return ch, entry, cursor
    return None


def _process_candidates(
    fetcher: Fetcher,
    candidates: list[tuple[str, Channel]],
    *,
    source: str,
    max_attempts: int,
    stats: dict[str, dict],
    log: Logger,
    cutoff=None,
) -> None:
    """Process a linear candidate list: yt-dlp per video, or Apify batches in auto/apify mode."""
    index = 0
    attempts = 0
    total = len(candidates)
    batch_mode = fetcher.apify is not None and source == "apify"
    if fetcher.apify is not None and source == "auto":
        # Probe yt-dlp once on the first pending candidate; when the IP is blocked, use Apify batches.
        probe_index = None
        for i, (vid, _ch) in enumerate(candidates):
            row = fetcher.catalog.get(vid)
            if vid in fetcher.transcript_index or (row and row.get("transcript_status") == "ok"):
                continue
            probe_index = i
            break
        if probe_index is not None:
            vid, ch = candidates[probe_index]
            outcome = fetcher.process_video(vid, ch, cutoff=cutoff)
            if outcome == "stopped":
                return
            if outcome == "old":
                stats[ch.id]["skipped_old"] += 1
            elif outcome in ("transcript", "unavailable", "failed"):
                attempts += 1
                stats[ch.id]["attempts"] += 1
            if outcome in ("blocked", "rate_limited") or fetcher.stop_kind in ("blocked", "rate_limited"):
                fetcher.stopped = False
                fetcher.stop_kind = ""
                fetcher.stop_reason = ""
                fetcher.consecutive_blocks = 0
                if fetcher.webdl is None:
                    fetcher.disable_whisper("yt-dlp is blocked on this IP; whisper needs yt-dlp for audio")
                batch_mode = True
                index = probe_index  # the probe video goes through Apify too
                log("[apify] yt-dlp is blocked on this IP; switching to Apify batch mode for the remaining videos")
            else:
                index = probe_index + 1
                log("[apify] yt-dlp works on this IP; keeping yt-dlp as the transcript source (no Apify spend)")
    if batch_mode:
        while index < total and not fetcher.stopped and attempts < max_attempts:
            capacity = min(APIFY_BATCH_SIZE, max_attempts - attempts, fetcher.apify_capacity())
            if capacity <= 0:
                fetcher.stop_apify_budget()
                break
            batch = candidates[index : index + capacity]
            index += len(batch)
            results = fetcher.process_apify_batch(batch, cutoff=cutoff)
            channel_by_id = {vid: ch for vid, ch in batch}
            for vid, outcome in results:
                ch = channel_by_id[vid]
                if outcome == "old":
                    stats[ch.id]["skipped_old"] += 1
                elif outcome in ("transcript", "unavailable", "failed"):
                    attempts += 1
                    stats[ch.id]["attempts"] += 1
        return
    while index < total and not fetcher.stopped and attempts < max_attempts:
        vid, ch = candidates[index]
        index += 1
        outcome = fetcher.process_video(vid, ch, cutoff=cutoff)
        if outcome == "old":
            stats[ch.id]["skipped_old"] += 1
        elif outcome in ("transcript", "unavailable", "failed"):
            attempts += 1
            stats[ch.id]["attempts"] += 1


def _make_client(*, ytdlp_bin, sleep_min, sleep_max, max_retries, upgrade_on_fail, log) -> YtdlpClient:
    client = YtdlpClient(
        ytdlp_bin=ytdlp_bin,
        sleep_min=sleep_min,
        sleep_max=sleep_max,
        max_retries=max_retries,
        upgrade_on_fail=upgrade_on_fail,
        log=log,
    )
    installed, matches = client.check_version()
    if not matches:
        log(f"[ytdlp] installed version {installed} differs from pinned {YTDLP_PINNED_VERSION}")
    else:
        log(f"[ytdlp] version {installed} (pinned)")
    return client


# --------------------------------------------------------------------------- RSS seed helper


def _seed_rss(
    channels: list[Channel],
    catalog: dict[str, dict],
    stats: dict[str, dict],
    notes: list[str],
    log: Logger,
    *,
    default_route: str = "captions",
) -> tuple[dict[str, dict], list[dict]]:
    """Fetch RSS for channels and merge into catalog. Returns (catalog, new_rows)."""
    new_rows: list[dict] = []
    for ch in channels:
        ch_stats = stats.setdefault(ch.id, _new_channel_stats())
        try:
            rows = fetch_channel_rss(ch.id)
        except Exception as exc:  # noqa: BLE001
            ch_stats["rss_error"] = str(exc)
            notes.append(f"RSS failed for {ch.name} ({ch.id}): {exc}")
            log(f"[rss] {ch.name}: ERROR {exc}")
            continue
        ch_stats["rss_entries"] = len(rows)
        incoming = [rss_row_to_catalog(r, ch, route=default_route) for r in rows if r.get("video_id")]
        existing_ids = set(catalog.keys())
        catalog, added = merge_catalog(catalog, incoming)
        ch_stats["rss_new"] = len(added)
        added_set = set(added)
        for row in incoming:
            if row["video_id"] in added_set and row["video_id"] not in existing_ids:
                new_rows.append(row)
        log(f"[rss] {ch.name}: {len(rows)} entries, {len(added)} new")
        time.sleep(0.3)
    failed = [ch for ch in channels if stats.get(ch.id, {}).get("rss_error")]
    entries = sum(int(stats.get(ch.id, {}).get("rss_entries") or 0) for ch in channels)
    added_total = sum(int(stats.get(ch.id, {}).get("rss_new") or 0) for ch in channels)
    if failed:
        names = ", ".join(f"{ch.name} [{ch.id}]" for ch in failed[:5])
        more = f" (+{len(failed) - 5} more)" if len(failed) > 5 else ""
        log(
            f"[route-health] rss: unhealthy {len(failed)}/{len(channels)} channels failed | "
            f"ok {len(channels) - len(failed)}/{len(channels)} | entries {entries} | new {added_total} | "
            f"failed: {names}{more}"
        )
    else:
        log(
            f"[route-health] rss: ok {len(channels)}/{len(channels)} channels | "
            f"entries {entries} | new {added_total}"
        )
    return catalog, new_rows


# --------------------------------------------------------------------------- monitor


def run_monitor(
    *,
    data_dir: str | Path | None = None,
    channels_file: str | Path | None = None,
    channel_spec: str = "all",
    fetch: bool = False,
    max_transcripts: int = DEFAULT_MONITOR_MAX_TRANSCRIPTS,
    source: str = "auto",
    whisper: bool = False,
    whisper_max: int = WHISPER_MAX_PER_RUN,
    whisper_max_audio_minutes: float = WHISPER_MAX_AUDIO_MINUTES_DEFAULT,
    resume: bool = False,
    tubealfred_max_credits: int = 0,
    tubealfred_monthly_cap: int = TUBEALFRED_DEFAULT_MONTHLY_CAP,
    tubealfred_api_key: str | None = None,
    apify_max_runs: int = 0,
    apify_monthly_cap: int = APIFY_DEFAULT_MONTHLY_CAP,
    apify_api_key: str | None = None,
    supadata_max_credits: int = 0,
    supadata_monthly_cap: int = SUPADATA_DEFAULT_MONTHLY_CAP,
    supadata_api_key: str | None = None,
    webdl_max_requests: int = 0,
    webdl_monthly_cap: int = WEBDL_DEFAULT_MONTHLY_CAP,
    webdl_api_key: str | None = None,
    proxy_max_tries: int = PROXY_MAX_TRIES_DEFAULT,
    proxy_pool_size: int = PROXY_POOL_SIZE_DEFAULT,
    dry_run: bool = False,
    out_path: str | Path | None = None,
    sleep_min: float = SLEEP_MIN_SECONDS,
    sleep_max: float = SLEEP_MAX_SECONDS,
    max_retries: int = MAX_RETRIES,
    upgrade_on_fail: bool = False,
    ytdlp_bin: str | None = None,
    log: Logger = print,
) -> tuple[dict, int]:
    """RSS monitor: find new videos for every tracked channel and (optionally) fetch transcripts."""
    data_dir = Path(data_dir) if data_dir else default_data_dir()
    all_channels = load_channels(channels_file or default_channels_file())
    channels = select_channels(all_channels, channel_spec)
    by_id = {ch.id: ch for ch in channels}
    started_at = utcnow_iso()
    stats = {ch.id: _new_channel_stats() for ch in channels}
    notes: list[str] = []

    catalog = load_catalog(catalog_path(data_dir))
    catalog, new_rows = _seed_rss(channels, catalog, stats, notes, log)

    new_rows.sort(key=lambda r: (str(r.get("published_at") or ""), r["video_id"]), reverse=True)
    log(f"[monitor] new videos: {len(new_rows)}")
    for row in new_rows:
        ch = by_id.get(row["channel_id"])
        log(
            "NEW {vid} | {cid} | {pub} | {title}".format(
                vid=row["video_id"],
                cid=row["channel_id"],
                pub=row.get("published_at") or "?",
                title=str(row.get("title") or "")[:90],
            )
        )
        if ch:
            pass
    if out_path:
        atomic_write_json(
            Path(out_path),
            {"generated_at": utcnow_iso(), "new_videos": new_rows},
        )

    summary = _base_summary(
        "monitor",
        started_at,
        {
            "channel": channel_spec,
            "fetch": fetch,
            "max_transcripts": max_transcripts,
            "whisper": whisper,
            "source": source,
            "tubealfred_max_credits": tubealfred_max_credits,
            "apify_max_runs": apify_max_runs,
            "apify_monthly_cap": apify_monthly_cap,
            "supadata_max_credits": supadata_max_credits,
            "supadata_monthly_cap": supadata_monthly_cap,
            "webdl_max_requests": webdl_max_requests,
            "webdl_monthly_cap": webdl_monthly_cap,
            "proxy_max_tries": proxy_max_tries,
            "proxy_pool_size": proxy_pool_size,
        },
        stats,
        notes,
    )
    summary["new_videos"] = [r["video_id"] for r in new_rows]
    summary["new_video_rows"] = new_rows

    exit_code = 0
    if fetch and not dry_run:
        client = _make_client(
            ytdlp_bin=ytdlp_bin,
            sleep_min=sleep_min,
            sleep_max=sleep_max,
            max_retries=max_retries,
            upgrade_on_fail=upgrade_on_fail,
            log=log,
        )
        sources = _setup_paid_sources(
            data_dir,
            source=source,
            tubealfred_max_credits=tubealfred_max_credits,
            tubealfred_monthly_cap=tubealfred_monthly_cap,
            tubealfred_api_key=tubealfred_api_key,
            apify_max_runs=apify_max_runs,
            apify_monthly_cap=apify_monthly_cap,
            apify_api_key=apify_api_key,
            supadata_max_credits=supadata_max_credits,
            supadata_monthly_cap=supadata_monthly_cap,
            supadata_api_key=supadata_api_key,
            webdl_max_requests=webdl_max_requests,
            webdl_monthly_cap=webdl_monthly_cap,
            webdl_api_key=webdl_api_key,
            proxy_max_tries=proxy_max_tries,
            proxy_pool_size=proxy_pool_size,
            log=log,
        )
        tubealfred_client, tubealfred_budget, ta_info = sources["tubealfred"]
        apify_client, apify_budget, apify_info = sources["apify"]
        supadata_client, supadata_budget, supadata_info = sources["supadata"]
        webdl_client, webdl_budget, webdl_info = sources["webdl"]
        proxy_pool, proxy_info = sources["proxy"]
        notes.extend(sources["notes"])
        summary["tubealfred"] = ta_info
        summary["apify"] = apify_info
        summary["supadata"] = supadata_info
        summary["webdl"] = webdl_info
        summary["proxy"] = proxy_info
        transcript_index = load_transcript_index(data_dir)
        fetcher = Fetcher(
            data_dir,
            client,
            catalog,
            transcript_index,
            stats,
            source=source,
            whisper=whisper,
            whisper_max=whisper_max,
            tubealfred=tubealfred_client,
            tubealfred_budget=tubealfred_budget,
            apify=apify_client,
            apify_budget=apify_budget,
            supadata=supadata_client,
            supadata_budget=supadata_budget,
            webdl=webdl_client,
            webdl_budget=webdl_budget,
            proxy_pool=proxy_pool,
            log=log,
        )
        # New videos first (newest first), then pending rows from earlier runs.
        candidates: list[tuple[str, Channel]] = []
        seen: set[str] = set()
        for row in new_rows:
            vid = row["video_id"]
            ch = by_id.get(row["channel_id"])
            if ch and vid not in seen:
                candidates.append((vid, ch))
                seen.add(vid)
        pending_rows = [
            r
            for r in fetcher.catalog.values()
            if r.get("transcript_status") == "pending" and r.get("published_at") and r["video_id"] not in seen and r.get("channel_id") in by_id
        ]
        pending_rows.sort(key=lambda r: str(r.get("published_at") or ""), reverse=True)
        for row in pending_rows:
            candidates.append((row["video_id"], by_id[row["channel_id"]]))
            seen.add(row["video_id"])

        _process_candidates(fetcher, candidates, source=source, max_attempts=max_transcripts, stats=stats, log=log)
        catalog = fetcher.catalog
        summary["whisper_used"] = fetcher.whisper_used
        summary["whisper_error"] = fetcher.whisper_error or None
        summary["blocked"] = fetcher.stop_kind == "blocked"
        summary["rate_limited"] = fetcher.stop_kind == "rate_limited"
        summary["stop_kind"] = fetcher.stop_kind
        summary["stop_reason"] = fetcher.stop_reason
        summary["tubealfred"] = tubealfred_budget.finish() if tubealfred_budget is not None else ta_info
        if apify_budget is not None:
            summary["apify"] = apify_budget.finish()
            prune_apify_cache(data_dir, catalog)
        summary["supadata"] = supadata_budget.finish() if supadata_budget is not None else supadata_info
        summary["webdl"] = webdl_budget.finish() if webdl_budget is not None else webdl_info
        summary["proxy"] = {**proxy_info, **proxy_pool.summary()} if proxy_pool is not None else proxy_info
        exit_code = _fetcher_exit_code(fetcher)
        summary["totals"] = _base_summary("monitor", started_at, {}, stats, notes)["totals"]
        for cid, s in stats.items():
            s["remaining_backlog"] = sum(
                1
                for r in catalog.values()
                if r.get("channel_id") == cid and r.get("transcript_status") == "pending"
            )
    elif not dry_run:
        # Without fetching, pending counts still describe what is left to fetch.
        for cid, s in stats.items():
            s["remaining_backlog"] = sum(
                1 for r in catalog.values() if r.get("channel_id") == cid and r.get("transcript_status") == "pending"
            )

    if not dry_run:
        save_catalog(catalog_path(data_dir), catalog)
        manifest = build_manifest(data_dir, all_channels, last_run={k: v for k, v in summary.items() if k != "new_video_rows"})
        save_manifest(data_dir, manifest)

    log(format_summary(summary, {ch.id: ch.name for ch in channels}))
    return summary, exit_code


# --------------------------------------------------------------------------- upload listing


def run_list_uploads(
    *,
    data_dir: str | Path | None = None,
    channels_file: str | Path | None = None,
    channel_spec: str,
    months: int = 12,
    limit: int = DEFAULT_MAX_LIST,
    refresh: bool = False,
    no_date_filter: bool = False,
    sleep_min: float = SLEEP_MIN_SECONDS,
    sleep_max: float = SLEEP_MAX_SECONDS,
    max_retries: int = MAX_RETRIES,
    upgrade_on_fail: bool = False,
    ytdlp_bin: str | None = None,
    log: Logger = print,
) -> tuple[list[dict], int]:
    """Flat-playlist upload listing for one channel, filtered to the last `months` months.

    Flat playlist entries carry no upload date, so the date filter probes full
    metadata newest-first until it reaches videos older than the cutoff.  The raw
    flat listing is cached in data/youtube/uploads/<channel_id>.json.
    """
    data_dir = Path(data_dir) if data_dir else default_data_dir()
    all_channels = load_channels(channels_file or default_channels_file())
    selected = select_channels(all_channels, channel_spec)
    if len(selected) != 1:
        raise ValueError("list-uploads needs exactly one --channel")
    channel = selected[0]
    cutoff = months_ago(utcnow(), months) if not no_date_filter else None

    client = _make_client(
        ytdlp_bin=ytdlp_bin,
        sleep_min=sleep_min,
        sleep_max=sleep_max,
        max_retries=max_retries,
        upgrade_on_fail=upgrade_on_fail,
        log=log,
    )
    catalog = load_catalog(catalog_path(data_dir))
    uploads = client.list_uploads(channel.id, limit=limit if limit > 0 else 100000)
    save_uploads_cache(data_dir, channel.id, channel.name, uploads, limit=limit)

    rows: list[dict] = []
    exit_code = 0
    if no_date_filter:
        for entry in uploads:
            cat_row = catalog.get(entry["video_id"])
            rows.append({**entry, "published_at": (cat_row or {}).get("published_at"), "in_range": None})
    else:
        changed = False
        for entry in uploads:
            vid = entry["video_id"]
            cat_row = catalog.get(vid)
            published = (cat_row or {}).get("published_at")
            if not published:
                client.sleep_between_videos()
                try:
                    meta = client.fetch_metadata(vid)
                except YtdlpError as exc:
                    if exc.kind in ("blocked", "rate_limited"):
                        log(f"[list-uploads] {exc.kind} on {vid}: {exc.message}")
                        exit_code = 3
                        break
                    if exc.kind == "unavailable":
                        continue
                    log(f"[list-uploads] metadata failed for {vid} ({exc.kind}): {exc.message}")
                    continue
                published = meta.get("published_at")
                catalog, _ = merge_catalog(catalog, [_meta_to_catalog_update(meta, channel, mark_pending_if_new=cat_row is None)])
                changed = True
            if _is_older_than(published, cutoff):
                break
            rows.append({**entry, "published_at": published, "in_range": True})
        if changed:
            save_catalog(catalog_path(data_dir), catalog)
    return rows, exit_code


# --------------------------------------------------------------------------- backfill


def _next_candidate(
    uploads: list[dict],
    cursor: int,
    catalog: dict[str, dict],
    cutoff,
    whisper_allowed: bool,
    supadata_allowed: bool = False,
    supadata_remaining: int | None = None,
) -> tuple[int, dict | None, bool]:
    """Advance through uploads skipping finished rows. Returns (cursor, entry, done).

    Captions-off rows known from Apify (status ``unavailable`` or ``pending`` with reason
    ``no_captions``) are candidates only while Supadata is allowed (they go back through
    the free Apify cache and Supadata until Supadata decides: transcript, 206
    transcript_unavailable, empty_content) or while whisper is allowed.  While Supadata is
    stopped or capped they are skipped, so the attempt budget goes to fetchable videos;
    they stay queued (pending/no_captions) for a later run when credits are back.
    """
    while cursor < len(uploads):
        entry = uploads[cursor]
        cursor += 1
        vid = entry.get("video_id")
        if not vid:
            continue
        row = catalog.get(vid)
        status = row.get("transcript_status") if row else None
        if status == "ok":
            if _is_older_than((row or {}).get("published_at"), cutoff):
                return cursor, None, True
            continue
        reason = (row or {}).get("transcript_reason")
        captions_off = status in ("unavailable", "pending") and reason == "no_captions"
        if captions_off:
            if _is_older_than((row or {}).get("published_at"), cutoff):
                return cursor, None, True
            if (row or {}).get("route") == "whisper":
                # Routed to the free whisper pass (yt-dlp via free proxies + whisper): not a
                # Supadata candidate; local whisper still takes it when enabled.
                if whisper_allowed:
                    return cursor, entry, False
                continue
            # A queued captions-off row is a candidate only when Supadata can afford its estimated
            # credits right now (``supadata_remaining=None`` means no per-video budget check).
            affordable = supadata_allowed and (
                supadata_remaining is None
                or supadata_estimate_credits((row or {}).get("duration")) <= supadata_remaining
            )
            if affordable or whisper_allowed:
                return cursor, entry, False
            continue
        if status == "unavailable":
            if _is_older_than((row or {}).get("published_at"), cutoff):
                return cursor, None, True
            if whisper_allowed:
                return cursor, entry, False
            continue
        return cursor, entry, False
    return cursor, None, True


def _probe_candidate(
    channels: list[Channel], listings: dict[str, list[dict]], catalog: dict[str, dict]
) -> tuple[Channel, dict, int] | None:
    """First upload yt-dlp would actually attempt, for the auto-mode probe.

    Skips rows that are already transcribed (ok), unavailable, or captions-off known
    from Apify (``transcript_reason: no_captions``): process_video treats those as
    cached and never calls yt-dlp for them.  Does not change any cursor.
    """
    for ch in channels:
        for index, entry in enumerate(listings.get(ch.id) or []):
            video_id = entry.get("video_id")
            if not video_id:
                continue
            row = catalog.get(video_id)
            if row is None:
                return ch, entry, index
            status = row.get("transcript_status")
            if status in ("ok", "unavailable"):
                continue
            if status == "pending" and row.get("transcript_reason") == "no_captions":
                continue
            return ch, entry, index
    return None


def _stop_apify_for_wall_time(
    fetcher: Fetcher,
    started_monotonic: float,
    budget_seconds: float,
    attempts: int,
    max_transcripts: int,
    log: Logger,
) -> bool:
    """Stop Apify batch work before the Actions job timeout and leave the rest queued."""
    if fetcher.stopped or budget_seconds <= 0:
        return fetcher.stopped
    elapsed = time.monotonic() - started_monotonic
    if elapsed < budget_seconds:
        return False
    text = (
        f"Apify job wall time reached after {attempts}/{max_transcripts} attempts "
        f"(elapsed {elapsed:.0f}s >= {budget_seconds:.0f}s budget): remaining rows stay queued"
    )
    fetcher._mark_apify_stopped("wall_time", text)
    fetcher.stopped = True
    fetcher.stop_kind = "apify_wall_time"
    fetcher.stop_reason = text
    log(f"[apify] stopped for this run: {text}")
    return True


def run_backfill(
    *,
    data_dir: str | Path | None = None,
    channels_file: str | Path | None = None,
    channel_spec: str = "all",
    months: int = 12,
    max_transcripts: int = DEFAULT_MAX_TRANSCRIPTS,
    max_list: int = DEFAULT_MAX_LIST,
    refresh_listing: bool = False,
    skip_transcripts: bool = False,
    source: str = "auto",
    whisper: bool = False,
    free_captions: bool = False,
    whisper_max: int = WHISPER_MAX_PER_RUN,
    whisper_max_audio_minutes: float = WHISPER_MAX_AUDIO_MINUTES_DEFAULT,
    whisper_max_wall_minutes: float = WHISPER_MAX_WALL_MINUTES_DEFAULT,
    whisper_realtime_factor: float = 0.0,
    whisper_max_videos: int = 0,
    whisper_claim_ids: Iterable[str] | None = None,
    whisper_keep_failed_in_queue: bool = False,
    whisper_skip_rss: bool = False,
    whisper_skip_listing: bool = False,
    resume: bool = False,
    tubealfred_max_credits: int = 0,
    tubealfred_monthly_cap: int = TUBEALFRED_DEFAULT_MONTHLY_CAP,
    tubealfred_api_key: str | None = None,
    apify_max_runs: int = 0,
    apify_monthly_cap: int = APIFY_DEFAULT_MONTHLY_CAP,
    apify_api_key: str | None = None,
    apify_promoted_only: bool = False,
    apify_wall_seconds: float | None = None,
    supadata_max_credits: int = 0,
    supadata_monthly_cap: int = SUPADATA_DEFAULT_MONTHLY_CAP,
    supadata_api_key: str | None = None,
    webdl_max_requests: int = 0,
    webdl_monthly_cap: int = WEBDL_DEFAULT_MONTHLY_CAP,
    webdl_api_key: str | None = None,
    proxy_max_tries: int = PROXY_MAX_TRIES_DEFAULT,
    proxy_pool_size: int = PROXY_POOL_SIZE_DEFAULT,
    dry_run: bool = False,
    sleep_min: float = SLEEP_MIN_SECONDS,
    sleep_max: float = SLEEP_MAX_SECONDS,
    max_retries: int = MAX_RETRIES,
    upgrade_on_fail: bool = False,
    ytdlp_bin: str | None = None,
    log: Logger = print,
) -> tuple[dict, int]:
    """Backfill uploads + transcripts for the selected channels and month window."""
    data_dir = Path(data_dir) if data_dir else default_data_dir()
    all_channels = load_channels(channels_file or default_channels_file())
    channels = select_channels(all_channels, channel_spec)
    started_dt = utcnow()
    started_at = to_utc_iso(started_dt) or ""
    cutoff = months_ago(started_dt, months)
    apify_wall_started = time.monotonic()
    if apify_wall_seconds is None:
        apify_wall_seconds = (
            whisper_job_wall_budget_seconds()
            if os.environ.get("GITHUB_ACTIONS", "").lower() == "true"
            else 0.0
        )
    apify_wall_budget_seconds = max(0.0, float(apify_wall_seconds))
    stats = {ch.id: _new_channel_stats() for ch in channels}
    notes: list[str] = []

    catalog = load_catalog(catalog_path(data_dir))
    rss_route = "whisper" if source == "whisper" else "captions"
    if whisper_skip_rss:
        rss_new_rows = []
        log("[backfill] shard mode: RSS seed skipped; using catalog from main")
    else:
        catalog, rss_new_rows = _seed_rss(
            channels, catalog, stats, notes, log, default_route=rss_route
        )
    log(f"[backfill] window: last {months} months (cutoff {to_utc_iso(cutoff)}) | channels: {len(channels)} | rss new: {len(rss_new_rows)}")

    params = {
        "channel": channel_spec,
        "months": months,
        "max_transcripts": max_transcripts,
        "max_list": max_list,
        "source": source,
        "whisper": whisper,
        "free_captions": bool(free_captions),
        "whisper_max": whisper_max,
        "whisper_max_audio_minutes": whisper_max_audio_minutes,
        "whisper_max_wall_minutes": float(whisper_max_wall_minutes),
        "whisper_realtime_factor": float(whisper_realtime_factor),
        "whisper_max_videos": int(whisper_max_videos),
        "resume": bool(resume),
        "tubealfred_max_credits": tubealfred_max_credits,
        "tubealfred_monthly_cap": tubealfred_monthly_cap,
        "apify_max_runs": apify_max_runs,
        "apify_monthly_cap": apify_monthly_cap,
        "apify_promoted_only": bool(apify_promoted_only),
        "supadata_max_credits": supadata_max_credits,
        "supadata_monthly_cap": supadata_monthly_cap,
        "webdl_max_requests": webdl_max_requests,
        "webdl_monthly_cap": webdl_monthly_cap,
        "proxy_max_tries": proxy_max_tries,
        "proxy_pool_size": proxy_pool_size,
        "cutoff": to_utc_iso(cutoff),
    }
    summary = _base_summary("backfill", started_at, params, stats, notes)
    rss_failed = [ch for ch in channels if stats.get(ch.id, {}).get("rss_error")]
    summary["rss_route_health"] = {
        "status": "unhealthy" if rss_failed else "ok",
        "channels": len(channels),
        "ok": len(channels) - len(rss_failed),
        "failed": len(rss_failed),
        "failed_channel_ids": [ch.id for ch in rss_failed],
        "entries": sum(int(stats.get(ch.id, {}).get("rss_entries") or 0) for ch in channels),
        "new_rows": len(rss_new_rows),
    }
    exit_code = 0

    if dry_run:
        summary["tubealfred"] = {"enabled": False, "source": source, "disabled_reason": "dry-run"}
        summary["apify"] = {"enabled": False, "source": source, "disabled_reason": "dry-run"}
        summary["supadata"] = {"enabled": False, "source": source, "disabled_reason": "dry-run"}
        summary["webdl"] = {"enabled": False, "source": source, "disabled_reason": "dry-run"}
        summary["proxy"] = {"enabled": False, "source": source, "disabled_reason": "dry-run"}
        log(format_summary(summary, {ch.id: ch.name for ch in channels}))
        return summary, exit_code

    client = _make_client(
        ytdlp_bin=ytdlp_bin,
        sleep_min=sleep_min,
        sleep_max=sleep_max,
        max_retries=max_retries,
        upgrade_on_fail=upgrade_on_fail,
        log=log,
    )

    # Phase 1: flat playlist listing per channel (cached on disk).
    # Shard workers use a placeholder because the whisper branch only needs the
    # catalog and claim list; this avoids duplicate listing network calls.
    listings: dict[str, list[dict]] = {}
    if whisper_skip_listing:
        listings = {ch.id: [] for ch in channels}
        for ch in channels:
            stats[ch.id]["uploads_listed"] = 0
    for ch in ([] if whisper_skip_listing else channels):
        cache = None if refresh_listing else load_uploads_cache(data_dir, ch.id)
        uploads: list[dict] | None = None
        if cache and isinstance(cache.get("uploads"), list):
            cache_limit = int(cache.get("limit") or 0)
            cache_count = int(cache.get("count") or len(cache["uploads"]))
            cache_truncated = bool(cache.get("truncated", cache_limit > 0 and cache_count >= cache_limit))
            if max_list <= 0:
                if cache_limit == 0 or not cache_truncated:
                    uploads = cache["uploads"]
            elif cache_limit >= max_list or not cache_truncated:
                uploads = cache["uploads"]
        listing_source = "cache"
        if uploads is None:
            try:
                uploads = client.list_uploads(ch.id, limit=max_list if max_list > 0 else 100000)
            except YtdlpError as exc:
                if exc.kind == "blocked":
                    stats[ch.id]["blocked_errors"] += 1
                else:
                    stats[ch.id]["failed"] += 1
                stats[ch.id]["listing_error"] = exc.message
                notes.append(f"Listing failed for {ch.name} ({ch.id}): {exc.message}")
                log(f"[list] {ch.name}: ERROR ({exc.kind}) {exc.message}")
                if exc.kind == "rate_limited":
                    notes.append("Stopped listing after YouTube rate limit (HTTP 429).")
                    break
                continue
            listing_source = "yt-dlp"
            save_uploads_cache(data_dir, ch.id, ch.name, uploads, limit=max_list)
            time.sleep(1.5)
        listings[ch.id] = uploads
        stats[ch.id]["uploads_listed"] = len(uploads)
        log(f"[list] {ch.name}: {len(uploads)} uploads ({listing_source})")

    listing_refill_new = 0
    if refresh_listing and source == "whisper" and listings:
        catalog, listing_refill_new = _refill_whisper_queue_from_listings(
            channels, listings, catalog, log=log
        )
        if listing_refill_new:
            save_catalog(catalog_path(data_dir), catalog)
            write_whisper_queue(data_dir, catalog)
        summary["listing_refill_new"] = listing_refill_new

    # Phase 2: round-robin over channels; fetch transcripts via yt-dlp / Apify batches / Supadata / TubeAlfred / whisper.
    sources = _setup_paid_sources(
        data_dir,
        source=source,
        tubealfred_max_credits=tubealfred_max_credits,
        tubealfred_monthly_cap=tubealfred_monthly_cap,
        tubealfred_api_key=tubealfred_api_key,
        apify_max_runs=apify_max_runs,
        apify_monthly_cap=apify_monthly_cap,
        apify_api_key=apify_api_key,
        supadata_max_credits=supadata_max_credits,
        supadata_monthly_cap=supadata_monthly_cap,
        supadata_api_key=supadata_api_key,
        webdl_max_requests=webdl_max_requests,
        webdl_monthly_cap=webdl_monthly_cap,
        webdl_api_key=webdl_api_key,
        proxy_max_tries=proxy_max_tries,
        proxy_pool_size=proxy_pool_size,
        log=log,
    )
    tubealfred_client, tubealfred_budget, ta_info = sources["tubealfred"]
    apify_client, apify_budget, apify_info = sources["apify"]
    supadata_client, supadata_budget, supadata_info = sources["supadata"]
    webdl_client, webdl_budget, webdl_info = sources["webdl"]
    proxy_pool, proxy_info = sources["proxy"]
    notes.extend(sources["notes"])
    summary["tubealfred"] = ta_info
    summary["apify"] = apify_info
    summary["supadata"] = supadata_info
    summary["webdl"] = webdl_info
    summary["proxy"] = proxy_info
    transcripts_off = skip_transcripts or sources["transcripts_off"]
    if not transcripts_off and listings:
        transcript_index = load_transcript_index(data_dir)
        fetcher = Fetcher(
            data_dir,
            client,
            catalog,
            transcript_index,
            stats,
            source=source,
            whisper=whisper,
            whisper_max=whisper_max,
            tubealfred=tubealfred_client,
            tubealfred_budget=tubealfred_budget,
            apify=apify_client,
            apify_budget=apify_budget,
            apify_cache=load_apify_cache(data_dir) if apify_client is not None else None,
            supadata=supadata_client,
            supadata_budget=supadata_budget,
            webdl=webdl_client,
            webdl_budget=webdl_budget,
            proxy_pool=proxy_pool,
            keep_failed_in_queue=whisper_keep_failed_in_queue,
            log=log,
        )
        work_channels = channels
        if apify_promoted_only and source == "apify":
            work_channels = _apify_promoted_work_channels(channels, log)
        cursors = {ch.id: 0 for ch in channels}
        done = {ch.id: ch.id not in listings for ch in channels}
        attempts = 0
        apify_batch_mode = fetcher.apify is not None and source == "apify"

        if source == "whisper":
            # Time-budgeted batch mode: drain promoted channels first, then oldest first.
            # The wall window (default 5 min) is turned into an audio budget with the
            # measured realtime factor; a row longer than the batch is split into chunks
            # that fit the window and resumes on the next run.
            batch_started = time.monotonic()
            budget_seconds = max(0.0, float(whisper_max_audio_minutes)) * 60.0
            wall_budget_seconds = max(0.0, float(whisper_max_wall_minutes)) * 60.0
            if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
                job_wall_seconds = whisper_job_wall_budget_seconds()
                if wall_budget_seconds > job_wall_seconds:
                    log(
                        f"[whisper-batch] wall window {wall_budget_seconds/60:g} min exceeds the GitHub Actions "
                        f"safe limit {job_wall_seconds/60:g} min; using {job_wall_seconds/60:g} min"
                    )
                    wall_budget_seconds = job_wall_seconds
            effective_wall_minutes = wall_budget_seconds / 60.0
            channels_by_id = {ch.id: ch for ch in channels}
            channel_ids = set(channels_by_id)
            free_caption_transcripts = 0
            free_caption_attempts = 0
            free_caption_chars = 0
            free_caption_by_source = {source_name: 0 for source_name in CAPTION_API_ORDER}
            free_caption_source_attempts = {source_name: 0 for source_name in CAPTION_API_ORDER}
            free_caption_seconds = 0.0
            free_caption_stopped_reason: str | None = None
            free_caption_unavailable = 0
            free_caption_unavailable_by_reason = {"no_captions": 0, "audio_only": 0}
            free_caption_wait_seconds = 0.0
            skipped_caption_counts = {"no_captions": 0, "audio_only": 0}
            if whisper_keep_failed_in_queue:
                # Sharded drain: no queue bookkeeping that removes a row without a
                # real transcript; the queue delta must equal transcripts written.
                skipped_caption_counts = {"no_captions": 0, "audio_only": 0}
            else:
                fetcher.catalog, skipped_caption_counts = mark_unservable_queue_rows(
                    data_dir,
                    fetcher.catalog,
                    channel_ids=channel_ids,
                    transcript_index=fetcher.transcript_index,
                    log=log,
                )
            catalog = fetcher.catalog
            if free_captions:
                if wall_budget_seconds > 0:
                    probe_budget_seconds = max(
                        wall_budget_seconds / 2.0,
                        min(
                            FREE_PHASE_MAX_TOTAL_WAIT_SECONDS,
                            wall_budget_seconds - 240.0,
                        ),
                    )
                    probe_deadline = batch_started + probe_budget_seconds
                else:
                    probe_deadline = None
                caption_router = FreeCaptionRouter(
                    data_dir,
                    wait_for_minute=True,
                    wait_for_cooldown=True,
                    max_total_wait_seconds=FREE_PHASE_MAX_TOTAL_WAIT_SECONDS,
                    max_single_wait_seconds=COOLDOWN_MAX_SINGLE_WAIT_SECONDS,
                    order_by_remaining=True,
                    sources=CREDIT_CAPTION_SOURCES,
                    log=log,
                )
                for free_row in rank_queue_rows_for_captions(
                    whisper_work_rows(fetcher.catalog), fetcher.catalog
                ):
                    free_vid = str(free_row.get("video_id") or "")
                    if not free_vid or str(free_row.get("channel_id") or "") not in channel_ids:
                        continue
                    if free_vid in fetcher.transcript_index:
                        fetcher._clear_whisper_part(free_vid)
                        continue
                    current = fetcher.catalog.get(free_vid) or free_row
                    if current.get("transcript_status") in ("ok", "unavailable") or current.get("route") != "whisper":
                        fetcher._clear_whisper_part(free_vid)
                        continue
                    if unservable_queue_reason(current) is not None:
                        # Known no-captions/audio-only rows stay on whisper for audio;
                        # free caption APIs cannot serve them.
                        continue
                    if probe_deadline is not None and time.monotonic() >= probe_deadline:
                        free_caption_stopped_reason = "half_window"
                        log(
                            f"[whisper-free] probe window used (elapsed {time.monotonic() - batch_started:.0f}s); "
                            "keeping the rest of the window for full transcripts"
                        )
                        break
                    free_caption_attempts += 1
                    result = caption_router.try_video(
                        free_vid, lang="en", duration=current.get("duration")
                    )
                    for attempt in result.get("attempts") or []:
                        source_name = str(attempt.get("source") or "")
                        if source_name in free_caption_source_attempts:
                            free_caption_source_attempts[source_name] += 1
                    if result.get("status") == "ok":
                        try:
                            merged_catalog, transcript_row = store_caption_transcript(
                                data_dir,
                                fetcher.catalog,
                                current,
                                result,
                                now_iso=utcnow_iso(),
                                log=log,
                            )
                        except ValueError as exc:
                            log(f"[whisper-free] store failed {free_vid}: {exc}")
                        else:
                            fetcher.catalog = merged_catalog
                            catalog = merged_catalog
                            fetcher.transcript_index[free_vid] = {
                                "transcript_source": transcript_row.get("transcript_source"),
                                "language": transcript_row.get("language"),
                            }
                            source_name = str(result.get("source") or "")
                            if source_name in free_caption_by_source:
                                free_caption_by_source[source_name] += 1
                            free_caption_transcripts += 1
                            text_len = len(str(result.get("text") or ""))
                            free_caption_chars += text_len
                            free_ch = channels_by_id.get(str(current.get("channel_id") or ""))
                            if free_ch is not None:
                                stats[free_ch.id]["transcripts_new"] += 1
                                stats[free_ch.id]["free_caption_transcripts"] += 1
                            save_catalog(catalog_path(data_dir), fetcher.catalog)
                            write_whisper_queue(data_dir, fetcher.catalog)
                            log(f"[whisper-free] {free_vid}: stored via {source_name} ({text_len} chars)")
                    elif result.get("status") == "no_transcript":
                        skip_reason = caption_unavailable_reason(result.get("reason"))
                        error_detail = ""
                        for attempt in reversed(result.get("attempts") or []):
                            detail = attempt.get("error") or attempt.get("reason")
                            if detail:
                                error_detail = f"{attempt.get('source') or 'caption route'}: {detail}"
                                break
                        fetcher.catalog, _ = mark_caption_unavailable(
                            fetcher.catalog,
                            current,
                            skip_reason,
                            error=error_detail or None,
                            now_iso=utcnow_iso(),
                            keep_for_audio=True,
                        )
                        catalog = fetcher.catalog
                        fetcher._clear_whisper_part(free_vid)
                        save_catalog(catalog_path(data_dir), fetcher.catalog)
                        write_whisper_queue(data_dir, fetcher.catalog)
                        free_caption_unavailable += 1
                        free_caption_unavailable_by_reason[skip_reason] = (
                            free_caption_unavailable_by_reason.get(skip_reason, 0) + 1
                        )
                        log(
                            f"[whisper-free] {free_vid}: no captions from credit routes; "
                            f"kept reason {skip_reason} on whisper audio route for fallback"
                        )
                    elif result.get("status") == "exhausted":
                        free_caption_stopped_reason = str(
                            result.get("reason") or "all_sources_exhausted"
                        )
                        break
                free_caption_wait_seconds = float(
                    getattr(caption_router, "waited_seconds", 0.0) or 0.0
                )
                free_caption_seconds = max(0.0, time.monotonic() - batch_started)
                if free_caption_attempts:
                    log(
                        f"[whisper-free] {free_caption_transcripts} transcripts from {free_caption_attempts} videos "
                        f"in {free_caption_seconds:.0f}s | by source {free_caption_by_source} | "
                        f"source attempts {free_caption_source_attempts}"
                        + (
                            f" | stopped {free_caption_stopped_reason}"
                            if free_caption_stopped_reason
                            else ""
                        )
                    )
            free_caption_fields = {
                "free_caption_transcripts": free_caption_transcripts,
                "free_caption_attempts": free_caption_attempts,
                "free_caption_by_source": free_caption_by_source,
                "free_caption_source_attempts": free_caption_source_attempts,
                "free_caption_chars": free_caption_chars,
                "free_caption_seconds": round(free_caption_seconds, 2),
                "free_caption_wait_seconds": round(free_caption_wait_seconds, 2),
                "free_caption_stopped_reason": free_caption_stopped_reason,
                "free_caption_sources": list(CREDIT_CAPTION_SOURCES),
                "free_caption_unavailable": free_caption_unavailable,
                "free_caption_unavailable_by_reason": free_caption_unavailable_by_reason,
                "skipped_captions_disabled": skipped_caption_counts.get("no_captions", 0),
                "skipped_audio_only": skipped_caption_counts.get("audio_only", 0),
            }
            measured_rtf = whisper_plan_realtime_factor(
                read_whisper_status(data_dir), override=whisper_realtime_factor
            )
            audio_budget_seconds = whisper_audio_budget_seconds(
                budget_seconds,
                wall_budget_seconds=wall_budget_seconds,
                realtime_factor=measured_rtf,
            )
            queue_rows = whisper_work_rows(fetcher.catalog)
            claim_ids = {str(v) for v in whisper_claim_ids} if whisper_claim_ids is not None else None
            if claim_ids is not None:
                queue_rows = [r for r in queue_rows if str(r.get("video_id") or "") in claim_ids]
                summary["params"]["whisper_shard_claim_count"] = len(claim_ids)
            transcript_ids = set(fetcher.transcript_index)
            planned, planned_seconds = plan_whisper_batch(
                queue_rows,
                transcript_ids=transcript_ids,
                channel_ids=channel_ids,
                budget_seconds=budget_seconds,
                wall_budget_seconds=wall_budget_seconds,
                realtime_factor=measured_rtf,
            )
            if whisper_max_videos > 0:
                planned = planned[: int(whisper_max_videos)]
                planned_seconds = sum(float(whisper_effective_seconds(r) or 0) for r in planned)
            run_id = os.environ.get("GITHUB_RUN_ID") or None
            remaining_eff = sum(float(whisper_effective_seconds(r) or 0) for r in queue_rows)
            remaining_raw = sum(float(r.get("duration") or 0) for r in queue_rows)
            batch_plan_fields = {
                "max_wall_minutes": effective_wall_minutes,
                "realtime_factor_used": round(measured_rtf, 3),
                "audio_budget_minutes": round(audio_budget_seconds / 60.0, 2),
                "planned_audio_minutes": round(planned_seconds / 60.0, 2),
                "predicted_wall_minutes": round(planned_seconds * measured_rtf / 60.0, 2),
            }

            if not planned and free_caption_transcripts == 0:
                reason = "queue_empty" if not queue_rows else "nothing_pending"
                summary["status"] = "skipped"
                summary["skip_reason"] = reason
                summary["whisper_batch"] = {
                    "resume": bool(resume),
                    "audio_minutes": 0.0,
                    "max_audio_minutes": float(whisper_max_audio_minutes),
                    **batch_plan_fields,
                    **free_caption_fields,
                    "total_transcripts": free_caption_transcripts,
                    "videos_done": 0,
                    "chars_written": 0,
                    "partial_transcripts": 0,
                    "partial_chunks": 0,
                    "failures_by_reason": {},
                    "wall_seconds": 0.0,
                    "wall_minutes": 0.0,
                    "realtime_factor": None,
                    "remaining": len(queue_rows),
                    "remaining_effective_minutes": round(remaining_eff / 60.0, 1),
                    "remaining_raw_minutes": round(remaining_raw / 60.0, 1),
                    "route_used": "none",
                    "status": "skipped",
                    "skip_reason": reason,
                }
                log(f"[whisper-guard] skip: {reason} (queue {len(queue_rows)}); no work done")
                return summary, 0

            if webdl_budget is not None:
                guard_reason = webdl_monthly_guard_reason(
                    webdl_budget, len(planned), margin=WEBDL_MONTHLY_SAFETY_MARGIN
                )
                if guard_reason:
                    summary["status"] = "skipped"
                    summary["skip_reason"] = guard_reason
                    summary["whisper_batch"] = {
                        "resume": bool(resume),
                        "audio_minutes": 0.0,
                        "max_audio_minutes": float(whisper_max_audio_minutes),
                        **batch_plan_fields,
                        "videos_done": 0,
                        "chars_written": 0,
                        "partial_transcripts": 0,
                        "partial_chunks": 0,
                        "failures_by_reason": {},
                        "wall_seconds": 0.0,
                        "wall_minutes": 0.0,
                        "realtime_factor": None,
                        "remaining": len(queue_rows),
                        "remaining_effective_minutes": round(remaining_eff / 60.0, 1),
                        "remaining_raw_minutes": round(remaining_raw / 60.0, 1),
                        "route_used": "none",
                        "status": "skipped",
                        "skip_reason": guard_reason,
                    }
                    write_whisper_status(data_dir, whisper_status_payload(summary, run_id=run_id))
                    log(f"[whisper-guard] skipped: {guard_reason}")
                    return summary, 0

            write_whisper_queue(data_dir, fetcher.catalog)
            log(
                f"[whisper-batch] resume={bool(resume)} | queue {len(queue_rows)} | batch {len(planned)} videos | "
                f"audio cap {float(whisper_max_audio_minutes):g} min | wall cap {effective_wall_minutes:g} min "
                f"| measured rtf {measured_rtf:.3f} | audio budget {audio_budget_seconds/60:.1f} min "
                f"| planned {planned_seconds/60:.1f} audio min (~{planned_seconds*measured_rtf/60:.1f} wall min) "
                f"| order promoted_first_oldest_first"
            )
            attempts = 0
            processed_audio = 0.0
            videos_done = 0
            partial_chunks = 0
            audio_failures = 0
            consecutive_audio_failures = 0
            rows_started = 0
            wall_cap_stopped = False
            batch_download_seconds = 0.0
            batch_whisper_seconds = 0.0
            planned_rows = list(planned)
            planned_audio_seconds = float(planned_seconds)
            attempted_ids: set[str] = set()
            planning_rtf = measured_rtf
            next_row_index = 0
            while next_row_index < len(planned_rows):
                if fetcher.stopped or fetcher.whisper_broken:
                    break
                qrow = planned_rows[next_row_index]
                next_row_index += 1
                vid = str(qrow.get("video_id") or "")
                if vid in attempted_ids:
                    continue
                ch = channels_by_id.get(str(qrow.get("channel_id") or ""))
                if ch is None:
                    continue
                eff_value = whisper_effective_seconds(qrow)
                eff_s = float(eff_value or 0.0)
                cached_part = fetcher._load_whisper_part(vid)
                start_offset = float(cached_part.get("next_start_seconds") or 0.0) if cached_part else 0.0
                row_remaining = max(0.0, eff_s - start_offset) if eff_value is not None else None
                cap_remaining = (
                    max(0.0, budget_seconds - processed_audio) if budget_seconds > 0 else None
                )
                if cap_remaining is not None and cap_remaining <= 1.0:
                    break
                elapsed = time.monotonic() - batch_started
                wall_left = wall_budget_seconds - elapsed if wall_budget_seconds > 0 else None
                if wall_left is not None and rows_started > 0 and wall_left <= 1.0:
                    wall_cap_stopped = True
                    log(f"[whisper-batch] wall cap reached before {vid} (elapsed {elapsed:.0f}s)")
                    break
                allowed_audio: float = cap_remaining if cap_remaining is not None else float("inf")
                if row_remaining is not None and row_remaining > 0.5:
                    allowed_audio = min(allowed_audio, row_remaining)
                if wall_left is not None:
                    workdir = data_dir / "audio_cache" / vid
                    has_cached = (
                        workdir.is_dir()
                        and any(
                            p.is_file() and p.stat().st_size > 0 for p in workdir.glob(f"{vid}*")
                        )
                    )
                    download_reserve = 0.0 if has_cached else min(100.0, max(30.0, wall_left * 0.4))
                    wall_allowed = max(0.0, wall_left - download_reserve) / planning_rtf
                    allowed_audio = min(allowed_audio, wall_allowed)
                if (
                    rows_started > 0
                    and allowed_audio != float("inf")
                    and allowed_audio > 1.0
                    and (row_remaining is None or row_remaining > allowed_audio + 0.5)
                ):
                    # The next drain-order row would be split into a partial chunk.  If a later
                    # pending row fits the remaining window whole, finish it instead so the run
                    # returns a transcript rather than another partial chunk.
                    skip_ids = transcript_ids | attempted_ids | {vid}
                    for cand in whisper_work_rows(fetcher.catalog):
                        cand_id = str(cand.get("video_id") or "")
                        if cand_id in skip_ids:
                            continue
                        if claim_ids is not None and cand_id not in claim_ids:
                            continue
                        if str(cand.get("channel_id") or "") not in channel_ids:
                            continue
                        cval = whisper_effective_seconds(cand)
                        if cval is None:
                            continue
                        cpart = fetcher._load_whisper_part(cand_id)
                        cstart = float(cpart.get("next_start_seconds") or 0.0) if cpart else 0.0
                        crem = float(cval) - cstart
                        if crem <= 0.5 or crem > allowed_audio + 0.5:
                            continue
                        log(
                            f"[whisper-batch] fill window with whole video {cand_id} ({int(crem)}s) "
                            f"instead of chunking {vid}"
                        )
                        qrow = cand
                        vid = cand_id
                        ch = channels_by_id[str(cand.get("channel_id") or "")]
                        eff_value = whisper_effective_seconds(cand)
                        eff_s = float(eff_value or 0.0)
                        row_remaining = crem
                        break
                if (
                    wall_left is not None
                    and wall_budget_seconds > 0
                    and elapsed > wall_budget_seconds / 2.0
                    and allowed_audio != float("inf")
                    and (row_remaining is None or row_remaining > allowed_audio + 0.5)
                    and (row_remaining is None or row_remaining * planning_rtf > wall_left + 0.5)
                ):
                    wall_cap_stopped = True
                    log(
                        f"[whisper-batch] back half: keep full transcripts, stop before partial chunk of {vid} "
                        f"(elapsed {elapsed:.0f}s > half window {wall_budget_seconds/2:.0f}s)"
                    )
                    break
                chunk_limit: float | None = None
                if allowed_audio == float("inf"):
                    predicted_next = eff_s * planning_rtf
                else:
                    if allowed_audio <= 1.0:
                        if rows_started > 0:
                            wall_cap_stopped = True
                        break
                    if row_remaining is None or row_remaining > allowed_audio + 0.5:
                        chunk_limit = allowed_audio
                    predicted_next = min(
                        row_remaining if row_remaining is not None and row_remaining > 0.5 else allowed_audio,
                        allowed_audio,
                    ) * planning_rtf
                row_download_deadline: float | None = None
                if wall_left is not None:
                    remaining = wall_left - predicted_next
                    if rows_started > 0 and remaining <= 0:
                        wall_cap_stopped = True
                        log(
                            f"[whisper-batch] wall cap {effective_wall_minutes:g} min: stop before {vid} "
                            f"(elapsed {elapsed:.0f}s + predicted {predicted_next:.0f}s > {wall_budget_seconds:.0f}s)"
                        )
                        break
                    row_download_deadline = time.monotonic() + max(1.0, remaining)
                rows_started += 1
                attempts += 1
                attempted_ids.add(vid)
                stats[ch.id]["attempts"] += 1
                before_used = fetcher.whisper_used
                before_audio = fetcher.whisper_audio_seconds
                before_download = fetcher.whisper_download_seconds
                before_whisper = fetcher.whisper_transcribe_seconds
                before_failures = sum(int(v or 0) for v in fetcher.whisper_failure_reasons.values())
                fetcher.whisper_download_deadline = row_download_deadline
                fetcher.whisper_chunk_limit = chunk_limit
                outcome = fetcher.process_video(vid, ch, cutoff=cutoff)
                fetcher.whisper_download_deadline = None
                fetcher.whisper_chunk_limit = None
                batch_download_seconds += max(0.0, fetcher.whisper_download_seconds - before_download)
                batch_whisper_seconds += max(0.0, fetcher.whisper_transcribe_seconds - before_whisper)
                delta_audio = max(0.0, fetcher.whisper_audio_seconds - before_audio)
                if outcome == "transcript" and fetcher.whisper_used > before_used:
                    videos_done += 1
                    processed_audio += delta_audio if delta_audio > 0 else eff_s
                    consecutive_audio_failures = 0
                elif outcome == "partial":
                    partial_chunks += 1
                    processed_audio += delta_audio
                    consecutive_audio_failures = 0
                else:
                    processed_audio += delta_audio
                    if delta_audio <= 0:
                        failure_reason = None
                        if sum(int(v or 0) for v in fetcher.whisper_failure_reasons.values()) > before_failures:
                            failure_reason = fetcher.whisper_last_failure_reason
                        if failure_reason in PERMANENT_AUDIO_FAILURE_REASONS:
                            # Per-video terminal issue (members-only, age-restricted, etc.),
                            # not an audio route failure; keep processing the rest of the batch.
                            pass
                        else:
                            audio_failures += 1
                            consecutive_audio_failures += 1
                    else:
                        consecutive_audio_failures = 0
                # Queue file is updated after every processed video, so a canceled run loses no progress.
                write_whisper_queue(data_dir, fetcher.catalog)
                if consecutive_audio_failures >= WHISPER_MAX_CONSECUTIVE_AUDIO_FAILURES:
                    log(f"[whisper-batch] stopped after {consecutive_audio_failures} consecutive videos with no audio")
                    break
                if budget_seconds > 0 and processed_audio >= budget_seconds:
                    break
                elapsed = time.monotonic() - batch_started
                if processed_audio > 0 and elapsed > 0:
                    observed_rtf = elapsed / processed_audio
                    if observed_rtf > 0:
                        planning_rtf = max(measured_rtf, observed_rtf)
                if next_row_index >= len(planned_rows) and not fetcher.stopped and not fetcher.whisper_broken:
                    wall_left = wall_budget_seconds - elapsed if wall_budget_seconds > 0 else None
                    if wall_left is not None and wall_left <= 1.0:
                        wall_cap_stopped = True
                        log(f"[whisper-batch] wall cap reached after {videos_done} transcripts (elapsed {elapsed:.0f}s)")
                        break
                    if wall_left is None or wall_left > 1.0:
                        remaining_rows = whisper_work_rows(fetcher.catalog)
                        remaining_for_plan = remaining_rows
                        if claim_ids is not None:
                            remaining_for_plan = [
                                r for r in remaining_rows if str(r.get("video_id") or "") in claim_ids
                            ]
                        remaining_cap = (
                            max(0.0, budget_seconds - processed_audio) if budget_seconds > 0 else 0.0
                        )
                        if budget_seconds <= 0 or remaining_cap > 1.0:
                            skip_ids = transcript_ids | attempted_ids
                            extra_rows, extra_seconds = plan_whisper_batch(
                                remaining_for_plan,
                                transcript_ids=skip_ids,
                                channel_ids=channel_ids,
                                budget_seconds=remaining_cap,
                                wall_budget_seconds=max(0.0, wall_left or 0.0),
                                realtime_factor=planning_rtf,
                            )
                            if whisper_max_videos > 0:
                                room = max(0, int(whisper_max_videos) - rows_started)
                                extra_rows = extra_rows[:room]
                                extra_seconds = sum(float(whisper_effective_seconds(r) or 0) for r in extra_rows)
                            if extra_rows:
                                planned_rows.extend(extra_rows)
                                planned_audio_seconds += float(extra_seconds)
                                batch_plan_fields["planned_audio_minutes"] = round(planned_audio_seconds / 60.0, 2)
                                batch_plan_fields["predicted_wall_minutes"] = round(
                                    planned_audio_seconds * planning_rtf / 60.0, 2
                                )
                                log(
                                    f"[whisper-batch] window left {max(0.0, wall_left or 0.0):.0f}s: "
                                    f"extend planning +{len(extra_rows)} videos (live rtf {planning_rtf:.3f})"
                                )
                            else:
                                has_unattempted = any(
                                    str(r.get("video_id") or "") not in skip_ids
                                    and str(r.get("channel_id") or "") in channel_ids
                                    for r in remaining_for_plan
                                )
                                if wall_left is not None and rows_started > 0 and has_unattempted:
                                    wall_cap_stopped = True
            fetcher.whisper_download_deadline = None
            fetcher.whisper_chunk_limit = None
            wall_seconds = time.monotonic() - batch_started
            audio_wall_seconds = max(0.0, wall_seconds - free_caption_seconds)
            remaining_rows = whisper_work_rows(fetcher.catalog)
            remaining_eff = sum(float(whisper_effective_seconds(r) or 0) for r in remaining_rows)
            remaining_raw = sum(float(r.get("duration") or 0) for r in remaining_rows)
            route_webdl = sum(int(s.get("webdl_transcripts") or 0) for s in stats.values())
            route_proxy = sum(int(s.get("proxy_transcripts") or 0) for s in stats.values())
            route_mihomo = sum(int(s.get("mihomo_transcripts") or 0) for s in stats.values())
            route_cache = sum(int(s.get("cache_transcripts") or 0) for s in stats.values())
            route_parts = []
            if route_webdl:
                route_parts.append("webdl")
            if route_mihomo:
                route_parts.append("mihomo")
            if route_proxy:
                route_parts.append("proxy")
            if route_cache:
                route_parts.append("cache")
            if not route_parts:
                for route_name in ("webdl", "mihomo", "proxy", "cache", "direct"):
                    if route_name in fetcher.whisper_audio_routes:
                        route_parts.append(route_name)
            route_used = (
                "+".join(route_parts)
                if route_parts
                else (
                    "free_captions"
                    if free_caption_transcripts > 0
                    else ("direct" if videos_done > 0 else "none")
                )
            )
            routes_failed_skip = (
                videos_done == 0
                and free_caption_transcripts == 0
                and partial_chunks == 0
                and fetcher.whisper_used == 0
                and audio_failures > 0
            )
            skip_reason = None
            if routes_failed_skip:
                webdl_errors = sum(int(s.get("webdl_errors") or 0) for s in stats.values())
                proxy_failures = int(getattr(proxy_pool, "failures", 0) or 0) if proxy_pool is not None else 0
                skip_reason = (
                    f"audio_routes_failed: {audio_failures} videos without audio "
                    f"(webdl errors {webdl_errors}, proxy failures {proxy_failures})"
                )
            summary["status"] = "skipped" if routes_failed_skip else "ok"
            summary["skip_reason"] = skip_reason
            summary["whisper_batch"] = {
                "resume": bool(resume),
                "audio_minutes": round(processed_audio / 60.0, 2),
                "max_audio_minutes": float(whisper_max_audio_minutes),
                **batch_plan_fields,
                **free_caption_fields,
                "total_transcripts": videos_done + free_caption_transcripts,
                "wall_cap_stopped": wall_cap_stopped,
                "videos_done": videos_done,
                "chars_written": fetcher.whisper_chars_run,
                "partial_transcripts": fetcher.whisper_partial,
                "partial_chunks": partial_chunks,
                "failures_by_reason": dict(sorted(fetcher.whisper_failure_reasons.items())),
                "audio_download_seconds": round(batch_download_seconds, 2),
                "whisper_seconds": round(batch_whisper_seconds, 2),
                "wall_seconds": round(wall_seconds, 1),
                "wall_minutes": round(wall_seconds / 60.0, 2),
                "realtime_factor": round(audio_wall_seconds / processed_audio, 3) if processed_audio > 0 else None,
                "remaining": len(remaining_rows),
                "remaining_effective_minutes": round(remaining_eff / 60.0, 1),
                "remaining_raw_minutes": round(remaining_raw / 60.0, 1),
                "route_used": route_used,
                "status": summary["status"],
                "skip_reason": skip_reason,
            }
            summary["whisper_used"] = fetcher.whisper_used
            summary["whisper_audio_seconds"] = round(fetcher.whisper_audio_seconds, 1)
            write_whisper_status(data_dir, whisper_status_payload(summary, run_id=run_id))
            log(
                f"[whisper-batch] {summary['status']}: videos {videos_done} | free {free_caption_transcripts} | "
                f"partial chunks {partial_chunks} | "
                f"audio {processed_audio/60:.1f} min | wall {wall_seconds/60:.1f} min | "
                f"download {batch_download_seconds:.1f}s | whisper {batch_whisper_seconds:.1f}s | "
                f"realtime {summary['whisper_batch']['realtime_factor']}x | "
                f"chars {fetcher.whisper_chars_run} | route {route_used} | remaining {len(remaining_rows)} | "
                f"failures {', '.join(f'{k} {v}' for k, v in sorted(fetcher.whisper_failure_reasons.items())) or 'none'}"
                + (f" | reason {skip_reason}" if skip_reason else "")
            )
            # Skip the normal per-channel/direct/while loops; the summary block below still runs.
            attempts = max_transcripts

        if fetcher.apify is not None and source == "auto":
            # Probe yt-dlp once on the first candidate yt-dlp would actually attempt; when the IP is
            # blocked, use Apify batches.  Transcribed and captions-off rows are not probe material:
            # process_video never calls yt-dlp for them.
            probe = _probe_candidate(work_channels, listings, fetcher.catalog)
            if probe is None:
                # Nothing pending for yt-dlp (only transcribed/captions-off rows): Apify batches can still
                # retry captions-off rows from the cache (free) through Supadata.
                apify_batch_mode = True
            else:
                p_ch, p_entry, p_index = probe
                p_vid = p_entry["video_id"]
                p_row = fetcher.catalog.get(p_vid)
                if p_row and p_row.get("published_at") and _is_older_than(p_row.get("published_at"), cutoff):
                    stats[p_ch.id]["skipped_old"] += 1
                    done[p_ch.id] = True
                else:
                    outcome = fetcher.process_video(p_vid, p_ch, cutoff=cutoff)
                    if outcome == "stopped":
                        pass
                    elif outcome == "old":
                        stats[p_ch.id]["skipped_old"] += 1
                        done[p_ch.id] = True
                        log(f"[backfill] {p_ch.name}: reached uploads older than cutoff")
                    elif outcome in ("transcript", "unavailable", "failed"):
                        attempts += 1
                        stats[p_ch.id]["attempts"] += 1
                        cursors[p_ch.id] = p_index + 1
                    if outcome in ("blocked", "rate_limited") or fetcher.stop_kind in ("blocked", "rate_limited"):
                        fetcher.stopped = False
                        fetcher.stop_kind = ""
                        fetcher.stop_reason = ""
                        fetcher.consecutive_blocks = 0
                        if fetcher.webdl is None:
                            fetcher.disable_whisper("yt-dlp is blocked on this IP; whisper needs yt-dlp for audio")
                        # Batch scan restarts from the top of this channel so cached captions-off
                        # rows before the probe are retried too (Apify cache hit, free).
                        cursors[p_ch.id] = 0
                        done[p_ch.id] = False
                        apify_batch_mode = True
                        log("[apify] yt-dlp is blocked on this IP; switching to Apify batch mode")
                    elif outcome != "stopped":
                        log("[apify] yt-dlp works on this IP; keeping yt-dlp as the transcript source (no Apify spend)")

        if source == "auto" and apify_batch_mode and apify_promoted_only and work_channels is channels:
            work_channels = _apify_promoted_work_channels(channels, log)
            selected_ids = {ch.id for ch in work_channels}
            for ch in channels:
                if ch.id not in selected_ids:
                    done[ch.id] = True

        # Direct pass: catalog rows of the selected channels that are not in their channel's
        # uploads listing (for example RSS-seeded videos missing from the flat listing).  They
        # are fetched by video id through the same Apify batch call (or yt-dlp when it works),
        # so backfill does not depend on the RSS seed matching the listing.
        direct: list[tuple[str, Channel]] = []
        for ch in work_channels:
            uploads = listings.get(ch.id)
            if uploads is None:
                continue
            listed = {e.get("video_id") for e in uploads if e.get("video_id")}
            for vid, row in fetcher.catalog.items():
                if row.get("channel_id") != ch.id or vid in listed:
                    continue
                whisper_ok = fetcher.whisper_active and not fetcher.whisper_broken
                if row.get("transcript_status") not in ("pending", "failed"):
                    if not (row.get("transcript_status") == "unavailable" and row.get("transcript_reason") == "no_captions" and whisper_ok):
                        continue
                if row.get("route") == "whisper" or row.get("transcript_reason") == "no_captions":
                    if not whisper_ok:
                        continue
                if _is_older_than(row.get("published_at"), cutoff):
                    continue
                direct.append((vid, ch))
        if direct and not fetcher.stopped:
            log(f"[backfill] direct: {len(direct)} catalog rows not in the uploads listing")
            if fetcher.apify is not None and (apify_batch_mode or source == "apify"):
                d_index = 0
                while d_index < len(direct) and not fetcher.stopped and attempts < max_transcripts:
                    if _stop_apify_for_wall_time(
                        fetcher, apify_wall_started, apify_wall_budget_seconds, attempts, max_transcripts, log
                    ):
                        break
                    capacity = min(APIFY_BATCH_SIZE, max_transcripts - attempts, fetcher.apify_capacity())
                    if capacity <= 0:
                        fetcher.stop_apify_budget()
                        break
                    batch = direct[d_index : d_index + capacity]
                    d_index += len(batch)
                    results = fetcher.process_apify_batch(batch, cutoff=cutoff)
                    channel_by_id = {vid: ch for vid, ch in batch}
                    for vid, outcome in results:
                        ch = channel_by_id[vid]
                        if outcome == "old":
                            stats[ch.id]["skipped_old"] += 1
                        elif outcome in ("transcript", "unavailable", "failed"):
                            attempts += 1
                            stats[ch.id]["attempts"] += 1
            else:
                for vid, ch in direct:
                    if fetcher.stopped or attempts >= max_transcripts:
                        break
                    outcome = fetcher.process_video(vid, ch, cutoff=cutoff)
                    if outcome == "old":
                        stats[ch.id]["skipped_old"] += 1
                    elif outcome in ("transcript", "unavailable", "failed"):
                        attempts += 1
                        stats[ch.id]["attempts"] += 1

        while not fetcher.stopped and attempts < max_transcripts:
            if apify_batch_mode:
                if _stop_apify_for_wall_time(
                    fetcher, apify_wall_started, apify_wall_budget_seconds, attempts, max_transcripts, log
                ):
                    break
                capacity = min(APIFY_BATCH_SIZE, max_transcripts - attempts, fetcher.apify_capacity())
                if capacity <= 0:
                    fetcher.stop_apify_budget()
                    break
                batch: list[tuple[str, Channel]] = []
                # Credits Supadata could spend on queued captions-off rows in this batch: the sum of
                # their estimates may not exceed what is left this run, so the batch mostly fills
                # with fetchable videos.  Rows that do not fit are skipped (stay queued) for later.
                supadata_left = _supadata_remaining_credits(fetcher)
                while len(batch) < capacity:
                    took = _take_next_candidate(
                        work_channels, listings, cursors, done, fetcher.catalog, cutoff, _whisper_allowed(fetcher),
                        _supadata_allowed(fetcher), supadata_left
                    )
                    if took is None:
                        break
                    ch, entry, _cursor = took
                    row = fetcher.catalog.get(entry["video_id"])
                    if row and row.get("published_at") and _is_older_than(row.get("published_at"), cutoff):
                        stats[ch.id]["skipped_old"] += 1
                        done[ch.id] = True
                        log(f"[backfill] {ch.name}: reached uploads older than cutoff")
                        continue
                    if row and row.get("transcript_reason") == "no_captions" and row.get("transcript_status") in ("unavailable", "pending"):
                        supadata_left = max(0, supadata_left - supadata_estimate_credits(row.get("duration")))
                    batch.append((entry["video_id"], ch))
                if not batch:
                    break
                results = fetcher.process_apify_batch(batch, cutoff=cutoff)
                channel_by_id = {vid: ch for vid, ch in batch}
                for vid, outcome in results:
                    ch = channel_by_id[vid]
                    if outcome == "old":
                        stats[ch.id]["skipped_old"] += 1
                        done[ch.id] = True
                        log(f"[backfill] {ch.name}: reached uploads older than cutoff")
                    elif outcome in ("transcript", "unavailable", "failed"):
                        attempts += 1
                        stats[ch.id]["attempts"] += 1
                continue
            active = [ch for ch in work_channels if not done.get(ch.id)]
            if not active:
                break
            progressed = False
            for ch in active:
                if fetcher.stopped or attempts >= max_transcripts:
                    break
                uploads = listings.get(ch.id)
                if uploads is None:
                    done[ch.id] = True
                    continue
                whisper_allowed = _whisper_allowed(fetcher)
                cursor, entry, is_done = _next_candidate(
                    uploads, cursors[ch.id], fetcher.catalog, cutoff, whisper_allowed
                )
                cursors[ch.id] = cursor
                if is_done or entry is None:
                    done[ch.id] = True
                    continue
                progressed = True
                outcome = fetcher.process_video(entry["video_id"], ch, cutoff=cutoff)
                if outcome == "old":
                    stats[ch.id]["skipped_old"] += 1
                    done[ch.id] = True
                    log(f"[backfill] {ch.name}: reached uploads older than cutoff")
                elif outcome == "needs_metadata":
                    done[ch.id] = True
                    log(f"[backfill] {ch.name}: uploads without a catalog date need yt-dlp metadata; scan paused")
                elif outcome in ("transcript", "unavailable", "failed"):
                    attempts += 1
                    stats[ch.id]["attempts"] += 1
            if not progressed and all(done.values()):
                break
            if not progressed:
                # Nothing actionable in this pass (e.g. only cached entries).
                still_open = False
                for ch in active:
                    uploads = listings.get(ch.id) or []
                    if cursors.get(ch.id, 0) < len(uploads):
                        still_open = True
                        break
                if not still_open:
                    break

        catalog = fetcher.catalog
        summary["whisper_used"] = fetcher.whisper_used
        summary["whisper_error"] = fetcher.whisper_error or None

        # Remaining backlog per channel: listed uploads not yet checked/fetched.
        for ch in channels:
            uploads = listings.get(ch.id)
            if uploads is None:
                stats[ch.id]["remaining_backlog"] = None
                stats[ch.id]["done_scanning"] = False
                continue
            cursor = cursors.get(ch.id, 0)
            remaining = 0
            for entry in uploads[cursor:]:
                row = catalog.get(entry.get("video_id"))
                if row and row.get("transcript_status") == "ok":
                    continue
                status = (row or {}).get("transcript_status")
                reason = (row or {}).get("transcript_reason")
                whisper_ok = fetcher.whisper_active and not fetcher.whisper_broken
                if status in ("unavailable", "pending") and reason == "no_captions":
                    # Queued for Supadata (or whisper): still remaining until Supadata decides.
                    if not (whisper_ok or fetcher.supadata is not None):
                        continue
                elif status == "unavailable":
                    if not whisper_ok:
                        continue
                if _is_older_than((row or {}).get("published_at"), cutoff):
                    continue
                remaining += 1
            stats[ch.id]["remaining_backlog"] = remaining
            stats[ch.id]["done_scanning"] = bool(done.get(ch.id))
            log(
                f"[backfill] {ch.name}: in-range checked backlog left {remaining}, "
                f"scan {'complete' if done.get(ch.id) else 'paused'}"
            )

        unlisted_remaining_by_channel: dict[str, int] = {}
        if apify_batch_mode:
            for vid, ch in direct:
                row = fetcher.catalog.get(vid) or {}
                status = row.get("transcript_status")
                if status not in ("pending", "failed") and not (
                    status == "unavailable" and row.get("transcript_reason") == "no_captions"
                ):
                    continue
                if _is_older_than(row.get("published_at"), cutoff):
                    continue
                unlisted_remaining_by_channel[ch.id] = unlisted_remaining_by_channel.get(ch.id, 0) + 1
        remaining_in_scope = 0
        remaining_by_channel: dict[str, int] = {}
        for ch in work_channels:
            rem = stats.get(ch.id, {}).get("remaining_backlog")
            if rem is None:
                continue
            total_remaining = int(rem) + unlisted_remaining_by_channel.get(ch.id, 0)
            remaining_by_channel[ch.name] = total_remaining
            remaining_in_scope += total_remaining
        if not fetcher.stopped and apify_batch_mode and attempts >= max_transcripts:
            if remaining_in_scope > 0 or any(not done.get(ch.id) for ch in work_channels):
                fetcher.stop_kind = "max_transcripts"
                fetcher.stop_reason = (
                    f"max_transcripts cap reached after {attempts} attempts: "
                    "remaining rows stay queued"
                )
                log(f"[apify] {fetcher.stop_reason}")
        summary["blocked"] = fetcher.stop_kind == "blocked"
        summary["rate_limited"] = fetcher.stop_kind == "rate_limited"
        summary["stop_kind"] = fetcher.stop_kind
        summary["stop_reason"] = fetcher.stop_reason
        summary["apify_progress"] = {
            "channels": len(work_channels),
            "work_channel_ids": [ch.id for ch in work_channels],
            "attempts": attempts,
            "max_transcripts": max_transcripts,
            "remaining_backlog": remaining_in_scope,
            "remaining_by_channel": remaining_by_channel,
            "remaining_reason": fetcher.stop_reason if remaining_in_scope or fetcher.stopped else "",
            "stop_kind": fetcher.stop_kind,
            "stop_reason": fetcher.stop_reason,
            "wall_budget_seconds": apify_wall_budget_seconds,
        }
        exit_code = _fetcher_exit_code(fetcher)
    elif transcripts_off:
        if skip_transcripts:
            notes.append("Transcripts skipped (--skip-transcripts); only listing + RSS metadata were updated.")
        for ch in channels:
            uploads = listings.get(ch.id)
            if uploads is None:
                stats[ch.id]["remaining_backlog"] = None
                continue
            remaining = 0
            for entry in uploads:
                row = catalog.get(entry.get("video_id"))
                if row and row.get("transcript_status") == "ok":
                    continue
                remaining += 1
            stats[ch.id]["remaining_backlog"] = remaining
            stats[ch.id]["done_scanning"] = False

    if tubealfred_budget is not None:
        summary["tubealfred"] = tubealfred_budget.finish()
    if apify_budget is not None:
        summary["apify"] = apify_budget.finish()
        prune_apify_cache(data_dir, catalog)
    if supadata_budget is not None:
        summary["supadata"] = supadata_budget.finish()
    if webdl_budget is not None:
        summary["webdl"] = webdl_budget.finish()
    if proxy_pool is not None:
        summary["proxy"] = {**proxy_info, **proxy_pool.summary()}
    if apify_budget is not None and "apify_progress" in summary:
        apify_info = summary.get("apify") or {}
        summary["apify_progress"].update(
            {
                "runs_spent": int(apify_info.get("runs_spent") or 0),
                "runs_cap": int(apify_info.get("max_runs") or apify_max_runs),
                "monthly_remaining": apify_info.get("monthly_remaining"),
                "estimated_cost_usd": apify_info.get("estimated_cost_usd"),
            }
        )
    summary["totals"] = _base_summary("backfill", started_at, params, stats, notes)["totals"]
    save_catalog(catalog_path(data_dir), catalog)
    progress = summary.get("apify_progress") or {}
    deferred = None
    if progress.get("remaining_backlog") and progress.get("remaining_reason"):
        deferred = {
            "reason": progress["remaining_reason"],
            "stop_kind": progress.get("stop_kind") or "",
            "remaining_backlog": progress["remaining_backlog"],
            "remaining_by_channel": progress.get("remaining_by_channel") or {},
            "scope": "promoted channels" if apify_promoted_only else "selected channels",
            "recorded_at": utcnow_iso(),
        }
    write_whisper_queue(data_dir, catalog, deferred=deferred)
    manifest = build_manifest(data_dir, all_channels, last_run=summary)
    save_manifest(data_dir, manifest)
    log(format_summary(summary, {ch.id: ch.name for ch in channels}))
    return summary, exit_code


# --------------------------------------------------------------------------- explicit video IDs


def run_fetch_ids(
    video_ids: list[str],
    *,
    data_dir: str | Path | None = None,
    channels_file: str | Path | None = None,
    channel_spec: str | None = None,
    max_transcripts: int = DEFAULT_MAX_TRANSCRIPTS,
    source: str = "auto",
    whisper: bool = False,
    whisper_max: int = WHISPER_MAX_PER_RUN,
    tubealfred_max_credits: int = 0,
    tubealfred_monthly_cap: int = TUBEALFRED_DEFAULT_MONTHLY_CAP,
    tubealfred_api_key: str | None = None,
    apify_max_runs: int = 0,
    apify_monthly_cap: int = APIFY_DEFAULT_MONTHLY_CAP,
    apify_api_key: str | None = None,
    supadata_max_credits: int = 0,
    supadata_monthly_cap: int = SUPADATA_DEFAULT_MONTHLY_CAP,
    supadata_api_key: str | None = None,
    webdl_max_requests: int = 0,
    webdl_monthly_cap: int = WEBDL_DEFAULT_MONTHLY_CAP,
    webdl_api_key: str | None = None,
    proxy_max_tries: int = PROXY_MAX_TRIES_DEFAULT,
    proxy_pool_size: int = PROXY_POOL_SIZE_DEFAULT,
    sleep_min: float = SLEEP_MIN_SECONDS,
    sleep_max: float = SLEEP_MAX_SECONDS,
    max_retries: int = MAX_RETRIES,
    upgrade_on_fail: bool = False,
    ytdlp_bin: str | None = None,
    log: Logger = print,
) -> tuple[dict, int]:
    """Fetch transcripts for explicit video IDs (catalog rows are filled in)."""
    data_dir = Path(data_dir) if data_dir else default_data_dir()
    all_channels = load_channels(channels_file or default_channels_file())
    by_id = {ch.id: ch for ch in all_channels}
    selected = select_channels(all_channels, channel_spec) if channel_spec else []
    started_at = utcnow_iso()
    stats = {ch.id: _new_channel_stats() for ch in all_channels}
    notes: list[str] = []
    catalog = load_catalog(catalog_path(data_dir))

    ordered: list[str] = []
    for vid in video_ids:
        vid = vid.strip()
        if vid and vid not in ordered:
            ordered.append(vid)

    resolved: list[tuple[str, Channel]] = []
    missing: list[str] = []
    for vid in ordered:
        row = catalog.get(vid)
        ch = by_id.get((row or {}).get("channel_id") or "")
        if ch is None and len(selected) == 1:
            ch = selected[0]
        if ch is None:
            missing.append(vid)
        else:
            resolved.append((vid, ch))
    if missing:
        raise ValueError(
            "Cannot resolve channel for video(s): "
            + ", ".join(missing)
            + ". Pass --channel <channel> or run backfill/monitor for catalog videos."
        )

    summary = _base_summary(
        "fetch",
        started_at,
        {
            "video_ids": len(ordered),
            "max_transcripts": max_transcripts,
            "source": source,
            "whisper": whisper,
            "tubealfred_max_credits": tubealfred_max_credits,
            "tubealfred_monthly_cap": tubealfred_monthly_cap,
            "apify_max_runs": apify_max_runs,
            "apify_monthly_cap": apify_monthly_cap,
            "supadata_max_credits": supadata_max_credits,
            "supadata_monthly_cap": supadata_monthly_cap,
            "webdl_max_requests": webdl_max_requests,
            "webdl_monthly_cap": webdl_monthly_cap,
            "proxy_max_tries": proxy_max_tries,
            "proxy_pool_size": proxy_pool_size,
        },
        stats,
        notes,
    )
    exit_code = 0
    sources = _setup_paid_sources(
        data_dir,
        source=source,
        tubealfred_max_credits=tubealfred_max_credits,
        tubealfred_monthly_cap=tubealfred_monthly_cap,
        tubealfred_api_key=tubealfred_api_key,
        apify_max_runs=apify_max_runs,
        apify_monthly_cap=apify_monthly_cap,
        apify_api_key=apify_api_key,
        supadata_max_credits=supadata_max_credits,
        supadata_monthly_cap=supadata_monthly_cap,
        supadata_api_key=supadata_api_key,
        webdl_max_requests=webdl_max_requests,
        webdl_monthly_cap=webdl_monthly_cap,
        webdl_api_key=webdl_api_key,
        proxy_max_tries=proxy_max_tries,
        proxy_pool_size=proxy_pool_size,
        log=log,
    )
    tubealfred_client, tubealfred_budget, ta_info = sources["tubealfred"]
    apify_client, apify_budget, apify_info = sources["apify"]
    supadata_client, supadata_budget, supadata_info = sources["supadata"]
    webdl_client, webdl_budget, webdl_info = sources["webdl"]
    proxy_pool, proxy_info = sources["proxy"]
    notes.extend(sources["notes"])
    summary["tubealfred"] = ta_info
    summary["apify"] = apify_info
    summary["supadata"] = supadata_info
    summary["webdl"] = webdl_info
    summary["proxy"] = proxy_info
    if resolved and not sources["transcripts_off"]:
        client = _make_client(
            ytdlp_bin=ytdlp_bin,
            sleep_min=sleep_min,
            sleep_max=sleep_max,
            max_retries=max_retries,
            upgrade_on_fail=upgrade_on_fail,
            log=log,
        )
        fetcher = Fetcher(
            data_dir,
            client,
            catalog,
            load_transcript_index(data_dir),
            stats,
            source=source,
            whisper=whisper,
            whisper_max=whisper_max,
            tubealfred=tubealfred_client,
            tubealfred_budget=tubealfred_budget,
            apify=apify_client,
            apify_budget=apify_budget,
            supadata=supadata_client,
            supadata_budget=supadata_budget,
            webdl=webdl_client,
            webdl_budget=webdl_budget,
            proxy_pool=proxy_pool,
            log=log,
        )
        _process_candidates(fetcher, resolved, source=source, max_attempts=max_transcripts, stats=stats, log=log)
        catalog = fetcher.catalog
        summary["whisper_used"] = fetcher.whisper_used
        summary["whisper_error"] = fetcher.whisper_error or None
        summary["blocked"] = fetcher.stop_kind == "blocked"
        summary["rate_limited"] = fetcher.stop_kind == "rate_limited"
        summary["stop_kind"] = fetcher.stop_kind
        summary["stop_reason"] = fetcher.stop_reason
        exit_code = _fetcher_exit_code(fetcher)
    if tubealfred_budget is not None:
        summary["tubealfred"] = tubealfred_budget.finish()
    if apify_budget is not None:
        summary["apify"] = apify_budget.finish()
        prune_apify_cache(data_dir, catalog)
    if supadata_budget is not None:
        summary["supadata"] = supadata_budget.finish()
    if webdl_budget is not None:
        summary["webdl"] = webdl_budget.finish()
    if proxy_pool is not None:
        summary["proxy"] = {**proxy_info, **proxy_pool.summary()}
    summary["totals"] = _base_summary("fetch", started_at, {}, stats, notes)["totals"]
    save_catalog(catalog_path(data_dir), catalog)
    manifest = build_manifest(data_dir, all_channels, last_run=summary)
    save_manifest(data_dir, manifest)
    log(format_summary(summary, {ch.id: ch.name for ch in all_channels}))
    return summary, exit_code
