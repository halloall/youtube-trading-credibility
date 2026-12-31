"""Offline tests for the ES futures ticker rule and the missing-series fill (2026-12-31)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest

from marketdb import deepcheck
from marketdb import fetch_ticker_fill as ft
from marketdb.fetch_data_block import intraday_market_class
from marketdb.manifest import load_manifest, save_manifest
from marketdb.storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    INTRADAY_COLUMNS,
    normalize_daily,
    write_parquet,
)
from backtest.equity import equity_1h_coverage, equity_symbols
from marketdb.symbols import (
    is_futures_symbol,
    resolve_stored_symbol,
    resolve_symbol,
    resolve_yahoo_ticker,
)

ROOT = Path(__file__).resolve().parents[1]


def _intraday_raw(symbol: str, start: str, periods: int, freq: str, price: float) -> pd.DataFrame:
    times = pd.date_range(start, periods=periods, freq=freq, tz="UTC")
    close = [price + index * 0.25 for index in range(periods)]
    return pd.DataFrame(
        {
            "timestamp": times,
            "open": close,
            "high": [value + 1.0 for value in close],
            "low": [value - 1.0 for value in close],
            "close": close,
            "volume": [100 for _ in range(periods)],
            "symbol": [symbol for _ in range(periods)],
        }
    )


def _daily_raw(symbol: str) -> pd.DataFrame:
    frame = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31"]),
            "open": [1.00, 1.01, 1.02, 1.03],
            "high": [1.05, 1.06, 0.99, 1.07],  # 2026-12-30 high is below close -> repaired
            "low": [0.95, 0.96, 0.97, 0.98],
            "close": [1.00, 1.01, 1.02, 1.03],
            "adj_close": [1.00, 1.01, 1.02, 1.03],
            "volume": [0, 0, 0, 0],
            "ticker": [symbol for _ in range(4)],
        }
    )
    return normalize_daily(frame, symbol)


def _seed_repo(root: Path) -> None:
    """Seed a tiny repo with existing Eversource ES stock files and manifest."""
    es_daily = normalize_daily(
        pd.DataFrame(
            {
                "date": pd.to_datetime(["2026-12-28", "2026-12-29", "2026-12-30"]),
                "open": [70.0, 70.1, 70.2],
                "high": [71.0, 71.1, 71.2],
                "low": [69.5, 69.6, 69.7],
                "close": [70.5, 70.6, 70.7],
                "adj_close": [70.5, 70.6, 70.7],
                "volume": [1000, 1000, 1000],
                "ticker": ["ES", "ES", "ES"],
            }
        ),
        "ES",
    )
    es_1h = _intraday_raw("ES", "2026-12-29 14:30:00+00:00", 7, "1h", 70.0)
    write_parquet(
        es_daily,
        root / "data" / "daily" / "ticker=ES" / "part.parquet",
        FULL_COMPRESSION_LEVEL,
        columns=DAILY_COLUMNS,
    )
    write_parquet(
        es_1h[INTRADAY_COLUMNS],
        root / "data" / "intraday" / "interval=1h" / "symbol=ES" / "part.parquet",
        FULL_COMPRESSION_LEVEL,
        columns=INTRADAY_COLUMNS,
    )
    save_manifest(
        {
            "schema": 1,
            "datasets": {
                "daily_us_stocks": {
                    "symbols": ["ES"],
                    "symbol_count": 1,
                    "requested_symbol_count": 1,
                    "rows": 3,
                    "notes": [],
                    "source": ft.YAHOO_DAILY_SOURCE,
                    "pull_time": "2026-12-31T00:00:00+00:00",
                }
            },
            "samples": {},
            "venues": {},
        },
        root,
    )


def _fake_fetchers(monkeypatch, empty_intraday: tuple[str, str] | None = None):
    calls: list[tuple[str, str]] = []

    def fake_intraday(ticker, interval, *, period, integer_volume, attempts=3, log=print):
        calls.append((ticker, interval))
        if empty_intraday == (ticker, interval):
            return None
        if ticker == "ES=F" and interval == "5m":
            frame = _intraday_raw("ES=F", "2026-12-30 14:00:00+00:00", 5, "5min", 7000.0)
            extra = _intraday_raw("ES=F", "2026-12-31 14:00:00+00:00", 2, "5min", 7001.0)
            return pd.concat([frame, extra], ignore_index=True)
        if ticker == "ES=F" and interval == "15m":
            frame = _intraday_raw("ES=F", "2026-12-30 14:00:00+00:00", 5, "15min", 7000.0)
            extra = _intraday_raw("ES=F", "2026-12-31 14:00:00+00:00", 2, "15min", 7001.0)
            return pd.concat([frame, extra], ignore_index=True)
        if ticker == "ES=F" and interval == "1h":
            frame = _intraday_raw("ES=F", "2026-12-30 14:00:00+00:00", 5, "1h", 7000.0)
            extra = _intraday_raw("ES=F", "2026-12-31 14:00:00+00:00", 2, "1h", 7001.0)
            return pd.concat([frame, extra], ignore_index=True)
        if ticker == "NQ=F" and interval == "15m":
            frame = _intraday_raw("NQ=F", "2026-12-30 14:00:00+00:00", 5, "15min", 27000.0)
            extra = _intraday_raw("NQ=F", "2026-12-31 14:00:00+00:00", 2, "15min", 27001.0)
            return pd.concat([frame, extra], ignore_index=True)
        if ticker == "MRVL" and interval == "5m":
            frame = _intraday_raw("MRVL", "2026-12-30 14:30:00+00:00", 78, "5min", 150.0)
            extra = _intraday_raw("MRVL", "2026-12-31 14:30:00+00:00", 5, "5min", 151.0)
            return pd.concat([frame, extra], ignore_index=True)
        raise AssertionError(f"unexpected Yahoo intraday request: {ticker} {interval}")

    daily_calls: list[list[str]] = []

    def fake_daily(tickers, *, period="max", log=print, **_kwargs):
        daily_calls.append(list(tickers))
        if list(tickers) == ["EURAUD=X"]:
            raw = _daily_raw("EURAUD=X")
            return {"EURAUD=X": raw}, [], []
        return {}, list(tickers), ["unexpected daily ticker"]

    monkeypatch.setattr(ft, "fetch_intraday_yahoo", fake_intraday)
    monkeypatch.setattr(ft, "fetch_daily_yahoo", fake_daily)
    return calls, daily_calls


def test_resolution_rule_futures_stocks_and_fx():
    es = resolve_symbol("ES")
    assert es.yahoo_ticker == "ES=F"
    assert es.symbol == "ES=F"
    assert es.asset_class == "future"
    assert resolve_symbol("ES=F") == es
    nq = resolve_symbol("NQ")
    assert nq.yahoo_ticker == "NQ=F"
    assert nq.symbol == "NQ"
    assert nq.asset_class == "future"
    assert resolve_symbol("NQ=F") == nq
    mrvl = resolve_symbol("MRVL")
    assert mrvl.yahoo_ticker == "MRVL"
    assert mrvl.symbol == "MRVL"
    assert mrvl.asset_class == "stock"
    euraud = resolve_symbol("EURAUD")
    assert euraud.yahoo_ticker == "EURAUD=X"
    assert euraud.symbol == "EURAUD"
    assert euraud.asset_class == "fx"
    assert resolve_yahoo_ticker("ES") == "ES=F"
    assert resolve_stored_symbol("ES") == "ES=F"
    assert resolve_yahoo_ticker("MRVL") == "MRVL"
    assert is_futures_symbol("ES") and is_futures_symbol("ES=F") and is_futures_symbol("NQ=F")
    assert not is_futures_symbol("MRVL")
    with pytest.raises(ValueError):
        resolve_symbol(" ")


def test_market_classes_accept_yahoo_futures_tickers_and_euraud():
    assert deepcheck.intraday_market("ES=F") == "futures"
    assert deepcheck.intraday_market("NQ=F") == "futures"
    assert deepcheck.intraday_market("NQ") == "futures"
    assert deepcheck.intraday_market("MRVL") == "equity"
    assert deepcheck.daily_market("EURAUD") == "other"
    assert intraday_market_class("ES=F") == "futures"
    assert intraday_market_class("NQ=F") == "futures"
    assert intraday_market_class("MRVL") == "equity"
    assert intraday_market_class("EURAUD") == "fx"


def test_build_writes_all_six_files_without_touching_es_stock(tmp_path, monkeypatch):
    _seed_repo(tmp_path)
    existing_daily = tmp_path / "data" / "daily" / "ticker=ES" / "part.parquet"
    existing_1h = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=ES" / "part.parquet"
    daily_before = hashlib.sha256(existing_daily.read_bytes()).hexdigest()
    hourly_before = hashlib.sha256(existing_1h.read_bytes()).hexdigest()
    calls, daily_calls = _fake_fetchers(monkeypatch)

    result = ft.build_ticker_fill(tmp_path, log=lambda _line: None)

    assert result["skipped"] == {}
    assert set(result["built"]) == set(ft.BUILD_KEYS)
    assert ("ES", "5m") not in calls and ("ES", "15m") not in calls and ("ES", "1h") not in calls
    assert ("ES=F", "5m") in calls and ("ES=F", "15m") in calls and ("ES=F", "1h") in calls
    assert ("NQ=F", "15m") in calls and ("MRVL", "5m") in calls
    assert daily_calls == [["EURAUD=X"]]

    expected = {
        "data/intraday/interval=5m/symbol=ES=F/part.parquet": ("symbol", "ES=F", 5, 7000.0),
        "data/intraday/interval=15m/symbol=ES=F/part.parquet": ("symbol", "ES=F", 5, 7000.0),
        "data/intraday/interval=1h/symbol=ES=F/part.parquet": ("symbol", "ES=F", 5, 7000.0),
        "data/intraday/interval=15m/symbol=NQ/part.parquet": ("symbol", "NQ", 5, 27000.0),
        "data/intraday/interval=5m/symbol=MRVL/part.parquet": ("symbol", "MRVL", 78, 150.0),
        "data/daily/ticker=EURAUD/part.parquet": ("ticker", "EURAUD", 3, 1.0),
    }
    for rel_path, (column, expected_symbol, expected_rows, expected_first_close) in expected.items():
        path = tmp_path / rel_path
        assert path.is_file(), rel_path
        frame = pd.read_parquet(path)
        assert len(frame) == expected_rows, rel_path
        assert set(frame[column].astype(str).unique()) == {expected_symbol}
        assert float(frame["close"].iloc[0]) == pytest.approx(expected_first_close)
        assert pq.ParquetFile(path).metadata.row_group(0).column(0).compression.upper() == "ZSTD"

    assert not (tmp_path / "data" / "intraday" / "interval=5m" / "symbol=ES").exists()
    assert not (tmp_path / "data" / "intraday" / "interval=15m" / "symbol=ES").exists()
    assert hashlib.sha256(existing_daily.read_bytes()).hexdigest() == daily_before
    assert hashlib.sha256(existing_1h.read_bytes()).hexdigest() == hourly_before
    es_daily_rows = pd.read_parquet(existing_daily)
    assert es_daily_rows["ticker"].unique().tolist() == ["ES"]
    assert float(es_daily_rows["close"].iloc[-1]) == pytest.approx(70.7)

    manifest = load_manifest(tmp_path)
    block = manifest[ft.PASS_NAME]
    assert block["free_only"] is True and block["paid_spend_usd"] == 0 and block["login_required"] is False
    assert block["skipped"] == {}
    assert block["ticker_rule"]["stored_symbols"]["ES_futures"] == "ES=F"
    assert block["ticker_rule"]["existing_series_changed"] is False
    assert "Eversource" in block["ticker_rule"]["collision_note"]
    for key in ft.BUILD_KEYS:
        assert key in block
        path = tmp_path / block[key]["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == block[key]["sha256"]
        assert path.stat().st_size == block[key]["size_bytes"]
        assert block[key]["storage_rule"]["release"] is False
        assert block[key]["validation"]["problems"] == []
    assert block["EURAUD_daily"]["repaired_ohlc_rows"] == 1
    assert "daily.EURAUD" in manifest["venues"]
    assert "intraday.5m.ES=F" in manifest["venues"]
    assert "intraday.15m.NQ" in manifest["venues"]
    assert "intraday.5m.MRVL" in manifest["venues"]
    for interval in ("5m", "15m", "1h"):
        assert f"intraday_{interval}_ES=F" in manifest["datasets"]
    assert "intraday_15m_NQ" in manifest["datasets"]
    assert "intraday_5m_MRVL" in manifest["datasets"]
    daily_entry = manifest["datasets"]["daily_us_stocks"]
    assert daily_entry["symbol_count"] == 2  # existing ES stock + new EURAUD
    assert daily_entry["symbols"] == ["ES", "EURAUD"]
    assert daily_entry["requested_symbol_count"] == 2
    assert daily_entry["rows"] == 6
    assert any("EURAUD" in note and "1 rows had open/close" in note for note in daily_entry["notes"])
    assert not (tmp_path / "data" / "releases" / "index.json").exists()


def test_missing_series_is_skipped_with_reason(tmp_path, monkeypatch):
    _seed_repo(tmp_path)
    _fake_fetchers(monkeypatch, empty_intraday=("ES=F", "15m"))

    result = ft.build_ticker_fill(tmp_path, log=lambda _line: None)

    assert set(result["skipped"]) == {"ES_15m"}
    assert "ES=F 15m returned no rows" in result["skipped"]["ES_15m"]
    assert set(result["built"]) == {
        "ES_5m",
        "ES_1h",
        "NQ_15m",
        "MRVL_5m",
        "EURAUD_daily",
    }
    assert not (tmp_path / "data" / "intraday" / "interval=15m" / "symbol=ES=F").exists()
    manifest = load_manifest(tmp_path)
    block = manifest[ft.PASS_NAME]
    assert block["skipped"] == result["skipped"]
    assert "ES_15m" not in block
    assert "intraday_15m_ES=F" not in manifest["datasets"]


def test_stored_files_match_manifest_and_keep_es_stock_separate():
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    if ft.PASS_NAME not in manifest:
        pytest.skip("stored ticker fill pass not present yet")
    block = manifest[ft.PASS_NAME]
    for key in ft.BUILD_KEYS:
        item = block[key]
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
        assert path.stat().st_size == item["size_bytes"]
        assert path.stat().st_size <= manifest.get("release_limit_bytes", 100 * 1024 * 1024)
        frame = pd.read_parquet(path)
        assert len(frame) == item["rows"]
    es_stock_daily = pd.read_parquet(ROOT / "data" / "daily" / "ticker=ES" / "part.parquet")
    es_stock_1h = pd.read_parquet(ROOT / "data" / "intraday" / "interval=1h" / "symbol=ES" / "part.parquet")
    assert es_stock_daily["ticker"].unique().tolist() == ["ES"]
    assert es_stock_1h["symbol"].unique().tolist() == ["ES"]
    assert float(es_stock_daily["close"].iloc[-1]) < 1000.0
    assert float(es_stock_1h["close"].iloc[-1]) < 1000.0
    for interval in ("5m", "15m", "1h"):
        es_futures = pd.read_parquet(
            ROOT / "data" / "intraday" / f"interval={interval}" / "symbol=ES=F" / "part.parquet"
        )
        assert es_futures["symbol"].unique().tolist() == ["ES=F"]
        assert float(es_futures["close"].iloc[-1]) > 1000.0
    nq_futures = pd.read_parquet(
        ROOT / "data" / "intraday" / "interval=15m" / "symbol=NQ" / "part.parquet"
    )
    assert nq_futures["symbol"].unique().tolist() == ["NQ"]
    mrvl = pd.read_parquet(
        ROOT / "data" / "intraday" / "interval=5m" / "symbol=MRVL" / "part.parquet"
    )
    assert mrvl["symbol"].unique().tolist() == ["MRVL"]
    euraud = pd.read_parquet(ROOT / "data" / "daily" / "ticker=EURAUD" / "part.parquet")
    assert euraud["ticker"].unique().tolist() == ["EURAUD"]
    coverage = equity_1h_coverage(ROOT)
    assert "ES=F" in coverage["excluded_non_equity"]
    assert "EURAUD" not in coverage["missing"]
    assert "EURAUD" not in equity_symbols(ROOT, "1d")
