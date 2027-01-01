import pandas as pd

from backtest import engine


def _frame():
    idx = pd.date_range("2024-01-01", periods=9, freq="D", tz="UTC")
    return pd.DataFrame(
        {
            "open": [10.0, 10.0, 10.0, 10.2, 11.5, 11.8, 8.2, 8.5, 8.6],
            "high": [10.0, 10.0, 10.0, 12.0, 12.0, 11.5, 8.8, 8.8, 8.8],
            "low": [9.0, 9.0, 9.0, 10.0, 11.0, 8.0, 7.8, 8.1, 8.2],
            "close": [10.0, 10.0, 10.0, 11.5, 11.8, 8.5, 8.6, 8.7, 8.8],
            "volume": [1000.0] * 9,
        },
        index=idx,
    )


def _spec():
    return {
        "claim_id": "2d875f4789aa124c",
        "channel": "Whitman Trading",
        "title": "Donchian test",
        "source_url": "https://example.test/donchian",
        "source_type": "blog",
        "status": "ready",
        "rule_source": "quoted",
        "asset": "SPY",
        "venue": "yahoo",
        "timeframe": "1d",
        "data": {"start": "2024-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": [
            {
                "block": "breakout",
                "lookback": 2,
                "level": "high",
                "require_cross": False,
                "basis": "close above prior 2-day high",
            }
        ],
        "exit": [
            {
                "block": "prev_low_exit",
                "lookback": 2,
                "basis": "close below prior 2-day low",
            }
        ],
        "stop": {"block": "none", "basis": "no stop"},
        "target": {"block": "none", "basis": "no target"},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 10000.0,
            "leverage_mode": "no_leverage",
            "max_leverage": 1.0,
        },
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
        "notes": ["test"],
    }


def test_prev_low_exit_sells_next_open_after_close_below_prior_low():
    df = _frame()
    ctx = engine.prepare_context(df, _spec())
    out = engine.simulate_context(ctx, 0, len(df))
    assert len(out["trades"]) == 1
    trade = out["trades"][0]
    assert trade["entry_ts"] == "2024-01-05T00:00:00+00:00"
    assert trade["entry"] == 11.5
    assert trade["exit_ts"] == "2024-01-07T00:00:00+00:00"
    assert trade["exit"] == 8.2
    assert trade["exit_reason"] == "prev_low_exit"
