"""Offline tests for the Phase 4 general backtest engine and indicator blocks."""

from __future__ import annotations

import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest import indicators as ind
from backtest.engine import buy_and_hold, prepare_context, run_analysis, simulate_context
from backtest.spec import SpecError, validate_spec


def _df_daily(bars: list[tuple[float, float, float, float]], start: str = "2020-01-01") -> pd.DataFrame:
    idx = pd.date_range(start, periods=len(bars), freq="D", tz="UTC")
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


def _base_spec(**overrides) -> dict:
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic test",
        "status": "ready",
        "asset": "BTC-USD",
        "venue": "binance_btc",
        "timeframe": "1d",
        "rule_source": "mixed",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "always"}],
        "exit": [{"block": "close_in_profit"}],
        "stop": {"block": "signal_bar_extreme"},
        "target": {"block": "none"},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 1000.0,
            "leverage_mode": "spot_1x",
            "max_leverage": 1.0,
        },
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
        "notes": [],
    }
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(spec.get(key), dict):
            spec[key] = {**spec[key], **value}
        else:
            spec[key] = value
    # Every rule block needs a one-line basis; test overrides get a default one.
    for field in ("stop", "target"):
        if isinstance(spec.get(field), dict) and "basis" not in spec[field]:
            spec[field] = {**spec[field], "basis": "synthetic test basis"}
    for field in ("entry", "exit"):
        blocks = spec.get(field)
        if isinstance(blocks, list):
            spec[field] = [
                {**b, "basis": b.get("basis", "synthetic test basis")} if isinstance(b, dict) else b
                for b in blocks
            ]
    return spec


# ---------------------------------------------------------------------------
# Indicator block math
# ---------------------------------------------------------------------------

def test_sma_and_ema_exact_hand_made():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    np.testing.assert_allclose(ind.sma(x, 3), [np.nan, np.nan, 2.0, 3.0, 4.0], equal_nan=True)
    # EMA(3): seed SMA(1,2,3)=2 at index 2; alpha=0.5 -> 3, 4.
    np.testing.assert_allclose(ind.ema(x, 3), [np.nan, np.nan, 2.0, 3.0, 4.0], equal_nan=True)
    assert np.isnan(ind.sma(x, 10)).all()


def test_atr_and_macd_exact_hand_made():
    high = np.array([10.0, 12.0, 13.0])
    low = np.array([8.0, 9.0, 11.0])
    close = np.array([9.0, 11.0, 12.0])
    # TR: 2, max(3, |12-9|=3, |9-9|=0)=3, max(2, |13-11|=2, |11-11|=0)=2.
    np.testing.assert_allclose(ind.true_range(high, low, close), [2.0, 3.0, 2.0])
    np.testing.assert_allclose(ind.atr(high, low, close, 2, "sma"), [np.nan, 2.5, 2.5], equal_nan=True)
    c = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    line, sig, hist = ind.macd(c, fast=2, slow=3, signal=2)
    # EMA2 = [nan,1.5,2.5,3.5,4.5,5.5]; EMA3 = [nan,nan,2,3,4,5].
    np.testing.assert_allclose(line, [np.nan, np.nan, 0.5, 0.5, 0.5, 0.5], equal_nan=True)
    np.testing.assert_allclose(sig, [np.nan, np.nan, np.nan, 0.5, 0.5, 0.5], equal_nan=True)
    np.testing.assert_allclose(hist, [np.nan, np.nan, np.nan, 0.0, 0.0, 0.0], equal_nan=True)


def test_adx_and_stoch_rsi_hand_made_trend():
    # A steady up-trend should give a high ADX once warm.
    up = np.arange(80, dtype=float)
    high = 100.0 + up + 1.0
    low = 100.0 + up - 1.0
    close = 100.0 + up
    adx = ind.adx(high, low, close, 14)
    assert np.isnan(adx[:26]).all()
    assert np.isfinite(adx[26:]).all()
    assert 0.0 <= adx[26:].min() and adx[26:].max() <= 100.0
    assert adx[-1] > 50.0

    # Oscillating hand-made series exercises Stoch RSI bounds and a bullish cross.
    t = np.arange(120, dtype=float)
    wave = 100.0 + 20.0 * np.sin(t / 4.0) + 0.05 * t
    k, d = ind.stoch_rsi(wave, 14, 14, 3, 3)
    finite = np.isfinite(k) & np.isfinite(d)
    assert finite.sum() > 20
    assert 0.0 <= k[finite].min() and k[finite].max() <= 100.0
    assert 0.0 <= d[finite].min() and d[finite].max() <= 100.0
    k_prev = np.r_[np.nan, k[:-1]]
    d_prev = np.r_[np.nan, d[:-1]]
    bullish = finite & (k_prev < 20.0) & (k_prev <= d_prev) & (k > d)
    assert bullish.any()


def test_htf_ema_alignment_is_causal_hand_made():
    idx = pd.date_range("2020-01-01 00:00", periods=8, freq="1h", tz="UTC")
    close = np.arange(1.0, 9.0)
    # 2h buckets: closes 2,4,6,8. EMA(2): first valid at bucket 02:00 = mean(2,4)=3,
    # then 5 at 04:00, 7 at 06:00. Available at bucket end (04:00, 06:00, 08:00).
    out = ind.htf_ema(idx, close, timeframe="2h", period=2, bar_delta="1h")
    np.testing.assert_allclose(out, [np.nan, np.nan, np.nan, 3.0, 3.0, 5.0, 5.0, 7.0], equal_nan=True)


# ---------------------------------------------------------------------------
# Engine rules and known-answer synthetic run
# ---------------------------------------------------------------------------

def test_tiny_synthetic_run_known_answer():
    bars = [
        (100.0, 105.0, 99.0, 100.0),   # bar 0
        (100.0, 110.0, 95.0, 98.0),    # bar 1: outside bar + close < prior low -> long signal
        (98.0, 102.0, 97.0, 101.0),    # bar 2: entry at open 98; stop bar1 low=95; close 101 > entry -> exit
        (101.0, 102.0, 100.0, 101.5),  # bar 3: no signal
        (101.5, 103.0, 101.0, 101.0),  # bar 4: no signal
    ]
    df = _df_daily(bars)
    spec = _base_spec(
        entry=[{"block": "outside_bar"}, {"block": "close_beyond_prev_extreme", "mode": "reversal"}],
        stop={"block": "signal_bar_extreme"},
        exit=[{"block": "close_in_profit"}],
        target={"block": "none"},
        sizing={"risk_pct": 1.0, "initial_equity": 1000.0, "max_leverage": 1.0},
        costs={"fee_rate": 0.0, "slippage_ticks": 0},
    )
    result = run_analysis(df, spec, random_runs=10, seed=1)
    m = result["metrics"]
    assert m["trades"] == 1
    assert m["wins"] == 1
    assert m["win_rate"] == 1.0
    assert m["profit_factor"] is None  # no losing trades
    assert m["expectancy_R"] == pytest.approx(1.0)
    assert m["total_return"] == pytest.approx(0.01)
    assert m["max_drawdown"] == pytest.approx(0.0)
    assert m["avg_hold_bars"] == pytest.approx(1.0)
    assert m["exposure"] == pytest.approx(1.0 / 5.0)
    t = result["trades"][0]
    assert t["entry_bar"] == 2 and t["exit_bar"] == 2
    assert t["entry"] == pytest.approx(98.0)
    assert t["stop"] == pytest.approx(95.0)
    assert t["exit"] == pytest.approx(101.0)
    assert t["exit_reason"] == "close_in_profit"
    assert t["size"] == pytest.approx(10.0 / 3.0)
    assert t["pnl"] == pytest.approx(10.0)
    assert t["r_multiple"] == pytest.approx(1.0)
    bench = result["benchmark"]
    assert bench["total_return"] == pytest.approx(0.01)  # buy 100 at bar0 open, mark 101 at bar4 close
    assert bench["max_drawdown"] == pytest.approx(0.02)  # 100 -> 98 close
    # Walk-forward is 70/30 over 5 daily bars: 3 bars IS, 2 bars OOS.
    assert result["walk_forward"]["in_sample"]["metrics"]["trades"] == 1
    assert result["walk_forward"]["out_of_sample"]["metrics"]["trades"] == 0
    assert len(result["yearly"]) == 1 and result["yearly"][0]["year"] == 2020


def test_no_lookahead_shift_series_one_bar_shifts_trades():
    bars = [
        (100.0, 105.0, 99.0, 100.0),
        (100.0, 106.0, 98.0, 101.0),    # outside but close not below prior low
        (101.0, 108.0, 97.0, 97.5),     # outside + close < prior low -> long signal
        (97.5, 101.0, 97.0, 100.0),     # entry open 97.5, close 100 -> profit exit
        (100.0, 102.0, 99.0, 101.0),
        (101.0, 103.0, 100.0, 102.0),
        (102.0, 104.0, 101.0, 103.0),
        (103.0, 105.0, 102.0, 104.0),
    ]
    df = _df_daily(bars)
    spec = _base_spec(
        entry=[{"block": "outside_bar"}, {"block": "close_beyond_prev_extreme", "mode": "reversal"}],
        exit=[{"block": "close_in_profit"}],
        stop={"block": "signal_bar_extreme"},
        target={"block": "none"},
    )
    ctx_a = prepare_context(df, spec)
    res_a = simulate_context(ctx_a, 0, len(df))
    trades_a = res_a["trades"]
    assert len(trades_a) == 1

    # Shift every original bar value one index forward and prepend a duplicate of
    # bar 0. If any rule peeks at future bars, trade bars/prices would not shift
    # in lockstep; with causal rules all fields shift by exactly one index.
    shifted_idx = [df.index[0] - pd.Timedelta(days=1)] + list(df.index)
    rest = {col: [df.iloc[0][col]] + list(df[col].values) for col in df.columns}
    df_shifted = pd.DataFrame(rest, index=shifted_idx)
    df_shifted.index = pd.DatetimeIndex(df_shifted.index)
    ctx_b = prepare_context(df_shifted, spec)
    res_b = simulate_context(ctx_b, 0, len(df_shifted))
    trades_b = res_b["trades"]
    assert len(trades_b) == len(trades_a)
    for a, b in zip(trades_a, trades_b):
        assert b["signal_bar"] == a["signal_bar"] + 1
        assert b["entry_bar"] == a["entry_bar"] + 1
        assert b["exit_bar"] == a["exit_bar"] + 1
        assert b["entry"] == pytest.approx(a["entry"])
        assert b["exit"] == pytest.approx(a["exit"])
        assert b["stop"] == pytest.approx(a["stop"])
        assert b["pnl"] == pytest.approx(a["pnl"])
        assert b["r_multiple"] == pytest.approx(a["r_multiple"])
        assert b["exit_reason"] == a["exit_reason"]


def test_same_bar_stop_and_target_assumes_stop():
    # Signal at bar0 close -> entry at bar1 open 100; stop=bar0 low=99,
    # 1R target=101. Bar1 hits both high 102 >= 101 and low 98 <= 99.
    bars = [
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 102.0, 98.0, 100.5),
    ]
    df = _df_daily(bars)
    spec = _base_spec(
        entry=[{"block": "always"}],
        exit=[],
        stop={"block": "signal_bar_extreme"},
        target={"block": "r_ladder", "breakeven_after_first": False, "legs": [{"r_multiple": 1.0, "fraction": 1.0}]},
        costs={"fee_rate": 0.0, "slippage_ticks": 0},
    )
    ctx = prepare_context(df, spec)
    res = simulate_context(ctx, 0, len(df))
    trades = res["trades"]
    assert len(trades) == 1
    t = trades[0]
    assert t["exit_reason"] == "stop_loss"
    assert t["exit"] == pytest.approx(99.0)
    assert t["exit"] != pytest.approx(101.0)
    assert t["r_multiple"] == pytest.approx(-1.0)

    # If only the target is hit, the target fills instead.
    bars_target = [
        (100.0, 101.0, 99.0, 100.0),
        (100.0, 102.0, 99.5, 101.0),
    ]
    ctx2 = prepare_context(_df_daily(bars_target), spec)
    t2 = simulate_context(ctx2, 0, len(bars_target))["trades"][0]
    assert t2["exit_reason"] == "target_1"
    assert t2["exit"] == pytest.approx(101.0)
    assert t2["r_multiple"] == pytest.approx(1.0)


def test_qullamaggie_breakout_validate_and_manage_exit():
    # Build 60 rising days (>=30% leg), then a 20-day base with higher lows and
    # narrowing ranges, then a breakout above the base high.
    bars: list[tuple[float, float, float, float]] = []
    price = 100.0
    for _ in range(70):
        bars.append((price, price + 1.0, price - 1.0, price + 0.8))
        price += 1.0
    base_top = price + 4.5
    for k in range(20):
        half = k // 10
        low = price - 3.0 + 0.1 * (k % 10) + (0.5 if half else 0.0)
        high = price + (4.0 - 0.1 * (k % 10) if half == 0 else 3.0 - 0.1 * (k % 10))
        bars.append((low + 1.0, high, low, (low + high) / 2.0))
    breakout = (price - 1.0, base_top + 1.0, price + 2.0, base_top)
    bars.append(breakout)
    # Entry day, then five quiet days inside the base, then a close below MA10.
    bars.append((base_top, base_top + 0.5, base_top - 1.0, base_top + 0.2))
    for _ in range(4):
        bars.append((base_top + 0.2, base_top + 0.8, base_top - 0.5, base_top + 0.4))
    bars.append((base_top + 0.4, base_top + 0.5, base_top - 2.0, base_top - 1.5))
    bars.append((base_top - 1.5, base_top - 1.3, base_top - 3.0, base_top - 2.5))
    bars.append((base_top - 2.5, base_top - 2.0, base_top - 4.0, base_top - 3.5))
    df = _df_daily(bars)
    spec = _base_spec(
        venue="yahoo",
        asset="TSLA",
        timeframe="1d",
        side="long",
        entry_timing="next_open",
        entry=[{
            "block": "qullamaggie_breakout",
            "gain_lookback": 60,
            "base_days": 20,
            "min_gain": 0.30,
            "ma_period": 20,
        }],
        exit=[{
            "block": "qullamaggie_manage",
            "partial_after_bars": 5,
            "partial_fraction": 0.5,
            "trail_ma_period": 10,
            "breakeven": True,
        }],
        stop={"block": "signal_bar_extreme", "adr_period": 20, "max_adr_multiple": 1.0},
        target={"block": "none"},
        sizing={"leverage_mode": "no_leverage", "risk_pct": 1.0, "initial_equity": 1000.0, "max_leverage": 1.0},
        costs={"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
    )
    ctx = prepare_context(df, spec)
    res = simulate_context(ctx, 0, len(df))
    trades = res["trades"]
    assert trades, "expected the synthetic breakout to trigger a trade"
    t = trades[0]
    assert t["entry_bar"] == len(bars) - 8
    assert t["stop"] == pytest.approx(breakout[2])
    assert any(e["reason"] == "partial_after_days" for e in t["exits"])
    assert any(e["reason"] in ("ma_trail_exit", "breakeven_stop", "end_of_data") for e in t["exits"])
    assert t["exit_reason"] in ("ma_trail_exit", "breakeven_stop", "end_of_data")


def test_fee_math_known_answer():
    bars = [
        (100.0, 101.0, 99.0, 100.0),  # signal bar; stop = 99
        (100.0, 101.5, 99.5, 101.0),  # entry open 100; close 101 > entry -> exit at close
    ]
    df = _df_daily(bars)
    spec = _base_spec(
        entry=[{"block": "always"}],
        exit=[{"block": "close_in_profit"}],
        stop={"block": "signal_bar_extreme"},
        target={"block": "none"},
        sizing={"risk_pct": 1.0, "initial_equity": 1000.0, "max_leverage": 1.0},
        costs={"fee_rate": 0.001, "slippage_ticks": 0, "tick_size": 0.01},
    )
    res = simulate_context(prepare_context(df, spec), 0, len(df))
    t = res["trades"][0]
    # risk $10 / stop distance $1 = 10 shares; notional $1000 = 1x cap.
    assert t["size"] == pytest.approx(10.0)
    # gross 10 * (101 - 100) = 10; fees 0.001*10*100 + 0.001*10*101 = 2.01.
    assert t["fees"] == pytest.approx(2.01)
    assert t["pnl"] == pytest.approx(7.99)
    assert t["pnl_pct"] == pytest.approx(100.0 * 7.99 / 1000.0)
    assert t["r_multiple"] == pytest.approx(7.99 / 10.0)
    assert res["metrics"]["final_equity"] == pytest.approx(1007.99)
    assert res["metrics"]["total_return"] == pytest.approx(0.00799)


# ---------------------------------------------------------------------------
# Spec validation errors
# ---------------------------------------------------------------------------

def test_spec_validation_errors():
    valid = _base_spec()
    validate_spec(copy.deepcopy(valid))

    with pytest.raises(SpecError, match="claim_id"):
        bad = _base_spec(claim_id="not-a-claim")
        validate_spec(bad)
    with pytest.raises(SpecError, match="missing required field: costs"):
        bad = _base_spec()
        bad.pop("costs")
        validate_spec(bad)
    with pytest.raises(SpecError, match="side must be"):
        validate_spec(_base_spec(side="up"))
    with pytest.raises(SpecError, match="unknown entry block"):
        validate_spec(_base_spec(entry=[{"block": "magic_indicator"}]))
    with pytest.raises(SpecError, match="unknown exit block"):
        validate_spec(_base_spec(exit=[{"block": "moon_exit"}]))
    with pytest.raises(SpecError, match="blocked_reason"):
        validate_spec(_base_spec(status="blocked"))
    with pytest.raises(SpecError, match="fractions must sum to 1.0"):
        validate_spec(
            _base_spec(
                target={
                    "block": "r_ladder",
                    "breakeven_after_first": False,
                    "legs": [{"r_multiple": 1.0, "fraction": 0.4}, {"r_multiple": 2.0, "fraction": 0.4}],
                }
            )
        )
    with pytest.raises(SpecError, match="strictly increasing"):
        validate_spec(
            _base_spec(
                target={
                    "block": "r_ladder",
                    "breakeven_after_first": False,
                    "legs": [{"r_multiple": 2.0, "fraction": 0.5}, {"r_multiple": 1.0, "fraction": 0.5}],
                }
            )
        )
    with pytest.raises(SpecError, match="max_leverage"):
        validate_spec(_base_spec(sizing={"max_leverage": 2.0}))
    with pytest.raises(SpecError, match="no_leverage"):
        validate_spec(_base_spec(venue="yahoo", asset="TSLA", leverage_mode="spot_1x"))
    with pytest.raises(SpecError, match="yahoo venue supports only"):
        validate_spec(_base_spec(venue="yahoo", asset="TSLA", timeframe="1h", sizing={"leverage_mode": "no_leverage"}))

    with pytest.raises(SpecError, match="rule_source"):
        bad = _base_spec()
        bad.pop("rule_source")
        validate_spec(bad)
    with pytest.raises(SpecError, match="basis"):
        bad = _base_spec(entry=[{"block": "always"}])
        bad["entry"][0].pop("basis")
        validate_spec(bad)
    with pytest.raises(SpecError, match="needed_data"):
        validate_spec(
            _base_spec(
                status="blocked",
                blocked_reason="missing NQ data",
                blocker="data",
            )
        )

    blocked = _base_spec(status="blocked", blocked_reason="missing order-flow data")
    blocked.pop("costs")
    out = validate_spec(blocked)
    assert out["status"] == "blocked"
    assert out["blocked_reason"] == "missing order-flow data"
