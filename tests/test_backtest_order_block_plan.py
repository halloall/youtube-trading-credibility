"""Synthetic-bar tests for the order-block plan stop/target blocks."""

from __future__ import annotations

import pandas as pd
import pytest

from backtest import engine
from backtest.order_block_plan import (
    order_block_low_stop_price,
    order_block_r_target_price,
    validate_order_block_low_stop,
    validate_order_block_r_target,
)
from backtest.spec import SpecError, validate_spec

BASIS = "synthetic order-block plan test basis"


def _long_setup():
    return [
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 102.0, 99.0, 101.0),
        (105.0, 110.0, 104.0, 106.0),  # swing high at bar 3
        (105.0, 108.0, 103.0, 107.0),
        (106.0, 107.0, 104.0, 105.0),  # last down candle: block [104, 107]
        (108.0, 113.0, 107.0, 112.0),  # breakout close above 110
        (111.0, 112.0, 106.0, 108.0),  # valid retest close inside block
    ]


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


def _spec(*, exit_blocks=None, target=None, stop=None):
    return validate_spec(
        {
            "claim_id": "0123456789abcdef",
            "channel": "synthetic",
            "title": "synthetic order-block plan test",
            "status": "ready",
            "rule_source": "mixed",
            "asset": "SPY",
            "venue": "yahoo",
            "timeframe": "1d",
            "data": {"start": "2000-01-01T00:00:00Z", "end": None},
            "side": "long",
            "entry_timing": "next_open",
            "entry": [
                {
                    "block": "order_block_retest",
                    "swing_bars": 2,
                    "lookback": 5,
                    "invalidation_bars": 3,
                    "basis": BASIS,
                }
            ],
            "exit": [
                {**block, "basis": BASIS} for block in (exit_blocks or [])
            ],
            "stop": {
                **(
                    stop
                    or {
                        "block": "order_block_low_stop",
                        "trigger": "close_through_block",
                        "execution": "next_open",
                    }
                ),
                "basis": BASIS,
            },
            "target": {
                **(
                    target
                    or {
                        "block": "order_block_r_target",
                        "r_multiple": 3.0,
                        "trigger": "close_at_target",
                        "execution": "next_open",
                    }
                ),
                "basis": BASIS,
            },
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


def test_dynamic_block_low_stop_triggers_on_close_not_wick_and_fills_next_open():
    bars = _long_setup()
    # bar 8 opens at 108: entry fill. Low 103 wicks below block low 104 but
    # close 107.5 is not under it, so the stop must not fire intrabar.
    bars += [
        (108.0, 110.0, 103.0, 107.5),
        (107.0, 109.0, 105.0, 105.5),
        (105.5, 106.0, 101.0, 103.0),  # close under block low 104
        (102.0, 103.0, 100.0, 101.0),  # next open sells at 102
        (101.0, 102.0, 100.0, 101.0),
    ]
    ctx = engine.prepare_context(_df(bars), _spec())
    out = engine.simulate_context(ctx, 0, len(bars))
    assert len(out["trades"]) == 1
    trade = out["trades"][0]
    assert trade["entry_bar"] == 8
    assert trade["stop"] == pytest.approx(104.0)
    assert trade["exit_bar"] == 11
    assert trade["exit_reason"] == "order_block_stop"
    assert trade["exit"] == pytest.approx(102.0)


def test_3r_target_triggers_on_close_not_wick_and_fills_next_open():
    bars = _long_setup()
    # Planned risk = entry 108 - block low 104 = 4; 3R target = 120.
    bars += [
        (108.0, 121.0, 107.0, 119.0),  # wick above 120, close below
        (119.0, 120.0, 108.0, 120.5),  # close at/above target
        (121.0, 122.0, 120.0, 121.0),  # next open sells at 121
        (121.0, 122.0, 120.0, 121.0),
    ]
    ctx = engine.prepare_context(_df(bars), _spec())
    out = engine.simulate_context(ctx, 0, len(bars))
    assert len(out["trades"]) == 1
    trade = out["trades"][0]
    assert trade["entry_bar"] == 8
    assert trade["targets"][0]["price"] == pytest.approx(120.0)
    assert trade["targets"][0]["r_multiple"] == pytest.approx(3.0)
    assert trade["exit_bar"] == 10
    assert trade["exit_reason"] == "order_block_target"
    assert trade["exit"] == pytest.approx(121.0)


def test_order_block_time_exit_20_bars_fills_next_open_without_price_exit():
    bars = _long_setup()
    for i in range(8, 30):
        price = 108.0 + (i % 3)
        bars.append((price, price + 1.0, price - 1.0, price + 0.2))
    ctx = engine.prepare_context(
        _df(bars),
        _spec(exit_blocks=[{"block": "time_exit", "bars": 20, "execution": "next_open"}]),
    )
    out = engine.simulate_context(ctx, 0, 30)
    assert len(out["trades"]) == 1
    trade = out["trades"][0]
    assert trade["entry_bar"] == 8
    assert trade["exit_bar"] == 28
    assert trade["exit_reason"] == "time_exit"
    assert trade["exit"] == pytest.approx(bars[28][0])


def test_plan_blocks_require_explicit_fields_and_order_block_entry():
    for field in ("trigger", "execution"):
        block = {"block": "order_block_low_stop", "trigger": "close_through_block", "execution": "next_open"}
        del block[field]
        with pytest.raises(ValueError, match=field):
            validate_order_block_low_stop(block)
    for field, value in (
        ("r_multiple", 0),
        ("r_multiple", -3),
        ("r_multiple", True),
        ("trigger", "wick"),
        ("execution", "close"),
    ):
        block = {
            "block": "order_block_r_target",
            "r_multiple": 3.0,
            "trigger": "close_at_target",
            "execution": "next_open",
        }
        block[field] = value
        with pytest.raises(ValueError, match=field):
            validate_order_block_r_target(block)
    with pytest.raises(ValueError, match="r_multiple"):
        validate_order_block_r_target(
            {"block": "order_block_r_target", "trigger": "close_at_target", "execution": "next_open"}
        )

    with pytest.raises(SpecError, match="r_multiple"):
        _spec(target={"block": "order_block_r_target", "trigger": "close_at_target", "execution": "next_open"})
    no_entry_stop = _spec(stop={"block": "order_block_low_stop", "trigger": "close_through_block", "execution": "next_open"})
    no_entry_stop["entry"] = [{"block": "always", "basis": BASIS}]
    with pytest.raises(SpecError, match="order_block_retest"):
        validate_spec(no_entry_stop)


def test_dynamic_helpers_use_signal_block_bounds():
    ctx = {
        "open": [row[0] for row in _long_setup()],
        "high": [row[1] for row in _long_setup()],
        "low": [row[2] for row in _long_setup()],
        "close": [row[3] for row in _long_setup()],
        "n": len(_long_setup()),
        "spec": {
            "entry": [
                {
                    "block": "order_block_retest",
                    "swing_bars": 2,
                    "lookback": 5,
                    "invalidation_bars": 3,
                }
            ]
        },
    }
    stop = {"block": "order_block_low_stop", "trigger": "close_through_block", "execution": "next_open"}
    assert order_block_low_stop_price(stop, ctx, "long", 7) == pytest.approx(104.0)
    target = {
        "block": "order_block_r_target",
        "r_multiple": 3.0,
        "trigger": "close_at_target",
        "execution": "next_open",
    }
    assert order_block_r_target_price(target, "long", 108.0, 104.0, 107.0) == pytest.approx(120.0)
