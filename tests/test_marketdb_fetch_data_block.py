"""Offline tests for the data-block series fetcher (2026-12-31)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from marketdb.fetch_data_block import (
    DataBlockError,
    aggregate_utc_bars,
    clip_start,
    derive_nyse_bars_from_1m,
    drop_fetch_day,
    filter_nyse_sessions,
    intraday_market_class,
    validate_built_intraday,
)

ROOT = Path(__file__).resolve().parents[1]


def _intraday(rows: list[tuple[str, float]], symbol: str = "BTC-USD", volume: float = 1.0):
    return pd.DataFrame(
        {
            "timestamp": pd.to_datetime([r[0] for r in rows], utc=True).astype("datetime64[ms, UTC]"),
            "open": [r[1] for r in rows],
            "high": [r[1] * 1.01 for r in rows],
            "low": [r[1] * 0.99 for r in rows],
            "close": [r[1] * 1.005 for r in rows],
            "volume": [volume for _ in rows],
            "symbol": [symbol for _ in rows],
        }
    )


def _load_make_specs():
    path = ROOT / "scripts" / "backtest" / "make_specs.py"
    spec = importlib.util.spec_from_file_location("make_specs_data_block_test", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def test_market_classes_for_data_block_symbols():
    assert intraday_market_class("BTC-USD") == "crypto"
    assert intraday_market_class("ETH-USD") == "crypto"
    assert intraday_market_class("NQ") == "futures"
    assert intraday_market_class("CL") == "futures"
    assert intraday_market_class("EURUSD") == "fx"
    assert intraday_market_class("GLD") == "equity"
    assert intraday_market_class("IWM") == "equity"


def test_drop_fetch_day_uses_local_calendar_day():
    frame = _intraday([("2026-12-30T23:00:00Z", 1.0), ("2026-12-31T01:00:00Z", 2.0), ("2026-12-31T14:30:00Z", 3.0)])
    out = drop_fetch_day(frame)  # New York: 01:00Z is still 2026-12-30 20:00 local
    assert list(out["open"]) == [1.0, 2.0]
    out_utc = drop_fetch_day(frame, tz="UTC")
    assert list(out_utc["open"]) == [1.0]


def test_clip_start_keeps_bars_at_or_after_cutoff():
    frame = _intraday([("2026-10-31T23:00:00Z", 1.0), ("2026-11-01T00:00:00Z", 2.0)])
    out = clip_start(frame, "2026-11-01T00:00:00Z")
    assert list(out["open"]) == [2.0]
    assert len(clip_start(frame, None)) == 2


def test_filter_nyse_sessions_drops_premarket_afterhours_and_weekend():
    frame = _intraday(
        [
            ("2026-12-29T13:00:00Z", 1.0),  # 08:00 New York, premarket
            ("2026-12-29T14:30:00Z", 2.0),  # 09:30 session open
            ("2026-12-29T20:55:00Z", 3.0),  # 15:55 session
            ("2026-12-29T21:00:00Z", 4.0),  # 16:00 close, outside
            ("2026-12-26T15:00:00Z", 5.0),  # Saturday
        ],
        symbol="GLD",
    )
    out = filter_nyse_sessions(frame)
    assert list(out["open"]) == [2.0, 3.0]


def test_derive_nyse_bars_from_1m_resamples_and_counts_partials():
    start = pd.Timestamp("2026-12-29 09:30", tz="America/New_York")
    minutes = pd.date_range(start, periods=30, freq="1min", tz="America/New_York")
    raw = pd.DataFrame(
        {
            "ts": minutes,
            "open": [1.0 + i * 0.01 for i in range(30)],
            "high": [1.05 + i * 0.01 for i in range(30)],
            "low": [0.95 + i * 0.01 for i in range(30)],
            "close": [1.01 + i * 0.01 for i in range(30)],
            "volume": [10.0] * 30,
        }
    )
    frame, stats = derive_nyse_bars_from_1m(raw, "GLD", 15)
    assert len(frame) == 2
    assert [str(t) for t in frame["timestamp"]] == ["2026-12-29 14:30:00+00:00", "2026-12-29 14:45:00+00:00"]
    assert frame["volume"].tolist() == [150, 150]
    assert frame["open"].iloc[0] == pytest.approx(1.0)
    assert frame["close"].iloc[1] == pytest.approx(1.30)
    assert stats["partial_buckets"] == 0
    missing = raw.drop(index=range(5, 8))  # remove 09:35-09:37 from the first bucket
    frame2, stats2 = derive_nyse_bars_from_1m(missing, "GLD", 15)
    assert stats2["partial_buckets"] == 1
    assert frame2["volume"].iloc[0] == 120
    assert frame2["volume"].iloc[1] == 150


def test_aggregate_utc_bars_requires_complete_buckets():
    hours = pd.date_range("2026-12-29 00:00", periods=9, freq="1h", tz="UTC")
    frame = pd.DataFrame(
        {
            "timestamp": hours.astype("datetime64[ms, UTC]"),
            "open": [10.0 + i for i in range(9)],
            "high": [11.0 + i for i in range(9)],
            "low": [9.0 + i for i in range(9)],
            "close": [10.5 + i for i in range(9)],
            "volume": [1] * 9,
            "symbol": ["EURUSD"] * 9,
        }
    )
    out = aggregate_utc_bars(frame, "EURUSD", 240)
    assert len(out) == 2  # the lone 08:00 bar is an incomplete bucket and is dropped
    assert [str(t) for t in out["timestamp"]] == ["2026-12-29 00:00:00+00:00", "2026-12-29 04:00:00+00:00"]
    assert out["open"].tolist() == [10.0, 14.0]
    assert out["close"].tolist() == [13.5, 17.5]
    assert out["volume"].tolist() == [4, 4]


def test_validate_built_intraday_accepts_crypto_and_rejects_bad_frames():
    good = _intraday([("2026-12-30T23:45:00Z", 1.0), ("2026-12-30T23:50:00Z", 2.0)])
    report = validate_built_intraday(good, "BTC-USD", "5m")
    assert report["problems"] == []
    assert report["volume_dtype"] == "float64"
    assert report["rows"] == 2

    bad_grid = _intraday([("2026-12-30T23:45:00Z", 1.0), ("2026-12-30T23:51:00Z", 2.0)])
    with pytest.raises(DataBlockError, match="off-grid"):
        validate_built_intraday(bad_grid, "BTC-USD", "5m")

    dup = _intraday([("2026-12-30T23:45:00Z", 1.0), ("2026-12-30T23:45:00Z", 2.0)])
    with pytest.raises(DataBlockError, match="duplicate"):
        validate_built_intraday(dup, "BTC-USD", "5m")

    wrong_dtype = good.copy()
    wrong_dtype["volume"] = wrong_dtype["volume"].astype("int64")
    with pytest.raises(DataBlockError, match="volume dtype"):
        validate_built_intraday(wrong_dtype, "BTC-USD", "5m")


def test_validate_built_intraday_rejects_equity_bars_outside_session():
    frame = _intraday([("2026-12-29T21:00:00Z", 1.0)], symbol="GLD", volume=1.0)
    frame["volume"] = frame["volume"].astype("int64")
    with pytest.raises(DataBlockError, match="outside the 09:30-16:00 NYSE session"):
        validate_built_intraday(frame, "GLD", "1m")
    inside = _intraday([("2026-12-29T14:30:00Z", 1.0)], symbol="GLD", volume=1.0)
    inside["volume"] = inside["volume"].astype("int64")
    assert validate_built_intraday(inside, "GLD", "1m")["problems"] == []


def test_make_specs_resolves_eth_and_gold(monkeypatch):
    make_specs = _load_make_specs()
    asset, venue, tf, start = make_specs._resolve_market("ETH", "15m", ROOT)
    assert (asset, venue, tf) == ("ETH-USD", "nasdaq_intraday", "15m")
    asset, venue, tf, _ = make_specs._resolve_market("ETH", "5m", ROOT)
    assert (asset, venue, tf) == ("ETH-USD", "nasdaq_intraday", "5m")
    asset, venue, tf, _ = make_specs._resolve_market("GOLD", "15m", ROOT)
    assert (asset, venue, tf) == ("GLD", "nasdaq_intraday", "15m")
    asset, venue, tf, _ = make_specs._resolve_market("NQ", "1d", ROOT)
    assert (asset, venue, tf) == ("NQ", "yahoo", "1d")
    asset, venue, tf, _ = make_specs._resolve_market("NQ", "5m", ROOT)
    assert (asset, venue, tf) == ("NQ", "nasdaq_intraday", "5m")
    asset, venue, tf, _ = make_specs._resolve_market("EURUSD", "4h", ROOT)
    assert (asset, venue, tf) == ("EURUSD", "nasdaq_intraday", "4h")
