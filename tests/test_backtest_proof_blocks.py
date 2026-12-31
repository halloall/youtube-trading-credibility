"""Hand-made-series tests for the Proof engine blocks (2026-12-31)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest import indicators as ind
from backtest.engine import prepare_context, random_entry_control, simulate_context
from backtest.spec import SpecError, validate_spec

ROOT = Path(__file__).resolve().parents[1]
BASIS = "synthetic proof-block test basis"


def _df(bars, *, freq="D", start="2020-01-01", aux_spy=None):
    idx = pd.date_range(start, periods=len(bars), freq=freq, tz="UTC")
    df = pd.DataFrame(
        {
            "open": [b[0] for b in bars],
            "high": [b[1] for b in bars],
            "low": [b[2] for b in bars],
            "close": [b[3] for b in bars],
            "volume": [100.0] * len(bars),
        },
        index=idx,
    )
    if aux_spy is not None:
        df["aux_SPY_close"] = list(aux_spy)
    return df


def _spec(
    *,
    entry,
    exit_blocks,
    stop,
    target=None,
    timing="next_open",
    side="long",
    timeframe="1d",
):
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic proof-block test",
        "status": "ready",
        "asset": "SPY",
        "venue": "yahoo",
        "timeframe": timeframe,
        "rule_source": "mixed",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": side,
        "entry_timing": timing,
        "entry": [{**b, "basis": b.get("basis", BASIS)} for b in entry],
        "exit": [{**b, "basis": b.get("basis", BASIS)} for b in exit_blocks],
        "stop": {**stop, "basis": stop.get("basis", BASIS)},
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
    return spec


def test_no_stop_holds_to_exit_and_random_control_handles_none():
    bars = [
        (10, 10.2, 9.8, 10),
        (9.5, 9.7, 9.0, 9),
        (8.5, 8.7, 7.8, 8),
        (8.8, 9.4, 8.7, 9),
        (9.8, 10.4, 9.7, 10),
        (10.8, 11.4, 10.7, 11),
    ]
    df = _df(bars)
    spec = _spec(
        entry=[{"block": "close_lowest", "lookback": 3}],
        exit_blocks=[{"block": "time_exit", "bars": 2, "execution": "close"}],
        stop={"block": "none"},
        target={"block": "none"},
    )
    ctx = prepare_context(df, spec)
    out = simulate_context(ctx, 0, len(df))
    trades = out["trades"]
    assert len(trades) == 1
    t = trades[0]
    assert t["exit_reason"] == "time_exit"
    assert t["entry_bar"] == 3 and t["exit_bar"] == 5
    assert t["stop"] is None and t["stop_initial"] is None
    assert t["risk_dollars"] == 0.0
    assert t["stop_distance_frac"] is None
    assert t["r_multiple"] is None
    # No stop: 1x notional sizing (all equity, not 1% risk sizing).
    assert t["size"] == pytest.approx(1000.0 / t["entry"])
    assert t["size"] > 50.0
    rc = random_entry_control(ctx, trades, 0, len(df), out["metrics"], n_runs=5, seed=7)
    assert rc["runs"] == 5
    assert rc["trade_count"] == 1
    assert rc["total_return"]["count"] == 5


def test_parabolic_sar_indicator_entry_stop_and_exit():
    rising = [(10 + i, 11 + i, 9 + i, 10.2 + i) for i in range(12)]
    falling = [(21 - 3 * i, 22 - 3 * i, 17 - 3 * i, 17.5 - 3 * i) for i in range(1, 5)]
    df = _df(rising + falling)
    h = df["high"].to_numpy(float)
    l = df["low"].to_numpy(float)
    c = df["close"].to_numpy(float)
    sar, trend = ind.parabolic_sar(h, l, step=0.02, max_step=0.2)
    assert trend[2:12].tolist() == [1] * 10
    assert np.all(sar[2:12] < l[2:12])
    assert trend[-1] == -1
    assert sar[-1] > c[-1]

    spec = _spec(
        entry=[{"block": "psar", "relation": "below", "step": 0.02, "max_step": 0.2}],
        exit_blocks=[],
        stop={"block": "parabolic_sar", "step": 0.02, "max_step": 0.2},
        target={"block": "none"},
        timing="close_of_bar",
    )
    ctx = prepare_context(df, spec)
    sig = ctx["entry_signals"]["long"]
    assert sig[3] and not sig[-1]
    # A long entry trades with a stop at the SAR level below the entry.
    out = simulate_context(ctx, 0, 8)
    assert out["trades"], "psar entry should trade"
    t = out["trades"][0]
    assert t["stop"] is not None and t["stop"] < t["entry"]
    assert t["exit_reason"] in ("stop_loss", "end_of_data")

    # Explicit psar_exit block exits a long when close falls below SAR.
    exit_spec = _spec(
        entry=[{"block": "always"}],
        exit_blocks=[{"block": "psar_exit", "step": 0.02, "max_step": 0.2}],
        stop={"block": "none"},
        side="long",
        timing="close_of_bar",
    )
    ectx = prepare_context(df, exit_spec)
    by_side = dict(ectx["exit_side_masks"])["psar_exit"]
    assert bool(by_side["long"][-1]) is True
    assert not bool(by_side["long"][5])


def test_body_majority_entry_and_percent_from_entry_stop():
    bars = [
        (10, 10.2, 9.8, 10),
        (10, 10.2, 9.8, 10),
        (10, 10.2, 9.8, 10),
        (9.8, 9.9, 8.9, 9.0),
        (10.0, 10.1, 9.4, 9.6),
        (9.6, 9.8, 9.5, 9.7),
    ]
    df = _df(bars)
    spec = _spec(
        entry=[
            {
                "block": "body_majority",
                "ma_type": "ema",
                "period": 3,
                "relation": "below",
            }
        ],
        exit_blocks=[],
        stop={"block": "percent_from_entry", "pct": 5},
        target={"block": "none"},
    )
    ctx = prepare_context(df, spec)
    sig = ctx["entry_signals"]["long"]
    assert sig[3] and not sig[:3].any() and not sig[4:].any()
    out = simulate_context(ctx, 0, len(df))
    assert len(out["trades"]) == 1
    t = out["trades"][0]
    assert t["entry_bar"] == 4
    assert t["stop"] == pytest.approx(10.0 * 0.95)
    assert t["exit_reason"] == "stop_loss"
    assert t["exit_bar"] == 4


def test_swing_trail_moves_to_breakeven_then_trails_swing_low():
    bars = [
        (9.0, 9.2, 8.8, 9.0),
        (9.1, 11.0, 9.0, 10.8),
        (10.4, 10.5, 10.0, 10.1),
        (10.0, 10.2, 9.5, 9.8),
        (9.7, 9.9, 9.4, 9.6),
        (10.0, 11.5, 9.95, 11.0),
        (11.0, 11.2, 10.6, 10.8),
        (10.8, 11.3, 10.4, 11.2),
        (11.1, 11.4, 10.7, 11.2),
        (11.1, 11.3, 10.0, 10.1),
    ]
    df = _df(bars)
    spec = _spec(
        entry=[{"block": "close_lowest", "lookback": 4}],
        exit_blocks=[],
        stop={"block": "swing_trail", "pct": 5, "pivot": 1},
        target={"block": "none"},
    )
    ctx = prepare_context(df, spec)
    assert np.isfinite(ctx["swing_last_high"][4])
    assert ctx["swing_last_high"][4] == pytest.approx(11.0)
    assert ctx["swing_last_low"][8] == pytest.approx(10.4)
    out = simulate_context(ctx, 0, len(df))
    assert len(out["trades"]) == 1
    t = out["trades"][0]
    assert t["entry_bar"] == 5
    assert t["stop"] == pytest.approx(10.0 * 0.95)
    assert t["exit_bar"] == 9
    assert t["exit_reason"] == "swing_trail_stop"
    # Trailed stop at the confirmed swing low (bar 7 low = 10.4), above entry.
    assert t["exit"] == pytest.approx(10.4)


def test_entry_minus_two_atr_stop_uses_stated_period():
    bars = [(11, 12, 10, 11)] * 22 + [(11, 12, 10, 11), (10, 11.5, 6.5, 7), (7, 8, 6, 7)]
    df = _df(bars, freq="B", start="2020-01-06")  # Monday start
    spec = _spec(
        entry=[{"block": "weekday_filter", "weekday": 0, "op": "is"}],
        exit_blocks=[],
        stop={"block": "entry_minus_atr", "atr_period": 20, "atr_mult": 2, "atr_method": "sma"},
        target={"block": "none"},
    )
    ctx = prepare_context(df, spec)
    assert "atr" in ctx and ctx["atr"] is not None
    assert ctx["atr"][21] == pytest.approx(2.0)
    out = simulate_context(ctx, 0, len(df))
    assert out["trades"]
    t = out["trades"][0]
    assert t["entry_bar"] == 21
    assert t["stop"] == pytest.approx(11.0 - 2.0 * 2.0)
    assert t["exit_reason"] == "stop_loss"
    assert t["exit_bar"] == 23


def test_time_stop_only_exits_at_next_open_after_n_bars():
    bars = [(10 + i * 0.1, 10.2 + i * 0.1, 9.8 + i * 0.1, 10 + i * 0.1) for i in range(14)]
    df = _df(bars, freq="B", start="2020-01-06")  # Monday start
    spec = _spec(
        entry=[{"block": "weekday_filter", "weekday": 0, "op": "is"}],
        exit_blocks=[{"block": "time_exit", "bars": 10, "execution": "next_open"}],
        stop={"block": "none"},
        target={"block": "none"},
    )
    ctx = prepare_context(df, spec)
    out = simulate_context(ctx, 0, 12)
    assert len(out["trades"]) == 1
    t = out["trades"][0]
    assert t["entry_bar"] == 1
    assert t["exit_bar"] == 11
    assert t["exit_reason"] == "time_exit"
    assert t["exit"] == pytest.approx(bars[11][0])
    assert t["stop"] is None


def test_rolling_close_highest_exit_mask_and_next_open_fill():
    df = _df([(5, 5.2, 4.8, 5), (6, 6.2, 5.8, 6), (7, 7.2, 6.8, 7), (8, 8.2, 7.8, 8), (6, 6.2, 5.8, 6)])
    spec = _spec(
        entry=[{"block": "always"}],
        exit_blocks=[{"block": "rolling_close_highest_exit", "lookback": 3, "execution": "next_open"}],
        stop={"block": "none"},
    )
    ctx = prepare_context(df, spec)
    masks = dict(ctx["exit_next_open_masks"])
    assert masks["rolling_close_highest_exit"].tolist() == [False, False, True, True, False]

    bars = [
        (10.0, 10.2, 9.8, 10.0),
        (9.0, 9.2, 8.8, 9.0),
        (8.5, 8.7, 7.8, 8.0),
        (8.8, 9.4, 8.7, 9.0),
        (10.0, 10.2, 9.8, 10.0),
        (11.0, 11.2, 10.8, 11.0),
        (10.0, 10.2, 9.8, 10.0),
    ]
    sdf = _df(bars)
    sspec = _spec(
        entry=[{"block": "close_lowest", "lookback": 2}],
        exit_blocks=[{"block": "rolling_close_highest_exit", "lookback": 3, "execution": "next_open"}],
        stop={"block": "none"},
    )
    sctx = prepare_context(sdf, sspec)
    out = simulate_context(sctx, 0, len(sdf))
    assert out["trades"]
    t = out["trades"][0]
    assert t["entry_bar"] == 2
    assert t["exit_reason"] == "rolling_close_highest_exit"
    assert t["exit_bar"] == 4
    assert t["exit"] == pytest.approx(bars[4][0])


def test_pursuit_open_gap_prior_bar_weekday_and_aux_filters():
    bars = [
        (101, 101.5, 99.5, 100),
        (101, 101.5, 99.5, 100),
        (101, 101.5, 99.5, 100),
        (101, 101.5, 99.5, 100),
        (101, 101.5, 99.5, 100),
        (91, 92, 89.5, 90),
        (95, 99, 94, 97),
        (97, 97.5, 96.5, 97),
    ]
    aux = [100, 100, 100, 100, 100, 99, 99, 99]
    df = _df(bars, freq="B", start="2020-01-06", aux_spy=aux)
    spec = _spec(
        entry=[
            {"block": "open_gap_below", "lookback": 2, "pct": 2},
            {"block": "price_vs_ma", "ma_type": "sma", "period": 5, "relation": "below", "offset": 1},
            {"block": "weekday_filter", "weekday": 4, "op": "is_not"},
            {"block": "aux_asset_down", "asset": "SPY", "lookback": 1},
        ],
        exit_blocks=[{"block": "same_bar_close_exit"}],
        stop={"block": "none"},
        target={"block": "percent_target", "pct": 4},
        timing="open_of_bar",
    )
    ctx = prepare_context(df, spec)
    sig = ctx["entry_signals"]["long"]
    assert sig[6] and not sig[:6].any() and not sig[7]
    out = simulate_context(ctx, 0, len(df))
    assert len(out["trades"]) == 1
    t = out["trades"][0]
    assert t["entry_bar"] == 6 and t["exit_bar"] == 6
    assert t["entry"] == pytest.approx(95.0)
    assert t["exit_reason"] == "target_1"
    assert t["exit"] == pytest.approx(95.0 * 1.04)
    assert t["stop"] is None
    assert t["bars_held"] == 1


def test_close_vs_ma_exit_relation_and_side_specific_rsi():
    df = _df([(10, 10.2, 9.8, 10), (11, 11.2, 10.8, 11), (12, 12.2, 11.8, 12), (8, 8.2, 7.8, 8)])
    rel_spec = _spec(
        entry=[{"block": "always"}],
        exit_blocks=[{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 2, "relation": "auto"}],
        stop={"block": "none"},
        side="both",
    )
    rel_ctx = prepare_context(df, rel_spec)
    auto = dict(rel_ctx["exit_side_masks"])["close_vs_ma_exit"]
    assert bool(auto["long"][2]) is True  # close 12 > SMA2
    assert bool(auto["short"][3]) is True  # close 8 < SMA2

    below_spec = _spec(
        entry=[{"block": "always"}],
        exit_blocks=[{"block": "close_vs_ma_exit", "ma_type": "sma", "period": 2, "relation": "below"}],
        stop={"block": "none"},
    )
    below_ctx = prepare_context(df, below_spec)
    below = dict(below_ctx["exit_side_masks"])["close_vs_ma_exit"]
    assert bool(below["long"][3]) is True
    assert not bool(below["long"][2])

    rsi_df = _df([(c, c + 0.1, c - 0.1, c) for c in [10, 11, 12, 13, 10, 8, 6, 4]])
    rsi_spec = _spec(
        entry=[
            {
                "block": "rsi_threshold",
                "period": 2,
                "op": "<",
                "value": 5,
                "short_op": ">",
                "short_value": 95,
            }
        ],
        exit_blocks=[],
        stop={"block": "none"},
        side="both",
    )
    rsi_ctx = prepare_context(rsi_df, rsi_spec)
    assert bool(rsi_ctx["entry_signals"]["long"][7]) is True
    assert bool(rsi_ctx["entry_signals"]["short"][2]) is True
    assert not bool(rsi_ctx["entry_signals"]["long"][2])


def test_new_blocks_validate_required_parameters():
    with pytest.raises(SpecError):
        validate_spec(
            _spec(
                entry=[{"block": "always"}],
                exit_blocks=[],
                stop={"block": "none"},
                target={"block": "r_ladder", "legs": [{"r_multiple": 1.0, "fraction": 1.0}]},
            )
        )
    with pytest.raises(SpecError):
        validate_spec(
            _spec(entry=[{"block": "always"}], exit_blocks=[], stop={"block": "percent_from_entry"})
        )
    with pytest.raises(SpecError):
        validate_spec(
            _spec(
                entry=[{"block": "always"}],
                exit_blocks=[],
                stop={"block": "entry_minus_atr", "atr_period": 20, "atr_mult": 0},
            )
        )
    with pytest.raises(SpecError):
        validate_spec(
            _spec(
                entry=[{"block": "always"}],
                exit_blocks=[],
                stop={"block": "swing_trail", "pct": 5, "pivot": 0},
            )
        )
