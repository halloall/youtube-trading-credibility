"""Offline tests for the three new free market series (TQQQ, BTC 4h, NIFTY 50 1m)."""

from __future__ import annotations

import gzip
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest

from marketdb import fetch_market_data as fm
from marketdb.manifest import load_manifest, save_manifest
from marketdb.storage import INTRADAY_COLUMNS, normalize_intraday
from marketdb.validate import validate_daily, validate_intraday

REPO_ROOT = Path(__file__).resolve().parents[1]


def _nifty_frame(days: list[tuple[str, int]]) -> pd.DataFrame:
    parts = []
    for date_text, bars in days:
        times = pd.date_range(
            f"{date_text} 09:15", periods=bars, freq="1min", tz="Asia/Kolkata"
        ).tz_convert("UTC")
        base = 23000.0
        idx = range(len(times))
        parts.append(
            pd.DataFrame(
                {
                    "timestamp": times,
                    "open": [base + i * 0.05 for i in idx],
                    "high": [base + i * 0.05 + 1.0 for i in idx],
                    "low": [base + i * 0.05 - 1.0 for i in idx],
                    "close": [base + i * 0.05 + 0.5 for i in idx],
                    "volume": [0] * len(times),
                    "symbol": "NIFTY 50",
                }
            )
        )
    raw = pd.concat(parts, ignore_index=True)
    return normalize_intraday(raw, "NIFTY 50", integer_volume=True)


def _btc_frame() -> pd.DataFrame:
    times = pd.date_range("2017-08-17 04:00", periods=6, freq="4h", tz="UTC")
    keep = [0, 1, 2, 4, 5]
    times = times[keep]
    n = len(times)
    raw = pd.DataFrame(
        {
            "timestamp": times,
            "open": [4000.0 + i for i in range(n)],
            "high": [4010.0 + i for i in range(n)],
            "low": [3990.0 + i for i in range(n)],
            "close": [4005.0 + i for i in range(n)],
            "volume": [10.5 + i for i in range(n)],
            "symbol": "BTC-USD",
        }
    )
    return normalize_intraday(raw, "BTC-USD", integer_volume=False)


def _tqqq_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2010-02-11", "2010-02-12"]),
            "open": [0.203438, 0.210391],
            "high": [0.217448, 0.219036],
            "low": [0.202786, 0.209167],
            "close": [0.216276, 0.217161],
            "adj_close": [0.204417, 0.205253],
            "volume": [6912000, 17203200],
            "ticker": "TQQQ",
        }
    )


def _manifest_stub(root: Path) -> None:
    save_manifest({"schema": 1, "datasets": {}, "samples": {}, "venues": {}}, root)


# ---------------------------------------------------------------------------
# NIFTY 50 1m parsing and build
# ---------------------------------------------------------------------------


def test_parse_nifty_day_filters_index_converts_ist_and_paise():
    header = "symbol,time,open,high,low,close,volume"
    rows = [
        "RELIANCE,09:15,10000,10100,9900,10050,1000",
        "NIFTY 50,09:15,828545,829590,828545,829210,0",
        "NIFTY 50,09:16,829260,829360,828720,828815,0",
    ]
    content = gzip.compress(("\n".join([header] + rows) + "\n").encode("utf-8"))
    out = fm.parse_nifty_day_content(content, "2015-01-09")
    assert len(out) == 2
    assert list(out.columns) == INTRADAY_COLUMNS
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["open"].dtype) == "float64"
    assert str(out["volume"].dtype) == "int64"
    assert out["symbol"].iloc[0] == "NIFTY 50"
    assert out["timestamp"].iloc[0].isoformat() == "2015-01-09T03:45:00+00:00"
    assert out["open"].iloc[0] == pytest.approx(8285.45)
    assert out["high"].iloc[0] == pytest.approx(8295.90)
    assert out["low"].iloc[0] == pytest.approx(8285.45)
    assert out["close"].iloc[0] == pytest.approx(8292.10)
    assert out["volume"].tolist() == [0, 0]

    special = gzip.compress(
        (header + "\nNIFTY 50,13:45,2590120,2593435,2588795,2592405,0\n").encode("utf-8")
    )
    out_special = fm.parse_nifty_day_content(special, "2025-10-21")
    assert out_special["timestamp"].iloc[0].isoformat() == "2025-10-21T08:15:00+00:00"

    empty = fm.parse_nifty_day_content(gzip.compress((header + "\n").encode("utf-8")), "2025-01-01")
    assert empty.empty
    assert list(empty.columns) == INTRADAY_COLUMNS


def test_build_nifty_writes_schema_manifest_nse_gaps_and_zstd17(tmp_path):
    _manifest_stub(tmp_path)
    frame = _nifty_frame([("2025-01-01", 375), ("2025-01-02", 60)])
    info = fm.build_nifty_50_1m(tmp_path, frame=frame, log=lambda _m: None)
    path = tmp_path / "data" / "intraday" / "interval=1m" / "symbol=NIFTY 50" / "part.parquet"
    assert path.exists()
    assert info["rows"] == 435
    out = pd.read_parquet(path)
    assert len(out) == 435
    assert list(out.columns) == INTRADAY_COLUMNS
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["open"].dtype) == "float64"
    assert str(out["volume"].dtype) == "int64"
    assert validate_intraday(out, "NIFTY 50") == []
    assert fm.validate_nifty_50_1m_frame(out) == []
    pf = pq.ParquetFile(path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert str(pf.schema_arrow.field("timestamp").type.tz) == "UTC"

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["intraday_1m_NIFTY 50"]
    assert entry["interval"] == "1m"
    assert entry["symbol"] == "NIFTY 50"
    assert entry["rows"] == 435
    assert entry["compression"] == {"codec": "zstd", "level": 17}
    assert entry["sources"][0]["license"] == "CC0 1.0 (public domain)"
    assert entry["gaps_noted"]["short_days"] == 1
    assert entry["gaps_noted"]["missing_bars_vs_full_days"] == 315
    assert "NSE regular session" in entry["gaps_noted"]["method"]
    assert entry["validation"]["short_day_count"] == 1
    assert entry["validation"]["zero_volume_bars"] == 435
    assert entry["fetch"]["price_unit_conversion"] == "paise / 100"
    assert entry["fetch"]["timezone_conversion"] == "Asia/Kolkata (IST) -> UTC"
    assert "intraday.1m.NIFTY 50" in manifest["venues"]


def test_validate_nifty_rejects_bad_grid_and_outside_session():
    frame = _nifty_frame([("2025-01-01", 5)])
    bad = frame.copy()
    bad.loc[0, "timestamp"] = bad.loc[0, "timestamp"] + pd.Timedelta(seconds=30)
    problems = fm.validate_nifty_50_1m_frame(bad)
    assert any("1m grid" in problem for problem in problems)

    outside = frame.copy()
    outside.loc[0, "timestamp"] = pd.Timestamp("2025-01-01 16:00:00", tz="Asia/Kolkata").tz_convert("UTC")
    problems = fm.validate_nifty_50_1m_frame(outside)
    assert any("outside the NSE regular session" in problem for problem in problems)


def test_validate_nifty_allows_known_muhurat_sessions():
    from marketdb.summarize import nse_session_window

    rows = []
    for day in ("2024-11-01", "2025-10-21"):
        start_min, end_min = nse_session_window(day)
        base = pd.Timestamp(f"{day} 00:00", tz="Asia/Kolkata") + pd.Timedelta(minutes=start_min)
        times = pd.date_range(base, periods=end_min - start_min + 1, freq="1min").tz_convert("UTC")
        rows.append(
            pd.DataFrame(
                {
                    "timestamp": times,
                    "open": [23000.0] * len(times),
                    "high": [23010.0] * len(times),
                    "low": [22990.0] * len(times),
                    "close": [23005.0] * len(times),
                    "volume": [0] * len(times),
                    "symbol": "NIFTY 50",
                }
            )
        )
    special = normalize_intraday(pd.concat(rows, ignore_index=True), "NIFTY 50", integer_volume=True)
    assert fm.validate_nifty_50_1m_frame(special) == []
    frame = (
        pd.concat([_nifty_frame([("2025-01-01", 5)]), special], ignore_index=True)
        .sort_values("timestamp")
        .reset_index(drop=True)
    )
    assert fm.validate_nifty_50_1m_frame(frame) == []


def test_validate_nifty_rejects_special_window_outside_known_bounds():
    bad = _nifty_frame([("2024-11-01", 5)]).copy()
    bad.loc[4, "timestamp"] = pd.Timestamp("2024-11-01 19:00:00", tz="Asia/Kolkata").tz_convert("UTC")
    assert any("outside the NSE regular session" in p for p in fm.validate_nifty_50_1m_frame(bad))


# ---------------------------------------------------------------------------
# BTC-USD 4h
# ---------------------------------------------------------------------------


def test_build_btc_4h_layout_metadata_and_gaps(tmp_path):
    _manifest_stub(tmp_path)
    frame = _btc_frame()
    info = fm.build_btc_4h(
        tmp_path, frame=frame, end_utc="2026-12-31T04:00:00Z", log=lambda _m: None
    )
    path = tmp_path / "data" / "intraday" / "interval=4h" / "symbol=BTC-USD" / "part.parquet"
    assert path.exists()
    assert info["rows"] == 5
    out = pd.read_parquet(path)
    assert len(out) == 5
    assert list(out.columns) == INTRADAY_COLUMNS
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["volume"].dtype) == "float64"
    assert validate_intraday(out, "BTC-USD") == []
    assert fm.validate_btc_4h_frame(out) == []
    assert info["validation"]["missing_bars"] == 1
    assert info["validation"]["off_grid_bars"] == 0
    pf = pq.ParquetFile(path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["intraday_4h_BTC-USD"]
    assert entry["interval"] == "4h"
    assert entry["symbol"] == "BTC-USD"
    assert entry["rows"] == 5
    assert entry["compression"] == {"codec": "zstd", "level": 17}
    assert entry["sources"][0]["symbol"] == "BTCUSDT"
    assert entry["sources"][0]["interval"] == "4h"
    assert "Binance public market data" in entry["sources"][0]["license"]
    assert entry["gaps_noted"]["method"] == "24/7 grid, one bar per interval"
    assert entry["gaps_noted"]["missing_bars"] == 1
    assert entry["validation"]["missing_bars"] == 1
    assert entry["fetch"]["requested_end_utc"] == "2026-12-31T04:00:00+00:00"
    assert "intraday.4h.BTC-USD" in manifest["venues"]


def test_validate_btc_4h_rejects_unadjusted_dtype_and_off_grid():
    frame = _btc_frame()
    bad = frame.copy()
    bad["volume"] = bad["volume"].astype("float64")  # already float64; change to int64 instead
    bad["volume"] = bad["volume"].astype("int64")
    assert any("volume dtype" in p for p in fm.validate_btc_4h_frame(bad))

    off = frame.copy()
    off.loc[1, "timestamp"] = off.loc[1, "timestamp"] + pd.Timedelta(hours=1)
    problems = fm.validate_btc_4h_frame(off)
    assert any("off the UTC 4h grid" in p for p in problems)


# ---------------------------------------------------------------------------
# TQQQ daily
# ---------------------------------------------------------------------------


def test_build_tqqq_daily_preserves_adjustment_and_updates_daily_manifest(tmp_path):
    existing = {
        "source": "existing source text",
        "pull_time": "2026-12-30T00:00:00+00:00",
        "failed_symbols": [],
        "requested_symbol_count": 10,
        "missing_requested_symbols": [],
        "notes": ["old note"],
        "close_only_rule": {"rule": "keep"},
    }
    save_manifest(
        {"schema": 1, "datasets": {"daily_us_stocks": existing}, "samples": {}, "venues": {}},
        tmp_path,
    )
    frame = _tqqq_frame()
    info = fm.build_tqqq_daily(tmp_path, frame=frame, log=lambda _m: None)
    path = tmp_path / "data" / "daily" / "ticker=TQQQ" / "part.parquet"
    assert path.exists()
    assert info["rows"] == 2
    out = pd.read_parquet(path)
    assert list(out.columns) == list(frame.columns)
    assert out["adj_close"].tolist() == pytest.approx(frame["adj_close"].tolist())
    assert out["adj_close"].iloc[0] != out["close"].iloc[0]
    assert validate_daily(out, "TQQQ") == []
    pf = pq.ParquetFile(path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert str(pf.schema_arrow.field("date").type) == "date32[day]"

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["daily_us_stocks"]
    assert entry["rows"] == 2
    assert entry["symbols"] == ["TQQQ"]
    assert entry["compression"] == {"codec": "zstd", "level": 17}
    assert entry["source"] == "existing source text"
    assert entry["requested_symbol_count"] == 11
    assert entry["symbol_count"] == 1
    assert entry["missing_requested_symbols"] == []
    assert entry["partial"] is False
    assert entry["close_only_rule"] == {"rule": "keep"}
    assert "old note" in entry["notes"]
    assert any("TQQQ" in note for note in entry["notes"])
    assert "daily.TQQQ" in manifest["venues"]


# ---------------------------------------------------------------------------
# Pass entry point and real stored files
# ---------------------------------------------------------------------------


def test_build_additions_runs_all_three_and_records_pass(tmp_path, monkeypatch):
    _manifest_stub(tmp_path)
    nifty = _nifty_frame([("2025-01-01", 375)])
    nifty.attrs["nifty_fetch"] = {
        "day_files": 1,
        "days_with_nifty_rows": 1,
        "duplicates_dropped": 0,
    }
    monkeypatch.setattr(fm, "fetch_tqqq_daily", lambda log=print: _tqqq_frame())
    monkeypatch.setattr(fm, "fetch_btc_4h", lambda end_ms=None, log=print: _btc_frame())
    monkeypatch.setattr(fm, "fetch_nifty_50_1m", lambda cache_dir, log=print: nifty)
    built = fm.build_additions(
        tmp_path,
        btc_end_utc="2026-12-31T04:00:00Z",
        cache_dir=tmp_path / "cache",
        log=lambda _m: None,
    )
    assert sorted(built) == ["BTC-USD_4h", "NIFTY_50_1m", "TQQQ_daily"]
    assert (tmp_path / "data" / "daily" / "ticker=TQQQ" / "part.parquet").exists()
    assert (
        tmp_path / "data" / "intraday" / "interval=4h" / "symbol=BTC-USD" / "part.parquet"
    ).exists()
    assert (
        tmp_path / "data" / "intraday" / "interval=1m" / "symbol=NIFTY 50" / "part.parquet"
    ).exists()
    manifest = load_manifest(tmp_path)
    block = manifest["market_data_additions_2026_12_31"]
    assert block["pass"] == fm.PASS_NAME
    assert block["free_only"] is True
    assert block["paid_spend_usd"] == 0
    assert block["login_required"] is False
    assert sorted(k for k in block if k in ("TQQQ_daily", "BTC-USD_4h", "NIFTY_50_1m")) == [
        "BTC-USD_4h",
        "NIFTY_50_1m",
        "TQQQ_daily",
    ]
    notes_before = list(manifest["datasets"]["daily_us_stocks"]["notes"])
    fm.build_additions(
        tmp_path,
        only=["tqqq"],
        log=lambda _m: None,
    )
    manifest2 = load_manifest(tmp_path)
    assert manifest2["datasets"]["daily_us_stocks"]["notes"] == notes_before
    assert manifest2["datasets"]["daily_us_stocks"]["rows"] == 2


def test_stored_new_series_validate_and_match_manifest():
    manifest = load_manifest(REPO_ROOT)
    datasets = manifest["datasets"]

    tqqq_path = REPO_ROOT / "data" / "daily" / "ticker=TQQQ" / "part.parquet"
    assert tqqq_path.is_file()
    tqqq = pd.read_parquet(tqqq_path)
    assert validate_daily(tqqq, "TQQQ") == []
    assert fm.validate_tqqq_daily_frame(tqqq) == []
    assert tqqq_path.stat().st_size < 100 * 1024 * 1024
    t_entry = datasets["daily_us_stocks"]
    assert "TQQQ" in t_entry["symbols"]
    assert len(tqqq) > 4000
    assert pd.to_datetime(tqqq["date"]).min().date().isoformat() == "2010-02-11"
    assert "daily.TQQQ" in manifest["venues"]

    btc_path = REPO_ROOT / "data" / "intraday" / "interval=4h" / "symbol=BTC-USD" / "part.parquet"
    assert btc_path.is_file()
    btc = pd.read_parquet(btc_path)
    assert validate_intraday(btc, "BTC-USD") == []
    assert fm.validate_btc_4h_frame(btc) == []
    assert btc_path.stat().st_size < 100 * 1024 * 1024
    b_entry = datasets["intraday_4h_BTC-USD"]
    assert b_entry["rows"] == len(btc)
    assert b_entry["interval"] == "4h"
    assert b_entry["compression"] == {"codec": "zstd", "level": 17}
    assert b_entry["date_range"][0] == "2017-08-17T04:00:00+00:00"
    assert "Binance public market data" in b_entry["sources"][0]["license"]

    nifty_path = (
        REPO_ROOT / "data" / "intraday" / "interval=1m" / "symbol=NIFTY 50" / "part.parquet"
    )
    assert nifty_path.is_file()
    nifty = pd.read_parquet(nifty_path)
    assert validate_intraday(nifty, "NIFTY 50") == []
    assert fm.validate_nifty_50_1m_frame(nifty) == []
    assert nifty_path.stat().st_size < 100 * 1024 * 1024
    n_entry = datasets["intraday_1m_NIFTY 50"]
    assert n_entry["rows"] == len(nifty)
    assert n_entry["interval"] == "1m"
    assert n_entry["compression"] == {"codec": "zstd", "level": 17}
    assert n_entry["sources"][0]["license"] == "CC0 1.0 (public domain)"
    assert n_entry["validation"]["first_session"] == "2015-01-09"
    assert n_entry["validation"]["last_session"] == "2026-05-15"
    assert int((nifty["volume"] == 0).sum()) == len(nifty)
    assert "intraday.1m.NIFTY 50" in manifest["venues"]
    block = manifest["market_data_additions_2026_12_31"]
    assert block["pass"] == fm.PASS_NAME
    assert block["paid_spend_usd"] == 0
