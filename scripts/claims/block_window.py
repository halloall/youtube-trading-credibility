#!/usr/bin/env python3
"""Label existing written-post claims ``strict`` and scan the block window.

The strict extraction is never re-run or changed here. Existing written-post
claim records and index rows only gain ``field_window: "strict"`` when that key
is missing. The block window is then run over written posts to add any new
``field_window: "block"`` rows (none on the current corpus), plus a report with
counts, strict-overlap and exact-quote spot check rows.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from claims.block_window import extract_block_claims  # noqa: E402
from claims.extractor import claim_signature  # noqa: E402
from claims.runner import _blog_source_type  # noqa: E402
from claims.schema import validate_claim  # noqa: E402
from claims.storage import (  # noqa: E402
    build_manifest,
    index_row,
    load_index,
    load_processed,
    manifest_path,
    save_index,
    write_claim_file,
    write_testable_by_channel,
)
from youtube.util import atomic_write_json, read_jsonl, utcnow_iso  # noqa: E402

WRITTEN_SOURCE_TYPES = {"blog", "telegram", "post"}


def _canonical_hash(items: list[Any], *, drop_window: bool = False) -> str:
    digest = hashlib.sha256()
    for item in items:
        if isinstance(item, dict) and drop_window:
            item = {k: v for k, v in item.items() if k != "field_window"}
        digest.update(
            json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
        digest.update(b"\n")
    return digest.hexdigest()


def _load_posts(data_dir: Path) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    blog_index_path = data_dir / "blog" / "index.jsonl"
    rows = read_jsonl(blog_index_path) if blog_index_path.exists() else []
    by_id = {str(r.get("item_id") or ""): r for r in rows if r.get("item_id")}
    processed = load_processed(data_dir).get("sources") or {}
    processed_written_keys = {
        key
        for key, entry in processed.items()
        if str(entry.get("source_type") or "") in WRITTEN_SOURCE_TYPES
    }
    return rows, by_id, {"processed": processed, "processed_written_keys": processed_written_keys}


def _post_meta(item: dict[str, Any], row: dict[str, Any], item_id: str) -> dict[str, Any]:
    source_type = _blog_source_type(item.get("source_type") or row.get("source_type"))
    return {
        "channel": str(item.get("channel_name") or row.get("channel_name") or "unknown"),
        "channel_id": str(item.get("channel_id") or row.get("channel_id") or "unknown"),
        "source_type": source_type,
        "source_id": item_id,
        "source_url": item.get("url") or row.get("url"),
        "published_at": item.get("published_at") or row.get("published_at"),
        "title": str(item.get("title") or row.get("title") or ""),
        "language": str(item.get("language") or row.get("language") or "unknown"),
    }


def _scan_block_window(
    data_dir: Path,
    blog_index: list[dict[str, Any]],
    processed_written_keys: set[str],
    existing_ids: set[str],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    scanned = 0
    scanned_processed = 0
    scanned_unprocessed = 0
    nonempty = 0
    block_claims: list[dict[str, Any]] = []
    for row in blog_index:
        item_id = str(row.get("item_id") or "")
        slug = str(row.get("channel_slug") or "")
        if not item_id or not slug:
            continue
        item_path = data_dir / "blog" / slug / f"{item_id}.json"
        if not item_path.exists():
            continue
        try:
            item = json.loads(item_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        text = str(item.get("text") or "")
        if not text.strip():
            continue
        nonempty += 1
        meta = _post_meta(item, row, item_id)
        if meta["source_type"] not in WRITTEN_SOURCE_TYPES:
            continue
        scanned += 1
        key = f"{meta['source_type']}:{item_id}"
        if key in processed_written_keys:
            scanned_processed += 1
        else:
            scanned_unprocessed += 1
        for claim in extract_block_claims(text, meta, min_confidence=0.0):
            if claim["claim_id"] in existing_ids:
                claim_id = claim["claim_id"]
                claim = {**claim, "claim_id": f"{claim_id[:12]}b{claim_id[13:]}"}
            block_claims.append({**claim, "_channel_slug": slug, "_source_key": key})
    summary = {
        "blog_index_rows": len(blog_index),
        "blog_index_nonempty": nonempty,
        "written_posts_scanned": scanned,
        "processed_written_posts_scanned": scanned_processed,
        "unprocessed_written_posts_scanned": scanned_unprocessed,
        "block_rows": len(block_claims),
        "block_testable": sum(1 for c in block_claims if c.get("testability") == "testable"),
        "block_partly_testable": sum(
            1 for c in block_claims if c.get("testability") == "partly_testable"
        ),
        "block_not_testable": sum(
            1 for c in block_claims if c.get("testability") == "not_testable"
        ),
        "by_channel": dict(Counter(c["channel"] for c in block_claims)),
    }
    return block_claims, summary


def build_report(
    data_dir: Path,
    *,
    apply: bool = True,
    limit_report_rows: int = 10,
) -> dict[str, Any]:
    index_rows = load_index(data_dir)
    original_rows = [dict(r) for r in index_rows]
    processed = load_processed(data_dir)
    processed_sources = processed.get("sources") or {}
    processed_written_keys = {
        key
        for key, entry in processed_sources.items()
        if str(entry.get("source_type") or "") in WRITTEN_SOURCE_TYPES
    }

    written_rows = [
        r for r in index_rows if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
    ]
    strict_rows = [
        r
        for r in written_rows
        if r.get("field_window") != "block"
    ]
    strict_before = {
        "written_claims": len(written_rows),
        "testable": sum(1 for r in written_rows if r.get("testability") == "testable"),
        "partly_testable": sum(
            1 for r in written_rows if r.get("testability") == "partly_testable"
        ),
        "not_testable": sum(1 for r in written_rows if r.get("testability") == "not_testable"),
        "index_testable_all_claims": sum(
            1 for r in index_rows if r.get("testability") == "testable"
        ),
    }
    strict_hash_before = _canonical_hash(written_rows, drop_window=True)

    # Strict-overlap signatures use only pre-existing (non-block) testable claims.
    strict_testable_signatures: dict[str, set[str]] = {}
    for row in strict_rows:
        if row.get("testability") != "testable":
            continue
        key = f"{row.get('source_type')}:{row.get('source_id')}"
        strict_testable_signatures.setdefault(key, set()).add(claim_signature(row))

    # 1. Label existing written-post claims strict; change no other field.
    labeled_files = 0
    already_labeled_files = 0
    missing_files = 0
    strict_files_before: list[dict[str, Any]] = []
    strict_files: list[dict[str, Any]] = []
    for row in strict_rows:
        claim_id = str(row.get("claim_id") or "")
        slug = str(row.get("channel_slug") or "unknown")
        path = data_dir / "claims" / slug / f"{claim_id}.json"
        if not path.exists():
            missing_files += 1
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        strict_files_before.append(dict(record))
        if record.get("field_window") not in ("strict", "block"):
            record["field_window"] = "strict"
            labeled_files += 1
            if apply:
                atomic_write_json(path, record)
        else:
            already_labeled_files += 1
        strict_files.append(record)

    strict_files_hash_before = _canonical_hash(strict_files_before, drop_window=True)
    for row in strict_rows:
        if row.get("field_window") not in ("strict", "block"):
            row["field_window"] = "strict"

    # 2. Scan the separate block window and add new block rows only.
    blog_index, _, extras = _load_posts(data_dir)
    existing_ids = {str(r.get("claim_id") or "") for r in index_rows}
    block_claims, scan_summary = _scan_block_window(
        data_dir,
        blog_index,
        extras["processed_written_keys"],
        existing_ids,
    )
    for claim in block_claims:
        if claim.get("testability") == "testable" and validate_claim(
            {k: v for k, v in claim.items() if not k.startswith("_")}
        ):
            raise RuntimeError(f"invalid block claim: {claim.get('claim_id')}")

    overlap = 0
    new_index_rows_assigned: set[str] = set()
    spot_check: list[dict[str, Any]] = []
    for claim in block_claims:
        clean = {k: v for k, v in claim.items() if not k.startswith("_")}
        slug = str(claim["_channel_slug"])
        key = str(claim["_source_key"])
        if (
            clean.get("testability") == "testable"
            and claim_signature(clean) in strict_testable_signatures.get(key, set())
        ):
            overlap += 1
        if clean["claim_id"] in new_index_rows_assigned:
            continue
        new_index_rows_assigned.add(clean["claim_id"])
        if apply:
            write_claim_file(data_dir, clean, slug)
        if clean.get("testability") == "testable" and len(spot_check) < limit_report_rows:
            sources = clean.get("field_sources") or {}
            spot_check.append(
                {
                    "claim_id": clean["claim_id"],
                    "channel": clean.get("channel"),
                    "source_type": clean.get("source_type"),
                    "source_id": clean.get("source_id"),
                    "source_url": clean.get("source_url"),
                    "published_at": clean.get("published_at"),
                    "assets": clean.get("assets"),
                    "timeframe": clean.get("timeframe"),
                    "direction": clean.get("direction"),
                    "entry_rule": clean.get("entry_rule"),
                    "exit_rule": clean.get("exit_rule"),
                    "stop_rule": clean.get("stop_rule"),
                    "entry_distance_chars": (sources.get("entry_rule") or {}).get("distance_chars"),
                    "exit_distance_chars": (sources.get("exit_rule") or {}).get("distance_chars"),
                    "stop_distance_chars": (sources.get("stop_rule") or {}).get("distance_chars"),
                    "entry_quote": (sources.get("entry_rule") or {}).get("quote"),
                    "exit_quote": (sources.get("exit_rule") or {}).get("quote"),
                    "stop_quote": (sources.get("stop_rule") or {}).get("quote"),
                }
            )
        index_rows.append(index_row(clean, slug))

    if apply:
        save_index(data_dir, index_rows)
        if block_claims:
            manifest = build_manifest(index_rows, processed, processed.get("last_run"))
            manifest["field_window_counts"] = {
                "strict": sum(
                    1
                    for r in index_rows
                    if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
                    and r.get("field_window") == "strict"
                ),
                "block": sum(
                    1
                    for r in index_rows
                    if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
                    and r.get("field_window") == "block"
                ),
            }
            atomic_write_json(manifest_path(data_dir), manifest)
            write_testable_by_channel(data_dir, index_rows, utcnow_iso())

    # 3. Verify strict rows and files changed only by the new label.
    strict_unchanged = (
        _canonical_hash(written_rows, drop_window=True) == strict_hash_before
        and _canonical_hash(strict_files, drop_window=True) == strict_files_hash_before
        and len(strict_files) == len(strict_files_before)
    )
    if not strict_unchanged:
        raise RuntimeError("strict written claims changed unexpectedly")
    original_by_id = {str(r.get("claim_id") or ""): r for r in original_rows}
    for row in index_rows:
        old = original_by_id.get(str(row.get("claim_id") or ""))
        if old is None:
            continue
        old_without = {k: v for k, v in old.items() if k != "field_window"}
        new_without = {k: v for k, v in row.items() if k != "field_window"}
        if old_without != new_without:
            raise RuntimeError(f"existing index row changed: {row.get('claim_id')}")

    strict_after = {
        "written_claims": sum(
            1 for r in index_rows if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
        ),
        "strict_written_claims": sum(
            1
            for r in index_rows
            if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
            and r.get("field_window") != "block"
        ),
        "block_written_claims": sum(
            1
            for r in index_rows
            if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
            and r.get("field_window") == "block"
        ),
        "testable": sum(
            1 for r in index_rows if r.get("testability") == "testable"
        ),
        "strict_written_testable": sum(
            1
            for r in index_rows
            if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
            and r.get("field_window") != "block"
            and r.get("testability") == "testable"
        ),
        "block_written_testable": sum(
            1
            for r in index_rows
            if str(r.get("source_type") or "") in WRITTEN_SOURCE_TYPES
            and r.get("field_window") == "block"
            and r.get("testability") == "testable"
        ),
        "index_testable_all_claims": sum(
            1 for r in index_rows if r.get("testability") == "testable"
        ),
    }
    report = {
        "generated_at": utcnow_iso(),
        "window": "block_3000",
        "block_max_chars": 3000,
        "scope": {
            "written_source_types": sorted(WRITTEN_SOURCE_TYPES),
            "processed_written_sources": len(processed_written_keys),
            "blog_index_rows": len(blog_index),
            **scan_summary,
        },
        "strict": {
            "before": strict_before,
            "after": strict_after,
            "existing_written_claims_labeled_strict": labeled_files,
            "existing_written_claims_already_labeled": already_labeled_files,
            "missing_claim_files": missing_files,
            "strict_claims_unchanged": strict_unchanged,
            "strict_window_changed": False,
        },
        "block_window": {
            "new_rows": len(block_claims),
            "new_testable": sum(1 for c in block_claims if c.get("testability") == "testable"),
            "new_partly_testable": sum(
                1 for c in block_claims if c.get("testability") == "partly_testable"
            ),
            "new_not_testable": sum(
                1 for c in block_claims if c.get("testability") == "not_testable"
            ),
            "overlap_pass_strict": overlap,
            "spot_check_rows": len(spot_check),
            "spot_check": spot_check,
            "spot_check_note": (
                "No block-window claim is testable, so there are no qualifying rows to "
                "spot-check; the block window added no rows."
                if not block_claims
                else ""
            ),
        },
        "specs_backtests_scorecards_site_changed": False,
        "paid_spend": 0,
        "note": (
            "Strict window, thresholds, caps, costs and non-block claims are unchanged. "
            "Block window is an independent new-row pass; fewer than 10 testable block "
            "claims means no specs, backtests, scorecards or site rebuild."
        ),
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--report", default="data/claims/block_window_report.json")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    data_dir = Path(args.data_dir)
    report = build_report(data_dir, apply=not args.dry_run)
    report_path = Path(args.report)
    if not report_path.is_absolute():
        report_path = data_dir / "claims" / "block_window_report.json"
    if not args.dry_run:
        atomic_write_json(report_path, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
