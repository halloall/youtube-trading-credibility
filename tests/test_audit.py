from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.audit import audit_backtests, audit_forward, replay

ROOT = Path(__file__).resolve().parents[1]


def test_signal_helpers_follow_stored_conventions():
    close = np.array([10.0, 11.0, 12.0, 13.0, 12.0, 11.0, 10.0, 9.0], dtype=float)
    bull = replay.ma_cross(close, 2, 4, "bullish")
    bear = replay.ma_cross(close, 2, 4, "bearish")
    assert bull.dtype == bool and bear.dtype == bool
    # A crossover can only fire on a finite bar after both MAs exist.
    assert not bull[:4].any()
    assert not bear[:4].any()

    # Momentum crosses zero on bar 5 (close 11 minus close 10 > 0? no: 11-11=0),
    # use a monotone synthetic series for a clear positive crossing.
    up = np.array([10.0, 10.0, 10.0, 11.0, 12.0], dtype=float)
    mom = replay.momentum_cross(up, 2, 0.0, "bullish")
    assert mom.tolist() == [False, False, False, True, False]

    # Breakout compares today's close with the prior 3 bars' high, not today's high.
    high = np.array([5.0, 6.0, 7.0, 5.0, 9.0])
    low = np.array([4.0, 5.0, 6.0, 4.0, 8.0])
    close2 = np.array([4.5, 5.5, 6.5, 5.5, 8.5])
    bo = replay.breakout_mask(high, low, close2, 3, "high")
    assert bo.tolist() == [False, False, False, False, True]


def test_calendar_day_before_third_friday():
    idx = pd.date_range("2025-01-01", periods=31, freq="D", tz="UTC")
    block = {"rule": "day_before_nth_weekday", "month": "any", "nth": 3, "weekday": 4}
    mask = replay.calendar_entry_mask(block, idx)
    hit_dates = [idx[i].date().isoformat() for i in np.flatnonzero(mask)]
    # Third Friday of January 2025 is 2025-01-17; signal fires on the prior bar.
    assert hit_dates == ["2025-01-16"]


def test_windows_and_resampling_match_stored_metadata():
    spec = replay.load_spec("3ace55e26575b86a")
    bars = replay.load_bars(spec)
    start_idx, end_idx = replay.window_indices(bars, spec)
    assert bars.index[start_idx].date().isoformat() == "2000-01-03"
    assert end_idx == len(bars)

    btc_spec = replay.load_spec("16de0bd7621a1d1e")
    btc_bars = replay.load_bars(btc_spec)
    published = json.loads((ROOT / "data" / "backtest" / "16de0bd7621a1d1e.json").read_text())
    assert len(btc_bars) == published["meta"]["data"]["bars"]
    assert btc_bars.index[0].isoformat() == published["meta"]["data"]["first_bar"]
    assert btc_bars.index[-1].isoformat() == published["meta"]["data"]["last_bar"]


def test_replay_reproduces_one_claim_at_both_cost_levels():
    claim_id = "d0fecb79ec7e47f5"
    spec = replay.load_spec(claim_id)
    bars = replay.load_bars(spec)
    start_idx, end_idx = replay.window_indices(bars, spec)
    prepared = replay.prepare_signals(bars, spec)
    result = replay.simulate(bars, spec, prepared, 5.0, start_idx, end_idx)
    result2 = replay.simulate(bars, spec, prepared, 2.0, start_idx, end_idx)
    published = json.loads((ROOT / "data" / "backtest" / f"{claim_id}.json").read_text())
    for level, audit in (("5", result), ("2", result2)):
        pub = published["cost_scenarios"][level]["metrics"]
        for key in ("trades", "win_rate", "profit_factor", "total_return"):
            av, pv = audit["metrics"][key], pub.get(key)
            if isinstance(pv, (int, float)):
                assert abs(float(av) - float(pv)) <= 1e-8
            else:
                assert av == pv


def test_backtest_audit_all_selected_match_published_outputs():
    result = audit_backtests.run_backtest_audit(ROOT)
    totals = result["totals"]
    assert totals["specs_checked"] == 10
    assert totals["published_metric_values_checked"] == 80
    assert totals["published_metric_values_matched"] == 80
    assert totals["max_abs_metric_difference"] <= 1e-8
    assert totals["headline_trade_rows_total"] == totals["headline_trade_rows_matched"]
    assert totals["headline_trade_rows_total"] > 0
    assert totals["summary_mismatches"] == 0
    assert totals["scorecard_mismatches"] == 0


def test_forward_sample_is_stratified_and_deterministic():
    calls = json.loads((ROOT / "data" / "forward" / "calls.json").read_text())
    sample = audit_forward.sample_forward_calls(calls)
    assert len(sample) == 20
    assert len({str(c["call_id"]) for c in sample}) == 20
    counts = Counter(str(c["channel"]) for c in sample)
    assert len(counts) >= 10  # at most two calls per channel
    assert all(count in (1, 2) for count in counts.values())
    assert sum(counts.values()) == 20
    assert all((c.get("horizons") or {}).get("1w", {}).get("status") == "scored" for c in sample)
    again = audit_forward.sample_forward_calls(calls)
    assert [str(c["call_id"]) for c in again] == [str(c["call_id"]) for c in sample]


def test_forward_audit_recomputes_price_rows_and_checks_metadata():
    result = audit_forward.run_forward_audit(ROOT)
    totals = result["totals"]
    assert totals["calls_checked"] == 20
    assert totals["date_checks_matched"] == 20
    assert totals["date_checks_mismatched"] == 0
    assert totals["direction_checks_matched"] == 20
    assert totals["asset_checks_matched"] == 20
    assert totals["calls_matched"] + totals["calls_with_mismatch"] == 20
    for call in result["calls"]:
        audit = call["audit"]
        rows = call["price_rows"]
        assert len(rows) == 5
        assert rows[0]["date"] == audit["entry_date"]
        assert rows[-1]["date"] == audit["exit_date"]
        assert abs((audit["exit_price"] / audit["entry_price"] - 1.0) - audit["raw_return"]) < 1e-12
        assert call["direction_ok"] is True
        assert call["asset_file_exists"] is True
        assert call["call_id_ok"] is True
    non_btc = [c for c in result["calls"] if c["asset"] != "BTC-USD"]
    assert non_btc
    assert all(not c["mismatches"] for c in non_btc)
