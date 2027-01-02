"""Build manifest entries by scanning the stored Parquet datasets."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .manifest import now_utc
from .symbols import is_futures_symbol

INTERVAL_MINUTES = {"1m": 1, "5m": 5, "15m": 15, "1h": 60, "4h": 240}
EXPECTED_EQUITY_BARS = {"1m": 390, "5m": 78, "15m": 26, "1h": 7, "4h": 2}
EXPECTED_NSE_BARS = {"1m": 375}
# NSE index series use the 09:15-15:30 IST session, not the NYSE calendar.
NSE_INDEX_SYMBOLS = frozenset({"NIFTY 50"})
# Intraday futures/FX/index series that do not follow the NYSE regular session.
FUTURES_SYMBOLS = frozenset({"NQ", "MNQ", "ES", "MES", "CL", "YM", "GC", "SI", "MGC", "SIL", "MYM", "M2K"})
FX_SYMBOLS = frozenset({"EURUSD", "EURAUD", "DXY"})
INDEX_SYMBOLS = frozenset({"VIX", "VIX3M", "TNX"})
# Daily series that do not follow the NYSE stock calendar (calendar checks vs SPY skipped).
NON_NYSE_DAILY = frozenset({"BTC-USD", "NQ", "DXY", "EURUSD", "EURAUD", "VIX", "VIX3M", "TNX", "FTSE", "NDX", "SPX", "DJI", "RUT", "PEOPLE"})
CRYPTO_SYMBOLS = frozenset({"BTC-USD", "ETH-USD", "DOGE-USD", "SOL-USD", "BNB-USD", "XRP", "PEOPLE"})
NSE_REGULAR_START_MIN = 9 * 60 + 15
NSE_REGULAR_END_MIN = 15 * 60 + 30  # exclusive: last regular 1m bar starts 15:29
NSE_FULL_DAY_BARS = 375
# NSE Muhurat / special sessions present in the NIFTY 50 source. Values are the
# inclusive local (Asia/Kolkata) bar windows seen in the source; bars are never filled.
NSE_SPECIAL_SESSIONS = {
    "2015-11-11": ("17:30", "18:44"),
    "2016-10-30": ("18:30", "19:15"),
    "2017-10-19": ("18:30", "19:29"),
    "2018-11-07": ("17:30", "18:29"),
    "2019-10-27": ("18:15", "19:14"),
    "2020-11-14": ("18:15", "19:14"),
    "2021-11-04": ("18:15", "19:14"),
    "2022-10-24": ("18:15", "19:14"),
    "2023-11-12": ("18:15", "19:14"),
    "2024-11-01": ("18:00", "18:59"),
    "2025-10-21": ("13:45", "14:44"),
}


def hhmm_to_minutes(value: str) -> int:
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


def nse_session_window(day: str) -> tuple[int, int]:
    """Inclusive local minute window for an NSE index day (special session or regular)."""
    if day in NSE_SPECIAL_SESSIONS:
        start, end = NSE_SPECIAL_SESSIONS[day]
        return hhmm_to_minutes(start), hhmm_to_minutes(end)
    return NSE_REGULAR_START_MIN, NSE_REGULAR_END_MIN - 1


def nse_expected_bars_for_day(day: str, interval: str = "1m") -> int:
    if interval != "1m":
        return EXPECTED_NSE_BARS.get(interval, NSE_FULL_DAY_BARS)
    if day in NSE_SPECIAL_SESSIONS:
        start, end = nse_session_window(day)
        return end - start + 1
    return NSE_FULL_DAY_BARS


def _iso(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, str):
        return value
    ts = pd.Timestamp(value)
    if ts.tzinfo is not None:
        return ts.tz_convert("UTC").isoformat()
    return ts.date().isoformat()


def scan_daily(
    repo_root: Path,
    *,
    requested_tickers: list[str] | None = None,
    source: str,
    pull_time: str | None = None,
    failed_symbols: list[str] | None = None,
    notes: list[str] | None = None,
    compression_level: int = 17,
) -> dict:
    root = Path(repo_root) / "data" / "daily"
    files = sorted(root.glob("ticker=*/part.parquet"))
    per_symbol: dict[str, dict] = {}
    frames_minmax: dict[str, tuple] = {}
    tickers_found: list[str] = []
    for path in files:
        ticker = path.parent.name.split("=", 1)[1]
        df = pd.read_parquet(path, columns=["date", "close", "volume"])
        if df.empty:
            continue
        dates = pd.to_datetime(df["date"])
        per_symbol[ticker] = {
            "rows": int(len(df)),
            "first": _iso(dates.min()),
            "last": _iso(dates.max()),
        }
        frames_minmax[ticker] = (dates.min(), dates.max())
        tickers_found.append(ticker)

    gaps: list[dict] = []
    reference = tickers_found  # placeholder to keep types clear
    if "SPY" in frames_minmax:
        spy = pd.read_parquet(root / "ticker=SPY" / "part.parquet", columns=["date"])
        trading_days = pd.DatetimeIndex(sorted(pd.to_datetime(spy["date"]).unique()))
        for ticker in tickers_found:
            if ticker in NON_NYSE_DAILY or ticker.endswith("=F"):
                continue  # 24/7 crypto, futures, FX and index calendars; SPY days do not apply
            first, last = frames_minmax[ticker]
            expected = trading_days[(trading_days >= first) & (trading_days <= last)]
            have = pd.read_parquet(root / f"ticker={ticker}" / "part.parquet", columns=["date"])
            have_days = set(pd.to_datetime(have["date"]))
            missing = [d for d in expected if d not in have_days]
            if missing:
                per_symbol[ticker]["missing_trading_days_vs_SPY"] = len(missing)
                gaps.append(
                    {
                        "ticker": ticker,
                        "missing_trading_days_vs_SPY": len(missing),
                        "examples": [_iso(d) for d in missing[:5]],
                    }
                )
        _ = reference
    total_rows = sum(v["rows"] for v in per_symbol.values())
    all_first = min((v["first"] for v in per_symbol.values()), default=None)
    all_last = max((v["last"] for v in per_symbol.values()), default=None)
    requested = list(requested_tickers) if requested_tickers else list(tickers_found)
    missing_from_universe = sorted(set(requested) - set(tickers_found))
    entry = {
        "path": "data/daily",
        "layout": "data/daily/ticker=XXX/part.parquet",
        "interval": "1d",
        "source": source,
        "pull_time": pull_time or now_utc(),
        "rows": int(total_rows),
        "date_range": [all_first, all_last],
        "symbols": sorted(tickers_found),
        "symbol_count": len(tickers_found),
        "requested_symbol_count": len(requested),
        "missing_requested_symbols": missing_from_universe,
        "failed_symbols": sorted(set(failed_symbols or [])),
        "partial": bool(failed_symbols or missing_from_universe),
        "columns": ["date", "open", "high", "low", "close", "adj_close", "volume", "ticker"],
        "compression": {"codec": "zstd", "level": compression_level},
        "gaps_noted": gaps,
        "gap_note": "Daily gaps are measured against SPY trading days between each ticker's first and last bar. "
        "Missing days are expected for new listings and tickers added to an index later.",
        "notes": notes or [],
    }
    return entry


def scan_intraday(
    repo_root: Path,
    *,
    interval: str,
    symbol: str,
    sources: list[dict],
    pull_time: str | None = None,
    failed: list[str] | None = None,
    notes: list[str] | None = None,
    compression_level: int = 17,
    expected_bars_per_day: int | None = None,
) -> dict:
    path = Path(repo_root) / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"
    entry = {
        "path": f"data/intraday/interval={interval}/symbol={symbol}/part.parquet",
        "layout": "data/intraday/interval=XX/symbol=XXX/part.parquet",
        "interval": interval,
        "symbol": symbol,
        "sources": sources,
        "pull_time": pull_time or now_utc(),
        "rows": 0,
        "date_range": [None, None],
        "symbols": [symbol],
        "columns": ["timestamp", "open", "high", "low", "close", "volume", "symbol"],
        "compression": {"codec": "zstd", "level": compression_level},
        "failed_sources": failed or [],
        "partial": bool(failed),
        "notes": notes or [],
    }
    if not path.exists():
        entry["gaps_noted"] = {"note": "dataset not built"}
        return entry
    df = pd.read_parquet(path, columns=["timestamp", "volume"])
    if df.empty:
        return entry
    ts = pd.to_datetime(df["timestamp"], utc=True)
    first, last = ts.min(), ts.max()
    step = pd.Timedelta(minutes=INTERVAL_MINUTES[interval])
    entry["rows"] = int(len(df))
    entry["date_range"] = [_iso(first), _iso(last)]
    entry["utc"] = True
    entry["volume_dtype"] = "float64" if str(df["volume"].dtype) == "float64" else "int64"
    if symbol in CRYPTO_SYMBOLS or symbol.endswith("-USD"):
        expected = int((last - first) / step) + 1
        missing = expected - int(len(df))
        entry["gaps_noted"] = {
            "method": "24/7 grid, one bar per interval",
            "expected_bars": expected,
            "missing_bars": int(missing),
            "note": "Crypto trades 24/7. Missing bars come from exchange downtime or upstream gaps; none are filled.",
        }
    elif symbol in NSE_INDEX_SYMBOLS:
        expected_per_day = (
            int(expected_bars_per_day)
            if expected_bars_per_day is not None
            else EXPECTED_NSE_BARS.get(interval, NSE_FULL_DAY_BARS)
        )
        local_dates = ts.dt.tz_convert("Asia/Kolkata").dt.date.astype(str)
        by_day = local_dates.value_counts().sort_index()
        expected_map = {
            str(day): (
                expected_per_day
                if interval != "1m"
                else nse_expected_bars_for_day(str(day), interval)
            )
            for day in by_day.index
        }
        short = {
            str(day): int(count)
            for day, count in by_day.items()
            if int(count) < expected_map[str(day)]
        }
        special = [
            {
                "date": day,
                "bars": int(by_day.get(day, 0)),
                "expected_bars": nse_expected_bars_for_day(day, interval),
            }
            for day in sorted(NSE_SPECIAL_SESSIONS)
            if int(by_day.get(day, 0)) > 0
        ]
        entry["gaps_noted"] = {
            "method": (
                f"NSE regular session (09:15-15:30 IST), {expected_per_day} bars per full day; "
                "known Muhurat/special sessions use their own local bar windows"
            ),
            "trading_days": int(len(by_day)),
            "regular_expected_bars_per_day": expected_per_day,
            "special_sessions": special,
            "special_session_days": len(special),
            "short_days": len(short),
            "short_day_examples": dict(list(short.items())[:8]),
            "missing_bars_vs_full_days": int(
                sum(expected_map[str(day)] - int(count) for day, count in by_day.items() if int(count) < expected_map[str(day)])
            ),
            "note": "Short days include exchange early closes, special sessions (Muhurat/Saturday) and upstream gaps. Index volume is 0. Bars are never filled or invented.",
        }
    elif is_futures_symbol(symbol) or symbol in FX_SYMBOLS:
        label = "futures" if is_futures_symbol(symbol) else "FX"
        entry["gaps_noted"] = {
            "method": f"{label} hours (not the NYSE regular session); calendar and session-grid checks not applied",
            "present_bars": int(len(df)),
            "note": (
                "Futures use CME hours and FX trades 24/5; weekends, holidays and maintenance breaks "
                "are not gaps. Bars are never filled or invented."
            ),
        }
    elif symbol in INDEX_SYMBOLS:
        entry["gaps_noted"] = {
            "method": "index hours (not the NYSE regular session); calendar and session-grid checks not applied",
            "present_bars": int(len(df)),
            "note": "Index series keep the source hours; breaks, weekends and holidays are not gaps. Bars are never filled or invented.",
        }
    else:
        expected_per_day = (
            int(expected_bars_per_day)
            if expected_bars_per_day is not None
            else EXPECTED_EQUITY_BARS[interval]
        )
        by_day = ts.dt.tz_convert("America/New_York").dt.date.value_counts().sort_index()
        short = {str(day): int(count) for day, count in by_day.items() if count < expected_per_day}
        entry["gaps_noted"] = {
            "method": f"US regular session, {expected_per_day} bars per full day",
            "trading_days": int(len(by_day)),
            "short_days": len(short),
            "short_day_examples": dict(list(short.items())[:8]),
            "missing_bars_vs_full_days": int(sum(expected_per_day - c for c in short.values())),
            "note": "Short days include exchange early closes and upstream gaps. Bars are never filled or invented.",
        }
    return entry


def constituents_entry(universe: dict) -> dict:
    return {
        "file": "data/universe.json",
        "retrieved_at": universe.get("retrieved_at"),
        "sources": universe.get("sources", []),
        "sp500_count": len(universe.get("sp500", [])),
        "nasdaq100_count": len(universe.get("nasdaq100", [])),
        "extra": universe.get("extra", []),
        "total_unique": len(universe.get("all_tickers", [])),
        "notes": universe.get("notes", ""),
    }
