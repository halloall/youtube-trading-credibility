"""Transcript storage: one JSONL file per channel and month, keyed by video_id."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from .util import read_jsonl, write_jsonl

TRANSCRIPT_FIELDS = (
    "video_id",
    "channel_id",
    "channel_name",
    "title",
    "published_at",
    "duration",
    "url",
    "description",
    "language",
    "transcript_source",
    "transcript_reason",
    "fetched_at",
    "text",
    "segments",
    "partial",
    "transcribed_seconds",
)


def transcript_month(row: dict) -> str:
    """Month bucket (YYYY-MM) from published_at in UTC, falling back to fetched_at."""
    for field in ("published_at", "fetched_at"):
        value = row.get(field)
        if value and len(str(value)) >= 7:
            return str(value)[:7]
    return "unknown"


def transcript_path(data_dir: str | Path, channel_id: str, month: str) -> Path:
    return Path(data_dir) / "transcripts" / str(channel_id) / f"{month}.jsonl"


def iter_transcript_files(data_dir: str | Path) -> list[Path]:
    root = Path(data_dir) / "transcripts"
    if not root.exists():
        return []
    return sorted(root.glob("*/*.jsonl"))


def load_transcript_index(data_dir: str | Path) -> dict[str, dict]:
    """Map video_id -> {'path', 'transcript_source', 'language'} using light reads."""
    index: dict[str, dict] = {}
    for path in iter_transcript_files(data_dir):
        for row in read_jsonl(path):
            vid = row.get("video_id")
            if vid:
                index[vid] = {
                    "path": str(path),
                    "transcript_source": row.get("transcript_source"),
                    "language": row.get("language"),
                }
    return index


def load_all_transcripts(data_dir: str | Path) -> list[dict]:
    rows: list[dict] = []
    for path in iter_transcript_files(data_dir):
        rows.extend(read_jsonl(path))
    return rows


def upsert_transcript(data_dir: str | Path, row: dict) -> Path:
    """Insert or replace one transcript row, rewriting the month file atomically."""
    record = {field: row.get(field) for field in TRANSCRIPT_FIELDS}
    channel_id = str(record.get("channel_id") or "unknown")
    month = transcript_month(record)
    path = transcript_path(data_dir, channel_id, month)
    existing = read_jsonl(path)
    by_id = {str(r.get("video_id")): r for r in existing if r.get("video_id")}
    by_id[str(record["video_id"])] = record
    ordered: Iterable[dict] = sorted(
        by_id.values(),
        key=lambda r: (str(r.get("published_at") or ""), str(r.get("video_id") or "")),
    )
    write_jsonl(path, ordered)
    return path
