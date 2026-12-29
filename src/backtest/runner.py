"""Result card / JSON writer and CLI helpers for the general backtest engine."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from .engine import load_market_data, run_analysis, window_indices
from .spec import SpecError, load_spec, validate_spec


class BlockedSpecError(RuntimeError):
    """Raised when a spec is intentionally blocked and must not be faked."""

    def __init__(self, claim_id: str, reason: str):
        super().__init__(f"spec {claim_id} is blocked: {reason}")
        self.claim_id = claim_id
        self.reason = reason


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(v) for v in value]
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if isinstance(value, np.generic):
        return _to_jsonable(value.item())
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (str, int, bool)) or value is None:
        return value
    return str(value)


def _serializable_spec(spec: dict[str, Any]) -> dict[str, Any]:
    out = dict(spec)
    data = dict(out.get("data", {}))
    for key in ("start_ts", "end_ts"):
        if key in data and data[key] is not None:
            data[key] = pd.Timestamp(data[key]).isoformat()
    out["data"] = data
    return _to_jsonable(out)


def load_claim(root: str | Path, claim_id: str) -> dict[str, Any]:
    """Load a claim record from data/claims/index.jsonl + per-claim JSON."""
    root = Path(root)
    index_path = root / "data" / "claims" / "index.jsonl"
    row = None
    if index_path.exists():
        with index_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                item = json.loads(line)
                if item.get("claim_id") == claim_id:
                    row = item
                    break
    if row is None:
        # Retired/shortlist claims can still have an existing result or spec.
        # Reuse that metadata so run_all can rerun every ready spec even when
        # the original claim record is no longer in the current claim index.
        result_path = root / "data" / "backtest" / f"{claim_id}.json"
        if result_path.exists():
            meta = json.loads(result_path.read_text(encoding="utf-8")).get("meta", {})
            return {
                "claim_id": claim_id,
                "channel": meta.get("channel"),
                "title": meta.get("title"),
                "source_url": meta.get("source_url"),
                "published_at": meta.get("published_at"),
                "quoted_text": meta.get("claim_quote"),
                "claimed_numbers": meta.get("claim_claimed_numbers"),
            }
        spec_path = root / "specs" / f"{claim_id}.yaml"
        if spec_path.exists():
            raw = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
            return {
                "claim_id": claim_id,
                "channel": raw.get("channel"),
                "title": raw.get("title"),
                "source_url": raw.get("source_url"),
                "published_at": None,
                "quoted_text": None,
                "claimed_numbers": None,
            }
        raise ValueError(f"claim_id {claim_id!r} not found in data/claims/index.jsonl")
    slug = row.get("channel_slug")
    if not slug:
        # Fallback: the index row may itself carry enough metadata.
        return row
    claim_path = root / "data" / "claims" / slug / f"{claim_id}.json"
    if not claim_path.exists():
        return row
    return json.loads(claim_path.read_text(encoding="utf-8"))


def _pct(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{100.0 * value:.{digits}f}%"


def _num(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value:.{digits}f}"


def _pf(value: float | None) -> str:
    if value is None:
        return "inf"
    return f"{value:.2f}"


def _price(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.2f}"


def _bar_cell(ts: str | None) -> str:
    if not ts:
        return "—"
    return str(ts).replace("T", " ").replace("+00:00", "")


def _metrics_row(label: str, m: dict[str, Any], bench_return: float | None = None) -> str:
    cells = [
        label,
        str(m.get("trades", "—")),
        str(m.get("wins", "—")),
        _pct(m.get("win_rate")),
        _pf(m.get("profit_factor")),
        _num(m.get("expectancy_R"), 2),
        _num(m.get("median_R"), 2),
        _pct(m.get("total_return")),
        _pct(m.get("max_drawdown")),
        _num(m.get("avg_hold_bars"), 1),
        _pct(m.get("exposure")),
    ]
    return "| " + " | ".join(cells) + " |"


def render_markdown(result: dict[str, Any]) -> str:
    """Render a human-readable result card from the result dict."""
    meta = result["meta"]
    spec = meta.get("spec", {})
    m = result["metrics"]
    bench = result["benchmark"]
    rc = result["random_control"]
    wf = result["walk_forward"]
    yearly = result["yearly"]
    trades = result["trades"]
    claim_id = meta["claim_id"]
    title = meta.get("title") or spec.get("title") or claim_id
    lines: list[str] = []
    lines.append(f"# Backtest result: {claim_id} — {title}")
    lines.append("")
    source_bits = [f"video/source: {meta.get('source_url', '—')}"]
    if meta.get("published_at"):
        source_bits.append(f"published: {meta['published_at']}")
    lines.append(f"Source claim: {meta.get('channel', '—')} (`{claim_id}`), " + ", ".join(source_bits) + ".")
    if meta.get("claim_quote"):
        quote = str(meta["claim_quote"]).replace("\n", " ").strip()
        lines.append(f"Claim quote (truncated): \"{quote}\"")
    lines.append("")
    lines.append(
        f"Spec: [specs/{claim_id}.yaml](../../specs/{claim_id}.yaml). "
        f"Machine-readable results: [data/backtest/{claim_id}.json](../../data/backtest/{claim_id}.json)."
    )
    lines.append(
        f"Generated: {meta.get('generated_at')} by `scripts/backtest/run.py` on the repo's stored data. "
        "No market data was downloaded; all numbers come from the committed JSON."
    )
    lines.append("")
    lines.append("## Verdict")
    lines.append("")
    lines.append(
        f"- **Primary run:** {m['trades']} trades, {m['wins']} wins, win rate {_pct(m.get('win_rate'))}, "
        f"profit factor {_pf(m.get('profit_factor'))}, expectancy {_num(m.get('expectancy_R'))}R, "
        f"total return {_pct(m.get('total_return'))} at {spec.get('sizing', {}).get('risk_pct', '—')}% risk per trade, "
        f"max drawdown {_pct(m.get('max_drawdown'))}, average hold {_num(m.get('avg_hold_bars'), 1)} bars "
        f"({_num(m.get('avg_hold_hours'), 1)} h), exposure {_pct(m.get('exposure'))}."
    )
    lines.append(
        f"- **Buy-and-hold benchmark (same window):** total return {_pct(bench.get('total_return'))}, "
        f"max drawdown {_pct(bench.get('max_drawdown'))}, annualised {_pct(bench.get('annualized_return'))}; "
        f"strategy annualised return {_pct(m.get('annualized_return'))}."
    )
    rc_ret = rc.get("total_return", {})
    rc_wr = rc.get("win_rate", {})
    lines.append(
        f"- **Random-entry control ({rc.get('runs')} runs):** random median total return {_pct(rc_ret.get('median'))} "
        f"(p05 {_pct(rc_ret.get('p05'))} .. p95 {_pct(rc_ret.get('p95'))}); actual result is at percentile "
        f"{_num(None if rc_ret.get('percentile') is None else 100.0 * rc_ret['percentile'], 1)} of random runs; "
        f"random median win rate {_pct(rc_wr.get('median'))}."
    )
    is_m = wf["in_sample"]["metrics"]
    oos_m = wf["out_of_sample"]["metrics"]
    lines.append(
        f"- **Walk-forward 70/30:** in-sample (to {_bar_cell(wf['split_time'])}) {is_m['trades']} trades, "
        f"return {_pct(is_m.get('total_return'))}, PF {_pf(is_m.get('profit_factor'))}; out-of-sample "
        f"{oos_m['trades']} trades, return {_pct(oos_m.get('total_return'))}, PF {_pf(oos_m.get('profit_factor'))}."
    )
    if yearly:
        best = max(yearly, key=lambda y: y["metrics"].get("total_return", -1e9))
        worst = min(yearly, key=lambda y: y["metrics"].get("total_return", 1e9))
        profitable = sum(1 for y in yearly if (y["metrics"].get("total_return") or 0) > 0)
        lines.append(
            f"- **Year by year:** {profitable}/{len(yearly)} positive years; best {best['year']} "
            f"{_pct(best['metrics'].get('total_return'))}, worst {worst['year']} {_pct(worst['metrics'].get('total_return'))}."
        )
    lines.append(
        "- **Blocked:** no — this spec is `status: ready`; every input is OHLCV-derived from stored repo data."
    )
    lines.append("")
    seq_legs = result.get("sequential_legs")
    if seq_legs:
        lines.append("## Sequential legs")
        lines.append("")
        lines.append(
            "Two separate positions in one run: leg one exits before leg two enters. "
            "Returns below are per leg; compounded return links that leg's trades in date order."
        )
        lines.append("")
        lines.append("| Leg | Trades | Wins | Win rate | Profit factor | Compounded return | Total PnL | Avg trade |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for label in ("leg1", "leg2"):
            leg = seq_legs.get(label) or {}
            lines.append(
                f"| {label} | {leg.get('trades', 0)} | {leg.get('wins', 0)} | {_pct(leg.get('win_rate'))} | "
                f"{_pf(leg.get('profit_factor'))} | {_pct(leg.get('compounded_return'))} | "
                f"{_num(leg.get('total_pnl'), 2)} | {_pct(leg.get('avg_trade_pct'))} |"
            )
        lines.append("")
    if spec.get("interpretation") == "default":
        lines.append("## Default interpretation")
        lines.append("")
        lines.append(
            "This result uses a **default interpretation** (`interpretation: default`). "
            "The claim leaves a rule detail open, so the named defaults below were applied. "
            "The result judges this default reading as much as the creator's claim."
        )
        lines.append("")
        lines.append("| Default | Value |")
        lines.append("| --- | --- |")
        defaults = spec.get("defaults") or {}
        for key in sorted(defaults):
            value = defaults[key]
            if isinstance(value, list):
                value = ", ".join(str(v) for v in value)
            lines.append(f"| `{key}` | {value} |")
        lines.append("")
    lines.append("## Plain-reading choices (where the claim leaves detail open)")
    lines.append("")
    notes = meta.get("notes") or spec.get("notes") or []
    if notes:
        for note in notes:
            lines.append(f"- {note}")
    else:
        lines.append("- No extra notes were supplied in the spec.")
    lines.append("")
    lines.append("## Data and bars")
    lines.append("")
    data = meta.get("data", {})
    win = meta.get("window", {})
    lines.append(f"- Venue/asset: `{data.get('venue')}` / `{data.get('asset')}`; timeframe `{data.get('timeframe')}`; side `{spec.get('side')}`; entry timing `{spec.get('entry_timing', 'next_open')}`.")
    lines.append(f"- Source file: `{data.get('source_path')}` ({data.get('source_rows')} source rows; {data.get('source_first_timestamp')} .. {data.get('source_last_timestamp')}).")
    if data.get("resampling"):
        lines.append(f"- Resampling: {data['resampling']}.")
    lines.append(
        f"- Bars used: {win.get('bars', m.get('bars'))}; window: {win.get('start')} .. {win.get('end')} (end exclusive in spec; last bar + timeframe shown); "
        f"first bar {data.get('first_bar')}; last bar {data.get('last_bar')}."
    )
    if data.get("partial_buckets"):
        lines.append(f"- Partial buckets kept: {data.get('partial_buckets')} (exchange gaps and/or the unfinished final bucket; no bars fabricated).")
    lines.append(
        f"- Costs: fee {_pct(spec.get('costs', {}).get('fee_rate'), 3)} per side, adverse slippage "
        f"{spec.get('costs', {}).get('slippage_ticks')} tick(s) of {spec.get('costs', {}).get('tick_size')}; "
        f"sizing fixed risk {spec.get('sizing', {}).get('risk_pct')}% of equity, notional capped at "
        f"{spec.get('sizing', {}).get('max_leverage')}x ({spec.get('sizing', {}).get('leverage_mode')})."
    )
    lines.append(
        "- Conservative intrabar rule: when both the stop and a target are touched in the same bar, the stop is assumed to hit first for all remaining size; "
        "a breakeven stop moved after a partial target is active from the next bar."
    )
    lines.append(
        "- Exposure counts bars touched by an open position (entry and exit bars included; a same-day daily trade counts as one bar). "
        f"End-of-bar exposure (position still open at the bar close) is {_pct(m.get('close_exposure'))}."
    )
    lines.append("")
    lines.append("## Main results")
    lines.append("")
    lines.append("| Strategy | Trades | Wins | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Avg hold (bars) | Exposure |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    lines.append(_metrics_row("Strategy (costs on)", m))
    bench_row = [
        "Buy-and-hold benchmark",
        "1",
        "—",
        "—",
        "—",
        "—",
        "—",
        _pct(bench.get("total_return")),
        _pct(bench.get("max_drawdown")),
        _num(bench.get("bars"), 0),
        "100.0%",
    ]
    lines.append("| " + " | ".join(bench_row) + " |")
    lines.append("")
    lines.append(
        f"Benchmark detail: bought at {_num(bench.get('entry'), 2)} on {_bar_cell(bench.get('entry_ts'))}, "
        f"marked at {_num(bench.get('exit'), 2)} on {_bar_cell(bench.get('exit_ts'))}, fees {_num(bench.get('fees'), 4)} "
        f"on 1x initial equity; annualised {_pct(bench.get('annualized_return'))}."
    )
    lines.append(
        f"R-multiple note: median R {_num(m.get('median_R'))}, median win R {_num(m.get('median_win_R'))}, "
        f"median loss R {_num(m.get('median_loss_R'))}; average win/loss in account % "
        f"{_num(m.get('avg_win_account_pct'), 2)}% / {_num(m.get('avg_loss_account_pct'), 2)}%."
    )
    lines.append(
        "Expectancy in R can be dominated by very small stop distances (a tiny stop makes one trade's R huge), "
        "so read it together with median R and account-percentage win/loss numbers; all returns above are net of fees and slippage."
    )
    lines.append("")
    lines.append("## Walk-forward (70/30 time split)")
    lines.append("")
    lines.append(f"Split time: {wf.get('split_time')} (70% in-sample / 30% out-of-sample by elapsed window time).")
    lines.append("")
    lines.append("| Segment | Start | End | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |")
    lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, key in (("In-sample (70%)", "in_sample"), ("Out-of-sample (30%)", "out_of_sample")):
        seg = wf[key]
        sm = seg["metrics"]
        cells = [
            label,
            _bar_cell(seg["start"]),
            _bar_cell(seg["end"]),
            str(sm.get("trades")),
            _pct(sm.get("win_rate")),
            _pf(sm.get("profit_factor")),
            _num(sm.get("expectancy_R")),
            _num(sm.get("median_R")),
            _pct(sm.get("total_return")),
            _pct(sm.get("max_drawdown")),
            _pct(seg["benchmark"].get("total_return")),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("## Year by year")
    lines.append("")
    lines.append("Each year is simulated independently with fresh initial equity; an open position is closed at the year's last bar close. Benchmark is buy-and-hold over the same calendar-year bars.")
    lines.append("")
    lines.append("| Year | Bars | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in yearly:
        ym = row["metrics"]
        cells = [
            str(row["year"]),
            str(row.get("bars", ym.get("bars", "—"))),
            str(ym.get("trades")),
            _pct(ym.get("win_rate")),
            _pf(ym.get("profit_factor")),
            _num(ym.get("expectancy_R")),
            _num(ym.get("median_R")),
            _pct(ym.get("total_return")),
            _pct(ym.get("max_drawdown")),
            _pct(row["benchmark"].get("total_return")),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.append(f"## Random-entry control ({rc.get('runs')} runs)")
    lines.append("")
    lines.append(f"Method: {rc.get('method')} Seed: {rc.get('seed')}. Positive random runs: {rc.get('positive_runs')}/{rc.get('runs')}.")
    lines.append("Percentile = share of random runs at or below the actual result (higher means the actual entry timing beat more random runs).")
    lines.append("")
    lines.append("| Metric | Actual | Random mean | Random median | Random p05 | Random p95 | Percentile |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, key, formatter in (
        ("Total return", "total_return", _pct),
        ("Win rate", "win_rate", _pct),
        ("Profit factor", "profit_factor", _pf),
        ("Expectancy (R)", "expectancy_R", _num),
        ("Max drawdown", "max_drawdown", _pct),
    ):
        s = rc.get(key, {})
        pct = None if s.get("percentile") is None else 100.0 * s["percentile"]
        cells = [
            label,
            formatter(s.get("actual")),
            formatter(s.get("mean")),
            formatter(s.get("median")),
            formatter(s.get("p05")),
            formatter(s.get("p95")),
            "—" if pct is None else f"{pct:.1f}%",
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.append(f"## Trades ({len(trades)})")
    lines.append("")
    lines.append("All fills include the spec's fees and adverse slippage; R is net PnL divided by initial stop risk in dollars (notional capped at 1x equity).")
    lines.append("")
    lines.append("| # | Entry (UTC) | Exit (UTC) | Side | Entry | Stop | Exit | Exit reason | PnL % | R | Hold (bars) |")
    lines.append("| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |")
    for num, t in enumerate(trades, start=1):
        cells = [
            str(num),
            _bar_cell(t.get("entry_ts")),
            _bar_cell(t.get("exit_ts")),
            str(t.get("side")),
            _price(t.get("entry")),
            _price(t.get("stop")),
            _price(t.get("exit")),
            str(t.get("exit_reason")),
            _num(t.get("pnl_pct"), 3),
            _num(t.get("r_multiple"), 2),
            str(t.get("bars_held")),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("## Reproduce")
    lines.append("")
    lines.append("```sh")
    lines.append(f"uv run python scripts/backtest/run.py --spec specs/{claim_id}.yaml")
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


SUMMARY_COLUMNS = [
    "claim_id",
    "channel",
    "asset",
    "timeframe",
    "rule_source",
    "direction_source",
    "signal_count",
    "signals_rejected",
    "trades",
    "win_rate",
    "profit_factor",
    "total_return",
    "max_drawdown",
    "random_control_percentile",
    "in_sample_return",
    "out_of_sample_return",
    "status",
    "interpretation",
]


def _summary_sort_key(row: dict[str, Any]) -> tuple[int, float, str]:
    pct = row.get("random_control_percentile")
    claim_id = str(row.get("claim_id") or "")
    if row.get("status") == "done" and pct is not None:
        return (0, -float(pct), claim_id)
    if row.get("status") == "done":
        return (1, 0.0, claim_id)
    if row.get("status") == "no_signal":
        return (2, 0.0, claim_id)
    if row.get("status") == "not_run":
        return (3, 0.0, claim_id)
    return (4, 0.0, claim_id)


def render_summary_markdown(summary: dict[str, Any]) -> str:
    """Render the combined summary table (required columns + blocked reasons)."""
    lines = [
        "# Backtest summary",
        "",
        f"Generated: {summary.get('generated_at')}. Sorted by random-control percentile (high to low); blocked and unrun specs are last.",
        f"Total specs: {summary.get('count', 0)}; done: {summary.get('done_count', 0)}; no signal: {summary.get('no_signal_count', 0)}; blocked: {summary.get('blocked_count', 0)}; not run: {summary.get('not_run_count', 0)}.",
        "",
        "| claim_id | channel | asset | timeframe | rule_source | direction_source | signal_count | signals_rejected | trades | win rate | profit factor | total return | max drawdown | random-control percentile | in-sample return | out-of-sample return | status | interpretation |",
        "| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for row in summary.get("specs", []):
        pct = row.get("random_control_percentile")
        pct_text = "—" if pct is None else f"{100.0 * float(pct):.1f}%"
        cells = [
            str(row.get("claim_id") or "—"),
            str(row.get("channel") or "—"),
            str(row.get("asset") or "—"),
            str(row.get("timeframe") or "—"),
            str(row.get("rule_source") or "—"),
            str(row.get("direction_source") or "—"),
            "—" if row.get("signal_count") is None else str(row.get("signal_count")),
            "—" if row.get("signals_rejected") is None else str(row.get("signals_rejected")),
            "—" if row.get("trades") is None else str(row.get("trades")),
            _pct(row.get("win_rate")),
            "—" if row.get("trades") is None else _pf(row.get("profit_factor")),
            _pct(row.get("total_return")),
            _pct(row.get("max_drawdown")),
            pct_text,
            _pct(row.get("in_sample_return")),
            _pct(row.get("out_of_sample_return")),
            str(row.get("status") or "—"),
            str(row.get("interpretation") or "literal"),
        ]
        lines.append("| " + " | ".join(cells) + " |")
    blocked_rows = [r for r in summary.get("specs", []) if r.get("status") == "blocked"]
    if blocked_rows:
        lines.extend(["", "## Blocked specs (not tested)", ""])
        for row in blocked_rows:
            blocker = f" [{row.get('blocker')}]" if row.get("blocker") else ""
            lines.append(f"- `{row.get('claim_id')}`{blocker}: {row.get('blocked_reason') or '—'}")
            needed = row.get("needed_data")
            if needed:
                if isinstance(needed, list):
                    for item in needed:
                        lines.append(f"  - needed: {item}")
                else:
                    lines.append(f"  - needed: {needed}")
    lines.extend(["", "No result is investment advice. See `docs/backtest-methods.md` for limits and multiple-testing caveats.", ""])
    return "\n".join(lines)


def update_summary(root: str | Path) -> dict[str, Any]:
    """Build data/backtest/summary.json + summary.md from all specs and result JSONs."""
    root = Path(root)
    specs_dir = root / "specs"
    out_dir = root / "data" / "backtest"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    spec_paths = sorted(specs_dir.glob("*.yaml")) if specs_dir.exists() else []
    for spec_path in spec_paths:
        try:
            raw = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        claim_id = raw.get("claim_id")
        if not isinstance(claim_id, str):
            continue
        rel_spec = str(spec_path.relative_to(root))
        spec_status = raw.get("status", "ready")
        row: dict[str, Any] = {"claim_id": claim_id}
        row.update({col: None for col in SUMMARY_COLUMNS if col not in row})
        row.update(
            {
                "channel": raw.get("channel"),
                "asset": raw.get("asset"),
                "timeframe": raw.get("timeframe"),
                "rule_source": raw.get("rule_source"),
                "interpretation": raw.get("interpretation") or "literal",
                "defaults": raw.get("defaults") or {},
                "direction_source": raw.get("direction_source") or ("quoted" if raw.get("side") else None),
                "signal_count": raw.get("signal_count"),
                "signals_rejected": raw.get("signals_rejected"),
                "blocker": raw.get("blocker") if spec_status == "blocked" else None,
                "needed_data": raw.get("needed_data") if spec_status == "blocked" else None,
                "status": spec_status,
                "title": raw.get("title"),
                "spec_path": rel_spec,
                "venue": raw.get("venue"),
                "side": raw.get("side"),
                "blocked_reason": raw.get("blocked_reason") if spec_status == "blocked" else None,
            }
        )
        result_path = out_dir / f"{claim_id}.json"
        if spec_status == "blocked":
            row["status"] = "blocked"
        elif result_path.exists():
            res = json.loads(result_path.read_text(encoding="utf-8"))
            m = res.get("metrics", {})
            bench = res.get("benchmark", {})
            rc = res.get("random_control", {}).get("total_return", {})
            wf = res.get("walk_forward", {})
            is_m = wf.get("in_sample", {}).get("metrics", {})
            oos_m = wf.get("out_of_sample", {}).get("metrics", {})
            signal_count = m.get("signals_total")
            if signal_count is None:
                signal_count = raw.get("signal_count")
            rejected = sum(
                int(m.get(k) or 0)
                for k in ("skipped_invalid_stop", "skipped_invalid_target", "skipped_stop_too_wide")
            )
            row.update(
                {
                    "status": "no_signal" if spec_status == "no_signal" else "done",
                    "spec_status": spec_status,
                    "signal_count": signal_count,
                    "signals_rejected": rejected,
                    "trades": m.get("trades"),
                    "win_rate": m.get("win_rate"),
                    "profit_factor": m.get("profit_factor"),
                    "total_return": m.get("total_return"),
                    "max_drawdown": m.get("max_drawdown"),
                    "random_control_percentile": rc.get("percentile"),
                    "in_sample_return": is_m.get("total_return"),
                    "out_of_sample_return": oos_m.get("total_return"),
                    "wins": m.get("wins"),
                    "expectancy_R": m.get("expectancy_R"),
                    "avg_hold_bars": m.get("avg_hold_bars"),
                    "exposure": m.get("exposure"),
                    "benchmark_return": bench.get("total_return"),
                    "benchmark_max_drawdown": bench.get("max_drawdown"),
                    "random_control_runs": res.get("random_control", {}).get("runs"),
                    "random_control_total_return_median": rc.get("median"),
                    "walk_forward_is_trades": is_m.get("trades"),
                    "walk_forward_oos_trades": oos_m.get("trades"),
                    "result_json": str(result_path.relative_to(root)),
                    "result_md": f"docs/strategies/{claim_id}.md",
                    "generated_at": res.get("meta", {}).get("generated_at"),
                }
            )
        elif spec_status == "no_signal":
            row["status"] = "no_signal"
            row["spec_status"] = "no_signal"
            row["signal_count"] = raw.get("signal_count", 0)
            row["signals_rejected"] = raw.get("signals_rejected", 0)
            row["blocked_reason"] = None
        else:
            row["status"] = "not_run"
            row["blocked_reason"] = None
        rows.append(row)
    rows.sort(key=_summary_sort_key)
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "columns": SUMMARY_COLUMNS,
        "sorted_by": "random_control_percentile descending; done rows without a percentile, not_run rows and blocked rows last",
        "count": len(rows),
        "done_count": sum(1 for r in rows if r["status"] == "done"),
        "no_signal_count": sum(1 for r in rows if r["status"] == "no_signal"),
        "blocked_count": sum(1 for r in rows if r["status"] == "blocked"),
        "not_run_count": sum(1 for r in rows if r["status"] == "not_run"),
        "specs": rows,
        "blocked": [
            {
                "claim_id": r["claim_id"],
                "asset": r.get("asset"),
                "timeframe": r.get("timeframe"),
                "spec_path": r["spec_path"],
                "rule_source": r.get("rule_source"),
                "direction_source": r.get("direction_source"),
                "blocker": r.get("blocker"),
                "blocked_reason": r["blocked_reason"],
                "needed_data": r.get("needed_data"),
            }
            for r in rows
            if r["status"] == "blocked"
        ],
    }
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(_to_jsonable(summary), ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    md_path = out_dir / "summary.md"
    md_path.write_text(render_summary_markdown(summary), encoding="utf-8")
    return summary


def build_result(
    spec_path: str | Path,
    root: str | Path = ".",
    random_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    root = Path(root)
    spec_path = Path(spec_path)
    if not spec_path.is_absolute():
        candidate = root / spec_path
        spec_path = candidate if candidate.exists() else Path.cwd() / spec_path
    spec = load_spec(spec_path)
    if spec.get("status") == "blocked":
        raise BlockedSpecError(spec["claim_id"], spec.get("blocked_reason", "missing blocked_reason"))
    claim = load_claim(root, spec["claim_id"])
    df, data_meta = load_market_data(spec, root)
    analysis = run_analysis(df, spec, data_meta, random_runs=random_runs, seed=seed)
    try:
        rel_spec = str(spec_path.resolve().relative_to(root.resolve()))
    except ValueError:
        rel_spec = str(spec_path)
    generated = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta = {
        "claim_id": spec["claim_id"],
        "channel": spec["channel"],
        "title": spec.get("title") or claim.get("title"),
        "direction_source": spec.get("direction_source") or ("quoted" if spec.get("side") else None),
        "source_url": spec.get("source_url") or claim.get("source_url"),
        "published_at": claim.get("published_at"),
        "claim_quote": claim.get("quoted_text"),
        "claim_claimed_numbers": claim.get("claimed_numbers"),
        "spec_path": rel_spec,
        "generated_at": generated,
        "engine": "general_backtest_engine_phase4",
        "spec": _serializable_spec(spec),
        "data": data_meta,
        "window": {
            "start": analysis["metrics"].get("window_start"),
            "end": analysis["metrics"].get("window_end"),
            "bars": analysis["metrics"].get("bars"),
        },
        "random_runs": int(random_runs),
        "random_seed": int(seed),
        "notes": spec.get("notes", []),
    }
    result = {
        "claim_id": spec["claim_id"],
        "meta": meta,
        "metrics": analysis["metrics"],
        "benchmark": analysis["benchmark"],
        "random_control": analysis["random_control"],
        "walk_forward": analysis["walk_forward"],
        "yearly": analysis["yearly"],
        "trades": analysis["trades"],
    }
    if "sequential_legs" in analysis:
        result["sequential_legs"] = analysis["sequential_legs"]
    return _to_jsonable(result)


def write_result(result: dict[str, Any], root: str | Path = ".") -> tuple[Path, Path]:
    root = Path(root)
    claim_id = result["meta"]["claim_id"]
    json_path = root / "data" / "backtest" / f"{claim_id}.json"
    md_path = root / "docs" / "strategies" / f"{claim_id}.md"
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(_to_jsonable(result), ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_markdown(result), encoding="utf-8")
    return json_path, md_path


def run_and_write(
    spec_path: str | Path,
    root: str | Path = ".",
    random_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    result = build_result(spec_path, root=root, random_runs=random_runs, seed=seed)
    write_result(result, root=root)
    update_summary(root)
    return result
