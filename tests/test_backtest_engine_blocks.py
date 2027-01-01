"""Integration tests for the wedge, order-block-retest and absolute-level blocks."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest import engine
from backtest.spec import SpecError, validate_spec

BASIS = "synthetic engine-block test basis"


def _base_spec(entry, *, side="long", stop=None, target=None, exit_blocks=None):
    return validate_spec(
        {
            "claim_id": "0123456789abcdef",
            "channel": "synthetic",
            "title": "synthetic engine-block test",
            "status": "ready",
            "rule_source": "mixed",
            "asset": "SPY",
            "venue": "yahoo",
            "timeframe": "1d",
            "data": {"start": "2000-01-01T00:00:00Z", "end": None},
            "side": side,
            "entry_timing": "close_of_bar",
            "entry": [{**b, "basis": BASIS} for b in entry],
            "exit": [{**b, "basis": BASIS} for b in (exit_blocks or [])],
            "stop": {**(stop or {"block": "none"}), "basis": BASIS},
            "target": {**(target or {"block": "none"}), "basis": BASIS},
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


def _df(bars):
    idx = pd.bdate_range("2024-01-01", periods=len(bars), tz="UTC")
    return pd.DataFrame(
        {
            "open": [b[0] for b in bars],
            "high": [b[1] for b in bars],
            "low": [b[2] for b in bars],
            "close": [b[3] for b in bars],
            "volume": [100.0] * len(bars),
        },
        index=idx,
    )


def _wedge_bars():
    rows = []
    for t in range(26):
        upper = 120.0 - 0.6 * t
        lower = 100.0 - 0.04 * t
        if t in {3, 9, 15, 21}:
            high, low, close = upper, lower + 1.0, upper - 0.5
        elif t in {6, 12, 18, 24}:
            high, low, close = upper - 1.0, lower, lower + 1.0
        else:
            high = upper if t == 0 else upper - 1.0
            low = lower + 1.0
            close = (high + low) / 2.0
        rows.append((close, high, low, close))
    rows.append((104.0, 107.0, 104.0, 106.5))
    return rows


def test_wedge_blocks_dispatch_stop_and_measured_target():
    entry = {
        "block": "wedge_breakout",
        "min_bars": 15,
        "max_bars": 50,
        "min_touches": 2,
        "min_reward_risk": 2.0,
    }
    spec = _base_spec(
        [entry],
        stop={"block": "wedge_structural_stop"},
        target={"block": "measured_move"},
    )
    ctx = engine.prepare_context(_df(_wedge_bars()), spec)
    assert ctx["entry_signals"]["long"].tolist() == [False] * 26 + [True]
    stop = engine._stop_price(ctx, "long", 26, entry_ref=106.5)
    assert stop == pytest.approx(99.04)
    legs = engine._target_ladder(ctx, "long", 106.5, stop, 26)
    assert len(legs) == 1
    assert legs[0]["price"] == pytest.approx(127.46)

    with pytest.raises(SpecError, match="min_bars"):
        _base_spec([{k: v for k, v in entry.items() if k != "min_bars"}])
    with pytest.raises(SpecError, match="wedge"):
        _base_spec([{"block": "always"}], stop={"block": "wedge_structural_stop"})


def test_order_block_retest_dispatches_and_validation_requires_fields():
    bars = [
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 102.0, 99.0, 101.0),
        (105.0, 110.0, 104.0, 106.0),
        (105.0, 108.0, 103.0, 107.0),
        (106.0, 107.0, 104.0, 105.0),
        (108.0, 113.0, 107.0, 112.0),
        (111.0, 112.0, 106.0, 108.0),
        (108.0, 110.0, 105.0, 109.0),
    ]
    entry = {
        "block": "order_block_retest",
        "swing_bars": 2,
        "lookback": 5,
        "invalidation_bars": 3,
    }
    spec = _base_spec([entry])
    ctx = engine.prepare_context(_df(bars), spec)
    assert ctx["entry_signals"]["long"].tolist() == [False] * 7 + [True, False]

    with pytest.raises(SpecError, match="lookback"):
        _base_spec([{k: v for k, v in entry.items() if k != "lookback"}])


def test_absolute_level_blocks_dispatch_entry_stop_and_target():
    bars = [
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 101.0, 99.0, 100.0),
        (98.0, 99.0, 94.0, 96.0),
        (97.0, 103.0, 96.0, 104.0),
    ]
    entry = {"block": "absolute_price_entry", "price": 95.0}
    stop = {"block": "absolute_price_stop", "price": 90.0}
    target = {"block": "absolute_price_target", "price": 105.0}
    spec = _base_spec([entry], stop=stop, target=target)
    ctx = engine.prepare_context(_df(bars), spec)
    assert ctx["entry_signals"]["long"].tolist() == [False, False, True, False]
    assert engine._stop_price(ctx, "long", 2, entry_ref=95.0) == 90.0
    legs = engine._target_ladder(ctx, "long", 95.0, 90.0, 2)
    assert len(legs) == 1
    assert legs[0]["price"] == 105.0

    with pytest.raises(SpecError, match="price"):
        _base_spec([{"block": "absolute_price_entry"}])
    with pytest.raises(SpecError, match="stop must be below entry"):
        _base_spec(
            [entry],
            stop={"block": "absolute_price_stop", "price": 100.0},
        )
    with pytest.raises(SpecError, match="target must be above entry"):
        _base_spec(
            [entry],
            target={"block": "absolute_price_target", "price": 90.0},
        )
