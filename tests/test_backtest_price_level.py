"""Hand-made tests for absolute price-level blocks (synthetic bars only)."""

from __future__ import annotations

import numpy as np
import pytest

from backtest import price_level


def _ctx(highs, lows, opens=None, closes=None):
    highs = np.asarray(highs, dtype=float)
    lows = np.asarray(lows, dtype=float)
    n = len(highs)
    if opens is None:
        opens = (highs + lows) / 2.0
    if closes is None:
        closes = (highs + lows) / 2.0
    return {
        "n": n,
        "open": np.asarray(opens, dtype=float),
        "high": highs,
        "low": lows,
        "close": np.asarray(closes, dtype=float),
    }


def test_long_first_touch_at_95_signals_once_and_not_while_below():
    # Bar 3 touches 95 from above; bars 4-6 stay at or below 95.
    ctx = _ctx(
        highs=[110.0, 108.0, 103.0, 100.0, 97.0, 96.0, 102.0],
        lows=[100.0, 101.0, 96.0, 95.0, 92.0, 93.0, 94.0],
    )
    mask = price_level.absolute_level_entry_mask({"price": 95.0}, ctx, "long")
    assert mask.dtype == bool
    assert mask.tolist() == [False, False, False, True, False, False, False]
    assert int(mask.sum()) == 1


def test_short_first_touch_at_105_signals_once_and_not_while_above():
    ctx = _ctx(
        highs=[100.0, 104.0, 106.0, 108.0, 110.0],
        lows=[90.0, 95.0, 98.0, 100.0, 101.0],
    )
    mask = price_level.absolute_level_entry_mask({"price": 105.0}, ctx, "short")
    assert mask.tolist() == [False, False, True, False, False]
    assert int(mask.sum()) == 1


def test_no_bar_zero_signal_even_when_bar_zero_is_beyond_level():
    ctx = _ctx(highs=[99.0, 98.0, 97.0], lows=[90.0, 91.0, 92.0])
    long_mask = price_level.absolute_level_entry_mask({"price": 95.0}, ctx, "long")
    assert long_mask.tolist() == [False, False, False]

    ctx_short = _ctx(highs=[110.0, 109.0, 108.0], lows=[100.0, 101.0, 102.0])
    short_mask = price_level.absolute_level_entry_mask({"price": 105.0}, ctx_short, "short")
    assert short_mask.tolist() == [False, False, False]


def test_gap_through_long_level_triggers_once():
    # Bar 2 gaps from above 95 to below it (high 94 < 95) and still triggers once.
    ctx = _ctx(
        highs=[110.0, 108.0, 94.0, 96.0, 99.0],
        lows=[100.0, 99.0, 90.0, 92.0, 95.0],
        opens=[105.0, 104.0, 92.0, 93.0, 96.0],
        closes=[104.0, 103.0, 91.0, 95.0, 98.0],
    )
    mask = price_level.absolute_level_entry_mask({"price": 95.0}, ctx, "long")
    assert mask.tolist() == [False, False, True, False, False]


def test_absolute_stop_and_target_return_exact_price():
    ctx = _ctx(highs=[110.0], lows=[90.0])
    assert price_level.absolute_level_stop_price({"price": 94.25}, ctx, "long") == 94.25
    assert price_level.absolute_level_target_price({"price": 112.75}, ctx, "long") == 112.75


@pytest.mark.parametrize("bad_block", [{}, {"price": None}, {"price": 0}, {"price": -5}, {"price": "95"}, {"price": True}])
@pytest.mark.parametrize("side", ["long", "short"])
def test_bad_or_missing_price_is_rejected(bad_block, side):
    ctx = _ctx(highs=[110.0, 100.0], lows=[100.0, 95.0])
    with pytest.raises(ValueError, match="price"):
        price_level.absolute_level_entry_mask(bad_block, ctx, side)
    with pytest.raises(ValueError, match="price"):
        price_level.absolute_level_stop_price(bad_block, ctx, side)
    with pytest.raises(ValueError, match="price"):
        price_level.absolute_level_target_price(bad_block, ctx, side)


def test_level_relation_long_ordering():
    price_level.validate_level_relation(100.0, 95.0, 110.0, "long")
    price_level.validate_level_relation(100.0, None, 110.0, "long")
    price_level.validate_level_relation(100.0, 95.0, None, "long")
    price_level.validate_level_relation(100.0, None, None, "long")
    with pytest.raises(ValueError, match="stop"):
        price_level.validate_level_relation(100.0, 100.0, 110.0, "long")
    with pytest.raises(ValueError, match="stop"):
        price_level.validate_level_relation(100.0, 105.0, 110.0, "long")
    with pytest.raises(ValueError, match="target"):
        price_level.validate_level_relation(100.0, 95.0, 100.0, "long")


def test_level_relation_short_ordering():
    price_level.validate_level_relation(100.0, 105.0, 90.0, "short")
    price_level.validate_level_relation(100.0, None, 90.0, "short")
    price_level.validate_level_relation(100.0, 105.0, None, "short")
    price_level.validate_level_relation(100.0, None, None, "short")
    with pytest.raises(ValueError, match="stop"):
        price_level.validate_level_relation(100.0, 100.0, 90.0, "short")
    with pytest.raises(ValueError, match="stop"):
        price_level.validate_level_relation(100.0, 95.0, 90.0, "short")
    with pytest.raises(ValueError, match="target"):
        price_level.validate_level_relation(100.0, 105.0, 100.0, "short")


def test_level_relation_side_handling():
    # 'both' skips the directional relation check; unknown sides fail.
    assert price_level.validate_level_relation(100.0, 105.0, 110.0, "both") is None
    with pytest.raises(ValueError, match="side"):
        price_level.validate_level_relation(100.0, 95.0, 110.0, "flat")
