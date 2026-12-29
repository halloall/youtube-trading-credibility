"""Whisper fallback for videos without captions (faster-whisper, small, CPU int8).

This is opt-in: the runner only calls it when --whisper is set and the per-run
cap (--whisper-max) is not reached.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .constants import WHISPER_COMPUTE_TYPE, WHISPER_MODEL

_MODEL_CACHE: dict[tuple[str, str], object] = {}


class WhisperError(RuntimeError):
    pass


def resolve_ffmpeg() -> str:
    candidate = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg")
    if not candidate:
        raise WhisperError("ffmpeg not found (install ffmpeg or set FFMPEG_BIN)")
    return candidate


def extract_wav(audio_path: str | Path, wav_path: str | Path) -> Path:
    """Convert any audio file to 16 kHz mono PCM WAV with ffmpeg."""
    ffmpeg = resolve_ffmpeg()
    wav = Path(wav_path)
    wav.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(audio_path), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0 or not wav.exists():
        raise WhisperError(f"ffmpeg failed for {audio_path}: {(proc.stderr or proc.stdout or '').strip()[:300]}")
    return wav


def get_model(model_name: str = WHISPER_MODEL, compute_type: str = WHISPER_COMPUTE_TYPE):
    key = (model_name, compute_type)
    if key not in _MODEL_CACHE:
        try:
            from faster_whisper import WhisperModel  # lazy import: heavy optional dependency
        except ImportError as exc:  # pragma: no cover - depends on environment
            raise WhisperError("faster-whisper is not installed; run: uv sync") from exc
        _MODEL_CACHE[key] = WhisperModel(model_name, device="cpu", compute_type=compute_type)
    return _MODEL_CACHE[key]


def transcribe_audio(
    audio_path: str | Path,
    workdir: str | Path,
    *,
    model_name: str = WHISPER_MODEL,
    compute_type: str = WHISPER_COMPUTE_TYPE,
    language_hint: str | None = None,
    channel_lang: str | None = None,
    log=None,
) -> dict:
    """Transcribe an audio file and return {'text', 'segments', 'language'}."""
    workdir = Path(workdir)
    wav = extract_wav(audio_path, workdir / (Path(audio_path).stem + ".16k.wav"))
    model = get_model(model_name, compute_type)
    hint = None
    if language_hint in ("en", "zh-Hans", "zh-Hant"):
        hint = "zh" if language_hint.startswith("zh") else language_hint
    if log:
        log(f"[whisper] transcribing {Path(audio_path).name} (model={model_name}, compute={compute_type}, hint={hint})")
    segments_iter, info = model.transcribe(str(wav), language=hint, vad_filter=True, beam_size=1)
    segments: list[dict] = []
    for seg in segments_iter:
        text = (seg.text or "").strip()
        if not text:
            continue
        segments.append({"start": round(float(seg.start), 3), "end": round(float(seg.end), 3), "text": text})
    plain = " ".join(seg["text"] for seg in segments).strip()
    detected = str(getattr(info, "language", "") or hint or "")
    if detected == "zh" and channel_lang in ("zh-Hans", "zh-Hant"):
        detected = channel_lang
    detected = detected or (hint or "")
    try:
        wav.unlink(missing_ok=True)
    except OSError:
        pass
    return {"text": plain, "segments": segments, "language": detected}
