"""Offline checks for the free data-gap fill, new symbols and FOMC calendar loader."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest

from marketdb.calendars import FOMC_TABLE_RELPATH, build_fomc_calendar_table, load_fomc_calendar
from marketdb.fetch_gaps import GapFetchError, build_derived_4h, validate_gap_intraday
from marketdb.symbols import is_futures_symbol, resolve_symbol, resolve_stored_symbol, resolve_yahoo_ticker

ROOT = Path(__file__).resolve().parents[1]


def test_new_futures_micros_and_index_symbols_resolve():
    es = resolve_symbol("ES")
    assert (es.symbol, es.yahoo_ticker, es.asset_class) == ("ES=F", "ES=F", "future")
    cl = resolve_symbol("CL")
    assert (cl.symbol, cl.yahoo_ticker, cl.asset_class) == ("CL=F", "CL=F", "future")
    for root in ("GC", "YM", "SI", "MES", "MNQ", "MGC", "SIL", "MYM", "M2K"):
        resolved = resolve_symbol(root)
        assert resolved.symbol == f"{root}=F"
        assert resolved.yahoo_ticker == f"{root}=F"
        assert resolved.asset_class == "future"
        assert resolve_stored_symbol(root) == f"{root}=F"
        assert is_futures_symbol(root) and is_futures_symbol(f"{root}=F")
    nq = resolve_symbol("NQ")
    assert (nq.symbol, nq.yahoo_ticker, nq.asset_class) == ("NQ", "NQ=F", "future")
    vix = resolve_symbol("VIX")
    assert (vix.symbol, vix.yahoo_ticker, vix.asset_class) == ("VIX", "^VIX", "index")
    tnx = resolve_symbol("TNX")
    assert (tnx.symbol, tnx.yahoo_ticker, tnx.asset_class) == ("TNX", "^TNX", "index")
    assert resolve_symbol("^TNX") == tnx
    assert resolve_yahoo_ticker("SPX") == "^GSPC"
    assert resolve_symbol("FTSE").yahoo_ticker == "^FTSE"
    dxy = resolve_symbol("DXY")
    assert (dxy.symbol, dxy.yahoo_ticker, dxy.asset_class) == ("DXY", "DX-Y.NYB", "fx")


def test_fomc_calendar_loader_resolves_dated_table():
    frame = load_fomc_calendar(ROOT)
    assert list(frame.columns) == [
        "decision_date",
        "decision_time_et",
        "decision_time_utc",
        "decision_datetime_utc",
        "year",
        "source",
        "source_url",
    ]
    assert len(frame) == 48
    assert str(frame["decision_date"].min().date()) == "2021-01-27"
    assert str(frame["decision_date"].max().date()) == "2026-12-09"
    assert set(frame["decision_time_et"]) == {"14:00"}
    jan = frame.loc[frame["decision_date"] == pd.Timestamp("2024-01-31")].iloc[0]
    jul = frame.loc[frame["decision_date"] == pd.Timestamp("2024-07-31")].iloc[0]
    assert jan["decision_time_utc"] == "19:00"
    assert jul["decision_time_utc"] == "18:00"
    assert "federalreserve.gov" in jan["source_url"]
    assert "14:00" in jan["decision_time_et"]
    path = ROOT / FOMC_TABLE_RELPATH
    assert path.exists()
    pf = pq.ParquetFile(path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"


def test_fomc_calendar_builder_and_fallback(tmp_path):
    # The builder writes the table; the loader reads it back.
    built = build_fomc_calendar_table(tmp_path) if (tmp_path / "config").exists() else None
    assert built is None
    cfg = tmp_path / "config"
    cfg.mkdir(parents=True)
    (cfg / "fomc_decision_dates.json").write_text(
        '{"source":"test Fed calendar","source_url":"https://www.federalreserve.gov/",'
        '"dates":["2024-01-31","2024-07-31"]}'
    )
    table = build_fomc_calendar_table(tmp_path)
    assert len(table) == 2
    loaded = load_fomc_calendar(tmp_path)
    assert len(loaded) == 2
    assert list(loaded["decision_time_et"]) == ["14:00", "14:00"]
    assert list(loaded["decision_time_utc"]) == ["19:00", "18:00"]


def test_new_gap_files_exist_with_expected_symbols():
    expected_daily = ["ES=F", "CL=F", "GC=F", "YM=F", "SI=F", "MES=F", "MNQ=F", "MGC=F", "SIL=F", "MYM=F", "M2K=F", "TNX", "FTSE", "NDX", "SPX", "DJI", "RUT", "XLK", "XLE", "XLF", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]
    for symbol in expected_daily:
        path = ROOT / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
        assert path.exists(), symbol
        df = pd.read_parquet(path, columns=["ticker"])
        assert set(df["ticker"].unique()) == {symbol}
        assert pq.ParquetFile(path).metadata.row_group(0).column(0).compression == "ZSTD"
    expected_intraday = [
        ("1h", "CL=F"), ("15m", "MNQ=F"), ("5m", "MNQ=F"), ("1h", "M2K=F"),
        ("15m", "VIX"), ("5m", "DXY"), ("5m", "TNX"), ("1m", "TNX"),
        ("15m", "AAPL"), ("5m", "TSLA"), ("5m", "META"),
        ("4h", "GLD"), ("4h", "NVDA"),
    ]
    for interval, symbol in expected_intraday:
        path = ROOT / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"
        assert path.exists(), (interval, symbol)
        df = pd.read_parquet(path, columns=["timestamp", "symbol"])
        assert not df.empty
        assert set(df["symbol"].unique()) == {symbol}
        assert str(df["timestamp"].dtype) == "datetime64[ms, UTC]"


def test_validate_gap_intraday_rejects_bad_spacing_and_grid():
    times = pd.to_datetime(["2026-12-30 14:30:00+00:00", "2026-12-30 14:35:00+00:00"], utc=True).astype("datetime64[ms, UTC]")
    frame = pd.DataFrame(
        {
            "timestamp": times,
            "open": [1.0, 1.0],
            "high": [1.1, 1.1],
            "low": [0.9, 0.9],
            "close": [1.05, 1.05],
            "volume": [10, 10],
            "symbol": ["GLD", "GLD"],
        }
    )
    with pytest.raises(GapFetchError, match="closer than interval 15m"):
        validate_gap_intraday(frame, "GLD", "15m")
    bad_grid = frame.copy()
    bad_grid["timestamp"] = pd.to_datetime(["2026-12-30 14:31:00+00:00", "2026-12-30 14:46:00+00:00"], utc=True).astype("datetime64[ms, UTC]")
    with pytest.raises(GapFetchError, match="not aligned to 15m grid"):
        validate_gap_intraday(bad_grid, "GLD", "15m")


def test_derived_4h_uses_utc_buckets_without_inventing_bars(tmp_path):
    rows = []
    for day in ("2026-12-29", "2026-12-30"):
        for minute in range(0, 26):
            ts = pd.Timestamp(f"{day} 09:30", tz="America/New_York") + pd.Timedelta(minutes=15 * minute)
            if ts >= pd.Timestamp(f"{day} 16:00", tz="America/New_York"):
                break
            rows.append(
                {
                    "timestamp": ts.tz_convert("UTC").as_unit("ms"),
                    "open": 10.0 + minute,
                    "high": 11.0 + minute,
                    "low": 9.0 + minute,
                    "close": 10.5 + minute,
                    "volume": 100 + minute,
                    "symbol": "GLD",
                }
            )
    frame = pd.DataFrame(rows)
    src = tmp_path / "data" / "intraday" / "interval=15m" / "symbol=GLD" / "part.parquet"
    src.parent.mkdir(parents=True)
    frame.to_parquet(src, index=False)
    info = build_derived_4h(
        tmp_path,
        "GLD_4h",
        {"symbol": "GLD", "source_interval": "15m"},
        log=lambda _line: None,
    )
    assert info["rows"] == 6  # three UTC 4h buckets per US session, two days
    stored = pd.read_parquet(tmp_path / "data" / "intraday" / "interval=4h" / "symbol=GLD" / "part.parquet")
    assert list(stored["timestamp"].dt.strftime("%H:%M").unique()) == ["12:00", "16:00", "20:00"]
    day1 = stored.iloc[:3]
    # Dec EST: 09:30 ET = 14:30Z -> bucket 12:00 has 6 15m bars (m=0..5),
    # bucket 16:00 has 16 bars (m=6..21), bucket 20:00 has 4 bars (m=22..25).
    assert day1["volume"].tolist() == [
        sum(100 + m for m in range(0, 6)),
        sum(100 + m for m in range(6, 22)),
        sum(100 + m for m in range(22, 26)),
    ]
    assert info["stats"]["buckets"] == 6
    assert info["stats"]["full_utc_buckets"] == 2
    assert info["stats"]["partial_utc_buckets"] == 4
