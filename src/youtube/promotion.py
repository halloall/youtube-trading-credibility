"""Promote discovery candidates into tracked channels and enqueue whisper rows.

The promotion step moves matching entries from ``candidates.yaml`` to
``channels.yaml``.  A channel that is already tracked (same id, handle or name)
is skipped and never added a second time.  The queue helper adds pending
``route: whisper`` videos to the catalog without duplicating a video id.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

import yaml

from .catalog import merge_catalog, normalize_catalog_row

TRACKED_CHANNEL_FIELDS = ("name", "id", "handle", "lang", "kind", "latest_upload")


def _header(path: Path) -> str:
    lines: list[str] = []
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if line.startswith("#"):
            lines.append(line)
        else:
            break
    return "".join(lines)


def _load_items(path: Path, key: str) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    items = raw.get(key) if isinstance(raw, dict) else []
    return [dict(item) for item in (items or []) if isinstance(item, dict)]


def _dump_items(path: Path, key: str, items: list[dict[str, Any]]) -> None:
    header = _header(path)
    body = yaml.safe_dump(
        {key: items},
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )
    path.write_text(header + body, encoding="utf-8")


def _norm(value: Any) -> str:
    return str(value or "").strip()


def _norm_handle(value: Any) -> str:
    return _norm(value).lower()


def _target_keys(targets: Iterable[str]) -> set[str]:
    return {_norm(target).lower() for target in targets if _norm(target)}


def _candidate_matches(candidate: dict[str, Any], targets: set[str]) -> bool:
    keys = {
        _norm(candidate.get("name")).lower(),
        _norm(candidate.get("id")).lower(),
        _norm_handle(candidate.get("handle")),
    }
    return bool(keys & targets)


def _channel_entry(candidate: dict[str, Any]) -> dict[str, Any]:
    """Return the fields every tracked channel has, in the usual order."""
    latest = candidate.get("latest_upload") or candidate.get("last_upload")
    return {
        "name": _norm(candidate.get("name")),
        "id": _norm(candidate.get("id")),
        "handle": _norm(candidate.get("handle")),
        "lang": _norm(candidate.get("lang")) or "other",
        "kind": _norm(candidate.get("kind")),
        "latest_upload": str(latest) if latest is not None else "",
    }


def _channel_already_tracked(
    candidate: dict[str, Any],
    channels: list[dict[str, Any]],
) -> str | None:
    cid = _norm(candidate.get("id"))
    handle = _norm_handle(candidate.get("handle"))
    name = _norm(candidate.get("name")).lower()
    for channel in channels:
        if cid and cid == _norm(channel.get("id")):
            return "already_tracked_id"
        if handle and handle == _norm_handle(channel.get("handle")):
            return "already_tracked_handle"
        if name and name == _norm(channel.get("name")).lower():
            return "already_tracked_name"
    return None


def promote_candidates(
    candidates_file: str | Path,
    channels_file: str | Path,
    targets: Iterable[str],
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Move matching candidate rows into channels.yaml.

    Existing tracked channels are skipped (no duplicate row is added).  A stale
    candidate row for an already tracked channel is removed from candidates.yaml
    so it is not promoted again.  Raises ValueError when a target matches neither
    a candidate nor a tracked channel.
    """
    candidates_path = Path(candidates_file)
    channels_path = Path(channels_file)
    candidates = _load_items(candidates_path, "candidates")
    channels = _load_items(channels_path, "channels")
    wanted = _target_keys(targets)
    if not wanted:
        raise ValueError("no promotion targets given")

    added: list[str] = []
    skipped: list[dict[str, str]] = []
    matched: set[str] = set()
    remaining: list[dict[str, Any]] = []
    for candidate in candidates:
        if not _candidate_matches(candidate, wanted):
            remaining.append(candidate)
            continue
        key = _norm(candidate.get("id")) or _norm(candidate.get("name")).lower()
        matched.add(key)
        matched.update(
            value
            for value in (
                _norm(candidate.get("name")).lower(),
                _norm_handle(candidate.get("handle")),
            )
            if value
        )
        reason = _channel_already_tracked(candidate, channels)
        if reason:
            skipped.append(
                {
                    "name": _norm(candidate.get("name")),
                    "id": _norm(candidate.get("id")),
                    "reason": reason,
                }
            )
            continue
        entry = _channel_entry(candidate)
        if not entry["name"] or not entry["id"]:
            skipped.append(
                {
                    "name": entry["name"],
                    "id": entry["id"],
                    "reason": "missing_name_or_id",
                }
            )
            continue
        channels.append(entry)
        added.append(entry["name"])
        matched.update(
            value
            for value in (entry["id"], entry["name"].lower(), entry["handle"].lower())
            if value
        )

    for channel in channels:
        for value in (
            _norm(channel.get("id")).lower(),
            _norm(channel.get("name")).lower(),
            _norm_handle(channel.get("handle")),
        ):
            if value and value in wanted:
                matched.add(value)

    not_found = sorted(wanted - matched)
    if not dry_run:
        if added or len(remaining) != len(candidates):
            _dump_items(candidates_path, "candidates", remaining)
        if added:
            _dump_items(channels_path, "channels", channels)
    return {
        "added": added,
        "skipped": skipped,
        "not_found": not_found,
        "removed_candidates": len(candidates) - len(remaining),
        "channels_total": len(channels),
        "candidates_total": len(remaining),
        "dry_run": bool(dry_run),
    }


def enqueue_whisper_rows(
    catalog: dict[str, dict[str, Any]],
    rows: Iterable[dict[str, Any]],
    *,
    reason: str = "no_captions",
    now: str | None = None,
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Add new pending whisper rows to the catalog, deduped by video_id.

    A video id already present in the catalog is never added again, and a video
    id repeated inside ``rows`` is kept once.  Returns the merged catalog and the
    list of genuinely new video ids.
    """
    seen = {str(video_id) for video_id in catalog}
    incoming: list[dict[str, Any]] = []
    for raw in rows:
        video_id = str(raw.get("video_id") or "").strip()
        if not video_id or video_id in seen:
            continue
        seen.add(video_id)
        row = normalize_catalog_row(
            {
                **raw,
                "video_id": video_id,
                "transcript_status": raw.get("transcript_status") or "pending",
                "route": raw.get("route") or "whisper",
                "transcript_reason": raw.get("transcript_reason") or reason,
                "updated_at": raw.get("updated_at") or now,
            }
        )
        incoming.append(row)
    if not incoming:
        # Return a normalized copy of the catalog without mutating the caller.
        return dict(catalog), []
    merged, added_ids = merge_catalog(catalog, incoming)
    return merged, added_ids
