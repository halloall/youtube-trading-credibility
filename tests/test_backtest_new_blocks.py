"""Hand-made-series tests for the new indicator and entry blocks."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from backtest import indicators as ind
from backtest.engine import run_analysis
from backtest.runner import build_result
from backtest.spec import SpecError, validate_spec

ROOT = Path(__file__).resolve().parents[1]


def _load_run_all():
    path = ROOT / "scripts" / "backtest" / "run_all.py"
    spec = importlib.util.spec_from_file_location("run_all", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.run_all


run_all = _load_run_all()


def _df_daily(bars, start="2020-01-01"):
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


def _base_spec(**overrides):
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


def test_new_indicator_helpers_hand_made():
    x = np.array([5.0, 4.0, 3.0, 2.0, 3.0, 4.0, 5.0])
    np.testing.assert_allclose(ind.ma_series(x, 2, "sma"), [np.nan, 4.5, 3.5, 2.5, 2.5, 3.5, 4.5], equal_nan=True)
    cross = ind.ma_cross_signal(x, 2, 3, "sma", "bullish")
    assert cross.dtype == bool
    assert cross[5] and not cross[:5].any()
    bear = ind.ma_cross_signal(x, 2, 3, "sma", "bearish")
    assert not bear[5]

    y = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    np.testing.assert_allclose(ind.ma_series(y, 3, "ema"), [np.nan, np.nan, 2.0, 3.0, 4.0], equal_nan=True)
    above = ind.price_vs_ma_signal(y, 3, "sma", "above")
    assert above.tolist() == [False, False, True, True, True]
    z = np.array([5.0, 4.0, 3.0, 4.0, 5.0])
    cross_above = ind.price_vs_ma_signal(z, 3, "sma", "cross_above")
    assert cross_above.tolist() == [False, False, False, True, False]

    rsi = ind.rsi(y, 2)
    np.testing.assert_allclose(
        ind.rsi_threshold_signal(y, 2, ">", 70.0), np.isfinite(rsi) & (rsi > 70.0)
    )
    series = np.array([10.0, 9.0, 8.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0])
    r = ind.rsi(series, 2)
    np.testing.assert_allclose(
        ind.rsi_cross_signal(series, 2, 50.0, "bullish"),
        np.isfinite(r) & np.isfinite(np.r_[np.nan, r[:-1]]) & (np.r_[np.nan, r[:-1]] <= 50.0) & (r > 50.0),
    )

    up = np.arange(1.0, 30.0)
    ribbon = ind.ema_ribbon_signal(up, [3, 5, 8], "bullish")
    assert ribbon[-1] and not ribbon[:7].any()
    filt = ind.ema_filter_signal(y, 3, "above")
    assert filt.tolist() == [False, False, True, True, True]


def test_swing_pivots_and_nearest_levels_hand_made():
    high = np.array([1.0, 2.0, 5.0, 2.0, 1.0, 2.0, 6.0, 2.0, 1.0, 1.0])
    low = np.array([1.0, 0.8, 1.0, 0.5, 0.7, 1.2, 1.5, 1.0, 0.4, 0.9])
    ph, pl = ind.swing_pivots(high, low, left=1, right=1)
    assert np.flatnonzero(ph).tolist() == [2, 6]
    assert 3 in np.flatnonzero(pl).tolist() or 8 in np.flatnonzero(pl).tolist()
    support, resistance = ind.nearest_swing_levels(high, low, lookback=10, left=1, right=1)
    assert np.isfinite(resistance[6]) and resistance[6] == pytest.approx(5.0)
    assert np.isfinite(support[8]) and support[8] == pytest.approx(0.5)


def test_breakout_entry_hand_made():
    bars = [
        (9.0, 10.0, 8.0, 9.0),
        (9.0, 11.0, 8.5, 10.0),
        (10.0, 12.0, 9.5, 11.0),
        (11.0, 13.0, 10.5, 12.8),  # close 12.8 > prior 3-bar high 12
        (12.8, 14.0, 12.5, 14.0),
    ]
    spec = _base_spec(entry=[{"block": "breakout", "lookback": 3, "level": "high"}])
    result = run_analysis(_df_daily(bars), spec, random_runs=5, seed=1)
    assert result["metrics"]["trades"] == 1
    t = result["trades"][0]
    assert t["entry_bar"] == 4 and t["entry"] == pytest.approx(12.8)
    assert t["stop"] == pytest.approx(10.5)


def test_pullback_to_ma_entry_hand_made():
    bars = [
        (10.0, 10.5, 9.8, 10.0),
        (10.0, 10.5, 9.8, 10.0),
        (10.0, 10.5, 9.8, 10.0),
        (10.0, 10.8, 9.7, 10.5),  # low 9.7 <= SMA3 10.0, close 10.5 > 10.0
        (10.5, 11.2, 10.7, 11.0),  # low 10.7 > SMA3 10.5, no repeat signal
    ]
    spec = _base_spec(
        entry=[{"block": "pullback", "target": "ma", "ma_type": "sma", "ma_period": 3, "lookback": 5}]
    )
    result = run_analysis(_df_daily(bars), spec, random_runs=5, seed=1)
    assert result["metrics"]["trades"] == 1
    assert result["trades"][0]["entry_bar"] == 4


def test_price_action_engulfing_and_close_beyond_range_hand_made():
    bars = [
        (10.0, 10.2, 9.0, 9.1),
        (8.8, 10.8, 8.7, 10.6),  # bullish engulfing of prior bearish bar
        (10.6, 11.2, 10.4, 11.0),
    ]
    eng = _base_spec(entry=[{"block": "price_action", "pattern": "engulfing"}])
    res = run_analysis(_df_daily(bars), eng, random_runs=5, seed=1)
    assert res["metrics"]["trades"] == 1
    assert res["trades"][0]["entry_bar"] == 2

    bars2 = [
        (9.0, 10.0, 8.5, 9.5),
        (9.6, 10.3, 9.4, 10.1),  # close 10.1 > prior high 10.0
        (10.1, 10.8, 10.0, 10.7),
    ]
    beyond = _base_spec(entry=[{"block": "price_action", "pattern": "close_beyond_range"}])
    res2 = run_analysis(_df_daily(bars2), beyond, random_runs=5, seed=1)
    assert res2["metrics"]["trades"] == 1
    assert res2["trades"][0]["entry_bar"] == 2


def test_support_resistance_entry_hand_made():
    bars = [
        (9.0, 10.0, 8.5, 9.5),
        (9.5, 11.5, 9.3, 11.0),
        (11.0, 11.0, 10.5, 10.8),
        (10.5, 10.6, 9.0, 9.2),
        (9.0, 9.2, 8.0, 8.2),
        (8.5, 10.3, 8.4, 10.2),
        (10.2, 11.9, 10.5, 11.7),  # close 11.7 > pivot high 11.5, prior close 10.2 <= 11.5
        (11.7, 12.2, 11.5, 12.0),
    ]
    # Pivot high at bar 1 (11.5, left=1 right=1) is the nearest resistance for bar 6.
    spec = _base_spec(
        entry=[
            {
                "block": "support_resistance",
                "lookback": 10,
                "pivot_left": 1,
                "pivot_right": 1,
                "level": "resistance",
                "mode": "breakout",
            }
        ]
    )
    res = run_analysis(_df_daily(bars), spec, random_runs=5, seed=1)
    assert res["metrics"]["trades"] == 1
    assert res["trades"][0]["entry_bar"] == 7


def test_ema_exit_and_swing_level_target_hand_made():
    bars = [
        (9.0, 10.0, 8.8, 9.0),
        (9.0, 11.0, 8.9, 10.0),
        (10.0, 12.0, 9.5, 11.0),
        (11.0, 13.0, 10.5, 12.8),  # breakout
        (12.8, 13.2, 11.5, 13.0),
        (13.0, 13.1, 11.0, 11.2),  # closes below EMA(2)
        (11.2, 11.5, 10.5, 10.8),
    ]
    spec = _base_spec(
        entry=[{"block": "breakout", "lookback": 3, "level": "high"}],
        exit=[{"block": "ema_exit", "ma_type": "ema", "period": 2, "relation": "below"}],
        target={"block": "none"},
    )
    res = run_analysis(_df_daily(bars), spec, random_runs=5, seed=1)
    assert res["metrics"]["trades"] == 1
    assert res["trades"][0]["exit_reason"] == "ema_exit"


def test_validator_requires_basis_and_rejects_bad_new_block_params():
    bad = _base_spec(entry=[{"block": "breakout", "lookback": 20, "level": "high"}])
    bad["entry"][0].pop("basis")
    with pytest.raises(SpecError, match="basis"):
        validate_spec(bad)
    bad2 = _base_spec(entry=[{"block": "rsi_threshold", "period": 14, "op": ">", "value": 120}])
    with pytest.raises(SpecError):
        validate_spec(bad2)
    bad3 = _base_spec(entry=[{"block": "ma_cross", "fast_period": 20, "slow_period": 10}])
    with pytest.raises(SpecError):
        validate_spec(bad3)
    good = _base_spec(
        entry=[
            {"block": "ma_cross", "ma_type": "ema", "fast_period": 5, "slow_period": 20},
            {"block": "ema_ribbon", "periods": [10, 20, 50]},
            {"block": "breakout", "lookback": 20, "level": "high"},
        ],
        exit=[{"block": "ema_exit", "period": 9}],
        target={"block": "swing_level", "level": "high", "lookback": 20, "pivot": 2},
    )
    validate_spec(good)


def _write_ready_spec(path: Path, cid: str) -> None:
    spec = _base_spec(
        claim_id=cid,
        channel="synthetic",
        asset="BTC-USD",
        venue="binance_btc",
        timeframe="5m",
        data={"start": "2017-08-17T00:00:00Z", "end": None},
        entry=[{"block": "always"}],
        exit=[{"block": "close_in_profit"}],
        stop={"block": "signal_bar_extreme"},
        target={"block": "none"},
    )
    spec["entry"][0]["basis"] = "synthetic always entry"
    spec["exit"][0]["basis"] = "synthetic close in profit"
    path.write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")


def test_run_all_continues_past_blocked_spec_in_middle(tmp_path: Path):
    specs_dir = tmp_path / "specs"
    specs_dir.mkdir(parents=True)
    _write_ready_spec(specs_dir / "aaaaaaaaaaaaaaaa.yaml", "aaaaaaaaaaaaaaaa")
    blocked = {
        "claim_id": "bbbbbbbbbbbbbbbb",
        "channel": "synthetic",
        "title": "blocked middle",
        "status": "blocked",
        "rule_source": "quoted",
        "asset": "GOLD",
        "timeframe": "1d",
        "blocker": "data",
        "blocked_reason": "no data",
        "needed_data": ["GOLD daily"],
    }
    (specs_dir / "bbbbbbbbbbbbbbbb.yaml").write_text(yaml.safe_dump(blocked, sort_keys=False), encoding="utf-8")
    _write_ready_spec(specs_dir / "cccccccccccccccc.yaml", "cccccccccccccccc")
    _write_ready_spec(specs_dir / "dddddddddddddddd.yaml", "dddddddddddddddd")
    ns = yaml.safe_load((specs_dir / "dddddddddddddddd.yaml").read_text(encoding="utf-8"))
    ns["status"] = "no_signal"
    ns["signal_count"] = 0
    (specs_dir / "dddddddddddddddd.yaml").write_text(yaml.safe_dump(ns, sort_keys=False), encoding="utf-8")

    data_path = tmp_path / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet"
    data_path.parent.mkdir(parents=True)
    n = 20
    ts = pd.date_range("2024-01-01", periods=n, freq="5min", tz="UTC")
    closes = np.linspace(120.0, 100.0, n)
    df = pd.DataFrame(
        {
            "timestamp": ts,
            "open": closes + 0.5,
            "high": closes + 1.0,
            "low": closes - 1.0,
            "close": closes,
            "volume": np.full(n, 10.0),
        }
    )
    df.to_parquet(data_path, index=False)

    summary = run_all(root=tmp_path, random_runs=3, seed=1)
    statuses = {r["claim_id"]: r["status"] for r in summary["specs"]}
    assert statuses == {
        "aaaaaaaaaaaaaaaa": "done",
        "bbbbbbbbbbbbbbbb": "blocked",
        "cccccccccccccccc": "done",
        "dddddddddddddddd": "no_signal",
    }
    assert summary["done_count"] == 2
    assert summary["no_signal_count"] == 1
    # Missing claim index -> build_result falls back to spec metadata.
    result = build_result(specs_dir / "aaaaaaaaaaaaaaaa.yaml", root=tmp_path, random_runs=2, seed=1)
    assert result["meta"]["claim_id"] == "aaaaaaaaaaaaaaaa"
    assert result["meta"]["channel"] == "synthetic"
