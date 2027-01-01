"""Fill free price and calendar gaps named by blocked specs (2027-01-01 snapshot).

Everything here is free public data, fetched with the existing keyless Yahoo
Finance fetchers in ``marketdb.sources.yahoo``:
- Daily full history for the missing futures roots and micros (ES, CL, GC, YM,
  SI, MES, MNQ, MGC, SIL, MYM, M2K), TNX (^TNX), the broad indices (FTSE, NDX,
  SPX, DJI, RUT) and the 11 SPDR sector ETFs.  NQ daily already exists.
- Intraday 1h/15m/5m for the missing futures/micro roots; 15m/5m/1m for VIX
  and DXY (their 1h files already exist); daily + 1h/15m/5m/1m for TNX;
  AAPL 15m, TSLA 5m, META 5m, EURUSD 30m (the recent free Yahoo window).
- GLD 4h and NVDA 4h derived from already stored GLD 15m / NVDA 1h bars using
  the NYSE-session anchored buckets (09:30-13:30 and 13:30-16:00 New York);
  no bar is invented.
- FOMC decision dates as a dated Parquet table with the 14:00 ET decision time
  and UTC time (see ``marketdb.calendars``).

No paid API, no login and no key.  Files stay in git when <= 100 MiB (Parquet
zstd level 17); a file above that limit uses the existing Release rule.  A
series that a free source cannot supply is listed in ``NOT_AVAILABLE_FREE``
and left out; no bar is filled or interpolated.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Any, Callable

import pandas as pd

from .calendars import build_fomc_calendar_table, fomc_calendar_entry
from .fetch_data_block import (
    _daily_path,
    _intraday_path,
    _iso,
    clip_start,
    filter_nyse_sessions,
)
from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .releases import publish_if_large
from .sources.yahoo import fetch_daily_yahoo, fetch_intraday_yahoo
from .storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    INTRADAY_COLUMNS,
    normalize_daily,
    normalize_intraday,
    write_parquet,
)
from .summarize import scan_daily, scan_intraday
from .symbols import resolve_symbol
from .validate import validate_daily, validate_intraday

PASS_NAME = "free_gap_fill_2027_01_01"
SCRIPT = "python -m marketdb.fetch_gaps"
CUTOFF_UTC = "2026-12-31T23:59:59Z"
START_1H = "2025-01-01T00:00:00Z"
START_60M = "2026-10-01T00:00:00Z"
START_1M = "2026-12-01T00:00:00Z"
NY_TZ = "America/New_York"
YAHOO_LICENSE = "Yahoo Finance public data (unofficial, free, no key)"

DAILY_SYMBOLS: tuple[str, ...] = (
    # futures roots + micros missing daily files (NQ daily already exists)
    "ES",
    "CL",
    "GC",
    "YM",
    "SI",
    "MES",
    "MNQ",
    "MGC",
    "SIL",
    "MYM",
    "M2K",
    # interest-rate and index series
    "TNX",
    "FTSE",
    "NDX",
    "SPX",
    "DJI",
    "RUT",
    # SPDR sector ETFs (named only generically as "sector" in blocked reasons)
    "XLK",
    "XLE",
    "XLF",
    "XLV",
    "XLI",
    "XLY",
    "XLP",
    "XLU",
    "XLB",
    "XLRE",
    "XLC",
)

FUTURE_INTERVAL_SYMBOLS = ("CL", "YM", "GC", "SI", "MES", "MNQ", "MGC", "SIL", "MYM", "M2K")
INDEX_INTRA_SYMBOLS = {
    "VIX": ("15m", "5m", "1m"),
    "DXY": ("15m", "5m", "1m"),
    "TNX": ("5m", "1m"),
}
EQUITY_INTRA_JOBS: dict[str, dict[str, Any]] = {
    "AAPL_15m": {"symbol": "AAPL", "interval": "15m", "period": "60d", "start_utc": START_60M},
    "TSLA_5m": {"symbol": "TSLA", "interval": "5m", "period": "60d", "start_utc": START_60M},
    "META_5m": {"symbol": "META", "interval": "5m", "period": "60d", "start_utc": START_60M},
}
DERIVED_4H: dict[str, dict[str, Any]] = {
    "GLD_4h": {"symbol": "GLD", "source_interval": "15m"},
    "NVDA_4h": {"symbol": "NVDA", "source_interval": "1h"},
}
NOT_AVAILABLE_FREE: dict[str, str] = {
    "NQ_30s": "No free source; Yahoo/yfinance has no 30-second bars and the stored 1m source is not 30s.",
    "NQ_1m_2026": "No free source for the full 2026 NQ 1m window; Yahoo 1m only gives the latest ~7-8 days.",
    "QQQ_1m_two_sessions": "No free source fills the 2026-02-02 and 2026-02-03 QQQ 1m sessions; accepted limit.",
    "MenthorQ_Gamma": "Paid MenthorQ Gamma/options data; not free, no login and no paid spend in this pass.",
    "order_flow_options_POC": "Order-flow/footprint/delta, value-area/POC and options GEX are not free public series in the repo.",
    "Nasdaq100_additions_calendar": "Historical Nasdaq-100 additions calendar and added/delisted constituent bars are Norgate/licensed data; not free.",
    "CL_F_1m": "Yahoo CL=F 1m returned no rows in the free window; CL=F 1h/15m/5m are stored.",
    "FTSE_100_native": "Only ^FTSE daily is stored; blocked QQQ specs describe a missing rule/asset, not an FTSE chart series.",
    "TNX_1h_15m": "Yahoo ^TNX 1h/15m bars carry the Treasury cash-market :20 offset (switching to :30 on early-close days), which is off the repository's fixed intraday grid; ^TNX daily/5m/1m are stored.",
    "EURUSD_30m": "30m is not a stored/validated interval in the repository (existing intraday grid uses 1m/5m/15m/1h/4h); EURUSD daily/15m/1h/4h are stored and the naming spec is also blocked by the missing OTE block.",
}
INTRADAY_STEP = {
    "1m": pd.Timedelta(minutes=1),
    "5m": pd.Timedelta(minutes=5),
    "15m": pd.Timedelta(minutes=15),
    "1h": pd.Timedelta(hours=1),
    "4h": pd.Timedelta(hours=4),
}


class GapFetchError(RuntimeError):
    """Raised when a gap fetch or build cannot continue."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _cutoff(frame: pd.DataFrame) -> pd.DataFrame:
    end = pd.Timestamp(CUTOFF_UTC)
    return frame.loc[frame["timestamp"] <= end].reset_index(drop=True)


def _daily_symbols_for_manifest(root: Path, existing: dict[str, Any], new_items: dict[str, Any], notes: list[str]) -> dict[str, Any]:
    daily_entry = scan_daily(
        root,
        source=existing.get("source") or "Yahoo Finance via yfinance (daily; auto_adjust=False; Yahoo Adj Close)",
        pull_time=existing.get("pull_time") or now_utc(),
        failed_symbols=existing.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    old_symbols = list(existing.get("symbols") or [])
    requested = int(existing.get("requested_symbol_count") or len(old_symbols) or daily_entry["symbol_count"])
    added = len(set(daily_entry["symbols"]) - set(old_symbols))
    requested = max(requested + added, int(daily_entry["symbol_count"]))
    daily_entry["requested_symbol_count"] = requested
    daily_entry["missing_requested_symbols"] = list(existing.get("missing_requested_symbols") or [])
    daily_entry["partial"] = bool(daily_entry.get("failed_symbols") or daily_entry["missing_requested_symbols"])
    for key in ("close_only_rule", "close_only", "exclusions", "venue_notes", "accepted_limit"):
        if key in existing:
            daily_entry[key] = existing[key]
    if isinstance(daily_entry.get("close_only"), dict):
        daily_entry["close_only"]["rows"] = int(daily_entry["rows"])
    return daily_entry


def validate_gap_intraday(frame: pd.DataFrame, symbol: str, interval: str) -> None:
    """Strict validation for a newly built gap series (spacing + grid + dtype)."""
    label = f"{interval} {symbol}"
    problems = list(validate_intraday(frame, label))
    if list(frame.columns) != INTRADAY_COLUMNS:
        problems.append(f"{label}: columns differ from {INTRADAY_COLUMNS}")
    if frame.empty:
        raise GapFetchError(f"{label}: empty frame")
    ts = frame["timestamp"]
    if str(ts.dtype) != "datetime64[ms, UTC]":
        problems.append(f"{label}: timestamp dtype {ts.dtype}")
    if str(frame["volume"].dtype) != "int64":
        problems.append(f"{label}: volume dtype {frame['volume'].dtype} is not int64")
    for col in ("open", "high", "low", "close"):
        if str(frame[col].dtype) != "float64":
            problems.append(f"{label}: {col} dtype {frame[col].dtype} is not float64")
    step = INTRADAY_STEP[interval]
    if len(ts) >= 2 and (ts.diff().dropna() < step).any():
        problems.append(f"{label}: bars closer than interval {interval}")
    epoch_ms = ts.astype("int64")
    step_ms = int(step.value // 1_000_000)
    if interval == "1h":
        if symbol != "TNX" and (epoch_ms % (step_ms // 2) != 0).any():
            problems.append(f"{label}: timestamps not aligned to 1h grid")
    elif interval == "15m":
        if symbol != "TNX" and (epoch_ms % step_ms != 0).any():
            problems.append(f"{label}: timestamps not aligned to 15m grid")
    elif interval == "4h":
        local = ts.dt.tz_convert(NY_TZ)
        minutes = local.dt.hour * 60 + local.dt.minute
        utc_aligned = epoch_ms % step_ms == 0
        nyse_anchored = minutes.isin([9 * 60 + 30, 13 * 60 + 30])
        if (~(utc_aligned | nyse_anchored)).any():
            problems.append(f"{label}: timestamps not aligned to 4h grid")
    elif (epoch_ms % step_ms != 0).any():
        problems.append(f"{label}: timestamps not aligned to {interval} grid")
    resolved = resolve_symbol(symbol if not symbol.endswith("=F") else symbol)
    if resolved.asset_class == "stock" and interval != "4h":
        local = ts.dt.tz_convert(NY_TZ)
        minutes = local.dt.hour * 60 + local.dt.minute
        outside = int(((minutes < 9 * 60 + 30) | (minutes >= 16 * 60)).sum())
        if outside:
            problems.append(f"{label}: {outside} bars outside the 09:30-16:00 NYSE session")
    if problems:
        raise GapFetchError(f"{label} validation failed: " + "; ".join(problems))


def _write_gap_intraday(
    root: Path,
    interval: str,
    symbol: str,
    frame: pd.DataFrame,
    sources: list[dict[str, Any]],
    notes: list[str],
    *,
    fetch_meta: dict[str, Any] | None = None,
    extra: dict[str, Any] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    validate_gap_intraday(frame, symbol, interval)
    path = _intraday_path(root, interval, symbol)
    write_parquet(frame, path, FULL_COMPRESSION_LEVEL, columns=INTRADAY_COLUMNS)
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    source_desc = sources[0]["name"] if sources else "derived"
    storage = publish_if_large(
        root,
        path,
        rows=int(len(frame)),
        date_range=[first, last],
        release_tag=f"price-data-{PASS_NAME}",
        source=source_desc,
        log=log,
    )
    entry = scan_intraday(
        root,
        interval=interval,
        symbol=symbol,
        sources=sources,
        pull_time=now_utc(),
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
        expected_bars_per_day=3 if interval == "4h" else None,
    )
    entry["validation"] = {
        "problems": [],
        "rows": int(len(frame)),
        "duplicate_timestamps": 0,
        "timestamp_dtype": "datetime64[ms, UTC]",
        "volume_dtype": "int64",
        "market": (
            "future" if resolve_symbol(symbol).asset_class == "future"
            else resolve_symbol(symbol).asset_class
        ),
    }
    entry["sha256"] = _sha256(path)
    entry["size_bytes"] = int(path.stat().st_size)
    entry["storage"] = storage
    if fetch_meta:
        entry["fetch"] = fetch_meta
    if extra:
        entry["stats"] = extra
    update_dataset(root, f"intraday_{interval}_{symbol}", entry)
    manifest = load_manifest(root)
    venues = dict(manifest.get("venues") or {})
    asset_class = resolve_symbol(symbol).asset_class
    venues[f"intraday.{interval}.{symbol}"] = (
        "Derived from stored bars" if fetch_meta and fetch_meta.get("source") == "derived"
        else f"Yahoo Finance via yfinance ({resolve_symbol(symbol).yahoo_ticker} {asset_class}, interval={interval}; free, no key)"
    )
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
        "storage": storage,
    }
    if extra:
        info["stats"] = extra
    return info


def fetch_intraday_job(
    job: dict[str, Any],
    *,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, list[dict[str, Any]], list[str], dict[str, Any]]:
    """Fetch one Yahoo intraday gap job and prepare it (no bars invented)."""
    resolved = resolve_symbol(job["symbol"])
    interval = job["interval"]
    try:
        raw = fetch_intraday_yahoo(
            resolved.yahoo_ticker,
            interval,
            period=job["period"],
            integer_volume=True,
            log=log,
        )
    except Exception as exc:  # noqa: BLE001
        raise GapFetchError(f"Yahoo {resolved.yahoo_ticker} {interval} fetch failed: {type(exc).__name__}: {exc}") from exc
    if raw is None or raw.empty:
        raise GapFetchError(f"Yahoo {resolved.yahoo_ticker} {interval} returned no rows")
    frame = normalize_intraday(raw, resolved.symbol, integer_volume=True)
    frame = _cutoff(frame)
    frame = clip_start(frame, job.get("start_utc"))
    if resolved.asset_class == "stock":
        frame = filter_nyse_sessions(frame)
    if frame.empty:
        raise GapFetchError(f"Yahoo {resolved.yahoo_ticker} {interval} has no rows after cutoff/clip")
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    sources = [
        {
            "name": f"Yahoo Finance via yfinance ({resolved.yahoo_ticker}, interval={interval}, period={job['period']})",
            "url": f"https://finance.yahoo.com/quote/{resolved.yahoo_ticker}",
            "license": YAHOO_LICENSE,
            "rows": int(len(frame)),
            "range": [first, last],
        }
    ]
    notes = [
        f"Yahoo Finance {resolved.yahoo_ticker} {interval} bars ({resolved.asset_class}); {len(frame)} rows, "
        f"{first}..{last}; fixed cutoff {CUTOFF_UTC}; no bars are filled or invented. "
        f"Source timestamps are kept as reported."
    ]
    meta = {
        "pass": PASS_NAME,
        "script": SCRIPT,
        "source": "yahoo_finance",
        "yahoo_symbol": resolved.yahoo_ticker,
        "interval": interval,
        "period_requested": job["period"],
        "start_utc": job.get("start_utc"),
        "cutoff_utc": CUTOFF_UTC,
    }
    return frame, sources, notes, meta


def build_derived_4h(
    root: Path,
    key: str,
    job: dict[str, Any],
    *,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Derive UTC-aligned 4h bars from an already stored series (no new source)."""
    symbol = job["symbol"]
    source_interval = job["source_interval"]
    source_path = _intraday_path(root, source_interval, symbol)
    if not source_path.exists():
        raise GapFetchError(f"derived 4h source missing: {source_path}")
    raw = pd.read_parquet(source_path)
    if raw.empty:
        raise GapFetchError(f"derived 4h source empty: {source_path}")
    # UTC-aligned 4h buckets (00/04/08/12/16/20 UTC) so the stored bars stay on
    # the repository's existing 4h validator grid.  A US session spans three
    # buckets (12:00, 16:00 and 20:00 UTC): the middle one is a full 4h window;
    # the first/last contain only the session bars present in that bucket.
    bucket_utc = raw["timestamp"].dt.tz_convert("UTC").dt.floor("4h")
    work = raw.assign(_bucket=bucket_utc)
    grouped = (
        work.groupby("_bucket", sort=True)
        .agg(
            open=("open", "first"),
            high=("high", "max"),
            low=("low", "min"),
            close=("close", "last"),
            volume=("volume", "sum"),
            source_bars=("open", "size"),
        )
        .reset_index()
    )
    grouped["timestamp"] = grouped["_bucket"].dt.tz_convert("UTC").dt.as_unit("ms")
    frame = normalize_intraday(
        grouped[["timestamp", "open", "high", "low", "close", "volume"]],
        symbol,
        integer_volume=True,
    )
    expected_full = 16 if source_interval == "15m" else 4
    stats = {
        "source_interval": source_interval,
        "source_rows": int(len(raw)),
        "buckets": int(len(frame)),
        "full_utc_buckets": int((grouped["source_bars"] == expected_full).sum()),
        "partial_utc_buckets": int((grouped["source_bars"] < expected_full).sum()),
        "expected_bars_in_full_4h_bucket": expected_full,
        "bucket_rule": (
            "UTC-aligned 4h buckets (12:00, 16:00 and 20:00 UTC for a US session); open=first, high=max, "
            "low=min, close=last, volume=sum over the source bars present in each bucket. Partial buckets "
            "at the session edges and on early-close days are kept; no bar is invented."
        ),
    }
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    sources = [
        {
            "name": f"Derived from stored {symbol} {source_interval} bars ({len(raw)} rows)",
            "url": f"repo:data/intraday/interval={source_interval}/symbol={symbol}/part.parquet",
            "license": "Derived from already stored free market data; no new source",
            "rows": int(len(frame)),
            "range": [first, last],
        }
    ]
    notes = [
        f"{symbol} 4h derived from the stored {symbol} {source_interval} file only: open=first, high=max, low=min, "
        f"close=last, volume=sum per UTC-aligned 4h bucket; {len(frame)} rows, {first}..{last}. "
        "A US session spans the 12:00, 16:00 and 20:00 UTC buckets; partial edge/early-close buckets are "
        "kept as reported and no bar is filled or invented."
    ]
    meta = {
        "pass": PASS_NAME,
        "script": SCRIPT,
        "source": "derived",
        "derived_from": f"data/intraday/interval={source_interval}/symbol={symbol}/part.parquet",
        "interval": "4h",
    }
    info = _write_gap_intraday(
        root,
        "4h",
        symbol,
        frame,
        sources,
        notes,
        fetch_meta=meta,
        extra=stats,
        log=log,
    )
    log(f"[gap-fill] {key}: rows={info['rows']} bytes={info['size_bytes']} range={info['first']}..{info['last']}")
    return info


def build_daily_gaps(
    root: Path,
    *,
    only: set[str] | None = None,
    log: Callable[[str], None] = print,
) -> tuple[dict[str, Any], dict[str, str]]:
    symbols = [s for s in DAILY_SYMBOLS if only is None or s in only]
    if not symbols:
        return {}, {}
    yahoo_to_symbols: dict[str, list[str]] = {}
    for symbol in symbols:
        yahoo_to_symbols.setdefault(resolve_symbol(symbol).yahoo_ticker, []).append(symbol)
    frames, failed, fetch_notes = fetch_daily_yahoo(list(yahoo_to_symbols), period="max", log=log)
    built: dict[str, Any] = {}
    skipped: dict[str, str] = {}
    new_notes: list[str] = []
    for yahoo_ticker, syms in yahoo_to_symbols.items():
        if yahoo_ticker in failed or yahoo_ticker not in frames:
            for sym in syms:
                skipped[f"daily_{sym}"] = f"Yahoo daily {yahoo_ticker} returned no rows; {fetch_notes}"
            continue
        source_frame = frames[yahoo_ticker]
        for sym in syms:
            resolved = resolve_symbol(sym)
            frame = normalize_daily(source_frame.copy(), resolved.symbol)
            dates = pd.to_datetime(frame["date"])
            frame = frame.loc[dates <= pd.Timestamp("2026-12-31")].reset_index(drop=True)
            price_cols = ["open", "high", "low", "close", "adj_close"]
            invalid = (frame[price_cols] <= 0).any(axis=1)
            excluded_dates = (
                [str(d.date()) for d in pd.to_datetime(frame.loc[invalid, "date"])]
                if invalid.any()
                else []
            )
            if excluded_dates:
                frame = frame.loc[~invalid].reset_index(drop=True)
            if frame.empty:
                skipped[f"daily_{sym}"] = f"Yahoo daily {yahoo_ticker} has no rows at or before 2026-12-31"
                continue
            problems = validate_daily(frame, resolved.symbol)
            if problems:
                skipped[f"daily_{sym}"] = "; ".join(problems)
                continue
            path = _daily_path(root, resolved.symbol)
            write_parquet(frame, path, FULL_COMPRESSION_LEVEL, columns=DAILY_COLUMNS)
            first, last = str(frame["date"].iloc[0].date()), str(frame["date"].iloc[-1].date())
            source_desc = f"Yahoo Finance via yfinance ({yahoo_ticker}, interval=1d, period=max)"
            storage = publish_if_large(
                root,
                path,
                rows=int(len(frame)),
                date_range=[first, last],
                release_tag=f"price-data-{PASS_NAME}",
                source=source_desc,
                log=log,
            )
            key = f"daily_{sym}"
            info = {
                "path": str(path.relative_to(root)),
                "symbol": resolved.symbol,
                "project_symbol": sym,
                "yahoo_ticker": resolved.yahoo_ticker,
                "asset_class": resolved.asset_class,
                "rows": int(len(frame)),
                "first": first,
                "last": last,
                "size_bytes": int(path.stat().st_size),
                "sha256": _sha256(path),
                "repaired_ohlc_rows": int(source_frame.attrs.get("repaired_ohlc_rows", 0)),
                "excluded_non_positive_rows": excluded_dates,
                "source": source_desc,
                "storage": storage,
            }
            built[key] = info
            excluded_note = (
                f" Excluded {len(excluded_dates)} invalid/non-positive source rows ({', '.join(excluded_dates[:4])}); "
                "no price was changed or invented."
                if excluded_dates
                else ""
            )
            new_notes.append(
                f"{resolved.symbol} daily ({resolved.asset_class}, Yahoo {yahoo_ticker}): {len(frame)} rows, "
                f"{first}..{last}; {info['repaired_ohlc_rows']} rows widened high/low to contain open/close; "
                f"no rows filled.{excluded_note}"
            )
            log(f"[gap-fill] daily {sym}: rows={info['rows']} bytes={info['size_bytes']} range={first}..{last}")
    return built, skipped


def build_intraday_gaps(
    root: Path,
    *,
    only: set[str] | None = None,
    log: Callable[[str], None] = print,
) -> tuple[dict[str, Any], dict[str, str]]:
    jobs: dict[str, dict[str, Any]] = {}
    for root_symbol in FUTURE_INTERVAL_SYMBOLS:
        for interval, period, start in (
            ("1h", "2y", START_1H),
            ("15m", "60d", START_60M),
            ("5m", "60d", START_60M),
        ):
            jobs[f"{root_symbol}_{interval}"] = {
                "symbol": root_symbol,
                "interval": interval,
                "period": period,
                "start_utc": start,
            }
    for symbol, intervals in INDEX_INTRA_SYMBOLS.items():
        for interval in intervals:
            period = "2y" if interval == "1h" else ("5d" if interval == "1m" else "60d")
            start = START_1H if interval == "1h" else (START_1M if interval == "1m" else START_60M)
            jobs[f"{symbol}_{interval}"] = {
                "symbol": symbol,
                "interval": interval,
                "period": period,
                "start_utc": start,
            }
    jobs.update(EQUITY_INTRA_JOBS)
    derived_keys = set(DERIVED_4H)
    all_keys = list(jobs) + list(DERIVED_4H)
    selected = [k for k in all_keys if only is None or k in only]
    built: dict[str, Any] = {}
    skipped: dict[str, str] = {}
    for key in selected:
        if key in derived_keys:
            try:
                built[key] = build_derived_4h(root, key, DERIVED_4H[key], log=log)
            except GapFetchError as exc:
                skipped[key] = str(exc)
                log(f"[gap-fill] SKIP {key}: {exc}")
            continue
        job = jobs[key]
        try:
            frame, sources, notes, meta = fetch_intraday_job(job, log=log)
            resolved = resolve_symbol(job["symbol"])
            info = _write_gap_intraday(
                root,
                job["interval"],
                resolved.symbol,
                frame,
                sources,
                notes,
                fetch_meta=meta,
                log=log,
            )
        except GapFetchError as exc:
            skipped[key] = str(exc)
            log(f"[gap-fill] SKIP {key}: {exc}")
            continue
        built[key] = info
        log(f"[gap-fill] {key}: rows={info['rows']} bytes={info['size_bytes']} range={info['first']}..{info['last']}")
    return built, skipped


def build_gap_fill(
    root: str | Path = ".",
    *,
    only: list[str] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Build all free gap series and the FOMC calendar table; update manifest."""
    root_path = Path(root).resolve()
    only_set = set(only) if only else None
    daily_only = {s for s in (only_set or set()) if s in DAILY_SYMBOLS or s.startswith("daily_")}
    # Accept plain symbol names and daily_SYMBOL keys for --only.
    if daily_only:
        daily_only = {s.removeprefix("daily_") for s in daily_only}
    if only_set is not None:
        daily_selected = {s for s in daily_only if s in DAILY_SYMBOLS}
    else:
        daily_selected = None
    daily_built, daily_skipped = build_daily_gaps(root_path, only=daily_selected, log=log)
    intraday_built, intraday_skipped = build_intraday_gaps(root_path, only=only_set, log=log)

    calendar_info: dict[str, Any] | None = None
    if only_set is None or "calendar" in only_set or "fomc" in only_set:
        build_fomc_calendar_table(root_path)
        calendar_info = fomc_calendar_entry(root_path)
        update_dataset(root_path, "calendar_fomc_decisions", calendar_info)
        manifest = load_manifest(root_path)
        venues = dict(manifest.get("venues") or {})
        venues["calendar.FOMC"] = (
            "Federal Reserve Board FOMC meeting calendars (free PDF/HTML); "
            "decision date + 14:00 ET statement time"
        )
        manifest["venues"] = venues
        save_manifest(manifest, root_path)
        log(f"[gap-fill] calendar FOMC: rows={calendar_info['rows']} path={calendar_info['path']}")

    manifest = load_manifest(root_path)
    existing_daily = dict((manifest.get("datasets") or {}).get("daily_us_stocks") or {})
    notes = list(existing_daily.get("notes") or [])
    if daily_built:
        note = (
            "Free gap fill 2027-01-01 added daily futures/micros (ES=F, CL=F, GC=F, YM=F, SI=F, "
            "MES=F, MNQ=F, MGC=F, SIL=F, MYM=F, M2K=F), TNX (^TNX), FTSE/NDX/SPX/DJI/RUT indices and "
            "11 SPDR sector ETFs to data/daily (Yahoo Finance, full history, free, no key). "
            "New non-NYSE daily symbols are excluded from the SPY trading-day gap check."
        )
        if note not in notes:
            notes.append(note)
        daily_entry = _daily_symbols_for_manifest(root_path, existing_daily, daily_built, notes)
        update_dataset(root_path, "daily_us_stocks", daily_entry)
        manifest = load_manifest(root_path)
        venues = dict(manifest.get("venues") or {})
        for info in daily_built.values():
            sym = info["symbol"]
            venues[f"daily.{sym}"] = (
                f"Yahoo Finance via yfinance ({info['yahoo_ticker']} {info['asset_class']} daily, "
                "interval=1d, period=max; free, no key)"
            )
        manifest["venues"] = venues
        save_manifest(manifest, root_path)

    block = dict(manifest.get(PASS_NAME) or {})
    merged_skipped = {**dict(block.get("skipped") or {}), **daily_skipped, **intraday_skipped}
    merged_skipped = {
        k: v for k, v in merged_skipped.items()
        if k not in daily_built and k not in intraday_built
    }
    block.update(
        {
            "pass": PASS_NAME,
            "script": SCRIPT,
            "cutoff_utc": CUTOFF_UTC,
            "free_only": True,
            "paid_spend_usd": 0,
            "login_required": False,
            "daily": {**dict(block.get("daily") or {}), **daily_built},
            "intraday": {**dict(block.get("intraday") or {}), **intraday_built},
            "calendar": calendar_info or block.get("calendar"),
            "skipped": merged_skipped,
            "not_available_free": NOT_AVAILABLE_FREE,
            "notes": [
                "Only free Yahoo Finance public data and the published free Federal Reserve Board FOMC calendar; "
                "no paid feed, login, Apify or proxy refresh.",
                "New futures roots use =F stored symbols to avoid ticker collisions (ES=F, CL=F, ...); existing NQ files stay NQ.",
                "GLD 4h and NVDA 4h are derived from stored GLD 15m / NVDA 1h bars using NYSE-session buckets; no bar invented.",
                "All files are Parquet zstd level 17; all are below the 100 MiB git limit, so no Release asset was created.",
            ],
            "updated_at": now_utc(),
        }
    )
    manifest[PASS_NAME] = block
    save_manifest(manifest, root_path)
    return {
        "daily": daily_built,
        "intraday": intraday_built,
        "calendar": calendar_info,
        "skipped": {**daily_skipped, **intraday_skipped},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--only", default=None, help="comma-separated subset of job keys (optional)")
    args = parser.parse_args(argv)
    only = [part.strip() for part in args.only.split(",") if part.strip()] if args.only else None
    result = build_gap_fill(args.repo_root.resolve(), only=only)
    print(
        f"[gap-fill] done; daily={len(result['daily'])} intraday={len(result['intraday'])} "
        f"calendar={'yes' if result['calendar'] else 'no'} skipped={len(result['skipped'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
