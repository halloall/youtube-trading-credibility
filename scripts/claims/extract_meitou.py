#!/usr/bin/env python3
"""Extract rule-based claims from stored free 美投讲美股 written posts (offline).

Reads the stored blog items in ``data/blog/meitou/`` that are indexed in
``data/blog/index.jsonl`` and runs the existing deterministic rule extractor
(``claims.extractor.extract_claims``) with ``source_type: blog``. Each claim
keeps the stored post URL, publish date and an exact quote window from the
stored text. No network, model, login, paid service or scan-switch change.

Posts already processed (``processed.json``) or already present in the claim
index by source id / URL are not extracted again. The channel keeps
``scan: false`` in ``config/claims_sources.yaml``; its processed source keys
are recorded in ``processed.json`` under ``preserved_sources`` so a later
generic extract run with the unchanged config does not prune these claims.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from claims.exporter import export_claims_parquet  # noqa: E402
from claims.extractor import EXTRACTOR_VERSION, extract_claims  # noqa: E402
from claims.runner import load_channel_slugs  # noqa: E402
from claims.schema import validate_claim  # noqa: E402
from claims.storage import (  # noqa: E402
    build_manifest,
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
from youtube.util import atomic_write_json, atomic_write_text, utcnow_iso  # noqa: E402

DEFAULT_DATA_DIR = "data"
DEFAULT_REPORT = "data/claims/meitou_claims_report.json"
DEFAULT_DOCS = "docs/claims-meitou.md"
CHANNEL_ID = "UCBUH38E0ngqvmTqdchWunwQ"
CHANNEL_NAME = "美投讲美股"
CHANNEL_SLUG = "meitou"


def post_kind(url: str) -> str:
    text = str(url or "")
    if "/whisper/" in text:
        return "whisper"
    if "/tofu/" in text:
        return "tofu"
    return "other"


def load_meitou_posts(data_dir: str | Path) -> list[dict[str, Any]]:
    data = Path(data_dir)
    index_path = data / "blog" / "index.jsonl"
    posts: list[dict[str, Any]] = []
    if not index_path.is_file():
        return posts
    with index_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if str(row.get("channel_slug") or "") != CHANNEL_SLUG and str(row.get("channel_id") or "") != CHANNEL_ID:
                continue
            item_id = str(row.get("item_id") or "")
            if not item_id:
                continue
            item_path = data / "blog" / CHANNEL_SLUG / f"{item_id}.json"
            if not item_path.is_file():
                continue
            try:
                item = json.loads(item_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            url = str(item.get("url") or row.get("url") or "")
            posts.append(
                {
                    "item_id": item_id,
                    "kind": post_kind(url),
                    "title": str(item.get("title") or row.get("title") or ""),
                    "url": url,
                    "published_at": item.get("published_at") or row.get("published_at"),
                    "char_count": int(item.get("char_count") or len(str(item.get("text") or ""))),
                    "channel": str(item.get("channel_name") or row.get("channel_name") or CHANNEL_NAME),
                    "channel_id": str(item.get("channel_id") or row.get("channel_id") or CHANNEL_ID),
                    "language": str(item.get("language") or row.get("language") or "zh-Hans"),
                    "text": str(item.get("text") or ""),
                }
            )
    posts.sort(key=lambda p: (str(p.get("published_at") or ""), str(p["item_id"])))
    return posts


def missing_fields(claim: dict[str, Any]) -> list[str]:
    """Return the named missing fields of a partly_testable claim."""
    if str(claim.get("testability") or "") != "partly_testable":
        return []
    one = claim.get("missing_field")
    if one:
        return [str(one)]
    reason = str(claim.get("testability_reason") or "")
    match = re.search(r"Missing:\s*([^.;]+)", reason)
    if match:
        parts = [p.strip() for p in match.group(1).split(",") if p.strip()]
        if parts:
            return parts
    return []


def shape_label(claim: dict[str, Any]) -> str:
    testability = str(claim.get("testability") or "not_testable")
    reason = " ".join(str(claim.get("testability_reason") or "").split())
    short = " ".join(str(claim.get("short_reason") or "").split())
    if testability == "testable":
        return "testable"
    if testability == "partly_testable":
        fields = missing_fields(claim)
        if fields:
            return "partly_testable — missing " + ", ".join(fields)
        policy = re.match(r"Policy\s+([a-z_]+):", reason) or re.match(r"Policy\s+([a-z_]+):", short)
        if policy:
            return "partly_testable — policy " + policy.group(1)
        return "partly_testable — other: " + (reason or short or "no reason")[:120]
    if reason:
        return "not_testable — " + reason[:120]
    return "not_testable — " + (short or "no reason")[:120]


def _missing_cell(claims: list[dict[str, Any]]) -> str:
    counts: Counter[str] = Counter()
    for claim in claims:
        if str(claim.get("testability") or "") != "partly_testable":
            continue
        fields = missing_fields(claim)
        if fields:
            counts[" / ".join(fields)] += 1
        else:
            label = shape_label(claim)
            counts[label.replace("partly_testable — ", "")] += 1
    if not counts:
        return "—"
    return "; ".join(f"{name} ×{count}" for name, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def _escape(value: Any) -> str:
    return " ".join(str(value or "").split()).replace("|", "\\|")


def build_docs(summary: dict[str, Any], posts: list[dict[str, Any]], shapes: list[dict[str, Any]]) -> str:
    lines = [
        "# 美投讲美股 free written posts: claims by post (2027-01-01)",
        "",
        "Source store: `data/blog/meitou/` (`data/blog/index.jsonl`). Extractor: existing deterministic "
        "`claims.extractor.extract_claims` (`rules-v2`) with `source_type: blog`, strict sentence window. "
        "Stored text only; no network, model, login or paid service. Each claim stores the post URL and "
        "publish date and keeps an exact stored quote window. The channel keeps `scan: false` in "
        "`config/claims_sources.yaml`; processed source keys are recorded under `preserved_sources` in "
        "`data/claims/processed.json` so a later generic extract run does not prune them.",
        "",
        "## Summary",
        "",
        "| Measure | Value |",
        "| --- | ---: |",
        f"| Stored posts in `data/blog/meitou/` | {summary['posts_total']} |",
        f"| — `/whisper/` market articles | {summary['by_kind']['whisper']['posts']} |",
        f"| — `/tofu/` transcript pages | {summary['by_kind']['tofu']['posts']} |",
        f"| Posts that already had claims before this pass | {summary['posts_already_with_claims']} |",
        f"| Posts already processed before this pass | {summary['posts_already_processed']} |",
        f"| Posts extracted in this pass | {summary['posts_extracted']} |",
        f"| Posts with at least one claim after this pass | {summary['posts_with_claims']} |",
        f"| Posts with zero claims | {summary['posts_zero_claims']} |",
        f"| Claims stored for 美投讲美股 | {summary['claims_total']} |",
        f"| Claims created in this pass | {summary['claims_created']} |",
        f"| Duplicate claim signatures skipped | {summary['claims_duplicates']} |",
        f"| Testable | {summary['testable']} |",
        f"| Partly testable | {summary['partly_testable']} |",
        f"| — partly with a missing field named | {summary['partly_with_missing_field_named']} |",
        f"| — partly one-field-short (`missing_field` set) | {summary['partly_one_field_named']} |",
        f"| Not testable | {summary['not_testable']} |",
        "",
        "## By post kind / shape",
        "",
        "| Post kind | Posts | Posts with claims | Claims | Testable | Partly | Partly with missing field named | Not testable |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for kind in ("whisper", "tofu", "other"):
        row = summary["by_kind"].get(kind)
        if not row:
            continue
        lines.append(
            f"| {kind} | {row['posts']} | {row['posts_with_claims']} | {row['claims']} | {row['testable']} | "
            f"{row['partly_testable']} | {row['partly_with_missing_field_named']} | {row['not_testable']} |"
        )
    lines.extend(
        [
            "",
            "## Claim shapes",
            "",
            "| Shape | Claims | Testable | Partly | Partly with missing field named | Not testable |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in shapes:
        lines.append(
            f"| {_escape(row['shape'])} | {row['claims']} | {row['testable']} | {row['partly_testable']} | {row['partly_with_missing_field_named']} | {row['not_testable']} |"
        )
    lines.extend(
        [
            "",
            "## Per-post table",
            "",
            "| # | item_id | kind | date | title | url | chars | claims | testable | partly | not | missing fields (partly) |",
            "| ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for index, post in enumerate(posts, start=1):
        date = str(post.get("published_at") or "")[:10]
        url = str(post.get("url") or "")
        title = _escape(post.get("title"))
        lines.append(
            f"| {index} | `{post['item_id']}` | {post['kind']} | {date} | {title} | {url} | "
            f"{post['char_count']} | {post['claims']} | {post['testable']} | {post['partly_testable']} | "
            f"{post['not_testable']} | {_escape(post.get('missing_fields') or '—')} |"
        )
    return "\n".join(lines).rstrip() + "\n"


def ingest(
    data_dir: str | Path = DEFAULT_DATA_DIR,
    report_path: str | Path | None = DEFAULT_REPORT,
    docs_path: str | Path | None = DEFAULT_DOCS,
    now: str | None = None,
) -> dict[str, Any]:
    data = Path(data_dir)
    timestamp = now or utcnow_iso()
    posts = load_meitou_posts(data)
    index_rows = load_index(data)
    existing_ids = {str(row.get("claim_id")) for row in index_rows if row.get("claim_id")}
    existing_blog_ids = {
        str(row.get("source_id") or "")
        for row in index_rows
        if str(row.get("source_type") or "") == "blog"
    }
    existing_urls = {str(row.get("source_url") or "") for row in index_rows if row.get("source_url")}
    processed = load_processed(data)
    processed_sources: dict[str, Any] = dict(processed.get("sources") or {})
    preserved_sources = {str(key) for key in (processed.get("preserved_sources") or [])}
    slugs = load_channel_slugs(data / "youtube" / "sources.yaml")
    channel_slug = slugs.get(CHANNEL_ID) or slugs.get(CHANNEL_NAME.lower()) or CHANNEL_SLUG

    already_with_claims = 0
    already_processed = 0
    pending: list[dict[str, Any]] = []
    for post in posts:
        key = source_key("blog", post["item_id"])
        has_claim = post["item_id"] in existing_blog_ids or (post["url"] and post["url"] in existing_urls)
        if has_claim:
            already_with_claims += 1
        if key in processed_sources:
            already_processed += 1
        if has_claim or key in processed_sources:
            continue
        if not post["text"].strip():
            processed_sources[key] = {
                "source_type": "blog",
                "source_id": post["item_id"],
                "channel_slug": channel_slug,
                "channel": post["channel"],
                "claims": 0,
                "duplicates": 0,
                "processed_at": timestamp,
                "extractor_version": EXTRACTOR_VERSION,
                "quality_flags": [],
            }
            preserved_sources.add(key)
            continue
        pending.append(post)

    claims_created = 0
    claims_duplicates = 0
    created_by_post: dict[str, int] = {}
    for post in pending:
        meta = {
            "channel": post["channel"],
            "channel_id": post["channel_id"],
            "source_type": "blog",
            "source_id": post["item_id"],
            "source_url": post["url"],
            "published_at": post["published_at"],
            "title": post["title"],
            "description": "",
            "language": post["language"],
        }
        claims = extract_claims(post["text"], meta, field_window="strict")
        written = 0
        duplicates = 0
        for claim in claims:
            claim_id = str(claim["claim_id"])
            if claim_id in existing_ids:
                duplicates += 1
                claims_duplicates += 1
                continue
            errors = validate_claim(claim)
            if errors:
                raise ValueError(f"claim {claim_id} failed schema validation: {errors[:3]}")
            existing_ids.add(claim_id)
            write_claim_file(data, claim, channel_slug)
            index_rows.append(index_row(claim, channel_slug))
            written += 1
            claims_created += 1
        created_by_post[post["item_id"]] = written
        key = source_key("blog", post["item_id"])
        processed_sources[key] = {
            "source_type": "blog",
            "source_id": post["item_id"],
            "channel_slug": channel_slug,
            "channel": post["channel"],
            "claims": written,
            "duplicates": duplicates,
            "processed_at": timestamp,
            "extractor_version": EXTRACTOR_VERSION,
            "quality_flags": [],
        }
        preserved_sources.add(key)

    save_index(data, index_rows)
    processed_out: dict[str, Any] = {
        "updated_at": timestamp,
        "sources": dict(sorted(processed_sources.items())),
    }
    if preserved_sources:
        processed_out["preserved_sources"] = sorted(preserved_sources)
    save_processed(data, processed_out)

    manifest_path = data / "claims" / "manifest.json"
    old_manifest: dict[str, Any] = {}
    if manifest_path.is_file():
        try:
            old_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            old_manifest = {}
    manifest = build_manifest(index_rows, processed_out, old_manifest.get("last_run"))
    manifest["updated_at"] = timestamp
    manifest["review_markdown"] = write_review_markdown(data, index_rows, timestamp)
    manifest["testable_by_channel"] = write_testable_by_channel(data, index_rows, timestamp)

    # Group final stored claims by post (all posts, including any skipped as done).
    rows_by_source: dict[str, list[dict[str, Any]]] = {}
    for row in index_rows:
        if str(row.get("source_type") or "") == "blog" and str(row.get("channel_slug") or "") == channel_slug:
            rows_by_source.setdefault(str(row.get("source_id") or ""), []).append(row)
    url_rows: dict[str, list[dict[str, Any]]] = {}
    for row in index_rows:
        url = str(row.get("source_url") or "")
        if url and str(row.get("channel_slug") or "") == channel_slug:
            url_rows.setdefault(url, []).append(row)

    post_rows: list[dict[str, Any]] = []
    shape_counter: Counter[str] = Counter()
    shape_test: Counter[str] = Counter()
    shape_partly: Counter[str] = Counter()
    shape_partly_missing: Counter[str] = Counter()
    shape_not: Counter[str] = Counter()
    by_kind: dict[str, dict[str, int]] = {}
    for post in posts:
        claims = rows_by_source.get(post["item_id"]) or url_rows.get(post["url"], [])
        if not claims and post["item_id"] in created_by_post and created_by_post[post["item_id"]] == 0:
            claims = []
        testable = sum(1 for c in claims if c.get("testability") == "testable")
        partly = sum(1 for c in claims if c.get("testability") == "partly_testable")
        not_testable = sum(1 for c in claims if c.get("testability") == "not_testable")
        for claim in claims:
            label = shape_label(claim)
            shape_counter[label] += 1
            if claim.get("testability") == "testable":
                shape_test[label] += 1
            elif claim.get("testability") == "partly_testable":
                shape_partly[label] += 1
                if missing_fields(claim):
                    shape_partly_missing[label] += 1
            else:
                shape_not[label] += 1
        kind = post["kind"]
        bucket = by_kind.setdefault(
            kind,
            {
                "posts": 0,
                "posts_with_claims": 0,
                "claims": 0,
                "testable": 0,
                "partly_testable": 0,
                "partly_with_missing_field_named": 0,
                "partly_one_field_named": 0,
                "not_testable": 0,
            },
        )
        bucket["posts"] += 1
        bucket["posts_with_claims"] += 1 if claims else 0
        bucket["claims"] += len(claims)
        bucket["testable"] += testable
        bucket["partly_testable"] += partly
        bucket["not_testable"] += not_testable
        bucket["partly_with_missing_field_named"] += sum(
            1 for c in claims if c.get("testability") == "partly_testable" and missing_fields(c)
        )
        bucket["partly_one_field_named"] += sum(
            1 for c in claims if c.get("testability") == "partly_testable" and c.get("missing_field")
        )
        post_rows.append(
            {
                "item_id": post["item_id"],
                "kind": kind,
                "title": post["title"],
                "url": post["url"],
                "published_at": post["published_at"],
                "char_count": post["char_count"],
                "claims": len(claims),
                "testable": testable,
                "partly_testable": partly,
                "not_testable": not_testable,
                "claim_ids": [str(c.get("claim_id")) for c in claims],
                "missing_fields": _missing_cell(claims) if claims else "—",
            }
        )

    all_claims = [row for row in index_rows if str(row.get("channel_slug") or "") == channel_slug]
    summary: dict[str, Any] = {
        "at": timestamp,
        "channel": CHANNEL_NAME,
        "channel_id": CHANNEL_ID,
        "channel_slug": channel_slug,
        "source_store": "data/blog/meitou/",
        "extractor_version": EXTRACTOR_VERSION,
        "field_window": "strict",
        "posts_total": len(posts),
        "posts_already_with_claims": already_with_claims,
        "posts_already_processed": already_processed,
        "posts_extracted": len(pending),
        "posts_with_claims": sum(1 for p in post_rows if p["claims"]),
        "posts_zero_claims": sum(1 for p in post_rows if not p["claims"]),
        "claims_created": claims_created,
        "claims_duplicates": claims_duplicates,
        "claims_total": len(all_claims),
        "testable": sum(1 for c in all_claims if c.get("testability") == "testable"),
        "partly_testable": sum(1 for c in all_claims if c.get("testability") == "partly_testable"),
        "not_testable": sum(1 for c in all_claims if c.get("testability") == "not_testable"),
        "partly_with_missing_field_named": sum(
            1 for c in all_claims if c.get("testability") == "partly_testable" and missing_fields(c)
        ),
        "partly_one_field_named": sum(
            1 for c in all_claims if c.get("testability") == "partly_testable" and c.get("missing_field")
        ),
        "by_kind": {k: v for k, v in sorted(by_kind.items())},
        "shapes": [
            {
                "shape": label,
                "claims": count,
                "testable": shape_test[label],
                "partly_testable": shape_partly[label],
                "partly_with_missing_field_named": shape_partly_missing[label],
                "not_testable": shape_not[label],
            }
            for label, count in sorted(shape_counter.items(), key=lambda kv: (-kv[1], kv[0]))
        ],
        "posts": post_rows,
    }
    parquet = export_claims_parquet(data)
    summary["parquet"] = parquet
    manifest["meitou_pass"] = {
        "at": timestamp,
        "source_store": summary["source_store"],
        "posts_total": summary["posts_total"],
        "posts_already_with_claims": summary["posts_already_with_claims"],
        "posts_extracted": summary["posts_extracted"],
        "claims_created": summary["claims_created"],
        "claims_total": summary["claims_total"],
        "testability": {
            "testable": summary["testable"],
            "partly_testable": summary["partly_testable"],
            "not_testable": summary["not_testable"],
        },
        "by_kind": summary["by_kind"],
    }
    atomic_write_json(manifest_path, manifest)
    if report_path:
        atomic_write_json(Path(report_path), summary)
    if docs_path:
        atomic_write_text(Path(docs_path), build_docs(summary, post_rows, summary["shapes"]))
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract rule-based claims from stored 美投讲美股 free written posts")
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR)
    parser.add_argument("--report", default=DEFAULT_REPORT)
    parser.add_argument("--docs", default=DEFAULT_DOCS)
    parser.add_argument("--now", default="")
    args = parser.parse_args(argv)
    summary = ingest(args.data_dir, args.report, args.docs, now=args.now or None)
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k not in ("posts", "shapes")},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
