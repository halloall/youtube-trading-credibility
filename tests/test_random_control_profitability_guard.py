"""Tests for the random-control profitability guard.

A losing strategy must not get percentile credit only because a random control
without stops lost more. When actual total return after costs is zero or
negative, both the legacy and matched-exit total-return percentiles are capped
at 0.0 and the raw percentile is kept for audit.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from backtest.costs import apply_cost_bps_side
from backtest.engine import run_analysis

BASIS = "synthetic random-control profitability guard test"


def _df_from_close(close: np.ndarray) -> pd.DataFrame:
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) * 1.001
    low = np.minimum(open_, close) * 0.999
    idx = pd.date_range("2020-01-01", periods=len(close), freq="D", tz="UTC")
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": 100.0},
        index=idx,
    )


def _spec(*, side: str = "long") -> dict:
    return {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": BASIS,
        "status": "ready",
        "asset": "TEST",
        "venue": "yahoo",
        "timeframe": "1d",
        "rule_source": "mixed",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": side,
        "entry_timing": "next_open",
        "entry": [{"block": "close_above_prev_close", "basis": BASIS}],
        "exit": [{"block": "time_exit", "bars": 10, "basis": BASIS}],
        "stop": {"block": "percent_from_entry", "pct": 5.0, "basis": BASIS},
        "target": {"block": "none", "basis": BASIS},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 1000.0,
            "leverage_mode": "no_leverage",
            "max_leverage": 1.0,
        },
        "costs": {
            "fee_rate": 0.0005,
            "slippage_ticks": 1,
            "tick_size": 0.01,
            "tick_value": 1.0,
        },
        "notes": [],
    }


def _fixture() -> tuple[pd.DataFrame, dict]:
    # Deterministic volatile negative-drift walk: the long rule loses money,
    # while random entries without stops lose more.
    rng = np.random.default_rng(1006)
    n = 240
    rets = rng.normal(-0.0015, 0.025, n)
    mask = rng.random(n) < 0.06
    rets[mask] += rng.choice([-0.08, 0.08], size=int(mask.sum()))
    close = 100.0 * np.exp(np.cumsum(rets))
    return _df_from_close(close), _spec(side="long")


def _assert_guarded(stats: dict) -> None:
    guard = stats["profitability_guard"]
    assert guard["rule"]
    assert guard["triggered"] is True
    assert guard["applied"] is True
    assert stats["raw_percentile"] >= 0.8
    assert stats["percentile"] == 0.0


def test_losing_strategy_with_high_old_percentile_is_blocked_in_both_controls():
    df, spec = _fixture()
    for bps in (5, 2):
        result = run_analysis(
            df, apply_cost_bps_side(spec, bps), random_runs=40, seed=17
        )
        assert result["metrics"]["total_return"] < 0.0
        _assert_guarded(result["random_control"]["total_return"])
        _assert_guarded(result["matched_exit_random_control"]["total_return"])


def test_profitable_strategy_keeps_percentile_and_records_guard():
    df, _ = _fixture()
    spec = _spec(side="short")
    for bps in (5, 2):
        result = run_analysis(
            df, apply_cost_bps_side(spec, bps), random_runs=40, seed=17
        )
        assert result["metrics"]["total_return"] > 0.0
        for name in ("random_control", "matched_exit_random_control"):
            stats = result[name]["total_return"]
            guard = stats["profitability_guard"]
            assert guard["triggered"] is False
            assert guard["applied"] is False
            assert stats["raw_percentile"] == stats["percentile"]
            assert stats["percentile"] > 0.0
