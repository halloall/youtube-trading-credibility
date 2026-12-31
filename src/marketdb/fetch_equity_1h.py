"""Fetch newest 2 years of 1-hour bars for ranked equity/ETF tickers.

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

The builder has no total symbol cap and no per-symbol row cap. A run fetches
every eligible stored daily equity/ETF symbol that has no 1h file yet (or the
explicit ``symbols`` given). The optional ``max_new`` argument is only a
per-run batch size for splitting a large pull into several runs; it defaults
to ``None`` (no limit, fetch all remaining symbols). Candidates are ranked by:

1. number of ``specs/*.yaml`` files naming the ticker (``asset``, pair legs
   split; all statuses), then
2. number of claims naming the ticker in ``data/claims/index.jsonl``
   (``assets`` or ``rules_normalised.asset``), then
3. ticker name (tie-break only).

Each new file covers the free Yahoo Finance 1h window: the newest 2 years
(timestamps at or after the last bar minus 2 calendar years), or all available
bars inside that window when free-source history is shorter (new listing or
ticker change). That 2-year window is the source limit, not a data-volume cap.
Files are validated before and after writing; a file that fails is deleted and
recorded with its reasons. The builder is re-runnable: symbols that already
have a stored 1h file are skipped, so a second run is a no-op when none remain.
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

# No total symbol cap and no per-symbol row cap. The optional per-run batch
# size (``max_new``) defaults to None: fetch all remaining symbols in one run.
# Safety guards against runaway API use in one run: one Yahoo request at a
# time, bounded retries (3 attempts, max 30 s backoff), request timeouts
# (30-180 s), and one syncster download per symbol only when a gap needs it.
PASS_NAME = "equity_1h_full_universe_2026_12_31"
HISTORY_YEARS = 2
YAHOO_INTERVAL = "1h"
YAHOO_PERIOD = "2y"
YAHOO_FILL_INTERVAL = "5m"
YAHOO_FILL_PERIOD = "60d"
YAHOO_FILL_30M_INTERVAL = "30m"
YAHOO_FILL_30M_PERIOD = "60d"
EXPECTED_BARS_PER_FULL_DAY = 7
CALENDAR_NAME = "XNYS"
NY_TZ = "America/New_York"
EARLY_CLOSE_NORMAL_BAR_MINUTES = 60
EARLY_CLOSE_BAR_MINUTES = 30
EXPECTED_5M_BARS_PER_HOUR = 12
EXPECTED_5M_BARS_PER_EARLY_CLOSE_BAR = 6
PARTIAL_EARLY_CLOSE_MIN_5M_BARS = 4
EARLY_CLOSE_SOURCE_NOTE = (
    "Only complete 1h buckets are used: 12 of 12 5m bars on a full session. "
    "On an XNYS early close (13:00 ET close), the final 12:30 ET bar is a "
    "30-minute bar (12:30-13:00 ET, 6 of 6 5m bars). When Yahoo 5m stops at "
    "12:45 ET, that 12:30 ET bar has only 4 of 6 5m bars = 20 of 30 minutes; "
    "it is kept as a marked partial early-close bar. No bar is invented."
)
PARTIAL_EARLY_CLOSE_COST = (
    "On an XNYS early close the 12:30 ET bar covers 12:30-13:00 ET (30 minutes, "
    "not 60). In the partial case Yahoo 5m stops after the 12:45 ET bar, so the "
    "bar uses 4 of 6 5m bars = 20 of 30 minutes and misses the last 10 minutes "
    "(12:50-13:00 ET). Its high, low, close and volume cover only 12:30-12:50 ET. "
    "The close is not the 13:00 ET close and volume misses the last 10 minutes. "
    "No bar is invented."
)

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
# Spec/claim ranked universe, exclusions and cap
# ---------------------------------------------------------------------------


def _daily_symbols(root: Path) -> list[str]:
    base = root / "data" / "daily"
    if not base.exists():
        return []
    return sorted(
        p.name.split("=", 1)[1]
        for p in base.glob("ticker=*")
        if (p / "part.parquet").exists()
    )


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


def spec_asset_counts(root: str | Path) -> tuple[dict[str, dict[str, int]], int]:
    """Count specs naming each asset leg, by status. Returns (counts, specs total)."""
    root_path = Path(root)
    specs_dir = root_path / "specs"
    counts: dict[str, dict[str, int]] = {}
    total = 0
    if not specs_dir.exists():
        return counts, total
    for path in sorted(specs_dir.glob("*.yaml")):
        total += 1
        try:
            doc = yaml.safe_load(path.read_text()) or {}
        except (OSError, yaml.YAMLError):
            continue
        asset = str(doc.get("asset") or "").strip().upper()
        if not asset:
            continue
        legs = {
            leg.strip().upper()
            for leg in asset.replace(" ", "").split("/")
            if leg.strip()
        }
        status = str(doc.get("status") or "").strip().lower()
        for leg in sorted(legs):
            row = counts.setdefault(
                leg,
                {
                    "spec_count": 0,
                    "done_spec_count": 0,
                    "blocked_spec_count": 0,
                    "no_signal_spec_count": 0,
                },
            )
            row["spec_count"] += 1
            if status == "ready":
                row["done_spec_count"] += 1
            elif status == "blocked":
                row["blocked_spec_count"] += 1
            elif status == "no_signal":
                row["no_signal_spec_count"] += 1
    return counts, total


def claim_asset_counts(
    root: str | Path,
) -> tuple[dict[str, dict[str, int]], int, int]:
    """Count claims naming each asset ticker in data/claims/index.jsonl."""
    root_path = Path(root)
    index_path = root_path / "data" / "claims" / "index.jsonl"
    counts: dict[str, dict[str, int]] = {}
    total = 0
    with_assets = 0
    if not index_path.exists():
        return counts, total, with_assets
    with index_path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                claim = json.loads(line)
            except ValueError:
                continue
            total += 1
            assets: set[str] = set()
            for item in claim.get("assets") or []:
                if isinstance(item, str):
                    assets.add(item.strip().upper())
                elif isinstance(item, dict):
                    for key in ("ticker", "symbol", "asset"):
                        if item.get(key):
                            assets.add(str(item[key]).strip().upper())
            rules = claim.get("rules_normalised")
            raw_asset = rules.get("asset") if isinstance(rules, dict) else None
            if raw_asset:
                for leg in str(raw_asset).replace("/", " ").replace(",", " ").split():
                    assets.add(leg.strip().upper())
            assets = {a for a in assets if a}
            if assets:
                with_assets += 1
            entry = claim.get("entry_rule") or (
                isinstance(rules, dict) and rules.get("entry_blocks")
            )
            exit_rule = claim.get("exit_rule") or (
                isinstance(rules, dict) and rules.get("exit_blocks")
            )
            for asset in assets:
                row = counts.setdefault(
                    asset,
                    {"claim_count": 0, "claims_with_entry_and_exit": 0},
                )
                row["claim_count"] += 1
                if entry and exit_rule:
                    row["claims_with_entry_and_exit"] += 1
    return counts, total, with_assets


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
    max_new: int | None = None,
) -> dict[str, Any]:
    """Rank eligible equity/ETF 1h symbols; optional max_new limits one run."""
    root_path = Path(root)
    spec_counts, specs_total = spec_asset_counts(root_path)
    claim_counts, claims_total, claims_with_assets = claim_asset_counts(root_path)

    def _row(symbol: str) -> dict[str, Any]:
        s = spec_counts.get(symbol, {})
        c = claim_counts.get(symbol, {})
        return {
            "symbol": symbol,
            "spec_count": int(s.get("spec_count", 0)),
            "done_spec_count": int(s.get("done_spec_count", 0)),
            "blocked_spec_count": int(s.get("blocked_spec_count", 0)),
            "no_signal_spec_count": int(s.get("no_signal_spec_count", 0)),
            "claim_count": int(c.get("claim_count", 0)),
            "claims_with_entry_and_exit": int(c.get("claims_with_entry_and_exit", 0)),
        }

    if symbols:
        candidates: list[str] = []
        seen: set[str] = set()
        for raw in symbols:
            sym = str(raw).strip().upper()
            if sym and sym not in seen:
                seen.add(sym)
                candidates.append(sym)
        ranked = False
    else:
        candidates = _daily_symbols(root_path)
        ranked = True

    skipped: dict[str, str] = {}
    skipped_existing: list[str] = []
    eligible: list[dict[str, Any]] = []
    for symbol in candidates:
        reason = _skip_reason(root_path, symbol)
        if reason is not None:
            skipped[symbol] = reason
            continue
        if _intraday_path(root_path, "1h", symbol).exists():
            skipped_existing.append(symbol)
            continue
        eligible.append(_row(symbol))
    if ranked:
        eligible.sort(
            key=lambda row: (-row["spec_count"], -row["claim_count"], row["symbol"])
        )
    for index, row in enumerate(eligible, start=1):
        row["rank"] = index
    limit = len(eligible) if max_new is None else max(0, min(int(max_new), len(eligible)))
    selected_rows = eligible[:limit]
    batch_skipped_rows = eligible[limit:]
    return {
        "specs_total": specs_total,
        "done_spec_count": len(done_spec_ids(root_path)),
        "claims_total": claims_total,
        "claims_with_assets": claims_with_assets,
        "daily_symbols": len(_daily_symbols(root_path)),
        "candidate_count": len(eligible),
        "candidates": [row["symbol"] for row in eligible],
        "eligible": [row["symbol"] for row in eligible],
        "ranking": eligible,
        "ranking_top": eligible[:40],
        "selected": [row["symbol"] for row in selected_rows],
        "batch_skipped": [row["symbol"] for row in batch_skipped_rows],
        "skipped_existing": skipped_existing,
        "skipped": skipped,
        "max_new": limit,
        "per_run_batch_limit": None if max_new is None else int(max_new),
        "remaining_after_this_run": len(batch_skipped_rows),
        "history_years": HISTORY_YEARS,
        "explicit_symbols": bool(symbols),
        "ranking_rule": (
            "stored daily equity/ETF symbols without a 1h file, sorted by "
            "(-spec_count in specs/*.yaml all statuses, -claim_count in "
            "data/claims/index.jsonl assets/rules_normalised.asset, ticker)"
        ),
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
    cal = _calendar()
    # Some syncster 1m files start before the XNYS calendar range (e.g. NFLX
    # starts in 2003, XNYS starts in 2007). Clamp to the calendar range; rows
    # outside it are filtered out below.
    first_day = max(local_day.min().date(), cal.first_session.date())
    last_day = min(local_day.max().date(), cal.last_session.date())
    if first_day > last_day:
        return _empty_bars()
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
    early_close_bars: list[dict[str, Any]] = []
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
        early_close = (pair[1] - pair[0]) < pd.Timedelta(hours=6, minutes=30)
        is_final_bucket = bucket + pd.Timedelta(hours=1) >= pair[1]
        accepted = count == expected
        partial = False
        # Yahoo 5m truncates the early-close session at 12:45 ET for some
        # symbols: the final 12:30 ET early-close bar is 30 minutes (6 5m
        # bars), and the partial case has 4 of 6 bars (20 of 30 minutes).
        # Only that final early-close bucket may be partial.
        if (
            not accepted
            and early_close
            and is_final_bucket
            and count >= PARTIAL_EARLY_CLOSE_MIN_5M_BARS
        ):
            accepted = True
            partial = True
            partial_early_close += 1
        keep.append(accepted)
        if accepted and early_close and is_final_bucket:
            minutes_expected = int((end - bucket) / pd.Timedelta(minutes=1))
            minutes_covered = count * 5
            covered_end = bucket + pd.Timedelta(minutes=minutes_covered)
            bar_local = bucket.tz_convert(NY_TZ)
            end_local = end.tz_convert(NY_TZ)
            covered_local = covered_end.tz_convert(NY_TZ)
            early_close_bars.append(
                {
                    "session_date": str(day.date()),
                    "bar_start_utc": _iso(bucket),
                    "bar_start_et": bar_local.isoformat(),
                    "bar_end_et": end_local.isoformat(),
                    "bars_5m_used": count,
                    "bars_5m_expected": expected,
                    "minutes_covered": int(minutes_covered),
                    "minutes_expected": int(minutes_expected),
                    "minutes_missing": int(max(0, minutes_expected - minutes_covered)),
                    "covered_end_et": covered_local.isoformat(),
                    "missing_window_et": (
                        f"{covered_local.strftime('%H:%M')}-{end_local.strftime('%H:%M')}"
                        if minutes_covered < minutes_expected
                        else None
                    ),
                    "partial": bool(partial),
                }
            )
    grouped = grouped.loc[keep].copy()
    if grouped.empty:
        return _empty_bars()
    grouped["timestamp"] = pd.to_datetime(grouped["bucket"], utc=True).dt.as_unit("ms")
    out = _finalize_bars(grouped, symbol)
    out.attrs["partial_early_close_buckets"] = int(partial_early_close)
    out.attrs["early_close_1230_bars"] = early_close_bars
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


def _aggregate_yahoo_30m(raw: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Aggregate Yahoo 30m rows to complete 1h NYSE buckets (last resort fill).

    A normal bucket needs two 30m bars (60 minutes). On an XNYS early close the
    final 12:30 ET bucket is 30 minutes and needs its one 30m bar. Buckets that
    are not complete are dropped, never invented.
    """
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = sorted(required - set(raw.columns))
    if missing:
        raise Equity1hError(f"Yahoo 30m {symbol}: missing columns {missing}")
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
    for row in grouped.itertuples(index=False):
        bucket = row.bucket
        day = pd.Timestamp(bucket.tz_convert(NY_TZ).date())
        pair = bounds.get(day)
        if pair is None or bucket < pair[0] or bucket >= pair[1]:
            keep.append(False)
            continue
        end = min(bucket + pd.Timedelta(hours=1), pair[1])
        expected = int((end - bucket) / pd.Timedelta(minutes=30))
        keep.append(int(row.count) == expected)
    grouped = grouped.loc[keep].copy()
    if grouped.empty:
        return _empty_bars()
    grouped["timestamp"] = pd.to_datetime(grouped["bucket"], utc=True).dt.as_unit("ms")
    return _finalize_bars(grouped, symbol)


def fetch_yahoo_30m_1h(symbol: str, log: Callable[[str], None] = print) -> pd.DataFrame:
    """Yahoo 30m recent pull aggregated to complete 1h NYSE buckets."""
    try:
        raw = fetch_intraday_yahoo(
            symbol,
            YAHOO_FILL_30M_INTERVAL,
            period=YAHOO_FILL_30M_PERIOD,
            integer_volume=True,
            log=log,
        )
    except Exception as exc:  # noqa: BLE001
        raise Equity1hError(f"Yahoo 30m {symbol} failed: {exc!r}") from exc
    if raw is None or raw.empty:
        raise Equity1hError(f"Yahoo returned no 30m rows for {symbol}")
    return _aggregate_yahoo_30m(raw, symbol)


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
    cutoff_local = cutoff.tz_convert(NY_TZ)
    sessions_after_cutoff = pd.DatetimeIndex(
        cal.sessions_in_range(
            pd.Timestamp(cutoff_local.date()) + pd.Timedelta(days=1),
            pd.Timestamp(last_day),
        )
    )
    expected_first_day = (
        sessions_after_cutoff[0].date() if len(sessions_after_cutoff) else first_day
    )
    history_note: str | None = None
    if (
        first_day > expected_first_day
        and (pd.Timestamp(first_day) - pd.Timestamp(expected_first_day)).days > 7
    ):
        history_note = (
            f"Free-source 1h history starts {first_day}, later than the newest-2-year "
            f"window start {expected_first_day} (new listing or ticker history start). "
            "All available bars inside the window are stored; no earlier history was added."
        )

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
    fill_30m = _empty_bars()
    sync_error: str | None = None
    y5_error: str | None = None
    y30_error: str | None = None
    sync_attempted = bool(missing_or_zero)
    y5_attempted = False
    y30_attempted = False
    y5_partial_early_close = 0
    y5_partial_details: list[dict[str, Any]] = []
    y5_early_close_bars: list[dict[str, Any]] = []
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
            y5_attrs = getattr(y5_bars, "attrs", {}) or {}
            y5_all_early = list(y5_attrs.get("early_close_1230_bars") or [])
            fill_5m = _select_fill_rows(y5_bars, remaining, sym)
            used_ts = (
                set(pd.DatetimeIndex(fill_5m["timestamp"]))
                if not fill_5m.empty
                else set()
            )
            y5_early_close_bars = [
                detail
                for detail in y5_all_early
                if pd.Timestamp(detail["bar_start_utc"]) in used_ts
            ]
            y5_partial_details = [
                detail for detail in y5_early_close_bars if detail.get("partial")
            ]
            y5_partial_early_close = len(y5_partial_details)
        except Exception as exc:  # noqa: BLE001
            y5_error = f"{type(exc).__name__}: {exc}"
            log(f"[equity 1h {sym}] Yahoo 5m fill unavailable: {y5_error}")
        filled_5m = set(fill_5m["timestamp"]) if not fill_5m.empty else set()
        remaining = [ts for ts in remaining if ts not in filled_5m]

    if remaining:
        y30_attempted = True
        try:
            y30_bars = fetch_yahoo_30m_1h(sym, log=log)
            fill_30m = _select_fill_rows(y30_bars, remaining, sym)
        except Exception as exc:  # noqa: BLE001
            y30_error = f"{type(exc).__name__}: {exc}"
            log(f"[equity 1h {sym}] Yahoo 30m fill unavailable: {y30_error}")
        filled_30m = set(fill_30m["timestamp"]) if not fill_30m.empty else set()
        remaining = [ts for ts in remaining if ts not in filled_30m]

    fill_timestamps = set()
    if not fill_sync.empty:
        fill_timestamps.update(pd.DatetimeIndex(fill_sync["timestamp"]))
    if not fill_5m.empty:
        fill_timestamps.update(pd.DatetimeIndex(fill_5m["timestamp"]))
    if not fill_30m.empty:
        fill_timestamps.update(pd.DatetimeIndex(fill_30m["timestamp"]))
    # Drop a Yahoo zero-volume bar only when a positive-volume fill replaced it.
    replaced_zero = yahoo_zero_timestamps & fill_timestamps
    primary = yahoo.loc[~yahoo["timestamp"].isin(replaced_zero)].reset_index(drop=True)
    parts = [primary]
    if not fill_sync.empty:
        parts.append(fill_sync)
    if not fill_5m.empty:
        parts.append(fill_5m)
    if not fill_30m.empty:
        parts.append(fill_30m)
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
        "expected_first_session": str(expected_first_day),
        "history_note": history_note,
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
            "partial_early_close_details": y5_partial_details,
            "early_close_1230_bars": y5_early_close_bars,
            "error": y5_error,
        },
        "yahoo_30m": {
            "attempted": y30_attempted,
            "fill_rows": int(len(fill_30m)),
            "range": _fill_range(fill_30m),
            "error": y30_error,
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
            "yahoo_30m_fill": int(len(fill_30m)),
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


def _early_close_summary(
    details: list[dict[str, Any]],
    partial_count: int,
) -> dict[str, Any]:
    """Structured record for the early-close 12:30 ET bar and its partial case."""
    partial_sessions = sorted(
        {
            str(detail["session_date"])
            for detail in details
            if detail.get("partial") and detail.get("session_date")
        }
    )
    return {
        "rule": (
            "On a normal XNYS session the 12:30 ET bar covers 60 minutes "
            "(12:30-13:30 ET). On an XNYS early close (13:00 ET close) the final "
            "12:30 ET bar covers only 30 minutes (12:30-13:00 ET)."
        ),
        "normal_bar_minutes": EARLY_CLOSE_NORMAL_BAR_MINUTES,
        "early_close_bar_minutes": EARLY_CLOSE_BAR_MINUTES,
        "partial": bool(partial_count > 0),
        "partial_buckets": int(partial_count),
        "partial_sessions": partial_sessions,
        "bars_from_yahoo_5m": list(details),
        "cost": PARTIAL_EARLY_CLOSE_COST
        if partial_count
        else "No partial early-close 12:30 ET bar in this file.",
    }


def _refresh_early_close_manifest(manifest: dict[str, Any]) -> None:
    """Record the early-close 12:30 bar case for every stored equity 1h symbol."""
    datasets = manifest.get("datasets") or {}
    affected: dict[str, Any] = {}
    no_partial: list[str] = []
    for key, entry in datasets.items():
        if not isinstance(entry, dict):
            continue
        fetch = entry.get("fetch")
        if not isinstance(fetch, dict) or "yahoo_5m_partial_early_close_buckets" not in fetch:
            continue
        sym = str(entry.get("symbol") or str(key).removeprefix("intraday_1h_"))
        for source in entry.get("sources") or []:
            if isinstance(source, dict) and "partial_early_close_buckets" in source:
                source["note"] = EARLY_CLOSE_SOURCE_NOTE
        fixed_notes: list[str] = []
        for note in entry.get("notes") or []:
            if not isinstance(note, str):
                fixed_notes.append(note)
                continue
            note = note.replace(
                "On 2 early-close bar(s), Yahoo 5m stops at 12:45 ET; that 12:30 bar "
                "uses the 4 available 5m bars (40 of 60 minutes; no bars invented).",
                "On 2 early-close bar(s) (2026-11-27, 2026-12-24), Yahoo 5m stops at "
                "12:45 ET. The early-close 12:30 ET bar is 30 minutes long "
                "(12:30-13:00 ET), not 60. It uses 4 of 6 5m bars = 20 of 30 minutes "
                "and misses the last 10 minutes (12:50-13:00 ET). Its high, low, close "
                "and volume cover only 12:30-12:50 ET; no bar is invented.",
            )
            fixed_notes.append(note)
        entry["notes"] = fixed_notes
        count = int(fetch.get("yahoo_5m_partial_early_close_buckets") or 0)
        record = fetch.get("early_close_1230_bar")
        if not isinstance(record, dict):
            sessions: list[str] = []
            for source in entry.get("sources") or []:
                if isinstance(source, dict) and "partial_early_close_buckets" in source:
                    for value in source.get("range") or []:
                        try:
                            sessions.append(
                                str(pd.Timestamp(value).tz_convert(NY_TZ).date())
                            )
                        except (TypeError, ValueError):
                            continue
            details: list[dict[str, Any]] = []
            for session_date in sorted(set(sessions)):
                # Pass 1 early-close dates (2026-11-27, 2026-12-24) were EST:
                # 12:30 ET = 17:30Z; partial case had 4 of 6 5m bars.
                start = pd.Timestamp(f"{session_date}T17:30:00+00:00")
                start_et = start.tz_convert(NY_TZ)
                end_et = start_et + pd.Timedelta(minutes=EARLY_CLOSE_BAR_MINUTES)
                partial = count > 0
                bars_used = PARTIAL_EARLY_CLOSE_MIN_5M_BARS if partial else EXPECTED_5M_BARS_PER_EARLY_CLOSE_BAR
                minutes_covered = bars_used * 5
                covered_end = start_et + pd.Timedelta(minutes=minutes_covered)
                details.append(
                    {
                        "session_date": session_date,
                        "bar_start_utc": _iso(start),
                        "bar_start_et": start_et.isoformat(),
                        "bar_end_et": end_et.isoformat(),
                        "bars_5m_used": bars_used,
                        "bars_5m_expected": EXPECTED_5M_BARS_PER_EARLY_CLOSE_BAR,
                        "minutes_covered": minutes_covered,
                        "minutes_expected": EARLY_CLOSE_BAR_MINUTES,
                        "minutes_missing": EARLY_CLOSE_BAR_MINUTES - minutes_covered,
                        "covered_end_et": covered_end.isoformat(),
                        "missing_window_et": (
                            f"{covered_end.strftime('%H:%M')}-{end_et.strftime('%H:%M')}"
                            if minutes_covered < EARLY_CLOSE_BAR_MINUTES
                            else None
                        ),
                        "partial": partial,
                        "derived_from": "pass 1 manifest count and Yahoo 5m source range",
                    }
                )
            record = _early_close_summary(details, count)
            fetch["early_close_1230_bar"] = record
        if count > 0:
            affected[sym] = {
                "partial_buckets": count,
                "partial_sessions": record.get("partial_sessions", []),
                "bars_from_yahoo_5m": record.get("bars_from_yahoo_5m", []),
                "cost": PARTIAL_EARLY_CLOSE_COST,
            }
        else:
            no_partial.append(sym)
    manifest["equity_1h_early_close_1230"] = {
        "rule": (
            "On a normal XNYS session the 12:30 ET bar covers 60 minutes "
            "(12:30-13:30 ET). On an XNYS early close (13:00 ET close) the final "
            "12:30 ET bar is 30 minutes (12:30-13:00 ET)."
        ),
        "partial_case": {
            "when": "Yahoo 5m stops after the 12:45 ET bar on an early-close day",
            "bars_5m_used": PARTIAL_EARLY_CLOSE_MIN_5M_BARS,
            "bars_5m_expected": EXPECTED_5M_BARS_PER_EARLY_CLOSE_BAR,
            "minutes_covered": 20,
            "minutes_expected": EARLY_CLOSE_BAR_MINUTES,
            "minutes_missing": 10,
            "missing_window_et": "12:50-13:00",
            "cost": PARTIAL_EARLY_CLOSE_COST,
        },
        "affected_symbols": affected,
        "symbols_with_0_partial_buckets": sorted(set(no_partial)),
        "doc": "docs/equity-backtest.md",
    }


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
    yahoo_30m = meta["yahoo_30m"]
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
            "note": EARLY_CLOSE_SOURCE_NOTE,
        }
        if yahoo_5m["error"]:
            source["error"] = yahoo_5m["error"]
            failed_sources.append(f"Yahoo 5m gap fill: {yahoo_5m['error']}")
        if yahoo_5m["fill_rows"]:
            sources.append(source)
        elif yahoo_5m["error"]:
            sources.append(source)

    if yahoo_30m["attempted"]:
        source = {
            "name": (
                f"Yahoo Finance via yfinance ({symbol}, interval=30m, period=60d) "
                "aggregated to 1h NYSE regular-session bars (gap/zero-volume fill)"
            ),
            "url": "https://query1.finance.yahoo.com/",
            "symbol": symbol,
            "interval": "30m",
            "period_requested": YAHOO_FILL_30M_PERIOD,
            "rows": yahoo_30m["fill_rows"],
            "range": yahoo_30m["range"],
            "note": "Complete 1h buckets only: two 30m bars for a full hour, one 30m bar for the 30-minute early-close final bucket.",
        }
        if yahoo_30m["error"]:
            source["error"] = yahoo_30m["error"]
            failed_sources.append(f"Yahoo 30m gap fill: {yahoo_30m['error']}")
        if yahoo_30m["fill_rows"]:
            sources.append(source)
        elif yahoo_30m["error"]:
            sources.append(source)

    yahoo_zero = yahoo["zero_volume_rows_replaced"]
    sync_rows = syncster["fill_rows"]
    y5_rows = yahoo_5m["fill_rows"]
    y30_rows = yahoo_30m["fill_rows"]
    quality = equity_1h_quality_report(frame, symbol, daily=daily)
    split_stats = quality.get("split_adjustment_check", {})
    max_diff = split_stats.get("max_abs_rel_diff")
    median_diff = split_stats.get("median_abs_rel_diff")
    notes = [
        (
            f"Newest {HISTORY_YEARS} years only: {meta['first_bar']} to {meta['last_bar']} "
            f"(window cutoff = last bar minus {HISTORY_YEARS} calendar years, "
            f"{meta['cutoff']}). Free public sources only; no API key and no paid data."
            + (f" {meta['history_note']}" if meta.get("history_note") else "")
        ),
        (
            "Primary: Yahoo Finance 1h via yfinance (period=2y). Yahoo 1h bars with "
            "positive volume are kept. Missing or zero-volume 1h stamps were filled from "
            "HF syncster-data/historical-market-data 1m resampled to 1h NYSE "
            "regular-session bars (license other; derived 1h bars only, raw 1m bars not "
            "copied), then from Yahoo 5m aggregated to 1h for the recent remainder after "
            "the syncster end, then from Yahoo 30m aggregated to 1h (two 30m bars per full "
            f"hour, one 30m bar for the early-close final bucket). Filled bars: syncster {sync_rows}, "
            f"Yahoo 5m {y5_rows}, Yahoo 30m {y30_rows}; "
            f"Yahoo zero-volume bars replaced: {yahoo_zero}. No bar was interpolated."
            + (
                f" On {yahoo_5m['partial_early_close_buckets']} early-close bar(s) "
                "("
                + ", ".join(
                    sorted(
                        {
                            str(detail.get("session_date"))
                            for detail in yahoo_5m.get("partial_early_close_details", [])
                            if detail.get("session_date")
                        }
                    )
                )
                + "), Yahoo 5m stops at 12:45 ET. The early-close 12:30 ET bar is "
                "30 minutes long (12:30-13:00 ET), not 60. It uses 4 of 6 5m bars = "
                "20 of 30 minutes and misses the last 10 minutes (12:50-13:00 ET). "
                "Its high, low, close and volume cover only 12:30-12:50 ET; no bar "
                "is invented."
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
            "expected_first_session": meta.get("expected_first_session"),
            "first_bar": meta["first_bar"],
            "last_bar": meta["last_bar"],
            "first_session": meta["first_session"],
            "last_session": meta["last_session"],
            "shorter_than_window": bool(meta.get("history_note")),
            "note": meta.get("history_note")
            or "Full newest-2-year window available from the free routes.",
        },
        "fill_sources": ["HF syncster-data/historical-market-data 1m derived 1h", "Yahoo 5m aggregated to 1h", "Yahoo 30m aggregated to 1h"],
        "bars_from_source": meta["bars_from_source"],
        "bars_after_merge": int(len(frame)),
        "yahoo_5m_attempted": bool(yahoo_5m["attempted"]),
        "yahoo_30m_attempted": bool(yahoo_30m["attempted"]),
        "yahoo_5m_partial_early_close_buckets": int(yahoo_5m["partial_early_close_buckets"]),
        "early_close_1230_bar": _early_close_summary(
            yahoo_5m.get("early_close_1230_bars", []),
            int(yahoo_5m["partial_early_close_buckets"]),
        ),
        "syncster_attempted": bool(syncster["attempted"]),
        "zero_volume_rows_replaced": int(yahoo_zero),
        "raw_1m_stored_in_repo": False,
    }
    entry["validation"] = quality
    return entry, failed_sources


def _write_manifest_report(root: Path, report: dict[str, Any]) -> None:
    manifest = load_manifest(root)
    previous = manifest.get("equity_1h_fetch")
    if (
        isinstance(previous, dict)
        and previous.get("pass")
        and previous.get("pass") != report.get("pass")
    ):
        passes = manifest.get("equity_1h_fetch_passes")
        if not isinstance(passes, dict):
            passes = {}
        passes[str(previous["pass"])] = previous
        manifest["equity_1h_fetch_passes"] = passes
    elif (
        isinstance(previous, dict)
        and previous.get("pass") == report.get("pass")
        and previous.get("started_at")
        and previous.get("started_at") != report.get("started_at")
    ):
        runs = manifest.get("equity_1h_fetch_runs")
        if not isinstance(runs, list):
            runs = []
        seen = {
            item.get("started_at")
            for item in runs
            if isinstance(item, dict) and item.get("started_at")
        }
        if previous.get("started_at") not in seen:
            runs.append(
                {
                    key: previous.get(key)
                    for key in (
                        "pass",
                        "started_at",
                        "completed_at",
                        "caps",
                        "per_run_batch_limit",
                        "selected",
                        "new_symbols",
                        "new_files",
                        "dropped",
                    )
                    if key in previous
                }
            )
        manifest["equity_1h_fetch_runs"] = runs
    manifest["equity_1h_fetch"] = report
    _refresh_early_close_manifest(manifest)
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
    max_new: int | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fetch, validate, store and register new equity/ETF 1h files."""
    root_path = Path(root)
    plan = plan_equity_1h(root_path, symbols=symbols, max_new=max_new)
    report: dict[str, Any] = {
        "pass": PASS_NAME,
        "started_at": now_utc(),
        "universe": {
            "source": plan["ranking_rule"],
            "specs_total": int(plan["specs_total"]),
            "done_specs": int(plan["done_spec_count"]),
            "claims_total": int(plan["claims_total"]),
            "claims_with_assets": int(plan["claims_with_assets"]),
            "daily_symbols": int(plan["daily_symbols"]),
            "eligible": int(plan["candidate_count"]),
            "already_1h_symbols": len(plan["skipped_existing"]),
            "ranking_rule": plan["ranking_rule"],
            "ranking_top_40": plan["ranking_top"],
            "explicit_symbols": plan["explicit_symbols"],
        },
        "caps": {
            "total_symbol_cap": None,
            "per_symbol_row_cap": None,
            "per_run_batch_limit": plan["per_run_batch_limit"],
            "remaining_after_this_run": int(plan["remaining_after_this_run"]),
            "safety_guards": {
                "yahoo_1h_requests": "sequential, one symbol at a time",
                "retry_attempts": 3,
                "max_backoff_seconds": 30,
                "request_timeout_seconds": "30-180 (per request)",
                "syncster_downloads": "one 1m file per symbol, only when a gap or zero-volume bar needs fill",
                "binance_page_limit": 1000,
                "binance_workers": 8,
                "yahoo_daily_batch_size": 20,
            },
        },
        "history_years": HISTORY_YEARS,
        "history_window_note": "Newest 2 years is the free Yahoo Finance 1h window, not a data-volume cap.",
        "primary_source": "Yahoo Finance via yfinance 1h, period=2y (no API key)",
        "fill_sources": [
            "HF syncster-data/historical-market-data 1m resampled to 1h NYSE regular-session bars (derived bars only, license other)",
            "Yahoo Finance 5m aggregated to complete 1h NYSE buckets (recent remainder)",
        ],
        "selected": list(plan["selected"]),
        "skipped_existing": list(plan["skipped_existing"]),
        "skipped": dict(plan["skipped"]),
        "batch_skipped": list(plan["batch_skipped"]),
        "new_files": [],
        "dropped": [],
    }
    log(
        f"[equity 1h] pass={PASS_NAME} specs={plan['specs_total']} "
        f"done_specs={plan['done_spec_count']} claims={plan['claims_total']} "
        f"eligible={plan['candidate_count']} selected={len(plan['selected'])} "
        f"(per-run batch limit {plan['per_run_batch_limit']}; no total cap)"
    )
    if plan["skipped"]:
        log("[equity 1h] skipped: " + "; ".join(f"{sym} ({why})" for sym, why in plan["skipped"].items()))
    if plan["skipped_existing"]:
        log("[equity 1h] already stored 1h: " + ", ".join(plan["skipped_existing"]))
    if plan["batch_skipped"]:
        log("[equity 1h] left for later runs (per-run batch limit): " + ", ".join(plan["batch_skipped"]))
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
            "partial_early_close_buckets": int(
                meta["yahoo_5m"]["partial_early_close_buckets"]
            ),
            "history_note": meta.get("history_note"),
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

    report["caps"]["stored_this_run"] = len(report["new_files"])
    report["caps"]["remaining_after_this_run"] = len(plan["batch_skipped"])
    if report["new_files"] or report["dropped"]:
        report["completed_at"] = now_utc()
        report["new_symbols"] = [item["symbol"] for item in report["new_files"]]
        _write_manifest_report(root_path, report)
    log(
        f"[equity 1h] done: new={len(report['new_files'])} dropped={len(report['dropped'])} "
        f"skipped_existing={len(plan['skipped_existing'])} left_for_later={len(plan['batch_skipped'])}"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=repo_root)
    parser.add_argument(
        "--symbols",
        nargs="+",
        help=(
            "Explicit symbols to fetch (default: stored daily equity/ETF symbols "
            "ranked by spec count, then claim count)"
        ),
    )
    parser.add_argument(
        "--max-new",
        type=int,
        default=None,
        help=(
            "Optional per-run batch size (no default limit: fetch all remaining "
            "eligible symbols). Use a number to split a large pull across runs."
        ),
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
