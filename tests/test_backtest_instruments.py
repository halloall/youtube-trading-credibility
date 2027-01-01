"""Tests for real per-symbol futures tick size and tick value metadata.

Covers the CME contract table (NQ, ES, MNQ, MES) and the 0.01 tick for GLD
and equities, the spec defaults/validation and the engine slippage use.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest import engine
from backtest.instruments import FUTURES_INSTRUMENTS, resolve_instrument
from backtest.spec import SpecError, validate_spec

BASIS = "synthetic instrument test basis"


def _spec(asset="NQ", venue="yahoo", timeframe="1d", costs=None):
    return validate_spec(
        {
            "claim_id": "0123456789abcdef",
            "channel": "synthetic",
            "title": "synthetic instrument test",
            "status": "ready",
            "rule_source": "mixed",
            "asset": asset,
            "venue": venue,
            "timeframe": timeframe,
            "data": {"start": "2000-01-01T00:00:00Z", "end": None},
            "side": "long",
            "entry_timing": "next_open",
            "entry": [{"block": "always", "basis": BASIS}],
            "exit": [{"block": "time_exit", "bars": 1, "execution": "close", "basis": BASIS}],
            "stop": {"block": "none", "basis": BASIS},
            "target": {"block": "none", "basis": BASIS},
            "sizing": {
                "mode": "fixed_risk",
                "risk_pct": 1.0,
                "initial_equity": 1000.0,
                "leverage_mode": "no_leverage",
                "max_leverage": 1.0,
            },
            "costs": costs or {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
            "notes": [],
        }
    )


def _df():
    idx = pd.bdate_range("2024-01-02", periods=5, tz="UTC")
    close = np.array([100.0, 100.0, 100.0, 100.0, 100.0])
    return pd.DataFrame(
        {
            "open": close,
            "high": close + 0.5,
            "low": close - 0.5,
            "close": close,
            "volume": 100.0,
        },
        index=idx,
    )


def test_futures_contract_metadata_is_real():
    expected = {
        "NQ": (0.25, 5.0, 20.0),
        "ES": (0.25, 12.5, 50.0),
        "MNQ": (0.25, 0.5, 2.0),
        "MES": (0.25, 1.25, 5.0),
    }
    for root, (tick_size, tick_value, point_value) in expected.items():
        inst = FUTURES_INSTRUMENTS[root]
        assert inst.tick_size == tick_size
        assert inst.tick_value == tick_value
        assert inst.point_value == point_value
        assert inst.point_value == pytest.approx(inst.tick_value / inst.tick_size)


def test_resolve_instrument_uses_stored_symbol_identity():
    nq = resolve_instrument("NQ")
    assert (nq.tick_size, nq.tick_value) == (0.25, 5.0)
    assert resolve_instrument("NQ=F").tick_value == 5.0
    es_f = resolve_instrument("ES=F")
    assert (es_f.tick_size, es_f.tick_value) == (0.25, 12.5)
    # The stored plain ES daily series is Eversource Energy stock, not futures.
    es_stock = resolve_instrument("ES")
    assert (es_stock.tick_size, es_stock.tick_value) == (0.01, 0.01)
    mnq = resolve_instrument("MNQ=F")
    assert (mnq.tick_size, mnq.tick_value) == (0.25, 0.5)
    mes = resolve_instrument("MES=F")
    assert (mes.tick_size, mes.tick_value) == (0.25, 1.25)
    gld = resolve_instrument("GLD")
    assert (gld.tick_size, gld.tick_value) == (0.01, 0.01)
    aapl = resolve_instrument("AAPL")
    assert (aapl.tick_size, aapl.tick_value) == (0.01, 0.01)


def test_spec_fills_and_validates_tick_size_and_tick_value():
    filled = _spec(asset="NQ", venue="nasdaq_intraday", timeframe="5m", costs={"fee_rate": 0.0, "slippage_ticks": 1})
    assert filled["costs"]["tick_size"] == 0.25
    assert filled["costs"]["tick_value"] == 5.0

    explicit = _spec(
        asset="NQ",
        venue="nasdaq_intraday",
        timeframe="5m",
        costs={"fee_rate": 0.0, "slippage_ticks": 1, "tick_size": 0.25, "tick_value": 5.0},
    )
    assert explicit["costs"]["tick_value"] == 5.0

    equity = _spec(asset="SPY", costs={"fee_rate": 0.0, "slippage_ticks": 1, "tick_size": 0.01})
    assert equity["costs"]["tick_value"] == 0.01

    with pytest.raises(SpecError, match="tick_value"):
        _spec(costs={"fee_rate": 0.0, "slippage_ticks": 1, "tick_size": 0.01, "tick_value": 0})
    with pytest.raises(SpecError, match="tick_size"):
        _spec(costs={"fee_rate": 0.0, "slippage_ticks": 1, "tick_size": 0})


def test_engine_uses_nq_tick_size_and_tick_value_for_slippage():
    spec = _spec(
        asset="NQ",
        venue="yahoo",
        timeframe="1d",
        costs={"fee_rate": 0.0, "slippage_ticks": 1, "tick_size": 0.25, "tick_value": 5.0},
    )
    df = _df()
    ctx = engine.prepare_context(df, spec)
    assert ctx["slip"] == pytest.approx(0.25)
    assert ctx["tick_value"] == pytest.approx(5.0)
    assert ctx["point_value"] == pytest.approx(20.0)
    out = engine.simulate_context(ctx, 0, len(df))
    assert len(out["trades"]) >= 1
    trade = out["trades"][0]
    assert trade["entry"] == pytest.approx(100.25)
    assert trade["exit"] == pytest.approx(99.75)
