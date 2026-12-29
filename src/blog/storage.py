"""Blog storage: data/blog/<channel_slug>/<item_id>.json plus data/blog/index.jsonl."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Iterable

from youtube.util import atomic_write_json, read_jsonl, write_jsonl

BLOG_FIELDS = (
    "item_id",
    "channel_id",
    "channel_name",
    "channel_slug",
    "title",
    "published_at",
    "url",
    "source_type",
    "source_url",
    "language",
    "match",
    "fetched_at",
    "char_count",
    "text",
)

INDEX_FIELDS = tuple(field for field in BLOG_FIELDS if field != "text")


def blog_root(data_dir: str | Path) -> Path:
    return Path(data_dir) / "blog"


def index_path(data_dir: str | Path) -> Path:
    return blog_root(data_dir) / "index.jsonl"


def item_path(data_dir: str | Path, channel_slug: str, item_id: str) -> Path:
    return blog_root(data_dir) / channel_slug / f"{item_id}.json"


def item_id_for_url(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]


def load_index(data_dir: str | Path) -> list[dict]:
    return read_jsonl(index_path(data_dir))


def index_ids(data_dir: str | Path) -> set[str]:
    return {str(row.get("item_id")) for row in load_index(data_dir) if row.get("item_id")}


def save_item(data_dir: str | Path, row: dict) -> Path:
    """Write one item JSON and upsert its light row in index.jsonl."""
    record = {field: row.get(field) for field in BLOG_FIELDS}
    slug = str(record.get("channel_slug") or "unknown")
    item_id = str(record.get("item_id") or "")
    path = item_path(data_dir, slug, item_id)
    atomic_write_json(path, record)

    existing = load_index(data_dir)
    by_id = {str(r.get("item_id")): r for r in existing if r.get("item_id")}
    by_id[item_id] = {field: record.get(field) for field in INDEX_FIELDS}
    ordered: Iterable[dict] = sorted(
        by_id.values(),
        key=lambda r: (
            str(r.get("channel_slug") or ""),
            str(r.get("published_at") or ""),
            str(r.get("item_id") or ""),
        ),
    )
    write_jsonl(index_path(data_dir), ordered)
    return path


def load_all_items(data_dir: str | Path) -> list[dict]:
    root = blog_root(data_dir)
    if not root.exists():
        return []
    rows: list[dict] = []
    for path in sorted(root.glob("*/*.json")):
        if path.parent.name.startswith("_"):
            continue
        import json

        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows
