"""Deep data-quality checks for daily and intraday datasets.

Pure functions used by scripts/deep_validate.py and the offline tests.
No network access. exchange_calendars is imported lazily so the module can be
imported even before the dependency is installed.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .symbols import is_futures_symbol

JUMP_THRESHOLD = 0.25
SPLIT_RATIO_CHANGE = 0.05
HLE_RUN_WARN = 5
OVERLAP_TOLERANCE = 0.01

FREQ = {
    "1m": pd.Timedelta(minutes=1),
    "5m": pd.Timedelta(minutes=5),
    "15m": pd.Timedelta(minutes=15),
    "1h": pd.Timedelta(hours=1),
    "4h": pd.Timedelta(hours=4),
    "1d": pd.Timedelta(days=1),
}

# Stored crypto daily series trade 24/7 (Yahoo crypto pairs, XRP stored from XRP-USD).
CRYPTO_TICKERS = {"BTC-USD", "ETH-USD", "DOGE-USD", "SOL-USD", "BNB-USD", "XRP", "PEOPLE"}
CRYPTO_SYMBOLS = {"BTC-USD", "ETH-USD", "DOGE-USD", "SOL-USD", "BNB-USD", "XRP", "PEOPLE", "BTCUSD", "ETHUSD"}
# Daily FX / index / volatility / futures series that do not follow the NYSE stock calendar.
NON_NYSE_DAILY = {"DXY", "EURUSD", "EURAUD", "VIX", "VIX3M", "NQ", "TNX", "FTSE", "NDX", "SPX", "DJI", "RUT"}
# Intraday futures series (CME hours, not the NYSE regular session).
FUTURES_SYMBOLS = {"NQ", "MNQ", "ES", "MES", "CL", "YM", "GC", "SI", "MGC", "SIL", "MYM", "M2K"}
# Intraday FX series (24/5, not the NYSE regular session).
FX_SYMBOLS = {"EURUSD", "EURAUD", "DXY"}
# Intraday index series (NSE 09:15-15:30 IST and CBOE VIX hours, not the NYSE regular session).
INDEX_SYMBOLS = {"NIFTY 50", "VIX", "VIX3M", "TNX"}
# Rows from before this date were reported by Yahoo as close-only (open = high = low = close).
CLOSE_ONLY_END = "2000-01-01"


def daily_market(ticker: str) -> str:
    """Market class for a daily ticker: crypto (24/7), other (FX/index) or equity (NYSE)."""
    if ticker in CRYPTO_TICKERS:
        return "crypto"
    if ticker in NON_NYSE_DAILY or ticker.endswith("=F"):
        return "other"
    return "equity"


def intraday_market(symbol: str) -> str:
    """Market class for an intraday symbol: crypto (24/7), futures, NSE index or equity (NYSE)."""
    if symbol in CRYPTO_SYMBOLS:
        return "crypto"
    if is_futures_symbol(symbol):
        return "futures"
    if symbol in FX_SYMBOLS:
        return "fx"
    if symbol in INDEX_SYMBOLS:
        return "index"
    return "equity"


def close_only_mask(df: pd.DataFrame) -> pd.Series:
    """True where open = high = low = close (Yahoo close-only bar)."""
    return (df["open"] == df["high"]) & (df["high"] == df["low"]) & (df["low"] == df["close"])


def close_only_report(df: pd.DataFrame) -> dict:
    """Count close-only rows, split before and from CLOSE_ONLY_END, with zero volume."""
    cols = ["open", "high", "low", "close"]
    if "date" not in df.columns or any(c not in df.columns for c in cols):
        return {
            "rows": 0,
            "rows_close_only": 0,
            "rows_close_only_before_2000": 0,
            "rows_close_only_before_2000_zero_volume": 0,
            "rows_before_2000": 0,
            "first_close_only_before_2000": None,
            "last_close_only_before_2000": None,
        }
    mask = close_only_mask(df)
    dates = pd.to_datetime(df["date"])
    pre = dates < pd.Timestamp(CLOSE_ONLY_END)
    pre_flat = mask & pre
    volume_zero = (df["volume"] == 0) if "volume" in df.columns else pd.Series(False, index=df.index)
    flat_dates = dates[pre_flat]
    return {
        "rows": int(len(df)),
        "rows_close_only": int(mask.sum()),
        "rows_close_only_before_2000": int(pre_flat.sum()),
        "rows_close_only_before_2000_zero_volume": int((pre_flat & volume_zero).sum()),
        "rows_before_2000": int(pre.sum()),
        "first_close_only_before_2000": str(flat_dates.min().date()) if len(flat_dates) else None,
        "last_close_only_before_2000": str(flat_dates.max().date()) if len(flat_dates) else None,
    }


def _calendar(calendar_name: str):
    import exchange_calendars as xc

    return xc.get_calendar(calendar_name)


def longest_run(mask) -> int:
    """Length of the longest run of True values."""
    best = cur = 0
    for value in np.asarray(mask, dtype=bool):
        cur = cur + 1 if value else 0
        if cur > best:
            best = cur
    return int(best)


def duplicate_report(df: pd.DataFrame, key: str, symbol_col: str | None = None) -> dict:
    dup_key = int(df[key].duplicated().sum())
    if symbol_col and symbol_col in df.columns:
        dup_pair = int(df.duplicated(subset=[symbol_col, key]).sum())
    else:
        dup_pair = dup_key
    return {"duplicate_timestamps": dup_key, "duplicate_symbol_timestamp": dup_pair}


def ohlc_report(df: pd.DataFrame) -> dict:
    """OHLC sanity counts. high/low must contain open and close; prices > 0."""
    o = df["open"].to_numpy(dtype=float)
    h = df["high"].to_numpy(dtype=float)
    l = df["low"].to_numpy(dtype=float)
    c = df["close"].to_numpy(dtype=float)
    v = df["volume"].to_numpy(dtype=float)
    hle = h == l
    prices = df[["open", "high", "low", "close"]]
    return {
        "rows": int(len(df)),
        "high_below_open_close": int((h < np.maximum(o, c)).sum()),
        "low_above_open_close": int((l > np.minimum(o, c)).sum()),
        "high_below_low": int((h < l).sum()),
        "nonpositive_prices": int((prices <= 0).any(axis=1).sum()),
        "negative_volume": int((v < 0).sum()),
        "zero_volume": int((v == 0).sum()),
        "high_equals_low": int(hle.sum()),
        "longest_high_equals_low_run": longest_run(hle),
    }


def timezone_report(df: pd.DataFrame, column: str) -> dict:
    """Timezone and ordering report. UTC-aware and monotonic is required."""
    s = df[column]
    if not pd.api.types.is_datetime64_any_dtype(s):
        try:
            s = pd.to_datetime(s)
        except Exception:  # noqa: BLE001
            return {"dtype": str(df[column].dtype), "tz_aware_utc": False, "tz": None, "naive_timestamps": int(len(df)), "null_timestamps": int(df[column].isna().sum()), "monotonic": False, "duplicates": int(df[column].duplicated().sum()), "null_step": 0}
    tz = getattr(s.dt, "tz", None)
    tz_name = str(tz) if tz is not None else None
    is_utc = tz is not None and tz_name in ("UTC", "utc")  # a UTC tz has zero offset in every row (no DST)
    diffs = s.diff().dropna()
    return {
        "dtype": str(s.dtype),
        "tz_aware_utc": bool(is_utc),
        "tz": tz_name,
        "naive_timestamps": int(len(s) if tz is None else 0),
        "null_timestamps": int(s.isna().sum()),
        "monotonic": bool(s.is_monotonic_increasing),
        "duplicates": int(s.duplicated().sum()),
        "null_step": int(diffs.isna().sum()),
        "dst_safe": bool(is_utc),
    }


def daily_jump_report(df: pd.DataFrame, threshold: float = JUMP_THRESHOLD) -> dict:
    """Close-to-close jumps above threshold, split out those explained by the adj factor.

    A split or large adjustment shows up as a change in adj_close/close while the
    adjusted return stays normal. Those are 'split_explained'. Everything else is
    an 'unexplained' jump (real events, bad prints, or data errors).
    """
    if len(df) < 2:
        return {"jumps_over_25pct": 0, "split_explained": 0, "unexplained": 0, "examples": []}
    d = df.sort_values("date")
    c = d["close"].to_numpy(dtype=float)
    a = d["adj_close"].to_numpy(dtype=float)
    ret = np.zeros(len(c))
    ret[1:] = c[1:] / c[:-1] - 1.0
    adj_ret = np.zeros(len(a))
    adj_ret[1:] = a[1:] / a[:-1] - 1.0
    ratio = a / c
    ratio_chg = np.zeros(len(c))
    ratio_chg[1:] = ratio[1:] / ratio[:-1] - 1.0
    big = np.abs(ret) > threshold
    split_mask = big & (np.abs(ratio_chg) > SPLIT_RATIO_CHANGE) & (np.abs(adj_ret) <= threshold)
    unexplained_mask = big & ~split_mask
    dates = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d").to_numpy()
    idx = np.where(unexplained_mask)[0]
    examples = [
        {"date": str(dates[i]), "close_return": round(float(ret[i]), 4), "adj_factor_change": round(float(ratio_chg[i]), 4)}
        for i in idx[np.argsort(-np.abs(ret[idx]))][:5]
    ]
    return {
        "jumps_over_25pct": int(big.sum()),
        "split_explained": int(split_mask.sum()),
        "unexplained": int(unexplained_mask.sum()),
        "examples": examples,
    }


def expected_intraday_grid(ts_utc: pd.DatetimeIndex, interval: str, market: str = "equity", calendar_name: str = "XNYS") -> dict:
    """Build the expected bar grid and compare with stored timestamps.

    Equities: NYSE regular session only (open inclusive, close exclusive) using
    exchange_calendars, so weekends, holidays and early closes are respected.
    Crypto: 24/7 grid from first to last bar.
    Bars are stamped with the bar start time (e.g. 5m SPY starts at 13:30Z).
    """
    step = FREQ[interval]
    ts = pd.DatetimeIndex(ts_utc)
    if market in ("futures", "index", "fx"):
        if market == "futures":
            note = "futures use CME hours, not the NYSE regular session; calendar and session-grid checks are not applied"
        elif market == "fx":
            note = "FX trades 24/5, not the NYSE regular session; calendar and session-grid checks are not applied"
        else:
            note = "NSE index uses 09:15-15:30 IST, not the NYSE calendar; calendar and session-grid checks are not applied"
        return {
            "market": market,
            "calendar_skipped": True,
            "calendar_note": note,
            "expected_bars": None,
            "present_bars": int(len(ts)),
            "bars_in_grid": None,
            "missing_bars": None,
            "off_grid_bars": 0,
            "outside_session_bars": 0,
            "holiday_bars": 0,
            "trading_days_expected": None,
            "trading_days_covered": None,
            "trading_days_missing": None,
            "gap_runs": None,
            "longest_gap_bars": None,
            "longest_gap_hours": None,
            "longest_gap_start": None,
            "first_ts": str(ts.min()),
            "last_ts": str(ts.max()),
        }
    if market == "crypto":
        first, last = ts.min(), ts.max()
        grid = pd.date_range(first, last, freq=step, tz="UTC")
        missing_ts = grid.difference(ts)
        off_grid = ts.difference(grid)
        gap_runs = int((missing_ts.to_series().diff() != step).sum()) if len(missing_ts) else 0
        miss_mask = grid.isin(missing_ts) if len(missing_ts) else np.zeros(len(grid), dtype=bool)
        longest_bars = longest_run(miss_mask)
        longest_start = _run_start(grid, miss_mask, longest_bars)
        longest_span = step * longest_bars
        return {
            "market": "crypto",
            "expected_bars": int(len(grid)),
            "present_bars": int(len(ts)),
            "bars_in_grid": int(len(ts) - len(off_grid)),
            "missing_bars": int(len(missing_ts)),
            "off_grid_bars": int(len(off_grid)),
            "outside_session_bars": 0,
            "holiday_bars": 0,
            "trading_days_expected": None,
            "trading_days_covered": None,
            "trading_days_missing": None,
            "gap_runs": gap_runs,
            "longest_gap_bars": int(longest_bars),
            "longest_gap_hours": round(longest_span.total_seconds() / 3600.0, 2),
            "longest_gap_start": str(longest_start) if longest_start is not None else None,
            "first_ts": str(first),
            "last_ts": str(last),
        }

    cal = _calendar(calendar_name)
    local_dates = pd.DatetimeIndex(ts.tz_convert("America/New_York").normalize().tz_localize(None))
    first_date, last_date = local_dates.min(), local_dates.max()
    start = max(first_date, cal.first_session)
    end = min(last_date, cal.last_session)
    sessions = cal.sessions_in_range(start, end)
    parts = []
    for session in sessions:
        open_ts = cal.session_open(session)
        close_ts = cal.session_close(session)
        parts.append(pd.date_range(open_ts, close_ts, freq=step, inclusive="left"))
    grid = parts[0].append(parts[1:]) if parts else pd.DatetimeIndex([], tz="UTC")

    session_list = list(sessions.strftime("%Y-%m-%d"))
    session_set = set(session_list)
    date_str = local_dates.strftime("%Y-%m-%d")
    in_cal_range = np.asarray((local_dates >= cal.first_session) & (local_dates <= cal.last_session))
    holiday_mask = np.array([d not in session_set for d in date_str]) & in_cal_range
    in_grid = np.asarray(ts.isin(grid))
    on_session = in_cal_range & ~holiday_mask
    local_minutes = ts.tz_convert("America/New_York").hour.to_numpy() * 60 + ts.tz_convert("America/New_York").minute.to_numpy()
    regular_hours = (local_minutes >= 570) & (local_minutes < 960)
    off_grid_mask = on_session & ~in_grid & regular_hours
    outside_mask = on_session & ~in_grid & ~regular_hours
    missing_ts = grid.difference(ts)
    gap_runs = 0
    longest_bars = 0
    if len(missing_ts):
        gap_runs = int((missing_ts.to_series().diff() != step).sum())
        longest_bars = longest_run(grid.isin(missing_ts))
    present_dates = set(date_str[in_grid | on_session | holiday_mask])
    covered = [s for s in session_list if s in present_dates]
    missing_sessions = [s for s in session_list if s not in present_dates]
    miss = grid.isin(missing_ts) if len(missing_ts) else np.zeros(len(grid), dtype=bool)
    longest_start = _run_start(grid, miss, longest_bars)
    span = step * longest_bars
    return {
        "market": "equity",
        "calendar": calendar_name,
        "expected_bars": int(len(grid)),
        "present_bars": int(len(ts)),
        "bars_in_grid": int(in_grid.sum()),
        "missing_bars": int(len(missing_ts)),
        "off_grid_bars": int(off_grid_mask.sum()),
        "outside_session_bars": int(outside_mask.sum()),
        "holiday_bars": int(holiday_mask.sum()),
        "trading_days_expected": int(len(sessions)),
        "trading_days_covered": int(len(covered)),
        "trading_days_missing": int(len(missing_sessions)),
        "missing_sessions_examples": missing_sessions[:5],
        "gap_runs": gap_runs,
        "longest_gap_bars": int(longest_bars),
        "longest_gap_hours": round(span.total_seconds() / 3600.0, 2),
        "longest_gap_start": str(longest_start) if longest_start is not None else None,
        "first_ts": str(ts.min()),
        "last_ts": str(ts.max()),
    }


def _run_start(grid: pd.DatetimeIndex, missing_mask: np.ndarray, longest: int):
    """First timestamp of the first run of `longest` missing grid bars."""
    if not longest:
        return None
    run = 0
    for i, flag in enumerate(missing_mask):
        run = run + 1 if flag else 0
        if run == longest:
            return grid[i - longest + 1]
    return None


def daily_coverage_report(dates: pd.Series, ticker: str, calendar_name: str = "XNYS") -> dict:
    """Trading sessions covered vs expected between first and last stored date."""
    parsed = pd.to_datetime(dates)
    d = pd.DatetimeIndex(parsed)
    if d.tz is not None:
        d = d.tz_convert("UTC").tz_localize(None)
    d = d.normalize()
    first, last = d.min(), d.max()
    base = {"first_date": str(first.date()), "last_date": str(last.date()), "rows": int(len(d)), "duplicate_dates": int(d.duplicated().sum()), "monotonic": bool(d.is_monotonic_increasing)}
    market = daily_market(ticker)
    if market == "other":
        return {
            **base,
            "market": "other",
            "calendar_skipped": True,
            "calendar_note": "FX/index/volatility series; the NYSE stock-session calendar is not applied",
            "expected_sessions": None,
            "sessions_covered": None,
            "missing_sessions": 0,
            "coverage_pct": None,
            "gap_runs": 0,
            "longest_gap_sessions": 0,
            "non_session_dates": 0,
            "calendar_limited": False,
        }
    if market == "crypto":
        days = pd.date_range(first, last, freq="D")
        present = set(d)
        missing = [day for day in days if day not in present]
        miss_mask = pd.Series(False, index=days)
        miss_mask.loc[missing] = True
        return {
            **base,
            "market": "crypto",
            "expected_sessions": int(len(days)),
            "sessions_covered": int(len(days) - len(missing)),
            "missing_sessions": int(len(missing)),
            "coverage_pct": round(100.0 * (len(days) - len(missing)) / len(days), 2) if len(days) else 0.0,
            "gap_runs": int((miss_mask.astype(int).diff().fillna(0) == 1).sum()),
            "longest_gap_sessions": longest_run(miss_mask.to_numpy()),
            "non_session_dates": 0,
            "calendar_limited": False,
        }
    cal = _calendar(calendar_name)
    lo = max(first, cal.first_session)
    hi = min(last, cal.last_session)
    sessions = cal.sessions_in_range(lo, hi)
    present = set(d)
    flags = np.array([s not in present for s in sessions])
    covered = int(len(sessions) - int(flags.sum()))
    miss = pd.Series(flags)
    gap_runs = int((miss.astype(int).diff().fillna(0) == 1).sum()) if len(miss) else 0
    nonzero = np.where(~np.isin(d, sessions))[0]
    nonsession = int(sum(1 for x in d[nonzero] if x >= cal.first_session and x <= cal.last_session))
    return {
        **base,
        "market": "equity",
        "calendar": calendar_name,
        "expected_sessions": int(len(sessions)),
        "sessions_covered": covered,
        "missing_sessions": int(flags.sum()),
        "coverage_pct": round(100.0 * covered / len(sessions), 2) if len(sessions) else 0.0,
        "gap_runs": gap_runs,
        "longest_gap_sessions": longest_run(flags),
        "non_session_dates": nonsession,
        "calendar_limited": bool(first < cal.first_session),
        "calendar_first_session": str(cal.first_session.date()),
    }


def overlap_report(daily_df: pd.DataFrame, intraday_df: pd.DataFrame, market: str = "equity", tolerance: float = OVERLAP_TOLERANCE) -> dict:
    """Compare daily close with the last intraday close of the same day."""
    d = daily_df.copy()
    d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")
    daily_close = d.set_index("date")["close"].astype(float)
    ts = pd.to_datetime(intraday_df["timestamp"], utc=True)
    if market == "crypto":
        day = ts.dt.strftime("%Y-%m-%d")
    else:
        day = ts.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d")
    last = intraday_df.assign(_day=day.to_numpy()).groupby("_day")["close"].last().astype(float)
    common = [k for k in last.index if k in daily_close.index]
    if not common:
        return {"common_days": 0, "days_disagree_over_1pct": 0, "median_abs_rel_diff": None, "max_abs_rel_diff": None, "examples": []}
    rel = (last.loc[common] / daily_close.loc[common] - 1.0).abs()
    bad = rel[rel > tolerance].sort_values(ascending=False)
    return {
        "common_days": int(len(common)),
        "days_disagree_over_1pct": int(len(bad)),
        "median_abs_rel_diff": round(float(rel.median()), 6),
        "max_abs_rel_diff": round(float(rel.max()), 6),
        "mean_signed_rel_diff": round(float((last.loc[common] / daily_close.loc[common] - 1.0).mean()), 6),
        "examples": [{"date": k, "rel_diff": round(float(v), 4), "daily_close": round(float(daily_close[k]), 4), "last_intraday_close": round(float(last[k]), 4)} for k, v in bad.head(3).items()],
    }


def status(ok: bool, warn: bool = False) -> str:
    if ok:
        return "PASS"
    return "WARN" if warn else "FAIL"
