"""Incremental, idempotent claim extraction runner over YouTube and blog data.

Reads data/youtube/transcripts and data/blog; never modifies either. Writes
data/claims/{<channel_slug>/<claim_id>.json,index.jsonl,processed.json,manifest.json}.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterator

from youtube.quality import flags_for_video, load_quality_flags
from youtube.util import to_utc_iso, utcnow_iso

from .extractor import EXTRACTOR_VERSION, extract_block_claims, extract_claims
from .schema import validate_claim
from .storage import (
    build_manifest,
    claim_path,
    delete_claim_file,
    index_row,
    load_index,
    load_processed,
    save_index,
    save_processed,
    source_key,
    write_claim_file,
    write_review_markdown,
    write_testable_by_channel,
)

DEFAULT_SCAN_CONFIG = "config/claims_sources.yaml"
DEFAULT_SOURCE_TYPES = {"video": True, "blog": True, "telegram": True, "post": True}


def load_scan_config(config_path: str | Path | None = DEFAULT_SCAN_CONFIG) -> dict[str, Any]:
    config: dict[str, Any] = {
        "default_scan": True,
        "source_types": dict(DEFAULT_SOURCE_TYPES),
        "channels": {},
    }
    if not config_path:
        return config
    path = Path(config_path)
    if not path.exists():
        return config
    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return config
    if not isinstance(data, dict):
        return config
    config["default_scan"] = bool(data.get("default_scan", True))
    source_types = data.get("source_types")
    if isinstance(source_types, dict):
        for key, value in source_types.items():
            config["source_types"][str(key)] = bool(value)
    channels: dict[str, Any] = {}
    for entry in data.get("channels") or []:
        if not isinstance(entry, dict):
            continue
        channel_id = str(entry.get("channel_id") or "").strip()
        slug = str(entry.get("slug") or "").strip()
        name = str(entry.get("name") or "").strip()
        for key in (channel_id, slug, name.lower()):
            if key:
                channels[key] = entry
    config["channels"] = channels
    return config


def scan_allowed(
    source_type: str,
    meta: dict[str, Any],
    channel_slug: str,
    config: dict[str, Any],
) -> bool:
    channels = config.get("channels") or {}
    entry = None
    for key in (
        str(meta.get("channel_id") or "").strip(),
        str(channel_slug or "").strip(),
        str(meta.get("channel") or "").strip().lower(),
    ):
        if key and key in channels:
            entry = channels[key]
            break
    if entry is not None:
        overrides = entry.get("source_types")
        if isinstance(overrides, dict) and source_type in overrides:
            return bool(overrides[source_type])
        if "scan" in entry:
            return bool(entry["scan"])
    source_types = config.get("source_types") or {}
    if source_type in source_types:
        return bool(source_types[source_type])
    return bool(config.get("default_scan", True))


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    return slug or "unknown"


def load_channel_slugs(sources_file: str | Path | None = None) -> dict[str, str]:
    """Map channel id and lower-case channel name to the stable channel slug."""
    path = Path(sources_file) if sources_file else None
    mapping: dict[str, str] = {}
    if path is None or not path.exists():
        return mapping
    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        return mapping
    for channel in data.get("channels") or []:
        if not isinstance(channel, dict):
            continue
        slug = str(channel.get("slug") or "").strip()
        if not slug:
            continue
        channel_id = str(channel.get("channel_id") or "").strip()
        name = str(channel.get("name") or "").strip()
        if channel_id:
            mapping[channel_id] = slug
        if name:
            mapping[name.lower()] = slug
            mapping[slug] = slug
    return mapping


def _resolve_slug(meta: dict[str, Any], slug_map: dict[str, str], fallback: str | None = None) -> str:
    channel_id = str(meta.get("channel_id") or "")
    name = str(meta.get("channel") or "")
    if channel_id and channel_id in slug_map:
        return slug_map[channel_id]
    if name.lower() in slug_map:
        return slug_map[name.lower()]
    return fallback or slugify(name)


def _youtube_sources(
    data_dir: Path, slug_map: dict[str, str]
) -> Iterator[dict[str, Any]]:
    root = data_dir / "youtube" / "transcripts"
    if not root.exists():
        return
    for path in sorted(root.glob("*/*.jsonl")):
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                text = str(row.get("text") or "")
                if not text.strip():
                    continue
                channel = str(row.get("channel_name") or row.get("channel") or "unknown")
                channel_id = str(row.get("channel_id") or "unknown")
                meta = {
                    "channel": channel,
                    "channel_id": channel_id,
                    "source_type": "video",
                    "source_id": str(row.get("video_id") or ""),
                    "source_url": row.get("url"),
                    "published_at": to_utc_iso(row.get("published_at")),
                    "title": str(row.get("title") or ""),
                    "description": str(row.get("description") or ""),
                    "language": str(row.get("language") or "unknown"),
                }
                if not meta["source_id"]:
                    continue
                yield {
                    "key": source_key("video", meta["source_id"]),
                    "meta": meta,
                    "text": text,
                    "channel_slug": _resolve_slug(meta, slug_map),
                }


def _blog_source_type(source_type: str | None) -> str:
    st = str(source_type or "").lower()
    if st == "telegram":
        return "telegram"
    if st in ("x", "twitter", "post"):
        return "post"
    return "blog"


def _blog_sources(
    data_dir: Path, slug_map: dict[str, str]
) -> Iterator[dict[str, Any]]:
    index = data_dir / "blog" / "index.jsonl"
    if not index.exists():
        return
    with index.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            item_id = str(row.get("item_id") or "")
            channel_slug = str(row.get("channel_slug") or "")
            if not item_id or not channel_slug:
                continue
            item_path = data_dir / "blog" / channel_slug / f"{item_id}.json"
            if not item_path.exists():
                continue
            try:
                item = json.loads(item_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            text = str(item.get("text") or "")
            if not text.strip():
                continue
            source_type = _blog_source_type(item.get("source_type") or row.get("source_type"))
            meta = {
                "channel": str(item.get("channel_name") or row.get("channel_name") or "unknown"),
                "channel_id": str(item.get("channel_id") or row.get("channel_id") or "unknown"),
                "source_type": source_type,
                "source_id": item_id,
                "source_url": item.get("url") or row.get("url"),
                "published_at": to_utc_iso(item.get("published_at") or row.get("published_at")),
                "title": str(item.get("title") or row.get("title") or ""),
                "description": str(item.get("description") or row.get("description") or ""),
                "language": str(item.get("language") or row.get("language") or "unknown"),
            }
            yield {
                "key": source_key(source_type, meta["source_id"]),
                "meta": meta,
                "text": text,
                "channel_slug": channel_slug or _resolve_slug(meta, slug_map),
            }


def _matches_channel(source: dict[str, Any], spec: str) -> bool:
    if not spec or spec.strip().lower() == "all":
        return True
    meta = source["meta"]
    haystack = " ".join(
        [
            str(source.get("channel_slug") or ""),
            str(meta.get("channel") or ""),
            str(meta.get("channel_id") or ""),
        ]
    ).lower()
    for token in [t.strip().lower() for t in spec.split(",") if t.strip()]:
        if token == "all" or token in haystack:
            return True
    return False


def collect_sources(
    data_dir: str | Path,
    source: str = "all",
    channel_spec: str = "all",
    sources_file: str | Path | None = None,
    config_path: str | Path | None = DEFAULT_SCAN_CONFIG,
    source_ids: set[str] | list[str] | None = None,
) -> list[dict[str, Any]]:
    data_dir = Path(data_dir)
    slug_map = load_channel_slugs(sources_file)
    config = load_scan_config(config_path)
    sources: list[dict[str, Any]] = []
    if source in ("youtube", "all"):
        sources.extend(_youtube_sources(data_dir, slug_map))
    if source in ("blog", "all"):
        sources.extend(_blog_sources(data_dir, slug_map))
    wanted_ids = {str(value) for value in (source_ids or []) if str(value)}
    selected = [
        s
        for s in sources
        if _matches_channel(s, channel_spec)
        and (
            not wanted_ids
            or str((s.get("meta") or {}).get("source_id") or "") in wanted_ids
        )
    ]
    for item in selected:
        meta = item.get("meta") or {}
        item["scan"] = scan_allowed(
            str(meta.get("source_type") or ""),
            meta,
            str(item.get("channel_slug") or ""),
            config,
        )
    selected.sort(
        key=lambda s: (
            str(s.get("channel_slug") or ""),
            str((s.get("meta") or {}).get("published_at") or ""),
            str(s.get("key") or ""),
        )
    )
    return selected


def run_extract(
    *,
    source: str = "all",
    channel_spec: str = "all",
    source_ids: set[str] | list[str] | None = None,
    limit: int = 0,
    min_confidence: float = 0.0,
    force: bool = False,
    dry_run: bool = False,
    data_dir: str | Path = "data",
    sources_file: str | Path | None = "data/youtube/sources.yaml",
    config_path: str | Path | None = DEFAULT_SCAN_CONFIG,
    now: str | None = None,
    window: str = "strict",
) -> dict[str, Any]:
    if source not in ("youtube", "blog", "all"):
        raise ValueError(f"unknown source: {source}")
    if window not in ("strict", "block"):
        raise ValueError(f"unknown window: {window}")
    data_dir = Path(data_dir)
    timestamp = now or utcnow_iso()
    config = load_scan_config(config_path)
    wanted_ids = {str(value) for value in (source_ids or []) if str(value)}
    sources = collect_sources(
        data_dir,
        source,
        channel_spec,
        sources_file,
        config_path=config_path,
        source_ids=wanted_ids or None,
    )
    if window == "block":
        sources = [
            src
            for src in sources
            if str((src.get("meta") or {}).get("source_type") or "") != "video"
        ]
    quality_flags = load_quality_flags(data_dir / "youtube")

    index_rows = load_index(data_dir)
    processed = load_processed(data_dir)
    processed_sources: dict[str, Any] = dict(processed.get("sources") or {})
    preserved_sources = {str(key) for key in (processed.get("preserved_sources") or [])}
    existing_ids = {str(row.get("claim_id")) for row in index_rows if row.get("claim_id")}

    counters = {
        "sources_seen": len(sources),
        "sources_excluded": 0,
        "sources_skipped": 0,
        "sources_quality_skipped": 0,
        "sources_processed": 0,
        "sources_with_claims": 0,
        "claims_created": 0,
        "claims_duplicates": 0,
        "claims_removed": 0,
        "claims_pruned_excluded": 0,
    }

    # Remove stored claims for sources the config now excludes from scanning.
    if not dry_run and index_rows:
        kept_rows: list[dict[str, Any]] = []
        pruned_sources: set[str] = set()
        for row in index_rows:
            row_key = source_key(str(row.get("source_type") or ""), str(row.get("source_id") or ""))
            if row_key in preserved_sources:
                kept_rows.append(row)
                continue
            allowed = scan_allowed(
                str(row.get("source_type") or ""),
                {"channel": row.get("channel"), "channel_id": row.get("channel_id")},
                str(row.get("channel_slug") or ""),
                config,
            )
            if allowed:
                kept_rows.append(row)
                continue
            claim_id = str(row.get("claim_id") or "")
            delete_claim_file(data_dir, str(row.get("channel_slug") or "unknown"), claim_id)
            existing_ids.discard(claim_id)
            pruned_sources.add(
                source_key(str(row.get("source_type") or ""), str(row.get("source_id") or ""))
            )
            counters["claims_pruned_excluded"] += 1
        index_rows = kept_rows
        for key in pruned_sources:
            processed_sources.pop(key, None)

    processed_this_run = 0
    for src in sources:
        key = src["key"]
        if not src.get("scan", True):
            counters["sources_excluded"] += 1
            if not dry_run and key not in preserved_sources:
                processed_sources.pop(key, None)
            continue
        if key in processed_sources and not force:
            counters["sources_skipped"] += 1
            continue
        meta = src["meta"]
        video_flags = (
            flags_for_video(quality_flags, str(meta.get("source_id") or ""))
            if meta.get("source_type") == "video"
            else []
        )
        if "empty" in video_flags:
            counters["sources_quality_skipped"] += 1
            continue
        if limit and processed_this_run >= int(limit):
            break
        processed_this_run += 1
        channel_slug = src["channel_slug"]

        previous_processed: dict[str, Any] = {}
        removed_for_source: list[str] = []
        if force:
            if window == "block":
                previous_processed = dict(processed_sources.get(key) or {})
            kept_rows: list[dict[str, Any]] = []
            for row in index_rows:
                row_key = source_key(str(row.get("source_type") or ""), str(row.get("source_id") or ""))
                if row_key == key and not (
                    window == "block" and row.get("field_window") != "block"
                ):
                    claim_id = str(row.get("claim_id") or "")
                    removed_for_source.append(claim_id)
                    existing_ids.discard(claim_id)
                    if not dry_run:
                        delete_claim_file(data_dir, str(row.get("channel_slug") or channel_slug), claim_id)
                else:
                    kept_rows.append(row)
            index_rows = kept_rows
            processed_sources.pop(key, None)
            if not dry_run:
                counters["claims_removed"] += len(removed_for_source)

        if window == "block":
            claims = extract_block_claims(
                src["text"],
                meta,
                min_confidence=float(min_confidence),
            )
        else:
            claims = extract_claims(
                src["text"],
                meta,
                min_confidence=float(min_confidence),
            )
        if any(flag in video_flags for flag in ("too_short", "truncated")):
            for claim in claims:
                confidence = round(max(0.0, float(claim.get("confidence") or 0.0) - 0.2), 2)
                claim["confidence"] = confidence
                claim["review"] = (
                    "pending"
                    if claim.get("testability") == "testable" and confidence >= 0.5
                    else "needs_human"
                )
        written_for_source = 0
        duplicates_for_source = 0
        for claim in claims:
            claim_id = str(claim["claim_id"])
            if claim_id in existing_ids:
                duplicates_for_source += 1
                counters["claims_duplicates"] += 1
                continue
            errors = validate_claim(claim)
            if errors:
                raise ValueError(f"claim {claim_id} failed schema validation: {errors[:3]}")
            existing_ids.add(claim_id)
            written_for_source += 1
            counters["claims_created"] += 1
            if not dry_run:
                write_claim_file(data_dir, claim, channel_slug)
                index_rows.append(index_row(claim, channel_slug))
        if written_for_source > 0:
            counters["sources_with_claims"] += 1
        counters["sources_processed"] += 1

        if not dry_run:
            if window == "block":
                prior_claims = int(previous_processed.get("claims") or 0)
                prior_duplicates = int(previous_processed.get("duplicates") or 0)
                prior_block = int(previous_processed.get("block_claims") or 0)
                processed_sources[key] = {
                    "source_type": meta["source_type"],
                    "source_id": meta["source_id"],
                    "channel_slug": channel_slug,
                    "channel": meta["channel"],
                    "claims": prior_claims + written_for_source,
                    "duplicates": prior_duplicates + duplicates_for_source,
                    "block_claims": prior_block + written_for_source,
                    "processed_at": timestamp,
                    "extractor_version": EXTRACTOR_VERSION,
                    "quality_flags": video_flags,
                }
            else:
                processed_sources[key] = {
                    "source_type": meta["source_type"],
                    "source_id": meta["source_id"],
                    "channel_slug": channel_slug,
                    "channel": meta["channel"],
                    "claims": written_for_source,
                    "duplicates": duplicates_for_source,
                    "processed_at": timestamp,
                    "extractor_version": EXTRACTOR_VERSION,
                    "quality_flags": video_flags,
                }

    last_run = {
        "at": timestamp,
        "source": source,
        "channel": channel_spec,
        "ids_filter": sorted(wanted_ids) if wanted_ids else None,
        "limit": int(limit),
        "min_confidence": float(min_confidence),
        "force": bool(force),
        "dry_run": bool(dry_run),
        **counters,
    }
    if window != "strict":
        last_run["window"] = window

    if not dry_run:
        save_index(data_dir, index_rows)
        processed_out = {
            "updated_at": timestamp,
            "sources": dict(sorted(processed_sources.items())),
        }
        if preserved_sources:
            processed_out["preserved_sources"] = sorted(preserved_sources)
        save_processed(data_dir, processed_out)
        manifest = build_manifest(index_rows, processed_out, last_run)
        review = write_review_markdown(data_dir, index_rows, timestamp)
        manifest["review_markdown"] = review
        testable_md = write_testable_by_channel(data_dir, index_rows, timestamp)
        manifest["testable_by_channel"] = testable_md
        from youtube.util import atomic_write_json

        atomic_write_json(data_dir / "claims" / "manifest.json", manifest)
    else:
        manifest = build_manifest(
            index_rows,
            {"updated_at": timestamp, "sources": processed_sources},
            last_run,
        )

    return {
        "ok": True,
        "dry_run": bool(dry_run),
        "source": source,
        "channel": channel_spec,
        "counters": counters,
        "totals_after": (manifest or {}).get("totals"),
        "manifest": manifest,
        "last_run": last_run,
    }


def build_report(
    data_dir: str | Path = "data",
    top: int = 5,
    view: str = "testable",
) -> dict[str, Any]:
    """Report counts per channel and per testability from the stored index.

    view="testable" (default) shows testable + partly_testable claims only.
    view="all" also includes not_testable claims.
    """
    if view not in ("testable", "all"):
        raise ValueError(f"unknown view: {view}")
    data_dir = Path(data_dir)
    rows = load_index(data_dir)
    by_testability: dict[str, int] = {"testable": 0, "partly_testable": 0, "not_testable": 0}
    for row in rows:
        testability = str(row.get("testability") or "not_testable")
        if testability in by_testability:
            by_testability[testability] += 1

    selected = (
        rows
        if view == "all"
        else [r for r in rows if str(r.get("testability") or "") in ("testable", "partly_testable")]
    )
    by_channel: dict[str, dict[str, Any]] = {}
    for row in selected:
        slug = str(row.get("channel_slug") or "unknown")
        entry = by_channel.setdefault(
            slug,
            {
                "channel": row.get("channel"),
                "channel_id": row.get("channel_id"),
                "total": 0,
                "testable": 0,
                "partly_testable": 0,
                "not_testable": 0,
            },
        )
        entry["total"] += 1
        testability = str(row.get("testability") or "not_testable")
        if testability in entry:
            entry[testability] += 1

    ranked = sorted(
        selected,
        key=lambda r: (-float(r.get("confidence") or 0.0), str(r.get("claim_id") or "")),
    )[: max(0, int(top))]
    top_claims: list[dict[str, Any]] = []
    for row in ranked:
        slug = str(row.get("channel_slug") or "unknown")
        claim_id = str(row.get("claim_id") or "")
        path = claim_path(data_dir, slug, claim_id)
        claim: dict[str, Any] | None = None
        if path.exists():
            try:
                claim = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                claim = None
        if claim is None:
            claim = dict(row)
        top_claims.append(
            {
                "claim_id": claim_id,
                "channel": claim.get("channel"),
                "channel_slug": slug,
                "testability": claim.get("testability"),
                "confidence": claim.get("confidence"),
                "assets": claim.get("assets"),
                "timeframe": claim.get("timeframe"),
                "direction": claim.get("direction"),
                "quoted_text": claim.get("quoted_text"),
            }
        )

    return {
        "total_claims": len(rows),
        "view": view,
        "view_claims": len(selected),
        "hidden_not_testable": len(rows) - len(selected),
        "by_channel": dict(sorted(by_channel.items())),
        "by_testability": by_testability,
        "top_claims": top_claims,
    }


def format_report(report: dict[str, Any]) -> str:
    view = str(report.get("view") or "testable")
    lines: list[str] = []
    lines.append(
        f"Claim report: total {report['total_claims']} claims | view={view} "
        f"({report.get('view_claims', report['total_claims'])} claims shown, "
        f"hidden not_testable={report.get('hidden_not_testable', 0)})"
    )
    lines.append("")
    lines.append("By channel and testability:")
    columns = ["testable", "partly_testable"]
    if view == "all":
        columns.append("not_testable")
    columns.append("total")
    header = f"{'channel_slug':<24} " + " ".join(f"{c:>14}" for c in columns)
    lines.append(header)
    lines.append("-" * len(header))
    for slug, entry in (report.get("by_channel") or {}).items():
        values = " ".join(f"{entry.get(c, 0):>14}" for c in columns)
        lines.append(f"{slug:<24} {values}")
    lines.append("")
    lines.append("By testability (all stored claims):")
    for key in ("testable", "partly_testable", "not_testable"):
        lines.append(f"  {key}: {(report.get('by_testability') or {}).get(key, 0)}")
    top_claims = report.get("top_claims") or []
    if top_claims:
        lines.append("")
        lines.append(f"Top {len(top_claims)} by confidence:")
        for claim in top_claims:
            quote = " ".join(str(claim.get("quoted_text") or "").split())
            if len(quote) > 240:
                quote = quote[:237] + "..."
            lines.append(
                f"- [{claim.get('confidence')}] {claim.get('channel')} / {claim.get('testability')} "
                f"| assets={claim.get('assets')} tf={claim.get('timeframe')} dir={claim.get('direction')}"
            )
            lines.append(f"  id={claim.get('claim_id')}")
            lines.append(f"  quote: {quote}")
    return "\n".join(lines)
