"""Offline checks for the lengthened NQ 5m history (derived from NQ 1m)."""

from __future__ import annotations

import gzip
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pytest

from marketdb.manifest import load_manifest, save_manifest
from marketdb.nq_5m import (
    GAP_CSV_SHA256,
    GAP_CSV_URL,
    GAP_PASS_NAME,
    PASS_NAME,
    YAHOO_TAIL_PASS_NAME,
    NqHistoryError,
    build_nq_5m_history,
    check_gap_price_jumps,
    derive_5m_bars,
    fill_nq_5m_gap,
    fill_nq_5m_yahoo_tail,
    merge_gap_5m,
    prepare_gap_1m,
    read_gap_nq_1m,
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


def _gap_raw(times_naive, base: float = 100.0, volume: int = 10) -> pd.DataFrame:
    idx = pd.DatetimeIndex(times_naive)
    return pd.DataFrame(
        {
            "datetime": idx.strftime("%Y-%m-%d %H:%M:%S"),
            "open": [base + i for i in range(len(idx))],
            "high": [base + i + 1.0 for i in range(len(idx))],
            "low": [base + i - 1.0 for i in range(len(idx))],
            "close": [base + i + 0.5 for i in range(len(idx))],
            "volume": [float(volume)] * len(idx),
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
    assert len(frame) == 843_400
    assert frame["timestamp"].iloc[0] == pd.Timestamp("2015-01-01 23:00:00+00:00")
    assert frame["timestamp"].iloc[-1] == pd.Timestamp("2026-12-31 21:55:00+00:00")
    assert list(frame.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(frame["timestamp"].dtype) == "datetime64[ms, UTC]"
    for col in ("open", "high", "low", "close"):
        assert str(frame[col].dtype) == "float64"
    assert str(frame["volume"].dtype) == "int64"
    assert set(frame["symbol"].unique()) == {"NQ"}
    assert int(frame["timestamp"].duplicated().sum()) == 0
    assert frame["timestamp"].is_monotonic_increasing
    local_dates = frame["timestamp"].dt.tz_convert(NY_TZ).dt.date
    assert local_dates.nunique() == 3_733
    assert sum(1 for day in local_dates.unique() if str(day) < "2026-01-01") == 3_423
    assert int((frame["timestamp"] < pd.Timestamp("2026-01-01", tz="UTC")).sum()) == 773_292
    gap_dates = {
        str(day)
        for day in local_dates.unique()
        if "2026-10-21" <= str(day) <= "2026-10-31"
    }
    assert gap_dates == {
        "2026-10-21",
        "2026-10-22",
        "2026-10-23",
        "2026-10-25",
        "2026-10-26",
        "2026-10-27",
        "2026-10-28",
        "2026-10-29",
        "2026-10-30",
    }
    tail = frame.loc[local_dates.astype(str) == "2026-12-31"]
    assert len(tail) == 203
    assert tail["timestamp"].iloc[0] == pd.Timestamp("2026-12-31 05:05:00+00:00")
    assert tail["timestamp"].iloc[-1] == pd.Timestamp("2026-12-31 21:55:00+00:00")
    tail_local = tail["timestamp"].dt.tz_convert(NY_TZ)
    tail_minutes = tail_local.dt.hour * 60 + tail_local.dt.minute
    assert int(((tail_minutes >= 9 * 60 + 30) & (tail_minutes < 16 * 60)).sum()) == 78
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


def test_stored_nq_5m_history_matches_gap_source_types_and_counts():
    manifest = load_manifest(ROOT)
    entry = manifest["datasets"]["intraday_5m_NQ"]
    assert entry["rows"] == 843_400
    assert entry["date_range"] == [
        "2015-01-01T23:00:00+00:00",
        "2026-12-31T21:55:00+00:00",
    ]
    assert len(entry["sources"]) == 5
    gap_source = entry["sources"][3]
    assert gap_source["url"] == GAP_CSV_URL
    assert gap_source["sha256"] == GAP_CSV_SHA256
    assert gap_source["rows"] == 10_680
    tail_source = entry["sources"][4]
    assert tail_source["url"] == "https://finance.yahoo.com/quote/NQ=F"
    assert tail_source["rows"] == 208
    assert tail_source["fetched_rows"] == 13_344
    assert tail_source["range"] == [
        "2026-10-30T21:00:00+00:00",
        "2026-12-31T21:55:00+00:00",
    ]
    assert entry["stats"]["derived_5m_bars"] == 830_043
    assert entry["stats"]["derived"]["complete_5m_bars"] == 800_013
    assert entry["stats"]["derived"]["partial_5m_bars"] == 30_030
    assert entry["stats"]["sessions_total"] == 3_733
    assert entry["stats"]["sessions_before_2026"] == 3_423
    assert entry["stats"]["full_rth_sessions_total"] == 2_980
    assert entry["stats"]["full_rth_sessions_before_2026"] == 2_734
    assert entry["stats"]["rth_dates"] == 3_091
    assert entry["stats"]["early_close_rth_sessions"] == 100
    assert entry["stats"]["missing_gap"] is None
    gap = entry["stats"]["gap_fill"]
    assert gap["source_url"] == GAP_CSV_URL
    assert gap["source_sha256"] == GAP_CSV_SHA256
    assert gap["source_rows_total"] == 846_258
    assert gap["gap_rows_used"] == 10_680
    assert gap["derived_5m_bars"] == 2_136
    assert gap["complete_5m_bars"] == 2_136
    assert gap["partial_5m_bars"] == 0
    assert gap["sessions_added"] == 9
    assert gap["bars_per_session"] == {
        "2026-10-21": 276,
        "2026-10-22": 276,
        "2026-10-23": 204,
        "2026-10-25": 72,
        "2026-10-26": 276,
        "2026-10-27": 276,
        "2026-10-28": 276,
        "2026-10-29": 276,
        "2026-10-30": 204,
    }
    assert gap["duplicate_timestamps"] == 0
    assert gap["overlap_timestamps"] == 0
    assert gap["gap_days_after"] == 0
    assert gap["remaining_gap_dates"] == []
    assert gap["price_jump_check"]["flagged_dates"] == []
    tail = entry["stats"]["yahoo_tail_fill"]
    assert tail["fetched_rows"] == 13_344
    assert tail["fetched_first_bar"] == "2026-10-21T04:05:00+00:00"
    assert tail["fetched_last_bar"] == "2026-12-31T21:55:00+00:00"
    assert tail["rows_added"] == 208
    assert tail["rows_added_first_bar"] == "2026-10-30T21:00:00+00:00"
    assert tail["rows_added_last_bar"] == "2026-12-31T21:55:00+00:00"
    assert tail["bars_per_session"] == {
        "2026-10-30": 1,
        "2026-11-04": 1,
        "2026-11-11": 1,
        "2026-11-12": 1,
        "2026-12-28": 1,
        "2026-12-31": 203,
    }
    assert tail["session_dates_added"] == ["2026-12-31"]
    assert tail["sessions_added"] == 1
    assert tail["overlap_timestamps_kept_stored"] == 13_136
    assert tail["duplicate_timestamps"] == 0
    assert tail["existing_rows_changed"] is False
    assert tail["zero_volume_bars_added"] == 2
    assert tail["price_check"]["flagged_dates"] == []
    assert tail["price_check"]["start_boundary"]["open_change_pct"] == pytest.approx(-0.014384349827389897)
    pass_block = manifest[PASS_NAME]
    assert pass_block["free_only"] is True
    assert pass_block["rows_before"] == 11_013
    assert pass_block["rows_after"] == 841_056
    assert pass_block["rows_added"] == 830_043
    gap_pass = manifest[GAP_PASS_NAME]
    assert gap_pass["free_only"] is True
    assert gap_pass["paid_spend_usd"] == 0
    assert gap_pass["login_required"] is False
    assert gap_pass["source_url"] == GAP_CSV_URL
    assert gap_pass["source_sha256"] == GAP_CSV_SHA256
    assert gap_pass["rows_before"] == 841_056
    assert gap_pass["rows_after"] == 843_192
    assert gap_pass["rows_added"] == 2_136
    assert gap_pass["sessions_added"] == 9
    assert gap_pass["gap_days_after"] == 0
    tail_pass = manifest[YAHOO_TAIL_PASS_NAME]
    assert tail_pass["free_only"] is True
    assert tail_pass["paid_spend_usd"] == 0
    assert tail_pass["login_required"] is False
    assert tail_pass["source_url"] == "https://finance.yahoo.com/quote/NQ=F"
    assert tail_pass["rows_before"] == 843_192
    assert tail_pass["rows_after"] == 843_400
    assert tail_pass["rows_added"] == 208
    assert tail_pass["sessions_before"] == 3_732
    assert tail_pass["sessions_after"] == 3_733
    assert tail_pass["sessions_added"] == 1
    assert tail_pass["existing_rows_changed"] is False
    assert tail_pass["no_bars_invented"] is True


def test_read_gap_nq_1m_checks_sha_and_parses_gzip_csv():
    csv = (
        "# alfordlabs symbol=NQ kind=future pv=20 tick=0.25 bars=1min tz=America/New_York\n"
        "datetime,open,high,low,close,volume\n"
        "2026-10-21 00:00:00,100.0,101.0,99.0,100.5,10.0\n"
        "2026-10-21 00:01:00,100.5,101.5,100.0,101.0,12.0\n"
    ).encode("utf-8")
    blob = gzip.compress(csv)
    digest = hashlib.sha256(blob).hexdigest()
    raw, meta = read_gap_nq_1m(blob, expected_sha256=digest)
    assert len(raw) == 2
    assert list(raw.columns) == ["datetime", "open", "high", "low", "close", "volume"]
    assert meta == {
        "url": GAP_CSV_URL,
        "sha256": digest,
        "bytes": len(blob),
        "rows_total": 2,
    }
    with pytest.raises(NqHistoryError, match="sha256"):
        read_gap_nq_1m(blob, expected_sha256="0" * 64)


def test_prepare_gap_1m_filters_new_york_dates_and_resamples_to_5m():
    outside_before = _gap_raw(pd.date_range("2026-10-20 23:55", periods=5, freq="1min"), base=10.0)
    first = _gap_raw(pd.date_range("2026-10-21 00:00", periods=10, freq="1min"), base=100.0)
    last = _gap_raw(pd.date_range("2026-10-30 16:55", periods=5, freq="1min"), base=200.0)
    outside_after = _gap_raw(pd.date_range("2026-11-01 18:00", periods=5, freq="1min"), base=300.0)
    raw = pd.concat([outside_before, first, last, outside_after], ignore_index=True)

    prepared = prepare_gap_1m(raw)
    assert len(prepared) == 15
    assert list(prepared.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert prepared["timestamp"].iloc[0] == pd.Timestamp("2026-10-21 04:00:00+00:00")
    assert prepared["timestamp"].iloc[-1] == pd.Timestamp("2026-10-30 20:59:00+00:00")
    assert set(prepared["symbol"]) == {"NQ"}

    bars, stats = derive_5m_bars(prepared, "NQ")
    assert bars["timestamp"].tolist() == [
        pd.Timestamp("2026-10-21 04:00:00+00:00"),
        pd.Timestamp("2026-10-21 04:05:00+00:00"),
        pd.Timestamp("2026-10-30 20:55:00+00:00"),
    ]
    assert bars["open"].tolist() == [100.0, 105.0, 200.0]
    assert bars["high"].tolist() == [105.0, 110.0, 205.0]
    assert bars["low"].tolist() == [99.0, 104.0, 199.0]
    assert bars["close"].tolist() == [104.5, 109.5, 204.5]
    assert bars["volume"].tolist() == [50, 50, 50]
    assert stats["source_rows"] == 15
    assert stats["output_rows"] == 3
    assert stats["complete_5m_bars"] == 3
    assert stats["partial_5m_bars"] == 0
    assert stats["sessions"] == 2


def test_merge_gap_5m_prefers_existing_overlap_and_never_duplicates():
    existing = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2026-10-21 04:00:00+00:00"),
                pd.Timestamp("2026-11-01 23:10:00+00:00"),
            ]
        ),
        base=300.0,
    )
    gap = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2026-10-21 04:00:00+00:00"),
                pd.Timestamp("2026-10-21 04:05:00+00:00"),
            ]
        ),
        base=900.0,
    )
    out, stats = merge_gap_5m(existing, gap)
    assert out["timestamp"].tolist() == [
        pd.Timestamp("2026-10-21 04:00:00+00:00"),
        pd.Timestamp("2026-10-21 04:05:00+00:00"),
        pd.Timestamp("2026-11-01 23:10:00+00:00"),
    ]
    assert out.loc[0, "open"] == pytest.approx(300.0)
    assert out.loc[1, "open"] == pytest.approx(901.0)
    assert out.loc[2, "open"] == pytest.approx(301.0)
    assert out["timestamp"].duplicated().sum() == 0
    assert stats["rows_before"] == 2
    assert stats["rows_added"] == 1
    assert stats["gap_bars"] == 2
    assert stats["overlap_timestamps"] == 1
    assert stats["duplicate_timestamps"] == 0


def test_check_gap_price_jumps_flags_far_boundary_date():
    existing = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2026-10-20 23:55:00+00:00"),
                pd.Timestamp("2026-11-01 23:10:00+00:00"),
            ]
        ),
        base=100.0,
    )
    existing.loc[1, ["open", "high", "low", "close"]] = [102.0, 103.0, 101.5, 102.5]
    clean = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2026-10-21 04:00:00+00:00"),
                pd.Timestamp("2026-10-30 20:55:00+00:00"),
            ]
        ),
        base=100.6,
    )
    clean.loc[1, ["open", "high", "low", "close"]] = [101.0, 102.0, 100.5, 102.0]
    check = check_gap_price_jumps(existing, clean)
    assert check["flagged_dates"] == []
    assert check["start_boundary"]["open_change_pct"] == pytest.approx(
        (100.6 / 100.5 - 1) * 100
    )
    assert check["end_boundary"]["close_change_pct"] == pytest.approx(
        (102.5 / 102.0 - 1) * 100
    )

    far = clean.copy()
    far.loc[1, ["open", "high", "low", "close"]] = [150.0, 151.0, 149.0, 150.5]
    flagged = check_gap_price_jumps(existing, far)
    assert flagged["flagged_dates"] == ["2026-10-30"]
    assert flagged["end_boundary"]["open_change_pct"] < -30.0


def _write_gap_fixture(root: Path) -> None:
    existing = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2026-10-20 23:55:00+00:00"),
                pd.Timestamp("2026-11-01 23:10:00+00:00"),
            ]
        ),
        base=1000.0,
    )
    existing.loc[1, ["open", "high", "low", "close"]] = [1015.0, 1016.0, 1014.5, 1015.5]
    path = root / "data" / "intraday" / "interval=5m" / "symbol=NQ" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    existing.to_parquet(path, index=False)
    save_manifest(
        {
            "schema": 1,
            "datasets": {
                "daily_us_stocks": {"rows": 1},
                "intraday_5m_NQ": {
                    "rows": 2,
                    "sources": [{"name": "existing fixture"}],
                    "stats": {"derived_5m_bars": 1, "existing_yahoo_5m_bars_kept": 1},
                },
            },
            "venues": {},
            PASS_NAME: {"rows_after": 2},
        },
        root,
    )


def test_fill_nq_5m_gap_merges_only_gap_rows_and_updates_manifest(tmp_path):
    _write_gap_fixture(tmp_path)
    outside_before = _gap_raw(pd.date_range("2026-10-20 23:55", periods=5, freq="1min"), base=900.0)
    gap_first = _gap_raw(pd.date_range("2026-10-21 00:00", periods=10, freq="1min"), base=1000.0)
    gap_last = _gap_raw(pd.date_range("2026-10-30 16:55", periods=5, freq="1min"), base=1010.0)
    outside_after = _gap_raw(pd.date_range("2026-11-01 18:00", periods=5, freq="1min"), base=1300.0)
    raw = pd.concat([outside_before, gap_first, gap_last, outside_after], ignore_index=True)
    meta = {
        "url": GAP_CSV_URL,
        "sha256": GAP_CSV_SHA256,
        "bytes": 1234,
        "rows_total": len(raw),
    }

    info = fill_nq_5m_gap(tmp_path, gap_raw=raw, gap_meta=meta, log=lambda _line: None)

    out_path = tmp_path / "data" / "intraday" / "interval=5m" / "symbol=NQ" / "part.parquet"
    out = pd.read_parquet(out_path)
    assert out["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ").tolist() == [
        "2026-10-20T23:55:00Z",
        "2026-10-21T04:00:00Z",
        "2026-10-21T04:05:00Z",
        "2026-10-30T20:55:00Z",
        "2026-11-01T23:10:00Z",
    ]
    assert out.loc[0, "close"] == pytest.approx(1000.5)
    assert out.loc[1, "open"] == pytest.approx(1000.0)
    assert out.loc[2, "open"] == pytest.approx(1005.0)
    assert out.loc[3, "open"] == pytest.approx(1010.0)
    assert out.loc[4, "close"] == pytest.approx(1015.5)
    assert list(out.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["volume"].dtype) == "int64"
    assert out["timestamp"].duplicated().sum() == 0
    pf = pq.ParquetFile(out_path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["intraday_5m_NQ"]
    assert entry["rows"] == 5
    assert entry["date_range"] == [
        "2026-10-20T23:55:00+00:00",
        "2026-11-01T23:10:00+00:00",
    ]
    assert len(entry["sources"]) == 2
    source = entry["sources"][-1]
    assert source["url"] == GAP_CSV_URL
    assert source["sha256"] == GAP_CSV_SHA256
    assert source["rows"] == 15
    assert entry["stats"]["sessions_total"] == 4
    assert entry["stats"]["missing_gap"] is None
    assert entry["stats"]["derived_5m_bars"] == 1
    gap = entry["stats"]["gap_fill"]
    assert gap["source_url"] == GAP_CSV_URL
    assert gap["source_sha256"] == GAP_CSV_SHA256
    assert gap["source_rows_total"] == len(raw)
    assert gap["gap_rows_used"] == 15
    assert gap["derived_5m_bars"] == 3
    assert gap["complete_5m_bars"] == 3
    assert gap["partial_5m_bars"] == 0
    assert gap["sessions_added"] == 2
    assert gap["bars_per_session"] == {"2026-10-21": 2, "2026-10-30": 1}
    assert gap["duplicate_timestamps"] == 0
    assert gap["overlap_timestamps"] == 0
    assert gap["gap_days_after"] == 0
    assert gap["remaining_gap_dates"] == []
    assert gap["price_jump_check"]["flagged_dates"] == []
    pass_block = manifest[GAP_PASS_NAME]
    assert pass_block["free_only"] is True
    assert pass_block["paid_spend_usd"] == 0
    assert pass_block["login_required"] is False
    assert pass_block["source_url"] == GAP_CSV_URL
    assert pass_block["source_sha256"] == GAP_CSV_SHA256
    assert pass_block["rows_before"] == 2
    assert pass_block["rows_after"] == 5
    assert pass_block["rows_added"] == 3
    assert pass_block["sessions_added"] == 2
    assert pass_block["gap_days_after"] == 0
    assert manifest[PASS_NAME] == {"rows_after": 2}
    assert info["rows"] == 5
    assert info["rows_added"] == 3
    assert "intraday.5m.NQ" in manifest["venues"]


def test_fill_nq_5m_yahoo_tail_adds_only_missing_bars_and_keeps_existing(tmp_path):
    existing = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2024-06-04 13:30:00+00:00"),
                pd.Timestamp("2024-06-04 13:35:00+00:00"),
            ]
        ),
        base=900.0,
    )
    path = tmp_path / "data" / "intraday" / "interval=5m" / "symbol=NQ" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    existing.to_parquet(path, index=False)
    save_manifest(
        {
            "schema": 1,
            "datasets": {
                "daily_us_stocks": {"rows": 1},
                "intraday_5m_NQ": {
                    "rows": 2,
                    "sources": [{"name": "existing fixture"}],
                    "stats": {"sessions_total": 1},
                },
            },
            "venues": {},
            PASS_NAME: {"rows_after": 2},
        },
        tmp_path,
    )

    yahoo = _five_minute_bars(
        pd.DatetimeIndex(
            [
                pd.Timestamp("2024-06-04 13:30:00+00:00"),
                pd.Timestamp("2024-06-04 13:40:00+00:00"),
                pd.Timestamp("2024-06-04 13:45:00+00:00"),
                pd.Timestamp("2024-06-05 13:30:00+00:00"),
            ]
        ),
        base=905.0,
    )

    info = fill_nq_5m_yahoo_tail(
        tmp_path,
        yahoo_frame=yahoo,
        as_of_utc="2024-06-06T12:00:00Z",
        log=lambda _line: None,
    )

    out = pd.read_parquet(path)
    assert out["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ").tolist() == [
        "2024-06-04T13:30:00Z",
        "2024-06-04T13:35:00Z",
        "2024-06-04T13:40:00Z",
        "2024-06-04T13:45:00Z",
        "2024-06-05T13:30:00Z",
    ]
    assert out.loc[0, "open"] == pytest.approx(900.0)
    assert out.loc[2, "open"] == pytest.approx(906.0)
    assert out.loc[3, "open"] == pytest.approx(907.0)
    assert out.loc[4, "open"] == pytest.approx(908.0)
    assert out["timestamp"].duplicated().sum() == 0
    assert list(out.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    pf = pq.ParquetFile(path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["intraday_5m_NQ"]
    assert entry["rows"] == 5
    assert entry["date_range"] == [
        "2024-06-04T13:30:00+00:00",
        "2024-06-05T13:30:00+00:00",
    ]
    assert len(entry["sources"]) == 2
    source = entry["sources"][-1]
    assert source["url"] == "https://finance.yahoo.com/quote/NQ=F"
    assert source["rows"] == 3
    assert entry["stats"]["sessions_total"] == 2
    tail = entry["stats"]["yahoo_tail_fill"]
    assert tail["rows_added"] == 3
    assert tail["sessions_added"] == 1
    assert tail["bars_per_session"] == {"2024-06-04": 2, "2024-06-05": 1}
    assert tail["overlap_timestamps_kept_stored"] == 1
    assert tail["overlap_ohlc_diff_rows"] == 1
    assert tail["existing_rows_changed"] is False
    assert tail["duplicate_timestamps"] == 0
    assert tail["price_check"]["flagged_dates"] == []
    pass_block = manifest[YAHOO_TAIL_PASS_NAME]
    assert pass_block["free_only"] is True
    assert pass_block["paid_spend_usd"] == 0
    assert pass_block["login_required"] is False
    assert pass_block["rows_before"] == 2
    assert pass_block["rows_after"] == 5
    assert pass_block["rows_added"] == 3
    assert pass_block["sessions_added"] == 1
    assert pass_block["existing_rows_changed"] is False
    assert pass_block["no_bars_invented"] is True
    assert manifest[PASS_NAME] == {"rows_after": 2}
    assert info["rows_added"] == 3
    assert info["rows_after"] == 5
    assert "intraday.5m.NQ" in manifest["venues"]
