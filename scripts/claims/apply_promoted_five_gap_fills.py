#!/usr/bin/env python3
"""Apply reviewed one-field fills to the five newly promoted channels.

The 191 new claims of 已泰, Laofeng Trading, Financial Wisdom, Data Trader and
交易倫 - AT were reviewed against stored transcript text only. This script reads
the stored review file, verifies every fill quote and character offset against
the stored transcript, writes the fill to the claim with provenance, and writes
the per-claim disposition report and review markdown.

It does not fetch data, change thresholds, create specs or run backtests.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from claims.exporter import export_claims_parquet  # noqa: E402
from claims.extractor import _score_claim, detect_assets  # noqa: E402
from claims.gap_fill import missing_field_group  # noqa: E402
from claims.policy import apply_policy  # noqa: E402
from claims.schema import validate_claim  # noqa: E402
from claims.storage import (  # noqa: E402
    build_manifest,
    index_row,
    load_index,
    load_processed,
    save_index,
    write_claim_file,
    write_review_markdown,
    write_testable_by_channel,
)
from youtube.util import atomic_write_json  # noqa: E402

REVIEW_PATH = "data/claims/promoted_five_gap_review.json"
REPORT_PATH = "data/claims/promoted_five_gap_report.json"
REVIEW_MD_PATH = "data/claims/promoted_five_gap_review.md"
ALLOWED_FIELDS = {
    "assets",
    "timeframe",
    "entry_rule",
    "stop_rule",
    "exit_rule",
    "target_rule",
    "direction",
}


class TranscriptStore:
    """Load stored video transcript text and provenance only."""

    def __init__(self, root: Path):
        self.root = root
        self.data_dir = root / "data"
        self._items: dict[str, tuple[str, str, str, int]] = {}
        self._loaded = False

    def _load(self) -> None:
        if self._loaded:
            return
        paths = sorted(
            glob.glob(
                str(self.data_dir / "youtube" / "transcripts" / "*" / "*.jsonl")
            )
        )
        for path_text in paths:
            path = Path(path_text)
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except OSError:
                continue
            for line_no, line in enumerate(lines, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                video_id = str(row.get("video_id") or "")
                if not video_id:
                    continue
                try:
                    rel = path.resolve().relative_to(self.root.resolve()).as_posix()
                except ValueError:
                    rel = path.as_posix()
                self._items[video_id] = (
                    str(row.get("text") or ""),
                    rel,
                    str(row.get("title") or ""),
                    line_no,
                )
        self._loaded = True

    def get(self, source_id: str) -> tuple[str, str, str, int] | None:
        self._load()
        return self._items.get(source_id)


def _count_testability(
    rows: list[dict[str, Any]], *, slugs: set[str] | None = None, ids: set[str] | None = None
) -> dict[str, int]:
    selected = [
        row
        for row in rows
        if (slugs is None or str(row.get("channel_slug") or "") in slugs)
        and (ids is None or str(row.get("claim_id") or "") in ids)
    ]
    counter = Counter(str(row.get("testability") or "not_testable") for row in selected)
    return {
        "claims": sum(counter.values()),
        "testable": counter.get("testable", 0),
        "partly_testable": counter.get("partly_testable", 0),
        "not_testable": counter.get("not_testable", 0),
    }


def _validate_fill(
    item: dict[str, Any],
    claim: dict[str, Any],
    store: TranscriptStore,
) -> dict[str, Any]:
    field = str(item.get("field") or "")
    if field not in ALLOWED_FIELDS:
        raise ValueError(f"{item.get('claim_id')}: invalid fill field {field!r}")
    if item.get("source_id") != claim.get("source_id"):
        raise ValueError(f"{item.get('claim_id')}: source_id mismatch")
    source = store.get(str(claim.get("source_id") or ""))
    if source is None:
        raise ValueError(f"{item.get('claim_id')}: stored transcript not found")
    text, source_file, _title, source_line = source
    quote = str(item.get("quote") or "")
    offset = item.get("offset")
    if not quote:
        raise ValueError(f"{item.get('claim_id')}: fill has no quote")
    if not isinstance(offset, int) or offset < 0:
        raise ValueError(f"{item.get('claim_id')}: fill has no valid offset")
    if text[offset : offset + len(quote)] != quote:
        raise ValueError(
            f"{item.get('claim_id')}: quote does not match stored text at offset {offset}"
        )
    value = item.get("value")
    if field == "assets":
        assets = [str(v).strip() for v in (value or []) if str(v).strip()]
        if not assets:
            raise ValueError(f"{item.get('claim_id')}: assets fill has no value")
        for asset in assets:
            if asset.lower() not in quote.lower():
                raise ValueError(
                    f"{item.get('claim_id')}: asset {asset!r} not in quote"
                )
        value = assets
    elif field == "timeframe":
        if str(value) not in ("1m", "5m", "15m", "1h", "4h", "daily", "weekly"):
            raise ValueError(f"{item.get('claim_id')}: invalid timeframe {value!r}")
    elif field == "direction":
        if str(value) not in ("long", "short", "both", "neutral"):
            raise ValueError(f"{item.get('claim_id')}: invalid direction {value!r}")
    elif field in ("entry_rule", "stop_rule", "exit_rule", "target_rule"):
        if not str(value or "").strip():
            raise ValueError(f"{item.get('claim_id')}: rule fill has no text")
    return {
        "field": field,
        "value": value,
        "quote": quote,
        "span": [offset, offset + len(quote)],
        "source_file": source_file,
        "source_line": source_line,
    }


def _apply_fill(
    claim: dict[str, Any],
    fill: dict[str, Any],
) -> None:
    field = fill["field"]
    normalised = claim.get("rules_normalised")
    if not isinstance(normalised, dict):
        normalised = {}
        claim["rules_normalised"] = normalised
    field_sources = claim.get("field_sources")
    if not isinstance(field_sources, dict):
        field_sources = {}
        claim["field_sources"] = field_sources
    field_sources[field] = {
        "source": "stored_text",
        "quote": fill["quote"],
        "span": list(fill["span"]),
        "span_source": "source_text",
    }
    if field == "assets":
        assets = list(fill["value"])
        claim["assets"] = assets
        if not claim.get("asset_class"):
            _detected, asset_class = detect_assets(fill["quote"])
            if asset_class:
                claim["asset_class"] = asset_class
        normalised["asset"] = assets[0]
    elif field == "timeframe":
        claim["timeframe"] = fill["value"]
        normalised["timeframe"] = fill["value"]
    elif field == "direction":
        claim["direction"] = fill["value"]
        normalised["direction"] = fill["value"]
    elif field in ("entry_rule", "stop_rule", "exit_rule", "target_rule"):
        claim[field] = fill["value"]
    claim["field_source"] = "stored_text"
    claim["field_source_sentence"] = fill["quote"]
    confidence, testability, reason = _score_claim(claim)
    claim["confidence"] = confidence
    claim["testability"] = testability
    claim["testability_reason"] = reason
    apply_policy(claim)
    if not claim.get("short_reason") and testability == "partly_testable":
        claim["short_reason"] = (
            f"Stored-text fill set {field}; {reason.replace('Missing: ', 'still missing: ').rstrip('.')}."
            if reason
            else "Stored-text fill set one missing field; the rule is still incomplete."
        )
    claim["review"] = (
        "pending"
        if testability == "testable" and float(confidence or 0.0) >= 0.5
        else "needs_human"
    )


def _has_field_value(claim: dict[str, Any], field: str) -> bool:
    if field == "assets":
        return bool(claim.get("assets"))
    return bool(str(claim.get(field) or "").strip())


def run_pass(
    root: Path,
    *,
    review_path: Path | None = None,
    report_path: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    root = root.resolve()
    data_dir = root / "data"
    review_path = review_path or root / REVIEW_PATH
    report_path = report_path or root / REPORT_PATH
    review = json.loads(review_path.read_text(encoding="utf-8"))
    items = list(review.get("claims") or [])
    if not items:
        raise ValueError("review file has no claims")
    slugs = {str(item.get("channel_slug") or "") for item in items}
    target_ids = {str(item.get("claim_id") or "") for item in items}
    store = TranscriptStore(root)
    rows = load_index(data_dir)
    rows_by_id = {str(row.get("claim_id") or ""): row for row in rows}
    before_scope = _count_testability(rows, ids=target_ids)
    before_total = _count_testability(rows)
    fills_log: list[dict[str, Any]] = []
    changed_ids: set[str] = set()
    per_channel: dict[str, dict[str, Any]] = {}
    for slug in sorted(slugs):
        per_channel[slug] = {
            "channel_slug": slug,
            "channel": next(
                (str(i.get("channel") or slug) for i in items if i.get("channel_slug") == slug),
                slug,
            ),
            "claims_looked_at": 0,
            "fields_filled": 0,
            "became_testable": 0,
            "stay_partly": 0,
            "hopeless_opinions": 0,
            "classification": Counter(),
        }
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dispositions: list[dict[str, Any]] = []
    for item in items:
        claim_id = str(item.get("claim_id") or "")
        slug = str(item.get("channel_slug") or "")
        row = rows_by_id.get(claim_id)
        path = data_dir / "claims" / slug / f"{claim_id}.json"
        if row is None or not path.is_file():
            raise ValueError(f"{claim_id}: claim not found in index or {path}")
        claim = json.loads(path.read_text(encoding="utf-8"))
        if str(claim.get("source_id") or "") not in set(
            str(s) for s in review.get("scope", {}).get("source_ids") or []
        ):
            raise ValueError(f"{claim_id}: not a new promoted-channel source")
        classification = str(item.get("classification") or "")
        if classification not in ("fill", "no_value", "multiple_missing", "opinion"):
            raise ValueError(f"{claim_id}: invalid classification {classification!r}")
        before_testability = str(claim.get("testability") or "")
        if item.get("testability_before") not in (None, before_testability):
            raise ValueError(
                f"{claim_id}: testability_before {item.get('testability_before')!r} "
                f"does not match {before_testability!r}"
            )
        changed = False
        fill_record: dict[str, Any] | None = None
        if classification == "fill":
            fill = _validate_fill(item, claim, store)
            existing_source = (claim.get("field_sources") or {}).get(fill["field"]) or {}
            already_same = (
                existing_source.get("source") == "stored_text"
                and existing_source.get("quote") == fill["quote"]
                and existing_source.get("span") == fill["span"]
                and claim.get(fill["field"]) == fill["value"]
            )
            if not already_same:
                if _has_field_value(claim, fill["field"]):
                    raise ValueError(
                        f"{claim_id}: field {fill['field']} already has a value"
                    )
                _apply_fill(claim, fill)
                changed = True
            errors = validate_claim(claim)
            if errors:
                raise ValueError(f"{claim_id}: claim failed validation: {errors[:3]}")
            after_testability = str(claim.get("testability") or "")
            fill_record = {
                "claim_id": claim_id,
                "channel": per_channel[slug]["channel"],
                "channel_slug": slug,
                "source_id": str(claim.get("source_id") or ""),
                "field": fill["field"],
                "value": fill["value"],
                "quote": fill["quote"],
                "span": list(fill["span"]),
                "span_source": "source_text",
                "offset": fill["span"][0],
                "source_file": fill["source_file"],
                "source_line": fill["source_line"],
                "before_testability": before_testability,
                "after_testability": after_testability,
                "testability_reason": str(claim.get("testability_reason") or ""),
                "reason": str(item.get("reason") or ""),
            }
            fills_log.append(fill_record)
            per_channel[slug]["fields_filled"] += 1
            if before_testability != "testable" and after_testability == "testable":
                per_channel[slug]["became_testable"] += 1
        elif classification == "no_value":
            if (
                before_testability == "partly_testable"
                and not claim.get("policy_reason")
                and str(item.get("reason") or "").strip()
            ):
                new_reason = " ".join(str(item.get("reason") or "").split())
                if claim.get("short_reason") != new_reason:
                    claim["short_reason"] = new_reason
                    changed = True
        if changed:
            changed_ids.add(claim_id)
            rows_by_id[claim_id] = index_row(claim, slug)
            if not dry_run:
                write_claim_file(data_dir, claim, slug)
        after_testability = str(claim.get("testability") or "")
        channel_stats = per_channel[slug]
        channel_stats["claims_looked_at"] += 1
        channel_stats["classification"][classification] += 1
        if after_testability == "partly_testable":
            channel_stats["stay_partly"] += 1
        elif after_testability == "not_testable":
            channel_stats["hopeless_opinions"] += 1
        dispositions.append(
            {
                "claim_id": claim_id,
                "channel": per_channel[slug]["channel"],
                "channel_slug": slug,
                "source_id": str(claim.get("source_id") or ""),
                "classification": classification,
                "field": fill_record["field"] if fill_record else None,
                "value": fill_record["value"] if fill_record else None,
                "quote": fill_record["quote"] if fill_record else None,
                "span": fill_record["span"] if fill_record else None,
                "source_file": fill_record["source_file"] if fill_record else None,
                "source_line": fill_record["source_line"] if fill_record else None,
                "before_testability": before_testability,
                "after_testability": after_testability,
                "reason": str(item.get("reason") or ""),
            }
        )
    updated_rows = list(rows_by_id.values())
    after_scope = _count_testability(updated_rows, ids=target_ids)
    after_total = _count_testability(updated_rows)
    per_channel_list: list[dict[str, Any]] = []
    for slug in sorted(per_channel):
        entry = dict(per_channel[slug])
        entry["classification"] = dict(sorted(entry["classification"].items()))
        per_channel_list.append(entry)
    spec_files = sorted((root / "specs").glob("*.yaml")) if (root / "specs").is_dir() else []
    report: dict[str, Any] = {
        "generated_at": now,
        "scope": {
            "channels": list(review.get("scope", {}).get("channels") or []),
            "source_ids": list(review.get("scope", {}).get("source_ids") or []),
            "claims_looked_at": len(items),
            "stored_text_only": True,
            "no_new_fetch": True,
            "no_paid_spend": True,
            "no_login": True,
            "review_file": REVIEW_PATH,
        },
        "before": {
            "scope": before_scope,
            "all_channels": before_total,
        },
        "after": {
            "scope": after_scope,
            "all_channels": after_total,
            "fields_filled": sum(entry["fields_filled"] for entry in per_channel_list),
            "became_testable": sum(entry["became_testable"] for entry in per_channel_list),
            "total_specs": len(spec_files),
            "specs_created": 0,
            "specs_note": (
                "No claim became testable, so no spec was created."
                if after_scope["testable"] == before_scope["testable"]
                else "Check newly testable claims against the priority rule."
            ),
        },
        "per_channel": per_channel_list,
        "fills": fills_log,
        "claims": dispositions,
    }
    if not dry_run:
        if changed_ids:
            save_index(data_dir, updated_rows)
            processed = load_processed(data_dir)
            manifest_path = data_dir / "claims" / "manifest.json"
            old_manifest: dict[str, Any] = {}
            if manifest_path.is_file():
                try:
                    old_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    old_manifest = {}
            manifest = build_manifest(
                updated_rows,
                processed,
                old_manifest.get("last_run") if isinstance(old_manifest, dict) else None,
            )
            manifest["updated_at"] = now
            review_info = write_review_markdown(data_dir, updated_rows, now)
            manifest["review_markdown"] = review_info
            testable_info = write_testable_by_channel(data_dir, updated_rows, now)
            manifest["testable_by_channel"] = testable_info
            atomic_write_json(manifest_path, manifest)
            report["parquet"] = export_claims_parquet(data_dir)
            report["artifacts"] = {
                "manifest": "data/claims/manifest.json",
                "index": "data/claims/index.jsonl",
                "review_markdown": "data/claims/review/needs-human.md",
                "testable_by_channel": "data/claims/testable_by_channel.md",
            }
        _write_review_markdown(root, review_path, report, dispositions, now)
        report["review_markdown"] = {
            "path": REVIEW_MD_PATH,
            "claims": len(dispositions),
            "fills": len(fills_log),
        }
        atomic_write_json(report_path, report)
    return report


def _write_review_markdown(
    root: Path,
    review_path: Path,
    report: dict[str, Any],
    dispositions: list[dict[str, Any]],
    generated_at: str,
) -> None:
    lines: list[str] = [
        "# Promoted five channels: gap-fill review",
        "",
        f"Generated: {generated_at}",
        "",
        f"Reviewed **{len(dispositions)}** new claims from the five promoted channels against stored transcript text only.",
        f"Fills stored: **{len(report.get('fills') or [])}**; became testable: **{report['after']['became_testable']}**; specs created: **0**.",
        "",
        "## Per-channel result",
        "",
        "| Channel | Looked at | Fields filled | Became testable | Stay partly | Hopeless opinions (not testable) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for entry in report["per_channel"]:
        lines.append(
            f"| {entry['channel']} | {entry['claims_looked_at']} | {entry['fields_filled']} | "
            f"{entry['became_testable']} | {entry['stay_partly']} | {entry['hopeless_opinions']} |"
        )
    lines.extend(["", "## Stored fills", ""])
    fills = report.get("fills") or []
    if not fills:
        lines.append("No fills.")
    for fill in fills:
        lines.extend(
            [
                f"### `{fill['claim_id']}` — {fill['channel']} — `{fill['field']}` = `{fill['value']}`",
                "",
                f"- Claim file: `data/claims/{fill['channel_slug']}/{fill['claim_id']}.json`",
                f"- Stored source: `{fill['source_file']}:{fill['source_line']}`",
                f"- Quote offset: `{fill['offset']}` (span `{fill['span']}`)",
                f"- Testability: `{fill['before_testability']}` -> `{fill['after_testability']}` ({fill['testability_reason']})",
                f"- Reason: {fill['reason']}",
                "",
                "> " + str(fill["quote"]).replace("\n", " "),
                "",
            ]
        )
    lines.extend(
        [
            "## Review file and report",
            "",
            f"- Review input: `{REVIEW_PATH}`",
            f"- Machine report: `{REPORT_PATH}`",
            "",
            "## All reviewed claims",
            "",
            "| Claim id | Channel | Classification | Field | Value | Reason |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in dispositions:
        reason = str(row.get("reason") or "").replace("|", "/").replace("\n", " ")
        value = "" if row.get("value") is None else str(row.get("value")).replace("|", "/")
        lines.append(
            f"| `{row['claim_id']}` | {row['channel']} | {row['classification']} | "
            f"{row.get('field') or '-'} | {value or '-'} | {reason} |"
        )
    (root / REVIEW_MD_PATH).write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Apply reviewed one-field fills for the five promoted channels."
    )
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    report = run_pass(Path(args.root), dry_run=args.dry_run)
    summary = {
        "dry_run": args.dry_run,
        "before": report["before"],
        "after": report["after"],
        "per_channel": [
            {
                "channel": item["channel"],
                "looked_at": item["claims_looked_at"],
                "filled": item["fields_filled"],
                "became_testable": item["became_testable"],
                "stay_partly": item["stay_partly"],
                "hopeless_opinions": item["hopeless_opinions"],
            }
            for item in report["per_channel"]
        ],
        "fills": [
            {
                "claim_id": fill["claim_id"],
                "field": fill["field"],
                "value": fill["value"],
                "quote": fill["quote"],
                "span": fill["span"],
            }
            for fill in report["fills"]
        ],
        "parquet": report.get("parquet"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
