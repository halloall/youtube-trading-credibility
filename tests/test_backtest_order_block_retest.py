"""Synthetic-bar tests for the order-block retest entry block."""

from __future__ import annotations

import numpy as np
import pytest

from backtest.order_block_retest import order_block_retest_mask


def _ctx(bars):
    arr = np.asarray(bars, dtype=np.float64)
    return {
        "open": arr[:, 0],
        "high": arr[:, 1],
        "low": arr[:, 2],
        "close": arr[:, 3],
        "n": len(arr),
    }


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
        (108.0, 110.0, 105.0, 109.0),
        (109.0, 110.0, 108.0, 109.0),
        (109.0, 110.0, 108.0, 109.0),
        (109.0, 110.0, 108.0, 109.0),
    ]


def _short_setup():
    return [
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 101.0, 98.0, 99.0),
        (100.0, 101.0, 98.0, 99.0),
        (95.0, 96.0, 90.0, 94.0),  # swing low at bar 3
        (94.0, 96.0, 91.0, 95.0),
        (95.0, 98.0, 94.0, 97.0),  # last up candle: block [94, 98]
        (93.0, 94.0, 87.0, 88.0),  # breakout close below 90
        (89.0, 95.0, 88.0, 92.0),  # valid retest close inside block
        (92.0, 94.0, 90.0, 93.0),
        (93.0, 94.0, 91.0, 92.0),
    ]


def test_long_entry_triggers_only_on_valid_retest_bar():
    ctx = _ctx(_long_setup())
    mask = order_block_retest_mask(
        {"swing_bars": 2, "lookback": 5, "invalidation_bars": 3}, ctx, "long"
    )
    assert mask.dtype == bool
    assert mask.tolist() == [False] * 7 + [True] + [False] * 4


def test_short_entry_mirrors_long_rule():
    ctx = _ctx(_short_setup())
    mask = order_block_retest_mask(
        {"swing_bars": 2, "lookback": 5, "invalidation_bars": 3}, ctx, "short"
    )
    assert mask.tolist() == [False] * 7 + [True] + [False] * 2


def test_retest_after_invalidation_bars_does_not_signal():
    bars = _long_setup()[:7]
    bars += [
        (112.0, 114.0, 109.0, 113.0),
        (113.0, 114.0, 110.0, 112.0),
        (112.0, 113.0, 109.0, 111.0),
        (111.0, 112.0, 106.0, 108.0),  # valid-looking retest, but window expired
    ]
    mask = order_block_retest_mask(
        {"swing_bars": 2, "lookback": 5, "invalidation_bars": 3}, _ctx(bars), "long"
    )
    assert not mask.any()


def test_close_through_block_skips_day_but_block_stays_valid():
    bars = _long_setup()[:7]
    bars += [
        (111.0, 112.0, 101.0, 102.0),  # closes under block: no signal
        (103.0, 109.0, 103.0, 107.0),  # next valid retest still signals
    ]
    mask = order_block_retest_mask(
        {"swing_bars": 2, "lookback": 5, "invalidation_bars": 3}, _ctx(bars), "long"
    )
    assert bool(mask[7]) is False
    assert bool(mask[8]) is True
    assert int(mask.sum()) == 1


def test_newer_breakout_replaces_old_block():
    bars = [
        (102.0, 105.0, 101.0, 103.0),
        (103.0, 110.0, 102.0, 108.0),  # swing high at bar 1
        (103.0, 104.0, 101.0, 102.0),  # down candle: old block [101, 104]
        (107.0, 112.0, 107.0, 112.0),  # first breakout above 110
        (112.0, 114.0, 106.0, 108.0),  # no retest of old block (low 106 > 104)
        (112.0, 115.0, 111.0, 114.0),  # swing high at bar 5
        (113.0, 114.0, 111.0, 112.0),  # down candle: newer block [111, 114]
        (115.0, 118.0, 114.0, 117.0),  # newer breakout above 115
        (117.0, 117.0, 103.0, 108.0),  # hits old block, closes under newer block
        (108.0, 115.0, 110.0, 113.0),  # valid retest of newer block
    ]
    mask = order_block_retest_mask(
        {"swing_bars": 1, "lookback": 5, "invalidation_bars": 10}, _ctx(bars), "long"
    )
    assert not mask[:8].any()
    assert bool(mask[8]) is False
    assert bool(mask[9]) is True


def test_no_lookahead_truncated_bars_keep_signal():
    bars = _long_setup()
    block = {"swing_bars": 2, "lookback": 5, "invalidation_bars": 3}
    full = order_block_retest_mask(block, _ctx(bars), "long")
    truncated = order_block_retest_mask(block, _ctx(bars[:8]), "long")
    assert full[:8].tolist() == truncated.tolist()
    assert bool(full[7]) is True


@pytest.mark.parametrize(
    "field,value",
    [
        ("swing_bars", 0),
        ("swing_bars", -1),
        ("swing_bars", True),
        ("swing_bars", 1.5),
        ("lookback", 0),
        ("lookback", "5"),
        ("invalidation_bars", 0),
        ("invalidation_bars", None),
        ("invalidation_bars", False),
    ],
)
def test_validation_rejects_invalid_fields(field, value):
    ctx = _ctx(_long_setup()[:4])
    block = {"swing_bars": 2, "lookback": 5, "invalidation_bars": 3}
    block[field] = value
    with pytest.raises(ValueError, match=field):
        order_block_retest_mask(block, ctx, "long")


@pytest.mark.parametrize("field", ["swing_bars", "lookback", "invalidation_bars"])
def test_validation_rejects_missing_field(field):
    ctx = _ctx(_long_setup()[:4])
    block = {"swing_bars": 2, "lookback": 5, "invalidation_bars": 3}
    del block[field]
    with pytest.raises(ValueError, match=field):
        order_block_retest_mask(block, ctx, "long")
