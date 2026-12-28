"""Integrity checks for daily and intraday frames."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .storage import DAILY_COLUMNS, INTRADAY_COLUMNS


def validate_daily(df: pd.DataFrame, label: str = "") -> list[str]:
    """Return a list of problems for a daily frame. Empty list means valid."""
    problems: list[str] = []
    prefix = f"{label}: " if label else ""
    if df is None or df.empty:
        return [f"{prefix}empty frame"]
    missing = [c for c in DAILY_COLUMNS if c not in df.columns]
    if missing:
        return [f"{prefix}missing columns {missing}"]
    dates = pd.to_datetime(df["date"], errors="coerce")
    if dates.isna().any():
        problems.append(f"{prefix}invalid dates")
    if dates.duplicated().any():
        problems.append(f"{prefix}{int(dates.duplicated().sum())} duplicate dates")
    if not dates.is_monotonic_increasing:
        problems.append(f"{prefix}dates are not monotonic increasing")
    problems.extend(_ohlcv_problems(df, prefix))
    if df[["open", "high", "low", "close", "adj_close", "volume"]].isna().any().any():
        problems.append(f"{prefix}null values in OHLCV")
    if df["ticker"].nunique(dropna=False) != 1:
        problems.append(f"{prefix}ticker column must hold exactly one ticker")
    if df["ticker"].isna().any():
        problems.append(f"{prefix}null ticker")
    return problems


def validate_intraday(df: pd.DataFrame, label: str = "") -> list[str]:
    """Return a list of problems for an intraday frame. Empty list means valid."""
    problems: list[str] = []
    prefix = f"{label}: " if label else ""
    if df is None or df.empty:
        return [f"{prefix}empty frame"]
    missing = [c for c in INTRADAY_COLUMNS if c not in df.columns]
    if missing:
        return [f"{prefix}missing columns {missing}"]
    ts = pd.to_datetime(df["timestamp"], errors="coerce", utc=False)
    if getattr(ts.dt, "tz", None) is None:
        problems.append(f"{prefix}timestamps are not timezone-aware")
    else:
        try:
            ts = ts.dt.tz_convert("UTC")
        except Exception:  # noqa: BLE001
            problems.append(f"{prefix}timestamps cannot be converted to UTC")
    if ts.isna().any():
        problems.append(f"{prefix}invalid timestamps")
    if ts.duplicated().any():
        problems.append(f"{prefix}{int(ts.duplicated().sum())} duplicate timestamps")
    if not ts.is_monotonic_increasing:
        problems.append(f"{prefix}timestamps are not monotonic increasing")
    problems.extend(_ohlcv_problems(df, prefix))
    if df[["open", "high", "low", "close", "volume"]].isna().any().any():
        problems.append(f"{prefix}null values in OHLCV")
    if df["symbol"].nunique(dropna=False) != 1:
        problems.append(f"{prefix}symbol column must hold exactly one symbol")
    if df["symbol"].isna().any():
        problems.append(f"{prefix}null symbol")
    return problems


def _ohlcv_problems(df: pd.DataFrame, prefix: str) -> list[str]:
    problems: list[str] = []
    cols = ["open", "high", "low", "close", "volume"]
    values = df[cols].apply(pd.to_numeric, errors="coerce")
    if values.isna().any().any():
        problems.append(f"{prefix}non-numeric values in OHLCV")
        return problems
    arr = values.to_numpy(dtype="float64")
    if not np.isfinite(arr).all():
        problems.append(f"{prefix}non-finite values in OHLCV")
        return problems
    o, h, l, c, v = (values[k] for k in cols)
    bad_hl = int((h < l).sum())
    if bad_hl:
        problems.append(f"{prefix}{bad_hl} rows with high < low")
    bad_high = int((h < o).sum() + (h < c).sum())
    if bad_high:
        problems.append(f"{prefix}{bad_high} rows with high below open or close")
    bad_low = int((l > o).sum() + (l > c).sum())
    if bad_low:
        problems.append(f"{prefix}{bad_low} rows with low above open or close")
    if (v < 0).any():
        problems.append(f"{prefix}negative volume")
    if (values[["open", "high", "low", "close"]] <= 0).any().any():
        problems.append(f"{prefix}non-positive prices")
    return problems
