"""Export transcript JSONL files to Parquet (zstd level 17) for larger datasets."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .constants import default_data_dir
from .storage import load_all_transcripts
from .util import parse_utc

COLUMNS = (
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
    "fetched_at",
    "text",
    "segments_json",
)


def _to_ts(value: str | None) -> datetime | None:
    dt = parse_utc(value)
    return dt.astimezone(timezone.utc) if dt else None


def export_transcripts_parquet(
    data_dir: str | Path | None = None,
    out_path: str | Path | None = None,
    *,
    compression_level: int = 17,
) -> dict:
    """Write all transcripts to one Parquet file with zstd compression."""
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - dependency is in pyproject
        raise RuntimeError("pyarrow is required for the Parquet export: uv sync") from exc

    data_dir = Path(data_dir) if data_dir else default_data_dir()
    out = Path(out_path) if out_path else data_dir / "parquet" / "transcripts.parquet"
    rows = [r for r in load_all_transcripts(data_dir) if r.get("text")]
    rows.sort(key=lambda r: (str(r.get("channel_id") or ""), str(r.get("published_at") or ""), str(r.get("video_id") or "")))

    schema = pa.schema(
        [
            ("video_id", pa.string()),
            ("channel_id", pa.string()),
            ("channel_name", pa.string()),
            ("title", pa.string()),
            ("published_at", pa.timestamp("us", tz="UTC")),
            ("duration", pa.int64()),
            ("url", pa.string()),
            ("description", pa.string()),
            ("language", pa.string()),
            ("transcript_source", pa.string()),
            ("fetched_at", pa.timestamp("us", tz="UTC")),
            ("text", pa.string()),
            ("segments_json", pa.string()),
        ]
    )
    table = pa.table(
        {
            "video_id": [r.get("video_id") for r in rows],
            "channel_id": [r.get("channel_id") for r in rows],
            "channel_name": [r.get("channel_name") for r in rows],
            "title": [r.get("title") for r in rows],
            "published_at": [_to_ts(r.get("published_at")) for r in rows],
            "duration": [int(r["duration"]) if r.get("duration") is not None else None for r in rows],
            "url": [r.get("url") for r in rows],
            "description": [r.get("description") for r in rows],
            "language": [r.get("language") for r in rows],
            "transcript_source": [r.get("transcript_source") for r in rows],
            "fetched_at": [_to_ts(r.get("fetched_at")) for r in rows],
            "text": [r.get("text") for r in rows],
            "segments_json": [json.dumps(r.get("segments") or [], ensure_ascii=False) for r in rows],
        },
        schema=schema,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out, compression="zstd", compression_level=int(compression_level))
    return {"rows": len(rows), "path": str(out), "bytes": out.stat().st_size, "compression": f"zstd:{compression_level}"}
