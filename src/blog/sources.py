"""Load data/youtube/sources.yaml and select channels/sources."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import yaml

DEFAULT_SOURCES_FILE = Path("data/youtube/sources.yaml")


@dataclass(frozen=True)
class BlogSource:
    type: str
    base_url: str
    free: str = "none"
    match: str = "none"
    fetchable: bool = False
    link_pattern: str | None = None
    note: str = ""
    language: str = ""
    max_items: int | None = None
    link_xpath: str = ""
    listing_url: str = ""
    reader: str = ""

    def to_dict(self) -> dict:
        return {
            "type": self.type,
            "base_url": self.base_url,
            "free": self.free,
            "match": self.match,
            "fetchable": self.fetchable,
            "link_pattern": self.link_pattern,
            "note": self.note,
            "language": self.language or None,
            "max_items": self.max_items,
            "link_xpath": self.link_xpath or None,
            "listing_url": self.listing_url or None,
            "reader": self.reader or None,
        }


def _int_or_none(value) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@dataclass(frozen=True)
class BlogChannel:
    name: str
    channel_id: str
    slug: str
    lang: str = ""
    tracked: bool = True
    sources: tuple[BlogSource, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "channel_id": self.channel_id,
            "slug": self.slug,
            "lang": self.lang,
            "tracked": self.tracked,
            "sources": [s.to_dict() for s in self.sources],
        }


def load_sources(path: str | Path | None = None) -> list[BlogChannel]:
    """Read sources.yaml. Accepts {channels: [...]} or a bare list."""
    file_path = Path(path) if path else DEFAULT_SOURCES_FILE
    with file_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    items = raw.get("channels", []) if isinstance(raw, dict) else raw
    channels: list[BlogChannel] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        channel_id = str(item.get("channel_id") or "").strip()
        if not channel_id or channel_id in seen:
            continue
        seen.add(channel_id)
        sources: list[BlogSource] = []
        for src in item.get("sources") or []:
            if not isinstance(src, dict):
                continue
            sources.append(
                BlogSource(
                    type=str(src.get("type") or "none").strip().lower(),
                    base_url=str(src.get("base_url") or "").strip(),
                    free=str(src.get("free") or "none").strip().lower(),
                    match=str(src.get("match") or "none").strip().lower(),
                    fetchable=bool(src.get("fetchable", False)),
                    link_pattern=str(src["link_pattern"]) if src.get("link_pattern") else None,
                    note=str(src.get("note") or "").strip(),
                    language=str(src.get("language") or "").strip(),
                    max_items=_int_or_none(src.get("max_items")),
                    link_xpath=str(src.get("link_xpath") or "").strip(),
                    listing_url=str(src.get("listing_url") or "").strip(),
                    reader=str(src.get("reader") or "").strip().lower(),
                )
            )
        slug = str(item.get("slug") or channel_id).strip()
        channels.append(
            BlogChannel(
                name=str(item.get("name") or slug).strip(),
                channel_id=channel_id,
                slug=slug,
                lang=str(item.get("lang") or "").strip(),
                tracked=bool(item.get("tracked", True)),
                sources=tuple(sources),
            )
        )
    return channels


EXTRA_SOURCES_FILE = Path("config/blog_extra_sources.yaml")
BLOG_SOURCES_FILE = Path("config/blog_sources.yaml")
EXTRA_SOURCES_FILES = (EXTRA_SOURCES_FILE, BLOG_SOURCES_FILE)


def load_extra_sources(
    channels: list[BlogChannel],
    path: str | Path | None = None,
) -> list[BlogChannel]:
    """Merge extra free source entries from config/blog_extra_sources.yaml and config/blog_sources.yaml."""
    if path is not None:
        file_paths = [Path(path)]
    else:
        file_paths = list(EXTRA_SOURCES_FILES)
    extras: dict[str, list[BlogSource]] = {}
    for file_path in file_paths:
        if not file_path.is_file():
            continue
        try:
            raw = yaml.safe_load(file_path.read_text(encoding="utf-8")) or {}
        except (OSError, ValueError):
            continue
        entries = raw.get("channels", []) if isinstance(raw, dict) else []
        for item in entries:
            if not isinstance(item, dict):
                continue
            channel_id = str(item.get("channel_id") or "").strip()
            if not channel_id:
                continue
            for src in item.get("sources") or []:
                if not isinstance(src, dict):
                    continue
                extras.setdefault(channel_id, []).append(
                    BlogSource(
                        type=str(src.get("type") or "none").strip().lower(),
                        base_url=str(src.get("base_url") or "").strip(),
                        free=str(src.get("free") or "none").strip().lower(),
                        match=str(src.get("match") or "none").strip().lower(),
                        fetchable=bool(src.get("fetchable", False)),
                        link_pattern=str(src["link_pattern"]) if src.get("link_pattern") else None,
                        note=str(src.get("note") or "").strip(),
                        language=str(src.get("language") or "").strip(),
                        max_items=_int_or_none(src.get("max_items")),
                        link_xpath=str(src.get("link_xpath") or "").strip(),
                        listing_url=str(src.get("listing_url") or "").strip(),
                        reader=str(src.get("reader") or "").strip().lower(),
                    )
                )
    if not extras:
        return channels
    merged: list[BlogChannel] = []
    for channel in channels:
        added = extras.get(channel.channel_id) or []
        if not added:
            merged.append(channel)
            continue
        existing_keys = {(s.type, s.base_url, s.link_pattern) for s in channel.sources}
        new_sources = tuple(
            s for s in added if (s.type, s.base_url, s.link_pattern) not in existing_keys
        )
        merged.append(
            BlogChannel(
                name=channel.name,
                channel_id=channel.channel_id,
                slug=channel.slug,
                lang=channel.lang,
                tracked=channel.tracked,
                sources=channel.sources + new_sources,
            )
        )
    return merged


def _matches(channel: BlogChannel, token: str) -> bool:
    tok = token.strip().casefold().lstrip("@")
    if not tok:
        return False
    candidates = {
        channel.channel_id.casefold(),
        channel.name.casefold(),
        channel.slug.casefold(),
    }
    if tok in candidates:
        return True
    return len(tok) >= 6 and channel.channel_id.casefold().startswith(tok)


def select_channels(
    channels: Iterable[BlogChannel],
    spec: str | None = "all",
    *,
    include_candidates: bool = False,
) -> list[BlogChannel]:
    """Select by 'all' (tracked only unless include_candidates) or a comma list."""
    pool = list(channels)
    if spec is None or str(spec).strip() == "" or str(spec).strip().casefold() == "all":
        if include_candidates:
            return pool
        return [ch for ch in pool if ch.tracked]
    tokens = [tok.strip() for tok in str(spec).split(",") if tok.strip()]
    selected: list[BlogChannel] = []
    missing: list[str] = []
    for token in tokens:
        if token.casefold() == "all":
            pool = pool if include_candidates else [ch for ch in pool if ch.tracked]
            for ch in pool:
                if ch not in selected:
                    selected.append(ch)
            continue
        hits = [ch for ch in pool if _matches(ch, token)]
        if not hits:
            missing.append(token)
            continue
        for ch in hits:
            if ch not in selected:
                selected.append(ch)
    if missing:
        known = ", ".join(f"{c.slug} ({c.name})" for c in pool)
        raise ValueError(f"Unknown channel(s): {', '.join(missing)}. Known: {known}")
    return selected
