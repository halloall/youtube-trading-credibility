"""Tests for the XRP outside-bar spec blocks: prev-bar ATR stop and FPO exit."""

from __future__ import annotations

import numpy as np
import pandas as pd

from backtest import engine
from backtest.spec import validate_spec


def _spec(**overrides):
    spec = {
        "claim_id": "4848ec3bd05ff6d4",
        "channel": "synthetic",
        "title": "synthetic",
        "status": "ready",
        "rule_source": "mixed",
        "asset": "XRP",
        "venue": "yahoo",
        "timeframe": "1d",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "both",
        "entry_timing": "next_open",
        "entry": [{"block": "always", "basis": "test"}],
        "exit": [{"block": "fpo_exit", "basis": "test"}],
        "stop": {
            "block": "prev_bar_extreme_atr",
            "basis": "test",
            "atr_period": 14,
            "atr_mult": 0.2,
            "atr_method": "sma",
        },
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
    spec.update(overrides)
    return spec


def test_prev_bar_extreme_atr_stop_uses_prior_bar_and_atr():
    idx = pd.date_range("2024-01-01", periods=30, freq="B", tz="UTC")
    close = np.full(30, 100.0)
    high = close + 1.0
    low = close - 1.0
    df = pd.DataFrame(
        {"open": close, "high": high, "low": low, "close": close, "volume": 100.0},
        index=idx,
    )
    spec = validate_spec(_spec())
    ctx = engine.prepare_context(df, spec)
    sig_bar = 20
    atr = float(ctx["atr"][sig_bar])
    assert atr > 0
    assert engine._stop_price(ctx, "long", sig_bar) == low[sig_bar - 1] - 0.2 * atr
    assert engine._stop_price(ctx, "short", sig_bar) == high[sig_bar - 1] + 0.2 * atr


def test_fpo_exit_takes_profitable_open_then_close_fallback():
    n = 24
    idx = pd.date_range("2024-01-01", periods=n, freq="B", tz="UTC")
    open_ = np.full(n, 100.0)
    high = np.full(n, 101.0)
    low = np.full(n, 99.0)
    close = np.full(n, 100.0)
    # Outside-bar long signal at bar 19: high > prior high, low < prior low,
    # close below prior low. Entry is bar 20 open; bar 21 opens in profit.
    open_[19], high[19], low[19], close[19] = 100.0, 102.0, 98.0, 98.5
    open_[20], high[20], low[20], close[20] = 100.0, 101.0, 99.0, 100.5
    open_[21], high[21], low[21], close[21] = 105.0, 106.0, 104.0, 105.5
    df = pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": 100.0},
        index=idx,
    )
    spec = validate_spec(
        _spec(
            entry=[{"block": "outside_bar", "basis": "test"}, {"block": "close_beyond_prev_extreme", "basis": "test", "mode": "reversal"}],
            side="long",
        )
    )
    result = engine.run_analysis(df, spec, random_runs=1, seed=1)
    assert len(result["trades"]) == 1
    trade = result["trades"][0]
    assert trade["entry_ts"].startswith(idx[20].strftime("%Y-%m-%d"))
    assert trade["exit_reason"] == "fpo_open"
    assert trade["exit_raw"] == 105.0
    assert trade["exit_ts"].startswith(idx[21].strftime("%Y-%m-%d"))
