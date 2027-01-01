"""Synthetic-bar tests for wedge breakout and measured-move blocks."""

from __future__ import annotations

import numpy as np
import pytest

from backtest import wedge


def _falling_wedge_bars():
    """26-bar falling wedge (declining, converging) plus a long breakout bar."""
    rows = []
    pivot_highs = {3, 9, 15, 21}
    pivot_lows = {6, 12, 18, 24}
    for t in range(26):
        upper = 120.0 - 0.6 * t
        lower = 100.0 - 0.04 * t
        if t in pivot_highs:
            high = upper
            low = lower + 1.0
            close = upper - 0.5
        elif t in pivot_lows:
            high = upper - 1.0
            low = lower
            close = lower + 1.0
        else:
            high = upper if t == 0 else upper - 1.0
            low = lower + 1.0
            close = (high + low) / 2.0
        open_ = close
        rows.append((open_, high, low, close))
    # t=25 is the last bar inside the wedge.
    rows.append((105.0, 107.0, 104.0, 106.5))
    return rows


def _rising_wedge_bars():
    """26-bar rising wedge (rising, converging) plus a short breakdown bar."""
    rows = []
    pivot_highs = {3, 9, 15, 21}
    pivot_lows = {6, 12, 18, 24}
    for t in range(26):
        upper = 100.0 + 0.04 * t
        lower = 80.0 + 0.6 * t
        if t in pivot_highs:
            high = upper
            low = lower + 5.0
            close = upper - 0.5
        elif t in pivot_lows:
            high = upper - 0.5
            low = lower
            close = lower + 1.0
        else:
            high = upper - 0.5
            low = lower + 5.0
            close = (high + low) / 2.0
        open_ = close
        rows.append((open_, high, low, close))
    # The last inside bar is above the lower boundary; the next close breaks it.
    rows.append((96.0, 96.5, 92.5, 93.5))
    return rows


def _ctx(bars):
    arr = np.asarray(bars, dtype=np.float64)
    return {
        "n": len(arr),
        "open": arr[:, 0],
        "high": arr[:, 1],
        "low": arr[:, 2],
        "close": arr[:, 3],
    }


BLOCK = {"min_bars": 15, "max_bars": 50, "min_touches": 2, "min_reward_risk": 2.0}


def test_falling_wedge_long_signal_only_on_breakout_close():
    ctx = _ctx(_falling_wedge_bars())
    long_mask = wedge.wedge_entry_mask(BLOCK, ctx, "long")
    short_mask = wedge.wedge_entry_mask(BLOCK, ctx, "short")
    assert long_mask.dtype == bool
    assert long_mask.tolist() == [False] * 26 + [True]
    assert not short_mask.any()
    # Truncating after the breakout bar must not change the signal.
    assert wedge.wedge_entry_mask(BLOCK, _ctx(_falling_wedge_bars()[:27]), "long").tolist() == (
        long_mask.tolist()
    )


def test_rising_wedge_short_signal_only_on_breakdown_close():
    ctx = _ctx(_rising_wedge_bars())
    long_mask = wedge.wedge_entry_mask(BLOCK, ctx, "long")
    short_mask = wedge.wedge_entry_mask(BLOCK, ctx, "short")
    assert short_mask.tolist() == [False] * 26 + [True]
    assert not long_mask.any()


def test_wedge_stop_is_last_internal_swing_and_target_is_measured_move():
    falling_ctx = _ctx(_falling_wedge_bars())
    wedge.wedge_entry_mask(BLOCK, falling_ctx, "long")
    stop = wedge.wedge_stop_price(BLOCK, falling_ctx, "long", 26)
    target = wedge.wedge_target_price(BLOCK, falling_ctx, "long", 26)
    # Lowest reaction low before the breakout, and breakout close + base height.
    assert stop == pytest.approx(99.04)
    assert target == pytest.approx(106.5 + (120.0 - 99.04))

    rising_ctx = _ctx(_rising_wedge_bars())
    wedge.wedge_entry_mask(BLOCK, rising_ctx, "short")
    stop_short = wedge.wedge_stop_price(BLOCK, rising_ctx, "short", 26)
    target_short = wedge.wedge_target_price(BLOCK, rising_ctx, "short", 26)
    assert stop_short == pytest.approx(100.84)
    assert target_short == pytest.approx(93.5 - (100.84 - 83.6))


def test_wedge_min_touches_window_and_reward_risk_filter():
    # Four reaction highs and lows exist; five touches cannot be met.
    ctx = _ctx(_falling_wedge_bars())
    too_many = {**BLOCK, "min_touches": 5}
    assert not wedge.wedge_entry_mask(too_many, ctx, "long").any()
    # Only 26 bars precede the breakout, so a 27-bar minimum excludes it.
    too_short = {**BLOCK, "min_bars": 27}
    assert not wedge.wedge_entry_mask(too_short, ctx, "long").any()
    # The example offers about 2.8R; a 4R filter rejects it.
    high_rr = {**BLOCK, "min_reward_risk": 4.0}
    assert not wedge.wedge_entry_mask(high_rr, ctx, "long").any()


def test_wedge_requires_explicit_numeric_fields():
    ctx = _ctx(_falling_wedge_bars()[:20])
    for field in ("min_bars", "max_bars", "min_touches", "min_reward_risk"):
        bad = dict(BLOCK)
        del bad[field]
        with pytest.raises(ValueError, match=field):
            wedge.wedge_entry_mask(bad, ctx, "long")
    for field, value in (
        ("min_bars", 1),
        ("max_bars", 10),
        ("min_touches", 1),
        ("min_reward_risk", 0),
    ):
        bad = {**BLOCK, field: value}
        with pytest.raises(ValueError, match=field):
            wedge.wedge_entry_mask(bad, ctx, "long")
