"""Tests for the scan-universe watchlist rotation option."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest import engine
from backtest.spec import SpecError, validate_spec

ROOT = Path(__file__).resolve().parents[1]


def _scan_spec(**overrides):
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic scan",
        "status": "ready",
        "rule_source": "mixed",
        "asset": "SCAN",
        "venue": "yahoo",
        "timeframe": "1d",
        "data": {"start": "2020-01-01T00:00:00Z", "end": "2020-07-01T00:00:00Z"},
        "side": "long",
        "entry_timing": "close_of_bar",
        "entry": [{"block": "always", "basis": "test"}],
        "exit": [],
        "stop": {"block": "pair_none", "basis": "test"},
        "target": {"block": "none", "basis": "test"},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 10000.0,
            "leverage_mode": "no_leverage",
            "max_leverage": 1.0,
        },
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
        "scan_universe": {
            "watchlist": ["AAA", "BBB"],
            "rank_by": "return",
            "rank_lookback": 5,
            "rank_order": "desc",
            "max_holdings": 1,
            "rebalance": "monthly",
        },
        "notes": [],
    }
    spec.update(overrides)
    return spec


def _frame(idx: pd.DatetimeIndex, closes: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "open": closes,
            "high": closes * 1.01,
            "low": closes * 0.99,
            "close": closes,
            "volume": 100.0,
        },
        index=idx,
    )


def test_scan_universe_selects_top_ranked_name_and_rebalances_monthly():
    idx = pd.date_range("2020-01-01", "2020-03-31", freq="B", tz="UTC")
    n = len(idx)
    months = idx.month.to_numpy()

    def path(signs: dict[int, float]) -> np.ndarray:
        out = np.empty(n)
        price = 100.0
        for i, month in enumerate(months):
            if i > 0:
                price *= 1.0 + signs[int(month)]
            out[i] = price
        return out

    # AAA leads in Jan, BBB leads in Feb, AAA leads in Mar; monthly rebalance swaps.
    frames = {
        "AAA": _frame(idx, path({1: 0.01, 2: -0.01, 3: 0.01})),
        "BBB": _frame(idx, path({1: -0.01, 2: 0.01, 3: -0.01})),
    }
    spec = validate_spec(
        _scan_spec(
            scan_universe={
                "watchlist": ["AAA", "BBB"],
                "rank_by": "daily_return",
                "rank_order": "desc",
                "max_holdings": 1,
                "rebalance": "monthly",
            }
        )
    )
    ctx = engine.prepare_scan_context(frames, spec)
    res = engine.run_scan_analysis(frames, spec, random_runs=2, seed=1)
    trades = res["trades"]
    assert res["metrics"]["trades"] == 2  # Feb BBB -> Mar AAA; Jan 1 is before 1-bar history
    assert [t["scan_ticker"] for t in trades] == ["BBB", "AAA"]
    assert trades[0]["entry_ts"].startswith("2020-02-03")
    assert trades[0]["exit_ts"].startswith("2020-03-02")
    assert trades[0]["exit_reason"] == "scan_rebalance"
    assert trades[1]["entry_ts"].startswith("2020-03-02")
    assert trades[1]["exit_reason"] == "end_of_data"
    assert res["metrics"]["total_return"] > 0
    assert res["benchmark"]["label"] == "equal_weight_watchlist_buy_and_hold"
    assert res["random_control"]["trade_count"] == 2
    assert ctx["max_holdings"] == 1


def test_scan_universe_filter_blocks_candidates_and_cashes_when_none_pass():
    idx = pd.date_range("2020-01-01", "2020-03-31", freq="B", tz="UTC")
    n = len(idx)
    # Falling AAA never satisfies price > 20-bar SMA; BBB rises and passes.
    frames = {
        "AAA": _frame(idx, np.linspace(100.0, 70.0, n)),
        "BBB": _frame(idx, np.linspace(100.0, 130.0, n)),
    }
    spec = validate_spec(
        _scan_spec(
            scan_universe={
                "watchlist": ["AAA", "BBB"],
                "rank_by": "none",
                "filter": [{"block": "price_vs_ma", "ma_type": "sma", "period": 20, "relation": "above", "basis": "test"}],
                "max_holdings": 1,
                "rebalance": "daily",
            }
        )
    )
    res = engine.run_scan_analysis(frames, spec, random_runs=2, seed=1)
    trades = res["trades"]
    assert len(trades) > 0
    assert all(t["scan_ticker"] == "BBB" for t in trades)
    assert all(t["entry_ts"] > "2020-01-01" for t in trades)  # warm-up bars stay in cash
    assert res["metrics"]["exposure"] < 1.0


def test_scan_universe_short_side_and_holding_count():
    idx = pd.date_range("2020-01-01", "2020-02-28", freq="B", tz="UTC")
    n = len(idx)
    frames = {
        "AAA": _frame(idx, np.linspace(100.0, 70.0, n)),
        "BBB": _frame(idx, np.linspace(100.0, 80.0, n)),
        "CCC": _frame(idx, np.linspace(100.0, 120.0, n)),
    }
    spec = validate_spec(
        _scan_spec(
            side="short",
            scan_universe={
                "watchlist": ["AAA", "BBB", "CCC"],
                "rank_by": "daily_return",
                "rank_order": "asc",
                "max_holdings": 2,
                "rebalance": "daily",
            },
        )
    )
    res = engine.run_scan_analysis(frames, spec, random_runs=2, seed=1)
    trades = res["trades"]
    assert len(trades) > 0
    assert all(t["side"] == "short" for t in trades)
    assert set(t["scan_ticker"] for t in trades) == {"AAA", "BBB"}


def test_scan_universe_validation_requires_watchlist_rank_or_filter_and_hold_rule():
    base = _scan_spec()
    assert validate_spec(base)["scan_universe"]["max_holdings"] == 1
    bad_no_rule = dict(base, scan_universe=dict(base["scan_universe"], rank_by="none"))
    with pytest.raises(SpecError, match="filter or rank"):
        validate_spec(bad_no_rule)
    bad_watch = dict(base, scan_universe=dict(base["scan_universe"], watchlist=[]))
    with pytest.raises(SpecError, match="watchlist"):
        validate_spec(bad_watch)
    bad_hold = dict(base, scan_universe=dict(base["scan_universe"], max_holdings=0))
    with pytest.raises(SpecError, match="max_holdings"):
        validate_spec(bad_hold)
    bad_rebal = dict(base, scan_universe=dict(base["scan_universe"], rebalance="every_n_bars"))
    with pytest.raises(SpecError, match="rebalance_bars"):
        validate_spec(bad_rebal)
    bad_side = dict(base, side="both")
    with pytest.raises(SpecError, match="side long or short"):
        validate_spec(bad_side)


def test_scan_universe_loads_stored_watchlist_common_dates():
    spec = validate_spec(
        _scan_spec(
            data={"start": "2024-01-01T00:00:00Z", "end": "2024-04-01T00:00:00Z"},
            scan_universe={
                "watchlist": ["SPY", "TLT"],
                "rank_by": "return",
                "rank_lookback": 20,
                "max_holdings": 1,
                "rebalance": "monthly",
            },
        )
    )
    frames, meta = engine.load_scan_data(spec, ROOT)
    assert meta["watchlist"] == ["SPY", "TLT"]
    assert meta["symbols"] == 2
    assert set(frames) == {"SPY", "TLT"}
    assert frames["SPY"].index.equals(frames["TLT"].index)
    assert meta["bars"] > 0
