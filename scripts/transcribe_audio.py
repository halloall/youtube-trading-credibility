#!/usr/bin/env python3
"""Transcribe a local MP3/M4A audio file for a catalog video with whisper.

Uses the same faster-whisper model and settings as the backfill workflow,
stores the transcript in the normal schema/path, updates the catalog and the
whisper queue count, and deletes the audio after the transcript is stored.

Examples:
  PYTHONPATH=src .venv/bin/python scripts/transcribe_audio.py \\
      --video-id edoxODS5ykc --audio edoxODS5ykc.mp3
  PYTHONPATH=src .venv/bin/python scripts/transcribe_audio.py \\
      --video-id edoxODS5ykc --audio part_00.mp3 --audio part_01.mp3 \\
      --model small --language en
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from youtube.audio_intake import AudioIntakeError, transcribe_video  # noqa: E402
from youtube.constants import WHISPER_MODEL  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Transcribe a local MP3/M4A for one catalog video with the same whisper model "
            "and settings as the workflow, store the transcript, update the queue and delete the audio."
        )
    )
    parser.add_argument("--video-id", required=True, help="YouTube video id (must be in catalog.jsonl)")
    parser.add_argument(
        "--audio",
        action="append",
        required=True,
        help="Local audio file (.mp3 or .m4a); repeat --audio for parts in playback order",
    )
    parser.add_argument(
        "--model",
        default=WHISPER_MODEL,
        help=f"Whisper model size (default {WHISPER_MODEL}, same as the workflow)",
    )
    parser.add_argument(
        "--language",
        default="auto",
        help="Language: auto (channel language), en, zh-Hans or zh-Hant (default auto)",
    )
    parser.add_argument(
        "--data-dir",
        default=None,
        help="YouTube data directory (default: data/youtube)",
    )
    parser.add_argument(
        "--channels-file",
        default=None,
        help="channels.yaml path (default: <data-dir>/channels.yaml, then data/youtube/channels.yaml)",
    )
    parser.add_argument(
        "--allow-partial",
        action="store_true",
        help="Accept audio shorter than the catalog duration and mark the transcript partial",
    )
    parser.add_argument(
        "--keep-audio",
        action="store_true",
        help="Keep the local audio files after the transcript is stored (default: delete them)",
    )
    parser.add_argument("--json", action="store_true", help="Print the result JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = transcribe_video(
            args.video_id,
            args.audio,
            data_dir=args.data_dir,
            channels_file=args.channels_file,
            model_name=args.model,
            language=args.language,
            allow_partial=args.allow_partial,
            keep_audio=args.keep_audio,
        )
    except AudioIntakeError as exc:
        print(f"[intake] ERROR: {exc}", flush=True)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
