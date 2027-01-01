"""Build per-channel scorecards from backtest summary rows and specs.

The rules implemented here are defined in docs/scoring.md. This module never
edits a backtest spec or a backtest result file.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from backtest.defaults import CURRENT_COST_BPS_SIDE, LOW_COST_BPS_SIDE

PERCENTILE_FIELD = "matched_exit_random_control_percentile"
LEGACY_PERCENTILE_FIELD = "random_control_percentile"
PERCENTILE_LABEL = "percentile vs random entries with the same exits"

WEIGHTS = {
    "profit_factor": 0.25,
    "total_return": 0.20,
    "max_drawdown": 0.15,
    # Historical weight key; this 25% component now uses the matched-exit percentile.
    "random_control_percentile": 0.25,
    "out_of_sample_return": 0.15,
}

DEFAULT_MIN_CLAIMS = 3
MIN_TESTED_TRADES = 20
MIN_TOTAL_TRADES = 100
DUPLICATE_PENALTY = 5.0
MAX_DUPLICATE_PENALTY = 20.0
RED_SCORE = 65.0
BLACK_SCORE = 40.0
MIN_WINNING_CLAIMS_RED = 2


def _clip(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def _strip_basis(value: Any) -> Any:
    """Remove descriptive basis text; keep only executable rule fields."""
    if isinstance(value, dict):
        return {k: _strip_basis(v) for k, v in value.items() if k != "basis"}
    if isinstance(value, list):
        return [_strip_basis(v) for v in value]
    return value


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _rule_blocks(spec: dict[str, Any]) -> dict[str, Any]:
    return {
        "entry": _strip_basis(spec.get("entry")),
        "exit": _strip_basis(spec.get("exit")),
        "stop": _strip_basis(spec.get("stop")),
        "target": _strip_basis(spec.get("target")),
    }


def _duplicate_key(spec: dict[str, Any]) -> str:
    """Same test set: source video, executable rule, asset/timeframe/venue/side/timing."""
    return _canonical(
        {
            "source_url": spec.get("source_url"),
            "entry": _strip_basis(spec.get("entry")),
            "exit": _strip_basis(spec.get("exit")),
            "stop": _strip_basis(spec.get("stop")),
            "target": _strip_basis(spec.get("target")),
            "asset": spec.get("asset"),
            "venue": spec.get("venue"),
            "timeframe": spec.get("timeframe"),
            "side": spec.get("side"),
            "entry_timing": spec.get("entry_timing", "next_open"),
        }
    )


def _rule_video_key(spec: dict[str, Any]) -> str:
    """Same rule from same source video, ignoring asset/timeframe (penalty key)."""
    return _canonical(
        {
            "source_url": spec.get("source_url"),
            "rules": _rule_blocks(spec),
        }
    )


def adjusted_percentile(raw_percentile: float | None, n_attempts: int) -> float | None:
    """Bonferroni-style upper-tail correction: max(0, 1 - N * (1 - p))."""
    if raw_percentile is None:
        return None
    n = max(1, int(n_attempts))
    return max(0.0, 1.0 - n * (1.0 - float(raw_percentile)))


def _profit_factor_component(value: float | None, row: dict[str, Any]) -> float:
    if value is None:
        trades = row.get("trades")
        wins = row.get("wins")
        if trades is not None and wins is not None and trades > 0 and wins == trades:
            return 100.0
        return 0.0
    return 100.0 * _clip(float(value) / 2.0)


def _return_component(value: float | None) -> float:
    if value is None:
        return 0.0
    return 100.0 * _clip((float(value) + 0.5) / 1.0)


def _drawdown_component(value: float | None) -> float:
    if value is None:
        return 0.0
    return 100.0 * _clip(1.0 - float(value) / 0.5)


def claim_components(row: dict[str, Any], n_attempts: int) -> dict[str, float]:
    """Return the five 0..100 components and the adjusted percentile.

    The percentile component uses the matched-exit random-entry percentile
    (percentile vs random entries with the same exits). The historical
    ``random_control_percentile`` key stays as the weight key for compatibility.
    """
    raw_pct = row.get(PERCENTILE_FIELD)
    adj_pct = adjusted_percentile(raw_pct, n_attempts)
    return {
        "profit_factor": _profit_factor_component(row.get("profit_factor"), row),
        "total_return": _return_component(row.get("total_return")),
        "max_drawdown": _drawdown_component(row.get("max_drawdown")),
        "random_control_percentile": 100.0 * (adj_pct if adj_pct is not None else 0.0),
        "out_of_sample_return": _return_component(row.get("out_of_sample_return")),
        "adjusted_percentile": adj_pct if adj_pct is not None else 0.0,
    }


def claim_score(row: dict[str, Any], n_attempts: int) -> tuple[float, float | None, dict[str, float]]:
    comps = claim_components(row, n_attempts)
    score = sum(WEIGHTS[k] * comps[k] for k in WEIGHTS)
    raw_pct = row.get(PERCENTILE_FIELD)
    adj = adjusted_percentile(raw_pct, n_attempts)
    return round(score, 2), adj, comps


def classify_band(
    score: float | None,
    tested_claims: int,
    total_trades: int,
    winning_claims: int,
    min_claims: int = DEFAULT_MIN_CLAIMS,
) -> str:
    """Return red, black or gray using docs/scoring.md order."""
    if tested_claims == 0 or tested_claims < int(min_claims) or total_trades < MIN_TOTAL_TRADES:
        return "gray"
    assert score is not None
    if score < BLACK_SCORE:
        return "black"
    if score >= RED_SCORE and winning_claims >= MIN_WINNING_CLAIMS_RED:
        return "red"
    return "gray"


def _reason(
    band: str,
    score: float | None,
    tested_claims: int,
    total_trades: int,
    winning_claims: int,
    min_claims: int,
    duplicate_penalty: float,
) -> str:
    if band == "gray" and (
        tested_claims == 0 or tested_claims < min_claims or total_trades < MIN_TOTAL_TRADES
    ):
        return (
            f"Gray: {tested_claims} tested claims (minimum {min_claims}) and "
            f"{total_trades} total trades (minimum {MIN_TOTAL_TRADES}) are too small a sample."
        )
    assert score is not None
    extra = ""
    if duplicate_penalty > 0:
        extra = f" after a {duplicate_penalty:.0f}-point duplicate-rule penalty"
    if band == "black":
        return (
            f"Black: score {score:.2f} is below the {BLACK_SCORE:.0f} black threshold "
            f"across {tested_claims} tested claims and {total_trades} trades{extra}."
        )
    if band == "red":
        return (
            f"Red: score {score:.2f} is at least {RED_SCORE:.0f} with {winning_claims} "
            f"winning claims across {tested_claims} tested claims and {total_trades} trades{extra}."
        )
    if score >= RED_SCORE and winning_claims < MIN_WINNING_CLAIMS_RED:
        return (
            f"Gray: score {score:.2f} is high but only {winning_claims} winning claim(s) "
            f"exist, and red needs at least {MIN_WINNING_CLAIMS_RED} so one winner cannot make a channel red."
        )
    return (
        f"Gray: score {score:.2f} is between the {BLACK_SCORE:.0f} black threshold and the "
        f"{RED_SCORE:.0f} red threshold, so there is no clear signal{extra}."
    )


def _load_claims_index(root: Path) -> dict[str, dict[str, Any]]:
    index_path = root / "data" / "claims" / "index.jsonl"
    out: dict[str, dict[str, Any]] = {}
    if not index_path.exists():
        return out
    with index_path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            cid = item.get("claim_id")
            if isinstance(cid, str):
                out[cid] = item
    return out


def _load_written_only_channels(root: Path) -> dict[str, str]:
    """Return name -> channel_id for configured written-only creators."""
    path = root / "data" / "youtube" / "sources.yaml"
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    out: dict[str, str] = {}
    for item in data.get("channels") or []:
        if not isinstance(item, dict) or not item.get("written_only"):
            continue
        name = str(item.get("name") or "").strip()
        channel_id = str(item.get("channel_id") or "").strip()
        if name and channel_id:
            out[name] = channel_id
    return out


def _load_spec(root: Path, rel_path: str | None, claim_id: str) -> dict[str, Any] | None:
    path = root / (rel_path or f"specs/{claim_id}.yaml")
    if not path.exists():
        return None
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        return None
    return raw if isinstance(raw, dict) else None


def _row_for_low_cost(row: dict[str, Any]) -> dict[str, Any]:
    """Return a row with 2 bp fields substituted when the summary has them."""
    if (
        "low_cost_total_return" not in row
        and "low_cost_random_control_percentile" not in row
        and "low_cost_matched_exit_random_control_percentile" not in row
    ):
        return row
    out = dict(row)
    for key in (
        "trades",
        "profit_factor",
        "total_return",
        "max_drawdown",
        "random_control_percentile",
        "matched_exit_random_control_percentile",
        "in_sample_return",
        "out_of_sample_return",
    ):
        low_key = f"low_cost_{key}"
        if low_key in row:
            out[key] = row[low_key]
    return out


def _claim_row_sort_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (
        0 if row.get("counted") else 1,
        -(row.get("score") if row.get("score") is not None else -1.0),
        -(row.get("adjusted_percentile") or 0.0),
        -(row.get("profit_factor") if row.get("profit_factor") is not None else -1.0),
        -(row.get("total_return") if row.get("total_return") is not None else -1.0),
        row.get("max_drawdown") if row.get("max_drawdown") is not None else 1.0,
        str(row.get("claim_id") or ""),
    )


def build_scorecards(
    root: str | Path = ".",
    min_claims: int = DEFAULT_MIN_CLAIMS,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Compute the scorecard index; write output files unless dry_run is true."""
    root = Path(root)
    summary_path = root / "data" / "backtest" / "summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"backtest summary not found: {summary_path}")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    specs_rows: list[dict[str, Any]] = list(summary.get("specs") or [])
    claims_index = _load_claims_index(root)

    done_rows = [r for r in specs_rows if r.get("status") == "done"]
    n_attempts = sum(1 for r in done_rows if r.get(PERCENTILE_FIELD) is not None)
    n_attempts = max(1, n_attempts)

    # Detect duplicates across all done rows, earlier = smaller claim_id.
    spec_by_claim: dict[str, dict[str, Any] | None] = {}
    duplicate_by_claim: dict[str, str] = {}
    seen_duplicate_keys: dict[str, str] = {}
    for row in sorted(done_rows, key=lambda r: str(r.get("claim_id") or "")):
        cid = str(row.get("claim_id") or "")
        spec = _load_spec(root, row.get("spec_path"), cid)
        spec_by_claim[cid] = spec
        if spec is None:
            continue
        key = _duplicate_key(spec)
        if key in seen_duplicate_keys:
            duplicate_by_claim[cid] = seen_duplicate_keys[key]
        else:
            seen_duplicate_keys[key] = cid

    # Group every summary row by channel name.
    channels: dict[str, dict[str, Any]] = {}
    for row in specs_rows:
        name = str(row.get("channel") or "Unknown")
        channels.setdefault(name, {"rows": [], "specs": {}, "channel_id": ""})
        channels[name]["rows"].append(row)
        cid = str(row.get("claim_id") or "")
        if cid:
            spec = spec_by_claim.get(cid)
            if spec is None:
                spec = _load_spec(root, row.get("spec_path"), cid)
            if spec is not None:
                channels[name]["specs"][cid] = spec
            claim_meta = claims_index.get(cid) or {}
            ch_id = spec.get("channel_id") if spec else None
            if not ch_id:
                ch_id = claim_meta.get("channel_id")
            if ch_id and not channels[name]["channel_id"]:
                channels[name]["channel_id"] = str(ch_id)

    # Registered written-only creators appear as gray when they have no specs yet.
    for name, channel_id in _load_written_only_channels(root).items():
        channels.setdefault(name, {"rows": [], "specs": {}, "channel_id": channel_id})
        if not channels[name]["channel_id"]:
            channels[name]["channel_id"] = channel_id

    computed_at = datetime.now(timezone.utc)
    computed_on = computed_at.date().isoformat()
    channel_entries: list[dict[str, Any]] = []

    for name, bucket in channels.items():
        rows = bucket["rows"]
        done = sorted(
            [r for r in rows if r.get("status") == "done"],
            key=lambda r: str(r.get("claim_id") or ""),
        )
        claim_rows: list[dict[str, Any]] = []
        for row in done:
            cid = str(row.get("claim_id") or "")
            spec = bucket["specs"].get(cid)
            if spec is None:
                spec = _load_spec(root, row.get("spec_path"), cid)
            score, adj, _ = claim_score(row, n_attempts)
            legacy_adj = adjusted_percentile(row.get(LEGACY_PERCENTILE_FIELD), n_attempts)
            low_row = _row_for_low_cost(row)
            score_2bp, adj_2bp, _ = claim_score(low_row, n_attempts)
            legacy_adj_2bp = adjusted_percentile(low_row.get(LEGACY_PERCENTILE_FIELD), n_attempts)
            interpretation = "default" if spec and spec.get("interpretation") == "default" else "literal"
            defaults = dict(spec.get("defaults") or {}) if interpretation == "default" else {}
            trades = row.get("trades")
            counted = True
            excluded_reason = None
            if spec is None:
                counted = False
                excluded_reason = "missing_spec"
            if trades is None or int(trades) < MIN_TESTED_TRADES:
                counted = False
                excluded_reason = excluded_reason or "fewer_than_20_trades"
            duplicate_of = duplicate_by_claim.get(cid)
            if duplicate_of is not None:
                counted = False
                excluded_reason = "duplicate"
            claim_rows.append(
                {
                    "claim_id": cid,
                    "title": row.get("title"),
                    "asset": row.get("asset"),
                    "timeframe": row.get("timeframe"),
                    "rule_source": row.get("rule_source"),
                    "interpretation": interpretation,
                    "defaults": defaults,
                    "trades": trades,
                    "profit_factor": row.get("profit_factor"),
                    "total_return": row.get("total_return"),
                    "max_drawdown": row.get("max_drawdown"),
                    "random_control_percentile": row.get(LEGACY_PERCENTILE_FIELD),
                    "legacy_adjusted_percentile": round(legacy_adj, 6) if legacy_adj is not None else None,
                    "matched_exit_random_control_percentile": row.get(PERCENTILE_FIELD),
                    "adjusted_percentile": round(adj, 6) if adj is not None else None,
                    "out_of_sample_return": row.get("out_of_sample_return"),
                    "score": score,
                    "winning": bool((row.get("total_return") or 0.0) > 0.0),
                    "score_2bp": score_2bp,
                    "adjusted_percentile_2bp": round(adj_2bp, 6) if adj_2bp is not None else None,
                    "legacy_adjusted_percentile_2bp": round(legacy_adj_2bp, 6) if legacy_adj_2bp is not None else None,
                    "profit_factor_2bp": low_row.get("profit_factor"),
                    "total_return_2bp": low_row.get("total_return"),
                    "max_drawdown_2bp": low_row.get("max_drawdown"),
                    "random_control_percentile_2bp": low_row.get(LEGACY_PERCENTILE_FIELD),
                    "matched_exit_random_control_percentile_2bp": low_row.get(PERCENTILE_FIELD),
                    "out_of_sample_return_2bp": low_row.get("out_of_sample_return"),
                    "winning_2bp": bool((low_row.get("total_return") or 0.0) > 0.0),
                    "counted": counted,
                    "duplicate_of": duplicate_of,
                    "excluded_reason": excluded_reason,
                }
            )
        claim_rows.sort(key=_claim_row_sort_key)
        counted_rows = [r for r in claim_rows if r["counted"]]
        tested_claims = len(counted_rows)
        total_trades = sum(int(r["trades"] or 0) for r in counted_rows)
        winning_claims = sum(1 for r in counted_rows if r["winning"])
        defaults_used = sum(1 for r in counted_rows if r.get("interpretation") == "default")
        if total_trades > 0:
            base = sum(float(r["score"]) * int(r["trades"] or 0) for r in counted_rows) / total_trades
        else:
            base = 0.0

        # Duplicate-rule penalty counts extra done specs sharing source video + rule.
        video_key_counts: dict[str, int] = {}
        for row in done:
            cid = str(row.get("claim_id") or "")
            spec = bucket["specs"].get(cid)
            if spec is None:
                continue
            key = _rule_video_key(spec)
            video_key_counts[key] = video_key_counts.get(key, 0) + 1
        extras = sum(max(0, count - 1) for count in video_key_counts.values())
        duplicate_penalty = float(min(MAX_DUPLICATE_PENALTY, DUPLICATE_PENALTY * extras))
        score: float | None
        if tested_claims == 0 or total_trades == 0:
            score = None
        else:
            score = round(max(0.0, base - duplicate_penalty), 2)

        band = classify_band(score, tested_claims, total_trades, winning_claims, min_claims)
        reason = _reason(
            band,
            score,
            tested_claims,
            total_trades,
            winning_claims,
            min_claims,
            duplicate_penalty,
        )
        winning_claims_2bp = sum(1 for r in counted_rows if r.get("winning_2bp", r.get("winning")))
        if total_trades > 0:
            base_2bp = sum(float(r.get("score_2bp", r["score"])) * int(r["trades"] or 0) for r in counted_rows) / total_trades
        else:
            base_2bp = 0.0
        score_2bp: float | None
        if tested_claims == 0 or total_trades == 0:
            score_2bp = None
        else:
            score_2bp = round(max(0.0, base_2bp - duplicate_penalty), 2)
        band_2bp = classify_band(score_2bp, tested_claims, total_trades, winning_claims_2bp, min_claims)
        reason_2bp = _reason(
            band_2bp,
            score_2bp,
            tested_claims,
            total_trades,
            winning_claims_2bp,
            min_claims,
            duplicate_penalty,
        )
        channel_entries.append(
            {
                "name": name,
                "channel_id": bucket["channel_id"] or "",
                "tested_claims": tested_claims,
                "total_trades": total_trades,
                "score": score,
                "band": band,
                "reason": reason,
                "cost_bps_side": CURRENT_COST_BPS_SIDE,
                "score_2bp": score_2bp,
                "band_2bp": band_2bp,
                "reason_2bp": reason_2bp,
                "winning_claims_2bp": winning_claims_2bp,
                "low_cost_bps_side": LOW_COST_BPS_SIDE,
                "cost_levels": {
                    "5": {"cost_bps_side": CURRENT_COST_BPS_SIDE, "score": score, "band": band, "reason": reason},
                    "2": {"cost_bps_side": LOW_COST_BPS_SIDE, "score": score_2bp, "band": band_2bp, "reason": reason_2bp},
                },
                "winning_claims": winning_claims,
                "defaults_used": defaults_used,
                "duplicate_penalty": duplicate_penalty,
                "computed_on": computed_on,
                "blocked_claims": [
                    str(r.get("claim_id"))
                    for r in sorted(rows, key=lambda x: str(x.get("claim_id") or ""))
                    if r.get("status") == "blocked"
                ],
                "no_signal_claims": [
                    str(r.get("claim_id"))
                    for r in sorted(rows, key=lambda x: str(x.get("claim_id") or ""))
                    if r.get("status") == "no_signal"
                ],
                "claims": claim_rows,
            }
        )

    channel_entries.sort(
        key=lambda c: (
            0 if c["score"] is not None else 1,
            -(c["score"] if c["score"] is not None else 0.0),
            -int(c["tested_claims"]),
            -int(c["total_trades"]),
            str(c["channel_id"]),
            str(c["name"]),
        )
    )

    index = {
        "generated_at": computed_at.isoformat(timespec="seconds"),
        "computed_on": computed_on,
        "source": "data/backtest/summary.json",
        "rules_doc": "docs/scoring.md",
        "min_claims": int(min_claims),
        "min_trades": MIN_TOTAL_TRADES,
        "min_claim_trades": MIN_TESTED_TRADES,
        "percentile_input": PERCENTILE_FIELD,
        "legacy_percentile_input": LEGACY_PERCENTILE_FIELD,
        "percentile_label": PERCENTILE_LABEL,
        "multiple_testing_attempts": n_attempts,
        "cost_bps_side": CURRENT_COST_BPS_SIDE,
        "low_cost_bps_side": LOW_COST_BPS_SIDE,
        "cost_levels": {
            "5": {"cost_bps_side": CURRENT_COST_BPS_SIDE, "label": "headline"},
            "2": {"cost_bps_side": LOW_COST_BPS_SIDE, "label": "optimistic"},
        },
        "weights": dict(WEIGHTS),
        "thresholds": {
            "red_score": RED_SCORE,
            "black_score": BLACK_SCORE,
            "min_winning_claims_red": MIN_WINNING_CLAIMS_RED,
            "duplicate_penalty": DUPLICATE_PENALTY,
            "max_duplicate_penalty": MAX_DUPLICATE_PENALTY,
        },
        "channel_count": len(channel_entries),
        "channels": channel_entries,
    }
    if not dry_run:
        write_scorecards(root, index)
    return index


def _fmt_score(score: Any) -> str:
    return "—" if score is None else f"{float(score):.2f}"


def render_markdown(index: dict[str, Any]) -> str:
    lines = [
        "# Channel scorecards (Phase 5)",
        "",
        f"Computed on {index.get('computed_on')} from `{index.get('source')}`. "
        "Generated file: do not edit by hand. Rules: `docs/scoring.md`.",
        "",
        f"Minimum tested claims: {index.get('min_claims')}; minimum total trades: "
        f"{index.get('min_trades')}; multiple-testing attempts N: "
        f"{index.get('multiple_testing_attempts')}.",
        "",
        f"Scored percentile: {index.get('percentile_input', PERCENTILE_FIELD)} "
        f"({index.get('percentile_label', PERCENTILE_LABEL)}). "
        f"Legacy number kept in the JSON: {index.get('legacy_percentile_input', LEGACY_PERCENTILE_FIELD)}.",
        "",
        "| Channel | Channel ID | Tested claims | Total trades | Score | Band | Reason | Score (2 bp) | Band (2 bp) | Reason (2 bp) |",
        "| --- | --- | ---: | ---: | ---: | --- | --- | ---: | --- | --- |",
    ]
    for ch in index.get("channels", []):
        cells = [
            str(ch.get("name") or "—"),
            str(ch.get("channel_id") or "—"),
            str(ch.get("tested_claims", 0)),
            str(ch.get("total_trades", 0)),
            _fmt_score(ch.get("score")),
            str(ch.get("band") or "—"),
            str(ch.get("reason") or "—"),
            _fmt_score(ch.get("score_2bp", ch.get("score"))),
            str(ch.get("band_2bp") or ch.get("band") or "—"),
            str(ch.get("reason_2bp") or ch.get("reason") or "—"),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.extend(
        [
            "",
            "No list is published from this file. Gray is the default when a channel has "
            "too few tested claims or total trades. See `docs/scoring.md` for all rules.",
            "",
        ]
    )
    return "\n".join(lines)


def write_scorecards(root: str | Path, index: dict[str, Any]) -> tuple[Path, Path]:
    root = Path(root)
    out_dir = root / "data" / "scorecards"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "index.json"
    md_path = out_dir / "index.md"
    json_path.write_text(
        json.dumps(index, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_markdown(index), encoding="utf-8")
    return json_path, md_path
