"""Tests for the Keltner entry and typical-price exit blocks."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest import engine, indicators as ind
from backtest.spec import SpecError, validate_spec


def _df(closes):
    n = len(closes)
    idx = pd.date_range("2024-01-01", periods=n, freq="D", tz="UTC")
    closes = np.asarray(closes, dtype=float)
    return pd.DataFrame(
        {
            "open": closes,
            "high": closes + 1.0,
            "low": closes - 1.0,
            "close": closes,
            "volume": np.full(n, 100.0),
        },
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
            "entry_timing": "close_of_bar",
            "entry": [{**b, "basis": "test"} for b in entry],
            "exit": [{**b, "basis": "test"} for b in exit_blocks],
            "stop": {"block": "signal_bar_extreme", "basis": "test"},
            "target": {"block": "none", "basis": "test"},
            "sizing": {
                "mode": "fixed_risk",
                "risk_pct": 1.0,
                "initial_equity": 10000.0,
                "leverage_mode": "no_leverage",
                "max_leverage": 1.0,
            },
            "costs": {"fee_rate": 0.0, "slippage_ticks": 0.0, "tick_size": 0.01},
        }
    )


def test_keltner_entry_below_lower_band_uses_ema_and_atr_period():
    closes = [100.0 + (i % 5) for i in range(12)] + [80.0, 85.0, 90.0]
    df = _df(closes)
    spec = _spec(
        [
            {
                "block": "keltner_breakout",
                "period": 6,
                "atr_mult": 1.3,
                "atr_method": "sma",
                "relation": "below_lower",
            }
        ],
        [{"block": "typical_price_exit", "relation": "above"}],
    )
    ctx = engine.prepare_context(df, spec)
    signals = ctx["entry_signals"]["long"]
    ema = ind.ema(np.asarray(closes, dtype=float), 6)
    atr = ind.atr(df["high"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy(), 6, method="sma")
    lower = ema - 1.3 * atr
    expected = np.isfinite(lower) & (np.asarray(closes) < lower)
    assert lower[5] > 0 or np.isnan(lower[5])
    assert np.array_equal(signals, expected)
    assert signals[12]  # the sharp drop closes below the lower band


def test_typical_price_exit_compares_close_with_hlc_average():
    df = _df([100.0] * 5 + [101.0, 99.0])
    df.loc[df.index[0], "high"] = 102.0
    df.loc[df.index[0], "low"] = 100.0
    df.loc[df.index[5], "high"] = 101.0
    df.loc[df.index[5], "low"] = 99.0
    spec = _spec(
        [{"block": "always"}],
        [{"block": "typical_price_exit", "relation": "above"}],
    )
    ctx = engine.prepare_context(df, spec)
    masks = dict(ctx["exit_event_masks"])
    typical = (df["high"].to_numpy() + df["low"].to_numpy() + df["close"].to_numpy()) / 3.0
    expected = df["close"].to_numpy() > typical
    assert np.array_equal(masks["typical_price_exit"], expected)
    assert not masks["typical_price_exit"][0]
    assert masks["typical_price_exit"][5]


def test_keltner_block_validation():
    with pytest.raises(SpecError):
        _spec(
            [{"block": "keltner_breakout", "period": 1, "atr_mult": 1.3, "relation": "below_lower"}],
            [{"block": "typical_price_exit"}],
        )
    with pytest.raises(SpecError):
        _spec(
            [{"block": "keltner_breakout", "period": 6, "atr_mult": 0, "relation": "below_lower"}],
            [{"block": "typical_price_exit"}],
        )
    with pytest.raises(SpecError):
        _spec(
            [{"block": "always"}],
            [{"block": "typical_price_exit", "relation": "sideways"}],
        )
