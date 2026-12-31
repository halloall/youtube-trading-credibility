"""Offline tests for the free equity/ETF 1-hour fetcher, validator and cap."""

from __future__ import annotations

import json
from pathlib import Path

import exchange_calendars as xc
import pandas as pd
import pyarrow.parquet as pq
import pytest

from marketdb import fetch_equity_1h as f1h
from marketdb.manifest import load_manifest, save_manifest
from marketdb.storage import write_parquet

CAL = xc.get_calendar("XNYS")
SESSIONS = [pd.Timestamp("2025-01-02"), pd.Timestamp("2025-01-03")]


def _make_frame(rows: list[dict], symbol: str) -> pd.DataFrame:
    out = pd.DataFrame(rows)
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).dt.as_unit("ms")
    for col in ("open", "high", "low", "close"):
        out[col] = out[col].astype("float64")
    out["volume"] = out["volume"].round().astype("int64")
    out["symbol"] = symbol
    out["symbol"] = out["symbol"].astype("string")
    out = out.sort_values("timestamp").reset_index(drop=True)
    return out[["timestamp", "open", "high", "low", "close", "volume", "symbol"]]


def _clean_frame(
    symbol: str = "TEST",
    base: float = 100.0,
    sessions: list[pd.Timestamp] | None = None,
) -> pd.DataFrame:
    rows = []
    for day_index, day in enumerate(sessions or SESSIONS):
        times = pd.date_range(CAL.session_open(day), periods=7, freq="1h")
        for bar_index, ts in enumerate(times):
            price = base + day_index * 10.0 + bar_index
            rows.append(
                {
                    "timestamp": ts.tz_convert("UTC"),
                    "open": price,
                    "high": price + 1.0,
                    "low": price - 1.0,
                    "close": price + 0.5,
                    "volume": 1000,
                    "symbol": symbol,
                }
            )
    return _make_frame(rows, symbol)


def _daily_from_frame(frame: pd.DataFrame) -> pd.DataFrame:
    days = frame["timestamp"].dt.tz_convert("America/New_York").dt.date
    closes = frame.assign(_day=days).groupby("_day", sort=True)["close"].last().reset_index()
    closes["date"] = pd.to_datetime(closes["_day"])
    return closes[["date", "close"]]


def _write_daily(root: Path, symbol: str, daily: pd.DataFrame) -> None:
    path = root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(path, index=False)


def _empty_manifest(root: Path) -> None:
    save_manifest(
        {"schema": 1, "generated_at": None, "constituents": None, "datasets": {}, "samples": {}},
        root,
    )


def _write_spec(root: Path, name: str, asset: str, status: str = "ready") -> None:
    specs = root / "specs"
    specs.mkdir(parents=True, exist_ok=True)
    (specs / f"{name}.yaml").write_text(f"claim_id: {name}\nasset: {asset}\nstatus: {status}\n")


def _write_claims(root: Path, rows: list[dict]) -> None:
    path = root / "data" / "claims" / "index.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


def _daily_stub(root: Path, symbols: list[str] | tuple[str, ...]) -> None:
    for symbol in symbols:
        path = root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def test_validate_accepts_clean_frame_with_split_check():
    frame = _clean_frame()
    daily = _daily_from_frame(frame)
    assert f1h.validate_equity_1h_frame(frame, "TEST", daily=daily) == []


def test_validate_rejects_duplicate_timestamps():
    frame = _clean_frame()
    dup = pd.concat([frame, frame.iloc[[2]]], ignore_index=True).sort_values("timestamp")
    problems = f1h.validate_equity_1h_frame(dup, "TEST")
    assert any("duplicate timestamps" in problem for problem in problems)


def test_validate_rejects_missing_bar_and_missing_session():
    frame = _clean_frame()
    daily = _daily_from_frame(frame)
    gap = frame.drop(index=3).reset_index(drop=True)
    problems = f1h.validate_equity_1h_frame(gap, "TEST", daily=daily)
    assert any("missing bars" in problem for problem in problems)
    assert any("0 missing session(s)" in problem for problem in problems)

    three = [pd.Timestamp("2025-01-02"), pd.Timestamp("2025-01-03"), pd.Timestamp("2025-01-06")]
    frame3 = _clean_frame(sessions=three)
    daily3 = _daily_from_frame(frame3)
    missing_middle = frame3.loc[
        frame3["timestamp"].dt.tz_convert("America/New_York").dt.date != three[1].date()
    ].reset_index(drop=True)
    problems = f1h.validate_equity_1h_frame(missing_middle, "TEST", daily=daily3)
    assert any("missing bars" in problem and "1 missing session(s)" in problem for problem in problems)


def test_validate_rejects_zero_volume():
    frame = _clean_frame()
    frame.loc[4, "volume"] = 0
    problems = f1h.validate_equity_1h_frame(frame, "TEST")
    assert any("zero-volume bars" in problem for problem in problems)


def test_validate_rejects_unadjusted_split_prices():
    frame = _clean_frame()
    daily = _daily_from_frame(frame)
    unadjusted = frame.copy()
    for col in ("open", "high", "low", "close"):
        unadjusted[col] = unadjusted[col] * 2.0
    problems = f1h.validate_equity_1h_frame(unadjusted, "TEST", daily=daily)
    assert any("split-adjusted prices do not match stored daily closes" in p for p in problems)


def test_validate_rejects_wrong_dtype_and_columns():
    frame = _clean_frame()
    bad_volume = frame.copy()
    bad_volume["volume"] = bad_volume["volume"].astype("float64")
    problems = f1h.validate_equity_1h_frame(bad_volume, "TEST")
    assert any("volume dtype" in problem for problem in problems)

    extra = frame.copy()
    extra["adj_close"] = extra["close"]
    problems = f1h.validate_equity_1h_frame(extra, "TEST")
    assert any("columns/order" in problem for problem in problems)


def test_validate_rejects_off_grid_bar():
    frame = _clean_frame()
    extra = frame.iloc[[0]].copy()
    extra["timestamp"] = extra["timestamp"] + pd.Timedelta(minutes=30)
    bad = pd.concat([frame, extra], ignore_index=True).sort_values("timestamp").reset_index(drop=True)
    problems = f1h.validate_equity_1h_frame(bad, "TEST")
    assert any("off the XNYS 1h grid" in problem for problem in problems)


# ---------------------------------------------------------------------------
# Selection, exclusions and cap
# ---------------------------------------------------------------------------


def test_plan_ranks_by_specs_then_claims_and_skips_exclusions(tmp_path):
    symbols = ("AAA", "BBB", "CCC", "DDD", "EEE", "CL", "BTC-USD", "SPY", "XRP")
    _daily_stub(tmp_path, symbols)
    # Two specs on BBB (one pair leg), one spec on AAA, one blocked on CCC.
    _write_spec(tmp_path, "s1", "BBB/AAA")
    _write_spec(tmp_path, "s2", "BBB", status="blocked")
    _write_spec(tmp_path, "s3", "CCC")
    _write_claims(
        tmp_path,
        [
            {"claim_id": "c1", "assets": ["AAA", "DDD"], "entry_rule": "x", "exit_rule": "y"},
            {"claim_id": "c2", "assets": ["AAA"], "entry_rule": "x", "exit_rule": "y"},
            {"claim_id": "c3", "assets": ["DDD"], "entry_rule": "x", "exit_rule": "y"},
            {"claim_id": "c4", "assets": ["DDD"]},
            {"claim_id": "c5", "assets": ["EEE"]},
            {"claim_id": "c6", "assets": ["CCC"]},
        ],
    )
    _write_spec(tmp_path, "done1", "SPY/TLT")
    _daily_stub(tmp_path, ["TLT"])
    spy_1h = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=SPY" / "part.parquet"
    spy_1h.parent.mkdir(parents=True, exist_ok=True)
    spy_1h.write_bytes(b"")
    _empty_manifest(tmp_path)

    plan = f1h.plan_equity_1h(tmp_path)
    # BBB has 2 specs; AAA/CCC/TLT have 1 spec and rank by claim count;
    # then DDD/EEE have 0 specs and rank by claim count.
    assert plan["selected"][:6] == ["BBB", "AAA", "CCC", "TLT", "DDD", "EEE"]
    rows = {row["symbol"]: row for row in plan["ranking"]}
    assert rows["BBB"]["spec_count"] == 2
    assert rows["BBB"]["done_spec_count"] == 1
    assert rows["AAA"]["spec_count"] == 1
    assert rows["AAA"]["claim_count"] == 2
    assert rows["AAA"]["claims_with_entry_and_exit"] == 2
    assert rows["TLT"]["spec_count"] == 1
    assert rows["DDD"]["claim_count"] == 3
    assert rows["EEE"]["spec_count"] == 0
    assert rows["EEE"]["claim_count"] == 1
    assert plan["skipped_existing"] == ["SPY"]
    assert "collision" in plan["skipped"]["CL"]
    assert "crypto" in plan["skipped"]["BTC-USD"]
    assert "XRP" in plan["skipped"]
    assert "CL" not in plan["selected"]
    assert "BTC-USD" not in plan["selected"]
    assert "XRP" not in plan["selected"]


def test_plan_has_no_total_cap_and_batch_limit_is_optional(tmp_path):
    _empty_manifest(tmp_path)
    assert not hasattr(f1h, "TOTAL_CAP_NEW_SYMBOLS")
    assert not hasattr(f1h, "MAX_NEW_SYMBOLS")
    symbols = [f"T{i:02d}" for i in range(45)]
    _daily_stub(tmp_path, symbols)
    # Default: no total symbol cap and no per-run batch limit.
    plan = f1h.plan_equity_1h(tmp_path, symbols=symbols)
    assert plan["max_new"] == 45
    assert plan["per_run_batch_limit"] is None
    assert plan["selected"] == symbols
    assert plan["batch_skipped"] == []
    assert not hasattr(f1h, "TOTAL_CAP_NEW_SYMBOLS")
    # Optional per-run batch size splits a pull across runs; no hard total cap.
    first = f1h.plan_equity_1h(tmp_path, symbols=symbols, max_new=20)
    assert first["selected"] == symbols[:20]
    assert first["batch_skipped"] == symbols[20:]
    assert first["per_run_batch_limit"] == 20
    second = f1h.plan_equity_1h(tmp_path, symbols=symbols, max_new=100)
    assert second["selected"] == symbols
    assert second["batch_skipped"] == []


def test_plan_ignores_prior_manifest_usage(tmp_path):
    symbols = [f"P{i:02d}" for i in range(10)]
    _daily_stub(tmp_path, symbols)
    manifest = {
        "schema": 1,
        "generated_at": None,
        "constituents": None,
        "datasets": {},
        "samples": {},
        "equity_1h_fetch": {
            "pass": f1h.PASS_NAME,
            "new_symbols": symbols,
            "selected": symbols,
        },
    }
    save_manifest(manifest, tmp_path)
    plan = f1h.plan_equity_1h(tmp_path)
    assert plan["max_new"] == 10
    assert plan["selected"] == symbols
    assert plan["batch_skipped"] == []


# ---------------------------------------------------------------------------
# Build, fill, drop, cap, re-run
# ---------------------------------------------------------------------------


def test_build_fills_gaps_and_zero_volume_enforces_cap_and_is_rerunnable(
    tmp_path, monkeypatch
):
    symbols = ["T0", "T1", "T2"]
    clean = {}
    broken_by_symbol = {}
    for symbol in symbols:
        frame = _clean_frame(symbol)
        clean[symbol] = frame
        _write_daily(tmp_path, symbol, _daily_from_frame(frame))
        if symbol == "T1":
            broken = frame.drop(index=2).copy()
            broken.loc[broken.index[4], "volume"] = 0
            broken_by_symbol[symbol] = broken
    _empty_manifest(tmp_path)

    yahoo_calls: list[str] = []
    syncster_calls: list[str] = []

    def fake_yahoo(symbol, log=print):
        yahoo_calls.append(symbol)
        return broken_by_symbol.get(symbol, clean[symbol]).copy()

    def fake_syncster(symbol, log=print):
        syncster_calls.append(symbol)
        return clean[symbol].copy()

    def fake_y5(symbol, log=print):
        raise AssertionError("Yahoo 5m fill should not be needed in this test")

    monkeypatch.setattr(f1h, "fetch_yahoo_1h", fake_yahoo)
    monkeypatch.setattr(f1h, "fetch_syncster_1h", fake_syncster)
    monkeypatch.setattr(f1h, "fetch_yahoo_5m_1h", fake_y5)

    report = f1h.build_equity_1h(
        tmp_path, symbols=symbols, max_new=2, log=lambda line: None
    )
    assert [item["symbol"] for item in report["new_files"]] == ["T0", "T1"]
    assert report["batch_skipped"] == ["T2"]
    assert report["dropped"] == []
    assert yahoo_calls == ["T0", "T1"]
    assert syncster_calls == ["T1"]

    t0_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=T0" / "part.parquet"
    t1_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=T1" / "part.parquet"
    t2_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=T2" / "part.parquet"
    assert t0_path.exists() and t1_path.exists() and not t2_path.exists()
    out = pd.read_parquet(t1_path)
    assert len(out) == 14
    assert list(out.columns) == ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
    assert str(out["timestamp"].dtype) == "datetime64[ms, UTC]"
    assert str(out["open"].dtype) == "float64"
    assert str(out["volume"].dtype) == "int64"
    assert int((out["volume"] <= 0).sum()) == 0
    pf = pq.ParquetFile(t1_path)
    assert pf.metadata.row_group(0).column(0).compression == "ZSTD"
    assert pf.schema_arrow.field("timestamp").type.unit == "ms"
    assert str(pf.schema_arrow.field("timestamp").type.tz) == "UTC"
    assert f1h.validate_equity_1h_file(t1_path, "T1", tmp_path) == []
    assert [(field.name, str(field.type)) for field in pf.schema_arrow] == f1h.EXPECTED_1H_ARROW_SCHEMA

    manifest = load_manifest(tmp_path)
    assert manifest["datasets"]["intraday_1h_T0"]["rows"] == 14
    assert manifest["datasets"]["intraday_1h_T0"]["sources"][0]["interval"] == "1h"
    t1_entry = manifest["datasets"]["intraday_1h_T1"]
    assert t1_entry["rows"] == 14
    assert t1_entry["compression"] == {"codec": "zstd", "level": 17}
    assert t1_entry["fetch"]["bars_from_source"] == {
        "yahoo_1h": 12,
        "syncster_1h_fill": 2,
        "yahoo_5m_fill": 0,
        "yahoo_30m_fill": 0,
    }
    assert t1_entry["fetch"]["zero_volume_rows_replaced"] == 1
    assert t1_entry["fetch"]["pass"] == f1h.PASS_NAME
    assert t1_entry["fetch"]["early_close_1230_bar"]["partial"] is False
    assert t1_entry["fetch"]["early_close_1230_bar"]["early_close_bar_minutes"] == 30
    assert len(t1_entry["sources"]) == 2
    assert "derived 1h bars only" in t1_entry["sources"][1]["license"]
    assert t1_entry["validation"]["missing_bars_on_nyse_1h_grid"] == 0
    assert t1_entry["validation"]["zero_volume_bars"] == 0
    assert t1_entry["validation"]["split_adjustment_check"]["days_checked"] == 2
    assert t1_entry["gaps_noted"]["short_days"] == 0
    assert manifest["equity_1h_fetch"]["new_symbols"] == ["T0", "T1"]
    assert manifest["equity_1h_fetch"]["batch_skipped"] == ["T2"]
    caps = manifest["equity_1h_fetch"]["caps"]
    assert caps["total_symbol_cap"] is None
    assert caps["per_symbol_row_cap"] is None
    assert caps["per_run_batch_limit"] == 2
    assert caps["remaining_after_this_run"] == 1
    assert caps["stored_this_run"] == 2
    assert "ranking_rule" in manifest["equity_1h_fetch"]["universe"]
    early = manifest["equity_1h_early_close_1230"]
    assert early["affected_symbols"] == {}
    assert early["symbols_with_0_partial_buckets"] == ["T0", "T1"]
    assert "20 of 30" in early["partial_case"]["cost"]
    # Stored 1h files are skipped; the next default run selects the rest.
    next_plan = f1h.plan_equity_1h(tmp_path)
    assert next_plan["skipped_existing"] == ["T0", "T1"]
    assert next_plan["selected"] == ["T2"]

    manifest_before = (tmp_path / "data" / "manifest.json").read_text()
    mtimes_before = (t0_path.stat().st_mtime_ns, t1_path.stat().st_mtime_ns)
    second = f1h.build_equity_1h(
        tmp_path, symbols=["T0", "T1"], max_new=40, log=lambda line: None
    )
    assert second["new_files"] == [] and second["dropped"] == []
    assert second["skipped_existing"] == ["T0", "T1"]
    assert (tmp_path / "data" / "manifest.json").read_text() == manifest_before
    assert (t0_path.stat().st_mtime_ns, t1_path.stat().st_mtime_ns) == mtimes_before


def test_build_drops_failing_file_with_reasons(tmp_path, monkeypatch):
    frame = _clean_frame("BAD")
    _write_daily(tmp_path, "BAD", _daily_from_frame(frame))
    _empty_manifest(tmp_path)

    def fake_yahoo(symbol, log=print):
        unadjusted = _clean_frame(symbol)
        for col in ("open", "high", "low", "close"):
            unadjusted[col] = unadjusted[col] * 2.0
        return unadjusted

    def fake_syncster(symbol, log=print):
        raise AssertionError("no fill expected")

    monkeypatch.setattr(f1h, "fetch_yahoo_1h", fake_yahoo)
    monkeypatch.setattr(f1h, "fetch_syncster_1h", fake_syncster)
    report = f1h.build_equity_1h(tmp_path, symbols=["BAD"], log=lambda line: None)
    assert report["new_files"] == []
    assert len(report["dropped"]) == 1
    dropped = report["dropped"][0]
    assert dropped["symbol"] == "BAD"
    assert any("split-adjusted" in reason for reason in dropped["reasons"])
    out_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=BAD" / "part.parquet"
    assert not out_path.exists()
    manifest = load_manifest(tmp_path)
    assert "intraday_1h_BAD" not in manifest["datasets"]
    assert manifest["equity_1h_fetch"]["dropped"][0]["symbol"] == "BAD"


def test_build_stops_plainly_when_source_refuses_runner(tmp_path, monkeypatch):
    frame = _clean_frame("BAD")
    _write_daily(tmp_path, "BAD", _daily_from_frame(frame))
    _empty_manifest(tmp_path)
    manifest_before = (tmp_path / "data" / "manifest.json").read_text()

    def fake_yahoo(symbol, log=print):
        raise f1h.YahooFetchError(
            f"Yahoo Finance 1h {symbol} failed: HTTPError('429 Too Many Requests')"
        )

    monkeypatch.setattr(f1h, "fetch_yahoo_1h", fake_yahoo)
    with pytest.raises(f1h.SourceRefusedError, match="refused the GitHub Actions runner"):
        f1h.build_equity_1h(tmp_path, symbols=["BAD"], log=lambda line: None)
    assert (tmp_path / "data" / "manifest.json").read_text() == manifest_before
    assert not (tmp_path / "data" / "intraday" / "interval=1h" / "symbol=BAD" / "part.parquet").exists()


def _five_minute_frame(session: pd.Timestamp, periods: int) -> pd.DataFrame:
    times = pd.date_range(CAL.session_open(session), periods=periods, freq="5min")
    return pd.DataFrame(
        {
            "timestamp": times.tz_convert("UTC"),
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.5,
            "volume": 10,
            "symbol": "TEST",
        }
    )


def test_yahoo_5m_partial_early_close_details_and_cost_math():
    early = pd.Timestamp("2026-11-27")
    # 40 bars of 5m = 09:30..12:45 ET; the 12:30 ET early-close bar has 4 of 6 bars.
    out = f1h._aggregate_yahoo_5m(_five_minute_frame(early, 40), "TEST")
    assert len(out) == 4
    assert out["timestamp"].iloc[-1].isoformat() == "2026-11-27T17:30:00+00:00"
    assert out.attrs["partial_early_close_buckets"] == 1
    detail = out.attrs["early_close_1230_bars"][0]
    assert detail["session_date"] == "2026-11-27"
    assert detail["bar_start_utc"] == "2026-11-27T17:30:00+00:00"
    assert detail["bars_5m_used"] == 4
    assert detail["bars_5m_expected"] == 6
    assert detail["minutes_covered"] == 20
    assert detail["minutes_expected"] == 30
    assert detail["minutes_missing"] == 10
    assert detail["missing_window_et"] == "12:50-13:00"
    assert detail["partial"] is True
    assert "20 of 30" in f1h.EARLY_CLOSE_SOURCE_NOTE
    assert "40 of 60" not in f1h.EARLY_CLOSE_SOURCE_NOTE
    assert "20 of 30" in f1h.PARTIAL_EARLY_CLOSE_COST

    # Full early close: 42 bars of 5m = 09:30..12:55 ET, 6 of 6 bars (30 min).
    out_full = f1h._aggregate_yahoo_5m(_five_minute_frame(early, 42), "TEST")
    assert len(out_full) == 4
    assert out_full.attrs["partial_early_close_buckets"] == 0
    full = out_full.attrs["early_close_1230_bars"][0]
    assert full["partial"] is False
    assert full["bars_5m_used"] == 6
    assert full["minutes_covered"] == 30
    assert full["minutes_missing"] == 0
    assert full["missing_window_et"] is None

    # Same truncation on a normal full session: the partial last bucket is dropped.
    normal = pd.Timestamp("2025-01-02")
    out_normal = f1h._aggregate_yahoo_5m(_five_minute_frame(normal, 76), "TEST")
    assert len(out_normal) == 6
    assert out_normal.attrs["partial_early_close_buckets"] == 0


def test_yahoo_30m_aggregates_full_hours_and_early_close_final_bucket():
    normal = pd.Timestamp("2025-01-02")
    times = pd.date_range(CAL.session_open(normal), CAL.session_close(normal), freq="30min", inclusive="left")
    raw = pd.DataFrame(
        {
            "timestamp": times.tz_convert("UTC"),
            "open": [100.0 + i for i in range(len(times))],
            "high": [101.0 + i for i in range(len(times))],
            "low": [99.0 + i for i in range(len(times))],
            "close": [100.5 + i for i in range(len(times))],
            "volume": [10 for _ in times],
            "symbol": "TEST",
        }
    )
    out = f1h._aggregate_yahoo_30m(raw, "TEST")
    assert len(out) == 7
    # 09:30-15:30 ET are full 60-minute buckets; the final 15:30-16:00 ET bucket is 30 minutes.
    assert out["volume"].tolist() == [20] * 6 + [10]
    assert out["timestamp"].iloc[0].isoformat() == "2025-01-02T14:30:00+00:00"
    assert out["timestamp"].iloc[-1].isoformat() == "2025-01-02T20:30:00+00:00"

    early = pd.Timestamp("2026-11-27")
    times = pd.date_range(CAL.session_open(early), CAL.session_close(early), freq="30min", inclusive="left")
    raw = pd.DataFrame(
        {
            "timestamp": times.tz_convert("UTC"),
            "open": [100.0] * len(times),
            "high": [101.0] * len(times),
            "low": [99.0] * len(times),
            "close": [100.5] * len(times),
            "volume": [10] * len(times),
            "symbol": "TEST",
        }
    )
    out_early = f1h._aggregate_yahoo_30m(raw, "TEST")
    assert len(out_early) == 4
    assert out_early["timestamp"].iloc[-1].isoformat() == "2026-11-27T17:30:00+00:00"
    assert out_early["volume"].iloc[-1] == 10  # one 30-minute bar on an early close
    # An incomplete normal hour (one 30m bar) is dropped, never invented.
    missing = raw.iloc[[0]].copy()
    missing["timestamp"] = pd.Timestamp("2025-01-02T14:30:00+00:00")
    assert f1h._aggregate_yahoo_30m(missing, "TEST").empty


def test_manifest_records_early_close_for_all_affected_symbols():
    old_note = (
        "On 2 early-close bar(s), Yahoo 5m stops at 12:45 ET; that 12:30 bar "
        "uses the 4 available 5m bars (40 of 60 minutes; no bars invented)."
    )
    wrong_source_note = (
        "Only complete 1h buckets are used, plus a shortened final early-close "
        "bucket when Yahoo 5m stops at 12:45 ET (4 of 6 5m bars, 40 of 60 minutes)."
    )
    manifest = {
        "datasets": {
            "intraday_1h_PART": {
                "symbol": "PART",
                "notes": [old_note],
                "sources": [
                    {
                        "name": "Yahoo 5m",
                        "partial_early_close_buckets": 2,
                        "range": [
                            "2026-11-27T17:30:00+00:00",
                            "2026-12-24T17:30:00+00:00",
                        ],
                        "note": wrong_source_note,
                    }
                ],
                "fetch": {
                    "pass": "equity_1h_done_specs_2026-12-31",
                    "yahoo_5m_partial_early_close_buckets": 2,
                },
            },
            "intraday_1h_FULL": {
                "symbol": "FULL",
                "notes": [],
                "sources": [
                    {
                        "name": "Yahoo 5m",
                        "partial_early_close_buckets": 0,
                        "range": [
                            "2026-11-27T17:30:00+00:00",
                            "2026-12-24T17:30:00+00:00",
                        ],
                        "note": wrong_source_note,
                    }
                ],
                "fetch": {
                    "pass": "equity_1h_done_specs_2026-12-31",
                    "yahoo_5m_partial_early_close_buckets": 0,
                },
            },
        }
    }
    f1h._refresh_early_close_manifest(manifest)
    block = manifest["equity_1h_early_close_1230"]
    assert sorted(block["affected_symbols"]) == ["PART"]
    assert "FULL" in block["symbols_with_0_partial_buckets"]
    partial = manifest["datasets"]["intraday_1h_PART"]["fetch"]["early_close_1230_bar"]
    assert partial["partial"] is True
    assert partial["partial_sessions"] == ["2026-11-27", "2026-12-24"]
    assert partial["early_close_bar_minutes"] == 30
    assert partial["normal_bar_minutes"] == 60
    assert all(bar["minutes_covered"] == 20 for bar in partial["bars_from_yahoo_5m"])
    assert all(bar["minutes_expected"] == 30 for bar in partial["bars_from_yahoo_5m"])
    assert all(bar["missing_window_et"] == "12:50-13:00" for bar in partial["bars_from_yahoo_5m"])
    assert "20 of 30" in manifest["datasets"]["intraday_1h_PART"]["notes"][0]
    assert "40 of 60" not in manifest["datasets"]["intraday_1h_PART"]["notes"][0]
    assert "20 of 30" in manifest["datasets"]["intraday_1h_PART"]["sources"][0]["note"]
    full = manifest["datasets"]["intraday_1h_FULL"]["fetch"]["early_close_1230_bar"]
    assert full["partial"] is False
    assert all(bar["minutes_covered"] == 30 for bar in full["bars_from_yahoo_5m"])
    assert all(bar["minutes_missing"] == 0 for bar in full["bars_from_yahoo_5m"])


def test_stored_file_schema_checked_against_reference(tmp_path):
    # Reference QQQ file with the expected schema; a candidate file with a
    # different dtype must fail the file-level schema check.
    ref_frame = _clean_frame("QQQ")
    ref_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=QQQ" / "part.parquet"
    write_parquet(ref_frame, ref_path, 17)
    bad = _clean_frame("BAD")
    bad["volume"] = bad["volume"].astype("float64")
    bad_path = tmp_path / "data" / "intraday" / "interval=1h" / "symbol=BAD" / "part.parquet"
    write_parquet(bad, bad_path, 17)
    _write_daily(tmp_path, "BAD", _daily_from_frame(_clean_frame("BAD")))
    problems = f1h.validate_equity_1h_file(bad_path, "BAD", tmp_path)
    assert any("Parquet schema" in problem for problem in problems)


def test_derive_syncster_1h_clamps_rows_before_calendar_start():
    # One valid 2025 session plus old rows before the XNYS calendar start.
    day = pd.Timestamp("2025-01-02")
    valid = pd.date_range(CAL.session_open(day), periods=390, freq="1min", tz="UTC")
    old = pd.date_range("2003-09-10 13:30:00+00:00", periods=5, freq="1min")
    stamps = valid.append(old)
    raw = pd.DataFrame(
        {
            "ts": stamps,
            "open": 100.0,
            "high": 100.5,
            "low": 99.5,
            "close": 100.25,
            "volume": 10,
        }
    )
    out = f1h._derive_syncster_1h(raw, "TEST")
    assert len(out) == 7
    assert out["timestamp"].iloc[0].isoformat() == "2025-01-02T14:30:00+00:00"
    assert not out["timestamp"].dt.year.eq(2003).any()
