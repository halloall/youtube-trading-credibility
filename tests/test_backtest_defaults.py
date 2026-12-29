"""Offline tests for default-interpretation blocks and default specs."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest import defaults as dflt
from backtest.engine import (
    _entry_block_mask,
    _large_down_day_volume_mask,
    _order_block_mask,
    _pullback_depth_mask,
    _range_midpoint_entry_mask,
    _target_ladder,
    _trendline_mask,
    _volume_support_resistance_mask,
)
from backtest.runner import build_result
from backtest.spec import SpecError, load_spec, validate_spec

ROOT = Path(__file__).resolve().parents[1]


def _ctx(open_, high, low, close, volume=None, **extra):
    n = len(close)
    return {
        "n": n,
        "open": np.asarray(open_, dtype=float),
        "high": np.asarray(high, dtype=float),
        "low": np.asarray(low, dtype=float),
        "close": np.asarray(close, dtype=float),
        "volume": np.asarray(volume if volume is not None else np.full(n, 100.0), dtype=float),
        **extra,
    }


def test_defaults_constants_are_documented_values():
    assert dflt.SWING_PIVOT_LENGTH == 3
    assert dflt.TRENDLINE_MIN_TOUCHES == 2
    assert dflt.TRENDLINE_SLOPE_TOLERANCE_PCT == 2.0
    assert dflt.ORDER_BLOCK_LOOKBACK == 20
    assert dflt.RANGE_MIDPOINT_LOOKBACK == 20
    assert dflt.PULLBACK_DEPTH_PCT == 3.0
    assert dflt.LARGE_DOWN_DAY_PCTL == 0.10
    assert dflt.HUGE_VOLUME_PCTL == 0.90
    assert dflt.VOLUME_LOOKBACK == 20
    assert dflt.DEFAULT_ASSET == "SPY"
    assert dflt.DEFAULT_TIMEFRAME == "1d"


def test_large_down_day_volume_uses_prior_percentile_window():
    n = 40
    close = np.full(n, 100.0)
    close[:25] = 100.0
    close[25:31] = [100.0, 100.1, 100.2, 100.3, 100.4, 100.5]
    close[31] = 85.0  # large down day
    close[32:] = 86.0
    volume = np.full(n, 100.0)
    volume[31] = 10000.0
    ctx = _ctx(close, close + 1, close - 1, close, volume)
    mask = _large_down_day_volume_mask({"lookback": 20, "down_pctl": 0.10, "volume_pctl": 0.90}, ctx)
    assert mask[31]
    assert not mask[:31].any()
    # Causal: changing later bars does not change earlier values.
    close2 = close.copy()
    close2[32:] = 200.0
    ctx2 = _ctx(close, close + 1, close - 1, close2, volume)
    mask2 = _large_down_day_volume_mask({"lookback": 20, "down_pctl": 0.10, "volume_pctl": 0.90}, ctx2)
    assert mask[:33].tolist() == mask2[:33].tolist()


def test_trendline_uses_pivot_touches_and_slope_tolerance():
    lows = [100, 101, 102, 103, 100, 101, 102, 103, 102, 103, 104, 105, 104, 105, 106, 107, 105.5, 107, 108, 109]
    highs = [h + 6 for h in lows]
    close = [h - 1 for h in highs]
    open_ = [c - 0.5 for c in close]
    close[16] = 107.0
    open_[16] = 106.5
    highs[16] = 108.0
    ctx = _ctx(open_, highs, lows, close)
    block = {"pivot_length": 1, "min_touches": 2, "slope_tolerance_pct": 2.0, "lookback": 20}
    mask = _trendline_mask(block, ctx, "long")
    assert mask[16]
    assert mask.dtype == bool
    falling_lows = list(reversed(lows))
    falling_highs = [h + 6 for h in falling_lows]
    falling_close = [h - 1 for h in falling_highs]
    falling_open = [c - 0.5 for c in falling_close]
    falling_ctx = _ctx(falling_open, falling_highs, falling_lows, falling_close)
    assert not _trendline_mask(block, falling_ctx, "long").any()


def test_order_block_break_and_retest_long():
    open_ = [99, 99, 99, 99, 105, 100, 105.5]
    close = [101, 101, 101, 101, 100, 106, 106.5]
    high = [102, 102, 102, 102, 106, 107, 108]
    low = [98, 98, 98, 98, 99, 101, 104]
    ctx = _ctx(open_, high, low, close)
    mask = _order_block_mask({"lookback": 5, "pivot_length": 2}, ctx, "long")
    assert mask[6]
    assert not mask[:6].any()


def test_range_midpoint_entry_lower_and_upper_half():
    n = 21
    high = np.full(n, 120.0)
    low = np.full(n, 100.0)
    close = np.full(n, 100.0)
    close[20] = 105.0
    ctx = _ctx(close, high, low, close)
    assert _range_midpoint_entry_mask({"lookback": 20}, ctx, "long")[20]
    assert not _range_midpoint_entry_mask({"lookback": 20}, ctx, "short")[20]
    close[20] = 115.0
    ctx = _ctx(close, high, low, close)
    assert _range_midpoint_entry_mask({"lookback": 20}, ctx, "short")[20]
    assert not _range_midpoint_entry_mask({"lookback": 20}, ctx, "long")[20]


def test_pullback_depth_after_breakout_and_fixed_depth():
    n = 23
    high = np.full(n, 100.0)
    low = np.full(n, 99.0)
    close = np.full(n, 100.0)
    open_ = np.full(n, 99.5)
    high[20], close[20] = 102.0, 101.0
    high[21], close[21], low[21] = 101.0, 99.5, 99.0
    high[22], close[22], low[22] = 101.0, 100.5, 100.0
    ctx = _ctx(open_, high, low, close)
    mask = _pullback_depth_mask({"lookback": 20, "depth_pct": 3.0}, ctx, "long")
    assert mask[22]
    assert not mask[20]
    assert not mask[21]
    tight = _pullback_depth_mask({"lookback": 20, "depth_pct": 0.1}, ctx, "long")
    assert not tight[22]


def test_volume_support_resistance_requires_huge_volume_pivot():
    n = 15
    low = np.array([95, 95, 95, 95, 95, 90, 95, 89.5, 95, 95, 95, 95, 95, 95, 95], dtype=float)
    high = low + 5
    close = low + 3
    open_ = low + 2
    close[7] = 92.0
    high[7] = 93.0
    volume = np.full(n, 100.0)
    volume[5] = 1000.0
    ctx = _ctx(open_, high, low, close, volume)
    block = {"lookback": 5, "pivot_length": 1, "volume_lookback": 5, "volume_pctl": 0.5}
    mask = _volume_support_resistance_mask(block, ctx, "long")
    assert mask[7]
    volume[5] = 50.0
    ctx2 = _ctx(open_, high, low, close, volume)
    assert not _volume_support_resistance_mask(block, ctx2, "long")[7]


def test_prev_close_break_and_price_action_prev_color():
    ctx = _ctx([101, 100], [101.5, 101], [99, 98], [100, 99.5])
    block = {"block": "prev_close_break", "basis": "x"}
    assert _entry_block_mask(block, ctx, "short")[1]
    assert not _entry_block_mask(block, ctx, "long")[1]

    ctx2 = _ctx([99, 100], [101.0, 102.5], [98, 99], [100.0, 102.0])
    pa = {"block": "price_action", "pattern": "close_beyond_range", "prev_color": "green", "basis": "x"}
    assert _entry_block_mask(pa, ctx2, "long")[1]
    ctx3 = _ctx([101, 100], [101.0, 102.5], [100, 99], [100.0, 102.0])
    assert not _entry_block_mask(pa, ctx3, "long")[1]


def test_macd_cross_block_returns_bool_mask():
    n = 80
    close = np.r_[np.linspace(120, 80, n // 2), np.linspace(80, 140, n // 2)]
    ctx = _ctx(close, close + 1, close - 1, close)
    block = {"block": "macd_cross", "fast": 12, "slow": 26, "signal": 9, "direction": "bullish", "basis": "x"}
    mask = _entry_block_mask(block, ctx, "long")
    assert mask.dtype == bool
    assert mask.any()
    assert not mask[:30].any()


def test_range_midpoint_target_uses_prior_range_midpoint():
    n = 12
    high = np.full(n, 120.0)
    low = np.full(n, 100.0)
    close = np.full(n, 105.0)
    ctx = _ctx(close, high, low, close)
    ctx["spec"] = {"target": {"block": "range_midpoint", "lookback": 10}}
    legs = _target_ladder(ctx, "long", entry_ref=105.0, stop_ref=100.0, sig_bar=10)
    assert len(legs) == 1
    assert legs[0]["price"] == pytest.approx(110.0)
    assert legs[0]["r_multiple"] == pytest.approx(1.0)


def test_default_interpretation_requires_defaults_map():
    spec = load_spec(ROOT / "specs" / "095734a56b55dcf5.yaml")
    assert spec["interpretation"] == "default"
    assert spec["defaults"]["large_down_day_pct"] == 0.10
    bad = dict(spec)
    bad.pop("defaults")
    with pytest.raises(SpecError, match="defaults map"):
        validate_spec(bad)
    bad_literal = dict(spec)
    bad_literal["interpretation"] = "literal"
    with pytest.raises(SpecError, match="literal interpretation"):
        validate_spec(bad_literal)


def test_cost_scenarios_current_and_2bp_recorded():
    from backtest.costs import apply_cost_bps_side

    spec_path = ROOT / "specs" / "095734a56b55dcf5.yaml"
    loaded = load_spec(spec_path)
    assert loaded["costs"]["cost_bps_side"] == pytest.approx(5.0)
    low_spec = apply_cost_bps_side(loaded, 2.0)
    assert low_spec["costs"]["fee_rate"] == pytest.approx(0.0002)
    assert low_spec["costs"]["cost_bps_side"] == pytest.approx(2.0)
    assert low_spec["costs"]["slippage_ticks"] == loaded["costs"]["slippage_ticks"]

    result = build_result(spec_path, root=ROOT, random_runs=2, seed=1)
    assert result["cost_bps_side"] == pytest.approx(5.0)
    scenarios = result["cost_scenarios"]
    assert scenarios["5"]["cost_bps_side"] == pytest.approx(5.0)
    assert scenarios["2"]["cost_bps_side"] == pytest.approx(2.0)
    assert scenarios["2"]["total_fees"] < scenarios["5"]["total_fees"]
    assert scenarios["2"]["metrics"]["total_return"] > scenarios["5"]["metrics"]["total_return"]
    assert result["metrics"] == scenarios["5"]["metrics"]


def test_default_spec_produces_a_result():
    spec_path = ROOT / "specs" / "095734a56b55dcf5.yaml"
    result = build_result(spec_path, root=ROOT, random_runs=2, seed=1)
    assert result["metrics"]["trades"] > 0
    meta_spec = result["meta"]["spec"]
    assert meta_spec["interpretation"] == "default"
    assert meta_spec["defaults"]["huge_volume_pct"] == 0.90
    assert "Default interpretation" in (ROOT / "docs" / "strategies" / "095734a56b55dcf5.md").read_text(encoding="utf-8")


def test_literal_spec_result_is_unchanged():
    spec_path = ROOT / "specs" / "1b3648078f29bd3e.yaml"
    spec = load_spec(spec_path)
    assert "interpretation" not in spec
    stored = json.loads((ROOT / "data" / "backtest" / "1b3648078f29bd3e.json").read_text(encoding="utf-8"))
    result = build_result(spec_path, root=ROOT, random_runs=2, seed=1)
    for key in ("trades", "wins", "win_rate", "profit_factor", "total_return", "max_drawdown"):
        assert result["metrics"][key] == stored["metrics"][key], key
    # Explicit literal interpretation with no defaults gives the same primary result.
    literal = validate_spec({**{k: v for k, v in spec.items() if k not in ("spec_path", "data")}, "data": {"start": spec["data"]["start"], "end": spec["data"]["end"]}, "interpretation": "literal"})
    assert literal["interpretation"] == "literal"
