#!/usr/bin/env python3
"""Ingest curated trading claims from public X captures in data/youtube/x_posts/.

Only posts that state a trading or track-record claim in their own text are
kept. Promotional text, opinions, news commentary, museum stories, AI-security
talk and Tesla bot clips produce no claim. Every stored claim keeps an exact
quote from the post and the X status URL as its source_url. The rule-based
extractor is not changed and no scan switch is changed.

No network calls. No login, cookies or X scraping. Output is deterministic.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from claims.extractor import make_claim_id  # noqa: E402
from claims.exporter import export_claims_parquet  # noqa: E402
from claims.runner import load_channel_slugs  # noqa: E402
from claims.schema import validate_claim  # noqa: E402
from claims.storage import (  # noqa: E402
    build_manifest,
    delete_claim_file,
    index_row,
    load_index,
    load_processed,
    save_index,
    write_claim_file,
    write_review_markdown,
    write_testable_by_channel,
)
from youtube.util import atomic_write_json, utcnow_iso  # noqa: E402

DEFAULT_DATA_DIR = "data"
DEFAULT_REPORT = "data/claims/x_post_claims_report.json"

# Posts that state a trading or track-record claim in their own text.
# All other captured posts in data/youtube/x_posts/ were read and produce no
# claim. Each entry must be an exact substring of the stored post text.
CURATED_CLAIMS: dict[str, dict[str, Any]] = {
    # XTrader猫姐美股 pinned post: a five-year track record on a conservative
    # stock account, with the 2022 drawdown and a health gap. It states no
    # ticker, timeframe, entry, stop or exit rule, so it is not_testable.
    "1904554849297224060": {
        "quote_strip_prefix": "Pinned: ",
        "claimed_result": "保守正股账户五年收益率从1月底987%降到目前912%。",
        "field_source_sentence": "保守正股账户五年收益率从1月底987%降到目前912%。",
        "claimed_numbers": {
            "win_rate_pct": None,
            "return_pct": None,
            "multiple": None,
            "trade_count": None,
            "period": "过去五年",
            "raw": ["五年收益率从1月底987%降到目前912%", "2022年"],
        },
        "testability_reason": "Track-record and strategy description only; it names no specific asset, timeframe, entry, stop or exit rule.",
    },
}


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _iter_capture_profiles(data_dir: Path):
    """Yield (capture_path, payload, profile) for every capture file and profile."""
    capture_dir = data_dir / "youtube" / "x_posts"
    if not capture_dir.is_dir():
        return
    for path in sorted(p for p in capture_dir.iterdir() if p.is_file()):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(payload, dict):
            continue
        profiles = payload.get("profiles") or []
        if not isinstance(profiles, list):
            continue
        for profile in profiles:
            if isinstance(profile, dict):
                yield path, payload, profile


def _iter_capture_posts(data_dir: Path):
    """Yield (capture_path, profile, post) for every capture file and post."""
    for path, _payload, profile in _iter_capture_profiles(data_dir):
        posts = profile.get("posts") or []
        if not isinstance(posts, list):
            continue
        for post in posts:
            if not isinstance(post, dict):
                continue
            post_id = str(post.get("id") or "").strip()
            handle = str(profile.get("handle") or "").strip().lstrip("@")
            if not post_id or not handle:
                continue
            yield path, profile, post


def _language(text: str) -> str:
    return "zh-Hans" if re.search(r"[\u4e00-\u9fff]", text) else "en"


def _build_claim(
    *,
    profile: dict[str, Any],
    post: dict[str, Any],
    channel_id: str,
    post_id: str,
    post_kind: str,
    status_url: str,
) -> dict[str, Any]:
    spec = CURATED_CLAIMS[post_id]
    raw_text = str(post.get("text") or "")
    prefix = str(spec.get("quote_strip_prefix") or "")
    quote = raw_text[len(prefix):] if prefix and raw_text.startswith(prefix) else raw_text
    quote = quote.strip()
    if not quote or quote not in raw_text:
        raise ValueError(f"curated quote for X post {post_id} is not an exact substring")
    claimed_result = str(spec.get("claimed_result") or "")
    field_sentence = str(spec.get("field_source_sentence") or "")
    for label, value in (("claimed_result", claimed_result), ("field_source_sentence", field_sentence)):
        if value and value not in raw_text:
            raise ValueError(f"{label} for X post {post_id} is not an exact substring")
    channel_name = str(profile.get("channel") or profile.get("profile_name") or handle)
    title = f"X post {post_id} ({post_kind}) — {channel_name}"
    provisional: dict[str, Any] = {
        "channel": channel_name,
        "channel_id": channel_id,
        "source_type": "post",
        "source_id": post_id,
        "source_url": status_url,
        "published_at": None,
        "title": title,
        "language": _language(raw_text),
        "quoted_text": quote,
        "context": quote,
        "asset_class": None,
        "assets": [],
        "timeframe": None,
        "direction": None,
        "regime": None,
        "entry_rule": None,
        "exit_rule": None,
        "stop_rule": None,
        "target_rule": None,
        "risk_rule": None,
        "filters": [],
        "costs_mentioned": False,
        "claimed_result": claimed_result or None,
        "claimed_numbers": spec.get("claimed_numbers")
        or {
            "win_rate_pct": None,
            "return_pct": None,
            "multiple": None,
            "trade_count": None,
            "period": None,
            "raw": [],
        },
        "filled_from_context": False,
        "context_fill_range": None,
        "context_fill_parts": [],
        "field_source": "quote",
        "field_source_sentence": field_sentence or quote,
        "context_fill_quotes": {},
        "context_fill_details": {},
        "field_sources": {},
        "rules_normalised": {
            "asset": None,
            "timeframe": None,
            "direction": None,
            "entry_blocks": None,
            "stop_rule": None,
            "target_rule": None,
        },
        "testability": "not_testable",
        "testability_reason": str(spec.get("testability_reason") or "No complete rule stated."),
        "missing_field": None,
        "short_reason": None,
        "policy_reason": None,
        "merged_count": 1,
        "confidence": 0.2,
        "extractor": "rule_based",
        "extractor_version": "x-post-curated-v1",
        "review": "needs_human",
        "field_window": "strict",
    }
    provisional["claim_id"] = make_claim_id(f"x-post:{post_id}", provisional)
    return provisional


def build_x_post_claims(data_dir: str | Path = DEFAULT_DATA_DIR) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    data_dir = Path(data_dir)
    channel_ids: dict[str, str] = {}
    channels_path = data_dir / "youtube" / "channels.yaml"
    if channels_path.is_file():
        import yaml

        raw = yaml.safe_load(channels_path.read_text(encoding="utf-8")) or {}
        for channel in raw.get("channels") or []:
            if isinstance(channel, dict) and channel.get("name"):
                channel_ids[str(channel["name"])] = str(channel.get("id") or "")
    claims: list[dict[str, Any]] = []
    post_rows: list[dict[str, Any]] = []
    profiles_seen: dict[tuple[str, str], dict[str, Any]] = {}
    seen_files: set[str] = set()
    for path, _payload, profile in _iter_capture_profiles(data_dir):
        seen_files.add(_rel(path))
        handle = str(profile.get("handle") or "").strip().lstrip("@")
        channel_name = str(profile.get("channel") or profile.get("profile_name") or handle)
        profiles_seen[(handle, channel_name)] = {
            "handle": handle,
            "channel": channel_name,
            "status": str(profile.get("status") or "ok"),
        }
    for _path, profile, post in _iter_capture_posts(data_dir):
        handle = str(profile.get("handle") or "").strip().lstrip("@")
        channel_name = str(profile.get("channel") or profile.get("profile_name") or handle)
        post_id = str(post.get("id") or "").strip()
        post_kind = str(post.get("kind") or "post").strip() or "post"
        status_url = f"https://x.com/{handle}/status/{post_id}"
        channel_id = channel_ids.get(channel_name) or str(profile.get("channel_id") or "")
        if post_id in CURATED_CLAIMS and channel_id:
            claim = _build_claim(
                profile=profile,
                post=post,
                channel_id=channel_id,
                post_id=post_id,
                post_kind=post_kind,
                status_url=status_url,
            )
            errors = validate_claim(claim)
            if errors:
                raise ValueError(f"X post claim {post_id} failed schema validation: {errors[:3]}")
            claims.append(claim)
            post_rows.append(
                {
                    "post_id": post_id,
                    "handle": handle,
                    "channel": channel_name,
                    "kind": post_kind,
                    "status_url": status_url,
                    "decision": "claim",
                    "claim_id": claim["claim_id"],
                    "testability": claim["testability"],
                }
            )
        else:
            post_rows.append(
                {
                    "post_id": post_id,
                    "handle": handle,
                    "channel": channel_name,
                    "kind": post_kind,
                    "status_url": status_url,
                    "decision": "not_trading_claim",
                    "claim_id": None,
                    "testability": None,
                }
            )
    summary = {
        "capture_files": sorted(seen_files),
        "profiles": len(profiles_seen),
        "posts_read": len(post_rows),
        "claims_produced": len(claims),
        "claims_testable": sum(1 for c in claims if c.get("testability") == "testable"),
        "claims_partly_testable": sum(1 for c in claims if c.get("testability") == "partly_testable"),
        "claims_not_testable": sum(1 for c in claims if c.get("testability") == "not_testable"),
        "posts": post_rows,
    }
    return claims, summary


def ingest(
    data_dir: str | Path = DEFAULT_DATA_DIR,
    report_path: str | Path | None = DEFAULT_REPORT,
    now: str | None = None,
) -> dict[str, Any]:
    data_dir = Path(data_dir)
    timestamp = now or utcnow_iso()
    claims, summary = build_x_post_claims(data_dir)
    slugs = load_channel_slugs(data_dir / "youtube" / "sources.yaml")
    index_rows = load_index(data_dir)
    existing_by_id = {str(r.get("claim_id")): r for r in index_rows if r.get("claim_id")}
    added = 0
    updated = 0
    for claim in claims:
        post_id = str(claim.get("source_id") or "")
        slug = (
            slugs.get(str(claim.get("channel") or "").lower())
            or slugs.get(str(claim.get("channel_id") or ""))
            or "xtrader-maojie"
        )
        # Replace any previous curated row for the same X post.
        for row in list(index_rows):
            if (
                str(row.get("channel_slug") or "") == slug
                and str(row.get("source_type") or "") == "post"
                and str(row.get("source_id") or "") == post_id
                and str(row.get("claim_id") or "") != str(claim["claim_id"])
            ):
                delete_claim_file(data_dir, slug, str(row.get("claim_id") or ""))
                index_rows.remove(row)
                existing_by_id.pop(str(row.get("claim_id") or ""), None)
        if str(claim["claim_id"]) in existing_by_id:
            updated += 1
        else:
            added += 1
        write_claim_file(data_dir, claim, slug)
        if str(claim["claim_id"]) in existing_by_id:
            for i, row in enumerate(index_rows):
                if str(row.get("claim_id")) == str(claim["claim_id"]):
                    index_rows[i] = index_row(claim, slug)
                    break
        else:
            index_rows.append(index_row(claim, slug))
            existing_by_id[str(claim["claim_id"])] = index_row(claim, slug)
        # Store the slug in the summary row for later reporting.
        for post_row in summary["posts"]:
            if post_row.get("claim_id") == claim["claim_id"]:
                post_row["channel_slug"] = slug
    save_index(data_dir, index_rows)
    processed = load_processed(data_dir)
    manifest_path = data_dir / "claims" / "manifest.json"
    old_manifest = {}
    if manifest_path.is_file():
        try:
            old_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            old_manifest = {}
    old_last_run = old_manifest.get("last_run")
    manifest = build_manifest(index_rows, processed, old_last_run)
    manifest["updated_at"] = timestamp
    manifest["review_markdown"] = write_review_markdown(data_dir, index_rows, timestamp)
    manifest["testable_by_channel"] = write_testable_by_channel(data_dir, index_rows, timestamp)
    summary["claims_added"] = added
    summary["claims_existing"] = updated
    summary["at"] = timestamp
    manifest["x_post_pass"] = {
        "at": timestamp,
        "capture_files": summary["capture_files"],
        "profiles": summary["profiles"],
        "posts_read": summary["posts_read"],
        "claims_produced": summary["claims_produced"],
        "claims_added": added,
        "claims_existing": updated,
        "testability": {
            "testable": summary["claims_testable"],
            "partly_testable": summary["claims_partly_testable"],
            "not_testable": summary["claims_not_testable"],
        },
    }
    atomic_write_json(manifest_path, manifest)
    parquet = export_claims_parquet(data_dir)
    summary["parquet"] = parquet
    if report_path:
        report = Path(report_path)
        report.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(report, summary)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest curated claims from public X captures")
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR)
    parser.add_argument("--report", default=DEFAULT_REPORT)
    parser.add_argument("--now", default="")
    args = parser.parse_args(argv)
    summary = ingest(args.data_dir, args.report, now=args.now or None)
    print(json.dumps({k: v for k, v in summary.items() if k != "posts"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
