"""Claim storage: per-claim JSON, index.jsonl, processed.json and manifest.json.

Layout under ``data/claims/``:

- ``<channel_slug>/<claim_id>.json``: one full claim record per file.
- ``index.jsonl``: one light row per claim (all fields except quoted_text).
- ``processed.json``: processed source keys (including sources with 0 claims),
  used to skip already scanned transcripts/posts on later runs.
- ``manifest.json``: counts per channel, testability, source type and review.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from youtube.util import atomic_write_json, atomic_write_text, read_jsonl, write_jsonl

from .schema import CLAIM_FIELDS, INDEX_FIELDS


def claims_root(data_dir: str | Path) -> Path:
    return Path(data_dir) / "claims"


def index_path(data_dir: str | Path) -> Path:
    return claims_root(data_dir) / "index.jsonl"


def processed_path(data_dir: str | Path) -> Path:
    return claims_root(data_dir) / "processed.json"


def manifest_path(data_dir: str | Path) -> Path:
    return claims_root(data_dir) / "manifest.json"


def claim_path(data_dir: str | Path, channel_slug: str, claim_id: str) -> Path:
    return claims_root(data_dir) / str(channel_slug or "unknown") / f"{claim_id}.json"


def source_key(source_type: str, source_id: str) -> str:
    return f"{source_type}:{source_id}"


def index_row(claim: dict[str, Any], channel_slug: str) -> dict[str, Any]:
    row = {field: claim.get(field) for field in INDEX_FIELDS if field != "channel_slug"}
    row["channel_slug"] = channel_slug
    return row


def load_index(data_dir: str | Path) -> list[dict[str, Any]]:
    return read_jsonl(index_path(data_dir))


def save_index(data_dir: str | Path, rows: Iterable[dict[str, Any]]) -> None:
    ordered = sorted(
        rows,
        key=lambda r: (
            str(r.get("channel_slug") or ""),
            str(r.get("published_at") or ""),
            str(r.get("claim_id") or ""),
        ),
    )
    write_jsonl(index_path(data_dir), ordered)


def load_processed(data_dir: str | Path) -> dict[str, Any]:
    path = processed_path(data_dir)
    if not path.exists():
        return {"updated_at": None, "sources": {}}
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"updated_at": None, "sources": {}}
    if not isinstance(obj, dict) or not isinstance(obj.get("sources"), dict):
        return {"updated_at": None, "sources": {}}
    return obj


def save_processed(data_dir: str | Path, processed: dict[str, Any]) -> None:
    atomic_write_json(processed_path(data_dir), processed)


def write_claim_file(data_dir: str | Path, claim: dict[str, Any], channel_slug: str) -> Path:
    record = {field: claim.get(field) for field in CLAIM_FIELDS}
    path = claim_path(data_dir, channel_slug, str(claim["claim_id"]))
    atomic_write_json(path, record)
    return path


def load_claim_file(data_dir: str | Path, channel_slug: str, claim_id: str) -> dict[str, Any] | None:
    path = claim_path(data_dir, channel_slug, claim_id)
    if not path.exists():
        return None
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def delete_claim_file(data_dir: str | Path, channel_slug: str, claim_id: str) -> None:
    path = claim_path(data_dir, channel_slug, claim_id)
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    parent = path.parent
    try:
        if parent.exists() and not any(parent.iterdir()):
            parent.rmdir()
    except OSError:
        pass


def review_markdown_path(data_dir: str | Path) -> Path:
    return claims_root(data_dir) / "review" / "needs-human.md"


def write_review_markdown(
    data_dir: str | Path,
    rows: list[dict[str, Any]],
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Regenerate data/claims/review/needs-human.md for review=needs_human claims."""
    needs = [r for r in rows if str(r.get("review") or "") == "needs_human"]
    needs.sort(
        key=lambda r: (
            str(r.get("channel_slug") or ""),
            -float(r.get("confidence") or 0.0),
            str(r.get("claim_id") or ""),
        )
    )
    lines: list[str] = [
        "# Claims that need human review",
        "",
        f"Generated: {generated_at or ''}",
        f"Total needs_human claims: {len(needs)}",
        "",
        "For each claim set `decision:` to `accept` or `reject` (with a short reason if useful).",
        "Claim files: `data/claims/<channel_slug>/<claim_id>.json`.",
        "",
    ]
    for row in needs:
        slug = str(row.get("channel_slug") or "unknown")
        claim_id = str(row.get("claim_id") or "")
        claim = load_claim_file(data_dir, slug, claim_id) or {}
        quote = " ".join(str(claim.get("quoted_text") or "").split())
        assets = ", ".join(str(a) for a in (claim.get("assets") or [])) or "-"
        timeframe = claim.get("timeframe") or "-"
        lines.extend(
            [
                f"## {row.get('channel') or 'unknown'} - {claim_id}",
                f"- confidence: {row.get('confidence')}",
                f"- testability: {row.get('testability')}",
                f"- assets: {assets}",
                f"- timeframe: {timeframe}",
                f"- quote: {quote}",
                "",
                "decision: ",
                "",
            ]
        )
    path = review_markdown_path(data_dir)
    atomic_write_text(path, "\n".join(lines).rstrip() + "\n")
    return {"path": str(path), "count": len(needs)}


def testable_by_channel_markdown_path(data_dir: str | Path) -> Path:
    return claims_root(data_dir) / "testable_by_channel.md"


def _one_line_rule(row: dict[str, Any]) -> str:
    normalised = row.get("rules_normalised") or {}
    parts: list[str] = []
    blocks = normalised.get("entry_blocks") or []
    if blocks:
        texts = [str(b.get("text") or "").strip() for b in blocks if b.get("text")]
        if texts:
            parts.append("entry: " + " ".join(texts[:2]))
    elif row.get("entry_rule"):
        parts.append("entry: " + str(row.get("entry_rule")))
    stop = normalised.get("stop_rule")
    if stop and stop.get("text"):
        parts.append("stop: " + str(stop.get("text")))
    elif row.get("stop_rule"):
        parts.append("stop: " + str(row.get("stop_rule")))
    target = normalised.get("target_rule")
    if target and target.get("text"):
        parts.append("target/exit: " + str(target.get("text")))
    else:
        if row.get("target_rule"):
            parts.append("target: " + str(row.get("target_rule")))
        if row.get("exit_rule"):
            parts.append("exit: " + str(row.get("exit_rule")))
    line = " | ".join(parts) if parts else str(row.get("testability_reason") or "")
    line = " ".join(line.split())
    line = line.replace("|", "/")
    if len(line) > 320:
        line = line[:317].rstrip() + "..."
    return line or "-"


def write_testable_by_channel(
    data_dir: str | Path,
    rows: list[dict[str, Any]],
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Regenerate data/claims/testable_by_channel.md for all testable claims."""
    testable = [r for r in rows if str(r.get("testability") or "") == "testable"]
    by_channel: dict[str, list[dict[str, Any]]] = {}
    channels: dict[str, tuple[str, str]] = {}
    for row in rows:
        slug = str(row.get("channel_slug") or "unknown")
        channels.setdefault(
            slug,
            (str(row.get("channel") or slug), str(row.get("channel_id") or "")),
        )
        if str(row.get("testability") or "") == "testable":
            by_channel.setdefault(slug, []).append(row)
    for slug in by_channel:
        by_channel[slug].sort(
            key=lambda r: (
                str(r.get("published_at") or ""),
                str(r.get("claim_id") or ""),
            )
        )
    lines: list[str] = [
        "# Testable claims by channel",
        "",
        f"Generated: {generated_at or ''}",
        f"Total testable claims: {len(testable)}",
        "",
    ]
    for slug in sorted(channels):
        channel_rows = by_channel.get(slug, [])
        channel_name, channel_id = channels[slug]
        lines.append(f"## {channel_name} ({slug}, {channel_id}) - {len(channel_rows)} testable")
        lines.append("")
        if not channel_rows:
            lines.append("No testable claims.")
            lines.append("")
            continue
        lines.append("| claim_id | asset | timeframe | one-line rule |")
        lines.append("| --- | --- | --- | --- |")
        for row in channel_rows:
            normalised = row.get("rules_normalised") or {}
            asset = normalised.get("asset") or ", ".join(str(a) for a in (row.get("assets") or [])) or "-"
            timeframe = normalised.get("timeframe") or row.get("timeframe") or "-"
            rule = _one_line_rule(row)
            lines.append(
                f"| {row.get('claim_id') or ''} | {str(asset).replace('|', '/')} | "
                f"{str(timeframe).replace('|', '/')} | {rule} |"
            )
        lines.append("")
    if not channels:
        lines.append("No testable claims yet.")
        lines.append("")
    path = testable_by_channel_markdown_path(data_dir)
    atomic_write_text(path, "\n".join(lines).rstrip() + "\n")
    return {"path": str(path), "count": len(testable)}


def list_claim_files(data_dir: str | Path) -> list[Path]:
    root = claims_root(data_dir)
    if not root.exists():
        return []
    files: list[Path] = []
    for path in sorted(root.glob("*/*.json")):
        if path.parent.name.startswith("_") or path.parent.name == "review":
            continue
        files.append(path)
    return files


def _extractor_version() -> str:
    from .extractor import EXTRACTOR_VERSION

    return EXTRACTOR_VERSION


def build_manifest(
    rows: list[dict[str, Any]],
    processed: dict[str, Any],
    last_run: dict[str, Any] | None = None,
) -> dict[str, Any]:
    by_channel: dict[str, dict[str, Any]] = {}
    by_testability: dict[str, int] = {"testable": 0, "partly_testable": 0, "not_testable": 0}
    by_source_type: dict[str, int] = {}
    by_asset_class: dict[str, int] = {}
    by_timeframe: dict[str, int] = {}
    by_review: dict[str, int] = {"pending": 0, "accepted": 0, "rejected": 0, "needs_human": 0}

    for row in rows:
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
                "pending": 0,
                "needs_human": 0,
            },
        )
        entry["total"] += 1
        testability = str(row.get("testability") or "not_testable")
        if testability in by_testability:
            by_testability[testability] += 1
        if testability in ("testable", "partly_testable", "not_testable"):
            entry[testability] += 1
        source_type = str(row.get("source_type") or "unknown")
        by_source_type[source_type] = by_source_type.get(source_type, 0) + 1
        klass = str(row.get("asset_class") or "unknown")
        by_asset_class[klass] = by_asset_class.get(klass, 0) + 1
        timeframe = str(row.get("timeframe") or "unknown")
        by_timeframe[timeframe] = by_timeframe.get(timeframe, 0) + 1
        review = str(row.get("review") or "pending")
        if review in by_review:
            by_review[review] += 1
        if review in ("pending", "needs_human"):
            entry[review] += 1

    processed_sources = processed.get("sources") or {}
    totals = {
        "claims": len(rows),
        "channels": len(by_channel),
        "sources_processed": len(processed_sources),
        "sources_with_claims": sum(
            1 for item in processed_sources.values() if int(item.get("claims") or 0) > 0
        ),
        "testable": by_testability["testable"],
        "partly_testable": by_testability["partly_testable"],
        "not_testable": by_testability["not_testable"],
        "pending": by_review["pending"],
        "needs_human": by_review["needs_human"],
    }
    return {
        "updated_at": (last_run or {}).get("at") or processed.get("updated_at"),
        "extractor": "rule_based",
        "extractor_version": _extractor_version(),
        "totals": totals,
        "by_channel": dict(sorted(by_channel.items())),
        "by_testability": by_testability,
        "by_source_type": dict(sorted(by_source_type.items())),
        "by_asset_class": dict(sorted(by_asset_class.items())),
        "by_timeframe": dict(sorted(by_timeframe.items())),
        "by_review": by_review,
        "review_file": "data/claims/review/needs-human.md",
        "last_run": last_run,
    }
