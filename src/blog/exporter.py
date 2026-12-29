"""Export blog item JSON files to Parquet (zstd level 17)."""

from __future__ import annotations

from pathlib import Path

from .storage import load_all_items
from youtube.util import parse_utc


def export_blog_parquet(
    data_dir: str | Path = "data",
    out_path: str | Path | None = None,
    *,
    compression_level: int = 17,
) -> dict:
    try:
        import pyarrow as pa
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - dependency is in pyproject
        raise RuntimeError("pyarrow is required for the Parquet export: uv sync") from exc

    data_dir = Path(data_dir)
    out = Path(out_path) if out_path else data_dir / "blog" / "parquet" / "blog.parquet"
    rows = [r for r in load_all_items(data_dir) if r.get("text")]
    rows.sort(
        key=lambda r: (
            str(r.get("channel_slug") or ""),
            str(r.get("published_at") or ""),
            str(r.get("item_id") or ""),
        )
    )

    def ts(value):
        if isinstance(value, (int, float)):
            from datetime import datetime, timezone

            return datetime.fromtimestamp(float(value), tz=timezone.utc)
        return parse_utc(value)  # already UTC-aware from parse_utc

    schema = pa.schema(
        [
            ("item_id", pa.string()),
            ("channel_id", pa.string()),
            ("channel_name", pa.string()),
            ("channel_slug", pa.string()),
            ("title", pa.string()),
            ("published_at", pa.timestamp("us", tz="UTC")),
            ("url", pa.string()),
            ("source_type", pa.string()),
            ("source_url", pa.string()),
            ("language", pa.string()),
            ("match", pa.string()),
            ("fetched_at", pa.timestamp("us", tz="UTC")),
            ("char_count", pa.int64()),
            ("text", pa.string()),
        ]
    )
    table = pa.table(
        {
            "item_id": [r.get("item_id") for r in rows],
            "channel_id": [r.get("channel_id") for r in rows],
            "channel_name": [r.get("channel_name") for r in rows],
            "channel_slug": [r.get("channel_slug") for r in rows],
            "title": [r.get("title") for r in rows],
            "published_at": [ts(r.get("published_at")) for r in rows],
            "url": [r.get("url") for r in rows],
            "source_type": [r.get("source_type") for r in rows],
            "source_url": [r.get("source_url") for r in rows],
            "language": [r.get("language") for r in rows],
            "match": [r.get("match") for r in rows],
            "fetched_at": [ts(r.get("fetched_at")) for r in rows],
            "char_count": [int(r["char_count"]) if r.get("char_count") is not None else None for r in rows],
            "text": [r.get("text") for r in rows],
        },
        schema=schema,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, out, compression="zstd", compression_level=int(compression_level))
    return {
        "rows": len(rows),
        "path": str(out),
        "bytes": out.stat().st_size,
        "compression": f"zstd:{compression_level}",
    }
