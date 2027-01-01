"""Offline checks for the lengthened NQ 5m history (derived from NQ 1m)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from marketdb.manifest import load_manifest, save_manifest
from marketdb.nq_5m import (
    PASS_NAME,
    NqHistoryError,
    build_nq_5m_history,
    derive_5m_bars,
)

ROOT = Path(__file__).resolve().parents[1]
NY_TZ = "America/New_York"


def _minutes(times, base: float = 100.0, volume: int = 10, symbol: str = "NQ") -> pd.DataFrame:
    idx = pd.DatetimeIndex(times)
    return pd.DataFrame(
        {
            "timestamp": idx.tz_convert("UTC").astype("datetime64[ms, UTC]"),
            "open": [base + i for i in range(len(idx))],
            "high": [base + i + 1.0 for i in range(len(idx))],
            "low": [base + i - 1.0 for i in range(len(idx))],
            "close": [base + i + 0.5 for i in range(len(idx))],
            "volume": [volume] * len(idx),
            "symbol": [symbol] * len(idx),
        }
    )


def _five_minute_bars(times, base: float = 100.0, volume: int = 10) -> pd.DataFrame:
    idx = pd.DatetimeIndex(times)
    return pd.DataFrame(
        {
            "timestamp": idx.tz_convert("UTC").astype("datetime64[ms, UTC]"),
            "open": [base + i for i in range(len(idx))],
            "high": [base + i + 1.0 for i in range(len(idx))],
            "low": [base + i - 1.0 for i in range(len(idx))],
            "close": [base + i + 0.5 for i in range(len(idx))],
            "volume": [volume] * len(idx),
            "symbol": ["NQ"] * len(idx),
        }
    )


def test_derive_5m_bars_uses_new_york_buckets_and_counts_partials():
    times = pd.date_range("2024-03-10 09:30", periods=8, freq="1min", tz=NY_TZ)
    frame = _minutes(times)
    out, stats = derive_5m_bars(frame, "NQ")

    assert list(out.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["open"].dtype) == "float64"
    assert str(out["volume"].dtype) == "int64"
    assert out["timestamp"].tolist() == [
        pd.Timestamp("2024-03-10 13:30:00+00:00"),
        pd.Timestamp("2024-03-10 13:35:00+00:00"),
    ]
    first = out.iloc[0]
    assert first["open"] == pytest.approx(100.0)
    assert first["high"] == pytest.approx(105.0)  # max of rows 0..4 (104 + 1)
    assert first["low"] == pytest.approx(99.0)
    assert first["close"] == pytest.approx(104.5)
    assert first["volume"] == 50
    second = out.iloc[1]
    assert second["open"] == pytest.approx(105.0)
    assert second["close"] == pytest.approx(107.5)
    assert second["volume"] == 30
    assert out["symbol"].tolist() == ["NQ", "NQ"]

    assert stats["source_rows"] == 8
    assert stats["output_rows"] == 2
    assert stats["complete_5m_bars"] == 1
    assert stats["partial_5m_bars"] == 1
    assert stats["partial_minute_counts"] == {"1": 0, "2": 0, "3": 1, "4": 0}
    assert stats["sessions"] == 1
    assert stats["alignment_timezone"] == NY_TZ
    assert "New York" in stats["bucket_rule"]


def test_derive_5m_keeps_new_york_session_date_across_utc_midnight():
    # 23:55..23:59 on 2024-01-02 in New York is 04:55..04:59 UTC on 2024-01-03.
    times = pd.date_range("2024-01-02 23:55", periods=5, freq="1min", tz=NY_TZ)
    out, stats = derive_5m_bars(_minutes(times), "NQ")
    assert len(out) == 1
    assert out["timestamp"].iloc[0] == pd.Timestamp("2024-01-03 04:55:00+00:00")
    assert out["timestamp"].iloc[0].tz_convert(NY_TZ).date() == pd.Timestamp("2024-01-02").date()
    assert stats["sessions"] == 1


def test_derive_5m_rejects_naive_or_duplicate_minutes():
    frame = _minutes(pd.date_range("2024-03-10 09:30", periods=3, freq="1min", tz=NY_TZ))
    naive = frame.copy()
    naive["timestamp"] = naive["timestamp"].dt.tz_localize(None)
    with pytest.raises(NqHistoryError, match="timezone-aware"):
        derive_5m_bars(naive, "NQ")
    dup = pd.concat([frame, frame.iloc[[1]]], ignore_index=True)
    with pytest.raises(NqHistoryError, match="duplicate"):
        derive_5m_bars(dup, "NQ")


def _write_nq_fixture(root: Path, existing_5m: pd.DataFrame) -> None:
    one_min = _minutes(pd.date_range("2024-06-04 09:30", periods=10, freq="1min", tz=NY_TZ))
    path = root / "data" / "intraday" / "interval=1m" / "symbol=NQ" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    one_min.to_parquet(path, index=False)
    five_path = root / "data" / "intraday" / "interval=5m" / "symbol=NQ" / "part.parquet"
    five_path.parent.mkdir(parents=True, exist_ok=True)
    existing_5m.to_parquet(five_path, index=False)
    save_manifest({"schema": 1, "datasets": {"daily_us_stocks": {"rows": 1}}, "venues": {}}, root)


def test_build_nq_5m_history_merges_sources_and_updates_manifest(tmp_path):
    # Existing Yahoo 5m bars win on an overlap timestamp and add a later bar.
    existing = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2024-06-04 13:35:00+00:00"),
                pd.Timestamp("2024-06-05 14:00:00+00:00"),
            ]
        ),
        base=900.0,
    )
    _write_nq_fixture(tmp_path, existing)

    # Stored 1m covers 09:30..09:39 New York; syncster adds 09:40..09:49 and
    # has overlapping 09:30/09:31 rows that must be ignored in favor of stored 1m.
    sync = _minutes(pd.date_range("2024-06-04 09:40", periods=10, freq="1min", tz=NY_TZ), base=50.0)
    overlap = _minutes(pd.date_range("2024-06-04 09:30", periods=2, freq="1min", tz=NY_TZ), base=5.0)
    sync = pd.concat([overlap, sync], ignore_index=True).rename(columns={"timestamp": "ts"})
    sync = sync[["ts", "open", "high", "low", "close", "volume", "symbol"]]

    info = build_nq_5m_history(tmp_path, syncster_frame=sync, log=lambda _line: None)

    out_path = tmp_path / "data" / "intraday" / "interval=5m" / "symbol=NQ" / "part.parquet"
    out = pd.read_parquet(out_path)
    assert list(out.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["volume"].dtype) == "int64"
    assert out["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ").tolist() == [
        "2024-06-04T13:30:00Z",
        "2024-06-04T13:35:00Z",
        "2024-06-04T13:40:00Z",
        "2024-06-04T13:45:00Z",
        "2024-06-05T14:00:00Z",
    ]
    # Stored 1m wins at 13:30; existing Yahoo 5m wins at the 13:35 overlap.
    assert out.loc[0, "open"] == pytest.approx(100.0)
    assert out.loc[1, "open"] == pytest.approx(900.0)
    assert out.loc[4, "open"] == pytest.approx(901.0)
    assert out["timestamp"].duplicated().sum() == 0
    pf = pq.ParquetFile(out_path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert pf.schema_arrow.field("timestamp").type.unit == "ms"
    assert str(pf.schema_arrow.field("timestamp").type.tz) == "UTC"

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["intraday_5m_NQ"]
    assert entry["rows"] == 5
    assert entry["date_range"] == [
        "2024-06-04T13:30:00+00:00",
        "2024-06-05T14:00:00+00:00",
    ]
    assert entry["compression"] == {"codec": "zstd", "level": 17}
    assert len(entry["sources"]) == 3
    assert entry["stats"]["derived_5m_bars"] == 4
    assert entry["stats"]["existing_yahoo_5m_bars_kept"] == 2
    assert entry["stats"]["overlap_timestamps_prefer_existing"] == 1
    assert entry["stats"]["derived"]["partial_5m_bars"] == 0
    assert "New York" in entry["notes"][0]
    assert "intraday.5m.NQ" in manifest["venues"]
    pass_block = manifest[PASS_NAME]
    assert pass_block["free_only"] is True
    assert pass_block["paid_spend_usd"] == 0
    assert pass_block["login_required"] is False
    assert pass_block["rows_before"] == 2
    assert pass_block["rows_after"] == 5
    assert info["rows"] == 5
    assert info["stats"]["derived"]["output_rows"] == 4


def test_stored_nq_5m_file_has_long_history_and_schema():
    path = ROOT / "data" / "intraday" / "interval=5m" / "symbol=NQ" / "part.parquet"
    assert path.exists()
    frame = pd.read_parquet(path)
    assert len(frame) == 841_056
    assert frame["timestamp"].iloc[0] == pd.Timestamp("2015-01-01 23:00:00+00:00")
    assert frame["timestamp"].iloc[-1] == pd.Timestamp("2026-12-31 04:55:00+00:00")
    assert list(frame.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(frame["timestamp"].dtype) == "datetime64[ms, UTC]"
    for col in ("open", "high", "low", "close"):
        assert str(frame[col].dtype) == "float64"
    assert str(frame["volume"].dtype) == "int64"
    assert set(frame["symbol"].unique()) == {"NQ"}
    assert int(frame["timestamp"].duplicated().sum()) == 0
    assert frame["timestamp"].is_monotonic_increasing
    local_dates = frame["timestamp"].dt.tz_convert(NY_TZ).dt.date
    assert local_dates.nunique() == 3_723
    assert sum(1 for day in local_dates.unique() if str(day) < "2026-01-01") == 3_423
    assert int((frame["timestamp"] < pd.Timestamp("2026-01-01", tz="UTC")).sum()) == 773_292
    pf = pq.ParquetFile(path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert path.stat().st_size < 100 * 1024 * 1024


def test_stored_nq_5m_matches_stored_1m_on_overlap_day():
    start = pd.Timestamp("2024-06-04 04:00:00+00:00")  # 2024-06-04 00:00 New York (EDT)
    end = pd.Timestamp("2024-06-05 04:00:00+00:00")
    one_path = ROOT / "data" / "intraday" / "interval=1m" / "symbol=NQ" / "part.parquet"
    five_path = ROOT / "data" / "intraday" / "interval=5m" / "symbol=NQ" / "part.parquet"
    minutes = pd.read_parquet(
        one_path,
        filters=[("timestamp", ">=", start), ("timestamp", "<", end)],
    )
    bars = pd.read_parquet(
        five_path,
        filters=[("timestamp", ">=", start), ("timestamp", "<", end)],
    )
    assert len(minutes) == 1_380
    assert len(bars) == 276

    local = minutes["timestamp"].dt.tz_convert(NY_TZ)
    bucket = local.dt.floor("5min").dt.tz_convert("UTC").dt.as_unit("ms")
    expected = (
        minutes.assign(_bucket=bucket)
        .groupby("_bucket", sort=True)
        .agg(
            open=("open", "first"),
            high=("high", "max"),
            low=("low", "min"),
            close=("close", "last"),
            volume=("volume", "sum"),
        )
        .reset_index()
        .rename(columns={"_bucket": "timestamp"})
    )
    actual = bars[["timestamp", "open", "high", "low", "close", "volume"]].reset_index(drop=True)
    assert expected["timestamp"].tolist() == actual["timestamp"].tolist()
    for col in ("open", "high", "low", "close"):
        assert np.array_equal(expected[col].to_numpy(), actual[col].to_numpy()), col
    assert np.array_equal(expected["volume"].to_numpy(), actual["volume"].to_numpy())


def test_manifest_records_stored_nq_5m_history():
    manifest = load_manifest(ROOT)
    entry = manifest["datasets"]["intraday_5m_NQ"]
    assert entry["rows"] == 841_056
    assert entry["date_range"] == [
        "2015-01-01T23:00:00+00:00",
        "2026-12-31T04:55:00+00:00",
    ]
    assert len(entry["sources"]) == 3
    assert entry["stats"]["derived_5m_bars"] == 830_043
    assert entry["stats"]["derived"]["complete_5m_bars"] == 800_013
    assert entry["stats"]["derived"]["partial_5m_bars"] == 30_030
    assert entry["stats"]["sessions_total"] == 3_723
    assert entry["stats"]["sessions_before_2026"] == 3_423
    assert entry["stats"]["full_rth_sessions_total"] == 2_971
    assert entry["stats"]["full_rth_sessions_before_2026"] == 2_734
    pass_block = manifest[PASS_NAME]
    assert pass_block["free_only"] is True
    assert pass_block["rows_before"] == 11_013
    assert pass_block["rows_after"] == 841_056
    assert pass_block["rows_added"] == 830_043
