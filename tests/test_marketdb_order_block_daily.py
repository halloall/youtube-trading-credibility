"""Checks for the five order-block daily series (2027-01-02)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from marketdb.manifest import load_manifest, save_manifest
from marketdb.order_block_daily import (
    IPO_FIRST_TRADING_DATES,
    ORDER_BLOCK_SYMBOLS,
    PASS_NAME,
    fetch_order_block_daily,
    pre_ipo_filter,
    snowflake_sanity_snapshot,
)
from marketdb.storage import DAILY_COLUMNS, FULL_COMPRESSION_LEVEL, write_parquet

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_ROWS = {"NET": 1835, "SAP": 7874, "SNOW": 1581, "TEAM": 2780, "ZS": 2211}
EXPECTED_FIRST = {
    "NET": "2019-09-13",
    "SAP": "1995-09-18",
    "SNOW": "2020-09-16",
    "TEAM": "2015-12-10",
    "ZS": "2018-03-16",
}


def _frame(rows: list[tuple[str, float, int]], ticker: str) -> pd.DataFrame:
    data = []
    for day, close, volume in rows:
        data.append(
            {
                "date": day,
                "open": close,
                "high": close + 1.0,
                "low": close - 1.0,
                "close": close,
                "adj_close": close,
                "volume": volume,
                "ticker": ticker,
            }
        )
    return pd.DataFrame(data, columns=DAILY_COLUMNS)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_pre_ipo_filter_drops_team_placeholder_and_snow_bogus_rows():
    team = _frame([("2015-12-09", 21.0, 0), ("2015-12-10", 27.78, 15009100)], "TEAM")
    filtered, dropped, dates = pre_ipo_filter(team, "TEAM")
    assert dropped == 1
    assert dates == ["2015-12-09"]
    assert filtered["date"].astype(str).tolist() == ["2015-12-10"]

    snow = _frame(
        [
            ("2016-06-01", 7.75, 100),
            ("2020-09-15", 7.75, 100),
            ("2020-09-16", 253.93, 36099700),
            ("2020-09-17", 227.54, 11907500),
        ],
        "SNOW",
    )
    raw_check = snowflake_sanity_snapshot(snow)
    assert raw_check["pre_ipo_rows"] == 2
    assert raw_check["year_2016_rows"] == 1
    assert raw_check["close_7_75_rows"] == 2
    assert raw_check["passes"] is False
    filtered, dropped, dates = pre_ipo_filter(snow, "SNOW")
    assert dropped == 2
    assert dates == ["2016-06-01", "2020-09-15"]
    stored_check = snowflake_sanity_snapshot(filtered)
    assert stored_check["passes"] is True
    assert stored_check["starts"] == "2020-09-16"
    assert filtered["date"].astype(str).tolist() == ["2020-09-16", "2020-09-17"]

    net = _frame([("2019-09-13", 18.0, 35993700)], "NET")
    filtered, dropped, dates = pre_ipo_filter(net, "NET")
    assert dropped == 0 and dates == []
    assert len(filtered) == 1


def test_fetch_writes_files_and_preserves_existing_and_manifest(tmp_path):
    daily_root = tmp_path / "data" / "daily"
    spy_path = daily_root / "ticker=SPY" / "part.parquet"
    write_parquet(_frame([("2018-01-02", 270.0, 1000)], "SPY"), spy_path, FULL_COMPRESSION_LEVEL)
    spy_sha = _sha(spy_path)
    save_manifest(
        {
            "schema": 1,
            "generated_at": None,
            "datasets": {
                "daily_us_stocks": {
                    "path": "data/daily",
                    "layout": "data/daily/ticker=XXX/part.parquet",
                    "interval": "1d",
                    "source": "Yahoo Finance via yfinance",
                    "pull_time": "2026-12-30T03:56:12+00:00",
                    "rows": 1,
                    "date_range": ["2018-01-02", "2018-01-02"],
                    "symbols": ["SPY"],
                    "symbol_count": 1,
                    "requested_symbol_count": 1,
                    "missing_requested_symbols": [],
                    "failed_symbols": [],
                    "partial": False,
                    "columns": DAILY_COLUMNS,
                    "compression": {"codec": "zstd", "level": 17},
                    "gaps_noted": [],
                    "notes": [],
                    "close_only_rule": {"cutoff": "2000-01-01"},
                    "close_only": {"rows": 1, "rows_close_only": 110, "rows_close_only_before_2000": 20},
                    "exclusions": {"HUBB": {"start_date": "1994-10-31"}},
                    "venue_notes": {"NDX": "index"},
                }
            },
        },
        tmp_path,
    )
    frames = {
        "NET": _frame([("2019-09-13", 18.0, 35993700), ("2019-09-16", 18.63, 9758100)], "NET"),
        "SAP": _frame([("1995-09-18", 13.25, 1200), ("1995-09-19", 13.38, 12000)], "SAP"),
        "SNOW": _frame(
            [("2016-06-01", 7.75, 100), ("2020-09-16", 253.93, 36099700), ("2020-09-17", 227.54, 11907500)],
            "SNOW",
        ),
        "TEAM": _frame([("2015-12-09", 21.0, 0), ("2015-12-10", 27.78, 15009100)], "TEAM"),
        "ZS": _frame([("2018-03-16", 33.0, 16931900)], "ZS"),
    }
    calls: list[tuple[list[str], str]] = []

    def fake_fetch(tickers, *, period, log):
        calls.append((list(tickers), period))
        return frames, [], []

    result = fetch_order_block_daily(
        tmp_path, fetch=fake_fetch, log=lambda _line: None
    )

    assert calls == [(["NET", "SAP", "SNOW", "TEAM", "ZS"], "max")]
    assert result["rows_added"] == 2 + 2 + 2 + 1 + 1
    assert result["rows_dropped_pre_ipo"] == 2  # SNOW 2016 row + TEAM placeholder
    assert _sha(spy_path) == spy_sha
    for symbol in ORDER_BLOCK_SYMBOLS:
        path = daily_root / f"ticker={symbol}" / "part.parquet"
        assert path.is_file()
        pf = pq.ParquetFile(path)
        assert pf.schema_arrow.field("date").type == pa.date32()
        assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
        frame = pd.read_parquet(path)
        assert list(frame.columns) == DAILY_COLUMNS
        assert set(frame["ticker"]) == {symbol}
        assert pd.to_datetime(frame["date"]).is_monotonic_increasing
        assert pd.to_datetime(frame["date"]).min() >= pd.Timestamp(
            IPO_FIRST_TRADING_DATES[symbol]
        )
    snow = pd.read_parquet(daily_root / "ticker=SNOW" / "part.parquet")
    assert str(pd.to_datetime(snow["date"]).min().date()) == "2020-09-16"

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["daily_us_stocks"]
    assert entry["rows"] == 1 + 8
    assert entry["symbol_count"] == 6
    assert entry["requested_symbol_count"] == 1
    assert entry["missing_requested_symbols"] == []
    assert entry["partial"] is False
    assert entry["exclusions"] == {"HUBB": {"start_date": "1994-10-31"}}
    assert entry["venue_notes"] == {"NDX": "index"}
    assert entry["close_only"]["rows"] == 9
    assert entry["close_only"]["rows_close_only"] == 110
    block = manifest[PASS_NAME]
    assert block["free_only"] is True
    assert block["paid_spend_usd"] == 0
    assert block["login_required"] is False
    assert block["rows_added"] == 8
    assert block["rows_dropped_pre_ipo"] == 2
    assert block["existing_rows_changed"] is False
    assert block["no_bars_invented"] is True
    assert block["symbol_details"]["TEAM"]["rows_dropped_pre_ipo"] == 1
    assert block["symbol_details"]["SNOW"]["snowflake_sanity_check"]["passes"] is True
    assert block["symbol_details"]["SAP"]["date_range"] == ["1995-09-18", "1995-09-19"]


def test_stored_order_block_daily_files_and_manifest():
    assert FULL_COMPRESSION_LEVEL == 17
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    entry = manifest["datasets"]["daily_us_stocks"]
    block = manifest[PASS_NAME]
    assert entry["symbol_count"] == 574
    assert entry["rows"] == 4_782_840
    assert block["rows_added"] == 16_281
    assert block["rows_dropped_pre_ipo"] == 1
    assert block["existing_rows_changed"] is False
    assert block["no_bars_invented"] is True
    assert block["free_only"] is True
    assert block["paid_spend_usd"] == 0
    assert block["login_required"] is False
    assert block["symbols"] == list(ORDER_BLOCK_SYMBOLS)
    assert set(block["symbol_details"]) == set(ORDER_BLOCK_SYMBOLS)
    assert block["snowflake_stored_check"]["passes"] is True
    assert block["snowflake_stored_check"]["starts"] == "2020-09-16"
    assert block["snowflake_stored_check"]["year_2016_rows"] == 0
    assert block["snowflake_stored_check"]["close_7_75_rows"] == 0
    assert block["symbol_details"]["TEAM"]["rows_dropped_pre_ipo"] == 1
    assert block["symbol_details"]["TEAM"]["dates_dropped_pre_ipo"] == ["2015-12-09"]

    for symbol in ORDER_BLOCK_SYMBOLS:
        path = ROOT / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
        frame = pd.read_parquet(path)
        dates = pd.to_datetime(frame["date"])
        assert len(frame) == EXPECTED_ROWS[symbol], symbol
        assert str(dates.min().date()) == EXPECTED_FIRST[symbol], symbol
        assert dates.max().strftime("%Y-%m-%d") == "2026-12-31", symbol
        assert list(frame.columns) == DAILY_COLUMNS
        assert set(frame["ticker"]) == {symbol}
        assert frame["volume"].dtype == "int64"
        assert not dates.duplicated().any()
        assert dates.min() >= pd.Timestamp(IPO_FIRST_TRADING_DATES[symbol])
        pf = pq.ParquetFile(path)
        assert pf.schema_arrow.field("date").type == pa.date32()
        assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
        detail = block["symbol_details"][symbol]
        assert detail["rows"] == len(frame)
        assert detail["sha256"] == _sha(path)
        assert detail["size_bytes"] == path.stat().st_size
    snow = pd.read_parquet(ROOT / "data" / "daily" / "ticker=SNOW" / "part.parquet")
    snow_dates = pd.to_datetime(snow["date"])
    assert (snow_dates < pd.Timestamp("2020-09-16")).sum() == 0
    assert (snow_dates.dt.year == 2016).sum() == 0
    assert ((snow["close"] - 7.75).abs() < 0.005).sum() == 0
