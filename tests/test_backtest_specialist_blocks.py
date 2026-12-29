"""Unit tests for the specialist blocks added for the blocked-queue pass."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest import engine, indicators as ind
from backtest.spec import SpecError, validate_spec


def _df(closes, *, highs=None, lows=None, freq="D", start="2024-01-01"):
    n = len(closes)
    idx = pd.date_range(start, periods=n, freq=freq, tz="UTC")
    closes = np.asarray(closes, dtype=float)
    highs = np.asarray(highs if highs is not None else closes + 1.0, dtype=float)
    lows = np.asarray(lows if lows is not None else closes - 1.0, dtype=float)
    return pd.DataFrame(
        {
            "open": closes,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": np.full(n, 100.0),
        },
        index=idx,
    )


def _spec(entry, exit_blocks, *, side="long", stop=None, timing="close_of_bar"):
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
            "side": side,
            "entry_timing": timing,
            "entry": [{**b, "basis": "test"} for b in entry],
            "exit": [{**b, "basis": "test"} for b in exit_blocks],
            "stop": stop or {"block": "signal_bar_extreme", "basis": "test"},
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


def test_calendar_last_n_trading_day_entry_and_next_month_exit():
    closes = np.arange(100.0, 100.0 + 130.0, 1.0)
    df = _df(closes, lows=closes - 5.0, freq="B")
    spec = _spec(
        [{"block": "calendar_entry", "rule": "nth_last_trading_day", "month": "any", "nth": 5}],
        [{"block": "calendar_exit", "rule": "nth_trading_day", "month": "any", "nth": 3}],
    )
    ctx = engine.prepare_context(df, spec)
    out = engine.simulate_context(ctx, 0, len(df))
    trades = out["trades"]
    assert trades, "expected monthly calendar trades"
    assert trades[0]["entry_ts"][:10] == "2024-01-25"
    assert trades[0]["exit_ts"][:10] == "2024-02-05"
    assert trades[1]["entry_ts"][:10] == "2024-02-23"
    assert trades[1]["exit_ts"][:10] == "2024-03-05"

    # Backward-compatible integer month still matches only that month.
    spec_jan = _spec(
        [{"block": "calendar_entry", "rule": "nth_trading_day", "month": 1, "nth": 2}],
        [{"block": "calendar_exit", "rule": "nth_trading_day", "month": 1, "nth": 4}],
    )
    ctx_jan = engine.prepare_context(df, spec_jan)
    assert ctx_jan["entry_signals"]["long"][:31].sum() == 1
    assert ctx_jan["entry_signals"]["long"][31:].sum() == 0


def test_calendar_validation_rejects_bad_nth_last():
    base = {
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
        "entry": [
            {
                "block": "calendar_entry",
                "rule": "nth_last_trading_day",
                "month": "any",
                "nth": 5,
                "basis": "test",
            }
        ],
        "exit": [
            {"block": "calendar_exit", "rule": "nth_trading_day", "month": "any", "nth": 3, "basis": "test"}
        ],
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
    validate_spec(base)
    bad = {**base, "entry": [dict(base["entry"][0], month=13)]}
    with pytest.raises(SpecError):
        validate_spec(bad)
    bad_rule = {**base, "entry": [dict(base["entry"][0], rule="nth_weekday", month="any", weekday=0)]}
    with pytest.raises(SpecError):
        validate_spec(bad_rule)


def test_two_leg_sequential_position_records_separate_legs():
    closes = np.full(220, 100.0)
    closes[::2] += 1.0
    df = _df(closes, freq="B")
    spec = _spec(
        [
            {
                "block": "sequential_legs",
                "legs": [
                    {
                        "side": "short",
                        "entry": {"block": "futures_expiration_entry", "exchange": "WTI", "offset": -1},
                        "exit": {"block": "futures_expiration_exit", "exchange": "WTI", "offset": 1},
                    },
                    {
                        "side": "long",
                        "entry": {"block": "after_previous_exit"},
                        "exit": {"block": "time_exit", "bars": 1},
                    },
                ],
            }
        ],
        [{"block": "sequential_legs_exit"}],
        side="both",
        stop={"block": "sequence_none", "basis": "test"},
    )
    ctx = engine.prepare_context(df, spec)
    out = engine.simulate_context(ctx, 0, len(df))
    trades = out["trades"]
    leg1 = [t for t in trades if t["leg"] == "leg1"]
    leg2 = [t for t in trades if t["leg"] == "leg2"]
    assert leg1 and len(leg1) == len(leg2)
    assert all(t["side"] == "short" for t in leg1)
    assert all(t["side"] == "long" for t in leg2)
    # Each leg-2 entry is the same close where the matching leg-1 exits.
    for a, b in zip(leg1, leg2):
        assert b["entry_bar"] == a["exit_bar"]
        assert b["entry_ts"] == a["exit_ts"]
        assert b["exit_bar"] == b["entry_bar"] + 1
    assert leg1[0]["exit_reason"] == "event_exit"
    assert leg2[0]["exit_reason"] == "time_exit"
    summary = engine._sequential_leg_summary(trades)
    assert summary["leg1"]["trades"] == len(leg1)
    assert summary["leg2"]["trades"] == len(leg2)
    assert summary["leg1"]["profit_factor"] is not None
    assert summary["leg2"]["compounded_return"] is not None


def test_hma_definition_and_trend_masks():
    values = np.arange(1.0, 21.0)
    period = 6
    half = period // 2
    sqrt_p = int(round(period**0.5))
    expected = ind.wma(2.0 * ind.wma(values, half) - ind.wma(values, period), sqrt_p)
    np.testing.assert_allclose(ind.hma(values, period), expected, equal_nan=True)
    assert np.isnan(ind.hma(values, period)[: period - 1]).all()
    assert np.isfinite(ind.hma(values, period)[-1])

    up = _df(np.arange(10.0, 60.0))
    ctx = engine.prepare_context(
        up, _spec([{"block": "hma_trend", "period": 5, "relation": "rising"}], [])
    )
    sig = ctx["entry_signals"]["long"]
    assert sig[10] and not sig[:5].any()

    down = _df(np.arange(60.0, 10.0, -1.0))
    ctx = engine.prepare_context(
        down,
        _spec(
            [{"block": "always"}],
            [{"block": "hma_exit", "period": 5, "relation": "falling"}],
        ),
    )
    assert dict(ctx["exit_event_masks"])["hma_exit"].any()


def test_macd_hist_hook_entry_and_exit_masks():
    closes = [
        10, 11, 12, 14, 17, 21, 26, 31, 35, 37, 37, 35, 32, 29, 27, 26,
        27, 30, 34, 39, 45, 50, 53, 54, 53, 50, 46, 42, 40, 41, 44, 48,
    ]
    ctx = engine.prepare_context(
        _df(closes),
        _spec(
            [
                {
                    "block": "macd_hist_hook",
                    "fast": 2,
                    "slow": 5,
                    "signal": 2,
                    "pullback_bars": 1,
                    "line_side": "any",
                }
            ],
            [],
        ),
    )
    assert ctx["entry_signals"]["long"].any()

    ctx_exit = engine.prepare_context(
        _df(closes),
        _spec(
            [{"block": "always"}],
            [
                {
                    "block": "macd_hist_hook_exit",
                    "fast": 2,
                    "slow": 5,
                    "signal": 2,
                    "pullback_bars": 1,
                    "direction": "bearish",
                }
            ],
        ),
    )
    assert dict(ctx_exit["exit_event_masks"])["macd_hist_hook_exit"].any()


def test_rsi_divergence_pivots_bullish_and_bearish():
    bull_closes = [
        99.71, 99.79, 98.95, 98.43, 98.42, 96.94, 97.24, 97.13, 95.95, 93.55,
        94.06, 93.76, 93.23, 93.00, 94.81, 94.76, 94.85, 93.36, 95.01, 95.93,
        97.00, 97.04, 97.96, 98.33, 98.94, 98.79, 97.32, 98.35, 96.41, 96.17,
        95.97, 94.92, 95.54, 95.34, 94.90, 95.42, 94.94, 96.33, 96.68, 96.21,
        94.27, 92.96, 94.04, 93.99, 93.71, 95.35, 94.07, 93.49, 93.01, 93.60,
    ]
    closes = np.asarray(bull_closes, dtype=float)
    df = _df(closes, highs=closes + 0.5, lows=closes - 0.5)
    ctx = engine.prepare_context(
        df,
        _spec(
            [{"block": "rsi_divergence", "rsi_period": 3, "lookback": 2, "direction": "bullish"}],
            [],
        ),
    )
    assert ctx["entry_signals"]["long"].any()
    # Confirmed bullish divergence appears after the second pivot, not before.
    assert not ctx["entry_signals"]["long"][:2].any()

    bear_closes = np.asarray(
        [
            99.34, 98.72, 97.12, 97.85, 98.65, 98.18, 98.34, 97.05, 96.58, 97.95,
            98.09, 100.40, 99.61, 100.19, 100.00, 100.56, 100.56, 99.99, 99.13, 102.19,
            102.12, 100.10, 99.45, 100.13, 99.63, 100.99, 101.99, 101.84, 101.37, 100.36,
            99.66, 98.19, 99.39, 100.98, 99.73, 98.55, 96.78, 95.81, 92.71, 91.57,
            92.86, 92.52, 93.37, 92.88, 94.64, 94.84, 94.46, 97.01, 96.69, 95.47,
        ],
        dtype=float,
    )
    mask = engine._rsi_divergence_mask(
        {"rsi_period": 3, "lookback": 2},
        {"n": len(bear_closes), "close": bear_closes, "high": bear_closes + 0.5, "low": bear_closes - 0.5},
        "bearish",
    )
    assert mask.any()

    ctx_exit = engine.prepare_context(
        _df(bear_closes, highs=bear_closes + 0.5, lows=bear_closes - 0.5),
        _spec(
            [{"block": "always"}],
            [{"block": "rsi_divergence_exit", "rsi_period": 3, "lookback": 2, "direction": "bearish"}],
        ),
    )
    assert dict(ctx_exit["exit_event_masks"])["rsi_divergence_exit"].any()


def test_new_blocks_require_explicit_parameters():
    with pytest.raises(SpecError, match="period"):
        _spec([{"block": "hma_trend", "relation": "above"}], [])
    with pytest.raises(SpecError, match="pullback_bars|fast"):
        _spec([{"block": "macd_hist_hook", "slow": 26, "signal": 9}], [])
    with pytest.raises(SpecError, match="lookback"):
        _spec([{"block": "rsi_divergence", "rsi_period": 14}], [])
    with pytest.raises(SpecError):
        _spec([{"block": "hma_trend", "period": 9, "relation": "above"}], [{"block": "hma_exit", "period": 9}])
        _spec(
            [
                {
                    "block": "sequential_legs",
                    "legs": [
                        {
                            "side": "short",
                            "entry": {"block": "futures_expiration_entry", "exchange": "WTI", "offset": -1},
                            "exit": {"block": "futures_expiration_exit", "exchange": "WTI", "offset": 1},
                        }
                    ],
                }
            ],
            [{"block": "sequential_legs_exit"}],
            side="both",
            stop={"block": "sequence_none", "basis": "test"},
        )
