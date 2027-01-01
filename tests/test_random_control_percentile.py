"""Regression test for the direction of the random-control percentile."""

from __future__ import annotations

import numpy as np
import pandas as pd

from backtest.engine import prepare_context, random_entry_control

BASIS = "synthetic random-control percentile test"


def _df_from_close(close: np.ndarray) -> pd.DataFrame:
    open_ = np.r_[close[0], close[:-1]]
    idx = pd.date_range("2020-01-01", periods=len(close), freq="D", tz="UTC")
    return pd.DataFrame(
        {
            "open": open_,
            "high": np.maximum(open_, close) * 1.001,
            "low": np.minimum(open_, close) * 0.999,
            "close": close,
            "volume": 100.0,
        },
        index=idx,
    )


def _spec() -> dict:
    return {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic random-control percentile test",
        "status": "ready",
        "asset": "TEST",
        "venue": "yahoo",
        "timeframe": "1d",
        "rule_source": "mixed",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "always", "basis": BASIS}],
        "exit": [{"block": "time_exit", "bars": 1, "basis": BASIS}],
        "stop": {"block": "none", "basis": BASIS},
        "target": {"block": "none", "basis": BASIS},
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


def _actual(total_return: float) -> dict:
    return {
        "initial_equity": 1000.0,
        "total_return": total_return,
        "win_rate": 0.5,
        "profit_factor": 1.0,
        "expectancy_R": 0.0,
        "max_drawdown": 0.1,
    }


def test_random_walk_losing_series_scores_low_and_strong_series_scores_high():
    rng = np.random.default_rng(20270101)
    n = 300
    losing_close = 100.0 * np.exp(np.cumsum(rng.normal(-0.001, 0.01, n)))
    strong_close = 100.0 * np.exp(np.cumsum(rng.normal(0.002, 0.006, n)))
    trades = [
        {"side": "long", "bars_held": 3, "stop_distance_frac": None}
        for _ in range(20)
    ]
    losing_ctx = prepare_context(_df_from_close(losing_close), _spec())
    strong_ctx = prepare_context(_df_from_close(strong_close), _spec())
    losing = random_entry_control(
        losing_ctx, trades, 0, n, _actual(-0.99), n_runs=30, seed=17
    )
    strong = random_entry_control(
        strong_ctx, trades, 0, n, _actual(0.99), n_runs=30, seed=17
    )
    losing_pctl = losing["total_return"]["percentile"]
    strong_pctl = strong["total_return"]["percentile"]
    # A losing actual return at or below every random run must score low, not
    # inverted; a strong actual return above every random run must score high.
    assert losing_pctl == 0.0
    assert strong_pctl == 1.0
