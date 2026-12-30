"""Tests for the stored 1m/5m to whole-hour 1h equity bar resampler."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest

from marketdb.manifest import load_manifest, save_manifest
from marketdb.resample_intraday import (
    ResampleError,
    build_resampled_1h,
    default_equity_symbols,
    resample_to_1h,
)
from marketdb.storage import FULL_COMPRESSION_LEVEL, write_parquet


def _frame(times: pd.DatetimeIndex, symbol: str = "TEST", base: float = 100.0) -> pd.DataFrame:
    n = len(times)
    return pd.DataFrame(
        {
            "timestamp": times,
            "open": [base + i for i in range(n)],
            "high": [base + i + 1.0 for i in range(n)],
            "low": [base + i - 1.0 for i in range(n)],
            "close": [base + i + 0.5 for i in range(n)],
            "volume": [10] * n,
            "symbol": symbol,
        }
    )


def _utc_times(start: str, periods: int, freq: str = "5min") -> pd.DatetimeIndex:
    return pd.date_range(start, periods=periods, freq=freq, tz="UTC")


def test_resample_drops_partial_first_and_last_hour_and_keeps_whole_hours():
    # Partial first hour (6 of 12 5m bars), full hour, partial interior hour
    # (11 of 12), full hour, partial last hour (6 of 12).
    times = (
        list(_utc_times("2024-01-02 14:30", 6))
        + list(_utc_times("2024-01-02 15:00", 12))
        + list(_utc_times("2024-01-02 16:00", 11))
        + list(_utc_times("2024-01-02 17:00", 12))
        + list(_utc_times("2024-01-02 18:00", 6))
    )
    df = _frame(pd.DatetimeIndex(times, tz="UTC"))
    out, meta = resample_to_1h(df, "5m", "TEST")

    assert list(out["timestamp"]) == [
        pd.Timestamp("2024-01-02 15:00:00+00:00"),
        pd.Timestamp("2024-01-02 17:00:00+00:00"),
    ]
    assert meta["source_rows"] == 47
    assert meta["output_rows"] == 2
    assert meta["dropped_partial_buckets"] == 3
    assert meta["dropped_partial_first"] == 1
    assert meta["dropped_partial_last"] == 1

    first = out.iloc[0]
    # Full 15:00 hour is source rows 6..17 (base 100 -> open 106 .. close 117.5).
    assert first["open"] == pytest.approx(106.0)
    assert first["high"] == pytest.approx(118.0)
    assert first["low"] == pytest.approx(105.0)
    assert first["close"] == pytest.approx(117.5)
    assert first["volume"] == 120
    second = out.iloc[1]
    # Full 17:00 hour is source rows 29..40 after 6 + 12 + 11 rows above.
    assert second["open"] == pytest.approx(129.0)
    assert second["close"] == pytest.approx(140.5)
    assert second["volume"] == 120

    assert list(out.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["open"].dtype) == "float64"
    assert str(out["volume"].dtype) == "int64"
    assert out["symbol"].iloc[0] == "TEST"


def test_resample_one_minute_source_needs_sixty_rows_per_whole_hour():
    times = (
        list(_utc_times("2024-01-02 15:00", 60, "1min"))
        + list(_utc_times("2024-01-02 16:00", 59, "1min"))
    )
    df = _frame(pd.DatetimeIndex(times, tz="UTC"))
    out, meta = resample_to_1h(df, "1m", "TEST")

    assert len(out) == 1
    assert meta["expected_per_hour"] == 60
    assert meta["dropped_partial_buckets"] == 1
    assert meta["dropped_partial_last"] == 1
    assert out["timestamp"].iloc[0].isoformat() == "2024-01-02T15:00:00+00:00"
    assert out["volume"].iloc[0] == 600


def test_resample_keeps_session_date_and_timezone_exactly_as_source():
    # 2024-01-02 00:00..01:55 in Tokyo is still 2024-01-01 in UTC.
    # The resample must keep Tokyo time and the local session date 2024-01-02.
    times = pd.date_range("2024-01-02 00:00", periods=24, freq="5min", tz="Asia/Tokyo")
    df = _frame(times)
    out, meta = resample_to_1h(df, "5m", "TEST")

    assert len(out) == 2
    assert str(out["timestamp"].dt.tz) == "Asia/Tokyo"
    assert str(out["timestamp"].dtype) == "datetime64[ms, Asia/Tokyo]"
    assert [ts.date().isoformat() for ts in out["timestamp"]] == ["2024-01-02", "2024-01-02"]
    assert out["timestamp"].iloc[0].isoformat() == "2024-01-02T00:00:00+09:00"
    assert out["timestamp"].iloc[1].isoformat() == "2024-01-02T01:00:00+09:00"
    # The UTC date is the previous day, so this also checks no timezone shift.
    assert out["timestamp"].iloc[0].tz_convert("UTC").date().isoformat() == "2024-01-01"
    assert meta["timezone"] == "Asia/Tokyo"


def test_resample_rejects_duplicate_rows_loudly():
    times = _utc_times("2024-01-02 15:00", 5)
    idx = list(times) + [times[2]]
    df = _frame(pd.DatetimeIndex(idx, tz="UTC"))
    with pytest.raises(ResampleError, match="duplicate timestamp"):
        resample_to_1h(df, "5m", "TEST")


def test_resample_rejects_out_of_order_rows_loudly():
    times = _utc_times("2024-01-02 15:00", 5)
    idx = list(times)
    idx[1], idx[2] = idx[2], idx[1]
    df = _frame(pd.DatetimeIndex(idx, tz="UTC"))
    with pytest.raises(ResampleError, match="out of order"):
        resample_to_1h(df, "5m", "TEST")


def test_resample_output_matches_intraday_columns_dtypes_and_zstd17(tmp_path):
    # Synthetic 5m source writes full 15:00 and partial 16:00; no 1m source.
    times = (
        list(_utc_times("2024-01-02 14:30", 6))
        + list(_utc_times("2024-01-02 15:00", 12))
        + list(_utc_times("2024-01-02 16:00", 6))
    )
    src = _frame(pd.DatetimeIndex(times, tz="UTC"))
    write_parquet(
        src,
        tmp_path / "data" / "intraday" / "interval=5m" / "symbol=TEST" / "part.parquet",
        FULL_COMPRESSION_LEVEL,
    )
    (tmp_path / "data" / "daily" / "ticker=TEST").mkdir(parents=True)
    (tmp_path / "data" / "daily" / "ticker=TEST" / "part.parquet").write_bytes(b"")

    result = build_resampled_1h(tmp_path, ["TEST"])
    assert result[0]["symbol"] == "TEST" and result[0]["rows"] == 1
    out_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=TEST" / "part.parquet"
    assert out_path.exists()
    out = pd.read_parquet(out_path)
    assert list(out.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["open"].dtype) == "float64"
    assert str(out["high"].dtype) == "float64"
    assert str(out["low"].dtype) == "float64"
    assert str(out["close"].dtype) == "float64"
    assert str(out["volume"].dtype) == "int64"
    pf = pq.ParquetFile(out_path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert pf.schema_arrow.field("timestamp").type.unit == "ms"
    assert str(pf.schema_arrow.field("timestamp").type.tz) == "UTC"


def test_builder_merges_5m_primary_and_1m_gap_fill_and_updates_manifest(tmp_path):
    manifest = {
        "schema": 1,
        "datasets": {"daily_us_stocks": {"rows": 1}},
    }
    save_manifest(manifest, tmp_path)

    # 5m: partial first hour (dropped) + full 15:00 hour at price 10.
    times_5m = (
        list(_utc_times("2024-01-02 14:30", 6))
        + list(_utc_times("2024-01-02 15:00", 12))
    )
    frame_5m = _frame(pd.DatetimeIndex(times_5m, tz="UTC"), base=10.0)
    write_parquet(
        frame_5m,
        tmp_path / "data" / "intraday" / "interval=5m" / "symbol=TEST" / "part.parquet",
        FULL_COMPRESSION_LEVEL,
    )

    # 1m: full 15:00 hour at price 99 (overlap, must lose to 5m) and full
    # 16:00 hour at price 20 (5m has no 16:00 hour, so 1m fills it).
    times_1m = (
        list(_utc_times("2024-01-02 15:00", 60, "1min"))
        + list(_utc_times("2024-01-02 16:00", 60, "1min"))
    )
    frame_1m = _frame(pd.DatetimeIndex(times_1m, tz="UTC"), base=20.0)
    frame_1m.loc[:59, ["open", "high", "low", "close"]] += 79.0  # overlap at ~99
    write_parquet(
        frame_1m,
        tmp_path / "data" / "intraday" / "interval=1m" / "symbol=TEST" / "part.parquet",
        FULL_COMPRESSION_LEVEL,
    )
    (tmp_path / "data" / "daily" / "ticker=TEST").mkdir(parents=True)
    (tmp_path / "data" / "daily" / "ticker=TEST" / "part.parquet").write_bytes(b"")

    results = build_resampled_1h(tmp_path, ["TEST"])
    res = results[0]
    assert res["rows"] == 2
    assert res["bars_from_source"] == {"5m": 1, "1m": 2}
    assert res["bars_after_merge"] == {"5m": 1, "1m": 1}
    assert res["dropped_partial_buckets"] == 1
    assert res["compression"] == {"codec": "zstd", "level": 17}

    out_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=TEST" / "part.parquet"
    out = pd.read_parquet(out_path)
    assert list(out["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")) == [
        "2024-01-02T15:00:00Z",
        "2024-01-02T16:00:00Z",
    ]
    # 15:00 comes from 5m (base 10), not 1m (base 99).
    assert out["open"].iloc[0] == pytest.approx(16.0)
    # 16:00 comes from 1m (base 20; first row of that hour is row 60).
    assert out["open"].iloc[1] == pytest.approx(80.0)

    m = load_manifest(tmp_path)
    assert "daily_us_stocks" in m["datasets"]  # existing entry preserved
    entry = m["datasets"]["intraday_1h_TEST"]
    assert entry["path"] == "data/intraday/interval=1h/symbol=TEST/part.parquet"
    assert entry["interval"] == "1h" and entry["symbol"] == "TEST"
    assert entry["rows"] == 2
    assert entry["columns"] == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert entry["compression"] == {"codec": "zstd", "level": 17}
    assert entry["date_range"] == ["2024-01-02T15:00:00+00:00", "2024-01-02T16:00:00+00:00"]
    assert len(entry["sources"]) == 2
    assert entry["resampling"]["output_rows"] == 2
    assert entry["resampling"]["timezone"] == "UTC"
    assert "whole clock-hour" in entry["notes"][0].lower()
    assert "complete hours" in entry["notes"][0].lower()


def test_default_equity_symbols_skips_crypto_and_symbols_without_daily(tmp_path):
    for interval, symbol in (
        ("5m", "TEST"),
        ("1m", "TEST"),
        ("5m", "BTC-USD"),
        ("5m", "FUT"),
    ):
        path = tmp_path / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")
    for symbol in ("TEST", "BTC-USD"):
        path = tmp_path / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")
    assert default_equity_symbols(tmp_path) == ["TEST"]
