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
    BLOCKED_THRESHOLD,
    DEFAULT_MAX_LIST,
    DEFAULT_MAX_TRANSCRIPTS,
    DEFAULT_MONITOR_MAX_TRANSCRIPTS,
    FAILURE_THRESHOLD,
    MAX_RETRIES,
    SLEEP_MAX_SECONDS,
    SLEEP_MIN_SECONDS,
    TUBEALFRED_DEFAULT_MONTHLY_CAP,
    WHISPER_COMPUTE_TYPE,
    WHISPER_MAX_PER_RUN,
    WHISPER_MODEL,
    YTDLP_PINNED_VERSION,
    default_channels_file,
    default_data_dir,
)
from .manifest import build_manifest, load_uploads_cache, save_manifest, save_uploads_cache
from .rss import fetch_channel_rss
from .storage import load_transcript_index, upsert_transcript
from .transcript import build_transcript_row, select_track_from_metadata
from .tubealfred import (
    LANGS_FOR_REQUEST,
    SOURCES as TUBEALFRED_SOURCES,
    STOP_KINDS as TUBEALFRED_STOP_KINDS,
    TUBEALFRED_API_KEY_ENV,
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


def _new_channel_stats() -> dict:
    return {
        "rss_entries": 0,
        "rss_new": 0,
        "uploads_listed": 0,
        "transcripts_new": 0,
        "manual": 0,
        "auto": 0,
        "whisper": 0,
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


def rss_row_to_catalog(rss_row: dict, channel: Channel) -> dict:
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
        "updated_at": utcnow_iso(),
    }


def _is_older_than(published_at: str | None, cutoff) -> bool:
    if cutoff is None or not published_at:
        return False
    dt = parse_utc(published_at)
    return bool(dt is not None and dt < cutoff)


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
        blocked_threshold: int = BLOCKED_THRESHOLD,
        failure_threshold: int = FAILURE_THRESHOLD,
        log: Logger = print,
    ):
        self.data_dir = Path(data_dir)
        self.client = client
        self.catalog = catalog
        self.transcript_index = transcript_index
        self.stats = stats
        self.source = source if source in TUBEALFRED_SOURCES else "auto"
        self.whisper_active = (bool(whisper) or self.source == "whisper") and self.source != "tubealfred"
        self.whisper_enabled = self.whisper_active
        self.whisper_remaining = max(0, int(whisper_max)) if self.whisper_active else 0
        self.whisper_used = 0
        self.whisper_model = whisper_model
        self.whisper_compute_type = whisper_compute_type
        self.whisper_broken = False
        self.whisper_error = ""
        self.blocked_threshold = max(1, int(blocked_threshold))
        self.failure_threshold = max(1, int(failure_threshold))
        self.consecutive_blocks = 0
        self.consecutive_failures = 0
        self.last_block_message = ""
        self.stopped = False
        self.stop_kind = ""
        self.stop_reason = ""
        self.log = log
        uses_tubealfred = self.source in ("auto", "tubealfred")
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
                    "updated_at": utcnow_iso(),
                }
            ]
        )
        self.log(f"[failed:{kind or 'error'}] {channel.name} | {video_id}: {str(message)[:220]}")
        if self.consecutive_failures >= self.failure_threshold:
            self.stopped = True
            self.stop_kind = "failures"
            self.stop_reason = f"Stopped after {self.consecutive_failures} consecutive failures ({str(message)[:160]})"
        return "failed"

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
        if self.source != "auto" or self.tubealfred is None:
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

    # ------------------------------------------------------------------ processing
    def process_video(self, video_id: str, channel: Channel, *, cutoff=None) -> str:
        """Fetch transcript for one video.

        Returns one of: 'transcript', 'unavailable', 'old', 'cached', 'failed',
        'blocked', 'rate_limited', 'needs_metadata', 'credits'.
        """
        stats = self.stats_for(channel.id)
        row = self.catalog.get(video_id)

        if video_id in self.transcript_index or (row and row.get("transcript_status") == "ok"):
            stats["skipped_cached"] += 1
            return "cached"

        can_whisper = self.whisper_active and self.whisper_remaining > 0 and not self.whisper_broken
        terminal_no_captions = bool(
            row and row.get("transcript_status") == "unavailable" and row.get("transcript_reason") == "no_captions"
        )
        if terminal_no_captions and not can_whisper:
            # Terminal no_captions state (TubeAlfred): never spend a request on it again.
            stats["skipped_cached"] += 1
            return "cached"

        if self.source == "tubealfred":
            return self._process_tubealfred_only(video_id, channel, row, stats, cutoff=cutoff)

        whisper_only = self.source == "whisper" or bool(
            row and row.get("transcript_status") == "unavailable" and can_whisper
        )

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
                            "language": track["language"],
                            "fetched_at": fetched_at,
                            "updated_at": fetched_at,
                        }
                    ]
                )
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
        self._merge(
            [
                {
                    "video_id": video_id,
                    "channel_id": channel.id,
                    "channel_name": row.get("channel_name") or channel.name,
                    "transcript_status": "unavailable",
                    "updated_at": fetched_at,
                }
            ]
        )
        stats["no_captions"] += 1
        title = str(row.get("title") or "")[:70]
        self.log(f"[no-captions] {channel.name} | {video_id} | {title}")
        return "unavailable"

    def _whisper_video(self, video_id: str, channel: Channel, row: dict, stats: dict, *, first_request: bool) -> str | None:
        if first_request:
            self.client.sleep_between_videos()
        else:
            self.client.sleep_short()
        workdir = tempfile.mkdtemp(prefix="yt-audio-")
        try:
            audio_path = self.client.download_audio(video_id, workdir)
            result = transcribe_audio(
                audio_path,
                workdir,
                model_name=self.whisper_model,
                compute_type=self.whisper_compute_type,
                language_hint=channel.lang or None,
                channel_lang=channel.lang or None,
                log=self.log,
            )
        except YtdlpError as exc:
            return self._handle_error(exc, video_id, channel, stats, stage="audio")
        except WhisperError as exc:
            self.whisper_broken = True
            self.whisper_error = str(exc)
            self.log(f"[whisper] disabled for this run: {exc}")
            return self._record_failure(str(exc), video_id, channel, stats, kind="whisper")
        except Exception as exc:  # noqa: BLE001
            return self._record_failure(f"whisper error: {exc}", video_id, channel, stats, kind="whisper")
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

        if not result.get("text") or not result.get("segments"):
            return None

        fetched_at = utcnow_iso()
        language = result.get("language") or channel.lang or None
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
            fetched_at=fetched_at,
            text=result["text"],
            segments=result["segments"],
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
                    "language": language,
                    "fetched_at": fetched_at,
                    "updated_at": fetched_at,
                }
            ]
        )
        self.whisper_remaining -= 1
        self.whisper_used += 1
        stats["transcripts_new"] += 1
        stats["whisper"] += 1
        self.consecutive_failures = 0
        self.log(f"[ok] {channel.name} | {video_id} | whisper | {language} | {len(result['text'])} chars")
        return "transcript"


# --------------------------------------------------------------------------- summary


def _base_summary(command: str, started_at: str, params: dict, stats: dict[str, dict], notes: list[str]) -> dict:
    total_keys = (
        "transcripts_new", "manual", "auto", "whisper", "tubealfred_transcripts", "tubealfred_no_captions",
        "tubealfred_errors", "no_captions", "unavailable_videos", "failed", "blocked_errors", "rate_limited_errors",
        "attempts", "rss_new",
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
            "(manual {m}, auto {a}, whisper {w}) | no-captions {nc} | failed {f} | blocked {b} | "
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


def _fetcher_exit_code(fetcher: Fetcher) -> int:
    """Exit 3 = stopped early by a YouTube block / rate limit / failure streak (data saved).

    A planned stop (TubeAlfred credit budget reached) or a TubeAlfred auth/wallet
    stop keeps exit code 0 so the workflow stays green and the summary explains it.
    """
    if not fetcher.stopped:
        return 0
    if fetcher.stop_kind == "credits" or fetcher.stop_kind.startswith("tubealfred_"):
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
        incoming = [rss_row_to_catalog(r, ch) for r in rows if r.get("video_id")]
        existing_ids = set(catalog.keys())
        catalog, added = merge_catalog(catalog, incoming)
        ch_stats["rss_new"] = len(added)
        added_set = set(added)
        for row in incoming:
            if row["video_id"] in added_set and row["video_id"] not in existing_ids:
                new_rows.append(row)
        log(f"[rss] {ch.name}: {len(rows)} entries, {len(added)} new")
        time.sleep(0.3)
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
    tubealfred_max_credits: int = 0,
    tubealfred_monthly_cap: int = TUBEALFRED_DEFAULT_MONTHLY_CAP,
    tubealfred_api_key: str | None = None,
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
        {"channel": channel_spec, "fetch": fetch, "max_transcripts": max_transcripts, "whisper": whisper, "source": source, "tubealfred_max_credits": tubealfred_max_credits},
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
        tubealfred_client, tubealfred_budget, ta_info = _setup_tubealfred(
            data_dir,
            source=source,
            max_credits=tubealfred_max_credits,
            monthly_cap=tubealfred_monthly_cap,
            api_key=tubealfred_api_key,
            log=log,
        )
        summary["tubealfred"] = ta_info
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

        attempts = 0
        for vid, ch in candidates:
            if fetcher.stopped or attempts >= max_transcripts:
                break
            outcome = fetcher.process_video(vid, ch, cutoff=None)
            if outcome in ("transcript", "unavailable", "failed"):
                attempts += 1
                stats[ch.id]["attempts"] += 1
        catalog = fetcher.catalog
        summary["whisper_used"] = fetcher.whisper_used
        summary["whisper_error"] = fetcher.whisper_error or None
        summary["blocked"] = fetcher.stop_kind == "blocked"
        summary["rate_limited"] = fetcher.stop_kind == "rate_limited"
        summary["stop_kind"] = fetcher.stop_kind
        summary["stop_reason"] = fetcher.stop_reason
        summary["tubealfred"] = tubealfred_budget.finish() if tubealfred_budget is not None else ta_info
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
) -> tuple[int, dict | None, bool]:
    """Advance through uploads skipping finished rows. Returns (cursor, entry, done)."""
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
        if status == "unavailable":
            if _is_older_than((row or {}).get("published_at"), cutoff):
                return cursor, None, True
            if whisper_allowed:
                return cursor, entry, False
            continue
        return cursor, entry, False
    return cursor, None, True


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
    whisper_max: int = WHISPER_MAX_PER_RUN,
    tubealfred_max_credits: int = 0,
    tubealfred_monthly_cap: int = TUBEALFRED_DEFAULT_MONTHLY_CAP,
    tubealfred_api_key: str | None = None,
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
    stats = {ch.id: _new_channel_stats() for ch in channels}
    notes: list[str] = []

    catalog = load_catalog(catalog_path(data_dir))
    catalog, rss_new_rows = _seed_rss(channels, catalog, stats, notes, log)
    log(f"[backfill] window: last {months} months (cutoff {to_utc_iso(cutoff)}) | channels: {len(channels)} | rss new: {len(rss_new_rows)}")

    params = {
        "channel": channel_spec,
        "months": months,
        "max_transcripts": max_transcripts,
        "max_list": max_list,
        "source": source,
        "whisper": whisper,
        "whisper_max": whisper_max,
        "tubealfred_max_credits": tubealfred_max_credits,
        "tubealfred_monthly_cap": tubealfred_monthly_cap,
        "cutoff": to_utc_iso(cutoff),
    }
    summary = _base_summary("backfill", started_at, params, stats, notes)
    exit_code = 0

    if dry_run:
        summary["tubealfred"] = {"enabled": False, "source": source, "disabled_reason": "dry-run"}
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
    listings: dict[str, list[dict]] = {}
    for ch in channels:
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
        source = "cache"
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
            source = "yt-dlp"
            save_uploads_cache(data_dir, ch.id, ch.name, uploads, limit=max_list)
            time.sleep(1.5)
        listings[ch.id] = uploads
        stats[ch.id]["uploads_listed"] = len(uploads)
        log(f"[list] {ch.name}: {len(uploads)} uploads ({source})")

    # Phase 2: round-robin over channels; resolve dates via metadata and fetch transcripts.
    tubealfred_client, tubealfred_budget, ta_info = _setup_tubealfred(
        data_dir,
        source=source,
        max_credits=tubealfred_max_credits,
        monthly_cap=tubealfred_monthly_cap,
        api_key=tubealfred_api_key,
        log=log,
    )
    summary["tubealfred"] = ta_info
    transcripts_off = skip_transcripts or (source == "tubealfred" and tubealfred_client is None)
    if source == "tubealfred" and tubealfred_client is None:
        notes.append(f"TubeAlfred source skipped: {ta_info.get('disabled_reason')}")
        log(f"[tubealfred] source skipped: {ta_info.get('disabled_reason')}")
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
            log=log,
        )
        cursors = {ch.id: 0 for ch in channels}
        done = {ch.id: ch.id not in listings for ch in channels}
        attempts = 0

        while not fetcher.stopped and attempts < max_transcripts:
            active = [ch for ch in channels if not done.get(ch.id)]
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
                whisper_allowed = fetcher.whisper_active and fetcher.whisper_remaining > 0 and not fetcher.whisper_broken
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
        summary["blocked"] = fetcher.stop_kind == "blocked"
        summary["rate_limited"] = fetcher.stop_kind == "rate_limited"
        summary["stop_kind"] = fetcher.stop_kind
        summary["stop_reason"] = fetcher.stop_reason
        exit_code = _fetcher_exit_code(fetcher)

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
                if row and row.get("transcript_status") == "unavailable" and not (fetcher.whisper_active and not fetcher.whisper_broken):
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
    summary["totals"] = _base_summary("backfill", started_at, params, stats, notes)["totals"]
    save_catalog(catalog_path(data_dir), catalog)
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
        },
        stats,
        notes,
    )
    exit_code = 0
    tubealfred_client, tubealfred_budget, ta_info = _setup_tubealfred(
        data_dir,
        source=source,
        max_credits=tubealfred_max_credits,
        monthly_cap=tubealfred_monthly_cap,
        api_key=tubealfred_api_key,
        log=log,
    )
    summary["tubealfred"] = ta_info
    if source == "tubealfred" and tubealfred_client is None:
        notes.append(f"TubeAlfred source skipped: {ta_info.get('disabled_reason')}")
        log(f"[tubealfred] source skipped: {ta_info.get('disabled_reason')}")
    if resolved and not (source == "tubealfred" and tubealfred_client is None):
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
            log=log,
        )
        attempts = 0
        for vid, ch in resolved:
            if fetcher.stopped or attempts >= max_transcripts:
                break
            outcome = fetcher.process_video(vid, ch, cutoff=None)
            if outcome in ("transcript", "unavailable", "failed"):
                attempts += 1
                stats[ch.id]["attempts"] += 1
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
    summary["totals"] = _base_summary("fetch", started_at, {}, stats, notes)["totals"]
    save_catalog(catalog_path(data_dir), catalog)
    manifest = build_manifest(data_dir, all_channels, last_run=summary)
    save_manifest(data_dir, manifest)
    log(format_summary(summary, {ch.id: ch.name for ch in all_channels}))
    return summary, exit_code
