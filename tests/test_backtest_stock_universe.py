"""Synthetic-bar tests for the explicit stated stock-universe block."""

from __future__ import annotations

import pandas as pd
import pytest

from backtest.spec import SpecError, validate_spec
from backtest.stock_universe import (
    load_stated_stock_universe_frames,
    resolve_stated_stock_universe,
    validate_stated_stock_universe,
)

BASIS = "synthetic stated-universe test basis"


def _write_daily(root, symbol, bars):
    path = root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    idx = pd.bdate_range("2024-01-01", periods=len(bars), tz="UTC")
    pd.DataFrame(
        {
            "date": idx,
            "open": [b[0] for b in bars],
            "high": [b[1] for b in bars],
            "low": [b[2] for b in bars],
            "close": [b[3] for b in bars],
            "volume": [100.0] * len(bars),
        }
    ).to_parquet(path, index=False)


def _block(symbols):
    return {"block": "stated_stock_list", "count": len(symbols), "symbols": list(symbols)}


def test_stated_universe_validates_count_and_roster_explicitly():
    block = _block(["AAA", "BBB"])
    assert validate_stated_stock_universe(block) == ["AAA", "BBB"]
    for field in ("block", "count", "symbols"):
        bad = dict(block)
        del bad[field]
        with pytest.raises(ValueError, match=field):
            validate_stated_stock_universe(bad)
    with pytest.raises(ValueError, match="count"):
        validate_stated_stock_universe({"block": "stated_stock_list", "count": 3, "symbols": ["AAA", "BBB"]})
    with pytest.raises(ValueError, match="duplicate"):
        validate_stated_stock_universe({"block": "stated_stock_list", "count": 2, "symbols": ["AAA", "aaa"]})


@pytest.mark.parametrize("symbol", ["GC", "SI", "HG", "NG", "ZB", "ZN", "6E", "6J"])
def test_stated_universe_rejects_plain_futures_contracts(symbol):
    with pytest.raises(ValueError, match="prohibited plain futures"):
        validate_stated_stock_universe({"block": "stated_stock_list", "count": 1, "symbols": [symbol]})


def test_stated_universe_loads_synthetic_daily_bars_and_reports_missing(tmp_path):
    _write_daily(tmp_path, "AAA", [(10.0, 10.5, 9.5, 10.2), (10.2, 10.8, 10.0, 10.6)])
    _write_daily(tmp_path, "BBB", [(20.0, 20.5, 19.5, 20.2)])
    block = _block(["AAA", "BBB"])
    assert resolve_stated_stock_universe(block, tmp_path) == ["AAA", "BBB"]
    frames, meta = load_stated_stock_universe_frames(block, tmp_path)
    assert list(frames) == ["AAA", "BBB"]
    assert len(frames["AAA"]) == 2
    assert len(frames["BBB"]) == 1
    assert frames["AAA"]["close"].iloc[-1] == pytest.approx(10.6)
    assert list(frames["AAA"].columns) == ["open", "high", "low", "close", "volume"]
    assert meta["count"] == 2
    assert meta["source_rows"] == 3
    assert meta["price_adjustment"] == "stored OHLC (unadjusted)"

    missing = _block(["AAA", "BBB", "CCC"])
    with pytest.raises(FileNotFoundError, match="CCC"):
        resolve_stated_stock_universe(missing, tmp_path)


def test_spec_accepts_explicit_stated_universe_only_on_daily_yahoo():
    base = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic stated-universe spec",
        "status": "ready",
        "rule_source": "mixed",
        "asset": "SPY",
        "venue": "yahoo",
        "timeframe": "1d",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "always", "basis": BASIS}],
        "exit": [],
        "stop": {"block": "none", "basis": BASIS},
        "target": {"block": "none", "basis": BASIS},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 10000.0,
            "leverage_mode": "no_leverage",
            "max_leverage": 1.0,
        },
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
        "stock_universe": _block(["AAA", "BBB"]),
        "notes": [],
    }
    out = validate_spec(base)
    assert out["stock_universe"] == {
        "block": "stated_stock_list",
        "count": 2,
        "symbols": ["AAA", "BBB"],
    }
    bad = dict(base, stock_universe={"block": "stated_stock_list", "count": 3, "symbols": ["AAA", "BBB"]})
    with pytest.raises(SpecError, match="count"):
        validate_spec(bad)
    bad_tf = dict(base, timeframe="weekly", stock_universe=_block(["AAA"]))
    with pytest.raises(SpecError, match="timeframe"):
        validate_spec(bad_tf)
