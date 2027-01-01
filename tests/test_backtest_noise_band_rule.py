"""Tests for the noise-band rule engine features added on 2027-01-01.

Covers the efficiency ratio, full-session noise band, entry clock window,
conditional breakout crossing, tighten-only ATR trailing stop and open-of-bar
time-of-day exit. All synthetic data are causal.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest import engine
from backtest import indicators as ind
from backtest.spec import SpecError, validate_spec

BASIS = "synthetic noise-band rule test basis"


def _spec(
    entry,
    exit_blocks,
    *,
    side: str = "long",
    timeframe: str = "1d",
    venue: str = "yahoo",
    entry_timing: str = "next_open",
    stop=None,
):
    return validate_spec(
        {
            "claim_id": "0123456789abcdef",
            "channel": "synthetic",
            "title": "synthetic noise-band rule test",
            "status": "ready",
            "rule_source": "mixed",
            "asset": "NQ",
            "venue": venue,
            "timeframe": timeframe,
            "data": {"start": "2000-01-01T00:00:00Z", "end": None},
            "side": side,
            "entry_timing": entry_timing,
            "entry": [{**b, "basis": BASIS} for b in entry],
            "exit": [{**b, "basis": BASIS} for b in exit_blocks],
            "stop": {**(stop or {"block": "none"}), "basis": BASIS},
            "target": {"block": "none", "basis": BASIS},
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
    )


def _daily_df(closes, highs=None):
    idx = pd.bdate_range("2024-01-01", periods=len(closes), tz="UTC")
    closes = np.asarray(closes, dtype=float)
    highs = closes + 1.0 if highs is None else np.asarray(highs, dtype=float)
    return pd.DataFrame(
        {
            "open": closes,
            "high": highs,
            "low": closes - 1.0,
            "close": closes,
            "volume": 100.0,
        },
        index=idx,
    )


def _intraday_df(dates, bars_by_day):
    rows = []
    for date, day_bars in zip(dates, bars_by_day):
        day = pd.Timestamp(date, tz="UTC")
        for idx in range(len(day_bars)):
            ts = day + pd.Timedelta(hours=14, minutes=30) + pd.Timedelta(minutes=5 * idx)
            o, h, l, c, v = day_bars[idx]
            rows.append((ts, o, h, l, c, v))
    df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
    return df.set_index(pd.DatetimeIndex(df["timestamp"]))


def _flat_day(close=100.0, high=101.0, low=99.0, volume=100.0, n=78):
    return [(close, high, low, close, volume) for _ in range(n)]


def _bars(closes, open_first=None, high_pad=0.2, low_pad=0.2):
    rows = []
    prev = open_first
    for i, cl in enumerate(closes):
        op = open_first if i == 0 and open_first is not None else (prev if prev is not None else cl)
        hi = max(op, cl) + high_pad
        lo = min(op, cl) - low_pad
        rows.append((op, hi, lo, cl, 100.0))
        prev = cl
    return rows


def test_efficiency_ratio_formula_and_validation():
    er = ind.efficiency_ratio([100, 101, 102, 103, 104], 2)
    assert np.isnan(er[:2]).all()
    assert er[2:] == pytest.approx([1.0, 1.0, 1.0])
    er = ind.efficiency_ratio([100, 102, 101, 103], 2)
    assert er[2] == pytest.approx(1.0 / 3.0)
    assert er[3] == pytest.approx(1.0 / 3.0)

    df = _daily_df([100, 101, 102, 103, 104])
    spec = _spec([{"block": "efficiency_ratio", "period": 2, "op": ">", "value": 0.9}], [])
    ctx = engine.prepare_context(df, spec)
    mask = ctx["entry_signals"]["long"]
    assert not mask[:2].any()
    assert mask[2:].all()

    with pytest.raises(SpecError, match="period"):
        validate_spec(_spec([{"block": "efficiency_ratio", "period": 1, "op": ">", "value": 0.4}], []))
    with pytest.raises(SpecError, match="value"):
        validate_spec(_spec([{"block": "efficiency_ratio", "period": 20, "op": ">", "value": 1.5}], []))


def test_noise_band_uses_prior_full_sessions_and_skips_early_close():
    dates = [d.date().isoformat() for d in pd.bdate_range("2024-01-02", periods=16)]
    days = []
    for i in range(16):
        closes = [100.0] * 78
        if 1 <= i <= 13:
            closes[1] = 100.5
        days.append(_bars(closes, open_first=100.0))
    # Day 15 (the 16th session) breaks above the 0.5% band at 09:35 and below
    # the zero-width band at 09:40.
    days[15] = _bars([100.0 + (0.6 if k == 1 else (-0.4 if k == 2 else 0.0)) for k in range(78)], open_first=100.0)
    df = _intraday_df(dates, days)
    spec = _spec(
        [{"block": "noise_band", "sessions": 14}],
        [],
        side="both",
        timeframe="5m",
        venue="nasdaq_intraday",
    )
    ctx = engine.prepare_context(df, spec)
    base = 15 * 78
    assert ctx["entry_signals"]["long"][base + 1]
    assert ctx["entry_signals"]["short"][base + 2]
    assert not ctx["entry_signals"]["long"][: 14 * 78].any()
    assert int(ctx["entry_signals"]["long"].sum()) == 1
    assert int(ctx["entry_signals"]["short"].sum()) == 1
    # Earlier signals do not depend on later rows.
    short_ctx = engine.prepare_context(df.iloc[: base + 2], spec)
    assert bool(short_ctx["entry_signals"]["long"][base + 1]) is True

    # An XNYS early close (2024-11-29, 42 bars) is not tradable and does not
    # enter the history; the next full session still uses the 14 prior full sessions.
    early_dates = [
        "2024-11-04", "2024-11-05", "2024-11-06", "2024-11-07", "2024-11-08",
        "2024-11-11", "2024-11-12", "2024-11-13", "2024-11-14", "2024-11-15",
        "2024-11-18", "2024-11-19", "2024-11-20", "2024-11-21",
        "2024-11-29", "2024-12-02",
    ]
    early_days = []
    for i in range(16):
        closes = [100.0] * 78
        if 0 <= i <= 13:
            closes[1] = 100.5
        early_days.append(_bars(closes, open_first=100.0))
    early_days[14] = _bars([130.0] * 42, open_first=100.0)
    early_days[15] = _bars([100.0 + (0.6 if k == 1 else 0.0) for k in range(78)], open_first=100.0)
    early_df = _intraday_df(early_dates, early_days)
    early_ctx = engine.prepare_context(early_df, spec)
    ebase = 14 * 78
    assert not early_ctx["entry_signals"]["long"][ebase : ebase + 42].any()
    assert not early_ctx["entry_signals"]["short"][ebase : ebase + 42].any()
    assert early_ctx["entry_signals"]["long"][14 * 78 + 42 + 1]

    with pytest.raises(SpecError, match="HH:MM"):
        validate_spec(_spec([{"block": "noise_band", "open_time_et": "9:30"}], []))
    with pytest.raises(SpecError, match="sessions"):
        validate_spec(_spec([{"block": "noise_band", "sessions": 0}], []))


def test_entry_time_window_uses_entry_bar_clock():
    dates = ["2024-01-02"]
    bars = _flat_day()
    df = _intraday_df(dates, [bars])
    spec = _spec(
        [
            {"block": "always"},
            {"block": "entry_time_window", "start_time_et": "09:40", "end_time_et": "15:00"},
        ],
        [],
        timeframe="5m",
        venue="nasdaq_intraday",
    )
    ctx = engine.prepare_context(df, spec)
    mask = ctx["entry_signals"]["long"]
    assert mask.sum() == 64  # signal bars 09:35 .. 14:50 -> entries 09:40 .. 14:55
    assert not mask[0]  # 09:30 signal would enter 09:35
    assert mask[1]  # 09:35 signal enters 09:40
    assert mask[64]  # 14:50 signal enters 14:55
    assert not mask[65]  # 14:55 signal would enter 15:00 (exclusive)

    with pytest.raises(SpecError, match="start_time_et"):
        validate_spec(
            _spec([{"block": "entry_time_window", "start_time_et": "15:00", "end_time_et": "09:40"}], [])
        )


def test_breakout_require_cross_false_allows_continuation():
    df = _daily_df([100, 104, 108, 112], highs=[101, 104, 105, 112])
    crossing = _spec([{"block": "breakout", "lookback": 2, "level": "high"}], [])
    ctx = engine.prepare_context(df, crossing)
    mask = ctx["entry_signals"]["long"]
    assert mask[2] and not mask[3]

    continuation = _spec(
        [{"block": "breakout", "lookback": 2, "level": "high", "require_cross": False}], []
    )
    ctx = engine.prepare_context(df, continuation)
    assert ctx["entry_signals"]["long"][2] and ctx["entry_signals"]["long"][3]

    with pytest.raises(SpecError, match="require_cross"):
        validate_spec(_spec([{"block": "breakout", "lookback": 2, "require_cross": "yes"}], []))


def test_atr_trail_initial_stop_tightens_only():
    bars = [(100.0, 101.0, 99.0, 100.0, 100.0)] * 14  # ATR14 = 2
    bars += [(100.0, 101.0, 99.0, 100.0, 100.0)]  # bar 14: entry bar
    bars += [(100.0, 112.0, 100.0, 111.0, 100.0)]  # bar 15: stop trails to 102.5
    bars += [(103.0, 112.0, 103.0, 111.5, 100.0)]  # bar 16: ATR rises; stop must stay 102.5
    bars += [(103.0, 103.0, 102.0, 102.5, 100.0)]  # bar 17: hits 102.5
    df = _intraday_df(["2024-01-02"], [bars])
    spec = _spec(
        [{"block": "always"}],
        [],
        timeframe="5m",
        venue="nasdaq_intraday",
        entry_timing="next_open",
        stop={
            "block": "atr_trail",
            "atr_period": 14,
            "initial_atr_mult": 2.0,
            "trail_atr_mult": 3.5,
        },
    )
    out = engine.simulate_context(engine.prepare_context(df, spec), 0, len(df))
    trades = out["trades"]
    assert len(trades) == 1
    trade = trades[0]
    assert trade["entry_bar"] == 14
    assert trade["stop_initial"] == pytest.approx(96.0)
    assert trade["exit_bar"] == 17
    assert trade["exit"] == pytest.approx(102.5)
    assert trade["exit_reason"] == "atr_trail_stop"

    bad = {
        "block": "atr_trail",
        "atr_period": 14,
        "initial_atr_mult": 2.0,
        "trail_atr_mult": 3.5,
    }
    with pytest.raises(SpecError, match="initial_atr_mult"):
        validate_spec(_spec([{"block": "always"}], [], stop={**bad, "initial_atr_mult": 0}))
    with pytest.raises(SpecError, match="trail_atr_mult"):
        validate_spec(_spec([{"block": "always"}], [], stop={**bad, "trail_atr_mult": None}))
    with pytest.raises(SpecError, match="atr_method"):
        validate_spec(_spec([{"block": "always"}], [], stop={**bad, "atr_method": "ema"}))


def test_time_of_day_exit_open_execution_fills_at_bar_open():
    bars = _flat_day()
    bars[77] = (123.0, 125.0, 122.0, 130.0, 100.0)  # 15:55 ET bar
    df = _intraday_df(["2024-01-02"], [bars])
    spec = _spec(
        [{"block": "always"}],
        [{"block": "time_of_day_exit", "time_et": "15:55", "execution": "open"}],
        timeframe="5m",
        venue="nasdaq_intraday",
    )
    out = engine.simulate_context(engine.prepare_context(df, spec), 0, len(df))
    trade = out["trades"][0]
    assert trade["entry_bar"] == 1
    assert trade["exit_bar"] == 77
    assert trade["exit"] == pytest.approx(123.0)
    assert trade["exit_reason"] == "time_of_day_exit"

    with pytest.raises(SpecError, match="execution"):
        validate_spec(
            _spec(
                [{"block": "always"}],
                [{"block": "time_of_day_exit", "time_et": "15:55", "execution": "next_open"}],
                timeframe="5m",
                venue="nasdaq_intraday",
            )
        )
