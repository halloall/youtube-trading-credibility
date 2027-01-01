"""Offline checks for the daily base-close gap fill (2027-01-01)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from forward.scorer import check_forward_price_freshness, price_file_fingerprints
from marketdb.daily_close_gap import (
    END_DATE,
    GAP_SYMBOLS,
    PASS_NAME,
    find_missing_dates,
    fill_daily_close_gaps,
    reference_window_dates,
)
from marketdb.manifest import load_manifest, save_manifest
from marketdb.storage import DAILY_COLUMNS, FULL_COMPRESSION_LEVEL, write_parquet

ROOT = Path(__file__).resolve().parents[1]
REF_DATE_RANGE = ("2026-09-01", "2026-12-31")


def _sessions() -> list[str]:
    return [d.strftime("%Y-%m-%d") for d in pd.bdate_range(*REF_DATE_RANGE)]


def _frame(dates: list[str], ticker: str, base: float = 100.0) -> pd.DataFrame:
    rows = []
    for index, day in enumerate(dates):
        value = base + index
        rows.append(
            {
                "date": day,
                "open": value,
                "high": value + 1.0,
                "low": value - 1.0,
                "close": value + 0.5,
                "adj_close": value + 0.5,
                "volume": 1000 + index,
                "ticker": ticker,
            }
        )
    return pd.DataFrame(rows, columns=DAILY_COLUMNS)


def _write_daily(root: Path, ticker: str, dates: list[str], base: float = 100.0) -> Path:
    path = root / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
    write_parquet(_frame(dates, ticker, base), path, FULL_COMPRESSION_LEVEL, columns=DAILY_COLUMNS)
    return path


def _write_manifest(root: Path, rows: int) -> None:
    save_manifest(
        {
            "schema": 1,
            "generated_at": None,
            "constituents": None,
            "datasets": {
                "daily_us_stocks": {
                    "path": "data/daily",
                    "layout": "data/daily/ticker=XXX/part.parquet",
                    "interval": "1d",
                    "source": "Yahoo Finance via yfinance (daily; auto_adjust=False; Yahoo Adj Close)",
                    "pull_time": "2026-12-30T03:56:12+00:00",
                    "rows": rows,
                    "date_range": ["2000-01-01", END_DATE],
                    "symbols": ["NDX", "SPY"],
                    "symbol_count": 2,
                    "requested_symbol_count": 2,
                    "missing_requested_symbols": [],
                    "failed_symbols": [],
                    "partial": False,
                    "columns": DAILY_COLUMNS,
                    "compression": {"codec": "zstd", "level": 17},
                    "gaps_noted": [],
                    "notes": [],
                    "close_only_rule": {"cutoff": "2000-01-01"},
                    "close_only": {"rows": rows, "rows_close_only": 0},
                    "exclusions": {"HUBB": {"start_date": "1994-10-31"}},
                    "venue_notes": {"NDX": "index"},
                }
            },
            "venues": {"daily.NDX": "Yahoo Finance via yfinance (^NDX index daily)"},
        },
        root,
    )


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_find_missing_dates_uses_reference_window(tmp_path):
    dates = _sessions()
    _write_daily(tmp_path, "NDX", dates)
    outside_window = dates[-65]
    missing = dates[-3:]
    spy_dates = [day for day in dates if day not in set(missing) | {outside_window}]
    _write_daily(tmp_path, "SPY", spy_dates)

    assert reference_window_dates(
        tmp_path, reference_symbol="NDX", window_sessions=60, end_date=END_DATE
    ) == dates[-60:]
    found = find_missing_dates(
        tmp_path,
        symbols=("SPY", "NDX"),
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
    )
    assert found == {"SPY": missing, "NDX": []}


def test_fill_merges_only_missing_rows_and_updates_manifest(tmp_path):
    dates = _sessions()
    missing = dates[-3:]
    existing_dates = dates[:-3]
    _write_daily(tmp_path, "NDX", dates)
    spy_path = _write_daily(tmp_path, "SPY", existing_dates)
    ndx_path = tmp_path / "data" / "daily" / "ticker=NDX" / "part.parquet"
    ndx_before = _sha(ndx_path)
    old = pd.read_parquet(spy_path)
    _write_manifest(tmp_path, rows=len(existing_dates) + len(dates))

    # The fake source changes values on existing dates; those rows must not be
    # overwritten.  Only the missing dates are appended.
    source = _frame(dates, "SPY", base=900.0)
    calls: list[tuple[list[str], str]] = []

    def fake_fetch(tickers, *, period, log):
        calls.append((list(tickers), period))
        return {"SPY": source}, [], []

    result = fill_daily_close_gaps(
        tmp_path,
        symbols=("SPY",),
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
        fetch=fake_fetch,
        log=lambda _line: None,
    )

    assert calls == [(["SPY"], "3mo")]
    out = pd.read_parquet(spy_path)
    assert list(out.columns) == DAILY_COLUMNS
    assert len(out) == len(old) + 3
    date_text = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    assert date_text.tolist() == sorted(existing_dates + missing)
    assert pd.to_datetime(out["date"]).duplicated().sum() == 0
    assert set(out["ticker"]) == {"SPY"}
    kept = out[date_text.isin(existing_dates)].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        kept[["open", "high", "low", "close", "adj_close", "volume"]],
        old[["open", "high", "low", "close", "adj_close", "volume"]],
    )
    added = out[date_text.isin(missing)].reset_index(drop=True)
    expected = source[source["date"].isin(missing)].reset_index(drop=True)
    pd.testing.assert_frame_equal(
        added[["open", "high", "low", "close", "adj_close", "volume", "ticker"]],
        expected[["open", "high", "low", "close", "adj_close", "volume", "ticker"]].astype(
            {"volume": "int64"}
        ),
    )

    pf = pq.ParquetFile(spy_path)
    assert pf.schema_arrow.field("date").type == pa.date32()
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert _sha(ndx_path) == ndx_before

    manifest = load_manifest(tmp_path)
    entry = manifest["datasets"]["daily_us_stocks"]
    expected_total = len(dates) + len(old) + 3
    assert entry["rows"] == expected_total
    assert entry["date_range"][1] == END_DATE
    assert entry["requested_symbol_count"] == 2
    assert entry["exclusions"] == {"HUBB": {"start_date": "1994-10-31"}}
    assert entry["close_only"]["rows"] == expected_total
    assert any("gap fill" in note.lower() for note in entry["notes"])
    block = manifest[PASS_NAME]
    assert block["free_only"] is True
    assert block["paid_spend_usd"] == 0
    assert block["login_required"] is False
    assert block["rows_added"] == 3
    assert block["missing_unfilled"] == {}
    assert block["existing_rows_changed"] is False
    details = block["symbol_details"]["SPY"]
    assert details["dates_added"] == missing
    assert details["rows_before"] == len(old)
    assert details["rows_after"] == len(old) + 3
    assert details["last_before"] == existing_dates[-1]
    assert details["last_after"] == END_DATE
    assert result["rows_added"] == 3
    assert result["manifest_updated"] is True
    assert result["missing_unfilled"] == {}


def test_fill_restamps_stored_forward_price_fingerprints(tmp_path):
    dates = _sessions()
    existing_dates = dates[:-3]
    _write_daily(tmp_path, "NDX", dates)
    spy_path = _write_daily(tmp_path, "SPY", existing_dates)
    _write_manifest(tmp_path, rows=len(dates) + len(existing_dates))

    forward_dir = tmp_path / "data" / "forward"
    forward_dir.mkdir(parents=True, exist_ok=True)
    fingerprints = price_file_fingerprints(tmp_path, ["NDX", "SPY"])
    summary_path = forward_dir / "summary.json"
    summary_path.write_text(
        json.dumps(
            {
                "price_data_through": "2026-12-28",
                "price_files": fingerprints,
                "input_counts": {"eligible_calls": 7},
                "channels": {"Stock Channel": {"calls": 7}},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    assert check_forward_price_freshness(tmp_path) == []

    source = _frame(dates, "SPY", base=900.0)
    result = fill_daily_close_gaps(
        tmp_path,
        symbols=("SPY",),
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
        fetch=lambda tickers, *, period, log: ({"SPY": source}, [], []),
        log=lambda _line: None,
    )

    assert result["rows_added"] == 3
    assert result["forward_price_fingerprints_restamped"] == ["SPY"]
    assert check_forward_price_freshness(tmp_path) == []
    updated = json.loads(summary_path.read_text(encoding="utf-8"))
    assert updated["price_files"]["SPY"]["rows"] == len(existing_dates) + 3
    assert updated["price_files"]["SPY"]["sha256"] == _sha(spy_path)
    assert updated["price_files"]["NDX"] == fingerprints["NDX"]
    assert updated["price_data_through"] == "2026-12-28"
    assert updated["input_counts"] == {"eligible_calls": 7}
    assert updated["channels"] == {"Stock Channel": {"calls": 7}}
    block = load_manifest(tmp_path)[PASS_NAME]
    assert block["forward_price_fingerprints_restamped"] == ["SPY"]


def test_idempotent_rerun_does_not_fetch_or_rewrite(tmp_path):
    dates = _sessions()
    _write_daily(tmp_path, "NDX", dates)
    spy_path = _write_daily(tmp_path, "SPY", dates[:-3])
    _write_manifest(tmp_path, rows=len(dates) + len(dates[:-3]))
    source = _frame(dates, "SPY", base=900.0)

    first = fill_daily_close_gaps(
        tmp_path,
        symbols=("SPY",),
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
        fetch=lambda tickers, *, period, log: ({"SPY": source}, [], []),
        log=lambda _line: None,
    )
    assert first["rows_added"] == 3
    file_bytes = spy_path.read_bytes()
    manifest_bytes = (tmp_path / "data" / "manifest.json").read_bytes()

    def must_not_fetch(*_args, **_kwargs):
        raise AssertionError("fetch must not run when there are no missing dates")

    second = fill_daily_close_gaps(
        tmp_path,
        symbols=("SPY",),
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
        fetch=must_not_fetch,
        log=lambda _line: None,
    )
    assert second["rows_added"] == 0
    assert second["manifest_updated"] is False
    assert second["missing"] == {"SPY": []}
    assert second["forward_price_fingerprints_restamped"] == []
    assert spy_path.read_bytes() == file_bytes
    assert (tmp_path / "data" / "manifest.json").read_bytes() == manifest_bytes


def test_unavailable_source_rows_stay_absent_and_are_recorded(tmp_path):
    dates = _sessions()
    missing = dates[-3:]
    _write_daily(tmp_path, "NDX", dates)
    spy_path = _write_daily(tmp_path, "SPY", dates[:-3])
    _write_manifest(tmp_path, rows=len(dates) + len(dates[:-3]))
    # The free source returns only two of the three missing dates.
    source = _frame(dates[:-1], "SPY", base=900.0)

    result = fill_daily_close_gaps(
        tmp_path,
        symbols=("SPY",),
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
        fetch=lambda tickers, *, period, log: ({"SPY": source}, [], []),
        log=lambda _line: None,
    )

    out = pd.read_parquet(spy_path)
    present = set(pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d"))
    assert present == set(dates[:-1])
    assert missing[-1] not in present
    assert result["rows_added"] == 2
    assert result["missing_unfilled"]["SPY"]["dates"] == [missing[-1]]
    assert result["missing_unfilled"]["SPY"]["reason"]
    manifest = load_manifest(tmp_path)
    block = manifest[PASS_NAME]
    assert block["missing_unfilled"]["SPY"]["dates"] == [missing[-1]]
    assert block["rows_added"] == 2


def test_fill_preserves_existing_parquet_stats_and_schema_metadata(tmp_path):
    dates = _sessions()
    missing = dates[-3:]
    _write_daily(tmp_path, "NDX", dates)
    _write_manifest(tmp_path, rows=len(dates) + len(dates[:-3]))
    source = _frame(dates, "SPY", base=900.0)
    # One existing file with statistics + pandas metadata, one without.
    for ticker, rich in (("SPY", True), ("QQQ", False)):
        path = tmp_path / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
        frame = _frame(dates[:-3], ticker)
        table = pa.Table.from_pandas(frame, preserve_index=False)
        table = table.set_column(
            table.column_names.index("date"), "date", table["date"].cast(pa.date32())
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        pq.write_table(
            table,
            path,
            compression="zstd",
            compression_level=FULL_COMPRESSION_LEVEL,
            write_statistics=rich,
            store_schema=rich,
        )
    result = fill_daily_close_gaps(
        tmp_path,
        symbols=("SPY", "QQQ"),
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
        fetch=lambda tickers, *, period, log: (
            {"SPY": source, "QQQ": _frame(dates, "QQQ", base=200.0)},
            [],
            [],
        ),
        log=lambda _line: None,
    )
    assert result["rows_added"] == 6
    for ticker, rich in (("SPY", True), ("QQQ", False)):
        path = tmp_path / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
        pf = pq.ParquetFile(path)
        assert pf.metadata.row_group(0).column(0).is_stats_set is rich
        assert bool(pf.schema_arrow.metadata) is rich
        assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
        assert pf.schema_arrow.field("date").type == pa.date32()


def test_stored_daily_files_have_base_close_and_no_window_gaps():
    manifest = json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))
    window = reference_window_dates(
        ROOT,
        reference_symbol="NDX",
        window_sessions=60,
        end_date=END_DATE,
    )
    assert window[0] == "2026-10-07"
    assert window[-1] == END_DATE
    for symbol in GAP_SYMBOLS + ("NDX",):
        path = ROOT / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
        frame = pd.read_parquet(path)
        dates = set(pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d"))
        assert END_DATE in dates, symbol
        assert [day for day in window if day not in dates] == [], symbol
        pf = pq.ParquetFile(path)
        assert pf.schema_arrow.field("date").type == pa.date32()
        assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert "^NDX" in manifest["venues"]["daily.NDX"]
    block = manifest[PASS_NAME]
    assert block["free_only"] is True
    assert block["paid_spend_usd"] == 0
    assert block["login_required"] is False
    assert block["reference_calendar"]["symbol"] == "NDX"
    assert "^NDX" in block["reference_calendar"]["series"]
    assert block["rows_added"] == 27
    assert set(block["symbol_details"]) == set(GAP_SYMBOLS)
    assert block["missing_unfilled"] == {}
    for detail in block["symbol_details"].values():
        assert detail["rows_added"] == 3
        assert detail["last_before"] == "2026-12-28"
        assert detail["last_after"] == END_DATE
        assert detail["dates_added"] == ["2026-12-29", "2026-12-30", "2026-12-31"]
