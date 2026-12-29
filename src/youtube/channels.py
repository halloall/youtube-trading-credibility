"""Load and select tracked channels from data/youtube/channels.yaml."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import yaml

from .constants import YOUTUBE_CHANNEL_URL, default_channels_file


@dataclass(frozen=True)
class Channel:
    id: str
    name: str
    handle: str = ""
    lang: str = ""
    kind: str = ""
    latest_upload: str | None = None
    note: str | None = None

    @property
    def url(self) -> str:
        return YOUTUBE_CHANNEL_URL.format(channel_id=self.id)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "handle": self.handle,
            "lang": self.lang,
            "kind": self.kind,
            "latest_upload": self.latest_upload,
            "note": self.note,
            "url": self.url,
        }


def load_channels(path: str | Path | None = None) -> list[Channel]:
    """Read the channel registry. Accepts either {channels: [...]} or a bare list."""
    file_path = Path(path) if path else default_channels_file()
    with file_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    items = raw.get("channels", []) if isinstance(raw, dict) else raw
    channels: list[Channel] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        channel_id = str(item.get("id") or "").strip()
        if not channel_id or channel_id in seen:
            continue
        seen.add(channel_id)
        channels.append(
            Channel(
                id=channel_id,
                name=str(item.get("name") or "").strip(),
                handle=str(item.get("handle") or "").strip(),
                lang=str(item.get("lang") or "").strip(),
                kind=str(item.get("kind") or "").strip(),
                latest_upload=str(item["latest_upload"]) if item.get("latest_upload") else None,
                note=str(item["note"]) if item.get("note") else None,
            )
        )
    return channels


def _matches(channel: Channel, token: str) -> bool:
    tok = token.strip().casefold().lstrip("@")
    if not tok:
        return False
    candidates = {
        channel.id.casefold(),
        channel.name.casefold(),
        channel.handle.casefold().lstrip("@"),
    }
    if tok in candidates:
        return True
    # Allow unique prefixes of the channel id (useful on the command line).
    return len(tok) >= 6 and channel.id.casefold().startswith(tok)


def select_channels(channels: Iterable[Channel], spec: str | None = "all") -> list[Channel]:
    """Select channels by 'all' or a comma-separated list of ids, handles or names."""
    channel_list = list(channels)
    if spec is None or str(spec).strip() == "" or str(spec).strip().casefold() == "all":
        return channel_list
    tokens = [tok.strip() for tok in str(spec).split(",") if tok.strip()]
    selected: list[Channel] = []
    missing: list[str] = []
    for token in tokens:
        if token.casefold() == "all":
            return channel_list
        hits = [ch for ch in channel_list if _matches(ch, token)]
        if not hits:
            missing.append(token)
            continue
        for ch in hits:
            if ch not in selected:
                selected.append(ch)
    if missing:
        known = ", ".join(f"{c.id} ({c.name})" for c in channel_list)
        raise ValueError(f"Unknown channel(s): {', '.join(missing)}. Known: {known}")
    return selected
