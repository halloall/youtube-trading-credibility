"""Fetch newest 2 years of 1-hour bars for equity/ETF tickers used by done specs.

The primary source is Yahoo Finance through yfinance (``interval="1h"``,
``period="2y"``), the same keyless source and client already used for daily
cross-checks and for the IWM 1-hour file. A raw Yahoo 1-hour pull fails the
strict sanity checks: it has missing bars, missing sessions and zero-volume
bars. Missing or zero-volume 1-hour timestamps are therefore filled from the
two free public routes already used by this repository:

1. HF ``syncster-data/historical-market-data`` 1m bars resampled to 1h NYSE
   regular-session bars (license ``other``; derived 1h bars only, raw 1m bars
   are read in memory and never copied to the repository). This is the same
   gap-fill route used for the IWM 1h file.
2. Yahoo Finance 5m bars aggregated to 1h NYSE regular-session buckets for
   the recent remainder after the syncster history ends.

Yahoo 1h bars with positive volume win on overlapping timestamps. Fill bars
only replace missing or zero-volume timestamps. No bar is interpolated or
invented.

The builder selects the symbols used by the 147 done specs (status ``done`` in
``data/backtest/summary.json``, fallback: ``status: ready`` specs), takes only
equity/ETF tickers, skips symbols that already have a stored 1h file, and
enforces a hard cap of at most :data:`MAX_NEW_SYMBOLS` new symbols per pass.
Each new file covers only the newest 2 years (timestamps at or after the last
bar minus 2 calendar years). Files are validated before and after writing;
a file that fails is deleted and recorded with its reasons. The builder is
re-runnable: a second run with the same symbols writes no files and does not
touch the manifest.
"""

from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
from typing import Any, Callable

import exchange_calendars as xc
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests
import yaml

from .manifest import (
    load_manifest,
    manifest_path,
    now_utc,
    save_manifest,
    update_dataset,
)
from .retry import with_retries
from .sources.yahoo import fetch_intraday_yahoo
from .storage import FULL_COMPRESSION_LEVEL, INTRADAY_COLUMNS, write_parquet
from .summarize import scan_intraday
from .validate import validate_intraday

MAX_NEW_SYMBOLS = 40
HISTORY_YEARS = 2
YAHOO_INTERVAL = "1h"
YAHOO_PERIOD = "2y"
YAHOO_FILL_INTERVAL = "5m"
YAHOO_FILL_PERIOD = "60d"
EXPECTED_BARS_PER_FULL_DAY = 7
CALENDAR_NAME = "XNYS"
NY_TZ = "America/New_York"
PASS_NAME = "equity_1h_done_specs_2026-12-31"

SYNCSTER_1M_URL = (
    "https://huggingface.co/datasets/syncster-data/historical-market-data/"
    "resolve/main/data/stocks/1m/{first}/{symbol}.parquet"
)
SYNCSTER_LICENSE = (
    "other (HF syncster-data/historical-market-data); "
    "derived 1h bars only, raw 1m bars not copied"
)
# Intraday daily close vs stored split-adjusted daily close. A split changes
# the ratio by at least 20% (5:4 split); 5% catches split mismatches while
# allowing small differences between the last 1h close and the daily close.
SPLIT_ADJ_MAX_REL_DIFF = 0.05

# Daily series that are indices, FX or another non-equity instrument.
NON_EQUITY_SYMBOLS = frozenset({"XRP", "DXY", "EURUSD", "VIX", "VIX3M"})

# Symbols with a 1h path collision or another explicit skip reason.
SKIP_SYMBOL_REASONS = {
    "CL": (
        "ticker collision: stored 1h symbol=CL is WTI crude oil futures "
        "(CL=F), not Colgate-Palmolive equity; the 1h path is not overwritten"
    ),
}

EXPECTED_1H_ARROW_SCHEMA = [
    ("timestamp", "timestamp[ms, tz=UTC]"),
    ("open", "double"),
    ("high", "double"),
    ("low", "double"),
    ("close", "double"),
    ("volume", "int64"),
    ("symbol", "string"),
]


class Equity1hError(RuntimeError):
    """Raised when a 1-hour equity fetch or build cannot continue."""


class YahooFetchError(Equity1hError):
    """Raised when the primary Yahoo 1-hour fetch fails."""


class SourceRefusedError(Equity1hError):
    """Raised when the free source refuses the GitHub Actions runner."""


def _intraday_path(root: Path, interval: str, symbol: str) -> Path:
    return root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def _daily_path(root: Path, symbol: str) -> Path:
    return root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"


def _calendar() -> xc.ExchangeCalendar:
    return xc.get_calendar(CALENDAR_NAME)


def _iso(ts: Any) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").isoformat()


def _empty_bars() -> pd.DataFrame:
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


def _finalize_bars(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    if df is None or df.empty:
        return _empty_bars()
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).dt.as_unit("ms")
    for col in ("open", "high", "low", "close"):
        out[col] = pd.to_numeric(out[col], errors="raise").astype("float64")
    out["volume"] = pd.to_numeric(out["volume"], errors="raise").round().astype("int64")
    out["symbol"] = str(symbol)
    out = out.sort_values("timestamp").reset_index(drop=True)
    return out[INTRADAY_COLUMNS]


# ---------------------------------------------------------------------------
# Done-spec universe, exclusions and cap
# ---------------------------------------------------------------------------


def done_spec_ids(root: str | Path) -> list[str]:
    """Claim ids of the done specs (summary status ``done``; fallback ready)."""
    root_path = Path(root)
    summary_path = root_path / "data" / "backtest" / "summary.json"
    ids: list[str] = []
    if summary_path.exists():
        try:
            summary = json.loads(summary_path.read_text())
            rows = summary.get("specs") or summary.get("rows") or []
            ids = [
                str(row["claim_id"])
                for row in rows
                if row.get("status") == "done" and row.get("claim_id")
            ]
        except (OSError, ValueError, TypeError):
            ids = []
    if not ids:
        specs_dir = root_path / "specs"
        if specs_dir.exists():
            for path in sorted(specs_dir.glob("*.yaml")):
                try:
                    doc = yaml.safe_load(path.read_text()) or {}
                except (OSError, yaml.YAMLError):
                    continue
                if doc.get("status") == "ready":
                    ids.append(path.stem)
    return ids


def done_spec_assets(root: str | Path) -> dict[str, list[str]]:
    """Map each asset leg used by done specs to its done claim ids."""
    root_path = Path(root)
    assets: dict[str, list[str]] = {}
    for claim_id in done_spec_ids(root_path):
        path = root_path / "specs" / f"{claim_id}.yaml"
        if not path.exists():
            continue
        try:
            doc = yaml.safe_load(path.read_text()) or {}
        except (OSError, yaml.YAMLError):
            continue
        asset = str(doc.get("asset") or "").strip().upper()
        if not asset:
            continue
        for leg in asset.split("/"):
            leg = leg.strip().upper()
            if leg:
                assets.setdefault(leg, []).append(claim_id)
    return assets


def _skip_reason(root: Path, symbol: str) -> str | None:
    if symbol in SKIP_SYMBOL_REASONS:
        return SKIP_SYMBOL_REASONS[symbol]
    if symbol in NON_EQUITY_SYMBOLS:
        return "not an equity/ETF (index/FX/crypto daily series)"
    if symbol.endswith("-USD"):
        return "not an equity/ETF (crypto pair)"
    if not _daily_path(root, symbol).exists():
        return "no stored daily file for validation and split-adjustment check"
    return None


def plan_equity_1h(
    root: str | Path = ".",
    *,
    symbols: list[str] | None = None,
    max_new: int = MAX_NEW_SYMBOLS,
) -> dict[str, Any]:
    """Select new equity/ETF 1h symbols, apply exclusions and the hard cap."""
    root_path = Path(root)
    asset_claims = done_spec_assets(root_path)
    candidates = (
        sorted({str(s).strip().upper() for s in symbols if str(s).strip()})
        if symbols
        else sorted(asset_claims)
    )
    limit = max(0, min(int(max_new), MAX_NEW_SYMBOLS))
    skipped: dict[str, str] = {}
    skipped_existing: list[str] = []
    eligible: list[str] = []
    for symbol in candidates:
        reason = _skip_reason(root_path, symbol)
        if reason is not None:
            skipped[symbol] = reason
            continue
        if _intraday_path(root_path, "1h", symbol).exists():
            skipped_existing.append(symbol)
            continue
        eligible.append(symbol)
    return {
        "done_spec_count": len(done_spec_ids(root_path)),
        "universe_assets": sorted(asset_claims),
        "candidates": candidates,
        "eligible": eligible,
        "selected": eligible[:limit],
        "cap_skipped": eligible[limit:],
        "skipped_existing": skipped_existing,
        "skipped": skipped,
        "max_new": limit,
        "hard_cap": MAX_NEW_SYMBOLS,
        "history_years": HISTORY_YEARS,
        "explicit_symbols": bool(symbols),
    }


# ---------------------------------------------------------------------------
# Free public sources
# ---------------------------------------------------------------------------


def is_source_refusal(error: BaseException) -> bool:
    """True when an error looks like a source refusing the Actions runner."""
    text = f"{type(error).__name__}: {error}".lower()
    tokens = (
        "401",
        "403",
        "429",
        "unauthorized",
        "forbidden",
        "too many requests",
        "rate limit",
        "999",
    )
    return any(token in text for token in tokens)


def fetch_yahoo_1h(symbol: str, log: Callable[[str], None] = print) -> pd.DataFrame:
    """Primary newest-2-years 1h pull from Yahoo Finance (no API key)."""
    try:
        df = fetch_intraday_yahoo(
            symbol,
            YAHOO_INTERVAL,
            period=YAHOO_PERIOD,
            integer_volume=True,
            log=log,
        )
    except Exception as exc:  # noqa: BLE001 - keep the failure text for refusal checks
        raise YahooFetchError(f"Yahoo Finance 1h {symbol} failed: {exc!r}") from exc
    if df is None or df.empty:
        raise YahooFetchError(f"Yahoo Finance returned no 1h rows for {symbol}")
    return df


def _syncster_url(symbol: str) -> str:
    return SYNCSTER_1M_URL.format(first=symbol[0], symbol=symbol)


def _derive_syncster_1h(raw: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Resample HF syncster 1m rows to 1h NYSE regular-session bars."""
    required = {"ts", "open", "high", "low", "close", "volume"}
    missing = sorted(required - set(raw.columns))
    if missing:
        raise Equity1hError(f"syncster 1m {symbol}: missing columns {missing}")
    out = raw[["ts", "open", "high", "low", "close", "volume"]].copy()
    out["ts"] = pd.to_datetime(out["ts"], utc=True, errors="coerce")
    for col in ("open", "high", "low", "close", "volume"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out = out.dropna(subset=["ts", "open", "high", "low", "close", "volume"])
    out = out.sort_values("ts").drop_duplicates("ts", keep="last")
    local = out["ts"].dt.tz_convert(NY_TZ)
    start = pd.Timestamp("09:30").time()
    end = pd.Timestamp("16:00").time()
    session_time = (local.dt.time >= start) & (local.dt.time < end)
    out = out.loc[session_time].copy()
    local = local.loc[session_time]
    if out.empty:
        return _empty_bars()
    bucket_local = (local - pd.Timedelta(minutes=30)).dt.floor("h") + pd.Timedelta(minutes=30)
    out["bucket"] = bucket_local.dt.tz_convert("UTC")
    local_day = bucket_local.dt.tz_convert(NY_TZ).dt.normalize().dt.tz_localize(None)
    first_day = local_day.min().date()
    last_day = local_day.max().date()
    cal = _calendar()
    sessions = pd.DatetimeIndex(cal.sessions_in_range(pd.Timestamp(first_day), pd.Timestamp(last_day)))
    session_days = pd.DatetimeIndex(sessions)
    out = out.loc[local_day.isin(session_days)]
    if out.empty:
        return _empty_bars()
    bars = (
        out.groupby("bucket", sort=True)
        .agg(
            open=("open", "first"),
            high=("high", "max"),
            low=("low", "min"),
            close=("close", "last"),
            volume=("volume", "sum"),
        )
        .reset_index()
    )
    bounds: dict[pd.Timestamp, tuple[pd.Timestamp, pd.Timestamp]] = {}
    for session in sessions:
        day = pd.Timestamp(session.date())
        bounds[day] = (cal.session_open(session), cal.session_close(session))
    keep: list[bool] = []
    for bucket in bars["bucket"]:
        day = pd.Timestamp(bucket.tz_convert(NY_TZ).date())
        pair = bounds.get(day)
        keep.append(bool(pair is not None and pair[0] <= bucket < pair[1]))
    bars = bars.loc[keep].copy()
    if bars.empty:
        return _empty_bars()
    bars["timestamp"] = pd.to_datetime(bars["bucket"], utc=True).dt.as_unit("ms")
    return _finalize_bars(bars, symbol)


def fetch_syncster_1h(symbol: str, log: Callable[[str], None] = print) -> pd.DataFrame:
    """Download HF syncster 1m in memory and return derived 1h fill bars."""
    url = _syncster_url(symbol)
    headers = {"User-Agent": "youtube-trading-credibility-equity-1h/1.0"}

    class _SyncsterMissing(Exception):
        pass

    def job() -> bytes:
        response = requests.get(url, headers=headers, timeout=180)
        if response.status_code == 404:
            raise _SyncsterMissing(f"no syncster 1m file at {url}")
        response.raise_for_status()
        return response.content

    try:
        content = with_retries(job, attempts=3, what=f"syncster 1m {symbol}", log=log)
    except Exception as exc:  # noqa: BLE001 - record the reason for dropped symbols
        if isinstance(exc.__cause__, _SyncsterMissing):
            raise Equity1hError(f"no syncster 1m file for {symbol}") from exc
        raise Equity1hError(f"syncster 1m download failed for {symbol}: {exc!r}") from exc
    try:
        raw = pd.read_parquet(io.BytesIO(content))
    except Exception as exc:  # noqa: BLE001
        raise Equity1hError(f"syncster 1m parquet read failed for {symbol}: {exc!r}") from exc
    return _derive_syncster_1h(raw, symbol)


def _aggregate_yahoo_5m(raw: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Aggregate Yahoo 5m rows to 1h NYSE buckets, requiring complete buckets."""
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = sorted(required - set(raw.columns))
    if missing:
        raise Equity1hError(f"Yahoo 5m {symbol}: missing columns {missing}")
    out = raw.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True, errors="raise")
    for col in ("open", "high", "low", "close", "volume"):
        out[col] = pd.to_numeric(out[col], errors="raise")
    local = out["timestamp"].dt.tz_convert(NY_TZ)
    bucket_local = (local - pd.Timedelta(minutes=30)).dt.floor("h") + pd.Timedelta(minutes=30)
    out["bucket"] = bucket_local.dt.tz_convert("UTC")
    day_naive = bucket_local.dt.tz_convert(NY_TZ).dt.normalize().dt.tz_localize(None)
    first_day = local.min().date()
    last_day = local.max().date()
    cal = _calendar()
    sessions = pd.DatetimeIndex(cal.sessions_in_range(pd.Timestamp(first_day), pd.Timestamp(last_day)))
    out = out.loc[day_naive.isin(pd.DatetimeIndex(sessions))]
    if out.empty:
        return _empty_bars()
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
    for session in sessions:
        day = pd.Timestamp(session.date())
        bounds[day] = (cal.session_open(session), cal.session_close(session))
    keep: list[bool] = []
    partial_early_close = 0
    for row in grouped.itertuples(index=False):
        bucket = row.bucket
        day = pd.Timestamp(bucket.tz_convert(NY_TZ).date())
        pair = bounds.get(day)
        if pair is None or bucket < pair[0] or bucket >= pair[1]:
            keep.append(False)
            continue
        end = min(bucket + pd.Timedelta(hours=1), pair[1])
        expected = int((end - bucket) / pd.Timedelta(minutes=5))
        count = int(row.count)
        if count == expected:
            keep.append(True)
            continue
        # Yahoo 5m truncates the early-close session at 12:45 ET for some
        # NYSE-listed symbols (4 of 6 5m bars). The final bucket of an
        # early-close session is accepted when at least 4 of 6 bars exist;
        # partial buckets on normal sessions are always rejected.
        early_close = (pair[1] - pair[0]) < pd.Timedelta(hours=6, minutes=30)
        is_final_bucket = bucket + pd.Timedelta(hours=1) >= pair[1]
        if early_close and is_final_bucket and count >= 4:
            keep.append(True)
            partial_early_close += 1
        else:
            keep.append(False)
    grouped = grouped.loc[keep].copy()
    if grouped.empty:
        return _empty_bars()
    grouped["timestamp"] = pd.to_datetime(grouped["bucket"], utc=True).dt.as_unit("ms")
    out = _finalize_bars(grouped, symbol)
    out.attrs["partial_early_close_buckets"] = int(partial_early_close)
    return out


def fetch_yahoo_5m_1h(symbol: str, log: Callable[[str], None] = print) -> pd.DataFrame:
    """Yahoo 5m recent pull aggregated to complete 1h NYSE buckets."""
    try:
        raw = fetch_intraday_yahoo(
            symbol,
            YAHOO_FILL_INTERVAL,
            period=YAHOO_FILL_PERIOD,
            integer_volume=True,
            log=log,
        )
    except Exception as exc:  # noqa: BLE001
        raise Equity1hError(f"Yahoo 5m {symbol} failed: {exc!r}") from exc
    if raw is None or raw.empty:
        raise Equity1hError(f"Yahoo returned no 5m rows for {symbol}")
    return _aggregate_yahoo_5m(raw, symbol)


# ---------------------------------------------------------------------------
# Windows, grid and merging
# ---------------------------------------------------------------------------


def _trim_partial_session_edges(df: pd.DataFrame, cal: xc.ExchangeCalendar) -> pd.DataFrame:
    """Drop an incomplete first or last session at the window edges only."""
    if df is None or df.empty:
        return _empty_bars()
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).dt.as_unit("ms")
    out = out.sort_values("timestamp").reset_index(drop=True)
    now = pd.Timestamp.now(tz="UTC")
    while not out.empty:
        first_ts = out["timestamp"].iloc[0]
        first_day = first_ts.tz_convert(NY_TZ).date()
        session_open = cal.session_open(pd.Timestamp(first_day))
        if first_ts > session_open:
            out = out.loc[out["timestamp"].dt.tz_convert(NY_TZ).dt.date != first_day].reset_index(drop=True)
        else:
            break
    if not out.empty:
        last_ts = out["timestamp"].iloc[-1]
        last_day = last_ts.tz_convert(NY_TZ).date()
        session_close = cal.session_close(pd.Timestamp(last_day))
        last_expected = session_close - pd.Timedelta(hours=1)
        if last_ts < last_expected or last_ts + pd.Timedelta(hours=1) > now:
            out = out.loc[out["timestamp"].dt.tz_convert(NY_TZ).dt.date != last_day].reset_index(drop=True)
    return out


def expected_nyse_1h_grid(
    start_date: Any,
    end_date: Any,
    cal: xc.ExchangeCalendar | None = None,
) -> pd.DatetimeIndex:
    """Expected 1h bar starts on the XNYS regular-session grid (UTC, ms)."""
    calendar = cal or _calendar()
    sessions = pd.DatetimeIndex(
        calendar.sessions_in_range(pd.Timestamp(start_date), pd.Timestamp(end_date))
    )
    stamps: list[pd.Timestamp] = []
    for session in sessions:
        stamps.extend(
            pd.date_range(
                calendar.session_open(session),
                calendar.session_close(session),
                freq="1h",
                inclusive="left",
            ).tolist()
        )
    if not stamps:
        return pd.DatetimeIndex([], tz="UTC").as_unit("ms")
    grid = pd.DatetimeIndex(stamps)
    if grid.tz is None:
        grid = grid.tz_localize("UTC")
    return grid.tz_convert("UTC").as_unit("ms")


def _select_fill_rows(
    bars: pd.DataFrame,
    timestamps: list[pd.Timestamp],
    symbol: str,
) -> pd.DataFrame:
    if not timestamps or bars is None or bars.empty:
        return _empty_bars()
    indexed = bars.copy()
    indexed["timestamp"] = pd.to_datetime(indexed["timestamp"], utc=True).dt.as_unit("ms")
    indexed = indexed.set_index("timestamp").sort_index()
    indexed = indexed[~indexed.index.duplicated(keep="last")]
    chosen = [
        ts
        for ts in timestamps
        if ts in indexed.index
        and pd.notna(pd.to_numeric(indexed.at[ts, "volume"], errors="coerce"))
        and float(indexed.at[ts, "volume"]) > 0
    ]
    if not chosen:
        return _empty_bars()
    part = indexed.loc[chosen].reset_index()
    return _finalize_bars(part, symbol)


def build_symbol_frame(
    root: str | Path,
    symbol: str,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Fetch and merge one symbol's newest-2-years 1h frame (no file write)."""
    root_path = Path(root)
    sym = str(symbol).upper()
    cal = _calendar()
    yahoo_raw = fetch_yahoo_1h(sym, log=log)
    raw_min = yahoo_raw["timestamp"].min()
    raw_max = yahoo_raw["timestamp"].max()
    yahoo = _trim_partial_session_edges(yahoo_raw, cal)
    if yahoo.empty:
        raise Equity1hError(f"{sym}: no Yahoo 1h bars remain after trimming edge sessions")
    last_ts = yahoo["timestamp"].max()
    cutoff = last_ts - pd.DateOffset(years=HISTORY_YEARS)
    yahoo = yahoo.loc[yahoo["timestamp"] >= cutoff].reset_index(drop=True)
    if yahoo.empty:
        raise Equity1hError(f"{sym}: no Yahoo 1h bars inside the newest {HISTORY_YEARS} years")
    first_day = yahoo["timestamp"].min().tz_convert(NY_TZ).date()
    last_day = yahoo["timestamp"].max().tz_convert(NY_TZ).date()
    grid = expected_nyse_1h_grid(first_day, last_day, cal)

    yahoo = _finalize_bars(yahoo, sym)
    yahoo_volume = yahoo.set_index("timestamp")["volume"]
    yahoo_volume = yahoo_volume[~yahoo_volume.index.duplicated(keep="last")]
    missing_or_zero: list[pd.Timestamp] = []
    yahoo_zero_timestamps: set[pd.Timestamp] = set()
    for ts in grid:
        if ts not in yahoo_volume.index:
            missing_or_zero.append(ts)
        elif float(yahoo_volume.at[ts]) <= 0:
            missing_or_zero.append(ts)
            yahoo_zero_timestamps.add(ts)

    fill_sync = _empty_bars()
    fill_5m = _empty_bars()
    sync_error: str | None = None
    y5_error: str | None = None
    sync_attempted = bool(missing_or_zero)
    y5_attempted = False
    y5_partial_early_close = 0
    remaining = list(missing_or_zero)

    if remaining:
        try:
            sync_bars = fetch_syncster_1h(sym, log=log)
            if sync_bars is not None and not sync_bars.empty:
                sync_bars = sync_bars.copy()
                sync_bars["timestamp"] = pd.to_datetime(sync_bars["timestamp"], utc=True).dt.as_unit("ms")
                sync_bars = sync_bars.loc[
                    (sync_bars["timestamp"] >= cutoff) & (sync_bars["timestamp"] <= last_ts)
                ].reset_index(drop=True)
            fill_sync = _select_fill_rows(sync_bars, remaining, sym)
        except Exception as exc:  # noqa: BLE001 - recorded in metadata and manifest
            sync_error = f"{type(exc).__name__}: {exc}"
            log(f"[equity 1h {sym}] syncster fill unavailable: {sync_error}")
        filled_sync = set(fill_sync["timestamp"]) if not fill_sync.empty else set()
        remaining = [ts for ts in remaining if ts not in filled_sync]

    if remaining:
        y5_attempted = True
        try:
            y5_bars = fetch_yahoo_5m_1h(sym, log=log)
            y5_partial_early_close = int(
                getattr(y5_bars, "attrs", {}).get("partial_early_close_buckets", 0)
            )
            fill_5m = _select_fill_rows(y5_bars, remaining, sym)
        except Exception as exc:  # noqa: BLE001
            y5_error = f"{type(exc).__name__}: {exc}"
            log(f"[equity 1h {sym}] Yahoo 5m fill unavailable: {y5_error}")
        filled_5m = set(fill_5m["timestamp"]) if not fill_5m.empty else set()
        remaining = [ts for ts in remaining if ts not in filled_5m]

    fill_timestamps = set()
    if not fill_sync.empty:
        fill_timestamps.update(pd.DatetimeIndex(fill_sync["timestamp"]))
    if not fill_5m.empty:
        fill_timestamps.update(pd.DatetimeIndex(fill_5m["timestamp"]))
    # Drop a Yahoo zero-volume bar only when a positive-volume fill replaced it.
    replaced_zero = yahoo_zero_timestamps & fill_timestamps
    primary = yahoo.loc[~yahoo["timestamp"].isin(replaced_zero)].reset_index(drop=True)
    parts = [primary]
    if not fill_sync.empty:
        parts.append(fill_sync)
    if not fill_5m.empty:
        parts.append(fill_5m)
    final = pd.concat(parts, ignore_index=True)
    final = final.sort_values("timestamp").reset_index(drop=True)
    final = final[INTRADAY_COLUMNS]
    final["timestamp"] = pd.to_datetime(final["timestamp"], utc=True).dt.as_unit("ms")
    final["symbol"] = final["symbol"].astype("string")

    final_ts = pd.DatetimeIndex(final["timestamp"])
    grid_missing = grid.difference(final_ts)
    off_grid = final_ts.difference(grid)

    def _fill_range(frame: pd.DataFrame) -> list[str] | None:
        if frame is None or frame.empty:
            return None
        return [_iso(frame["timestamp"].min()), _iso(frame["timestamp"].max())]

    meta: dict[str, Any] = {
        "symbol": sym,
        "rows": int(len(final)),
        "first_bar": _iso(final["timestamp"].iloc[0]) if len(final) else None,
        "last_bar": _iso(final["timestamp"].iloc[-1]) if len(final) else None,
        "first_session": str(first_day),
        "last_session": str(last_day),
        "history_years": HISTORY_YEARS,
        "cutoff": cutoff.isoformat(),
        "yahoo": {
            "fetched_rows": int(len(yahoo_raw)),
            "fetched_range": [_iso(raw_min), _iso(raw_max)],
            "rows_in_window": int(len(yahoo)),
            "used_rows": int(len(primary)),
            "zero_volume_rows_replaced": int(len(replaced_zero)),
        },
        "syncster": {
            "attempted": sync_attempted,
            "fill_rows": int(len(fill_sync)),
            "range": _fill_range(fill_sync),
            "error": sync_error,
        },
        "yahoo_5m": {
            "attempted": y5_attempted,
            "fill_rows": int(len(fill_5m)),
            "range": _fill_range(fill_5m),
            "partial_early_close_buckets": int(y5_partial_early_close),
            "error": y5_error,
        },
        "grid": {
            "expected_rows": int(len(grid)),
            "missing_bars_after_fill": int(len(grid_missing)),
            "missing_examples": [_iso(ts) for ts in grid_missing[:5]],
            "off_grid_bars": int(len(off_grid)),
        },
        "bars_from_source": {
            "yahoo_1h": int(len(primary)),
            "syncster_1h_fill": int(len(fill_sync)),
            "yahoo_5m_fill": int(len(fill_5m)),
        },
    }
    return final, meta


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _grid_stats(
    df: pd.DataFrame,
    calendar_name: str = CALENDAR_NAME,
) -> dict[str, Any]:
    ts = pd.to_datetime(df["timestamp"], utc=True).dt.as_unit("ms")
    local_dates = ts.dt.tz_convert(NY_TZ).dt.normalize().dt.tz_localize(None)
    first_day = local_dates.min().date()
    last_day = local_dates.max().date()
    cal = xc.get_calendar(calendar_name)
    first_session = cal.first_session.date()
    last_session = cal.last_session.date()
    stats: dict[str, Any] = {
        "calendar": calendar_name,
        "first_session": str(first_day),
        "last_session": str(last_day),
        "outside_calendar_range": bool(first_day < first_session or last_day > last_session),
        "expected_bars": 0,
        "missing_bars": 0,
        "missing_sessions": 0,
        "missing_examples": [],
        "off_grid_bars": 0,
        "off_grid_examples": [],
    }
    if stats["outside_calendar_range"]:
        return stats
    sessions = pd.DatetimeIndex(
        cal.sessions_in_range(pd.Timestamp(first_day), pd.Timestamp(last_day))
    )
    grid = expected_nyse_1h_grid(first_day, last_day, cal)
    ts_index = pd.DatetimeIndex(ts)
    missing = grid.difference(ts_index)
    off_grid = ts_index.difference(grid)
    present_dates = set(ts.dt.tz_convert(NY_TZ).dt.date)
    missing_sessions = [str(session.date()) for session in sessions if session.date() not in present_dates]
    stats.update(
        {
            "expected_bars": int(len(grid)),
            "missing_bars": int(len(missing)),
            "missing_sessions": int(len(missing_sessions)),
            "missing_examples": [_iso(ts_value) for ts_value in missing[:5]],
            "off_grid_bars": int(len(off_grid)),
            "off_grid_examples": [_iso(ts_value) for ts_value in off_grid[:5]],
        }
    )
    return stats


def split_adjusted_stats(df: pd.DataFrame, daily: pd.DataFrame) -> dict[str, Any]:
    """Compare intraday daily closes with stored split-adjusted daily closes."""
    ts = pd.to_datetime(df["timestamp"], utc=True)
    day = ts.dt.tz_convert(NY_TZ).dt.date
    last_close = df.assign(_day=day).groupby("_day", sort=True)["close"].last()
    d = daily.copy()
    if "date" not in d.columns or "close" not in d.columns:
        return {
            "days_checked": 0,
            "median_abs_rel_diff": None,
            "max_abs_rel_diff": None,
            "days_over_1pct": 0,
            "tolerance": SPLIT_ADJ_MAX_REL_DIFF,
            "worst_date": None,
            "error": "daily frame must have date and close columns",
        }
    d["_day"] = pd.to_datetime(d["date"]).dt.date
    d["close"] = pd.to_numeric(d["close"], errors="coerce")
    d = d.dropna(subset=["_day", "close"])
    daily_close = d.groupby("_day", sort=True)["close"].last()
    common = last_close.index.intersection(daily_close.index)
    if len(common) == 0:
        return {
            "days_checked": 0,
            "median_abs_rel_diff": None,
            "max_abs_rel_diff": None,
            "days_over_1pct": 0,
            "tolerance": SPLIT_ADJ_MAX_REL_DIFF,
            "worst_date": None,
            "error": "no overlapping dates with stored daily closes",
        }
    ratio = last_close.loc[common].astype(float) / daily_close.loc[common].astype(float)
    rel = (ratio - 1.0).abs()
    worst_date = max(rel.index, key=lambda key: float(rel.loc[key]))
    return {
        "days_checked": int(len(common)),
        "median_abs_rel_diff": float(rel.median()),
        "max_abs_rel_diff": float(rel.max()),
        "days_over_1pct": int((rel > 0.01).sum()),
        "tolerance": SPLIT_ADJ_MAX_REL_DIFF,
        "worst_date": str(worst_date),
        "error": None,
    }


def validate_equity_1h_frame(
    df: pd.DataFrame,
    symbol: str | None = None,
    *,
    daily: pd.DataFrame | None = None,
    calendar_name: str = CALENDAR_NAME,
) -> list[str]:
    """Return validation problems for one 1h equity frame; [] means valid.

    Checks: existing intraday sanity checks (duplicates, order, OHLC, nulls,
    single symbol), exact columns/order, expected dtypes (same as QQQ/SPY 1h),
    no zero-volume bars, complete XNYS 1h grid with no gaps or off-grid bars,
    and (when ``daily`` is given) split-adjusted prices via the stored daily
    close overlap.
    """
    if df is None or df.empty:
        return [f"{symbol or 'frame'}: empty frame"]
    label = str(symbol) if symbol is not None else str(df.get("symbol", pd.Series(["1h"])).iloc[0])
    missing = [col for col in INTRADAY_COLUMNS if col not in df.columns]
    if missing:
        return [f"{label}: missing columns {missing}"]
    problems = list(validate_intraday(df, label))
    if list(df.columns) != INTRADAY_COLUMNS:
        problems.append(
            f"{label}: columns/order {list(df.columns)} differ from QQQ/SPY 1h schema {INTRADAY_COLUMNS}"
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
        actual = str(df[col].dtype)
        if actual != expected:
            problems.append(f"{label}: {col} dtype {actual}, expected {expected}")
    symbol_dtype = str(df["symbol"].dtype)
    if symbol_dtype not in ("str", "string"):
        problems.append(f"{label}: symbol dtype {symbol_dtype}, expected string")
    if symbol is not None:
        values = set(df["symbol"].astype(str).unique())
        if values != {str(symbol)}:
            problems.append(f"{label}: symbol values {sorted(values)} do not match requested {symbol}")
    try:
        zero_volume = int((pd.to_numeric(df["volume"], errors="coerce") <= 0).sum())
    except Exception:  # noqa: BLE001 - already reported by intraday validation
        zero_volume = 0
    if zero_volume:
        problems.append(f"{label}: {zero_volume} zero-volume bars")
    try:
        stats = _grid_stats(df, calendar_name)
        if stats["outside_calendar_range"]:
            problems.append(
                f"{label}: dates {stats['first_session']}..{stats['last_session']} "
                f"outside {calendar_name} calendar range"
            )
        if stats["missing_bars"]:
            problems.append(
                f"{label}: {stats['missing_bars']} missing bars on the {calendar_name} 1h grid "
                f"({stats['missing_sessions']} missing session(s)); "
                f"first examples {stats['missing_examples']}"
            )
        if stats["off_grid_bars"]:
            problems.append(
                f"{label}: {stats['off_grid_bars']} bars off the {calendar_name} 1h grid; "
                f"first examples {stats['off_grid_examples']}"
            )
    except Exception as exc:  # noqa: BLE001
        problems.append(f"{label}: calendar grid check failed: {exc!r}")
    if daily is not None:
        split_stats = split_adjusted_stats(df, daily)
        if split_stats["error"]:
            problems.append(f"{label}: split-adjusted price check failed: {split_stats['error']}")
        elif split_stats["max_abs_rel_diff"] > split_stats["tolerance"]:
            problems.append(
                f"{label}: split-adjusted prices do not match stored daily closes: "
                f"max relative difference {split_stats['max_abs_rel_diff']:.2%} on "
                f"{split_stats['worst_date']} exceeds {split_stats['tolerance']:.0%}"
            )
    return problems


def reference_1h_arrow_schema(root: str | Path) -> list[tuple[str, str]]:
    root_path = Path(root)
    for name in ("QQQ", "SPY", "IWM"):
        path = _intraday_path(root_path, "1h", name)
        if path.exists():
            schema = pq.read_schema(path)
            return [(field.name, str(field.type)) for field in schema]
    return list(EXPECTED_1H_ARROW_SCHEMA)


def validate_equity_1h_file(
    path: str | Path,
    symbol: str,
    root: str | Path = ".",
    *,
    daily: pd.DataFrame | None = None,
) -> list[str]:
    """Read a stored 1h file and check schema, dtypes, grid, volume and splits."""
    file_path = Path(path)
    root_path = Path(root)
    label = str(symbol)
    if not file_path.exists():
        return [f"{label}: file does not exist: {file_path}"]
    try:
        schema = pq.read_schema(file_path)
        actual_schema = [(field.name, str(field.type)) for field in schema]
        expected_schema = reference_1h_arrow_schema(root_path)
        problems: list[str] = []
        if actual_schema != expected_schema:
            problems.append(
                f"{label}: Parquet schema {actual_schema} differs from QQQ/SPY 1h schema {expected_schema}"
            )
        frame = pd.read_parquet(file_path)
    except Exception as exc:  # noqa: BLE001
        return [f"{label}: cannot read Parquet file: {exc!r}"]
    if daily is None:
        daily_path = _daily_path(root_path, symbol)
        if daily_path.exists():
            try:
                daily = pd.read_parquet(daily_path)
            except Exception as exc:  # noqa: BLE001
                problems.append(f"{label}: cannot read stored daily file: {exc!r}")
        else:
            problems.append(f"{label}: missing stored daily file for split-adjusted check")
    problems.extend(validate_equity_1h_frame(frame, symbol, daily=daily))
    return problems


def equity_1h_quality_report(
    df: pd.DataFrame,
    symbol: str | None = None,
    *,
    daily: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Compact metrics recorded in the manifest after validation passes."""
    ts = pd.to_datetime(df["timestamp"], utc=True)
    grid = _grid_stats(df)
    report: dict[str, Any] = {
        "rows": int(len(df)),
        "duplicate_timestamps": int(ts.duplicated().sum()),
        "zero_volume_bars": int((pd.to_numeric(df["volume"], errors="coerce") <= 0).sum()),
        "expected_nyse_1h_bars": grid["expected_bars"],
        "missing_bars_on_nyse_1h_grid": grid["missing_bars"],
        "missing_sessions": grid["missing_sessions"],
        "off_grid_bars": grid["off_grid_bars"],
    }
    if daily is not None:
        split_stats = split_adjusted_stats(df, daily)
        report["split_adjustment_check"] = split_stats
    if symbol is not None:
        report["symbol"] = str(symbol)
    return report


# ---------------------------------------------------------------------------
# File write, manifest and run loop
# ---------------------------------------------------------------------------


def _manifest_entry(
    root: Path,
    symbol: str,
    frame: pd.DataFrame,
    meta: dict[str, Any],
    daily: pd.DataFrame,
) -> tuple[dict[str, Any], list[str]]:
    yahoo = meta["yahoo"]
    syncster = meta["syncster"]
    yahoo_5m = meta["yahoo_5m"]
    sources: list[dict[str, Any]] = [
        {
            "name": f"Yahoo Finance via yfinance ({symbol}, interval=1h, period=2y)",
            "url": "https://query1.finance.yahoo.com/",
            "symbol": symbol,
            "interval": "1h",
            "period_requested": YAHOO_PERIOD,
            "rows": yahoo["fetched_rows"],
            "range": yahoo["fetched_range"],
            "rows_used": yahoo["used_rows"],
            "zero_volume_rows_replaced": yahoo["zero_volume_rows_replaced"],
        }
    ]
    failed_sources: list[str] = []
    if syncster["attempted"]:
        source = {
            "name": (
                f"HF syncster-data/historical-market-data {symbol} 1m resampled to "
                "1h NYSE regular-session bars (gap/zero-volume fill)"
            ),
            "url": _syncster_url(symbol),
            "license": SYNCSTER_LICENSE,
            "rows": syncster["fill_rows"],
            "range": syncster["range"],
            "note": "Raw 1m bars are read in memory for derivation and are not stored in git.",
        }
        if syncster["error"]:
            source["error"] = syncster["error"]
            failed_sources.append(f"syncster 1m gap fill: {syncster['error']}")
        if syncster["fill_rows"]:
            sources.append(source)
        elif syncster["error"]:
            sources.append(source)
    if yahoo_5m["attempted"]:
        source = {
            "name": (
                f"Yahoo Finance via yfinance ({symbol}, interval=5m, period=60d) "
                "aggregated to 1h NYSE regular-session bars (gap/zero-volume fill)"
            ),
            "url": "https://query1.finance.yahoo.com/",
            "symbol": symbol,
            "interval": "5m",
            "period_requested": YAHOO_FILL_PERIOD,
            "rows": yahoo_5m["fill_rows"],
            "range": yahoo_5m["range"],
            "partial_early_close_buckets": yahoo_5m["partial_early_close_buckets"],
            "note": (
                "Only complete 1h buckets are used, plus a shortened final early-close "
                "bucket when Yahoo 5m stops at 12:45 ET (4 of 6 5m bars, 40 of 60 minutes)."
            ),
        }
        if yahoo_5m["error"]:
            source["error"] = yahoo_5m["error"]
            failed_sources.append(f"Yahoo 5m gap fill: {yahoo_5m['error']}")
        if yahoo_5m["fill_rows"]:
            sources.append(source)
        elif yahoo_5m["error"]:
            sources.append(source)

    yahoo_zero = yahoo["zero_volume_rows_replaced"]
    sync_rows = syncster["fill_rows"]
    y5_rows = yahoo_5m["fill_rows"]
    quality = equity_1h_quality_report(frame, symbol, daily=daily)
    split_stats = quality.get("split_adjustment_check", {})
    max_diff = split_stats.get("max_abs_rel_diff")
    median_diff = split_stats.get("median_abs_rel_diff")
    notes = [
        (
            f"Newest {HISTORY_YEARS} years only: {meta['first_bar']} to {meta['last_bar']} "
            f"(window cutoff = last bar minus {HISTORY_YEARS} calendar years, "
            f"{meta['cutoff']}). Free public sources only; no API key and no paid data."
        ),
        (
            "Primary: Yahoo Finance 1h via yfinance (period=2y). Yahoo 1h bars with "
            "positive volume are kept. Missing or zero-volume 1h stamps were filled from "
            "HF syncster-data/historical-market-data 1m resampled to 1h NYSE "
            "regular-session bars (license other; derived 1h bars only, raw 1m bars not "
            "copied), then from Yahoo 5m aggregated to 1h for the recent remainder after "
            f"the syncster end. Filled bars: syncster {sync_rows}, Yahoo 5m {y5_rows}; "
            f"Yahoo zero-volume bars replaced: {yahoo_zero}. No bar was interpolated."
            + (
                f" On {yahoo_5m['partial_early_close_buckets']} early-close bar(s), Yahoo 5m "
                "stops at 12:45 ET; that 12:30 bar uses the 4 available 5m bars "
                "(40 of 60 minutes; no bars invented)."
                if yahoo_5m["partial_early_close_buckets"]
                else ""
            )
        ),
        (
            "Validation passed: no duplicate timestamps; complete XNYS 1h grid "
            "(7 bars per full session, 4 on early-close days); no zero-volume bars; "
            "columns and dtypes match the QQQ/SPY 1h files; intraday daily closes match "
            "stored split-adjusted daily closes "
            + (
                f"(max relative difference {max_diff:.2%}, median {median_diff:.2%}, "
                f"tolerance {SPLIT_ADJ_MAX_REL_DIFF:.0%})."
                if max_diff is not None and median_diff is not None
                else "(daily overlap check recorded)."
            )
        ),
    ]
    entry = scan_intraday(
        root,
        interval="1h",
        symbol=symbol,
        sources=sources,
        pull_time=now_utc(),
        failed=failed_sources,
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
        expected_bars_per_day=EXPECTED_BARS_PER_FULL_DAY,
    )
    entry["gaps_noted"]["note"] = (
        "Short days are NYSE early closes with 4 bars, complete for the shortened "
        "session; every full session has 7 bars. No missing bars on the NYSE 1h grid."
    )
    entry["fetch"] = {
        "pass": PASS_NAME,
        "builder": "src/marketdb/fetch_equity_1h.py",
        "primary_source": "Yahoo Finance via yfinance 1h, period=2y (no API key)",
        "history_window": {
            "years": HISTORY_YEARS,
            "cutoff": meta["cutoff"],
            "first_bar": meta["first_bar"],
            "last_bar": meta["last_bar"],
            "first_session": meta["first_session"],
            "last_session": meta["last_session"],
        },
        "fill_sources": ["HF syncster-data/historical-market-data 1m derived 1h", "Yahoo 5m aggregated to 1h"],
        "bars_from_source": meta["bars_from_source"],
        "bars_after_merge": int(len(frame)),
        "yahoo_5m_attempted": bool(yahoo_5m["attempted"]),
        "yahoo_5m_partial_early_close_buckets": int(yahoo_5m["partial_early_close_buckets"]),
        "syncster_attempted": bool(syncster["attempted"]),
        "zero_volume_rows_replaced": int(yahoo_zero),
        "raw_1m_stored_in_repo": False,
    }
    entry["validation"] = quality
    return entry, failed_sources


def _write_manifest_report(root: Path, report: dict[str, Any]) -> None:
    manifest = load_manifest(root)
    manifest["equity_1h_fetch"] = report
    save_manifest(manifest, root)
    path = manifest_path(root)
    path.write_text(json.dumps(json.loads(path.read_text()), indent=2) + "\n")


def _drop_symbol(
    root: Path,
    symbol: str,
    reasons: list[str],
    report: dict[str, Any],
    log: Callable[[str], None],
) -> None:
    out_path = _intraday_path(root, "1h", symbol)
    if out_path.exists():
        out_path.unlink()
    report["dropped"].append({"symbol": symbol, "reasons": reasons})
    log(f"[equity 1h {symbol}] DROPPED: {'; '.join(reasons)}")


def build_equity_1h(
    root: str | Path = ".",
    *,
    symbols: list[str] | None = None,
    max_new: int = MAX_NEW_SYMBOLS,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fetch, validate, store and register new equity/ETF 1h files."""
    root_path = Path(root)
    plan = plan_equity_1h(root_path, symbols=symbols, max_new=max_new)
    report: dict[str, Any] = {
        "pass": PASS_NAME,
        "started_at": now_utc(),
        "universe": {
            "source": "specs/*.yaml for data/backtest/summary.json status=done (fallback: status=ready specs)",
            "done_specs": int(plan["done_spec_count"]),
            "assets": plan["universe_assets"],
            "candidates": plan["candidates"],
            "explicit_symbols": plan["explicit_symbols"],
        },
        "hard_cap_new_symbols": MAX_NEW_SYMBOLS,
        "max_new_per_pass": int(plan["max_new"]),
        "history_years": HISTORY_YEARS,
        "primary_source": "Yahoo Finance via yfinance 1h, period=2y (no API key)",
        "fill_sources": [
            "HF syncster-data/historical-market-data 1m resampled to 1h NYSE regular-session bars (derived bars only, license other)",
            "Yahoo Finance 5m aggregated to complete 1h NYSE buckets (recent remainder)",
        ],
        "selected": list(plan["selected"]),
        "skipped_existing": list(plan["skipped_existing"]),
        "skipped": dict(plan["skipped"]),
        "cap_skipped": list(plan["cap_skipped"]),
        "new_files": [],
        "dropped": [],
    }
    log(
        f"[equity 1h] done_specs={plan['done_spec_count']} "
        f"candidates={len(plan['candidates'])} eligible={len(plan['eligible'])} "
        f"selected={len(plan['selected'])}/{plan['max_new']} (hard cap {MAX_NEW_SYMBOLS})"
    )
    if plan["skipped"]:
        log("[equity 1h] skipped: " + "; ".join(f"{sym} ({why})" for sym, why in plan["skipped"].items()))
    if plan["skipped_existing"]:
        log("[equity 1h] already stored 1h: " + ", ".join(plan["skipped_existing"]))
    if plan["cap_skipped"]:
        log("[equity 1h] over cap, not fetched this pass: " + ", ".join(plan["cap_skipped"]))
    if not plan["selected"]:
        log("[equity 1h] no new symbols to fetch; no files changed")
        return report

    yahoo_fetch_failures: list[tuple[str, Exception]] = []
    for symbol in plan["selected"]:
        try:
            frame, meta = build_symbol_frame(root_path, symbol, log=log)
        except YahooFetchError as exc:
            if is_source_refusal(exc):
                raise SourceRefusedError(
                    f"Yahoo Finance refused the GitHub Actions runner: {exc}"
                ) from exc
            yahoo_fetch_failures.append((symbol, exc))
            _drop_symbol(root_path, symbol, [f"Yahoo 1h fetch failed: {exc}"], report, log)
            continue
        except Exception as exc:  # noqa: BLE001 - e.g. syncster/5m fill or parsing error
            _drop_symbol(root_path, symbol, [f"build failed: {type(exc).__name__}: {exc}"], report, log)
            continue

        daily_path = _daily_path(root_path, symbol)
        try:
            daily = pd.read_parquet(daily_path)
        except Exception as exc:  # noqa: BLE001
            _drop_symbol(
                root_path,
                symbol,
                [f"cannot read stored daily file for split check: {exc!r}"],
                report,
                log,
            )
            continue

        problems = validate_equity_1h_frame(frame, symbol, daily=daily)
        if problems:
            _drop_symbol(root_path, symbol, problems, report, log)
            continue

        out_path = _intraday_path(root_path, "1h", symbol)
        try:
            write_parquet(frame, out_path, FULL_COMPRESSION_LEVEL)
        except Exception as exc:  # noqa: BLE001
            _drop_symbol(root_path, symbol, [f"Parquet write failed: {exc!r}"], report, log)
            continue
        file_problems = validate_equity_1h_file(out_path, symbol, root_path, daily=daily)
        if file_problems:
            _drop_symbol(root_path, symbol, file_problems, report, log)
            continue

        entry, failed_sources = _manifest_entry(root_path, symbol, frame, meta, daily)
        update_dataset(root_path, f"intraday_1h_{symbol}", entry)
        file_result = {
            "symbol": symbol,
            "path": str(out_path.relative_to(root_path)),
            "rows": int(len(frame)),
            "bytes": int(out_path.stat().st_size),
            "date_range": entry["date_range"],
            "bars_from_source": meta["bars_from_source"],
            "zero_volume_rows_replaced": meta["yahoo"]["zero_volume_rows_replaced"],
            "failed_sources": failed_sources,
        }
        report["new_files"].append(file_result)
        log(
            f"[equity 1h {symbol}] PASS rows={file_result['rows']} "
            f"range={entry['date_range'][0]}..{entry['date_range'][1]} "
            f"bytes={file_result['bytes']} yahoo={meta['yahoo']['used_rows']} "
            f"sync_fill={meta['syncster']['fill_rows']} "
            f"yahoo5m_fill={meta['yahoo_5m']['fill_rows']} "
            f"zero_replaced={meta['yahoo']['zero_volume_rows_replaced']}"
        )

    if not report["new_files"] and yahoo_fetch_failures:
        first_symbol, first_error = yahoo_fetch_failures[0]
        raise SourceRefusedError(
            "Yahoo Finance returned no data for any requested symbol on this runner "
            f"(first failure {first_symbol}: {first_error})"
        )

    if report["new_files"] or report["dropped"]:
        report["completed_at"] = now_utc()
        report["new_symbols"] = [item["symbol"] for item in report["new_files"]]
        _write_manifest_report(root_path, report)
    log(
        f"[equity 1h] done: new={len(report['new_files'])} dropped={len(report['dropped'])} "
        f"skipped_existing={len(plan['skipped_existing'])} cap_skipped={len(plan['cap_skipped'])}"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=repo_root)
    parser.add_argument(
        "--symbols",
        nargs="+",
        help="Explicit symbols to fetch (default: equity/ETF tickers used by done specs)",
    )
    parser.add_argument(
        "--max-new",
        type=int,
        default=MAX_NEW_SYMBOLS,
        help=f"Maximum new symbols this pass; hard-capped at {MAX_NEW_SYMBOLS}",
    )
    args = parser.parse_args(argv)
    try:
        report = build_equity_1h(
            args.repo_root.resolve(),
            symbols=args.symbols,
            max_new=args.max_new,
        )
    except SourceRefusedError as exc:
        print(f"[equity 1h] ERROR: {exc}. Stopping; no data was committed.")
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
