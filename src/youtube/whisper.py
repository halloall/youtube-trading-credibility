"""Whisper fallback for videos without captions (faster-whisper, small, CPU int8).

This is opt-in: the runner only calls it when --whisper is set and the per-run
cap (--whisper-max) is not reached.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .constants import (
    WHISPER_BEAM_SIZE,
    WHISPER_COMPUTE_TYPE,
    WHISPER_CONDITION_ON_PREVIOUS_TEXT,
    WHISPER_MODEL,
    WHISPER_NO_SPEECH_THRESHOLD,
    WHISPER_VAD_FILTER,
)

_MODEL_CACHE: dict[tuple[str, str], object] = {}


class WhisperError(RuntimeError):
    pass


def resolve_ffmpeg() -> str:
    candidate = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg")
    if not candidate:
        raise WhisperError("ffmpeg not found (install ffmpeg or set FFMPEG_BIN)")
    return candidate


def extract_wav(
    audio_path: str | Path,
    wav_path: str | Path,
    *,
    max_seconds: float | None = None,
    start_seconds: float = 0.0,
) -> Path:
    """Convert any audio file (or a slice) to 16 kHz mono PCM WAV with ffmpeg.

    When ``max_seconds`` is set, at most that many seconds are kept; when
    ``start_seconds`` is set, decoding starts at that offset.
    """
    ffmpeg = resolve_ffmpeg()
    wav = Path(wav_path)
    wav.parent.mkdir(parents=True, exist_ok=True)
    start = max(0.0, float(start_seconds or 0.0))
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(audio_path)]
    if max_seconds is not None and float(max_seconds) > 0:
        cmd += ["-t", f"{float(max_seconds):.3f}"]
    cmd += ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0 or not wav.exists():
        raise WhisperError(f"ffmpeg failed for {audio_path}: {(proc.stderr or proc.stdout or '').strip()[:300]}")
    return wav


def get_model(
    model_name: str = WHISPER_MODEL,
    compute_type: str = WHISPER_COMPUTE_TYPE,
    cpu_threads: int | None = None,
):
    threads = int(cpu_threads) if cpu_threads else max(1, os.cpu_count() or 1)
    key = (model_name, compute_type, threads)
    if key not in _MODEL_CACHE:
        try:
            from faster_whisper import WhisperModel  # lazy import: heavy optional dependency
        except ImportError as exc:  # pragma: no cover - depends on environment
            raise WhisperError("faster-whisper is not installed; run: uv sync") from exc
        _MODEL_CACHE[key] = WhisperModel(
            model_name,
            device="cpu",
            compute_type=compute_type,
            cpu_threads=threads,
            num_workers=1,
        )
    return _MODEL_CACHE[key]


def transcribe_audio(
    audio_path: str | Path,
    workdir: str | Path,
    *,
    model_name: str = WHISPER_MODEL,
    compute_type: str = WHISPER_COMPUTE_TYPE,
    language_hint: str | None = None,
    channel_lang: str | None = None,
    max_seconds: float | None = None,
    start_seconds: float = 0.0,
    vad_filter: bool = WHISPER_VAD_FILTER,
    beam_size: int = WHISPER_BEAM_SIZE,
    condition_on_previous_text: bool = WHISPER_CONDITION_ON_PREVIOUS_TEXT,
    no_speech_threshold: float = WHISPER_NO_SPEECH_THRESHOLD,
    cpu_threads: int | None = None,
    log=None,
) -> dict:
    """Transcribe an audio file and return text, segments, language and timing flags.

    Defaults for the whisper backfill path: VAD on, greedy decode (beam 1),
    no conditioning on previous text, CPU int8, one worker thread per CPU, and
    a lower no-speech threshold so silent audio ends quickly.  When
    ``max_seconds`` is set, only the first part of the audio is decoded and the
    result is marked ``partial`` with ``transcribed_seconds``.
    """
    workdir = Path(workdir)
    clipped = max_seconds is not None and float(max_seconds) > 0
    start = max(0.0, float(start_seconds or 0.0))
    extract_kwargs: dict = {"max_seconds": float(max_seconds) if clipped else None}
    if start > 0:
        extract_kwargs["start_seconds"] = start
    wav = extract_wav(
        audio_path,
        workdir / (Path(audio_path).stem + ".16k.wav"),
        **extract_kwargs,
    )
    model = get_model(model_name, compute_type, cpu_threads)
    hint = None
    if language_hint in ("en", "zh-Hans", "zh-Hant"):
        hint = "zh" if language_hint.startswith("zh") else language_hint
    if log:
        log(
            f"[whisper] transcribing {Path(audio_path).name} "
            f"(model={model_name}, compute={compute_type}, hint={hint}, "
            f"threads={int(cpu_threads) if cpu_threads else max(1, os.cpu_count() or 1)}, "
            f"start={int(start) if start > 0 else 0}, "
            f"max_seconds={int(max_seconds) if clipped else 'full'})"
        )
    segments_iter, info = model.transcribe(
        str(wav),
        language=hint,
        vad_filter=bool(vad_filter),
        beam_size=int(beam_size),
        condition_on_previous_text=bool(condition_on_previous_text),
        no_speech_threshold=float(no_speech_threshold),
    )
    segments: list[dict] = []
    for seg in segments_iter:
        text = (seg.text or "").strip()
        if not text:
            continue
        segments.append(
            {
                "start": round(start + float(seg.start), 3),
                "end": round(start + float(seg.end), 3),
                "text": text,
            }
        )
    plain = " ".join(seg["text"] for seg in segments).strip()
    detected = str(getattr(info, "language", "") or hint or "")
    if detected == "zh" and channel_lang in ("zh-Hans", "zh-Hant"):
        detected = channel_lang
    detected = detected or (hint or "")
    info_duration = None
    try:
        raw_duration = getattr(info, "duration", None)
        if raw_duration is not None and float(raw_duration) > 0:
            info_duration = float(raw_duration)
    except (TypeError, ValueError):
        info_duration = None
    if info_duration is None and segments:
        info_duration = max(float(seg["end"]) for seg in segments)
    chunk_seconds = None
    if clipped:
        partial = True
        chunk_seconds = min(info_duration or float(max_seconds), float(max_seconds))
        transcribed_seconds = start + chunk_seconds
    else:
        partial = False
        chunk_seconds = info_duration
        transcribed_seconds = start + info_duration if info_duration is not None else None
    try:
        wav.unlink(missing_ok=True)
    except OSError:
        pass
    return {
        "text": plain,
        "segments": segments,
        "language": detected,
        "partial": partial,
        "chunk_seconds": round(float(chunk_seconds), 3) if chunk_seconds is not None else None,
        "start_seconds": round(start, 3),
        "transcribed_seconds": round(float(transcribed_seconds), 3) if transcribed_seconds is not None else None,
    }
