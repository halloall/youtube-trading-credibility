#!/usr/bin/env python3
"""Compute and store the exact stored-transcript gap for claim extraction.

Reads ``data/youtube/catalog.jsonl`` and ``data/claims/processed.json``, keeps
catalog rows with ``transcript_status == "ok"`` whose ``video:<video_id>`` is
not in ``processed.json["sources"]``, and labels each missing row with the
current scan decision from ``config/claims_sources.yaml``. It never changes
that config, the catalog, or any transcript.

Usage:
    PYTHONPATH=src .venv/bin/python scripts/claims/extract_pending.py
    PYTHONPATH=src .venv/bin/python scripts/claims/extract_pending.py --output data/claims/extract_pending.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from claims.runner import (  # noqa: E402
    load_channel_slugs,
    load_scan_config,
    scan_allowed,
    slugify,
)

DEFAULT_DATA_DIR = "data"
DEFAULT_OUTPUT = "data/claims/extract_pending.json"
DEFAULT_CONFIG = "config/claims_sources.yaml"


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _transcript_video_ids(data_dir: str | Path) -> set[str]:
    """Return video ids that have at least one non-empty stored transcript row."""
    root = Path(data_dir) / "youtube" / "transcripts"
    ids: set[str] = set()
    if not root.is_dir():
        return ids
    for path in sorted(root.glob("*/*.jsonl")):
        try:
            with path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(row, dict):
                        continue
                    if str(row.get("text") or "").strip():
                        video_id = str(row.get("video_id") or "")
                        if video_id:
                            ids.add(video_id)
        except OSError:
            continue
    return ids


def _resolve_slug(channel_id: str, channel_name: str, slug_map: dict[str, str]) -> str:
    if channel_id and channel_id in slug_map:
        return slug_map[channel_id]
    if channel_name and channel_name.lower() in slug_map:
        return slug_map[channel_name.lower()]
    return slugify(channel_name or channel_id)


def _iso_now(now: str | None = None) -> str:
    if now:
        return now
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_pending(
    *,
    data_dir: str | Path = DEFAULT_DATA_DIR,
    sources_file: str | Path | None = None,
    config_path: str | Path | None = None,
    catalog_path: str | Path | None = None,
    processed_path: str | Path | None = None,
    now: str | None = None,
) -> dict[str, Any]:
    data = Path(data_dir)
    catalog_file = Path(catalog_path) if catalog_path else data / "youtube" / "catalog.jsonl"
    processed_file = Path(processed_path) if processed_path else data / "claims" / "processed.json"
    sources = Path(sources_file) if sources_file else data / "youtube" / "sources.yaml"
    config_file = Path(config_path) if config_path else Path(DEFAULT_CONFIG)

    catalog_rows = _read_jsonl(catalog_file)
    processed = _read_json(processed_file)
    processed_sources = processed.get("sources")
    if not isinstance(processed_sources, dict):
        processed_sources = {}
    processed_video_keys = {
        str(key) for key in processed_sources if str(key).startswith("video:")
    }

    config = load_scan_config(config_file)
    slug_map = load_channel_slugs(sources)
    transcript_ids = _transcript_video_ids(data)

    catalog_by_id: dict[str, dict[str, Any]] = {}
    ok_rows: list[dict[str, Any]] = []
    for row in catalog_rows:
        video_id = str(row.get("video_id") or "")
        if not video_id:
            continue
        catalog_by_id.setdefault(video_id, row)
        if str(row.get("transcript_status") or "") == "ok":
            ok_rows.append(row)

    newest_extracted = ""
    for key in processed_video_keys:
        video_id = key.split(":", 1)[1]
        row = catalog_by_id.get(video_id) or {}
        published = str(row.get("published_at") or "")
        if published and published > newest_extracted:
            newest_extracted = published
    newest_extracted_published_at = newest_extracted or None

    missing_rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in ok_rows:
        video_id = str(row.get("video_id") or "")
        if not video_id or video_id in seen:
            continue
        if f"video:{video_id}" in processed_video_keys:
            continue
        seen.add(video_id)
        channel_name = str(row.get("channel_name") or row.get("channel") or "unknown")
        channel_id = str(row.get("channel_id") or "unknown")
        slug = _resolve_slug(channel_id, channel_name, slug_map)
        meta = {
            "channel": channel_name,
            "channel_id": channel_id,
            "source_type": "video",
        }
        allowed = scan_allowed("video", meta, slug, config)
        published = row.get("published_at")
        missing_rows.append(
            {
                "video_id": video_id,
                "channel": channel_name,
                "channel_id": channel_id,
                "channel_slug": slug,
                "published_at": published,
                "title": str(row.get("title") or ""),
                "transcript_source": row.get("transcript_source"),
                "scan_allowed": bool(allowed),
                "transcript_available": video_id in transcript_ids,
            }
        )

    missing_rows.sort(
        key=lambda r: (
            str(r.get("channel_slug") or ""),
            str(r.get("published_at") or ""),
            str(r.get("video_id") or ""),
        )
    )

    newer_rows = []
    if newest_extracted_published_at:
        for row in missing_rows:
            published = str(row.get("published_at") or "")
            if published and published > newest_extracted_published_at:
                newer_rows.append(
                    {
                        "video_id": row["video_id"],
                        "channel": row["channel"],
                        "channel_id": row["channel_id"],
                        "published_at": row["published_at"],
                        "scan_allowed": row["scan_allowed"],
                    }
                )

    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in missing_rows:
        grouped[
            (str(row["channel_id"]), str(row["channel"]), str(row["channel_slug"]))
        ].append(row)
    by_channel: list[dict[str, Any]] = []
    for (channel_id, channel, slug), rows in grouped.items():
        allowed_count = sum(1 for r in rows if r["scan_allowed"])
        excluded_count = len(rows) - allowed_count
        by_channel.append(
            {
                "channel": channel,
                "channel_id": channel_id,
                "channel_slug": slug,
                "missing": len(rows),
                "allowed": allowed_count,
                "excluded": excluded_count,
                "scan_allowed_all": allowed_count == len(rows),
            }
        )
    by_channel.sort(key=lambda r: (-int(r["missing"]), str(r["channel"]), str(r["channel_id"])))

    allowed_ids = sorted(r["video_id"] for r in missing_rows if r["scan_allowed"])
    excluded_ids = sorted(r["video_id"] for r in missing_rows if not r["scan_allowed"])

    return {
        "generated_at": _iso_now(now),
        "sources": {
            "catalog": str(catalog_file),
            "processed": str(processed_file),
            "claims_sources_config": str(config_file),
            "youtube_sources": str(sources),
            "transcripts": str(data / "youtube" / "transcripts"),
        },
        "catalog_ok_transcripts": len(ok_rows),
        "processed_video_sources": len(processed_video_keys),
        "newest_extracted_published_at": newest_extracted_published_at,
        "newer_than_newest_extracted": {
            "count": len(newer_rows),
            "video_ids": [r["video_id"] for r in newer_rows],
            "rows": newer_rows,
        },
        "missing_total": len(missing_rows),
        "missing_allowed": sum(1 for r in missing_rows if r["scan_allowed"]),
        "missing_excluded": sum(1 for r in missing_rows if not r["scan_allowed"]),
        "missing_without_transcript": sum(1 for r in missing_rows if not r["transcript_available"]),
        "by_channel": by_channel,
        "allowed_video_ids": allowed_ids,
        "excluded_video_ids": excluded_ids,
        "missing": missing_rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Store the stored-transcript gap for claim extraction."
    )
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, help="project data directory")
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help=f"output JSON path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--sources-file",
        default="",
        help="YouTube sources file (default: <data-dir>/youtube/sources.yaml)",
    )
    parser.add_argument(
        "--sources-config",
        default=DEFAULT_CONFIG,
        help=f"claim scan config (default: {DEFAULT_CONFIG})",
    )
    parser.add_argument("--catalog", default="", help="catalog JSONL path (optional override)")
    parser.add_argument("--processed", default="", help="processed.json path (optional override)")
    parser.add_argument("--now", default="", help="fixed timestamp for reproducible output")
    args = parser.parse_args(argv)

    doc = build_pending(
        data_dir=args.data_dir,
        sources_file=args.sources_file or None,
        config_path=args.sources_config or None,
        catalog_path=args.catalog or None,
        processed_path=args.processed or None,
        now=args.now or None,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {
        "output": str(output),
        "generated_at": doc["generated_at"],
        "catalog_ok_transcripts": doc["catalog_ok_transcripts"],
        "processed_video_sources": doc["processed_video_sources"],
        "newest_extracted_published_at": doc["newest_extracted_published_at"],
        "newer_than_newest_extracted": doc["newer_than_newest_extracted"]["count"],
        "missing_total": doc["missing_total"],
        "missing_allowed": doc["missing_allowed"],
        "missing_excluded": doc["missing_excluded"],
        "missing_without_transcript": doc["missing_without_transcript"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
