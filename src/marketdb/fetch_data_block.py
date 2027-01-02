"""Fetch the price series named by the 40 data-blocked claims (2026-12-31).

The claim-pool pass left out 40 testable claims because the asset/timeframe they
name had no stored series. This module fetches every missing series that a free
public source can supply, inside the existing caps, and stores it in the normal
``data/`` layout with the normal manifest metadata.

Sources (free, no login, no key, no paid data):
- Crypto (BTC-USD 15m and 1h, ETH-USD 5m and 15m): Binance public klines via
  data-api.binance.vision, full history from the first kline, snapshot end
  fixed at ``CRYPTO_END_UTC`` so the build is repeatable.
- NQ daily, NQ 5m, NQ 1h, CL 1m, EURUSD 15m/1h/4h, GLD 1m, IWM 1m, TSLA 1m,
  NVDA 1m: Yahoo Finance via yfinance. The in-progress local day (2026-12-31)
  is dropped so no partial day is stored.
- GLD 15m and IWM 5m: Yahoo 15m/5m recent bars merged in front of older bars
  derived from Hugging Face ``syncster-data/historical-market-data`` 1m files
  (license "other": derived bars only, raw 1m bars are not copied). The raw 1m
  rows stay in memory and are never written.

Cap: the only existing cap is ``TOTAL_CAP_NEW_SYMBOLS = 40`` in
``fetch_equity_1h.py`` for NEW 1-HOUR EQUITY/ETF symbols (8 pass-1 + 32 pass-2
= 40 used, 0 left). None of the series here is a new 1-hour equity/ETF symbol,
so this pass does not use or change that cap. No bars are filled or invented.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable

import exchange_calendars as xc
import pandas as pd
import requests

from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .retry import with_retries
from .sources.binance import INTERVAL_MS, fetch_binance_klines
from .sources.yahoo import fetch_daily_yahoo, fetch_intraday_yahoo
from .storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    INTRADAY_COLUMNS,
    normalize_daily,
    write_parquet,
)
from .summarize import scan_daily, scan_intraday
from .symbols import is_futures_symbol
from .validate import validate_daily, validate_intraday

PASS_NAME = "data_block_2026_12_31"
FETCH_DATE = "2026-12-31"
CRYPTO_END_UTC = "2026-12-31T00:00:00Z"
NY_TZ = "America/New_York"
CALENDAR_NAME = "XNYS"
SCRIPT = "scripts/data/build_data_block_series.py"

YAHOO_LICENSE = "Yahoo Finance public data (unofficial, free, no key)"
BINANCE_LICENSE = "Binance public market data (free, no key)"
SYNCSTER_1M_URL = (
    "https://huggingface.co/datasets/syncster-data/historical-market-data/"
    "resolve/main/data/stocks/1m/{first}/{symbol}.parquet"
)
SYNCSTER_LICENSE = (
    "other (HF syncster-data/historical-market-data); derived bars only, "
    "raw 1m bars not copied"
)

# Dataset keys built by this pass. Every one comes from a series named by at
# least one of the 40 data-blocked claims (GOLD maps to the stored GLD proxy).
BUILD_KEYS = (
    "NQ_daily",
    "BTC-USD_15m",
    "BTC-USD_1h",
    "ETH-USD_5m",
    "ETH-USD_15m",
    "NQ_5m",
    "NQ_1h",
    "GLD_15m",
    "GLD_1m",
    "IWM_5m",
    "IWM_1m",
    "TSLA_1m",
    "NVDA_1m",
    "CL_1m",
    "EURUSD_15m",
    "EURUSD_1h",
    "EURUSD_4h",
)


class DataBlockError(RuntimeError):
    """Raised when a data-block series fetch or build cannot continue."""


def _iso(ts: Any) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").isoformat()


def _daily_path(root: Path, symbol: str) -> Path:
    return root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"


def _intraday_path(root: Path, interval: str, symbol: str) -> Path:
    return root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _save_manifest_pretty(root: Path, manifest: dict) -> None:
    path = root / "data" / "manifest.json"
    manifest["generated_at"] = now_utc()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".manifest-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def intraday_market_class(symbol: str) -> str:
    """Market class used for volume dtype and session checks in this pass."""
    if symbol in ("BTC-USD", "ETH-USD", "PEOPLE"):
        return "crypto"
    if is_futures_symbol(symbol):
        return "futures"
    if symbol in ("EURUSD", "EURAUD"):
        return "fx"
    return "equity"


def _finalize_intraday(df: pd.DataFrame, symbol: str, integer_volume: bool) -> pd.DataFrame:
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).dt.as_unit("ms")
    for col in ("open", "high", "low", "close"):
        out[col] = pd.to_numeric(out[col], errors="raise").astype("float64")
    vol = pd.to_numeric(out["volume"], errors="coerce").fillna(0)
    out["volume"] = vol.round().astype("int64") if integer_volume else vol.astype("float64")
    out["symbol"] = str(symbol)
    out = out.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    return out[INTRADAY_COLUMNS].reset_index(drop=True)


def _calendar() -> xc.ExchangeCalendar:
    return xc.get_calendar(CALENDAR_NAME)


def drop_fetch_day(frame: pd.DataFrame, tz: str = NY_TZ, day: str = FETCH_DATE) -> pd.DataFrame:
    """Drop rows whose local calendar day is the in-progress fetch day."""
    if frame.empty:
        return frame
    local_day = frame["timestamp"].dt.tz_convert(tz).dt.date.astype(str)
    return frame.loc[local_day != day].reset_index(drop=True)


def clip_start(frame: pd.DataFrame, start_utc: str | None) -> pd.DataFrame:
    """Keep bars at or after a fixed UTC start so rolling Yahoo windows are repeatable."""
    if frame.empty or not start_utc:
        return frame
    start = pd.Timestamp(start_utc)
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    return frame.loc[frame["timestamp"] >= start].reset_index(drop=True)


def filter_nyse_sessions(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep only bars inside XNYS regular sessions (09:30-16:00 New York)."""
    if frame.empty:
        return frame
    local = frame["timestamp"].dt.tz_convert(NY_TZ)
    minutes = local.dt.hour * 60 + local.dt.minute
    days = local.dt.date
    cal = _calendar()
    valid = {d for d in days.unique() if cal.is_session(pd.Timestamp(d))}
    mask = days.isin(valid) & (minutes >= 9 * 60 + 30) & (minutes < 16 * 60)
    return frame.loc[mask].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------


def fetch_crypto_series(
    binance_symbol: str,
    interval: str,
    symbol: str,
    *,
    end_utc: str = CRYPTO_END_UTC,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, list[dict[str, Any]], list[str]]:
    """Fetch full Binance klines history up to a fixed closed-bar cutoff."""
    step = pd.Timedelta(milliseconds=INTERVAL_MS[interval])
    end_ts = pd.Timestamp(end_utc)
    if end_ts.tzinfo is None:
        end_ts = end_ts.tz_localize("UTC")
    end_ms = int(end_ts.timestamp() * 1000)
    frame = fetch_binance_klines(
        binance_symbol,
        interval,
        end_ms=end_ms,
        symbol_label=symbol,
        log=log,
    )
    if frame is None or frame.empty:
        raise DataBlockError(f"Binance returned no {interval} rows for {binance_symbol}")
    frame = _finalize_intraday(frame, symbol, integer_volume=False)
    # Keep only bars fully closed at the cutoff.
    frame = frame.loc[frame["timestamp"] + step <= end_ts].reset_index(drop=True)
    if frame.empty:
        raise DataBlockError(f"Binance {binance_symbol} {interval}: no closed bars before {end_utc}")
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    sources = [
        {
            "name": f"Binance public klines ({binance_symbol} interval={interval}) via data-api.binance.vision",
            "url": "https://data-api.binance.vision/api/v3/klines",
            "license": BINANCE_LICENSE,
            "symbol": binance_symbol,
            "interval": interval,
            "rows": int(len(frame)),
            "range": [first, last],
        }
    ]
    notes = [
        f"Full Binance {binance_symbol} {interval} history from the first kline; 24/7 bars; "
        f"snapshot cut at {end_utc} and the bar at the boundary is included only when closed; "
        "missing bars are exchange/upstream gaps and none are filled."
    ]
    return frame, sources, notes


def fetch_yahoo_recent(
    ticker: str,
    interval: str,
    period: str,
    symbol: str,
    *,
    log: Callable[[str], None] = print,
) -> pd.DataFrame:
    """Fetch recent Yahoo intraday bars (integer volume) in the project schema."""
    raw = fetch_intraday_yahoo(
        ticker,
        interval,
        period=period,
        integer_volume=True,
        log=log,
    )
    if raw is None or raw.empty:
        raise DataBlockError(f"Yahoo returned no {interval} rows for {ticker}")
    return _finalize_intraday(raw, symbol, integer_volume=True)


def fetch_syncster_1m(symbol: str, *, log: Callable[[str], None] = print) -> pd.DataFrame:
    """Download one HF syncster 1m parquet in memory (never written to disk)."""
    url = SYNCSTER_1M_URL.format(first=symbol[0], symbol=symbol)
    headers = {"User-Agent": "youtube-trading-credibility-data-block/1.0"}

    def job() -> bytes:
        response = requests.get(url, headers=headers, timeout=240)
        response.raise_for_status()
        return response.content

    content = with_retries(job, attempts=3, what=f"syncster 1m {symbol}", log=log)
    try:
        return pd.read_parquet(io.BytesIO(content))
    except Exception as exc:  # noqa: BLE001
        raise DataBlockError(f"syncster 1m parquet read failed for {symbol}: {exc!r}") from exc


def derive_nyse_bars_from_1m(raw: pd.DataFrame, symbol: str, minutes: int) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Resample HF syncster 1m rows to NYSE regular-session bars of ``minutes``."""
    required = {"ts", "open", "high", "low", "close", "volume"}
    missing = sorted(required - set(raw.columns))
    if missing:
        raise DataBlockError(f"syncster 1m {symbol}: missing columns {missing}")
    out = raw[["ts", "open", "high", "low", "close", "volume"]].copy()
    out["ts"] = pd.to_datetime(out["ts"], utc=True, errors="coerce")
    for col in ("open", "high", "low", "close", "volume"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out = out.dropna(subset=["ts", "open", "high", "low", "close", "volume"])
    out = out.sort_values("ts").drop_duplicates("ts", keep="last")
    raw_rows = int(len(out))
    local = out["ts"].dt.tz_convert(NY_TZ)
    session = (local.dt.time >= pd.Timestamp("09:30").time()) & (
        local.dt.time < pd.Timestamp("16:00").time()
    )
    out = out.loc[session].copy()
    local = local.loc[session]
    if out.empty:
        raise DataBlockError(f"syncster 1m {symbol}: no NYSE regular-session rows")
    bucket_local = local.dt.floor(f"{minutes}min")
    out["bucket"] = bucket_local.dt.tz_convert("UTC")
    local_day = bucket_local.dt.normalize().dt.tz_localize(None)
    cal = _calendar()
    first_day = max(local_day.min().date(), cal.first_session.date())
    last_day = min(local_day.max().date(), cal.last_session.date())
    if first_day > last_day:
        raise DataBlockError(f"syncster 1m {symbol}: no rows inside the XNYS calendar range")
    sessions = pd.DatetimeIndex(cal.sessions_in_range(pd.Timestamp(first_day), pd.Timestamp(last_day)))
    out = out.loc[local_day.isin(sessions)]
    if out.empty:
        raise DataBlockError(f"syncster 1m {symbol}: no rows on XNYS sessions")
    grouped = (
        out.groupby("bucket", sort=True)
        .agg(
            open=("open", "first"),
            high=("high", "max"),
            low=("low", "min"),
            close=("close", "last"),
            volume=("volume", "sum"),
            count=("open", "size"),
        )
        .reset_index()
    )
    bounds: dict[pd.Timestamp, tuple[pd.Timestamp, pd.Timestamp]] = {}
    for session_day in sessions:
        day = pd.Timestamp(session_day.date())
        bounds[day] = (cal.session_open(session_day), cal.session_close(session_day))
    keep: list[bool] = []
    partial = 0
    for bucket, count in zip(grouped["bucket"], grouped["count"]):
        day = pd.Timestamp(bucket.tz_convert(NY_TZ).date())
        pair = bounds.get(day)
        ok = pair is not None and pair[0] <= bucket < pair[1]
        if ok and int(count) < int(minutes):
            partial += 1
        keep.append(ok)
    grouped = grouped.loc[keep].copy()
    if grouped.empty:
        raise DataBlockError(f"syncster 1m {symbol}: no buckets inside session bounds")
    grouped["timestamp"] = pd.to_datetime(grouped["bucket"], utc=True).dt.as_unit("ms")
    frame = _finalize_intraday(
        grouped[["timestamp", "open", "high", "low", "close", "volume"]], symbol, integer_volume=True
    )
    stats = {
        "raw_rows_in_memory": raw_rows,
        "source_sessions": int(len(sessions)),
        "partial_buckets": int(partial),
        "bucket_minutes": int(minutes),
    }
    return frame, stats


def build_equity_derived_intraday(
    symbol: str,
    interval: str,
    yahoo_ticker: str,
    yahoo_period: str,
    minutes: int,
    *,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, list[dict[str, Any]], list[str], dict[str, Any]]:
    """Derive older bars from syncster 1m and prepend them to recent Yahoo bars."""
    raw = fetch_syncster_1m(symbol, log=log)
    older, sync_stats = derive_nyse_bars_from_1m(raw, symbol, minutes)
    recent = fetch_yahoo_recent(yahoo_ticker, interval, yahoo_period, symbol, log=log)
    recent = filter_nyse_sessions(drop_fetch_day(recent))
    if recent.empty:
        raise DataBlockError(f"Yahoo {yahoo_ticker} {interval}: no recent NYSE bars after trimming")
    overlap = int(
        (older["timestamp"].isin(recent["timestamp"])).sum()
    )
    older_cut = older.loc[older["timestamp"] < recent["timestamp"].min()].reset_index(drop=True)
    merged = pd.concat([older_cut, recent], ignore_index=True)
    merged = _finalize_intraday(merged, symbol, integer_volume=True)
    first, last = _iso(merged["timestamp"].iloc[0]), _iso(merged["timestamp"].iloc[-1])
    sources = [
        {
            "name": f"Yahoo Finance via yfinance ({yahoo_ticker}, interval={interval}, period={yahoo_period})",
            "url": f"https://finance.yahoo.com/quote/{yahoo_ticker}",
            "license": YAHOO_LICENSE,
            "rows": int(len(recent)),
            "range": [_iso(recent["timestamp"].iloc[0]), _iso(recent["timestamp"].iloc[-1])],
        },
        {
            "name": (
                f"HF syncster-data/historical-market-data {symbol} 1m resampled to {interval} "
                "NYSE regular-session bars (older bars; derived only)"
            ),
            "url": SYNCSTER_1M_URL.format(first=symbol[0], symbol=symbol),
            "license": SYNCSTER_LICENSE,
            "rows": int(len(older_cut)),
            "range": (
                [_iso(older_cut["timestamp"].iloc[0]), _iso(older_cut["timestamp"].iloc[-1])]
                if len(older_cut)
                else None
            ),
        },
    ]
    notes = [
        f"Recent window: Yahoo {yahoo_ticker} {interval} ({yahoo_period}); older window: "
        f"syncster 1m resampled to {interval} NYSE regular-session bars from 2016-01-04. "
        f"Yahoo bars are preferred on the overlap ({overlap} timestamps); the raw syncster 1m "
        "file stays in memory and is not stored (license: derived bars only). The in-progress "
        f"local day {FETCH_DATE} is dropped; no bars are filled.",
    ]
    stats = {**sync_stats, "overlap_bars_prefer_yahoo": overlap, "older_bars_used": int(len(older_cut))}
    return merged, sources, notes, stats


def build_yahoo_simple_intraday(
    ticker: str,
    interval: str,
    period: str,
    symbol: str,
    *,
    tz: str = NY_TZ,
    nyse_filter: bool = False,
    start_utc: str | None = None,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, list[dict[str, Any]], list[str]]:
    """Fetch recent Yahoo intraday bars, trim the in-progress day and validate later."""
    frame = fetch_yahoo_recent(ticker, interval, period, symbol, log=log)
    frame = drop_fetch_day(frame, tz=tz)
    frame = clip_start(frame, start_utc)
    if nyse_filter:
        frame = filter_nyse_sessions(frame)
    if frame.empty:
        raise DataBlockError(f"Yahoo {ticker} {interval}: no bars after trimming {FETCH_DATE}")
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    sources = [
        {
            "name": f"Yahoo Finance via yfinance ({ticker}, interval={interval}, period={period})",
            "url": f"https://finance.yahoo.com/quote/{ticker}",
            "license": YAHOO_LICENSE,
            "rows": int(len(frame)),
            "range": [first, last],
        }
    ]
    clip_note = f" Bars before {start_utc} are dropped to keep the rolling {period} window repeatable." if start_utc else ""
    notes = [
        f"Yahoo intraday history is limited to the requested period ({period}); the in-progress "
        f"local day {FETCH_DATE} is dropped; no bars are filled or invented.{clip_note}"
    ]
    return frame, sources, notes


def build_nq_daily(
    root: Path,
    *,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Fetch NQ=F daily full history and store it under daily ticker NQ."""
    frames, failed, fetch_notes = fetch_daily_yahoo(["NQ=F"], period="max", log=log)
    if failed or "NQ=F" not in frames:
        raise DataBlockError(f"Yahoo daily NQ=F fetch failed: {failed or fetch_notes}")
    frame = normalize_daily(frames["NQ=F"].copy(), "NQ")
    dates = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
    frame = frame.loc[dates != FETCH_DATE].reset_index(drop=True)
    if frame.empty:
        raise DataBlockError("Yahoo daily NQ=F: no rows after dropping the in-progress day")
    repaired = int(frame.attrs.get("repaired_ohlc_rows", 0))
    problems = list(validate_daily(frame, "NQ"))
    if list(frame.columns) != DAILY_COLUMNS:
        problems.append(f"NQ: columns/order {list(frame.columns)} differ from daily schema {DAILY_COLUMNS}")
    if not pd.api.types.is_datetime64_any_dtype(frame["date"]):
        problems.append(f"NQ: date dtype {frame['date'].dtype} is not a datetime dtype (written as date32)")
    if problems:
        raise DataBlockError(f"NQ daily validation failed: {problems}")
    first, last = str(frame["date"].iloc[0].date()), str(frame["date"].iloc[-1].date())
    path = _daily_path(root, "NQ")
    write_parquet(frame, path, FULL_COMPRESSION_LEVEL, columns=DAILY_COLUMNS)

    source_desc = "Yahoo Finance via yfinance (NQ=F, interval=1d, period=max)"
    note = (
        "NQ daily futures (Yahoo NQ=F, split-adjusted OHLC, Yahoo Adj Close) for the NQ daily "
        f"claims; {len(frame)} rows, {first}..{last}; the in-progress {FETCH_DATE} row is dropped; "
        "no rows are filled."
    )
    manifest = load_manifest(root)
    existing = dict((manifest.get("datasets") or {}).get("daily_us_stocks") or {})
    notes = list(existing.get("notes") or [])
    if note not in notes:
        notes.append(note)
    daily_entry = scan_daily(
        root,
        source=existing.get("source") or source_desc,
        pull_time=existing.get("pull_time") or now_utc(),
        failed_symbols=existing.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    existing_symbols = existing.get("symbols") or []
    requested = int(existing.get("requested_symbol_count") or len(existing_symbols) or daily_entry["symbol_count"])
    if "NQ" not in existing_symbols:
        requested += 1
    elif requested < daily_entry["symbol_count"]:
        requested = int(daily_entry["symbol_count"])
    daily_entry["requested_symbol_count"] = requested
    missing_requested = list(existing.get("missing_requested_symbols") or [])
    daily_entry["missing_requested_symbols"] = missing_requested
    daily_entry["partial"] = bool(daily_entry.get("failed_symbols") or missing_requested)
    for key in ("close_only_rule", "close_only", "exclusions", "venue_notes", "accepted_limit"):
        if key in existing:
            daily_entry[key] = existing[key]
    update_dataset(root, "daily_us_stocks", daily_entry)
    manifest = load_manifest(root)
    venues = dict(manifest.get("venues") or {})
    venues["daily.NQ"] = (
        "Yahoo Finance via yfinance (NQ=F futures daily; split-adjusted OHLC, Adj Close split and dividend adjusted)"
    )
    manifest["venues"] = venues
    save_manifest(manifest, root)
    info = {
        "path": str(path.relative_to(root)),
        "symbol": "NQ",
        "interval": "1d",
        "rows": int(len(frame)),
        "first": first,
        "last": last,
        "size_bytes": int(path.stat().st_size),
        "sha256": _sha256(path),
        "sources": [
            {
                "name": source_desc,
                "url": "https://finance.yahoo.com/quote/NQ%3DF",
                "license": YAHOO_LICENSE,
                "rows": int(len(frame)),
                "range": [first, last],
            }
        ],
        "notes": [note],
        "repaired_ohlc_rows": repaired,
        "validation": {
            "problems": [],
            "rows": int(len(frame)),
            "duplicate_dates": 0,
            "columns": list(DAILY_COLUMNS),
            "dtype": "date32 on disk",
        },
    }
    return frame, info


# ---------------------------------------------------------------------------
# Validation and writing
# ---------------------------------------------------------------------------


def validate_built_intraday(frame: pd.DataFrame, symbol: str, interval: str) -> dict[str, Any]:
    """Validate a built intraday frame; raise DataBlockError on any problem."""
    market = intraday_market_class(symbol)
    integer_volume = market != "crypto"
    label = f"{interval} {symbol}"
    problems = list(validate_intraday(frame, label))
    if list(frame.columns) != INTRADAY_COLUMNS:
        problems.append(f"{label}: columns/order {list(frame.columns)} differ from {INTRADAY_COLUMNS}")
    ts = frame["timestamp"]
    if str(ts.dtype) != "datetime64[ms, UTC]":
        problems.append(f"{label}: timestamp dtype {ts.dtype} is not datetime64[ms, UTC]")
    expected_vol = "int64" if integer_volume else "float64"
    if str(frame["volume"].dtype) != expected_vol:
        problems.append(f"{label}: volume dtype {frame['volume'].dtype} is not {expected_vol}")
    for col in ("open", "high", "low", "close"):
        if str(frame[col].dtype) != "float64":
            problems.append(f"{label}: {col} dtype {frame[col].dtype} is not float64")
    dup = int(ts.duplicated().sum())
    if dup:
        problems.append(f"{label}: {dup} duplicate timestamps")
    step_ms = INTERVAL_MS[interval]
    epoch_ms = ts.astype("int64")
    if interval == "1h":
        bad_grid = int((epoch_ms % (step_ms // 2) != 0).sum())
    else:
        bad_grid = int((epoch_ms % step_ms != 0).sum())
    if bad_grid:
        problems.append(f"{label}: {bad_grid} off-grid timestamps")
    if market == "equity":
        local = ts.dt.tz_convert(NY_TZ)
        minutes = local.dt.hour * 60 + local.dt.minute
        outside = int(((minutes < 9 * 60 + 30) | (minutes >= 16 * 60)).sum())
        if outside:
            problems.append(f"{label}: {outside} bars outside the 09:30-16:00 NYSE session")
    zero_vol = int((frame["volume"] == 0).sum())
    if problems:
        raise DataBlockError(f"{label} validation failed: {problems}")
    return {
        "problems": [],
        "rows": int(len(frame)),
        "duplicate_timestamps": 0,
        "off_grid_timestamps": 0,
        "zero_volume_bars": zero_vol,
        "market": market,
        "volume_dtype": expected_vol,
        "timestamp_dtype": "datetime64[ms, UTC]",
    }


def _write_intraday(
    root: Path,
    interval: str,
    symbol: str,
    frame: pd.DataFrame,
    sources: list[dict[str, Any]],
    notes: list[str],
    *,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    validation = validate_built_intraday(frame, symbol, interval)
    path = _intraday_path(root, interval, symbol)
    write_parquet(frame, path, FULL_COMPRESSION_LEVEL, columns=INTRADAY_COLUMNS)
    pull_time = now_utc()
    entry = scan_intraday(
        root,
        interval=interval,
        symbol=symbol,
        sources=sources,
        pull_time=pull_time,
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    entry["validation"] = validation
    entry["sha256"] = _sha256(path)
    entry["size_bytes"] = int(path.stat().st_size)
    update_dataset(root, f"intraday_{interval}_{symbol}", entry)
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    market = validation["market"]
    venue = (
        "Binance public klines (free, no key)" if market == "crypto" else "Yahoo Finance via yfinance (free, no key)"
    )
    if any("syncster" in s.get("name", "") for s in sources):
        venue = f"{venue} + HF syncster 1m derived {interval} bars"
    manifest = load_manifest(root)
    venues = dict(manifest.get("venues") or {})
    venues[f"intraday.{interval}.{symbol}"] = venue
    manifest["venues"] = venues
    save_manifest(manifest, root)
    info = {
        "path": str(path.relative_to(root)),
        "symbol": symbol,
        "interval": interval,
        "rows": int(len(frame)),
        "first": first,
        "last": last,
        "size_bytes": int(path.stat().st_size),
        "sha256": entry["sha256"],
        "sources": sources,
        "notes": notes,
        "validation": validation,
    }
    if extra:
        info["stats"] = extra
    return info


# ---------------------------------------------------------------------------
# Per-dataset builders
# ---------------------------------------------------------------------------


def aggregate_utc_bars(frame: pd.DataFrame, symbol: str, minutes: int) -> pd.DataFrame:
    """Aggregate intraday bars into complete UTC-aligned buckets of ``minutes``."""
    need = max(1, int(minutes) // 60)
    step = pd.Timedelta(minutes=minutes)
    out = frame.copy()
    out["bucket"] = out["timestamp"].dt.floor(step)
    grouped = (
        out.groupby("bucket", sort=True)
        .agg(
            open=("open", "first"),
            high=("high", "max"),
            low=("low", "min"),
            close=("close", "last"),
            volume=("volume", "sum"),
            count=("open", "size"),
        )
        .reset_index()
    )
    grouped = grouped.loc[grouped["count"] == need].copy()
    if grouped.empty:
        raise DataBlockError(f"{symbol}: no complete {minutes}m UTC buckets")
    grouped["timestamp"] = pd.to_datetime(grouped["bucket"], utc=True).dt.as_unit("ms")
    return _finalize_intraday(
        grouped[["timestamp", "open", "high", "low", "close", "volume"]], symbol, integer_volume=True
    )


def _build_item(key: str, root: Path, *, log: Callable[[str], None] = print) -> dict[str, Any]:
    if key == "NQ_daily":
        _, info = build_nq_daily(root, log=log)
        return info
    if key in ("BTC-USD_15m", "BTC-USD_1h", "ETH-USD_5m", "ETH-USD_15m"):
        symbol, interval = key.rsplit("_", 1)
        binance = "BTCUSDT" if symbol == "BTC-USD" else "ETHUSDT"
        frame, sources, notes = fetch_crypto_series(binance, interval, symbol, log=log)
        return _write_intraday(root, interval, symbol, frame, sources, notes)
    if key == "NQ_5m":
        frame, sources, notes = build_yahoo_simple_intraday(
            "NQ=F", "5m", "60d", "NQ", start_utc="2026-11-01T00:00:00Z", log=log
        )
        return _write_intraday(root, "5m", "NQ", frame, sources, notes)
    if key == "NQ_1h":
        frame, sources, notes = build_yahoo_simple_intraday(
            "NQ=F", "1h", "2y", "NQ", start_utc="2025-01-01T00:00:00Z", log=log
        )
        return _write_intraday(root, "1h", "NQ", frame, sources, notes)
    if key == "GLD_15m":
        frame, sources, notes, stats = build_equity_derived_intraday(
            "GLD", "15m", "GLD", "60d", 15, log=log
        )
        return _write_intraday(root, "15m", "GLD", frame, sources, notes, extra=stats)
    if key == "IWM_5m":
        frame, sources, notes, stats = build_equity_derived_intraday(
            "IWM", "5m", "IWM", "60d", 5, log=log
        )
        return _write_intraday(root, "5m", "IWM", frame, sources, notes, extra=stats)
    if key in ("GLD_1m", "IWM_1m", "TSLA_1m", "NVDA_1m"):
        symbol, interval = key.rsplit("_", 1)
        frame, sources, notes = build_yahoo_simple_intraday(
            symbol, interval, "7d", symbol, nyse_filter=True, start_utc="2026-12-24T00:00:00Z", log=log
        )
        return _write_intraday(root, interval, symbol, frame, sources, notes)
    if key == "CL_1m":
        frame, sources, notes = build_yahoo_simple_intraday(
            "CL=F", "1m", "7d", "CL", start_utc="2026-12-24T00:00:00Z", log=log
        )
        return _write_intraday(root, "1m", "CL", frame, sources, notes)
    if key == "EURUSD_15m":
        frame, sources, notes = build_yahoo_simple_intraday(
            "EURUSD=X", "15m", "60d", "EURUSD", tz="UTC", start_utc="2026-11-01T00:00:00Z", log=log
        )
        return _write_intraday(root, "15m", "EURUSD", frame, sources, notes)
    if key == "EURUSD_1h":
        frame, sources, notes = build_yahoo_simple_intraday(
            "EURUSD=X", "1h", "2y", "EURUSD", tz="UTC", start_utc="2025-01-01T00:00:00Z", log=log
        )
        return _write_intraday(root, "1h", "EURUSD", frame, sources, notes)
    if key == "EURUSD_4h":
        hourly, sources, notes = build_yahoo_simple_intraday(
            "EURUSD=X", "1h", "2y", "EURUSD", tz="UTC", start_utc="2025-01-01T00:00:00Z", log=log
        )
        frame = aggregate_utc_bars(hourly, "EURUSD", 240)
        first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
        sources = [
            {
                "name": (
                    "Yahoo Finance via yfinance (EURUSD=X, interval=1h, period=2y) "
                    "aggregated to complete 4h UTC buckets"
                ),
                "url": "https://finance.yahoo.com/quote/EURUSD%3DX",
                "license": YAHOO_LICENSE,
                "rows": int(len(frame)),
                "range": [first, last],
            }
        ]
        notes = [
            "Built from the same Yahoo EURUSD=X 1h window (period=2y): 4h UTC buckets with all "
            "4 hourly bars required; partial edge buckets are dropped (no bars filled). Yahoo's "
            f"native 4h bars are not on a fixed UTC grid and were not used. The in-progress local "
            f"day {FETCH_DATE} is dropped."
        ]
        return _write_intraday(root, "4h", "EURUSD", frame, sources, notes)
    raise DataBlockError(f"unknown data-block series key: {key}")


def build_data_block(
    root: str | Path = ".",
    *,
    only: list[str] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Build the requested data-block series and record the pass in the manifest."""
    root_path = Path(root)
    selected = list(only) if only else list(BUILD_KEYS)
    bad = sorted(set(selected) - set(BUILD_KEYS))
    if bad:
        raise DataBlockError(f"unknown --only item(s): {', '.join(bad)}")
    built: dict[str, Any] = {}
    for key in selected:
        log(f"[data-block] {key}")
        built[key] = _build_item(key, root_path, log=log)

    manifest = load_manifest(root_path)
    block = dict(manifest.get(PASS_NAME) or {})
    block.update(built)
    block["pass"] = PASS_NAME
    block["script"] = SCRIPT
    block["fetch_date"] = FETCH_DATE
    block["free_only"] = True
    block["paid_spend_usd"] = 0
    block["login_required"] = False
    block["crypto_end_utc"] = CRYPTO_END_UTC
    block["cap_note"] = (
        "No 40-symbol 1-hour equity cap change: TOTAL_CAP_NEW_SYMBOLS = 40 in "
        "src/marketdb/fetch_equity_1h.py applies to new 1-hour equity/ETF symbols (8 + 32 = 40 "
        "used, 0 remaining). None of these series is a new 1-hour equity/ETF symbol."
    )
    block["sources"] = {
        key: [s.get("name") for s in info.get("sources", [])] for key, info in sorted(built.items())
    }
    block["updated_at"] = now_utc()
    manifest[PASS_NAME] = block
    _save_manifest_pretty(root_path, manifest)
    return built
