"""Evidence-based creator ranking for Part 1 of the public site.

This is a separate, transparent ranking built from stored files only. It never
changes the red / gray / black labels, the existing scorecard score, the
backtest results, or any scoring threshold. See docs/creator-ranking.md.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

HORIZONS = ("1w", "1m", "1q", "1y")
HORIZON_LABELS = {"1w": "1 week", "1m": "1 month", "1q": "1 quarter", "1y": "1 year"}

# Fixed weights for the one evidence score. They add to 100%.
# Backtest quality is the largest part. Inside it, consistency (rules with
# PF > 1 at BOTH 5 bp and 2 bp) is the largest part. Claim volume is capped
# at 10% and is switched off when the rules do not pass at 5 bp.
RANK_WEIGHTS = {
    "backtest_quality": 0.60,
    "forward_record": 0.20,
    "claim_volume": 0.10,
    "data_coverage": 0.10,
}

# Fixed sub-weights inside backtest quality (60% of the final score):
# share PF > 1 at both 5 bp and 2 bp 50% (30% of final score);
# median PF at 5 bp 30% (18% of final score);
# median PF at 2 bp 20% (12% of final score).
BACKTEST_WEIGHTS = {
    "share_pf_above_1_both": 0.50,
    "median_pf_5bp": 0.30,
    "median_pf_2bp": 0.20,
}

# Claim volume (10% of the final score) splits equally across its three parts.
CLAIM_WEIGHTS = {
    "extracted": 1 / 3,
    "testable": 1 / 3,
    "share_tested": 1 / 3,
}

# Small-sample and evidence-gate rules. These are new ranking safeguards only;
# the existing scorecard thresholds and bands are untouched.
MIN_MAIN_RULES = 3
MIN_BACKTEST_RULES = 5
MIN_FORWARD_CALLS = 30
BACKTEST_SHRINK_RULES = 5
FORWARD_SHRINK_CALLS = 30
COVERAGE_SAMPLE_MIN = 5
EXTRACTED_CAP = 100
TESTABLE_CAP = 20

CSV_COLUMNS = [
    "rank",
    "evidence_only_rank",
    "evidence_gate",
    "channel",
    "channel_id",
    "current_band",
    "current_band_2bp",
    "evidence_score",
    "sample_flag",
    "backtest_sample_ok",
    "forward_sample_ok",
    "counted_rules",
    "counted_trades",
    "median_pf_5bp",
    "median_pf_2bp",
    "rules_pf_gt1_5bp",
    "rules_pf_gt1_2bp",
    "rules_pf_gt1_both",
    "share_pf_gt1_5bp",
    "share_pf_gt1_2bp",
    "share_pf_gt1_both",
    "backtest_shrink",
    "backtest_quality_score",
    "forward_calls_total",
    "forward_1w_n",
    "forward_1w_hit_rate",
    "forward_1m_n",
    "forward_1m_hit_rate",
    "forward_1q_n",
    "forward_1q_hit_rate",
    "forward_1y_n",
    "forward_1y_hit_rate",
    "forward_hit_rate_avg",
    "forward_shrink",
    "forward_record_score",
    "claims_extracted",
    "claims_testable",
    "claims_with_stored_data",
    "claims_data_blocked",
    "claims_rule_blocked",
    "claims_no_spec",
    "share_tested",
    "claim_volume_allowed",
    "claim_volume_score_raw",
    "claim_volume_score",
    "data_coverage_share",
    "data_coverage_score",
]


def _clip(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _load_yaml_channels(path: Path, require_tracked: bool = False) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return []
    out: list[dict[str, str]] = []
    for item in data.get("channels") or []:
        if not isinstance(item, dict):
            continue
        if require_tracked and not item.get("tracked"):
            continue
        name = str(item.get("name") or "").strip()
        channel_id = str(item.get("channel_id") or item.get("id") or "").strip()
        if name or channel_id:
            out.append({"name": name or channel_id, "channel_id": channel_id})
    return out


def _load_claims_index(root: Path) -> list[dict[str, Any]]:
    path = root / "data" / "claims" / "index.jsonl"
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(item, dict):
                    rows.append(item)
    except OSError:
        return []
    return rows


def _claim_channels(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for item in claims:
        name = str(item.get("channel") or "").strip()
        channel_id = str(item.get("channel_id") or "").strip()
        if name or channel_id:
            counts[(channel_id, name)] += 1
    return [
        {"name": name or channel_id, "channel_id": channel_id, "claims": count}
        for (channel_id, name), count in counts.items()
    ]


def _part1_channels(
    root: Path,
    index: dict[str, Any],
    forward: dict[str, Any],
    claims: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return every Part 1 channel: scorecard channels plus extra tracked pages."""
    channels = [dict(ch) for ch in (index.get("channels") or []) if isinstance(ch, dict)]
    existing_ids = {
        str(ch.get("channel_id") or "").strip()
        for ch in channels
        if str(ch.get("channel_id") or "").strip()
    }
    existing_names = {
        str(ch.get("name") or "").strip()
        for ch in channels
        if str(ch.get("name") or "").strip()
    }
    claim_channels = _claim_channels(claims)
    claims_by_id: dict[str, int] = defaultdict(int)
    claims_by_name: dict[str, int] = defaultdict(int)
    for item in claim_channels:
        count = int(item.get("claims") or 0)
        cid = str(item.get("channel_id") or "").strip()
        name = str(item.get("name") or "").strip()
        if cid:
            claims_by_id[cid] += count
        if name:
            claims_by_name[name] += count

    candidates: list[dict[str, Any]] = []
    candidates.extend(_load_yaml_channels(root / "data" / "youtube" / "channels.yaml"))
    candidates.extend(_load_yaml_channels(root / "data" / "youtube" / "sources.yaml", True))
    for item in forward.get("channels") or []:
        if isinstance(item, dict):
            candidates.append(
                {
                    "name": str(item.get("name") or "").strip(),
                    "channel_id": str(item.get("channel_id") or "").strip(),
                }
            )
    # Part 1 covers the tracked channels, scorecard channels and forward channels only.
    # Claim-only channels outside Part 1 (for example litmustrade proof sources) are not added.

    seen_ids = set(existing_ids)
    seen_names = set(existing_names)
    for candidate in candidates:
        channel_id = str(candidate.get("channel_id") or "").strip()
        name = str(candidate.get("name") or "").strip()
        if not name and not channel_id:
            continue
        if channel_id and channel_id in seen_ids:
            continue
        if name and name in seen_names:
            continue
        if channel_id and not name:
            name = channel_id
        if name and not channel_id:
            channel_id = ""
        channels.append(
            {
                "name": name,
                "channel_id": channel_id,
                "tested_claims": 0,
                "total_trades": 0,
                "score": None,
                "band": "gray",
                "band_2bp": "gray",
                "claims": [],
                "claims_count": (
                    claims_by_id.get(channel_id, 0)
                    if channel_id
                    else claims_by_name.get(name, 0)
                ),
            }
        )
        if channel_id:
            seen_ids.add(channel_id)
        if name:
            seen_names.add(name)
    return channels


def _channel_claims(
    channel: dict[str, Any],
    claims_by_id: dict[str, list[dict[str, Any]]],
    claims_by_name: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    channel_id = str(channel.get("channel_id") or "").strip()
    name = str(channel.get("name") or "").strip()
    by_id: dict[str, dict[str, Any]] = {}
    for item in claims_by_id.get(channel_id, []) if channel_id else []:
        claim_id = str(item.get("claim_id") or "")
        if claim_id:
            by_id[claim_id] = item
    for item in claims_by_name.get(name, []) if name else []:
        claim_id = str(item.get("claim_id") or "")
        if claim_id and claim_id not in by_id:
            by_id[claim_id] = item
    return list(by_id.values())


def _forward_entries(
    channel: dict[str, Any],
    forward_by_name: dict[str, list[dict[str, Any]]],
    forward_by_id: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """Match exact channel name first; fall back to channel_id."""
    name = str(channel.get("name") or "").strip()
    channel_id = str(channel.get("channel_id") or "").strip()
    if name and name in forward_by_name:
        return forward_by_name[name]
    if channel_id and channel_id in forward_by_id:
        return forward_by_id[channel_id]
    return []


def _aggregate_forward(entries: list[dict[str, Any]]) -> tuple[int, dict[str, dict[str, Any]]]:
    calls = sum(int(entry.get("calls") or 0) for entry in entries)
    horizons: dict[str, dict[str, Any]] = {}
    for horizon in HORIZONS:
        n = 0
        weighted_hits = 0.0
        for entry in entries:
            h = (entry.get("horizons") or {}).get(horizon) or {}
            hn = int(h.get("n") or 0)
            hr = _number(h.get("hit_rate"))
            n += hn
            if hn > 0 and hr is not None:
                weighted_hits += hr * hn
        horizons[horizon] = {
            "n": n,
            "hit_rate": (weighted_hits / n) if n > 0 else None,
        }
    return calls, horizons


def _rank_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Assign the gated main rank and the separate Evidence-only rank.

    Ties break on skill measures first, not on rule, trade or claim volume.
    """
    ordered = sorted(
        rows,
        key=lambda row: (
            -round(float(row["evidence_score_raw"]), 10),
            -(
                float(row["share_pf_gt1_both"])
                if row.get("share_pf_gt1_both") is not None
                else -1.0
            ),
            -(
                float(row["share_pf_gt1_5bp"])
                if row.get("share_pf_gt1_5bp") is not None
                else -1.0
            ),
            -(
                float(row["median_pf_5bp"])
                if row.get("median_pf_5bp") is not None
                else -1.0
            ),
            -(
                float(row["forward_hit_rate_avg"])
                if row.get("forward_hit_rate_avg") is not None
                else -1.0
            ),
            str(row.get("channel_id") or ""),
            str(row.get("channel") or ""),
        ),
    )
    main_rank = 0
    for evidence_rank, row in enumerate(ordered, start=1):
        row["evidence_only_rank"] = evidence_rank
        if int(row.get("counted_rules") or 0) >= MIN_MAIN_RULES:
            main_rank += 1
            row["rank"] = main_rank
            row["evidence_gate"] = "main"
        else:
            row["rank"] = None
            row["evidence_gate"] = "too_little"
    return ordered


def build_creator_ranking(root: str | Path | None = None) -> list[dict[str, Any]]:
    """Build one ranking row per Part 1 channel from stored data only."""
    root_path = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]
    index = _load_json(root_path / "data" / "scorecards" / "index.json")
    forward = _load_json(root_path / "data" / "forward" / "summary.json")
    summary = _load_json(root_path / "data" / "backtest" / "summary.json")
    claims = _load_claims_index(root_path)
    channels = _part1_channels(root_path, index, forward, claims)

    claims_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    claims_by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in claims:
        cid = str(item.get("channel_id") or "").strip()
        name = str(item.get("channel") or "").strip()
        if cid:
            claims_by_id[cid].append(item)
        if name:
            claims_by_name[name].append(item)

    forward_by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    forward_by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in forward.get("channels") or []:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("channel_id") or "").strip()
        name = str(item.get("name") or "").strip()
        if cid:
            forward_by_id[cid].append(item)
        if name:
            forward_by_name[name].append(item)

    specs_by_claim_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in summary.get("specs") or []:
        if isinstance(row, dict) and row.get("claim_id"):
            specs_by_claim_id[str(row["claim_id"])].append(row)

    rows: list[dict[str, Any]] = []
    for channel in channels:
        name = str(channel.get("name") or channel.get("channel_id") or "").strip()
        channel_id = str(channel.get("channel_id") or "").strip()
        band = str(channel.get("band") or "gray").strip().lower()
        if band not in ("red", "gray", "black"):
            band = "gray"
        band_2bp = str(channel.get("band_2bp") or band).strip().lower()
        if band_2bp not in ("red", "gray", "black"):
            band_2bp = band

        counted_claims = [
            claim for claim in (channel.get("claims") or [])
            if isinstance(claim, dict) and claim.get("counted")
        ]
        counted_rules = int(channel.get("tested_claims") or 0)
        if counted_rules == 0 and counted_claims:
            counted_rules = len(counted_claims)
        counted_trades = int(channel.get("total_trades") or 0)

        pf_5bp = [
            value
            for claim in counted_claims
            if (value := _number(claim.get("profit_factor"))) is not None
        ]
        pf_2bp = [
            value
            for claim in counted_claims
            if (value := _number(claim.get("profit_factor_2bp"))) is not None
        ]
        median_pf_5bp = statistics.median(pf_5bp) if pf_5bp else None
        median_pf_2bp = statistics.median(pf_2bp) if pf_2bp else None
        share_denom = counted_rules if counted_rules > 0 else len(counted_claims)
        above_5bp = sum(
            1
            for claim in counted_claims
            if (value := _number(claim.get("profit_factor"))) is not None and value > 1.0
        )
        above_2bp = sum(
            1
            for claim in counted_claims
            if (value := _number(claim.get("profit_factor_2bp"))) is not None and value > 1.0
        )
        above_both = sum(
            1
            for claim in counted_claims
            if (v5 := _number(claim.get("profit_factor"))) is not None
            and v5 > 1.0
            and (v2 := _number(claim.get("profit_factor_2bp"))) is not None
            and v2 > 1.0
        )
        share_above_5bp = (above_5bp / share_denom) if share_denom > 0 else None
        share_above_2bp = (above_2bp / share_denom) if share_denom > 0 else None
        share_above_both = (above_both / share_denom) if share_denom > 0 else None

        forward_calls, forward_horizons = _aggregate_forward(
            _forward_entries(channel, forward_by_name, forward_by_id)
        )
        hit_rates = [
            float(horizon["hit_rate"])
            for horizon in forward_horizons.values()
            if horizon["n"] > 0 and horizon["hit_rate"] is not None
        ]
        forward_hit_rate_avg = (sum(hit_rates) / len(hit_rates)) if hit_rates else None

        channel_claims = _channel_claims(channel, claims_by_id, claims_by_name)
        claims_extracted = len(channel_claims)
        testable_claims = [
            claim
            for claim in channel_claims
            if str(claim.get("testability") or "") == "testable"
        ]
        claims_testable = len(testable_claims)
        testable_ids = {str(claim.get("claim_id") or "") for claim in testable_claims}
        all_claim_ids = {str(claim.get("claim_id") or "") for claim in channel_claims}
        spec_rows = [
            row
            for claim_id in all_claim_ids
            for row in specs_by_claim_id.get(claim_id, [])
        ]
        result_ids = {
            str(row.get("claim_id"))
            for row in spec_rows
            if str(row.get("status") or "") in ("done", "no_signal")
        }
        data_blocked_ids = {
            str(row.get("claim_id"))
            for row in spec_rows
            if str(row.get("status") or "") == "blocked"
            and str(row.get("blocker") or "") in ("data", "both")
        }
        rule_blocked_ids = {
            str(row.get("claim_id"))
            for row in spec_rows
            if str(row.get("status") or "") == "blocked"
            and str(row.get("blocker") or "") in ("rule", "indicator")
        }
        all_spec_ids = {str(row.get("claim_id")) for row in spec_rows}
        claims_with_stored_data = len(testable_ids & result_ids)
        claims_data_blocked = len(testable_ids & data_blocked_ids)
        claims_rule_blocked = len(testable_ids & rule_blocked_ids)
        claims_no_spec = len(testable_ids - all_spec_ids)

        share_tested_frac = (
            (counted_rules / claims_testable) if claims_testable > 0 else 0.0
        )
        coverage_frac = (
            (claims_with_stored_data / claims_testable) if claims_testable > 0 else 0.0
        )

        # Backtest quality: consistency (PF > 1 at BOTH levels) is the largest
        # part. PF <= 1.0 scores 0, PF >= 2.0 scores 100.
        pf5_component = (
            100.0 * _clip((median_pf_5bp - 1.0) / 1.0)
            if median_pf_5bp is not None
            else 0.0
        )
        pf2_component = (
            100.0 * _clip((median_pf_2bp - 1.0) / 1.0)
            if median_pf_2bp is not None
            else 0.0
        )
        both_component = 100.0 * (share_above_both or 0.0)
        backtest_raw = (
            BACKTEST_WEIGHTS["median_pf_5bp"] * pf5_component
            + BACKTEST_WEIGHTS["median_pf_2bp"] * pf2_component
            + BACKTEST_WEIGHTS["share_pf_above_1_both"] * both_component
        )
        # Stronger-than-linear shrink, full weight at 5 counted rules:
        # 1 rule = 0.04, 3 rules = 0.36, 4 rules = 0.64, 5+ rules = 1.00.
        backtest_shrink = min(1.0, counted_rules / float(BACKTEST_SHRINK_RULES)) ** 2
        backtest_quality_score = backtest_raw * backtest_shrink

        # Forward: equal average of available horizon hit rates, above 50% coin flip.
        forward_above_coin = (
            100.0 * _clip((forward_hit_rate_avg - 0.5) / 0.5)
            if forward_hit_rate_avg is not None
            else 0.0
        )
        forward_shrink = min(1.0, forward_calls / float(FORWARD_SHRINK_CALLS))
        forward_record_score = forward_above_coin * forward_shrink

        extracted_component = 100.0 * min(1.0, claims_extracted / float(EXTRACTED_CAP))
        testable_component = 100.0 * min(1.0, claims_testable / float(TESTABLE_CAP))
        share_tested_component = 100.0 * share_tested_frac
        claim_volume_score_raw = (
            CLAIM_WEIGHTS["extracted"] * extracted_component
            + CLAIM_WEIGHTS["testable"] * testable_component
            + CLAIM_WEIGHTS["share_tested"] * share_tested_component
        )
        # Claim volume cannot lift a channel that lacks a real, passing sample:
        # it needs the 3-rule gate and at least half its rules with PF > 1 at 5 bp.
        claim_volume_allowed = bool(
            counted_rules >= MIN_MAIN_RULES
            and share_above_5bp is not None
            and share_above_5bp >= 0.5
        )
        claim_volume_score = claim_volume_score_raw if claim_volume_allowed else 0.0

        coverage_confidence = min(1.0, claims_testable / float(COVERAGE_SAMPLE_MIN))
        data_coverage_score = 100.0 * coverage_frac * coverage_confidence

        evidence_score_raw = (
            RANK_WEIGHTS["backtest_quality"] * backtest_quality_score
            + RANK_WEIGHTS["forward_record"] * forward_record_score
            + RANK_WEIGHTS["claim_volume"] * claim_volume_score
            + RANK_WEIGHTS["data_coverage"] * data_coverage_score
        )

        sample_issues: list[str] = []
        if counted_rules < MIN_BACKTEST_RULES:
            sample_issues.append(f"few rules ({counted_rules}<{MIN_BACKTEST_RULES})")
        if forward_calls < MIN_FORWARD_CALLS:
            sample_issues.append(f"few calls ({forward_calls}<{MIN_FORWARD_CALLS})")

        row: dict[str, Any] = {
            "rank": None,
            "evidence_only_rank": 0,
            "evidence_gate": (
                "main" if counted_rules >= MIN_MAIN_RULES else "too_little"
            ),
            "channel": name,
            "channel_id": channel_id,
            "current_band": band,
            "current_band_2bp": band_2bp,
            "evidence_score_raw": evidence_score_raw,
            "evidence_score": round(evidence_score_raw, 2),
            "sample_flag": "ok" if not sample_issues else "; ".join(sample_issues),
            "backtest_sample_ok": counted_rules >= MIN_BACKTEST_RULES,
            "forward_sample_ok": forward_calls >= MIN_FORWARD_CALLS,
            "counted_rules": counted_rules,
            "counted_trades": counted_trades,
            "median_pf_5bp": median_pf_5bp,
            "median_pf_2bp": median_pf_2bp,
            "rules_pf_gt1_5bp": above_5bp,
            "rules_pf_gt1_2bp": above_2bp,
            "rules_pf_gt1_both": above_both,
            "share_pf_gt1_5bp": share_above_5bp,
            "share_pf_gt1_2bp": share_above_2bp,
            "share_pf_gt1_both": share_above_both,
            "backtest_shrink": backtest_shrink,
            "backtest_quality_score": backtest_quality_score,
            "forward_calls_total": forward_calls,
            "forward_hit_rate_avg": forward_hit_rate_avg,
            "forward_shrink": forward_shrink,
            "forward_record_score": forward_record_score,
            "claims_extracted": claims_extracted,
            "claims_testable": claims_testable,
            "claims_with_stored_data": claims_with_stored_data,
            "claims_data_blocked": claims_data_blocked,
            "claims_rule_blocked": claims_rule_blocked,
            "claims_no_spec": claims_no_spec,
            "share_tested": share_tested_frac,
            "claim_volume_allowed": claim_volume_allowed,
            "claim_volume_score_raw": claim_volume_score_raw,
            "claim_volume_score": claim_volume_score,
            "data_coverage_share": coverage_frac,
            "data_coverage_score": data_coverage_score,
        }
        for horizon in HORIZONS:
            h = forward_horizons[horizon]
            row[f"forward_{horizon}_n"] = h["n"]
            row[f"forward_{horizon}_hit_rate"] = h["hit_rate"]
        rows.append(row)

    ordered = _rank_rows(rows)
    for row in ordered:
        row.pop("evidence_score_raw", None)
    return ordered


def _format_csv_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if math.isinf(value):
            return "inf"
        return round(value, 6)
    return value


def write_creator_ranking_csv(
    rows: list[dict[str, Any]],
    path: str | Path,
) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=CSV_COLUMNS, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _format_csv_value(row.get(key)) for key in CSV_COLUMNS})
    return path


def _average_ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _spearman(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    rx = _average_ranks(xs)
    ry = _average_ranks(ys)
    mx = sum(rx) / len(rx)
    my = sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(
        sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)
    )
    return (num / den) if den else None


def label_agreement(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Summary of how the evidence rank sits beside the current band labels."""
    counts = {"red": 0, "gray": 0, "black": 0}
    for row in rows:
        band = str(row.get("current_band") or "gray")
        if band not in counts:
            band = "gray"
        counts[band] += 1
    by_evidence = sorted(rows, key=lambda r: int(r.get("evidence_only_rank") or 0))
    top10 = by_evidence[:10]
    top10_counts = {"red": 0, "gray": 0, "black": 0}
    for row in top10:
        band = str(row.get("current_band") or "gray")
        if band not in top10_counts:
            band = "gray"
        top10_counts[band] += 1
    main_rows = [r for r in rows if r.get("evidence_gate") == "main"]
    too_little_rows = [r for r in rows if r.get("evidence_gate") == "too_little"]
    main_counts = {"red": 0, "gray": 0, "black": 0}
    for row in main_rows:
        band = str(row.get("current_band") or "gray")
        if band not in main_counts:
            band = "gray"
        main_counts[band] += 1
    too_little_counts = {"red": 0, "gray": 0, "black": 0}
    for row in too_little_rows:
        band = str(row.get("current_band") or "gray")
        if band not in too_little_counts:
            band = "gray"
        too_little_counts[band] += 1
    black = [r for r in rows if r.get("current_band") == "black"]
    gray = [r for r in rows if r.get("current_band") == "gray"]
    gray_above_black = sum(
        1
        for g in gray
        for b in black
        if int(g.get("evidence_only_rank") or 0)
        < int(b.get("evidence_only_rank") or 0)
    )
    pair_total = len(gray) * len(black)
    verdict = {"red": 1.0, "gray": 0.0, "black": -1.0}
    verdict_spearman = _spearman(
        [verdict.get(str(r.get("current_band") or "gray"), 0.0) for r in rows],
        [float(r.get("evidence_score") or 0.0) for r in rows],
    )
    rule_channels = [r for r in rows if int(r.get("counted_rules") or 0) > 0]
    return {
        "label_counts": counts,
        "main_count": len(main_rows),
        "too_little_count": len(too_little_rows),
        "main_label_counts": main_counts,
        "too_little_label_counts": too_little_counts,
        "top10_label_counts": top10_counts,
        "gray_above_black_pairs": gray_above_black,
        "gray_black_pairs": pair_total,
        "gray_above_black_rate": (
            gray_above_black / pair_total if pair_total else None
        ),
        "label_verdict_spearman": verdict_spearman,
        "counted_rule_channels": len(rule_channels),
        "counted_rule_channels_in_main": len(main_rows),
        "too_little_rule_channels": len(rule_channels) - len(main_rows),
    }
