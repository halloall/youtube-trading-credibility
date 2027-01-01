"""Tests for the matched-exit random-entry control."""

from __future__ import annotations

import numpy as np
import pandas as pd

from backtest.engine import (
    matched_exit_random_entry_control,
    prepare_context,
    simulate_context,
)

BASIS = "synthetic matched-exit control test"


def _df_from_ohlc(
    open_: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray
) -> pd.DataFrame:
    idx = pd.date_range("2020-01-01", periods=len(close), freq="D", tz="UTC")
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": 100.0},
        index=idx,
    )


def _df_from_close(close: np.ndarray) -> pd.DataFrame:
    open_ = np.r_[close[0], close[:-1]]
    high = np.maximum(open_, close) * 1.001
    low = np.minimum(open_, close) * 0.999
    return _df_from_ohlc(open_, high, low, close)


def _spec(
    *,
    entry: str = "always",
    exits: list[dict] | None = None,
    stop: dict | None = None,
    target: dict | None = None,
) -> dict:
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
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": entry, "basis": BASIS}],
        "exit": exits or [],
        "stop": stop or {"block": "none", "basis": BASIS},
        "target": target or {"block": "none", "basis": BASIS},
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


def _run(df: pd.DataFrame, spec: dict) -> tuple[dict, dict, list[dict]]:
    ctx = prepare_context(df, spec)
    primary = simulate_context(ctx, 0, len(df))
    return ctx, primary["metrics"], primary["trades"]


def test_losing_rule_with_stop_scores_low_against_matched_exit_control():
    # Ten flat bars, one spike up, then a crash back to the base.  The rule buys
    # the spike (next open) and is stopped out on the crash.  Random entries use
    # the same stop and time exit, so their losses are capped too.
    opens: list[float] = []
    highs: list[float] = []
    lows: list[float] = []
    closes: list[float] = []
    for _ in range(30):
        for _ in range(10):
            opens.append(100.0)
            highs.append(100.2)
            lows.append(99.8)
            closes.append(100.0)
        opens.append(100.0)
        highs.append(110.2)
        lows.append(99.9)
        closes.append(110.0)
        opens.append(110.0)
        highs.append(110.1)
        lows.append(99.9)
        closes.append(100.0)
    df = _df_from_ohlc(
        np.asarray(opens), np.asarray(highs), np.asarray(lows), np.asarray(closes)
    )
    spec = _spec(
        entry="close_above_prev_close",
        exits=[{"block": "time_exit", "bars": 5, "basis": BASIS}],
        stop={"block": "percent_from_entry", "pct": 5.0, "basis": BASIS},
    )
    ctx, metrics, trades = _run(df, spec)
    assert metrics["trades"] > 0
    assert metrics["total_return"] < 0.0

    control = matched_exit_random_entry_control(
        ctx, trades, 0, len(df), metrics, n_runs=40, seed=17
    )
    assert control["runs"] == 40
    assert control["seed"] == 17
    assert control["trade_count"] == len(trades)
    assert "matched-exit" in control["method"].lower() or "same exit" in control["method"].lower()
    assert control["total_return"]["percentile"] is not None
    assert control["total_return"]["percentile"] <= 0.1


def test_rule_with_only_exit_edge_does_not_score_high_against_matched_exit_control():
    # No entry filter: the positive drift plus the stop/time exit carry the
    # result.  Random entries that use the same exits should perform about as
    # well, so the actual entry timing must not sit at the top of the matched
    # distribution.
    rng = np.random.default_rng(5)
    close = 100.0 * np.exp(np.cumsum(rng.normal(0.0015, 0.008, 300)))
    df = _df_from_close(close)
    spec = _spec(
        entry="always",
        exits=[{"block": "time_exit", "bars": 5, "basis": BASIS}],
        stop={"block": "percent_from_entry", "pct": 5.0, "basis": BASIS},
    )
    ctx, metrics, trades = _run(df, spec)
    assert metrics["trades"] > 0
    assert metrics["total_return"] > 0.0

    control = matched_exit_random_entry_control(
        ctx, trades, 0, len(df), metrics, n_runs=100, seed=20261229
    )
    assert control["total_return"]["percentile"] is not None
    assert control["total_return"]["percentile"] < 0.8
