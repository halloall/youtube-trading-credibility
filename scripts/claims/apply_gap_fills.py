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
import re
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
        self._transcripts: dict[str, tuple[str, str, str, str, int]] = {}
        self._blog: dict[
            str, tuple[str, str, str, str, dict[str, int]]
        ] = {}
        self._loaded = False

    def _relative(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            return path.as_posix()

    def _load_transcripts(self) -> None:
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
                with open(path, encoding="utf-8") as handle:
                    for line_no, line in enumerate(handle, 1):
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
                                self._relative(path),
                                line_no,
                            )
            except OSError:
                continue
        self._loaded = True

    def _load_blog(self, channel_slug: str, source_id: str) -> None:
        key = f"{channel_slug}/{source_id}"
        if key in self._blog:
            return
        path = self.data_dir / "blog" / channel_slug / f"{source_id}.json"
        if path.is_file():
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                raw = ""
            try:
                item = json.loads(raw) if raw else {}
            except ValueError:
                item = {}
            if not isinstance(item, dict):
                item = {}
            field_lines: dict[str, int] = {}
            for line_no, text_line in enumerate(raw.splitlines(), 1):
                for field in ("title", "description", "text"):
                    if field in field_lines:
                        continue
                    if re.match(rf'^\s*"{field}"\s*:', text_line):
                        field_lines[field] = line_no
            self._blog[key] = (
                str(item.get("text") or ""),
                str(item.get("title") or "") or title_fallback,
                str(item.get("description") or ""),
                self._relative(path),
                field_lines,
            )
        else:
            self._blog[key] = ("", "", "", self._relative(path), {})

    def get(
        self, claim: dict[str, Any], channel_slug: str
    ) -> tuple[str, str, str]:
        source_type = str(claim.get("source_type") or "")
        source_id = str(claim.get("source_id") or "")
        title_fallback = str(claim.get("title") or "")
        if source_type == "video":
            self._load_transcripts()
            item = self._transcripts.get(source_id)
            if item is None:
                return "", title_fallback, ""
            text, title, description, _file, _line = item
            return text, title or title_fallback, description
        self._load_blog(channel_slug, source_id)
        text, title, description, _file, _lines = self._blog[
            f"{channel_slug}/{source_id}"
        ]
        return text, title or title_fallback, description

    def provenance(
        self,
        claim: dict[str, Any],
        channel_slug: str,
        quote: str,
        span_source: str = "",
        scope: str = "",
    ) -> dict[str, Any]:
        """Return stored source file, physical line and field holding the quote."""
        del quote, scope
        source_type = str(claim.get("source_type") or "")
        source_id = str(claim.get("source_id") or "")
        if source_type == "video":
            self._load_transcripts()
            item = self._transcripts.get(source_id)
            if item is None:
                return {}
            if span_source == "title":
                field = "title"
            elif span_source == "description":
                field = "description"
            else:
                field = "text"
            return {
                "source_file": item[3],
                "source_line": int(item[4]),
                "source_field": field,
            }
        self._load_blog(channel_slug, source_id)
        entry = self._blog.get(f"{channel_slug}/{source_id}")
        if entry is None:
            return {}
        _text, _title, _description, rel_file, field_lines = entry
        if span_source == "title":
            field = "title"
        elif span_source == "description":
            field = "description"
        else:
            field = "text"
        line = int(field_lines.get(field) or field_lines.get("text") or 1)
        return {
            "source_file": rel_file,
            "source_line": line,
            "source_field": field,
        }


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


_FIELD_ORDER = ("timeframe", "assets", "stop_rule", "target_rule", "exit_rule")


def _format_review_value(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value if value is not None else "")


def _write_gap_fill_review(
    root: Path,
    data_dir: Path,
    cache: SourceTextCache,
    channels: tuple[str, ...],
    prior_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Write the human-checkable quote review for every stored-text fill."""
    rows = load_index(data_dir)
    channel_set = set(channels)
    names = _canonical_channel_names(root)
    channel_order = {slug: index for index, slug in enumerate(channels)}
    prior_keys: set[tuple[str, str]] = set()
    if isinstance(prior_report, dict):
        for item in prior_report.get("fills") or []:
            if isinstance(item, dict):
                prior_keys.add(
                    (str(item.get("claim_id") or ""), str(item.get("field") or ""))
                )
    entries: list[dict[str, Any]] = []
    for row in rows:
        slug = str(row.get("channel_slug") or "")
        if slug not in channel_set:
            continue
        claim_id = str(row.get("claim_id") or "")
        claim_path = data_dir / "claims" / slug / f"{claim_id}.json"
        if not claim_path.is_file():
            continue
        try:
            claim = json.loads(claim_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(claim, dict):
            continue
        field_sources = claim.get("field_sources")
        if not isinstance(field_sources, dict):
            continue
        ordered_fields = [field for field in _FIELD_ORDER if field in field_sources]
        ordered_fields += sorted(
            field for field in field_sources if field not in _FIELD_ORDER
        )
        for field in ordered_fields:
            source = field_sources.get(field)
            if not isinstance(source, dict):
                continue
            if source.get("source") != "stored_text":
                continue
            quote = str(source.get("quote") or "")
            span_source = str(source.get("span_source") or "")
            scope = str(source.get("scope") or "")
            prov = cache.provenance(claim, slug, quote, span_source, scope)
            entries.append(
                {
                    "claim_id": claim_id,
                    "channel": names.get(slug) or slug,
                    "channel_slug": slug,
                    "claim_path": f"data/claims/{slug}/{claim_id}.json",
                    "field": field,
                    "value": _format_review_value(claim.get(field)),
                    "quote": quote,
                    "span_source": span_source,
                    "scope": scope,
                    "source_file": prov.get("source_file"),
                    "source_line": prov.get("source_line"),
                    "source_field": prov.get("source_field"),
                    "pass": (
                        "prior" if (claim_id, field) in prior_keys else "this pass"
                    ),
                }
            )
    field_rank = {field: index for index, field in enumerate(_FIELD_ORDER)}
    entries.sort(
        key=lambda item: (
            field_rank.get(item["field"], 99),
            channel_order.get(item["channel_slug"], 999),
            item["channel_slug"],
            item["claim_id"],
            item["field"],
        )
    )
    by_field = Counter(item["field"] for item in entries)
    by_channel = Counter(item["channel_slug"] for item in entries)
    by_pass = Counter(item["pass"] for item in entries)
    missing_source = sum(1 for item in entries if not item.get("source_file"))
    lines: list[str] = [
        "# Gap-fill review: stored-text fills",
        "",
        "Every field below has `field_sources[field].source == \"stored_text\"` in its claim file.",
        "Each entry shows the filled value, the exact stored sentence, and the stored source file and physical line.",
        "For video sources, `source_line` is the JSONL record line; for blog sources it is the JSON field line.",
        "Paths are relative to the repository root.",
        "",
        f"Total: **{len(entries)} fills** in **{len({item['claim_id'] for item in entries})} claims** "
        f"({by_pass.get('prior', 0)} from the prior pass, {by_pass.get('this pass', 0)} from this pass).",
        "",
        "| Field | Fills | Claims |",
        "| --- | ---: | ---: |",
    ]
    for field in _FIELD_ORDER:
        field_entries = [item for item in entries if item["field"] == field]
        if not field_entries:
            continue
        lines.append(
            f"| {field} | {len(field_entries)} | {len({item['claim_id'] for item in field_entries})} |"
        )
    lines.extend(["", "## Fills by field", ""])
    for field in _FIELD_ORDER:
        field_entries = [item for item in entries if item["field"] == field]
        if not field_entries:
            continue
        lines.extend([f"### {field} ({len(field_entries)})", ""])
        for item in field_entries:
            source_file = item.get("source_file") or "(source file not found)"
            source_line = item.get("source_line")
            source_field = item.get("source_field") or ""
            location = f"{source_file}:{source_line}" if source_line else str(source_file)
            lines.append(
                f"#### `{item['claim_id']}` — {item['channel']} — `{field}`"
            )
            lines.append("")
            lines.append(f"- Value: `{item['value']}`")
            lines.append(f"- Claim file: `{item['claim_path']}`")
            lines.append(f"- Source: `{location}` (field `{source_field}`)")
            lines.append(f"- Pass: {item['pass']}")
            lines.append("")
            lines.append("Quote:")
            lines.append("")
            quote = item.get("quote") or "(no quote)"
            for quote_line in quote.splitlines() or [""]:
                lines.append(f"> {quote_line}" if quote_line else ">")
            lines.append("")
    review_rel = "data/claims/gap_fill_review.md"
    review_path = data_dir / "claims" / "gap_fill_review.md"
    review_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return {
        "path": review_rel,
        "fills": len(entries),
        "claims": len({item["claim_id"] for item in entries}),
        "by_field": dict(sorted(by_field.items())),
        "by_channel": dict(sorted(by_channel.items())),
        "by_pass": dict(sorted(by_pass.items())),
        "missing_source": missing_source,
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
    if report_path is None:
        report_path = data_dir / "claims" / "gap_fill_report.json"
    prior_report: dict[str, Any] | None = None
    if report_path.is_file():
        try:
            loaded_report = json.loads(report_path.read_text(encoding="utf-8"))
            if isinstance(loaded_report, dict):
                prior_report = loaded_report
        except (OSError, ValueError):
            prior_report = None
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
            prov = cache.provenance(
                claim,
                slug,
                str(fill.get("quote") or ""),
                str(fill.get("span_source") or ""),
                str(fill.get("scope") or ""),
            )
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
                    "source_file": prov.get("source_file"),
                    "source_line": prov.get("source_line"),
                    "source_field": prov.get("source_field"),
                    "review_file": "data/claims/gap_fill_review.md",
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
    if isinstance(prior_report, dict):
        report["prior_pass"] = {
            "generated_at": prior_report.get("generated_at"),
            "before": prior_report.get("before"),
            "after": prior_report.get("after"),
        }
    if not dry_run:
        if changed_ids:
            report["parquet"] = export_claims_parquet(data_dir)
        report["review"] = _write_gap_fill_review(
            root, data_dir, cache, channels, prior_report
        )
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
