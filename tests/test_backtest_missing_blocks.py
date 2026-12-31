"""Hand-made tests for the missing engine blocks added on 2026-12-31.

Each block is causal: masks only use bars up to the current close. The tests
also check the validator rejects malformed parameters.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest import engine
from backtest import indicators as ind
from backtest.spec import SpecError, validate_spec

BASIS = "synthetic missing-block test basis"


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
            "title": "synthetic missing-block test",
            "status": "ready",
            "rule_source": "mixed",
            "asset": "SPY",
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
                "leverage_mode": "spot_1x" if venue == "binance_btc" else "no_leverage",
                "max_leverage": 1.0,
            },
            "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
            "notes": [],
        }
    )


def _daily_df(closes):
    idx = pd.bdate_range("2024-01-01", periods=len(closes), tz="UTC")
    closes = np.asarray(closes, dtype=float)
    return pd.DataFrame(
        {
            "open": closes,
            "high": closes + 1.0,
            "low": closes - 1.0,
            "close": closes,
            "volume": 100.0,
        },
        index=idx,
    )


def _intraday_df(dates, bars):
    bars_by_day = [bars] if bars and isinstance(bars[0], tuple) else bars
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
    return [
        (close, high, low, close, volume)
        for _ in range(n)
    ]


def test_consecutive_lower_closes_and_close_above_prev_close_masks():
    closes = [100.0] * 10
    closes[3], closes[4], closes[5] = 102.0, 101.0, 100.0  # Thu, Fri, Mon lower
    closes[6] = 103.0
    df = _daily_df(closes)
    spec = _spec(
        [{"block": "consecutive_lower_closes", "count": 2, "weekday": 0}],
        [],
        entry_timing="close_of_bar",
    )
    ctx = engine.prepare_context(df, spec)
    mask = ctx["entry_signals"]["long"]
    assert mask.tolist() == [False] * 5 + [True] + [False] * 4
    # No look-ahead: the Monday signal is unchanged when later bars are absent.
    short_ctx = engine.prepare_context(df.iloc[:6], spec)
    assert bool(short_ctx["entry_signals"]["long"][5]) is True
    assert short_ctx["entry_signals"]["long"].tolist() == [False] * 5 + [True]

    # Simple higher close is a close-only mask and is true at every up-close.
    up = _daily_df([100.0, 101.0, 100.0, 101.5, 101.0])
    up_spec = _spec([{"block": "close_above_prev_close"}], [])
    up_ctx = engine.prepare_context(up, up_spec)
    assert up_ctx["entry_signals"]["long"].tolist() == [False, True, False, True, False]

    with pytest.raises(SpecError, match="count"):
        validate_spec(_spec([{"block": "consecutive_lower_closes", "count": 0}], []))
    with pytest.raises(SpecError, match="weekday"):
        validate_spec(
            _spec([{"block": "consecutive_lower_closes", "count": 2, "weekday": 7}], [])
        )


def test_choppiness_index_formula_and_threshold_mask():
    n = 15
    close = np.arange(1.0, n + 1.0)
    high = close + 0.1
    low = close - 0.1
    ci = ind.choppiness_index(high, low, close, period=15)
    assert np.isnan(ci[:14]).all()
    assert np.isfinite(ci[14])
    assert 0.0 <= ci[14] <= 50.0
    # A flat, overlapping series has a high choppiness reading.
    flat = np.full(n, 100.0)
    flat_ci = ind.choppiness_index(flat + 1.0, flat - 1.0, flat, period=15)
    assert flat_ci[14] == pytest.approx(100.0)
    assert np.isnan(ind.choppiness_index(flat, flat, flat, period=15)[14])

    df = _daily_df(closes=close)
    df["high"], df["low"] = high, low
    spec = _spec([{"block": "choppiness", "period": 15, "op": "<", "value": 50}], [])
    ctx = engine.prepare_context(df, spec)
    mask = ctx["entry_signals"]["long"]
    assert mask[-1] and not mask[:14].any()

    with pytest.raises(SpecError, match="period"):
        validate_spec(_spec([{"block": "choppiness", "period": 1, "op": "<", "value": 50}], []))
    with pytest.raises(SpecError, match="value"):
        validate_spec(_spec([{"block": "choppiness", "period": 15, "op": "<", "value": 150}], []))


def test_session_vwap_reversion_entry_and_next_open_exit():
    # One regular session 09:30..15:55 ET (78 five-minute bars).
    bars = _flat_day(close=105.0, high=105.2, low=104.8, n=6)  # 09:30..09:55
    bars += _flat_day(close=100.0, high=100.1, low=99.5, n=6)  # 10:00..10:25
    bars += _flat_day(close=100.5, high=100.6, low=100.2, n=66)  # 10:25..15:55
    # Signal bar at 10:05 ET (index 7): close above prior high (100.1), >0.10%
    # below session VWAP, bottom 40% of the day's range so far.
    bars[7] = (100.0, 100.6, 99.9, 100.5, 100.0)
    # Move one later bar above VWAP + 0.025%: exit fills at the next bar's open.
    bars[20] = (100.5, 105.2, 100.4, 105.0, 100.0)
    bars[21] = (104.8, 105.0, 104.5, 104.9, 100.0)
    df = _intraday_df(["2024-01-02"], bars)
    entry = {
        "block": "session_vwap_reversion",
        "start_time_et": "10:00",
        "end_time_et": "13:00",
        "vwap_discount_pct": 0.10,
        "range_position_max": 0.40,
        "earlier_vwap_max_pct": 1.0,
    }
    spec = _spec(
        [entry],
        [{"block": "session_vwap_exit", "threshold_pct": 0.025}, {"block": "session_end_exit"}],
        timeframe="5m",
        venue="nasdaq_intraday",
    )
    # Validating an intraday time window must not overwrite data.start_ts.
    assert spec["data"]["start_ts"].isoformat().startswith("2000-01-01")
    assert spec["data"]["end_ts"] is None
    ctx = engine.prepare_context(df, spec)
    mask = ctx["entry_signals"]["long"]
    assert mask[7] and not mask[:7].any()
    assert int(mask.sum()) == 1
    # The exit condition is measured at each close and filled at the next open.
    exit_mask = dict(ctx["exit_next_open_masks"])["session_vwap_exit"]
    assert exit_mask.any()

    out = engine.simulate_context(engine.prepare_context(df, spec), 0, len(df))
    trades = out["trades"]
    assert trades
    t = trades[0]
    assert t["entry_bar"] == 8
    assert t["entry_ts"].startswith("2024-01-02T15:10:00")  # 10:10 ET open
    assert t["exit_reason"] == "session_vwap_exit"
    assert t["exit_bar"] == 21
    assert t["exit_ts"].startswith("2024-01-02T16:15:00")  # 11:15 ET open

    # Validation requires every quoted parameter.
    bad = dict(entry)
    bad.pop("range_position_max")
    with pytest.raises(SpecError, match="range_position_max"):
        validate_spec(
            _spec([bad], [{"block": "session_vwap_exit", "threshold_pct": 0.025}], timeframe="5m", venue="nasdaq_intraday")
        )


def test_session_vwap_reversion_first_qualifying_bar_and_earlier_vwap_filter():
    bars = _flat_day(close=102.0, high=102.2, low=101.8, n=6)
    bars += _flat_day(close=100.0, high=100.1, low=99.5, n=72)
    # First bar in the window that finishes >0.10% below VWAP and above the
    # prior high closes at the TOP of the day range, so it is not a signal and
    # a later qualifying bar must not be substituted for it.
    bars[6] = (100.0, 99.5, 99.0, 99.2, 100.0)
    bars[7] = (100.0, 100.7, 100.2, 100.5, 100.0)
    bars[8] = (100.0, 100.9, 100.4, 100.7, 100.0)
    df = _intraday_df(["2024-01-02"], bars)
    spec = _spec(
        [{
            "block": "session_vwap_reversion",
            "start_time_et": "10:00",
            "end_time_et": "13:00",
            "vwap_discount_pct": 0.10,
            "range_position_max": 0.40,
            "earlier_vwap_max_pct": 1.0,
        }],
        [],
        timeframe="5m",
        venue="nasdaq_intraday",
    )
    ctx = engine.prepare_context(df, spec)
    assert not ctx["entry_signals"]["long"].any()
    # A prior close more than 1% above its own session VWAP blocks the later
    # signal even when the final signal bar itself satisfies the range test.
    bars2 = _flat_day(close=105.0, high=105.2, low=104.8, n=6)
    bars2[0] = (105.0, 105.2, 100.0, 105.0, 100.0)
    bars2 += _flat_day(close=100.0, high=100.1, low=99.5, n=72)
    bars2[6] = (100.0, 100.5, 99.9, 100.2, 100.0)
    bars2[7] = (100.0, 101.0, 100.4, 100.8, 100.0)
    ctx2 = engine.prepare_context(_intraday_df(["2024-01-02"], bars2), spec)
    assert not ctx2["entry_signals"]["long"].any()


def test_last_hour_extreme_long_and_short_masks():
    day1 = _flat_day(close=100.0, high=101.0, low=99.0)
    # Last hour 15:00..15:55 ET has highs below the earlier 101 high.
    for i in range(66, 78):
        day1[i] = (100.0, 100.5, 99.0, 100.0, 100.0)
    # 15:10 ET bar (index 68) makes the day low in the last hour; high is not.
    day1[68] = (100.0, 100.5, 95.0, 100.0, 100.0)
    day2 = _flat_day(close=100.0, high=101.0, low=99.0)
    # Last hour lows are above the earlier 99.0 low.
    for i in range(66, 78):
        day2[i] = (100.0, 101.0, 99.5, 100.0, 100.0)
    # 15:20 ET bar (index 70) makes the day high in the last hour; low is not.
    day2[70] = (100.0, 106.0, 99.5, 100.0, 100.0)
    df = _intraday_df(["2024-01-02", "2024-01-03"], [day1, day2])
    spec = _spec(
        [{"block": "last_hour_extreme_entry"}],
        [],
        side="both",
        timeframe="5m",
        venue="nasdaq_intraday",
    )
    ctx = engine.prepare_context(df, spec)
    long_mask = ctx["entry_signals"]["long"]
    short_mask = ctx["entry_signals"]["short"]
    assert long_mask[77] and not long_mask[:77].any()
    assert short_mask[155] and not short_mask[:155].any()
    assert int(long_mask.sum()) == 1 and int(short_mask.sum()) == 1
    # The day-1 signal does not use day-2 bars.
    one_day = engine.prepare_context(df.iloc[:78], spec)
    assert one_day["entry_signals"]["long"].tolist() == long_mask[:78].tolist()

    # exit at 11:30 ET on the entry day; entry is the next open after day-1 close
    exit_spec = _spec(
        [{"block": "last_hour_extreme_entry"}],
        [{"block": "time_of_day_exit", "time_et": "11:30"}],
        side="long",
        timeframe="5m",
        venue="nasdaq_intraday",
    )
    out = engine.simulate_context(engine.prepare_context(df, exit_spec), 0, len(df))
    assert len(out["trades"]) == 1
    trade = out["trades"][0]
    assert trade["entry_ts"].startswith("2024-01-03T14:30:00")  # 09:30 ET
    assert trade["exit_reason"] == "time_of_day_exit"
    # Bar timestamped 11:30 ET (16:30 UTC) exits at its close.
    assert trade["exit_ts"].startswith("2024-01-03T16:30:00")

    with pytest.raises(SpecError, match="intraday"):
        validate_spec(_spec([{"block": "last_hour_extreme_entry"}], []))
