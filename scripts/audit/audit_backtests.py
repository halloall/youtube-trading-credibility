"""Recompute ten completed backtest specs and compare with published outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    from . import replay
except ImportError:  # direct script execution
    import replay  # type: ignore

ROOT = replay.ROOT
SELECTED_IDS = [
    "b7a254a0e673c208",  # The Algorithmic Advantage, SPY 5m, FOMC + time exit
    "d0fecb79ec7e47f5",  # Quantified Strategies, QQQ 1d, third-Friday short
    "930afb32a1e0d7f1",  # Quantified Strategies, GLD 1d, always + same-bar close
    "3ace55e26575b86a",  # PyQuant News, AAPL 1d, 50/200 SMA cross
    "7be39b3ee9ba48ff",  # PyQuant News, BTC-USD 1h, 50/200 SMA cross
    "9d140ae408cb2c8f",  # Algomatic Trading Database, QQQ 1d, 10-day momentum cross
    "ce2bc9c136c8978f",  # The Rumers, IWM 1h, 20-bar breakout + 2R ladder
    "16de0bd7621a1d1e",  # 投机实验室, BTC-USD 4h, long 20-bar breakout + 2R ladder
    "90d132fdb617a4eb",  # 罗尼交易指南, BTC-USD 4h, short 20-bar breakout + 2R ladder
    "4848ec3bd05ff6d4",  # 投机实验室, XRP 1d, outside-bar reversal + ATR stop + FPO
]
TOL = 1e-8


def _extract_metrics(result: dict[str, Any], level: str) -> dict[str, Any]:
    scenario = (result.get("cost_scenarios") or {}).get(level) or {}
    metrics = scenario.get("metrics") or {}
    if level == "5":
        # Top-level metrics are the headline (5 bp) copy; check them too.
        top = result.get("metrics") or {}
        if top and metrics and any(top.get(k) != metrics.get(k) for k in ("trades", "win_rate", "profit_factor", "total_return")):
            # Keep the headline metrics as the primary 5 bp source if they differ.
            return top
    return metrics


def _extract_values(metrics: dict[str, Any]) -> dict[str, Any]:
    return {
        "trades": metrics.get("trades"),
        "win_rate": metrics.get("win_rate"),
        "profit_factor": metrics.get("profit_factor"),
        "total_return": metrics.get("total_return"),
        "final_equity": metrics.get("final_equity"),
    }


def _diff_values(audit: dict[str, Any], published: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key in ("trades", "win_rate", "profit_factor", "total_return", "final_equity"):
        a, p = audit.get(key), published.get(key)
        if a is None or p is None:
            out[key] = None if a == p else f"{a!r} vs {p!r}"
        else:
            out[key] = float(a) - float(p)
    return out


def compare_trades(
    audit_trades: list[dict[str, Any]], published_trades: list[dict[str, Any]]
) -> dict[str, Any]:
    """Compare headline trade rows field by field."""
    fields = (
        "side",
        "signal_bar",
        "entry_bar",
        "exit_bar",
        "entry_ref",
        "entry",
        "stop",
        "exit_raw",
        "exit",
        "exit_reason",
        "size",
        "notional_entry",
        "fees",
        "pnl",
        "signal_ts",
        "entry_ts",
        "exit_ts",
        "risk_dollars",
    )
    matched_rows = 0
    max_abs_diff = 0.0
    first_mismatch = None
    for idx in range(min(len(audit_trades), len(published_trades))):
        a = audit_trades[idx]
        p = published_trades[idx]
        row_ok = True
        for field in fields:
            av = a.get(field)
            pv = p.get(field)
            if isinstance(av, (int, float)) and isinstance(pv, (int, float)) and not isinstance(av, bool) and not isinstance(pv, bool):
                d = abs(float(av) - float(pv))
                max_abs_diff = max(max_abs_diff, d)
                if d > TOL:
                    row_ok = False
            elif av != pv:
                row_ok = False
            if not row_ok and first_mismatch is None:
                first_mismatch = {"index": idx, "field": field, "audit": av, "published": pv}
                break
        if row_ok:
            matched_rows += 1
    return {
        "audit_trades": len(audit_trades),
        "published_trades": len(published_trades),
        "matched_rows": matched_rows,
        "all_rows_match": matched_rows == len(audit_trades) == len(published_trades),
        "max_abs_field_difference": max_abs_diff,
        "first_mismatch": first_mismatch,
    }


def _score_formula(row: dict[str, Any], suffix: str = "") -> float | None:
    def clip(value: float) -> float:
        return max(0.0, min(1.0, value))

    pf = row.get("profit_factor" + suffix)
    ret = row.get("total_return" + suffix)
    dd = row.get("max_drawdown" + suffix)
    pct = row.get("adjusted_percentile" + suffix)
    oos = row.get("out_of_sample_return" + suffix)
    if all(value is None for value in (pf, ret, dd, pct, oos)):
        return None
    pf_c = 100.0 * clip(float(pf) / 2.0) if pf is not None else 0.0
    ret_c = 100.0 * clip((float(ret) + 0.5) / 1.0) if ret is not None else 0.0
    dd_c = 100.0 * clip(1.0 - float(dd) / 0.5) if dd is not None else 0.0
    pct_c = 100.0 * clip(float(pct)) if pct is not None else 0.0
    oos_c = 100.0 * clip((float(oos) + 0.5) / 1.0) if oos is not None else 0.0
    return 0.25 * pf_c + 0.20 * ret_c + 0.15 * dd_c + 0.25 * pct_c + 0.15 * oos_c


def run_backtest_audit(root: Path = ROOT, selected_ids: list[str] | None = None) -> dict[str, Any]:
    ids = selected_ids or SELECTED_IDS
    summary_doc = json.loads((root / "data" / "backtest" / "summary.json").read_text(encoding="utf-8"))
    summary_rows = {row.get("claim_id"): row for row in summary_doc.get("specs", [])}
    scorecard_doc = json.loads((root / "data" / "scorecards" / "index.json").read_text(encoding="utf-8"))
    scorecard_rows: dict[str, dict[str, Any]] = {}
    scorecard_channels: dict[str, dict[str, Any]] = {}
    for channel in scorecard_doc.get("channels", []):
        for row in channel.get("claims", []):
            scorecard_rows[row.get("claim_id")] = row
            scorecard_channels[row.get("claim_id")] = channel

    specs: list[dict[str, Any]] = []
    published_value_count = 0
    matched_value_count = 0
    max_metric_diff = 0.0
    trade_rows_total = 0
    trade_rows_matched = 0
    summary_mismatches = 0
    scorecard_mismatches = 0
    missing_scorecard = []

    for claim_id in ids:
        spec = replay.load_spec(claim_id, root)
        bars = replay.load_bars(spec, root)
        start_idx, end_idx = replay.window_indices(bars, spec)
        prepared = replay.prepare_signals(bars, spec, root)
        result5 = replay.simulate(bars, spec, prepared, 5.0, start_idx, end_idx)
        result2 = replay.simulate(bars, spec, prepared, 2.0, start_idx, end_idx)

        result_path = root / "data" / "backtest" / f"{claim_id}.json"
        published_doc = json.loads(result_path.read_text(encoding="utf-8"))
        pub5 = _extract_metrics(published_doc, "5")
        pub2 = _extract_metrics(published_doc, "2")
        scenario5 = (published_doc.get("cost_scenarios") or {}).get("5", {}).get("metrics") or {}
        scenario2 = (published_doc.get("cost_scenarios") or {}).get("2", {}).get("metrics") or {}
        top_metrics = published_doc.get("metrics") or {}
        headline_consistency = {
            k: (top_metrics.get(k) == scenario5.get(k))
            for k in ("trades", "win_rate", "profit_factor", "total_return")
        }

        levels: dict[str, Any] = {}
        for level, pub, audit_res in (("5", pub5, result5), ("2", pub2, result2)):
            pub_vals = _extract_values(pub)
            audit_vals = _extract_values(audit_res["metrics"])
            diffs = _diff_values(audit_vals, pub_vals)
            for key in ("trades", "win_rate", "profit_factor", "total_return"):
                published_value_count += 1
                diff = diffs.get(key)
                if isinstance(diff, (int, float)) and abs(diff) <= TOL:
                    matched_value_count += 1
                if isinstance(diff, (int, float)):
                    max_metric_diff = max(max_metric_diff, abs(diff))
            levels[level] = {
                "published": pub_vals,
                "audit": audit_vals,
                "difference": diffs,
                "published_costs": {
                    "cost_bps_side": (published_doc.get("cost_scenarios") or {}).get(level, {}).get("cost_bps_side"),
                    "slippage_ticks": (published_doc.get("cost_scenarios") or {}).get(level, {}).get("slippage_ticks"),
                    "tick_size": (published_doc.get("cost_scenarios") or {}).get(level, {}).get("tick_size"),
                },
                "skipped": {
                    k: v for k, v in audit_res["metrics"].items() if k.startswith("skipped_")
                },
            }

        trade_cmp = compare_trades(result5["trades"], published_doc.get("trades") or [])
        trade_rows_total += trade_cmp["audit_trades"]
        trade_rows_matched += trade_cmp["matched_rows"]

        summary_row = summary_rows.get(claim_id) or {}
        summary_checks = {
            "exists": bool(summary_row),
            "trades": summary_row.get("trades") == result5["metrics"]["trades"],
            "win_rate": summary_row.get("win_rate") == result5["metrics"]["win_rate"],
            "profit_factor": summary_row.get("profit_factor") == result5["metrics"]["profit_factor"],
            "total_return": summary_row.get("total_return") == result5["metrics"]["total_return"],
            "low_cost_trades": summary_row.get("low_cost_trades") == result2["metrics"]["trades"],
            "low_cost_profit_factor": summary_row.get("low_cost_profit_factor") == result2["metrics"]["profit_factor"],
            "low_cost_total_return": summary_row.get("low_cost_total_return") == result2["metrics"]["total_return"],
        }
        summary_mismatches += sum(1 for v in summary_checks.values() if not v)

        sc_row = scorecard_rows.get(claim_id)
        if sc_row is None:
            missing_scorecard.append(claim_id)
            sc_comp: dict[str, Any] = {"exists": False}
        else:
            sc_comp = {
                "exists": True,
                "channel": (scorecard_channels.get(claim_id) or {}).get("name"),
                "counted": sc_row.get("counted"),
                "excluded_reason": sc_row.get("excluded_reason"),
                "duplicate_of": sc_row.get("duplicate_of"),
                "trades": sc_row.get("trades"),
                "profit_factor": sc_row.get("profit_factor"),
                "total_return": sc_row.get("total_return"),
                "profit_factor_2bp": sc_row.get("profit_factor_2bp"),
                "total_return_2bp": sc_row.get("total_return_2bp"),
                "winning": sc_row.get("winning"),
                "winning_2bp": sc_row.get("winning_2bp"),
                "score": sc_row.get("score"),
                "score_2bp": sc_row.get("score_2bp"),
                "score_recomputed": round(v, 2) if (v := _score_formula(sc_row, "")) is not None else None,
                "score_2bp_recomputed": round(v, 2) if (v := _score_formula(sc_row, "_2bp")) is not None else None,
            }
            checks = {
                "trades": sc_row.get("trades") == result5["metrics"]["trades"],
                "profit_factor": sc_row.get("profit_factor") == result5["metrics"]["profit_factor"],
                "total_return": sc_row.get("total_return") == result5["metrics"]["total_return"],
                "profit_factor_2bp": sc_row.get("profit_factor_2bp") == result2["metrics"]["profit_factor"],
                "total_return_2bp": sc_row.get("total_return_2bp") == result2["metrics"]["total_return"],
                "winning": bool(sc_row.get("winning")) == bool(result5["metrics"]["total_return"] > 0),
                "winning_2bp": bool(sc_row.get("winning_2bp")) == bool(result2["metrics"]["total_return"] > 0),
                "score": abs((sc_comp["score_recomputed"] or 0.0) - float(sc_row.get("score") or 0.0)) <= 0.011,
                "score_2bp": abs((sc_comp["score_2bp_recomputed"] or 0.0) - float(sc_row.get("score_2bp") or 0.0)) <= 0.011,
            }
            sc_comp["checks"] = checks
            if not all(checks.values()):
                scorecard_mismatches += 1

        specs.append(
            {
                "claim_id": claim_id,
                "channel": spec.get("channel"),
                "title": spec.get("title"),
                "asset": spec.get("asset"),
                "venue": spec.get("venue"),
                "timeframe": spec.get("timeframe"),
                "side": spec.get("side"),
                "entry_timing": spec.get("entry_timing"),
                "entry_blocks": [b.get("block") for b in spec.get("entry") or []],
                "exit_blocks": [b.get("block") for b in spec.get("exit") or []],
                "stop_block": (spec.get("stop") or {}).get("block"),
                "target_block": (spec.get("target") or {}).get("block"),
                "window": {
                    "bars": end_idx - start_idx,
                    "start_idx": start_idx,
                    "end_idx": end_idx,
                    "first_bar": bars.index[start_idx].isoformat(),
                    "last_bar": bars.index[end_idx - 1].isoformat(),
                },
                "bars_loaded": len(bars),
                "published_window": published_doc.get("meta", {}).get("window"),
                "published_data": published_doc.get("meta", {}).get("data"),
                "headline_consistency": headline_consistency,
                "levels": levels,
                "trade_comparison": trade_cmp,
                "summary_checks": summary_checks,
                "scorecard": sc_comp,
            }
        )

    return {
        "method": {
            "spec_count": len(ids),
            "cost_levels_bps_side": [5.0, 2.0],
            "tolerance": TOL,
            "selected_ids": ids,
            "description": (
                "Independent reimplementation reads YAML specs and Parquet bars, reruns signals, "
                "fixed-risk sizing, stop-first intrabar rules, fees, slippage, and both cost levels."
            ),
        },
        "totals": {
            "specs_checked": len(specs),
            "published_metric_values_checked": published_value_count,
            "published_metric_values_matched": matched_value_count,
            "max_abs_metric_difference": max_metric_diff,
            "headline_trade_rows_total": trade_rows_total,
            "headline_trade_rows_matched": trade_rows_matched,
            "summary_mismatches": summary_mismatches,
            "scorecard_mismatches": scorecard_mismatches,
            "missing_scorecard": missing_scorecard,
        },
        "specs": specs,
    }


def main() -> int:
    result = run_backtest_audit()
    print(json.dumps(result["totals"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
