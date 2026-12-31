"""Fetch three missing free market series: TQQQ daily, BTC-USD 4h, NIFTY 50 1m.

These three series are new standalone datasets. They are not part of the
40-symbol 1-hour equity cap and do not change that decision.

Sources (all free; no login, no key, no paid data):
- TQQQ daily: Yahoo Finance via yfinance, full history, same client and
  adjustment method as the other daily equity/ETF files (Yahoo split-adjusted
  OHLC plus Yahoo Adj Close with splits and dividends applied). Hugging Face
  was checked first: AmirTrader/YahooFinance (MIT) has no TQQQ file, and
  paperswithbacktest/ETFs-Daily-Price is gated and tagged license "other".
- BTC-USD 4h: Binance public klines BTCUSDT interval=4h through
  data-api.binance.vision, full history from the first kline (2017-08-17).
- NIFTY 50 1m: Hugging Face ``Juhimishra/msx-india-nifty50`` (CC0 1.0):
  2,809 ``days/YYYY/YYYY-MM-DD.csv.gz`` files, NIFTY 50 index rows only.
  Source prices are paise (integer): divided by 100 to index points. Source
  time is the minute start in IST: converted to UTC. Index volume is 0.
  The source dataset covers 2015-01-09 through 2026-05-15.

All outputs use the repository schemas, Parquet zstd level 17, and refresh
``data/manifest.json``. No bars are filled or invented.
"""

from __future__ import annotations

import gzip
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable

import pandas as pd
import pyarrow.parquet as pq
import requests

from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .retry import with_retries
from .sources.binance import fetch_binance_klines
from .sources.yahoo import fetch_daily_yahoo
from .storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    INTRADAY_COLUMNS,
    normalize_daily,
    normalize_intraday,
    write_parquet,
)
from .summarize import (
    NSE_FULL_DAY_BARS,
    NSE_REGULAR_END_MIN,
    NSE_REGULAR_START_MIN,
    NSE_SPECIAL_SESSIONS,
    hhmm_to_minutes,
    nse_expected_bars_for_day,
    nse_session_window,
    scan_daily,
    scan_intraday,
)
from .validate import validate_daily, validate_intraday

PASS_NAME = "market_data_additions_2026_12_31"
TQQQ_SYMBOL = "TQQQ"
BTC_SYMBOL = "BTC-USD"
BTC_BINANCE_SYMBOL = "BTCUSDT"
BTC_4H_INTERVAL = "4h"
BTC_4H_STEP = pd.Timedelta(hours=4)
NIFTY_SYMBOL = "NIFTY 50"
NIFTY_HF_DATASET = "Juhimishra/msx-india-nifty50"
NIFTY_HF_URL = f"https://huggingface.co/datasets/{NIFTY_HF_DATASET}"
NIFTY_HF_BASE = f"{NIFTY_HF_URL}/resolve/main"
NIFTY_HF_MANIFEST = f"{NIFTY_HF_BASE}/manifest.json"
NIFTY_LICENSE = "CC0 1.0 (public domain)"
NIFTY_UPSTREAM = "Kaggle debashis74017 1-minute NSE data (CC0), adjusted for splits and bonuses"
NIFTY_FULL_DAY_BARS = NSE_FULL_DAY_BARS  # 09:15..15:29 IST minute starts (09:15-15:30 session)
NIFTY_MAX_WORKERS = 8
NIFTY_HEADERS = {"User-Agent": "youtube-trading-credibility-data/1.0"}
DAILY_SOURCE_FALLBACK = (
    "Yahoo Finance via yfinance (daily; auto_adjust=False; Yahoo Adj Close)"
)
BTC_SOURCE_NAME = "Binance public REST API klines (BTCUSDT interval=4h)"
BTC_SOURCE_URL = "https://data-api.binance.vision/api/v3/klines"
BTC_LICENSE = "Binance public market data (free, no key)"


class MarketDataError(RuntimeError):
    """Raised when a new series fetch or build cannot continue."""


def _iso(ts: Any) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").isoformat()


def _daily_path(root: Path, symbol: str) -> Path:
    return root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"


def _intraday_path(root: Path, interval: str, symbol: str) -> Path:
    return root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def _file_size(path: Path) -> int:
    return int(path.stat().st_size)


# ---------------------------------------------------------------------------
# TQQQ daily
# ---------------------------------------------------------------------------


def validate_tqqq_daily_frame(frame: pd.DataFrame) -> list[str]:
    """Return validation problems for the TQQQ daily frame; [] means valid."""
    if frame is None or frame.empty:
        return ["TQQQ: empty frame"]
    problems = list(validate_daily(frame, TQQQ_SYMBOL))
    if list(frame.columns) != DAILY_COLUMNS:
        problems.append(
            f"TQQQ: columns/order {list(frame.columns)} differ from daily schema {DAILY_COLUMNS}"
        )
    expected_dtypes = {
        "open": "float64",
        "high": "float64",
        "low": "float64",
        "close": "float64",
        "adj_close": "float64",
        "volume": "int64",
    }
    for col, expected in expected_dtypes.items():
        actual = str(frame[col].dtype)
        if actual != expected:
            problems.append(f"TQQQ: {col} dtype {actual}, expected {expected}")
    if set(frame["ticker"].astype(str).unique()) != {TQQQ_SYMBOL}:
        problems.append("TQQQ: ticker column must hold exactly TQQQ")
    return problems


def fetch_tqqq_daily(log: Callable[[str], None] = print) -> pd.DataFrame:
    """Fetch full TQQQ daily history from Yahoo Finance via yfinance."""
    frames, failed, notes = fetch_daily_yahoo([TQQQ_SYMBOL], period="max", log=log)
    raw = frames.get(TQQQ_SYMBOL)
    if raw is None or raw.empty:
        raise MarketDataError(
            f"Yahoo Finance TQQQ daily download failed; failed={failed}; notes={notes}"
        )
    frame = normalize_daily(raw.copy(), TQQQ_SYMBOL)
    if frame.empty:
        raise MarketDataError("Yahoo Finance TQQQ daily download returned no usable rows")
    return frame


def build_tqqq_daily(
    root: str | Path = ".",
    frame: pd.DataFrame | None = None,
    *,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Write data/daily/ticker=TQQQ/part.parquet and update the manifest."""
    root_path = Path(root)
    pull_time = now_utc()
    source_frame = fetch_tqqq_daily(log=log) if frame is None else frame.copy()
    source_frame = normalize_daily(source_frame, TQQQ_SYMBOL)
    problems = validate_tqqq_daily_frame(source_frame)
    if problems:
        raise MarketDataError("TQQQ daily validation failed: " + "; ".join(problems))
    path = _daily_path(root_path, TQQQ_SYMBOL)
    write_parquet(source_frame, path, FULL_COMPRESSION_LEVEL)
    first = source_frame["date"].min().date().isoformat()
    last = source_frame["date"].max().date().isoformat()

    manifest = load_manifest(root_path)
    existing = (manifest.get("datasets") or {}).get("daily_us_stocks") or {}
    notes = list(existing.get("notes") or [])
    note = (
        "Added 2026-12-31: TQQQ daily bars, full history from Yahoo Finance via yfinance "
        "(split-adjusted OHLC, Yahoo Adj Close split and dividend adjusted; same method as the "
        f"other daily series); {len(source_frame)} rows, {first}..{last}, Parquet zstd 17."
    )
    if note not in notes:
        notes.append(note)
    daily_entry = scan_daily(
        root_path,
        source=existing.get("source") or DAILY_SOURCE_FALLBACK,
        pull_time=existing.get("pull_time") or pull_time,
        failed_symbols=existing.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    existing_symbols = existing.get("symbols") or []
    requested = int(existing.get("requested_symbol_count") or len(existing_symbols) or daily_entry["symbol_count"])
    if TQQQ_SYMBOL not in existing_symbols:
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
    update_dataset(root_path, "daily_us_stocks", daily_entry)

    manifest = load_manifest(root_path)
    venues = dict(manifest.get("venues") or {})
    venues["daily.TQQQ"] = (
        "Yahoo Finance via yfinance (daily; split-adjusted OHLC, Adj Close split and dividend adjusted)"
    )
    manifest["venues"] = venues
    save_manifest(manifest, root_path)

    return {
        "symbol": TQQQ_SYMBOL,
        "path": str(path.relative_to(root_path)),
        "rows": int(len(source_frame)),
        "first": first,
        "last": last,
        "size_bytes": _file_size(path),
        "source": "Yahoo Finance via yfinance, period=max, auto_adjust=False; Yahoo Adj Close",
        "license": "Yahoo Finance public data (unofficial, free)",
        "adjustment": "Yahoo split-adjusted OHLC; Adj Close split and dividend adjusted",
        "validation": {"problems": []},
    }


# ---------------------------------------------------------------------------
# BTC-USD 4h
# ---------------------------------------------------------------------------


def _btc_4h_gap_stats(frame: pd.DataFrame) -> dict[str, Any]:
    ts = pd.DatetimeIndex(pd.to_datetime(frame["timestamp"], utc=True).dt.as_unit("ms"))
    grid = pd.date_range(ts.min(), ts.max(), freq=BTC_4H_STEP, tz="UTC").as_unit("ms")
    missing = grid.difference(ts)
    off_grid = ts.difference(grid)
    return {
        "grid": "24/7, one 4h bar per interval, UTC epoch aligned",
        "expected_bars": int(len(grid)),
        "missing_bars": int(len(missing)),
        "missing_examples": [_iso(value) for value in missing[:5]],
        "off_grid_bars": int(len(off_grid)),
        "off_grid_examples": [_iso(value) for value in off_grid[:5]],
        "duplicate_timestamps": int(ts.duplicated().sum()),
        "zero_volume_bars": int((pd.to_numeric(frame["volume"], errors="coerce") <= 0).sum()),
    }


def validate_btc_4h_frame(frame: pd.DataFrame) -> list[str]:
    """Return validation problems for the BTC-USD 4h frame; [] means valid."""
    if frame is None or frame.empty:
        return ["BTC-USD 4h: empty frame"]
    problems = list(validate_intraday(frame, BTC_SYMBOL))
    if list(frame.columns) != INTRADAY_COLUMNS:
        problems.append(
            f"BTC-USD 4h: columns/order {list(frame.columns)} differ from intraday schema {INTRADAY_COLUMNS}"
        )
    expected_dtypes = {
        "timestamp": "datetime64[ms, UTC]",
        "open": "float64",
        "high": "float64",
        "low": "float64",
        "close": "float64",
        "volume": "float64",
    }
    for col, expected in expected_dtypes.items():
        actual = str(frame[col].dtype)
        if actual != expected:
            problems.append(f"BTC-USD 4h: {col} dtype {actual}, expected {expected}")
    symbol_dtype = str(frame["symbol"].dtype)
    if symbol_dtype not in ("str", "string"):
        problems.append(f"BTC-USD 4h: symbol dtype {symbol_dtype}, expected string")
    if set(frame["symbol"].astype(str).unique()) != {BTC_SYMBOL}:
        problems.append("BTC-USD 4h: symbol column must hold exactly BTC-USD")
    stats = _btc_4h_gap_stats(frame)
    if stats["duplicate_timestamps"]:
        problems.append(f"BTC-USD 4h: {stats['duplicate_timestamps']} duplicate timestamps")
    if stats["off_grid_bars"]:
        problems.append(
            f"BTC-USD 4h: {stats['off_grid_bars']} bars off the UTC 4h grid; "
            f"first examples {stats['off_grid_examples']}"
        )
    if stats["zero_volume_bars"] and not problems:
        # Zero-volume crypto bars are allowed by the source and are only noted.
        pass
    return problems


def fetch_btc_4h(
    *,
    end_ms: int | None = None,
    log: Callable[[str], None] = print,
) -> pd.DataFrame:
    """Fetch full BTCUSDT 4h history from Binance public klines."""
    raw = fetch_binance_klines(
        BTC_BINANCE_SYMBOL,
        BTC_4H_INTERVAL,
        start_ms=None,
        end_ms=end_ms,
        symbol_label=BTC_SYMBOL,
        log=log,
    )
    if raw is None or raw.empty:
        raise MarketDataError("Binance BTCUSDT 4h download returned no rows")
    return normalize_intraday(raw, BTC_SYMBOL, integer_volume=False)


def _end_utc_to_ms(end_utc: str | None) -> tuple[int | None, str | None]:
    if not end_utc:
        return None, None
    ts = pd.Timestamp(end_utc)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    ts = ts.tz_convert("UTC")
    return int(ts.value // 1_000_000), ts.isoformat()


def build_btc_4h(
    root: str | Path = ".",
    frame: pd.DataFrame | None = None,
    *,
    end_utc: str | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Write data/intraday/interval=4h/symbol=BTC-USD/part.parquet and manifest."""
    root_path = Path(root)
    pull_time = now_utc()
    end_ms, snapshot_end = _end_utc_to_ms(end_utc)
    source_frame = fetch_btc_4h(end_ms=end_ms, log=log) if frame is None else frame.copy()
    source_frame = normalize_intraday(source_frame, BTC_SYMBOL, integer_volume=False)
    problems = validate_btc_4h_frame(source_frame)
    if problems:
        raise MarketDataError("BTC-USD 4h validation failed: " + "; ".join(problems))
    path = _intraday_path(root_path, BTC_4H_INTERVAL, BTC_SYMBOL)
    write_parquet(source_frame, path, FULL_COMPRESSION_LEVEL)
    stats = _btc_4h_gap_stats(source_frame)
    first = _iso(source_frame["timestamp"].min())
    last = _iso(source_frame["timestamp"].max())

    source = {
        "name": BTC_SOURCE_NAME,
        "url": BTC_SOURCE_URL,
        "symbol": BTC_BINANCE_SYMBOL,
        "interval": BTC_4H_INTERVAL,
        "license": BTC_LICENSE,
        "rows": int(len(source_frame)),
        "range": [first, last],
    }
    notes = [
        "Full Binance BTCUSDT 4h history from the first kline (2017-08-17T04:00Z); 24/7 bars; "
        "the still-open current bar is dropped; missing bars are exchange gaps and no bars are filled or invented."
    ]
    if snapshot_end:
        notes.append(
            f"Snapshot end requested at {snapshot_end}; the bar at the end boundary is included only "
            "when it is complete at pull time."
        )
    entry = scan_intraday(
        root_path,
        interval=BTC_4H_INTERVAL,
        symbol=BTC_SYMBOL,
        sources=[source],
        pull_time=pull_time,
        failed=[],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    entry["validation"] = {**stats, "problems": []}
    entry["fetch"] = {
        "pass": PASS_NAME,
        "source": "binance_public_klines",
        "binance_symbol": BTC_BINANCE_SYMBOL,
        "interval": BTC_4H_INTERVAL,
        "rows": int(len(source_frame)),
        "first_bar": first,
        "last_bar": last,
        "requested_end_utc": snapshot_end,
        "incomplete_bar_rule": "drop bars where open_time + 4h > pull time",
    }
    update_dataset(root_path, f"intraday_{BTC_4H_INTERVAL}_{BTC_SYMBOL}", entry)

    manifest = load_manifest(root_path)
    venues = dict(manifest.get("venues") or {})
    venues[f"intraday.{BTC_4H_INTERVAL}.{BTC_SYMBOL}"] = (
        "Binance BTCUSDT 4h klines (data-api.binance.vision)"
    )
    manifest["venues"] = venues
    save_manifest(manifest, root_path)

    return {
        "symbol": BTC_SYMBOL,
        "interval": BTC_4H_INTERVAL,
        "path": str(path.relative_to(root_path)),
        "rows": int(len(source_frame)),
        "first": first,
        "last": last,
        "size_bytes": _file_size(path),
        "source": BTC_SOURCE_NAME,
        "source_url": BTC_SOURCE_URL,
        "license": BTC_LICENSE,
        "validation": {**stats, "problems": []},
    }


# ---------------------------------------------------------------------------
# NIFTY 50 1m
# ---------------------------------------------------------------------------


def _nifty_day_url(day: str) -> str:
    return f"{NIFTY_HF_BASE}/days/{day[:4]}/{day}.csv.gz"


def _load_nifty_manifest_days(log: Callable[[str], None] = print) -> list[str]:
    def job() -> dict:
        response = requests.get(NIFTY_HF_MANIFEST, headers=NIFTY_HEADERS, timeout=60)
        response.raise_for_status()
        return response.json()

    manifest = with_retries(job, attempts=4, what="nifty50 HF manifest", log=log)
    days = [str(item["date"]) for item in manifest.get("days") or [] if item.get("date")]
    if not days:
        raise MarketDataError("NIFTY 50 source manifest has no day list")
    return sorted(dict.fromkeys(days))


def _download_nifty_day(
    day: str,
    cache_dir: Path,
    log: Callable[[str], None] = print,
) -> bytes:
    path = cache_dir / "nifty50" / day[:4] / f"{day}.csv.gz"
    if path.exists() and path.stat().st_size > 0:
        return path.read_bytes()
    url = _nifty_day_url(day)

    def job() -> bytes:
        response = requests.get(url, headers=NIFTY_HEADERS, timeout=90)
        response.raise_for_status()
        return response.content

    content = with_retries(job, attempts=4, base_delay=1.5, what=f"nifty50 1m {day}", log=log)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".day-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return content


def parse_nifty_day_content(content: bytes, day: str) -> pd.DataFrame:
    """Parse one NIFTY 50 day CSV.gz into the project intraday schema."""
    text = gzip.decompress(content).decode("utf-8")
    lines = text.splitlines()
    nifty_lines = [line for line in lines[1:] if line.startswith(NIFTY_SYMBOL + ",")]
    columns = ["symbol", "time", "open", "high", "low", "close", "volume"]
    if not nifty_lines:
        return pd.DataFrame(
            {
                "timestamp": pd.Series(pd.DatetimeIndex([], tz="UTC").as_unit("ms")),
                "open": pd.Series([], dtype="float64"),
                "high": pd.Series([], dtype="float64"),
                "low": pd.Series([], dtype="float64"),
                "close": pd.Series([], dtype="float64"),
                "volume": pd.Series([], dtype="int64"),
                "symbol": pd.Series([], dtype="string"),
            }
        )
    rows = []
    for line in nifty_lines:
        parts = line.split(",")
        if len(parts) != 7:
            raise MarketDataError(f"NIFTY 50 {day}: unexpected CSV row {line!r}")
        rows.append(parts)
    raw = pd.DataFrame(rows, columns=columns)
    ts = (
        pd.to_datetime(day + " " + raw["time"].astype(str), format="%Y-%m-%d %H:%M")
        .dt.tz_localize("Asia/Kolkata")
        .dt.tz_convert("UTC")
        .dt.as_unit("ms")
    )
    out = pd.DataFrame(
        {
            "timestamp": ts,
            "open": pd.to_numeric(raw["open"], errors="raise").astype("float64") / 100.0,
            "high": pd.to_numeric(raw["high"], errors="raise").astype("float64") / 100.0,
            "low": pd.to_numeric(raw["low"], errors="raise").astype("float64") / 100.0,
            "close": pd.to_numeric(raw["close"], errors="raise").astype("float64") / 100.0,
            "volume": pd.to_numeric(raw["volume"], errors="raise").round().astype("int64"),
            "symbol": NIFTY_SYMBOL,
        }
    )
    return out[INTRADAY_COLUMNS]


def fetch_nifty_50_1m(
    cache_dir: str | Path,
    *,
    log: Callable[[str], None] = print,
    max_workers: int = NIFTY_MAX_WORKERS,
) -> pd.DataFrame:
    """Download the HF NIFTY 50 day files and return the NIFTY 50 1m frame."""
    cache_root = Path(cache_dir)
    days = _load_nifty_manifest_days(log)
    workers = max(1, min(int(max_workers), NIFTY_MAX_WORKERS))

    def work(day: str) -> tuple[str, pd.DataFrame]:
        content = _download_nifty_day(day, cache_root, log=lambda _m: None)
        return day, parse_nifty_day_content(content, day)

    results: dict[str, pd.DataFrame] = {}
    pending = list(days)
    for attempt in range(1, 4):
        failed: dict[str, str] = {}
        done = 0
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(work, day): day for day in pending}
            for future in as_completed(futures):
                day = futures[future]
                try:
                    day_key, frame = future.result()
                    results[day_key] = frame
                    done += 1
                except Exception as exc:  # noqa: BLE001 - retried and recorded
                    failed[day] = f"{type(exc).__name__}: {exc}"
                if done and done % 500 == 0:
                    log(f"[nifty 1m] parsed {done}/{len(pending)} day files (attempt {attempt})")
        if not failed:
            break
        log(
            f"[nifty 1m] attempt {attempt} failed for {len(failed)} day(s); "
            f"first={list(failed.items())[:3]}"
        )
        if attempt == 3:
            raise MarketDataError(
                f"NIFTY 50 1m download failed for {len(failed)} day(s): "
                + ", ".join(f"{day} ({err})" for day, err in list(failed.items())[:10])
            )
        pending = sorted(failed)

    frames = [results[day] for day in days if day in results and not results[day].empty]
    if not frames:
        raise MarketDataError("NIFTY 50 1m source returned no NIFTY 50 rows")
    raw = pd.concat(frames, ignore_index=True)
    rows_before = int(len(raw))
    duplicates = int(pd.to_datetime(raw["timestamp"], utc=True).duplicated().sum())
    frame = normalize_intraday(raw, NIFTY_SYMBOL, integer_volume=True)
    if frame.empty:
        raise MarketDataError("NIFTY 50 1m frame is empty after normalisation")
    frame.attrs["nifty_fetch"] = {
        "dataset": NIFTY_HF_DATASET,
        "dataset_url": NIFTY_HF_URL,
        "manifest_url": NIFTY_HF_MANIFEST,
        "license": NIFTY_LICENSE,
        "upstream_source": NIFTY_UPSTREAM,
        "day_files": len(days),
        "days_with_nifty_rows": len(frames),
        "days_without_nifty_rows": [day for day in days if day in results and results[day].empty],
        "failed_days": [],
        "first_day": days[0],
        "last_day": days[-1],
        "rows_before_dedupe": rows_before,
        "duplicates_dropped": duplicates,
        "rows": int(len(frame)),
        "first_timestamp": _iso(frame["timestamp"].min()),
        "last_timestamp": _iso(frame["timestamp"].max()),
    }
    return frame


def _nifty_stats(frame: pd.DataFrame) -> dict[str, Any]:
    ts = pd.to_datetime(frame["timestamp"], utc=True)
    local = ts.dt.tz_convert("Asia/Kolkata")
    local_dates = local.dt.date.astype(str)
    counts = local_dates.value_counts().sort_index()
    short = []
    special_days = []
    for day, count in counts.items():
        day_text = str(day)
        expected = nse_expected_bars_for_day(day_text, "1m")
        count_int = int(count)
        if day_text in NSE_SPECIAL_SESSIONS:
            values = local[local_dates == day_text]
            start, end = nse_session_window(day_text)
            special_days.append(
                {
                    "date": day_text,
                    "bars": count_int,
                    "expected_bars": expected,
                    "missing_bars": int(expected - count_int),
                    "first_local": values.min().strftime("%H:%M"),
                    "last_local": values.max().strftime("%H:%M"),
                    "window_local": f"{NSE_SPECIAL_SESSIONS[day_text][0]}-{NSE_SPECIAL_SESSIONS[day_text][1]}",
                }
            )
        if count_int < expected:
            short.append(
                {"date": day_text, "bars": count_int, "expected_bars": expected, "missing_bars": int(expected - count_int)}
            )
    return {
        "rows": int(len(frame)),
        "first_bar": _iso(ts.min()),
        "last_bar": _iso(ts.max()),
        "first_session": str(local_dates.min()),
        "last_session": str(local_dates.max()),
        "trading_days": int(len(counts)),
        "expected_bars_per_full_day": NIFTY_FULL_DAY_BARS,
        "special_session_days": special_days,
        "special_session_count": len(special_days),
        "special_session_missing_bars": int(sum(item["missing_bars"] for item in special_days)),
        "short_days": short,
        "short_day_count": len(short),
        "missing_bars_vs_full_days": int(sum(item["missing_bars"] for item in short)),
        "duplicate_timestamps": int(ts.duplicated().sum()),
        "zero_volume_bars": int((pd.to_numeric(frame["volume"], errors="coerce") == 0).sum()),
        "high_equals_low_bars": int((frame["high"] == frame["low"]).sum()),
    }


def validate_nifty_50_1m_frame(frame: pd.DataFrame) -> list[str]:
    """Return validation problems for the NIFTY 50 1m frame; [] means valid."""
    if frame is None or frame.empty:
        return ["NIFTY 50 1m: empty frame"]
    problems = list(validate_intraday(frame, NIFTY_SYMBOL))
    if list(frame.columns) != INTRADAY_COLUMNS:
        problems.append(
            f"NIFTY 50 1m: columns/order {list(frame.columns)} differ from intraday schema {INTRADAY_COLUMNS}"
        )
    expected_dtypes = {
        "timestamp": "datetime64[ms, UTC]",
        "open": "float64",
        "high": "float64",
        "low": "float64",
        "close": "float64",
        "volume": "int64",
    }
    for col, expected in expected_dtypes.items():
        actual = str(frame[col].dtype)
        if actual != expected:
            problems.append(f"NIFTY 50 1m: {col} dtype {actual}, expected {expected}")
    symbol_dtype = str(frame["symbol"].dtype)
    if symbol_dtype not in ("str", "string"):
        problems.append(f"NIFTY 50 1m: symbol dtype {symbol_dtype}, expected string")
    if set(frame["symbol"].astype(str).unique()) != {NIFTY_SYMBOL}:
        problems.append("NIFTY 50 1m: symbol column must hold exactly NIFTY 50")
    try:
        ts = pd.to_datetime(frame["timestamp"], utc=True)
        epoch_ms = ts.astype("int64")
        if int((epoch_ms % 60_000 != 0).sum()):
            problems.append("NIFTY 50 1m: timestamps not aligned to the 1m grid")
        if int(ts.duplicated().sum()):
            problems.append(f"NIFTY 50 1m: {int(ts.duplicated().sum())} duplicate timestamps")
        local = ts.dt.tz_convert("Asia/Kolkata")
        minutes = local.dt.hour.to_numpy() * 60 + local.dt.minute.to_numpy()
        day_text = local.dt.date.astype(str)
        regular_ok = (minutes >= NSE_REGULAR_START_MIN) & (minutes < NSE_REGULAR_END_MIN)
        allowed = regular_ok.copy()
        for day, (start_text, end_text) in NSE_SPECIAL_SESSIONS.items():
            start = hhmm_to_minutes(start_text)
            end = hhmm_to_minutes(end_text)
            allowed |= (day_text == day).to_numpy() & (minutes >= start) & (minutes <= end)
        outside = int((~allowed).sum())
        if outside:
            examples = [str(value) for value in local[~allowed].astype(str).iloc[:5]]
            problems.append(
                f"NIFTY 50 1m: {outside} bars outside the NSE regular session 09:15-15:30 IST "
                f"and the known Muhurat/special session windows; examples {examples}"
            )
    except Exception as exc:  # noqa: BLE001
        problems.append(f"NIFTY 50 1m: timestamp check failed: {exc!r}")
    return problems


def build_nifty_50_1m(
    root: str | Path = ".",
    frame: pd.DataFrame | None = None,
    *,
    cache_dir: str | Path | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Write data/intraday/interval=1m/symbol=NIFTY 50/part.parquet and manifest."""
    root_path = Path(root)
    pull_time = now_utc()
    if frame is None:
        fetch_root = Path(cache_dir) if cache_dir is not None else root_path / "data" / "_cache" / "market_data_additions"
        source_frame = fetch_nifty_50_1m(fetch_root, log=log)
        fetch_meta = dict(source_frame.attrs.get("nifty_fetch") or {})
    else:
        source_frame = frame.copy()
        fetch_meta = dict(source_frame.attrs.get("nifty_fetch") or {})
    source_frame = normalize_intraday(source_frame, NIFTY_SYMBOL, integer_volume=True)
    problems = validate_nifty_50_1m_frame(source_frame)
    if problems:
        raise MarketDataError("NIFTY 50 1m validation failed: " + "; ".join(problems))
    path = _intraday_path(root_path, "1m", NIFTY_SYMBOL)
    write_parquet(source_frame, path, FULL_COMPRESSION_LEVEL)
    stats = _nifty_stats(source_frame)
    first = stats["first_bar"]
    last = stats["last_bar"]

    source = {
        "name": (
            f"Hugging Face {NIFTY_HF_DATASET} NIFTY 50 1-minute bars (CC0 1.0, public, no key)"
        ),
        "url": NIFTY_HF_URL,
        "files": "days/YYYY/YYYY-MM-DD.csv.gz (NIFTY 50 index rows only)",
        "license": NIFTY_LICENSE,
        "upstream_source": NIFTY_UPSTREAM,
        "rows": int(len(source_frame)),
        "range": [first, last],
        "day_files": int(fetch_meta.get("day_files") or stats["trading_days"]),
    }
    special_labels = ", ".join(
        f"{item['date']} {item['window_local']} IST ({item['bars']} bars)" for item in stats["special_session_days"]
    )
    notes = [
        f"NIFTY 50 index 1-minute bars from Hugging Face {NIFTY_HF_DATASET} "
        f"({source['day_files']} day files, {stats['first_session']}..{stats['last_session']}); CC0 1.0, public, no key.",
        "Source prices are paise (integer): divided by 100 to index points. Source time is the minute start in IST: "
        "converted to UTC. Volume is 0 for the index. Only NIFTY 50 index rows are kept; other symbols in the day files are not copied.",
        "Source duplicate NIFTY 50 timestamps were dropped (keep last row) by the shared normaliser: "
        f"{int(fetch_meta.get('duplicates_dropped') or 0)} row(s) dropped.",
        f"Short sessions and gaps are kept as stored (no fill, no interpolation): {stats['short_day_count']} day(s) below the "
        f"day's expected bars, {stats['missing_bars_vs_full_days']} bars vs {NIFTY_FULL_DAY_BARS} bars per regular NSE session. "
        f"Muhurat/special sessions kept ({stats['special_session_count']}): {special_labels}. "
        "The source dataset ends 2026-05-15.",
    ]
    entry = scan_intraday(
        root_path,
        interval="1m",
        symbol=NIFTY_SYMBOL,
        sources=[source],
        pull_time=pull_time,
        failed=[],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    entry["validation"] = {**stats, "problems": []}
    entry["fetch"] = {
        "pass": PASS_NAME,
        "source": "hf_juhimishra_msx_india_nifty50",
        "dataset": NIFTY_HF_DATASET,
        "license": NIFTY_LICENSE,
        "day_files": int(fetch_meta.get("day_files") or stats["trading_days"]),
        "days_with_nifty_rows": int(fetch_meta.get("days_with_nifty_rows") or stats["trading_days"]),
        "duplicates_dropped": int(fetch_meta.get("duplicates_dropped") or 0),
        "price_unit_conversion": "paise / 100",
        "timezone_conversion": "Asia/Kolkata (IST) -> UTC",
        "index_volume_zero": True,
        "symbol_filter": NIFTY_SYMBOL,
        "special_sessions": "NSE Muhurat/special local bar windows kept as stored; see validation.special_session_days",
    }
    update_dataset(root_path, f"intraday_1m_{NIFTY_SYMBOL}", entry)

    manifest = load_manifest(root_path)
    venues = dict(manifest.get("venues") or {})
    venues[f"intraday.1m.{NIFTY_SYMBOL}"] = (
        f"Hugging Face {NIFTY_HF_DATASET} (CC0 1.0), NIFTY 50 index 1-minute bars"
    )
    manifest["venues"] = venues
    save_manifest(manifest, root_path)

    return {
        "symbol": NIFTY_SYMBOL,
        "interval": "1m",
        "path": str(path.relative_to(root_path)),
        "rows": int(len(source_frame)),
        "first": first,
        "last": last,
        "size_bytes": _file_size(path),
        "source": source["name"],
        "source_url": NIFTY_HF_URL,
        "license": NIFTY_LICENSE,
        "day_files": source["day_files"],
        "validation": {**stats, "problems": []},
    }


# ---------------------------------------------------------------------------
# Pass entry point
# ---------------------------------------------------------------------------


def build_additions(
    root: str | Path = ".",
    *,
    only: list[str] | None = None,
    btc_end_utc: str | None = None,
    cache_dir: str | Path | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Build the requested new series and record the pass in the manifest."""
    root_path = Path(root)
    selected = list(only) if only else ["tqqq", "btc_4h", "nifty_1m"]
    built: dict[str, Any] = {}
    if "tqqq" in selected:
        log("[additions] TQQQ daily: Yahoo Finance via yfinance")
        built["TQQQ_daily"] = build_tqqq_daily(root_path, log=log)
    if "btc_4h" in selected:
        log(f"[additions] BTC-USD 4h: Binance BTCUSDT 4h (end_utc={btc_end_utc or 'latest closed'})")
        built["BTC-USD_4h"] = build_btc_4h(root_path, end_utc=btc_end_utc, log=log)
    if "nifty_1m" in selected:
        log("[additions] NIFTY 50 1m: Hugging Face Juhimishra/msx-india-nifty50 (CC0 1.0)")
        built["NIFTY_50_1m"] = build_nifty_50_1m(root_path, cache_dir=cache_dir, log=log)

    manifest = load_manifest(root_path)
    block = dict(manifest.get("market_data_additions_2026_12_31") or {})
    block.update(built)
    block["pass"] = PASS_NAME
    block["script"] = "scripts/data/build_market_data_additions.py"
    block["free_only"] = True
    block["paid_spend_usd"] = 0
    block["login_required"] = False
    block["sources"] = {
        "TQQQ_daily": (
            "Yahoo Finance via yfinance (free, no key); Hugging Face checked first, "
            "no permissive public full-history TQQQ file found"
        ),
        "BTC-USD_4h": "Binance public klines BTCUSDT 4h via data-api.binance.vision (free, no key)",
        "NIFTY_50_1m": (
            f"Hugging Face {NIFTY_HF_DATASET} (CC0 1.0, public, no key), "
            "NIFTY 50 index rows from day CSV.gz files"
        ),
    }
    block["updated_at"] = now_utc()
    manifest["market_data_additions_2026_12_31"] = block
    save_manifest(manifest, root_path)
    return built
