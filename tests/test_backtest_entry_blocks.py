"""Focused tests for fair-value-gap, IBS range-band, OPEX and month-flow blocks."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest.engine import run_analysis
from backtest.spec import SpecError, validate_spec


def _spec(**overrides):
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic entry block test",
        "status": "ready",
        "asset": "SPY",
        "venue": "yahoo",
        "timeframe": "1d",
        "rule_source": "mixed",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "close_of_bar",
        "entry": [{"block": "always", "basis": "synthetic entry"}],
        "exit": [],
        "stop": {"block": "signal_bar_extreme", "basis": "synthetic stop"},
        "target": {"block": "none", "basis": "synthetic no target"},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 1000.0,
            "leverage_mode": "no_leverage",
            "max_leverage": 1.0,
        },
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
        "notes": [],
    }
    spec.update(overrides)
    return spec


def _frame(idx, rows):
    opens, highs, lows, closes = zip(*rows)
    return pd.DataFrame(
        {
            "open": np.asarray(opens, dtype=float),
            "high": np.asarray(highs, dtype=float),
            "low": np.asarray(lows, dtype=float),
            "close": np.asarray(closes, dtype=float),
            "volume": np.full(len(rows), 100.0),
        },
        index=idx,
    )


def _daily_bars(index):
    c = np.linspace(100.0, 105.0, len(index))
    return pd.DataFrame(
        {"open": c - 0.2, "high": c + 1.0, "low": c - 1.0, "close": c, "volume": 100.0},
        index=index,
    )


def test_fvg_bullish_touch_next_open_entry_and_sixth_bar_exit():
    idx = pd.date_range("2024-01-08 14:30", periods=12, freq="5min", tz="UTC")
    rows = [
        (9.6, 10.0, 9.0, 9.8),      # 0
        (10.7, 12.0, 10.5, 11.0),   # 1
        (11.5, 13.0, 10.2, 12.5),   # 2 bullish gap: midpoint 10.1
        (11.8, 12.8, 10.6, 12.2),   # 3 no touch
        (11.0, 11.5, 10.0, 10.9),   # 4 touch -> signal
        (10.9, 11.4, 10.8, 11.3),   # 5 entry next open
        (11.3, 12.0, 11.1, 11.8),   # 6
        (11.8, 12.4, 11.5, 12.1),   # 7
        (12.1, 12.7, 11.9, 12.5),   # 8
        (12.5, 13.0, 12.2, 12.8),   # 9
        (12.8, 13.2, 12.5, 13.0),   # 10 exit
        (13.0, 13.4, 12.8, 13.2),   # 11
    ]
    df = _frame(idx, rows)
    spec = _spec(
        venue="nasdaq_intraday",
        timeframe="5m",
        side="both",
        entry_timing="next_open",
        entry=[{"block": "fair_value_gap", "wait_bars": 12, "basis": "synthetic fvg"}],
        exit=[{"block": "time_exit", "bars": 5, "basis": "synthetic time exit"}],
    )
    res = run_analysis(df, spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] == 1
    trade = res["trades"][0]
    assert trade["side"] == "long"
    assert pd.Timestamp(trade["signal_ts"]) == idx[4]
    assert pd.Timestamp(trade["entry_ts"]) == idx[5]
    assert pd.Timestamp(trade["exit_ts"]) == idx[10]
    assert trade["bars_held"] == 6
    assert trade["exit_reason"] == "time_exit"


def test_fvg_bearish_gap_goes_short_and_expiry_cancels():
    idx = pd.date_range("2024-01-08 14:30", periods=20, freq="5min", tz="UTC")
    rows = [
        (10.6, 11.0, 10.4, 10.5),    # 0
        (9.4, 9.8, 9.0, 9.2),        # 1
        (8.8, 8.9, 8.1, 8.2),        # 2 bearish gap: midpoint 9.65
        (9.2, 9.7, 9.0, 9.5),        # 3 high 9.7 >= 9.65 -> touch signal
    ]
    for _ in range(16):
        rows.append((9.3, 9.4, 9.0, 9.1))
    df = _frame(idx, rows)
    spec_bar = _spec(
        venue="nasdaq_intraday",
        timeframe="5m",
        side="both",
        entry_timing="next_open",
        entry=[{"block": "fair_value_gap", "wait_bars": 12, "basis": "synthetic fvg"}],
        exit=[{"block": "time_exit", "bars": 5, "basis": "synthetic time exit"}],
    )
    res = run_analysis(df, spec_bar, random_runs=3, seed=1)
    assert res["metrics"]["trades"] >= 1
    assert res["trades"][0]["side"] == "short"

    # A gap that never trades back to its midpoint within 12 bars stays flat.
    rows_none = [
        (9.6, 10.0, 9.0, 9.8),
        (10.7, 12.0, 10.5, 11.0),
        (11.5, 13.0, 10.2, 12.5),
    ]
    for _ in range(17):
        rows_none.append((12.2, 12.5, 10.4, 12.3))
    df_none = _frame(idx, rows_none)
    res_none = run_analysis(df_none, spec_bar, random_runs=3, seed=1)
    assert res_none["metrics"]["trades"] == 0


def test_range_band_ibs_enters_close_and_exits_above_previous_high():
    idx = pd.date_range("2024-01-01", periods=32, freq="B", tz="UTC")
    rows = [(99.5, 100.0, 98.0, 99.0)] * 32
    rows[28] = (96.0, 99.0, 90.0, 90.5)   # close below band, IBS 0.056
    rows[29] = (91.0, 92.0, 90.5, 91.5)   # close 91.5 < prior high 99
    rows[30] = (92.0, 93.0, 91.5, 92.5)   # close > prior high 92 -> exit
    rows[31] = (92.5, 94.0, 92.0, 93.5)
    df = _frame(idx, rows)
    spec = _spec(
        side="long",
        entry_timing="close_of_bar",
        entry=[
            {
                "block": "range_band_ibs",
                "high_lookback": 10,
                "range_lookback": 25,
                "range_mult": 2.5,
                "ibs_max": 0.3,
                "basis": "synthetic band",
            }
        ],
        exit=[{"block": "prev_high_exit", "lookback": 1, "basis": "synthetic exit"}],
    )
    res = run_analysis(df, spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] == 1
    trade = res["trades"][0]
    assert pd.Timestamp(trade["entry_ts"]) == idx[28]
    assert pd.Timestamp(trade["exit_ts"]) == idx[30]
    assert trade["exit_reason"] == "prev_high_exit"


def test_opex_week_holiday_uses_thursday_expiration_and_monday_open():
    idx = pd.date_range("2019-04-01", "2019-04-26", freq="B", tz="UTC")
    idx = idx[idx != pd.Timestamp("2019-04-19", tz="UTC")]  # Good Friday holiday
    df = _daily_bars(idx)
    spec = _spec(
        entry_timing="next_open",
        entry=[{"block": "opex_week_entry", "basis": "synthetic opex week"}],
        exit=[{"block": "opex_day_exit", "basis": "synthetic opex exit"}],
    )
    res = run_analysis(df, spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] == 1
    trade = res["trades"][0]
    assert pd.Timestamp(trade["entry_ts"]).date() == pd.Timestamp("2019-04-15").date()
    assert pd.Timestamp(trade["exit_ts"]).date() == pd.Timestamp("2019-04-18").date()
    assert trade["exit_reason"] == "opex_day_exit"


def test_opex_day_enters_prior_close_and_exits_expiration_close():
    idx = pd.date_range("2019-04-01", "2019-04-26", freq="B", tz="UTC")
    idx = idx[idx != pd.Timestamp("2019-04-19", tz="UTC")]  # Good Friday holiday
    df = _daily_bars(idx)
    spec = _spec(
        entry_timing="close_of_bar",
        entry=[{"block": "opex_day_entry", "basis": "synthetic opex day"}],
        exit=[{"block": "opex_day_exit", "basis": "synthetic opex exit"}],
    )
    res = run_analysis(df, spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] == 1
    trade = res["trades"][0]
    assert pd.Timestamp(trade["signal_ts"]).date() == pd.Timestamp("2019-04-17").date()
    assert pd.Timestamp(trade["exit_ts"]).date() == pd.Timestamp("2019-04-18").date()
    assert trade["exit_reason"] == "opex_day_exit"


def test_month_flow_side_specific_schedule_trades():
    idx = pd.date_range("2021-01-01", "2021-01-29", freq="B", tz="UTC")
    closes = [100.0, 99.2, 98.4, 97.6, 96.8, 96.0, 96.0, 96.0, 96.0, 96.0, 96.0, 96.0, 96.0, 96.0, 97.0, 97.4, 97.8, 98.2, 98.6, 99.0, 99.4]
    df = _frame(
        idx,
        [(c - 0.05, c + 0.1, c - 0.1, c) for c in closes],
    )
    spec = _spec(
        side="both",
        entry_timing="close_of_bar",
        entry=[
            {
                "block": "month_flow_schedule",
                "long_entry_nth_last": 7,
                "short_entry_nth": 1,
                "long_exit_nth_last": 1,
                "short_hold_bars": 5,
                "basis": "synthetic month flow",
            }
        ],
        exit=[{"block": "month_flow_exit", "basis": "synthetic month flow exit"}],
    )
    res = run_analysis(df, spec, random_runs=3, seed=1)
    trades = res["trades"]
    assert len(trades) == 2
    assert trades[0]["side"] == "short"
    assert pd.Timestamp(trades[0]["entry_ts"]).date() == pd.Timestamp("2021-01-01").date()
    assert pd.Timestamp(trades[0]["exit_ts"]).date() == pd.Timestamp("2021-01-08").date()
    assert trades[0]["exit_reason"] == "month_flow_exit"
    assert trades[1]["side"] == "long"
    assert pd.Timestamp(trades[1]["entry_ts"]).date() == pd.Timestamp("2021-01-21").date()
    assert pd.Timestamp(trades[1]["exit_ts"]).date() == pd.Timestamp("2021-01-29").date()
    assert trades[1]["exit_reason"] == "month_flow_exit"


def test_new_block_validation_rejects_bad_parameters():
    with pytest.raises(SpecError, match="wait_bars"):
        validate_spec(_spec(entry=[{"block": "fair_value_gap", "wait_bars": 0, "basis": "bad"}]))
    with pytest.raises(SpecError, match="range_mult"):
        validate_spec(
            _spec(
                entry=[
                    {
                        "block": "range_band_ibs",
                        "high_lookback": 10,
                        "range_lookback": 25,
                        "range_mult": 0,
                        "ibs_max": 0.3,
                        "basis": "bad",
                    }
                ]
            )
        )
    with pytest.raises(SpecError, match="short_hold_bars"):
        validate_spec(
            _spec(
                entry=[
                    {
                        "block": "month_flow_schedule",
                        "long_entry_nth_last": 7,
                        "short_entry_nth": 1,
                        "long_exit_nth_last": 1,
                        "short_hold_bars": 0,
                        "basis": "bad",
                    }
                ]
            )
        )
    with pytest.raises(SpecError, match="month_flow_schedule"):
        validate_spec(_spec(exit=[{"block": "month_flow_exit", "basis": "bad"}]))
