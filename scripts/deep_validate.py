#!/usr/bin/env python3
"""Deep data-quality validation for stored market datasets.

Checks every dataset and symbol for duplicates, OHLC sanity, timezone/ordering,
exchange-calendar coverage and gaps, split/outlier jumps and daily-vs-intraday
close agreement. Prints a readable report and writes full per-symbol details to
data/_state/deep_validate.json. Exit code 1 if any hard check fails.

No network calls.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.deepcheck import (  # noqa: E402
    HLE_RUN_WARN,
    close_only_report,
    daily_coverage_report,
    daily_jump_report,
    daily_market,
    duplicate_report,
    expected_intraday_grid,
    intraday_market,
    ohlc_report,
    overlap_report,
    status,
    timezone_report,
)
from marketdb.storage import DAILY_COLUMNS, INTRADAY_COLUMNS, read_parquet  # noqa: E402

INTERVALS = {"1m", "5m", "15m", "1h", "4h"}


def check_frame(df: pd.DataFrame, market: str) -> dict:
    """OHLC, volume, duplicates and zero-range checks shared by daily and intraday."""
    ohlc = ohlc_report(df)
    checks = {
        "ohlc_sanity": status(ohlc["high_below_open_close"] + ohlc["low_above_open_close"] + ohlc["high_below_low"] == 0),
        "prices_positive": status(ohlc["nonpositive_prices"] == 0),
        "volume_nonnegative": status(ohlc["negative_volume"] == 0),
        "zero_volume": status(ohlc["zero_volume"] == 0, warn=True),
        "high_equals_low_runs": status(ohlc["longest_high_equals_low_run"] < HLE_RUN_WARN, warn=True),
    }
    return {"ohlc": ohlc, "checks": checks}


def evaluate_daily(df: pd.DataFrame, ticker: str) -> dict:
    market = daily_market(ticker)
    key = "date"
    dup = duplicate_report(df, key, "ticker")
    tz = timezone_report(df, key)
    shared = check_frame(df, market)
    cov = daily_coverage_report(df["date"], ticker)
    jumps = daily_jump_report(df)
    close_only = close_only_report(df)
    checks = dict(shared["checks"])
    checks["duplicates"] = status(dup["duplicate_timestamps"] == 0 and dup["duplicate_symbol_timestamp"] == 0)
    checks["monotonic_time"] = status(bool(tz["monotonic"]))
    if market in ("equity", "crypto"):
        checks["calendar_anomalies"] = status(cov["non_session_dates"] == 0)
        checks["session_coverage"] = status(cov["missing_sessions"] == 0, warn=True)
    else:
        checks["calendar_anomalies"] = "n/a"
        checks["session_coverage"] = "n/a"
    checks["outlier_jumps_splits"] = status(jumps["unexplained"] == 0, warn=True)
    return {
        "ticker": ticker,
        "market": market,
        "rows": int(len(df)),
        "first": cov["first_date"],
        "last": cov["last_date"],
        "duplicates": dup,
        "timezone": tz,
        "coverage": cov,
        "jumps": jumps,
        "close_only": close_only,
        "ohlc": shared["ohlc"],
        "checks": checks,
    }


def evaluate_intraday(df: pd.DataFrame, interval: str, symbol: str, calendar_name: str = "XNYS") -> dict:
    market = intraday_market(symbol)
    dup = duplicate_report(df, "timestamp", "symbol")
    tz = timezone_report(df, "timestamp")
    shared = check_frame(df, market)
    grid = expected_intraday_grid(pd.DatetimeIndex(df["timestamp"]), interval, market=market, calendar_name=calendar_name)
    c = df["close"].to_numpy(dtype=float)
    jumps25 = int((abs(c[1:] / c[:-1] - 1.0) > 0.25).sum()) if len(c) > 1 else 0
    checks = dict(shared["checks"])
    checks["duplicates"] = status(dup["duplicate_timestamps"] == 0 and dup["duplicate_symbol_timestamp"] == 0)
    checks["monotonic_time"] = status(bool(tz["monotonic"]))
    checks["timezone_utc"] = status(bool(tz["tz_aware_utc"]) and tz["naive_timestamps"] == 0 and tz["null_timestamps"] == 0 and bool(tz["dst_safe"]))
    if market in ("futures", "fx"):
        checks["calendar_anomalies"] = "n/a"
        checks["grid_alignment"] = "n/a"
        checks["session_coverage"] = "n/a"
        checks["gaps"] = "n/a"
    elif market == "index":
        checks["calendar_anomalies"] = "n/a"
        checks["grid_alignment"] = status(grid["off_grid_bars"] == 0)
        checks["session_coverage"] = "n/a"
        checks["gaps"] = "n/a"
    else:
        checks["calendar_anomalies"] = status(grid["outside_session_bars"] == 0 and grid["holiday_bars"] == 0 and grid["off_grid_bars"] == 0) if market == "equity" else "PASS"
        checks["grid_alignment"] = status(grid["off_grid_bars"] == 0)
        checks["session_coverage"] = status(grid["trading_days_missing"] in (0, None), warn=True)
        checks["gaps"] = status(grid["missing_bars"] == 0, warn=True)
    checks["outlier_jumps"] = status(jumps25 == 0, warn=True)
    return {
        "symbol": symbol,
        "market": market,
        "interval": interval,
        "rows": int(len(df)),
        "duplicates": dup,
        "timezone": tz,
        "grid": grid,
        "jumps_over_25pct": jumps25,
        "ohlc": shared["ohlc"],
        "checks": checks,
    }


def add_overlap(entry: dict, daily_df: pd.DataFrame | None, intraday_df: pd.DataFrame, symbol: str) -> None:
    if daily_df is None:
        return
    market = "crypto" if intraday_market(symbol) == "crypto" else "equity"
    rep = overlap_report(daily_df, intraday_df, market=market)
    entry["overlap"] = rep
    entry["checks"]["daily_intraday_overlap"] = status(rep["common_days"] == 0 or rep["days_disagree_over_1pct"] == 0, warn=True)


def merge_checks(datasets: list[dict]) -> dict:
    """Aggregate per-symbol check statuses: FAIL wins over WARN wins over PASS."""
    keys: list[str] = []
    for entry in datasets:
        for k in entry["checks"]:
            if k not in keys:
                keys.append(k)
    out = {}
    for k in keys:
        values = [e["checks"].get(k, "PASS") for e in datasets]
        out[k] = "FAIL" if "FAIL" in values else ("WARN" if "WARN" in values else "PASS")
    return out


def print_block(title: str, entry_keys: dict, rows: int, first: str, last: str, notes: list[str] | None = None) -> None:
    print(f"\n== {title} ==")
    print(f"rows={rows} first={first} last={last}")
    for check, value in entry_keys.items():
        print(f"  [{value}] {check}")
    for note in notes or []:
        print(f"  note: {note}")


def run(root: Path, calendar_name: str = "XNYS") -> dict:
    report: dict = {"root": str(root), "datasets": {}, "symbols": {}, "hard_failures": [], "warnings": []}

    # ---- daily full datasets ----
    daily_files = sorted((root / "data" / "daily").glob("ticker=*/part.parquet"))
    daily_entries = []
    daily_frames: dict[str, pd.DataFrame] = {}
    for path in daily_files:
        ticker = path.parent.name.split("=", 1)[1]
        try:
            schema = pq.read_schema(path)
            df = read_parquet(path)
        except Exception as exc:  # noqa: BLE001
            daily_entries.append({"ticker": ticker, "checks": {"readable": "FAIL"}, "error": repr(exc)})
            continue
        entry = evaluate_daily(df, ticker)
        entry["checks"]["schema"] = status(list(df.columns) == DAILY_COLUMNS and str(schema.field("date").type) == "date32[day]")
        entry["checks"]["ticker_column"] = status(set(df["ticker"].unique()) == {ticker})
        daily_entries.append(entry)
        daily_frames[ticker] = df

    if daily_entries:
        total_rows = sum(e.get("rows", 0) for e in daily_entries)
        agg = merge_checks(daily_entries)
        first = min((e["first"] for e in daily_entries if e.get("first")), default=None)
        last = max((e["last"] for e in daily_entries if e.get("last")), default=None)
        jumps = [e["jumps"] for e in daily_entries if "jumps" in e]
        summary = {
            "tickers": len(daily_entries),
            "rows": total_rows,
            "first": first,
            "last": last,
            "checks": agg,
            "duplicate_timestamps": sum(e["duplicates"]["duplicate_timestamps"] for e in daily_entries if "duplicates" in e),
            "duplicate_symbol_timestamp": sum(e["duplicates"]["duplicate_symbol_timestamp"] for e in daily_entries if "duplicates" in e),
            "high_below_open_close": sum(e["ohlc"]["high_below_open_close"] for e in daily_entries if "ohlc" in e),
            "low_above_open_close": sum(e["ohlc"]["low_above_open_close"] for e in daily_entries if "ohlc" in e),
            "high_below_low": sum(e["ohlc"]["high_below_low"] for e in daily_entries if "ohlc" in e),
            "nonpositive_prices": sum(e["ohlc"]["nonpositive_prices"] for e in daily_entries if "ohlc" in e),
            "negative_volume": sum(e["ohlc"]["negative_volume"] for e in daily_entries if "ohlc" in e),
            "zero_volume": sum(e["ohlc"]["zero_volume"] for e in daily_entries if "ohlc" in e),
            "high_equals_low": sum(e["ohlc"]["high_equals_low"] for e in daily_entries if "ohlc" in e),
            "tickers_with_long_flat_runs": sum(1 for e in daily_entries if "ohlc" in e and e["ohlc"]["longest_high_equals_low_run"] >= HLE_RUN_WARN),
            "worst_flat_run": max((e["ohlc"]["longest_high_equals_low_run"] for e in daily_entries if "ohlc" in e), default=0),
            "non_session_dates": sum(e["coverage"]["non_session_dates"] for e in daily_entries if "coverage" in e),
            "tickers_with_missing_sessions": sum(1 for e in daily_entries if e.get("market") == "equity" and e.get("coverage", {}).get("missing_sessions", 0) > 0),
            "tickers_with_no_gaps": sum(1 for e in daily_entries if e.get("market") == "equity" and e.get("coverage", {}).get("missing_sessions", 0) == 0),
            "jumps_over_25pct": sum(j["jumps_over_25pct"] for j in jumps),
            "split_explained": sum(j["split_explained"] for j in jumps),
            "unexplained_jumps": sum(j["unexplained"] for j in jumps),
            "calendar_limited_tickers": sum(1 for e in daily_entries if e.get("coverage", {}).get("calendar_limited")),
            "rows_before_2000": sum(e.get("close_only", {}).get("rows_before_2000", 0) for e in daily_entries),
            "close_only_rows": sum(e.get("close_only", {}).get("rows_close_only", 0) for e in daily_entries),
            "close_only_rows_before_2000": sum(e.get("close_only", {}).get("rows_close_only_before_2000", 0) for e in daily_entries),
            "close_only_rows_before_2000_zero_volume": sum(e.get("close_only", {}).get("rows_close_only_before_2000_zero_volume", 0) for e in daily_entries),
            "close_only_tickers_before_2000": sum(1 for e in daily_entries if e.get("close_only", {}).get("rows_close_only_before_2000", 0) > 0),
            "other_daily_tickers": [e["ticker"] for e in daily_entries if e.get("market") == "other"],
            "crypto_daily_tickers": sum(1 for e in daily_entries if e.get("market") == "crypto"),
        }
        # union of dates checked against the calendar (NYSE equities only)
        union_dates: set[str] = set()
        for ticker, df in daily_frames.items():
            if daily_market(ticker) != "equity":
                continue
            union_dates.update(pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d"))
        union_cov = daily_coverage_report(pd.to_datetime(sorted(union_dates)), "MARKET")
        summary["union_expected_sessions"] = union_cov["expected_sessions"]
        summary["union_sessions_covered"] = union_cov["sessions_covered"]
        summary["union_missing_sessions"] = union_cov["missing_sessions"]
        summary["union_non_session_dates"] = union_cov["non_session_dates"]
        summary["union_longest_missing_run"] = union_cov["longest_gap_sessions"]
        report["datasets"]["daily_us_stocks"] = summary
        report["symbols"]["daily_us_stocks"] = daily_entries
        notes = [
            f"calendar={calendar_name}; exchange_calendars starts {union_cov.get('calendar_first_session')}; {summary['calendar_limited_tickers']} tickers have history before that and are counted for sessions inside the calendar range only",
            f"crypto daily series ({summary['crypto_daily_tickers']}) are 24/7 and excluded from NYSE session checks; FX/index series ({', '.join(summary['other_daily_tickers'])}) also skip the NYSE calendar",
            f"flat high==low rows total {summary['high_equals_low']}; {summary['tickers_with_long_flat_runs']} tickers have runs >= {HLE_RUN_WARN} (old Yahoo close-only history)",
            f"jumps > 25%: {summary['jumps_over_25pct']} total, {summary['split_explained']} explained by adj_close factor (splits), {summary['unexplained_jumps']} unexplained",
            f"close-only rows before 2000 (open=high=low=close, kept unchanged, usable for close/adj_close rules only): {summary['close_only_rows_before_2000']} in {summary['close_only_tickers_before_2000']} tickers ({summary['close_only_rows_before_2000_zero_volume']} with zero volume)",
        ]
        print_block("daily_us_stocks", agg, total_rows, first or "-", last or "-", notes)
        for k in ("duplicate_timestamps", "duplicate_symbol_timestamp", "high_below_open_close", "low_above_open_close", "high_below_low", "nonpositive_prices", "negative_volume", "zero_volume", "high_equals_low", "non_session_dates", "tickers_with_long_flat_runs", "worst_flat_run", "jumps_over_25pct", "split_explained", "unexplained_jumps", "tickers_with_missing_sessions", "union_expected_sessions", "union_sessions_covered", "union_missing_sessions", "rows_before_2000", "close_only_rows", "close_only_rows_before_2000", "close_only_rows_before_2000_zero_volume"):
            print(f"  {k}={summary[k]}")

    # ---- intraday full datasets ----
    intraday_root = root / "data" / "intraday"
    for interval_dir in sorted(intraday_root.glob("interval=*")):
        interval = interval_dir.name.split("=", 1)[1]
        if interval not in INTERVALS:
            continue
        for symbol_dir in sorted(interval_dir.glob("symbol=*")):
            symbol = symbol_dir.name.split("=", 1)[1]
            path = symbol_dir / "part.parquet"
            if not path.exists():
                continue
            key = f"intraday_{interval}_{symbol}"
            try:
                schema = pq.read_schema(path)
                df = read_parquet(path)
            except Exception as exc:  # noqa: BLE001
                report["datasets"][key] = {"error": repr(exc), "checks": {"readable": "FAIL"}}
                continue
            entry = evaluate_intraday(df, interval, symbol, calendar_name)
            entry["checks"]["schema"] = status(list(df.columns) == INTRADAY_COLUMNS and str(schema.field("timestamp").type).startswith("timestamp[ms"))
            entry["checks"]["symbol_column"] = status(set(df["symbol"].unique()) == {symbol})
            if interval in ("1m", "5m"):
                add_overlap(entry, daily_frames.get(symbol), df, symbol)
            report["datasets"][key] = entry
            g = entry["grid"]
            notes = []
            if entry["market"] == "futures":
                notes.append("futures series (CME hours): NYSE calendar, session-grid and gap checks not applied; schema, duplicates, timezone, OHLC, volume and jump checks applied")
            elif entry["market"] == "fx":
                notes.append("FX series (24/5): NYSE calendar, session-grid and gap checks not applied; schema, duplicates, timezone, OHLC, volume and jump checks applied")
            elif entry["market"] == "index":
                notes.append("NSE index series (09:15-15:30 IST): NYSE calendar, session-grid and gap checks not applied; schema, duplicates, timezone, OHLC, volume and jump checks applied; zero volume is expected for an index (WARN only)")
            elif entry["market"] == "equity":
                notes.append(f"calendar={calendar_name}; sessions expected={g['trading_days_expected']} covered={g['trading_days_covered']} missing={g['trading_days_missing']}")
                notes.append(f"bars expected={g['expected_bars']} in grid={g['bars_in_grid']} outside session={g['outside_session_bars']} holiday={g['holiday_bars']} off-grid={g['off_grid_bars']}")
                notes.append(f"missing bars on trading-day grid={g['missing_bars']} gap runs={g['gap_runs']} longest gap={g['longest_gap_bars']} bars ({g['longest_gap_hours']} h from {g['longest_gap_start']})")
            else:
                notes.append(f"24/7 grid: expected={g['expected_bars']} missing={g['missing_bars']} gap runs={g['gap_runs']} longest gap={g['longest_gap_bars']} bars ({g['longest_gap_hours']} h from {g['longest_gap_start']})")
            if "overlap" in entry:
                o = entry["overlap"]
                notes.append(f"daily vs intraday close: common days={o['common_days']} disagree >1%={o['days_disagree_over_1pct']} median abs diff={o['median_abs_rel_diff']} max={o['max_abs_rel_diff']}")
                if entry["market"] == "crypto":
                    notes.append("BTC daily is Yahoo BTC-USD (UTC day close); intraday is Binance BTCUSDT, so cross-venue differences are expected")
            print_block(key, entry["checks"], entry["rows"], g["first_ts"], g["last_ts"], notes)
            for f in ("duplicate_timestamps", "duplicate_symbol_timestamp", "high_below_open_close", "low_above_open_close", "high_below_low", "nonpositive_prices", "negative_volume", "zero_volume", "high_equals_low", "longest_high_equals_low_run", "jumps_over_25pct", "missing_bars", "gap_runs", "longest_gap_bars", "longest_gap_hours", "outside_session_bars", "holiday_bars", "off_grid_bars"):
                if f in ("duplicate_timestamps", "duplicate_symbol_timestamp"):
                    print(f"  {f}={entry['duplicates'][f]}")
                elif f == "jumps_over_25pct":
                    print(f"  {f}={entry['jumps_over_25pct']}")
                elif f in entry["ohlc"]:
                    print(f"  {f}={entry['ohlc'][f]}")

    # ---- sample datasets ----
    sample_daily = root / "data" / "sample" / "daily"
    if sample_daily.exists():
        for ticker_dir in sorted(sample_daily.glob("ticker=*")):
            parts = sorted(ticker_dir.glob("*.parquet"))
            if not parts:
                continue
            ticker = ticker_dir.name.split("=", 1)[1]
            frames = [read_parquet(p) for p in parts]
            df = pd.concat(frames, ignore_index=True).sort_values("date").reset_index(drop=True)
            entry = evaluate_daily(df, ticker)
            key = f"sample_daily_{ticker}"
            report["datasets"][key] = entry
            print_block(key, entry["checks"], entry["rows"], entry["first"], entry["last"], [f"parts={len(parts)}"])
    sample_intraday = root / "data" / "sample" / "intraday"
    if sample_intraday.exists():
        for interval_dir in sorted(sample_intraday.glob("interval=*")):
            interval = interval_dir.name.split("=", 1)[1]
            for symbol_dir in sorted(interval_dir.glob("symbol=*")):
                symbol = symbol_dir.name.split("=", 1)[1]
                path = symbol_dir / "part.parquet"
                if not path.exists():
                    continue
                df = read_parquet(path)
                entry = evaluate_intraday(df, interval, symbol, calendar_name)
                if symbol in daily_frames:
                    add_overlap(entry, daily_frames[symbol], df, symbol)
                key = f"sample_intraday_{interval}_{symbol}"
                report["datasets"][key] = entry
                print_block(key, entry["checks"], entry["rows"], entry["grid"]["first_ts"], entry["grid"]["last_ts"], [])

    # ---- collect failures / warnings ----
    def scan(name: str, checks: dict) -> None:
        for check, value in checks.items():
            if value == "FAIL":
                report["hard_failures"].append(f"{name}: {check}")
            elif value == "WARN":
                report["warnings"].append(f"{name}: {check}")

    for key, value in report["datasets"].items():
        if "checks" in value:
            scan(key, value["checks"])
    for entry in daily_entries:
        scan("daily/" + entry["ticker"], entry["checks"])
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--out", type=Path, default=None, help="JSON report path (default data/_state/deep_validate.json)")
    parser.add_argument("--no-write", action="store_true")
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    report = run(root)
    out = args.out or (root / "data" / "_state" / "deep_validate.json")
    if not args.no_write:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=1, default=str) + "\n")
        print(f"\n[deep_validate] full per-symbol report: {out}")
    print(f"\n[deep_validate] hard failures={len(report['hard_failures'])} warnings={len(report['warnings'])}")
    if report["hard_failures"]:
        print("[deep_validate] FAILED")
        for item in report["hard_failures"][:50]:
            print("  -", item)
        return 1
    print("[deep_validate] OK (no hard failures)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
