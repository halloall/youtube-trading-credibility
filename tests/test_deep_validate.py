"""Offline tests for the deep data-quality checks. No network needed."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from marketdb.deepcheck import (
    close_only_report,
    daily_coverage_report,
    daily_jump_report,
    daily_market,
    duplicate_report,
    expected_intraday_grid,
    intraday_market,
    overlap_report,
    ohlc_report,
    status,
    timezone_report,
)
from marketdb.storage import read_parquet

REPO_ROOT = Path(__file__).resolve().parents[1]


def load_deep_validate():
    spec = importlib.util.spec_from_file_location("deep_validate", REPO_ROOT / "scripts" / "deep_validate.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def daily_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-12-23", "2026-12-24", "2026-12-28"]),
            "open": [100.0, 102.0, 104.0],
            "high": [103.0, 105.0, 107.0],
            "low": [99.0, 101.0, 103.0],
            "close": [102.0, 104.0, 106.0],
            "adj_close": [102.0, 104.0, 106.0],
            "volume": [1000, 1100, 1200],
            "ticker": "TEST",
        }
    )


def equity_5m_grid() -> pd.DatetimeIndex:
    # 2026-12-24 was a half day (close 13:00 ET = 18:00Z): 42 bars.
    # 2026-12-28 was a normal day (close 16:00 ET = 21:00Z): 78 bars.
    parts = [
        pd.date_range("2026-12-24 14:30", "2026-12-24 18:00", freq="5min", inclusive="left", tz="UTC"),
        pd.date_range("2026-12-28 14:30", "2026-12-28 21:00", freq="5min", inclusive="left", tz="UTC"),
    ]
    return parts[0].append(parts[1:])


def grid_frame(ts: pd.DatetimeIndex) -> pd.DataFrame:
    n = len(ts)
    return pd.DataFrame(
        {
            "timestamp": ts,
            "open": np.full(n, 10.0),
            "high": np.full(n, 10.2),
            "low": np.full(n, 9.9),
            "close": np.full(n, 10.1),
            "volume": np.full(n, 100, dtype="int64"),
            "symbol": "SPY",
        }
    )


def test_ohlc_report_counts_violations():
    df = daily_df()
    assert ohlc_report(df)["high_below_open_close"] == 0
    bad = daily_df()
    bad.loc[0, "high"] = 90.0
    bad.loc[1, "low"] = 110.0
    bad.loc[2, "close"] = 0.0
    bad.loc[2, "volume"] = -5
    rep = ohlc_report(bad)
    assert rep["high_below_open_close"] == 1
    assert rep["low_above_open_close"] == 2  # low above open/close on rows 1 and 2
    assert rep["nonpositive_prices"] == 1
    assert rep["negative_volume"] == 1


def test_high_equals_low_longest_run():
    df = daily_df()
    for i in range(3):
        df.loc[i, ["open", "high", "low", "close"]] = 100.0
    rep = ohlc_report(df)
    assert rep["high_equals_low"] == 3
    assert rep["longest_high_equals_low_run"] == 3


def test_duplicate_report_counts_pairs():
    df = daily_df()
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    rep = duplicate_report(df, "date", "ticker")
    assert rep["duplicate_timestamps"] == 1
    assert rep["duplicate_symbol_timestamp"] == 1


def test_timezone_report_rejects_naive_and_unsorted():
    ts = pd.date_range("2026-12-28 14:30", periods=3, freq="5min", tz="UTC").as_unit("ms")
    ok = timezone_report(pd.DataFrame({"timestamp": ts}), "timestamp")
    assert ok["tz_aware_utc"] and ok["monotonic"] and ok["dst_safe"] and ok["naive_timestamps"] == 0
    naive = timezone_report(pd.DataFrame({"timestamp": ts.tz_localize(None)}), "timestamp")
    assert not naive["tz_aware_utc"] and naive["naive_timestamps"] == 3
    unsorted = timezone_report(pd.DataFrame({"timestamp": ts[::-1]}), "timestamp")
    assert not unsorted["monotonic"]


def test_daily_jump_report_separates_splits_from_real_jumps():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["2026-01-02", "2026-01-05", "2026-01-06", "2026-01-07"]),
            "close": [100.0, 50.0, 70.0, 70.0],  # day 2 = 2:1 split, day 3 = +40% real jump
            "adj_close": [100.0, 100.0, 140.0, 140.0],
        }
    )
    rep = daily_jump_report(df)
    assert rep["jumps_over_25pct"] == 2
    assert rep["split_explained"] == 1
    assert rep["unexplained"] == 1
    assert rep["examples"][0]["date"] == "2026-01-06"


def test_daily_coverage_detects_missing_session_and_off_calendar_date():
    ok = daily_coverage_report(pd.to_datetime(["2026-12-23", "2026-12-24", "2026-12-28"]), "TEST")
    assert ok["expected_sessions"] == 3 and ok["missing_sessions"] == 0 and ok["non_session_dates"] == 0
    gap = daily_coverage_report(pd.to_datetime(["2026-12-23", "2026-12-28"]), "TEST")
    assert gap["expected_sessions"] == 3 and gap["missing_sessions"] == 1  # 2026-12-24 only
    gap3 = daily_coverage_report(pd.to_datetime(["2026-12-22", "2026-12-28"]), "TEST")
    assert gap3["missing_sessions"] == 2 and gap3["longest_gap_sessions"] == 2  # 12-23, 12-24
    weekend = daily_coverage_report(pd.to_datetime(["2026-12-23", "2026-12-26", "2026-12-28"]), "TEST")
    assert weekend["non_session_dates"] == 1


def test_daily_coverage_crypto_is_247():
    rep = daily_coverage_report(pd.to_datetime(["2026-12-23", "2026-12-24", "2026-12-26", "2026-12-28"]), "BTC-USD")
    assert rep["market"] == "crypto"
    assert rep["expected_sessions"] == 6
    assert rep["missing_sessions"] == 2  # 2026-12-25 and 2026-12-27
    assert rep["non_session_dates"] == 0


def test_equity_5m_grid_handles_holiday_early_close_and_session_hours():
    grid = equity_5m_grid()
    df = grid_frame(grid)
    rep = expected_intraday_grid(pd.DatetimeIndex(df["timestamp"]), "5m")
    assert rep["expected_bars"] == 120  # 42 half day + 78 normal day
    assert rep["missing_bars"] == 0
    assert rep["trading_days_expected"] == 2 and rep["trading_days_covered"] == 2
    assert rep["outside_session_bars"] == 0 and rep["holiday_bars"] == 0 and rep["off_grid_bars"] == 0

    holiday_bar = pd.Timestamp("2026-12-25 15:00", tz="UTC")  # Christmas: NYSE closed
    after_close = pd.Timestamp("2026-12-28 21:30", tz="UTC")
    extra = grid_frame(pd.DatetimeIndex([holiday_bar, after_close]))
    combined = pd.concat([df, extra], ignore_index=True).sort_values("timestamp")
    rep2 = expected_intraday_grid(pd.DatetimeIndex(combined["timestamp"]), "5m")
    assert rep2["holiday_bars"] == 1
    assert rep2["outside_session_bars"] == 1


def test_equity_grid_reports_missing_bars_and_empty_sessions():
    df = grid_frame(equity_5m_grid())
    df = df[df["timestamp"] != pd.Timestamp("2026-12-28 15:00", tz="UTC")].reset_index(drop=True)
    rep = expected_intraday_grid(pd.DatetimeIndex(df["timestamp"]), "5m")
    assert rep["missing_bars"] == 1
    assert rep["gap_runs"] == 1 and rep["longest_gap_bars"] == 1
    assert rep["longest_gap_start"] == "2026-12-28 15:00:00+00:00"

    only_one_day = df[df["timestamp"] < pd.Timestamp("2026-12-28 00:00", tz="UTC")].reset_index(drop=True)
    rep2 = expected_intraday_grid(pd.DatetimeIndex(only_one_day["timestamp"]), "5m")
    assert rep2["trading_days_missing"] == 0  # range ends on 2026-12-24; no session is inside the stored range after it


def test_crypto_24_7_grid_reports_missing_bars():
    ts = pd.date_range("2026-12-28 00:00", periods=5, freq="5min", tz="UTC")
    ts = ts.delete(2)
    rep = expected_intraday_grid(ts, "5m", market="crypto")
    assert rep["expected_bars"] == 5 and rep["missing_bars"] == 1
    assert rep["longest_gap_start"] == "2026-12-28 00:10:00+00:00"
    assert rep["outside_session_bars"] == 0 and rep["holiday_bars"] == 0


def test_overlap_report_flags_days_over_one_percent():
    daily = daily_df()[["date", "close"]]
    ts = pd.date_range("2026-12-28 14:30", periods=3, freq="5min", tz="UTC")
    intraday = pd.DataFrame({"timestamp": ts, "close": [105.0, 106.0, 106.0]})
    rep = overlap_report(daily, intraday)
    assert rep["common_days"] == 1 and rep["days_disagree_over_1pct"] == 0
    intraday2 = pd.DataFrame({"timestamp": ts, "close": [105.0, 106.0, 102.0]})
    rep2 = overlap_report(daily, intraday2)
    assert rep2["days_disagree_over_1pct"] == 1
    assert rep2["examples"][0]["date"] == "2026-12-28"


def test_status_prefers_fail_over_warn():
    assert status(True) == "PASS"
    assert status(False, warn=True) == "WARN"
    assert status(False) == "FAIL"


def test_sample_daily_parts_pass_deep_checks():
    dv = load_deep_validate()
    frames = [read_parquet(p) for p in sorted((REPO_ROOT / "data" / "sample" / "daily" / "ticker=AAPL").glob("*.parquet"))]
    df = pd.concat(frames, ignore_index=True).sort_values("date").reset_index(drop=True)
    entry = dv.evaluate_daily(df, "AAPL")
    assert entry["rows"] == 251
    assert entry["duplicates"]["duplicate_timestamps"] == 0
    assert "FAIL" not in entry["checks"].values()
    assert entry["coverage"]["missing_sessions"] == 0


def test_sample_intraday_5m_spy_passes_hard_checks():
    dv = load_deep_validate()
    df = read_parquet(REPO_ROOT / "data" / "sample" / "intraday" / "interval=5m" / "symbol=SPY" / "part.parquet")
    entry = dv.evaluate_intraday(df, "5m", "SPY")
    assert entry["rows"] == 118
    assert entry["checks"]["timezone_utc"] == "PASS"
    assert entry["checks"]["calendar_anomalies"] == "PASS"
    assert entry["checks"]["duplicates"] == "PASS"
    assert entry["grid"]["trading_days_covered"] == 2
    # 2026-12-24 half day is short in the sample (40 of 42 grid bars)
    assert entry["grid"]["missing_bars"] == 2


def test_market_classes_for_daily_and_intraday():
    assert daily_market("BTC-USD") == "crypto"
    assert daily_market("XRP") == "crypto"
    assert daily_market("DXY") == "other"
    assert daily_market("EURUSD") == "other"
    assert daily_market("AAPL") == "equity"
    assert daily_market("NQ") == "other"
    assert intraday_market("ETH-USD") == "crypto"
    assert intraday_market("NQ") == "futures"
    assert intraday_market("EURUSD") == "fx"
    assert intraday_market("NIFTY 50") == "index"
    assert intraday_market("IWM") == "equity"


def test_close_only_report_counts_pre2000_and_zero_volume():
    df = pd.DataFrame(
        {
            "date": pd.to_datetime(["1999-12-30", "1999-12-31", "2000-01-03", "2026-12-28"]),
            "open": [1.0, 2.0, 3.0, 4.0],
            "high": [1.0, 5.0, 3.0, 6.0],
            "low": [1.0, 1.0, 3.0, 2.0],
            "close": [1.0, 4.0, 3.0, 7.0],
            "volume": [0, 100, 0, 50],
        }
    )
    rep = close_only_report(df)
    assert rep["rows"] == 4
    assert rep["rows_close_only"] == 2  # 1999-12-30 and 2000-01-03
    assert rep["rows_before_2000"] == 2
    assert rep["rows_close_only_before_2000"] == 1
    assert rep["rows_close_only_before_2000_zero_volume"] == 1
    assert rep["first_close_only_before_2000"] == "1999-12-30"
    assert rep["last_close_only_before_2000"] == "1999-12-30"
    assert close_only_report(pd.DataFrame({"open": [1.0]}))["rows"] == 0


def test_futures_grid_skips_nyse_calendar():
    ts = pd.date_range("2026-12-28 15:00", periods=5, freq="5min", tz="UTC")
    rep = expected_intraday_grid(ts, "5m", market="futures")
    assert rep["calendar_skipped"] is True
    assert rep["expected_bars"] is None
    assert rep["missing_bars"] is None
    assert rep["off_grid_bars"] == 0


def test_index_grid_skips_nyse_calendar():
    ts = pd.date_range("2026-01-05 03:45", periods=5, freq="1min", tz="UTC")
    rep = expected_intraday_grid(ts, "1m", market="index")
    assert rep["market"] == "index"
    assert rep["calendar_skipped"] is True
    assert "NSE index" in rep["calendar_note"]
    assert rep["expected_bars"] is None
    assert rep["missing_bars"] is None
    assert rep["off_grid_bars"] == 0


def test_1h_equity_grid_aligns_to_session_open():
    ts = pd.date_range("2026-12-24 14:30", periods=4, freq="1h", tz="UTC")  # 4 bars on a half day
    rep = expected_intraday_grid(ts, "1h")
    assert rep["expected_bars"] == 4
    assert rep["missing_bars"] == 0
    assert rep["off_grid_bars"] == 0
    assert rep["trading_days_covered"] == 1
    bad = expected_intraday_grid(pd.DatetimeIndex([pd.Timestamp("2026-12-24 15:00", tz="UTC")]), "1h")
    assert bad["off_grid_bars"] == 1
