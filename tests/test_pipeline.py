"""Basic tests for storage, validation and idempotent merging. No network needed."""

from __future__ import annotations

import pandas as pd
import pytest

from marketdb.storage import (
    SAMPLE_COMPRESSION_LEVEL,
    merge_frames,
    normalize_daily,
    normalize_intraday,
    read_parquet,
    write_parquet,
)
from marketdb.validate import validate_daily, validate_intraday


def daily_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-01-02", "2026-01-05", "2026-01-06"]),
            "open": [100.0, 101.0, 102.0],
            "high": [103.0, 104.0, 105.0],
            "low": [99.0, 100.0, 101.0],
            "close": [101.0, 102.0, 103.0],
            "adj_close": [100.5, 101.5, 102.5],
            "volume": [1000, 1100, 1200],
            "ticker": "TEST",
        }
    )


def intraday_frame() -> pd.DataFrame:
    ts = pd.date_range("2026-12-24 14:30", periods=4, freq="5min", tz="UTC").as_unit("ms")
    return pd.DataFrame(
        {
            "timestamp": ts,
            "open": [10.0, 10.1, 10.2, 10.3],
            "high": [10.2, 10.3, 10.4, 10.5],
            "low": [9.9, 10.0, 10.1, 10.2],
            "close": [10.1, 10.2, 10.3, 10.4],
            "volume": [100, 200, 300, 400],
            "symbol": "SPY",
        }
    )


def test_valid_frames_pass():
    assert validate_daily(daily_frame(), "daily") == []
    assert validate_intraday(intraday_frame(), "intraday") == []


def test_duplicate_timestamps_fail():
    df = daily_frame()
    df.loc[1, "date"] = df.loc[0, "date"]
    problems = validate_daily(df)
    assert any("duplicate" in p for p in problems)


def test_duplicate_intraday_timestamps_fail():
    df = intraday_frame()
    df.loc[1, "timestamp"] = df.loc[0, "timestamp"]
    problems = validate_intraday(df)
    assert any("duplicate" in p for p in problems)


def test_high_below_low_fails():
    df = daily_frame()
    df.loc[0, "high"] = 90.0
    problems = validate_daily(df)
    assert any("high" in p for p in problems)


def test_high_below_close_fails():
    df = intraday_frame()
    df.loc[2, "high"] = 10.21
    problems = validate_intraday(df)
    assert any("high" in p for p in problems)


def test_low_above_open_fails():
    df = daily_frame()
    df.loc[0, "low"] = 101.5
    problems = validate_daily(df)
    assert any("low" in p for p in problems)


def test_non_monotonic_time_fails():
    df = daily_frame()
    df = df.iloc[[1, 0, 2]].reset_index(drop=True)
    assert any("monotonic" in p for p in validate_daily(df))
    idf = intraday_frame()
    idf = idf.iloc[[0, 2, 1, 3]].reset_index(drop=True)
    assert any("monotonic" in p for p in validate_intraday(idf))


def test_missing_columns_fail():
    df = daily_frame().drop(columns=["adj_close"])
    assert any("missing columns" in p for p in validate_daily(df))
    idf = intraday_frame().drop(columns=["volume"])
    assert any("missing columns" in p for p in validate_intraday(idf))


def test_naive_intraday_timestamps_fail():
    df = intraday_frame()
    df["timestamp"] = df["timestamp"].dt.tz_localize(None)
    assert any("timezone-aware" in p for p in validate_intraday(df))


def test_negative_volume_fails():
    df = daily_frame()
    df.loc[0, "volume"] = -1
    assert any("negative volume" in p for p in validate_daily(df))


def test_normalize_daily_dedupes_and_sorts():
    df = daily_frame()
    dup = df.iloc[[0]].copy()
    dup["close"] = 999.0
    out = normalize_daily(pd.concat([df.iloc[[2, 0, 1]], dup]), "TEST")
    assert out["date"].is_monotonic_increasing
    assert len(out) == 3
    # the later duplicate row wins
    assert out.loc[out["date"] == pd.Timestamp("2026-01-02"), "close"].iloc[0] == 999.0


def test_normalize_intraday_rejects_naive():
    df = intraday_frame()
    df["timestamp"] = df["timestamp"].dt.tz_localize(None)
    with pytest.raises(ValueError, match="naive"):
        normalize_intraday(df, "SPY")


def test_merge_frames_last_wins():
    old = intraday_frame().iloc[:2].copy()
    new = intraday_frame().iloc[1:3].copy()
    new.loc[new.index[0], "close"] = 77.0
    merged = merge_frames([old, new], "timestamp")
    assert len(merged) == 3
    assert merged["timestamp"].is_monotonic_increasing
    assert merged.loc[1, "close"] == 77.0


def test_merge_frames_idempotent():
    base = intraday_frame()
    once = merge_frames([base, base], "timestamp")
    twice = merge_frames([once, base], "timestamp")
    pd.testing.assert_frame_equal(once, twice)


def test_parquet_roundtrip_daily(tmp_path):
    df = normalize_daily(daily_frame(), "TEST")
    path = write_parquet(df, tmp_path / "ticker=TEST" / "part.parquet", SAMPLE_COMPRESSION_LEVEL)
    back = read_parquet(path)
    assert list(back.columns) == list(df.columns)
    assert back["ticker"].tolist() == ["TEST"] * 3
    assert len(back) == 3
    assert validate_daily(back) == []


def test_parquet_roundtrip_intraday(tmp_path):
    df = normalize_intraday(intraday_frame(), "SPY", integer_volume=True)
    path = write_parquet(df, tmp_path / "interval=5m" / "symbol=SPY" / "part.parquet", SAMPLE_COMPRESSION_LEVEL)
    back = read_parquet(path)
    assert str(back["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert validate_intraday(back) == []
    assert (back["timestamp"].diff().dropna() == pd.Timedelta(minutes=5)).all()
