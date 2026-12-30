"""Offline tests for the close-only skip, DEFAULT_OHLC_START and symbol exclusions."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest import defaults as dflt
from backtest.engine import (
    _apply_daily_exclusion,
    _read_daily_bars,
    _stop_price,
    load_market_data,
    prepare_context,
    window_indices,
)
from backtest.spec import validate_spec


def _base_spec(**overrides):
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic test",
        "status": "ready",
        "asset": "AAPL",
        "venue": "yahoo",
        "timeframe": "1d",
        "rule_source": "mixed",
        "data": {"start": "1900-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "always", "basis": "test"}],
        "exit": [],
        "stop": {"block": "signal_bar_extreme", "basis": "test"},
        "target": {"block": "none", "basis": "test"},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 10000.0,
            "leverage_mode": "no_leverage",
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
    return spec


def _daily_frame(start: str, end: str, flat_dates: tuple[str, ...] = ()) -> pd.DataFrame:
    idx = pd.date_range(start, end, freq="B", tz="UTC")
    n = len(idx)
    close = np.arange(100.0, 100.0 + n, dtype=float)
    df = pd.DataFrame(
        {
            "open": close - 0.5,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "volume": np.full(n, 1000.0),
        },
        index=idx,
    )
    for day in flat_dates:
        ts = pd.Timestamp(day, tz="UTC")
        if ts in df.index:
            df.loc[ts, ["open", "high", "low", "close"]] = [123.0, 123.0, 123.0, 123.0]
    return df


def test_default_ohlc_start_constant():
    assert dflt.DEFAULT_OHLC_START == "2000-01-01"


def test_pre2000_close_only_rows_move_ohlc_window_to_default_start():
    df = _daily_frame("1999-12-01", "2000-03-31", flat_dates=("1999-12-15",))
    spec = validate_spec(_base_spec())
    ctx = prepare_context(df, spec)
    assert ctx["close_only_rule"] is True
    assert ctx["ohlc_blocks"] is True
    assert bool(ctx["close_only"][df.index.get_loc(pd.Timestamp("1999-12-15", tz="UTC"))])
    start_idx, end_idx = window_indices(df, spec)
    assert df.index[start_idx] == pd.Timestamp("2000-01-03", tz="UTC")
    assert end_idx == len(df)
    # Valid pre-2000 OHLC rows without any close-only row keep the stored history.
    df_valid = _daily_frame("1999-12-01", "2000-03-31")
    spec_valid = validate_spec(_base_spec())
    start_valid, _ = window_indices(df_valid, spec_valid)
    assert start_valid == 0
    assert df_valid.index[start_valid] == pd.Timestamp("1999-12-01", tz="UTC")


def test_close_only_rows_are_skipped_inside_ohlc_blocks():
    df = _daily_frame("2020-01-01", "2020-02-28", flat_dates=("2020-01-15",))
    spec = validate_spec(_base_spec(data={"start": "2020-01-01T00:00:00Z", "end": None}))
    ctx = prepare_context(df, spec)
    flat_pos = int(df.index.get_loc(pd.Timestamp("2020-01-15", tz="UTC")))
    signals = ctx["entry_signals"]["long"]
    assert ctx["close_only"][flat_pos]
    assert not bool(signals[flat_pos])
    assert bool(signals[flat_pos + 1])
    assert not np.isfinite(_stop_price(ctx, "long", flat_pos))
    # All dates are after the cutoff, so the window keeps its explicit start.
    start_idx, _ = window_indices(df, spec)
    assert start_idx == 0


def test_manifest_exclusion_filters_pre_split_rows_and_reports_meta(tmp_path: Path):
    manifest = {
        "schema": 1,
        "datasets": {
            "daily_us_stocks": {
                "exclusions": {
                    "HUBB": {
                        "start_date": "1994-10-31",
                        "split_date": "1994-10-31",
                        "reason": "test exclusion",
                    }
                }
            }
        },
    }
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    tdir = tmp_path / "data" / "daily" / "ticker=HUBB"
    tdir.mkdir(parents=True)
    dates = pd.to_datetime(["1994-10-27", "1994-10-28", "1994-10-31", "1994-11-01"])
    df = pd.DataFrame(
        {
            "date": dates,
            "open": [10.0, 10.0, 27.0, 28.0],
            "high": [11.0, 11.0, 28.0, 29.0],
            "low": [9.0, 9.0, 26.0, 27.0],
            "close": [10.0, 10.0, 27.5, 28.5],
            "adj_close": [10.0, 10.0, 27.5, 28.5],
            "volume": [100, 100, 200, 200],
            "ticker": "HUBB",
        }
    )
    df.to_parquet(tdir / "part.parquet", index=False)

    bars = _read_daily_bars(tmp_path, "HUBB")
    assert len(bars) == 2
    assert str(bars.index[0].date()) == "1994-10-31"
    assert _apply_daily_exclusion(tmp_path, "HUBB", df).shape[0] == 2

    spec = {
        "venue": "yahoo",
        "asset": "HUBB",
        "timeframe": "1d",
        "entry": [{"block": "always"}],
        "exit": [],
        "stop": {"block": "signal_bar_extreme"},
        "target": {"block": "none"},
    }
    loaded, meta = load_market_data(spec, tmp_path)
    assert len(loaded) == 2
    assert meta["symbol_exclusion"]["start_date"] == "1994-10-31"
    assert loaded.index[0] == pd.Timestamp("1994-10-31", tz="UTC")
