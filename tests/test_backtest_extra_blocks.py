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
