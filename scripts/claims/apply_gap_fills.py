#!/usr/bin/env python3
"""Apply deterministic one-field fills to stored near-complete claims.

This pass reads stored claims and stored source text only. It does not fetch
data, re-extract unrelated claims, create specs or run backtests. Each fill
comes from ``claims.gap_fill`` and records its exact quote and character span.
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
from claims.extractor import _score_claim  # noqa: E402
from claims.gap_fill import (  # noqa: E402
    GROUP_ASSETS,
    GROUP_EXIT_STOP,
    GROUP_TIMEFRAME,
    GAP_GROUPS,
    apply_gap_fills,
    evaluate_gap_fill,
    missing_field_group,
)
from claims.policy import apply_policy  # noqa: E402
from claims.schema import validate_claim  # noqa: E402
from claims.schema import CLAIM_FIELDS  # noqa: E402
from claims.storage import (  # noqa: E402
    build_manifest,
    load_index,
    load_processed,
    save_index,
    write_review_markdown,
    write_testable_by_channel,
)
from youtube.util import atomic_write_json  # noqa: E402

DEFAULT_CHANNELS = (
    "algorithmic-advantage",
    "yitalks",
    "laofeng-trading",
    "financial-wisdom",
    "inner-circle-trader",
    "hangukquant-research",
    "swing-trading-and-coffee",
    "trade-with-pat",
    "day-trading-geek",
    "simple-swing-trading",
    "luntrading",
    "stockwe",
    "data-trader",
    "luoni-charts",
)

GROUP_RULES = {
    GROUP_TIMEFRAME: (
        "Fill timeframe only when a stored sentence names one trading timeframe "
        "tied to a chart/timeframe/candle/EMA/rule phrase, has no example or "
        "promotion marker, and either names a claim asset or (for video) the "
        "source only names claim assets; multiple distinct timeframes stay "
        "incomplete."
    ),
    GROUP_ASSETS: (
        "Fill assets only from the claim title/quote/context/description or the "
        "nearest preceding explicit labelled asset line (Pair:, Symbol:, "
        "Instrument:, Asset:, Market:) before the claim quote in stored source; "
        "the sentence must pass same-asset/other-trade guards and multiple "
        "assets stay incomplete."
    ),
    GROUP_EXIT_STOP: (
        "Fill exit/stop/target only when the claim's own quote/context has one "
        "strictly normalised plausible stop or exit/target sentence; never from "
        "a distant section or a title/description mention; otherwise stay "
        "incomplete."
    ),
}

_DECISION_FIELDS = ("group", "fills", "reason")


def _canonical_channel_names(root: Path) -> dict[str, str]:
    import yaml

    path = root / "config" / "claims_sources.yaml"
    names: dict[str, str] = {}
    if not path.is_file():
        return names
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return names
    for item in data.get("channels") or []:
        if not isinstance(item, dict):
            continue
        slug = str(item.get("slug") or "").strip()
        name = str(item.get("name") or "").strip()
        if slug and name:
            names[slug] = name
    return names


class SourceTextCache:
    """Load stored transcript/blog text only; no network access."""

    def __init__(self, data_dir: Path, root: Path):
        self.data_dir = data_dir
        self.root = root
        self._transcripts: dict[str, tuple[str, str, str]] = {}
        self._blog: dict[str, tuple[str, str, str]] = {}
        self._loaded = False

    def _load_transcripts(self) -> None:
        if self._loaded:
            return
        for path in glob.glob(
            str(self.data_dir / "youtube" / "transcripts" / "*" / "*.jsonl")
        ):
            try:
                with open(path, encoding="utf-8") as handle:
                    for line in handle:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            row = json.loads(line)
                        except ValueError:
                            continue
                        sid = str(row.get("video_id") or "")
                        if sid:
                            self._transcripts[sid] = (
                                str(row.get("text") or ""),
                                str(row.get("title") or ""),
                                str(row.get("description") or ""),
                            )
            except OSError:
                continue
        self._loaded = True

    def get(
        self, claim: dict[str, Any], channel_slug: str
    ) -> tuple[str, str, str]:
        source_type = str(claim.get("source_type") or "")
        source_id = str(claim.get("source_id") or "")
        title_fallback = str(claim.get("title") or "")
        if source_type == "video":
            self._load_transcripts()
            text, title, description = self._transcripts.get(
                source_id, ("", "", "")
            )
            return text, title or title_fallback, description
        key = f"{channel_slug}/{source_id}"
        if key not in self._blog:
            path = self.data_dir / "blog" / channel_slug / f"{source_id}.json"
            if path.is_file():
                try:
                    item = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    item = {}
                if not isinstance(item, dict):
                    item = {}
                self._blog[key] = (
                    str(item.get("text") or ""),
                    str(item.get("title") or "") or title_fallback,
                    str(item.get("description") or ""),
                )
            else:
                self._blog[key] = ("", title_fallback, "")
        return self._blog[key]


def _after_fill_status(
    claim: dict[str, Any],
    meta: dict[str, Any],
    source_text: str,
    *,
    prose: bool,
) -> dict[str, Any]:
    """Apply one gap fill and recompute testability/provenance fields."""
    before_testability = str(claim.get("testability") or "")
    decision = evaluate_gap_fill(claim, meta, source_text, prose=prose)
    fills = list(decision.get("fills") or [])
    if not fills:
        return {"group": decision.get("group"), "fills": [], "reason": decision.get("reason"), "before_testability": before_testability}
    apply_gap_fills(claim, meta, source_text, prose=prose)
    confidence, testability, reason = _score_claim(claim)
    claim["confidence"] = confidence
    claim["testability"] = testability
    claim["testability_reason"] = reason
    apply_policy(claim)
    if claim.get("testability") == "partly_testable" and not claim.get("policy_reason"):
        from claims.context_fill import one_field_missing

        missing = one_field_missing(reason)
        if missing:
            filled_fields = ", ".join(str(item.get("field")) for item in fills)
            claim["missing_field"] = missing
            claim["short_reason"] = (
                f"Deterministic stored-text fill set {filled_fields}; "
                f"{missing} is still not stated for this rule."
            )
        else:
            claim["missing_field"] = None
            claim["short_reason"] = None
    else:
        claim["missing_field"] = None
        claim["short_reason"] = None
    testability_now = str(claim.get("testability") or "")
    claim["review"] = (
        "pending"
        if testability_now == "testable" and float(confidence or 0.0) >= 0.5
        else "needs_human"
    )
    return {
        "group": decision.get("group"),
        "fills": fills,
        "reason": None,
        "before_testability": before_testability,
        "after_testability": testability_now,
        "testability_reason": str(claim.get("testability_reason") or ""),
    }


def run_pass(
    root: Path,
    *,
    channels: tuple[str, ...] = DEFAULT_CHANNELS,
    dry_run: bool = False,
    report_path: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    data_dir = root / "data"
    channel_set = set(channels)
    names = _canonical_channel_names(root)
    rows = load_index(data_dir)
    original_rows = [dict(row) for row in rows]
    channel_map = {
        str(row.get("channel_slug") or ""): {
            "channel": names.get(str(row.get("channel_slug") or ""))
            or str(row.get("channel") or row.get("channel_slug") or ""),
            "channel_slug": str(row.get("channel_slug") or ""),
        }
        for row in rows
        if str(row.get("channel_slug") or "") in channel_set
    }
    for slug in channels:
        channel_map.setdefault(slug, {"channel": names.get(slug, slug), "channel_slug": slug})

    before_testable_by_channel: Counter[str] = Counter()
    before_one_field_by_channel: Counter[str] = Counter()
    for row in original_rows:
        slug = str(row.get("channel_slug") or "")
        if slug not in channel_set:
            continue
        if str(row.get("testability") or "") == "testable":
            before_testable_by_channel[slug] += 1

    cache = SourceTextCache(data_dir, root)
    groups_before: Counter[str] = Counter()
    fills_by_group: Counter[str] = Counter()
    fills_by_field: Counter[str] = Counter()
    fills_by_channel: Counter[str] = Counter()
    fills_by_channel_field: Counter[tuple[str, str]] = Counter()
    became_testable_by_channel: Counter[str] = Counter()
    became_testable_by_field: Counter[str] = Counter()
    unfilled_rule_reasons: Counter[str] = Counter()
    stayed_reasons: Counter[str] = Counter()
    stayed_by_group: Counter[str] = Counter()
    fills_log: list[dict[str, Any]] = []
    changed_ids: set[str] = set()
    rows_by_id = {str(row.get("claim_id") or ""): row for row in rows}
    processed = load_processed(data_dir)

    for row in list(rows):
        slug = str(row.get("channel_slug") or "")
        if slug not in channel_set:
            continue
        if str(row.get("testability") or "") != "partly_testable":
            continue
        claim_id = str(row.get("claim_id") or "")
        path = data_dir / "claims" / slug / f"{claim_id}.json"
        if not path.is_file():
            continue
        try:
            claim = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(claim, dict):
            continue
        group = missing_field_group(claim)
        if group is None:
            continue
        original_keys = set(claim.keys())
        groups_before[group] += 1
        before_one_field_by_channel[slug] += 1
        source_text, source_title, source_description = cache.get(claim, slug)
        meta = {
            "title": source_title,
            "description": source_description,
            "source_type": claim.get("source_type"),
        }
        prose = str(claim.get("source_type") or "") in ("blog", "telegram", "post")
        original_reason = str(claim.get("testability_reason") or "")
        decision = evaluate_gap_fill(claim, meta, source_text, prose=prose)
        fills = list(decision.get("fills") or [])
        if not fills:
            unfilled_rule_reasons[str(decision.get("reason") or "unknown")] += 1
            stayed_reasons[original_reason] += 1
            stayed_by_group[group] += 1
            continue
        status = _after_fill_status(claim, meta, source_text, prose=prose)
        fills = list(status.get("fills") or [])
        if not fills:
            unfilled_rule_reasons[str(decision.get("reason") or "unknown")] += 1
            stayed_reasons[original_reason] += 1
            stayed_by_group[group] += 1
            continue
        errors = validate_claim(claim)
        if errors:
            raise ValueError(f"updated claim {claim_id} failed validation: {errors[:3]}")
        after_testability = str(claim.get("testability") or "")
        for fill in fills:
            field = str(fill.get("field") or "")
            fills_by_group[group] += 1
            fills_by_field[field] += 1
            fills_by_channel[slug] += 1
            fills_by_channel_field[(slug, field)] += 1
            fills_log.append(
                {
                    "claim_id": claim_id,
                    "channel": channel_map[slug]["channel"],
                    "channel_slug": slug,
                    "group": group,
                    "field": field,
                    "value": fill.get("value"),
                    "quote": fill.get("quote"),
                    "span": fill.get("span"),
                    "span_source": fill.get("span_source"),
                    "scope": fill.get("scope"),
                    "before_testability": status.get("before_testability"),
                    "after_testability": after_testability,
                    "testability_reason": status.get("testability_reason"),
                }
            )
        if after_testability == "testable":
            became_testable_by_channel[slug] += 1
            became_testable_by_field[group] += 1
        else:
            stayed_by_group[group] += 1
            stayed_reasons[str(claim.get("testability_reason") or "")] += 1
        changed_ids.add(claim_id)
        # Update the existing light index row in place, keeping its key set.
        for key, value in claim.items():
            if key in row and key != "channel_slug":
                row[key] = value
        if not dry_run:
            # Keep the original legacy key set; add only non-null new fields
            # (field_sources and any applicable policy reason).
            record = {
                key: claim.get(key)
                for key in claim
                if key in CLAIM_FIELDS
                and (key in original_keys or claim.get(key) is not None)
            }
            atomic_write_json(path, record)

    if not dry_run and changed_ids:
        save_index(data_dir, rows)
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        old_manifest = {}
        manifest_path = data_dir / "claims" / "manifest.json"
        if manifest_path.is_file():
            try:
                old_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                old_manifest = {}
        manifest = build_manifest(
            rows, processed, old_manifest.get("last_run") if isinstance(old_manifest, dict) else None
        )
        manifest["updated_at"] = now
        review = write_review_markdown(data_dir, rows, now)
        manifest["review_markdown"] = review
        testable_md = write_testable_by_channel(data_dir, rows, now)
        manifest["testable_by_channel"] = testable_md
        atomic_write_json(manifest_path, manifest)

    after_testable_by_channel: Counter[str] = Counter()
    for row in rows:
        slug = str(row.get("channel_slug") or "")
        if slug in channel_set and str(row.get("testability") or "") == "testable":
            after_testable_by_channel[slug] += 1

    total_testable_added = sum(became_testable_by_channel.values())
    total_filled_claims = len(
        {item["claim_id"] for item in fills_log}
    )
    stayed_incomplete = sum(groups_before.values()) - total_testable_added
    per_channel: list[dict[str, Any]] = []
    for slug in channels:
        per_channel.append(
            {
                "channel": channel_map[slug]["channel"],
                "channel_slug": slug,
                "before_one_field_short": int(before_one_field_by_channel[slug]),
                "before_testable": int(before_testable_by_channel[slug]),
                "after_testable": int(after_testable_by_channel[slug]),
                "gained_testable": int(became_testable_by_channel[slug]),
                "filled_by_field": {
                    field: int(fills_by_channel_field[(slug, field)])
                    for field in ("timeframe", "assets", "stop_rule", "target_rule", "exit_rule")
                    if fills_by_channel_field[(slug, field)]
                },
                "filled_claims": int(
                    sum(
                        1
                        for item in fills_log
                        if item["channel_slug"] == slug
                    )
                ),
                "stayed_incomplete": int(
                    before_one_field_by_channel[slug] - became_testable_by_channel[slug]
                ),
            }
        )
    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": {
            "channels": list(channels),
            "claim_source": "data/claims/index.jsonl + data/claims/<slug>/<claim_id>.json",
            "stored_text_only": True,
              "no_new_fetch": True,
            "no_specs_or_backtests": True,
        },
        "groups": [
            {
                "group": group,
                "field_names": [part.strip() for part in group.split(",")],
                "before": int(groups_before[group]),
                "filled": int(fills_by_group[group]),
                "stayed_incomplete": int(stayed_by_group[group]),
                "rule": GROUP_RULES[group],
            }
            for group in GAP_GROUPS
        ],
        "before": {
            "one_field_short_claims": int(sum(groups_before.values())),
            "groups": {group: int(groups_before[group]) for group in GAP_GROUPS},
            "testable": int(sum(before_testable_by_channel.values())),
        },
        "after": {
            "filled_claims": total_filled_claims,
            "fills": int(sum(fills_by_field.values())),
            "fills_by_group": {group: int(fills_by_group[group]) for group in GAP_GROUPS},
            "fills_by_field": dict(sorted(fills_by_field.items())),
            "became_testable": total_testable_added,
            "became_testable_by_group": {
                group: int(became_testable_by_field[group]) for group in GAP_GROUPS
            },
            "became_testable_by_field": dict(
                sorted(
                    Counter(
                        field
                        for item in fills_log
                        if item["after_testability"] == "testable"
                        for field in (item["field"],)
                    ).items()
                )
            ),
            "testable": int(sum(after_testable_by_channel.values())),
            "stayed_incomplete": int(stayed_incomplete),
        },
        "per_channel": per_channel,
        "unfilled_rule_reasons": dict(sorted(unfilled_rule_reasons.items())),
        "stayed_incomplete_reasons": dict(
            sorted(stayed_reasons.items(), key=lambda item: (-item[1], item[0]))
        ),
        "fills": fills_log,
    }
    if report_path is None:
        report_path = data_dir / "claims" / "gap_fill_report.json"
    if not dry_run:
        atomic_write_json(report_path, report)
        if changed_ids:
            report["parquet"] = export_claims_parquet(data_dir)
            atomic_write_json(report_path, report)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Apply deterministic one-field gap fills to stored claims."
    )
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument(
        "--channels",
        default=",".join(DEFAULT_CHANNELS),
        help="comma-separated channel slugs (default: the 14 Too-little channels from the gap report)",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--report",
        default=None,
        help="report JSON path (default: data/claims/gap_fill_report.json)",
    )
    args = parser.parse_args(argv)
    channels = tuple(
        part.strip() for part in str(args.channels).split(",") if part.strip()
    )
    report = run_pass(
        Path(args.root),
        channels=channels,
        dry_run=args.dry_run,
        report_path=Path(args.report) if args.report else None,
    )
    summary = {
        "dry_run": args.dry_run,
        "before": report["before"],
        "after": report["after"],
        "unfilled_rule_reasons": report["unfilled_rule_reasons"],
        "parquet": report.get("parquet"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
