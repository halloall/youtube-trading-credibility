"""Manual audio intake: transcribe one local MP3/M4A for a catalog video.

The owner downloads captioned-off queue videos by hand as MP3 or M4A files.
This module turns those local files into a normal stored transcript:

- uses the same faster-whisper model and decode settings as the workflow
  (``small`` model by default, CPU int8, VAD on, beam 1, no conditioning on
  previous text, no-speech threshold 0.5, one worker thread per CPU);
- accepts one or more audio parts in order and joins them into one transcript
  with segment times shifted by the duration of the earlier parts;
- writes the transcript JSON in the same schema and at the same path as normal
  intake (``data/youtube/transcripts/<channel_id>/<YYYY-MM>.jsonl``);
- runs the usual checks: MP3/M4A header and size, ffprobe duration against the
  catalog duration (max(30 s, 15 %)), non-empty text and segments, and the
  stored-transcript quality flags (empty, too_short, truncated, repetitive);
- skips a video that already has a transcript and leaves it untouched;
- updates the catalog row, ``whisper_queue.json``, ``whisper_status.json``
  queue size and ``manifest.json`` so the queue count stays correct;
- deletes the audio files after the transcript is stored (unless
  ``--keep-audio``), so the repository stays small.
"""

from __future__ import annotations

import json
import shutil
import tempfile
import time
from pathlib import Path
from typing import Callable, Sequence

from .catalog import catalog_path, load_catalog, normalize_catalog_row, save_catalog
from .channels import Channel, load_channels
from .constants import (
    PREFERRED_LANGUAGES,
    PROXY_DURATION_MARGIN_RATIO,
    PROXY_DURATION_MARGIN_SECONDS,
    WHISPER_COMPUTE_TYPE,
    WHISPER_MODEL,
    default_channels_file,
    default_data_dir,
)
from .manifest import build_manifest, manifest_path, save_manifest
from .proxy_pool import media_duration_seconds
from .quality import analyze_transcript
from .report import (
    read_whisper_status,
    whisper_effective_seconds,
    whisper_work_rows,
    write_whisper_queue,
    write_whisper_status,
)
from .storage import load_transcript_index, upsert_transcript
from .transcript import build_transcript_row, normalize_language
from .util import utcnow_iso
from .whisper import transcribe_audio

AUDIO_SUFFIXES = (".mp3", ".m4a")
MIN_AUDIO_BYTES = 1024
TRANSCRIPT_REASON = "generated_from_audio"


class AudioIntakeError(RuntimeError):
    """A manual audio intake check or transcription failed."""


def _check_header(path: Path) -> tuple[bool, str]:
    with path.open("rb") as fh:
        head = fh.read(16)
    suffix = path.suffix.lower()
    if suffix == ".m4a":
        if b"ftyp" not in head:
            return False, "missing ftyp header (not an M4A file)"
        return True, "ok"
    if suffix == ".mp3":
        if head.startswith(b"ID3") or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
            return True, "ok"
        return False, "missing MP3 header (no ID3 tag and no frame sync)"
    return False, f"unsupported audio type {suffix or '(none)'} (need .mp3 or .m4a)"


def verify_audio_part(
    path: str | Path,
    *,
    duration_probe: Callable[[str | Path], float | None] | None = None,
    min_bytes: int = MIN_AUDIO_BYTES,
) -> tuple[bool, str, float | None]:
    """Check one manual audio file: exists, .mp3/.m4a, header, size and ffprobe duration."""
    file_path = Path(path)
    if not file_path.is_file():
        return False, "missing file", None
    suffix = file_path.suffix.lower()
    if suffix not in AUDIO_SUFFIXES:
        return False, f"unsupported audio type {suffix or '(none)'} (need .mp3 or .m4a)", None
    size = file_path.stat().st_size
    if size <= int(min_bytes):
        return False, f"file too small ({size} bytes <= {int(min_bytes)})", None
    ok, reason = _check_header(file_path)
    if not ok:
        return False, reason, None
    probe = duration_probe or media_duration_seconds
    duration: float | None = None
    try:
        duration = probe(file_path)
    except Exception:  # noqa: BLE001 - an unreadable probe is reported below by whisper/ffmpeg
        duration = None
    if duration is not None:
        duration = float(duration) if float(duration) > 0 else None
    return True, "ok", duration


def _resolve_channels_file(data_dir: Path, channels_file: str | Path | None) -> Path | None:
    if channels_file:
        return Path(channels_file)
    local = data_dir / "channels.yaml"
    if local.is_file():
        return local
    default = default_channels_file()
    if default.is_file():
        return default
    return None


def _channel_language(
    data_dir: Path, channels_file: str | Path | None, channel_id: str | None
) -> tuple[str | None, Path | None, list[Channel]]:
    path = _resolve_channels_file(data_dir, channels_file)
    if path is None:
        return None, None, []
    try:
        channels = load_channels(path)
    except Exception:  # noqa: BLE001 - missing/invalid channel file is not fatal for one video
        return None, path, []
    channel = next((ch for ch in channels if ch.id == channel_id), None)
    return (channel.lang or None if channel else None), path, channels


def _duration_margin(expected: float) -> float:
    return max(PROXY_DURATION_MARGIN_SECONDS, float(expected) * PROXY_DURATION_MARGIN_RATIO)


def transcribe_video(
    video_id: str,
    audio_files: Sequence[str | Path],
    *,
    data_dir: str | Path | None = None,
    channels_file: str | Path | None = None,
    model_name: str = WHISPER_MODEL,
    language: str | None = None,
    allow_partial: bool = False,
    keep_audio: bool = False,
    log: Callable[[str], None] = print,
    duration_probe: Callable[[str | Path], float | None] | None = None,
    transcribe_fn: Callable[..., dict] | None = None,
    now: str | None = None,
) -> dict:
    """Transcribe local audio file(s) for one catalog video and store the transcript."""
    data_path = Path(data_dir) if data_dir else default_data_dir()
    video_id = str(video_id or "").strip()
    if not video_id:
        raise AudioIntakeError("video id is empty")
    catalog = load_catalog(catalog_path(data_path))
    row = catalog.get(video_id)
    if row is None:
        raise AudioIntakeError(f"video id {video_id!r} is not in {catalog_path(data_path)}")

    index = load_transcript_index(data_path)
    if video_id in index or row.get("transcript_status") == "ok":
        existing = index.get(video_id) or {}
        queue_size = len(whisper_work_rows(catalog))
        source = existing.get("transcript_source") or row.get("transcript_source")
        lang = existing.get("language") or row.get("language")
        log(
            f"[intake] skip {video_id}: already has a transcript "
            f"(source={source}, language={lang}); nothing changed (queue {queue_size})"
        )
        return {
            "status": "skipped",
            "video_id": video_id,
            "reason": "already_has_transcript",
            "transcript_source": source,
            "language": lang,
            "queue_before": queue_size,
            "queue_after": queue_size,
        }

    if not audio_files:
        raise AudioIntakeError("no audio file given (use --audio <file.mp3|.m4a>, repeat for parts)")

    channel_lang, _channels_path, channels = _channel_language(data_path, channels_file, row.get("channel_id"))
    requested = str(language or "").strip()
    if requested.casefold() in ("", "auto", "default"):
        chosen = normalize_language(channel_lang) if channel_lang else None
    else:
        chosen = normalize_language(requested)
    if chosen and chosen not in PREFERRED_LANGUAGES:
        raise AudioIntakeError(
            f"unsupported language {language!r}; use auto, en, zh-Hans or zh-Hant"
        )
    if chosen and chosen != channel_lang:
        # Keep the stored language and whisper hint consistent with the explicit option.
        channel_lang = chosen

    probe = duration_probe or media_duration_seconds
    parts = [Path(p) for p in audio_files]
    probed_durations: list[float | None] = []
    audio_bytes = 0
    for part in parts:
        ok, reason, duration = verify_audio_part(part, duration_probe=probe)
        if not ok:
            raise AudioIntakeError(f"audio check failed for {part}: {reason}")
        probed_durations.append(duration)
        audio_bytes += part.stat().st_size
        size_kb = part.stat().st_size / 1024.0
        dur_text = f"{duration:.1f}s" if duration is not None else "duration unknown"
        log(f"[intake] audio ok: {part} ({size_kb:.1f} KiB, {dur_text})")

    expected_duration: float | None = None
    raw_duration = row.get("duration")
    if isinstance(raw_duration, (int, float)) and not isinstance(raw_duration, bool) and float(raw_duration) > 0:
        expected_duration = float(raw_duration)
    partial = False
    if expected_duration is not None and all(d is not None for d in probed_durations):
        total_probed = sum(float(d) for d in probed_durations if d is not None)
        margin = _duration_margin(expected_duration)
        diff = total_probed - expected_duration
        if abs(diff) > margin:
            if allow_partial and diff < 0:
                partial = True
                log(
                    f"[intake] audio is shorter than the catalog video "
                    f"({total_probed:.1f}s vs {expected_duration:.0f}s); allowed by --allow-partial, "
                    "transcript will be marked partial"
                )
            else:
                raise AudioIntakeError(
                    f"audio duration {total_probed:.1f}s does not match catalog "
                    f"{expected_duration:.0f}s (allowed difference {margin:.0f}s); "
                    "check the file or use --allow-partial for shorter audio"
                )

    workdir = Path(tempfile.mkdtemp(prefix=f"audio-intake-{video_id}-"))
    transcribe = transcribe_fn or transcribe_audio
    segments: list[dict] = []
    texts: list[str] = []
    offset = 0.0
    detected_language: str | None = None
    started_wall = time.monotonic()
    try:
        for part_index, part in enumerate(parts, 1):
            part_started = time.monotonic()
            log(
                f"[intake] part {part_index}/{len(parts)}: transcribing {part.name} "
                f"(model={model_name}, compute={WHISPER_COMPUTE_TYPE}, language={chosen or 'auto'})"
            )
            try:
                result = transcribe(
                    part,
                    workdir,
                    model_name=model_name,
                    compute_type=WHISPER_COMPUTE_TYPE,
                    language_hint=chosen,
                    channel_lang=chosen,
                    log=log,
                )
            except AudioIntakeError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise AudioIntakeError(f"transcription failed for {part}: {exc}") from exc
            part_segments = result.get("segments") or []
            part_text = str(result.get("text") or "").strip()
            part_duration = probed_durations[part_index - 1]
            if part_duration is None:
                transcribed = result.get("transcribed_seconds")
                if isinstance(transcribed, (int, float)) and float(transcribed) > 0:
                    part_duration = float(transcribed)
                elif part_segments:
                    part_duration = max(float(seg.get("end") or 0) for seg in part_segments)
                else:
                    part_duration = 0.0
            for seg in part_segments:
                segments.append(
                    {
                        "start": round(offset + float(seg.get("start") or 0), 3),
                        "end": round(offset + float(seg.get("end") or 0), 3),
                        "text": str(seg.get("text") or "").strip(),
                    }
                )
            if part_text:
                texts.append(part_text)
            if detected_language is None and result.get("language"):
                detected_language = str(result["language"])
            if result.get("partial"):
                partial = True
            offset += float(part_duration)
            log(
                f"[intake] part {part_index}/{len(parts)} done: {len(part_text)} chars, "
                f"{len(part_segments)} segments, {time.monotonic() - part_started:.1f}s wall, "
                f"offset {offset:.1f}s"
            )
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    text = " ".join(texts).strip()
    if not text or not segments:
        raise AudioIntakeError(
            "whisper found no speech in the audio; transcript not stored and queue unchanged"
        )
    total_transcribed = round(offset, 3) if offset > 0 else None
    language_result = detected_language or chosen or (row.get("language") or None)
    fetched_at = now or utcnow_iso()
    transcript_row = build_transcript_row(
        video_id=video_id,
        channel_id=row.get("channel_id") or "",
        channel_name=row.get("channel_name") or "",
        title=row.get("title") or "",
        published_at=row.get("published_at"),
        duration=row.get("duration"),
        url=row.get("url"),
        description=row.get("description"),
        language=language_result,
        transcript_source="whisper",
        transcript_reason=TRANSCRIPT_REASON,
        fetched_at=fetched_at,
        text=text,
        segments=segments,
        partial=partial,
        transcribed_seconds=total_transcribed,
    )
    quality = analyze_transcript(
        transcript_row,
        fallback_duration=expected_duration,
    )
    log(
        f"[intake] checks: quality={quality['quality']} "
        f"flags={','.join(quality['flags']) or 'none'} chars={quality['chars']} "
        f"words={quality['words']} language={language_result} audio={offset:.1f}s "
        f"partial={partial} wall={time.monotonic() - started_wall:.1f}s"
    )

    queue_before = len(whisper_work_rows(catalog))
    transcript_file = upsert_transcript(data_path, transcript_row)
    updated_row = dict(row)
    updated_row.update(
        {
            "transcript_status": "ok",
            "transcript_source": "whisper",
            "transcript_reason": TRANSCRIPT_REASON,
            "transcript_error": None,
            "language": language_result,
            "route": None,
            "fetched_at": fetched_at,
            "updated_at": fetched_at,
        }
    )
    catalog[video_id] = normalize_catalog_row(updated_row)
    save_catalog(catalog_path(data_path), catalog)
    saved_catalog = load_catalog(catalog_path(data_path))
    write_whisper_queue(data_path, saved_catalog)
    queue_after = len(whisper_work_rows(saved_catalog))

    status = read_whisper_status(data_path)
    if status:
        remaining_eff = sum(
            float(whisper_effective_seconds(r) or 0) for r in whisper_work_rows(saved_catalog)
        )
        status["queue_size"] = queue_after
        status["remaining_effective_minutes"] = round(remaining_eff / 60.0, 1)
        write_whisper_status(data_path, status)

    manifest_file = manifest_path(data_path)
    existing_last_run = None
    if manifest_file.is_file():
        try:
            existing_manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
            if isinstance(existing_manifest, dict):
                existing_last_run = existing_manifest.get("last_run")
        except (OSError, ValueError):
            existing_last_run = None
    manifest = build_manifest(data_path, channels, last_run=existing_last_run)
    save_manifest(data_path, manifest)

    audio_deleted: list[str] = []
    if keep_audio:
        log("[intake] audio kept (--keep-audio)")
    else:
        for part in parts:
            try:
                if part.exists():
                    part.unlink()
                    audio_deleted.append(str(part))
                    log(f"[intake] deleted audio {part}")
            except OSError as exc:
                log(f"[intake] warning: could not delete {part}: {exc}")

    log(
        f"[intake] stored {video_id}: {quality['chars']} chars, {len(segments)} segments, "
        f"language={language_result}; transcript {transcript_file}"
    )
    log(
        f"[intake] queue {queue_before} -> {queue_after} "
        "(catalog, whisper_queue.json, whisper_status.json and manifest.json updated)"
    )
    return {
        "status": "stored",
        "video_id": video_id,
        "transcript_path": str(transcript_file),
        "chars": quality["chars"],
        "words": quality["words"],
        "segments": len(segments),
        "language": language_result,
        "model": model_name,
        "compute_type": WHISPER_COMPUTE_TYPE,
        "audio_seconds": round(offset, 3),
        "audio_bytes": audio_bytes,
        "partial": partial,
        "transcribed_seconds": total_transcribed,
        "quality": quality["quality"],
        "flags": quality["flags"],
        "queue_before": queue_before,
        "queue_after": queue_after,
        "audio_deleted": audio_deleted,
        "elapsed_seconds": round(time.monotonic() - started_wall, 1),
    }
