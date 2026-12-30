"""Hand-made tests for the small rule blocks added for the priority-queue pass."""

from __future__ import annotations

import numpy as np
import pandas as pd

from backtest import engine
from backtest.spec import validate_spec


def _df(closes, *, highs=None, lows=None, volumes=None):
    n = len(closes)
    idx = pd.date_range("2024-01-01", periods=n, freq="D", tz="UTC")
    closes = np.asarray(closes, dtype=float)
    highs = np.asarray(highs if highs is not None else closes + 1.0, dtype=float)
    lows = np.asarray(lows if lows is not None else closes - 1.0, dtype=float)
    vols = np.asarray(volumes if volumes is not None else np.full(n, 100.0), dtype=float)
    return pd.DataFrame(
        {"open": closes, "high": highs, "low": lows, "close": closes, "volume": vols},
        index=idx,
    )


def _spec(entry, exit_blocks):
    return validate_spec(
        {
            "claim_id": "0123456789abcdef",
            "channel": "synthetic",
            "title": "synthetic",
            "status": "ready",
            "rule_source": "mixed",
            "asset": "SPY",
            "venue": "yahoo",
            "timeframe": "1d",
            "data": {"start": "2000-01-01T00:00:00Z", "end": None},
            "side": "long",
            "entry_timing": "next_open",
            "entry": [{**b, "basis": "test"} for b in entry],
            "exit": [{**b, "basis": "test"} for b in exit_blocks],
            "stop": {"block": "signal_bar_extreme", "basis": "test"},
            "target": {"block": "none", "basis": "test"},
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


def test_ema_vs_past_rolling_vwap_and_demarker_masks():
    df = _df(np.arange(1.0, 41.0))
    ctx = engine.prepare_context(
        df,
        _spec([{"block": "ema_vs_past", "period": 5, "lookback": 2, "relation": "above"}], []),
    )
    sig = ctx["entry_signals"]["long"]
    assert sig[10] and not sig[:5].any()

    # Flat prices sit at the rolling VWAP; a 2% drop below it triggers the discount mask.
    closes = [100.0] * 15 + [97.0]
    ctx = engine.prepare_context(
        _df(closes),
        _spec([{"block": "rolling_vwap_discount", "period": 10, "pct": 1.0, "relation": "below"}], []),
    )
    sig = ctx["entry_signals"]["long"]
    assert not sig[14] and sig[15]

    # DeMarker is low after a run of down closes and high after a run of up closes.
    down = np.arange(100.0, 80.0, -1.0)
    up = np.arange(80.0, 100.0)
    ctx = engine.prepare_context(
        _df(np.r_[down, up]),
        _spec([{"block": "demarker", "period": 5, "op": "<", "value": 10}], []),
    )
    sig = ctx["entry_signals"]["long"]
    assert sig.any()
    assert not sig[-1]

    # Close at the lowest close of the past 7 sessions.
    closes = [10.0] * 7 + [9.0] + [11.0] * 3
    ctx = engine.prepare_context(
        _df(closes),
        _spec([{"block": "close_lowest", "lookback": 7}], []),
    )
    sig = ctx["entry_signals"]["long"]
    assert sig[6] and sig[7] and not sig[8:].any()


def test_new_rule_exit_masks_fire():
    # RSI exit fires when RSI crosses above 55.
    ctx = engine.prepare_context(
        _df(np.arange(1.0, 31.0)),
        _spec([{"block": "always"}], [{"block": "rsi_exit", "period": 3, "op": ">", "value": 55}]),
    )
    masks = dict(ctx["exit_event_masks"])
    assert "rsi_exit" in masks and masks["rsi_exit"].any()

    # MA cross exit fires on the bearish 2/5 SMA cross after a down turn.
    ctx = engine.prepare_context(
        _df([1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1]),
        _spec(
            [{"block": "always"}],
            [{"block": "ma_cross_exit", "ma_type": "sma", "fast_period": 2, "slow_period": 5, "direction": "bearish"}],
        ),
    )
    assert dict(ctx["exit_event_masks"])["ma_cross_exit"].any()

    # MACD cross exit fires on the bearish line/signal cross.
    closes = [100 + i for i in range(20)] + [120 - 2 * i for i in range(20)]
    ctx = engine.prepare_context(
        _df(closes),
        _spec([{"block": "always"}], [{"block": "macd_cross_exit", "fast": 3, "slow": 6, "signal": 2, "direction": "bearish"}]),
    )
    assert dict(ctx["exit_event_masks"])["macd_cross_exit"].any()

    # Prev-high exit fires when the close is above yesterday's high.
    highs = [10.0] * 5 + [12.0]
    closes = [9.0] * 5 + [13.0]
    ctx = engine.prepare_context(
        _df(closes, highs=highs, lows=[c - 1 for c in closes]),
        _spec([{"block": "always"}], [{"block": "prev_high_exit"}]),
    )
    assert dict(ctx["exit_event_masks"])["prev_high_exit"].tolist() == [False] * 5 + [True]


def test_williams_bollinger_zscore_momentum_and_weekday_masks():
    # Williams %R entry below -90 and exit above -30.
    closes = np.r_[np.linspace(100, 120, 20), np.linspace(119, 100, 12), np.linspace(101, 121, 15)]
    ctx = engine.prepare_context(
        _df(closes),
        _spec([{"block": "williams_r", "period": 14, "op": "<", "value": -90}], [{"block": "williams_r_exit", "period": 14, "op": ">", "value": -30}]),
    )
    assert ctx["entry_signals"]["long"].any()
    assert dict(ctx["exit_event_masks"])["williams_r_exit"].any()

    # Bollinger breakout above upper band, exit below lower band.
    closes = [100.0] * 25 + [120.0, 125.0, 80.0, 75.0, 70.0]
    ctx = engine.prepare_context(
        _df(closes),
        _spec(
            [{"block": "bollinger_breakout", "period": 20, "mult": 1.5, "relation": "above_upper"}],
            [{"block": "bollinger_exit", "period": 20, "mult": 1.5, "relation": "below_lower"}],
        ),
    )
    assert ctx["entry_signals"]["long"][25]
    assert dict(ctx["exit_event_masks"])["bollinger_exit"][28]

    # Z-score entry below -1.5 and exit above 0.
    closes = [100.0] * 25 + [80.0, 100.0, 110.0]
    ctx = engine.prepare_context(
        _df(closes),
        _spec([{"block": "zscore", "period": 20, "op": "<", "value": -1.5}], [{"block": "zscore_exit", "period": 20, "op": ">", "value": 0}]),
    )
    assert ctx["entry_signals"]["long"][25]
    assert dict(ctx["exit_event_masks"])["zscore_exit"][27]

    # 10-day momentum crosses above zero only on the cross bar.
    closes = [100.0] * 12 + [102.0, 103.0, 104.0]
    ctx = engine.prepare_context(
        _df(closes),
        _spec([{"block": "momentum_cross", "lookback": 10, "value": 0, "direction": "bullish"}], []),
    )
    sig = ctx["entry_signals"]["long"]
    assert sig[12] and not sig[13:].any()

    # Prev-high exit with a 5-day lookback uses the high five bars earlier.
    highs = [10.0] * 8 + [15.0] + [11.0] * 5 + [12.0]
    closes = [9.0] * 8 + [14.0] + [10.0] * 5 + [13.0]
    ctx = engine.prepare_context(
        _df(closes, highs=highs, lows=[x - 1 for x in closes]),
        _spec([{"block": "always"}], [{"block": "prev_high_exit", "lookback": 5}]),
    )
    assert dict(ctx["exit_event_masks"])["prev_high_exit"][-1]

    # Monday close below the prior session low.
    idx = pd.date_range("2024-01-01", periods=10, freq="D", tz="UTC")  # 2024-01-01 is Monday
    closes = [100.0] * 10
    closes[7] = 95.0  # Monday 2024-01-08, prior low is 99
    df = pd.DataFrame(
        {"open": closes, "high": [x + 1 for x in closes], "low": [x - 1 for x in closes], "close": closes, "volume": 100.0},
        index=idx,
    )
    ctx = engine.prepare_context(df, _spec([{"block": "weekday_pullback", "weekday": 0}], []))
    assert ctx["entry_signals"]["long"][7]
    assert ctx["entry_signals"]["long"].sum() == 1


def test_opening_range_breakout_and_session_end_exit():
    times = pd.to_datetime(
        [
            "2024-01-02 14:30", "2024-01-02 14:35", "2024-01-02 14:40", "2024-01-02 14:45",
            "2024-01-03 14:30", "2024-01-03 14:35",
        ],
        utc=True,
    )
    opens = [100.0, 102.0, 102.5, 102.8, 103.0, 101.0]
    highs = [101.5, 103.0, 103.5, 103.8, 103.5, 101.5]
    lows = [99.5, 101.5, 102.0, 102.2, 100.0, 99.5]
    closes = [101.0, 102.5, 103.0, 103.5, 100.5, 100.0]
    df = pd.DataFrame({"open": opens, "high": highs, "low": lows, "close": closes, "volume": 100.0}, index=times)
    spec = validate_spec(
        {
            "claim_id": "0123456789abcdef",
            "channel": "synthetic",
            "title": "synthetic",
            "status": "ready",
            "rule_source": "mixed",
            "asset": "SPY",
            "venue": "nasdaq_intraday",
            "timeframe": "5m",
            "data": {"start": "2000-01-01T00:00:00Z", "end": None},
            "side": "long",
            "entry_timing": "next_open",
            "entry": [{"block": "opening_range_breakout", "bars": 1, "basis": "test"}],
            "exit": [{"block": "session_end_exit", "basis": "test"}],
            "stop": {"block": "signal_bar_extreme_atr", "atr_period": 2, "atr_mult": 1.0, "basis": "test"},
            "target": {"block": "none", "basis": "test"},
            "sizing": {"mode": "fixed_risk", "risk_pct": 1.0, "initial_equity": 1000.0, "leverage_mode": "no_leverage", "max_leverage": 1.0},
            "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
            "notes": [],
        }
    )
    ctx = engine.prepare_context(df, spec)
    sig = ctx["entry_signals"]["long"]
    assert sig[1] and not sig[0] and not sig[2]
    end_mask = dict(ctx["exit_event_masks"])["session_end_exit"]
    assert end_mask.tolist() == [False, False, False, True, False, True]


def test_scheduled_open_close_exits_and_day_before_calendar():
    from backtest import defaults as dflt

    assert dflt.NEXT_OPEN_EXIT_DELAY_BARS == 1
    assert dflt.SAME_BAR_EXIT_OFFSET_BARS == 0
    assert dflt.CALENDAR_SIGNAL_ONE_BAR_BEFORE == 1
    assert dflt.PLAIN_MOVING_AVERAGE_TYPE == "sma"

    # Buy at the close and sell at the next open: the fill uses the next bar open.
    idx = pd.date_range("2024-01-01", periods=5, freq="D", tz="UTC")
    df = pd.DataFrame(
        {
            "open": [10.0, 11.0, 12.0, 13.0, 14.0],
            "high": [10.5, 11.5, 12.5, 13.5, 14.5],
            "low": [9.5, 10.5, 11.5, 12.5, 13.5],
            "close": [10.0, 12.0, 13.0, 14.0, 15.0],
            "volume": 100.0,
        },
        index=idx,
    )
    spec = _spec([{"block": "always"}], [{"block": "next_open_exit"}])
    spec["entry_timing"] = "close_of_bar"
    ctx = engine.prepare_context(df, spec)
    assert "next_open_exit" in dict(ctx["exit_next_open_masks"])
    result = engine.simulate_context(ctx, start_idx=0, end_idx=3)
    assert result["trades"]
    trade = result["trades"][0]
    assert trade["entry_bar"] == 0 and trade["exit_bar"] == 1
    assert trade["exit_reason"] == "next_open_exit"
    assert trade["exit_raw"] == 11.0

    # Buy at the open and sell at the close: exit on the close of the entry bar.
    df2 = _df([10.0, 11.0, 12.0, 13.0, 14.0])
    spec2 = _spec([{"block": "always"}], [{"block": "same_bar_close_exit"}])
    ctx2 = engine.prepare_context(df2, spec2)
    assert "same_bar_close_exit" in dict(ctx2["exit_event_masks"])
    result2 = engine.simulate_context(ctx2, start_idx=0, end_idx=3)
    assert result2["trades"]
    trade2 = result2["trades"][0]
    assert trade2["entry_bar"] == 1 and trade2["exit_bar"] == 1
    assert trade2["exit_reason"] == "same_bar_close_exit"

    # Third-Friday open entry signals on the prior bar so the next open is Friday.
    calendar_df = _df([10.0] * 31)
    calendar_spec = _spec(
        [{"block": "calendar_entry", "rule": "day_before_nth_weekday", "month": "any", "nth": 3, "weekday": 4}],
        [{"block": "same_bar_close_exit"}],
    )
    ctx3 = engine.prepare_context(calendar_df, calendar_spec)
    sig = ctx3["entry_signals"]["long"]
    assert sig[17] and not sig[18]
    assert calendar_df.index[17].date().isoformat() == "2024-01-18"
    assert calendar_df.index[18].date().isoformat() == "2024-01-19"


def test_prev_close_exit_fires_and_executes_at_next_open():
    from backtest import defaults as dflt

    assert dflt.PREV_CLOSE_LOOKBACK == 1
    closes = [10.0, 10.0, 11.0, 11.0, 9.0]
    ctx = engine.prepare_context(
        _df(closes),
        _spec([{"block": "always"}], [{"block": "prev_close_exit", "lookback": 1}]),
    )
    masks = dict(ctx["exit_next_open_masks"])
    assert "prev_close_exit" in masks
    assert masks["prev_close_exit"].tolist() == [False, False, True, False, False]
    # First entry at bar 1 open; the bar-2 close above bar-1 close exits at bar 3 open.
    result = engine.simulate_context(ctx, start_idx=1, end_idx=5)
    assert result["trades"]
    trade = result["trades"][0]
    assert trade["exit_reason"] == "prev_close_exit"
    assert trade["exit_bar"] == 3
