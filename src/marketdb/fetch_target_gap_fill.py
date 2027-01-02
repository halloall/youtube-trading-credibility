"""Target data-gap fill (2027-01-02): GLD 5m and Binance PEOPLE bars.

Free sources only, no key/login:
- GLD 5m: Yahoo GLD 5m (60d) plus older bars derived in memory from the HF
  ``syncster-data/historical-market-data`` GLD 1m file (license "other":
  derived bars only, raw 1m bars are never written).
- PEOPLE: Binance public klines for PEOPLEUSDT (1d, 5m, 15m, 1h, 4h), full
  history from the first kline up to the fixed 2027-01-02T00:00:00Z cutoff.

Targets that cannot be supplied free are recorded in the manifest pass block
(``not_free``) and are never filled, forward-filled or invented.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Callable

import pandas as pd

from .fetch_data_block import (
    DataBlockError,
    derive_nyse_bars_from_1m,
    drop_fetch_day,
    fetch_syncster_1m,
    fetch_yahoo_recent,
    filter_nyse_sessions,
    validate_built_intraday,
)
from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .sources.binance import INTERVAL_MS, fetch_binance_klines
from .storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    INTRADAY_COLUMNS,
    normalize_intraday,
    write_parquet,
)
from .summarize import scan_daily, scan_intraday
from .validate import validate_daily

PASS_NAME = "target_gap_fill_2027_01_02"
FETCH_DATE = "2027-01-02"
CRYPTO_END_UTC = "2027-01-02T00:00:00Z"
SCRIPT = "scripts/data/build_target_gap_fill.py"
NY_TZ = "America/New_York"
YAHOO_LICENSE = "Yahoo Finance public data (unofficial, free, no key)"
BINANCE_LICENSE = "Binance public market data (free, no key)"
SYNCSTER_LICENSE = (
    "other (HF syncster-data/historical-market-data); derived bars only, "
    "raw 1m bars not copied"
)
SYNCSTER_URL = (
    "https://huggingface.co/datasets/syncster-data/historical-market-data/"
    "resolve/main/data/stocks/1m/G/GLD.parquet"
)
BUILD_KEYS = (
    "GLD_5m",
    "PEOPLE_daily",
    "PEOPLE_5m",
    "PEOPLE_15m",
    "PEOPLE_1h",
    "PEOPLE_4h",
)
PEOPLE_INTRADAY_INTERVALS = ("5m", "15m", "1h", "4h")

NOT_FREE = {
    "QQQ_1m": {
        "status": "not filled",
        "reason": (
            "Stored QQQ 1m (2026-01-12..2026-12-28, 93,219 rows) still misses "
            "2026-02-02 and 2026-02-03 full sessions (780 bars) and 21 scattered bars "
            "(801 total). Yahoo 1m only covers the latest ~8 days and cannot reach "
            "February 2026; HF syncster QQQ 1m is license 'other' (raw 1m bars must "
            "not be copied). No free licensed source for the missing sessions."
        ),
        "specs": ["11f29203505ac6d7", "1476abb0f1665be8"],
    },
    "XAUUSD_30m": {
        "status": "not filled",
        "reason": (
            "No keyless direct spot XAUUSD 30m history: Yahoo XAUUSD=X does not exist "
            "(404), GC=F 30m is COMEX futures only (~60 days) and Stooq XAUUSD is daily "
            "only. Dukascopy/HistData provide 1m/tick spot gold that would need "
            "resampling, and the stored schema/engine grid supports 5m/15m/1h/4h/1d, "
            "not 30m. No data-only spec waits on XAUUSD 30m; spec 4c0be4a928b9bb34 is "
            "rule-blocked."
        ),
        "specs": [],
    },
    "NQ_1m": {
        "status": "not filled",
        "reason": (
            "Stored NQ 1m ends 2025-07-25. Full 2026 NQ 1m is not free: HF syncster "
            "NQ futures 1m covers 2026-01-01..2026-10-20 but is license 'other' "
            "(derived 5m only, raw 1m not copied); Yahoo NQ=F 1m gives only the "
            "latest ~8 days; the engine spec grid supports 5m/15m/1h/4h/1d, not 1m."
        ),
        "specs": [
            "72c0caf1eb91e68b",
            "8108a2bd8c1ae68f",
            "90fbaed092b7802b",
            "e442e7d861177b45",
            "2b30fb9c7de0d80a",
            "7c516c7303459e38",
        ],
    },
    "MNQ_1m": {
        "status": "not filled",
        "reason": (
            "No free keyless MNQ 1m history: Yahoo MNQ=F 1m gives only the latest "
            "~8 days, HF syncster futures 1m has no MNQ file, and paid/account-only "
            "archives were not used. The engine spec grid supports 5m/15m/1h/4h/1d, "
            "not 1m."
        ),
        "specs": [],
    },
}


def _intraday_path(root: Path, interval: str, symbol: str) -> Path:
    return root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _save_manifest_pretty(root: Path, manifest: dict) -> None:
    """Save the manifest in the repository's compact JSON format."""
    manifest["generated_at"] = now_utc()
    save_manifest(manifest, root)


def _iso(ts: Any) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").isoformat()


def merge_derived_and_recent(
    older: pd.DataFrame,
    recent: pd.DataFrame,
    symbol: str,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Keep older derived bars before the recent window and recent bars on overlap.

    No timestamp is filled or invented. The recent rows win on overlap so the
    storage has one row per timestamp.
    """
    if recent is None or recent.empty:
        raise ValueError("recent frame is empty; cannot merge a recent window")
    old = older.copy()
    rec = recent.copy()
    old["timestamp"] = pd.to_datetime(old["timestamp"], utc=True).dt.as_unit("ms")
    rec["timestamp"] = pd.to_datetime(rec["timestamp"], utc=True).dt.as_unit("ms")
    old = old.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    rec = rec.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    recent_start = rec["timestamp"].min()
    overlap = int(old["timestamp"].isin(set(rec["timestamp"])).sum())
    old_cut = old.loc[old["timestamp"] < recent_start].copy()
    merged = pd.concat([old_cut, rec], ignore_index=True)
    merged = normalize_intraday(merged, symbol, integer_volume=True)
    stats = {
        "older_rows_source": int(len(older)),
        "older_rows_used": int(len(old_cut)),
        "recent_rows": int(len(rec)),
        "overlap_timestamps_dropped": overlap,
        "merged_rows": int(len(merged)),
        "row_count_check": {
            "older_rows_used": int(len(old_cut)),
            "recent_rows": int(len(rec)),
            "merged_rows": int(len(merged)),
            "sum_matches": int(len(old_cut) + len(rec)) == int(len(merged)),
        },
    }
    return merged, stats


def filter_closed_binance(frame: pd.DataFrame, interval: str, end_utc: str) -> pd.DataFrame:
    """Keep only Binance bars fully closed at or before ``end_utc``."""
    step = pd.Timedelta(milliseconds=INTERVAL_MS[interval])
    end_ts = pd.Timestamp(end_utc)
    if end_ts.tzinfo is None:
        end_ts = end_ts.tz_localize("UTC")
    end_ts = end_ts.tz_convert("UTC")
    out = frame.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).dt.as_unit("ms")
    out = out.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    out = out.loc[out["timestamp"] < end_ts]
    out = out.loc[out["timestamp"] + step <= end_ts]
    return out.reset_index(drop=True)


def people_daily_from_intraday(frame: pd.DataFrame) -> pd.DataFrame:
    """Convert Binance PEOPLEUSDT 1d klines to the repo daily schema (float volume)."""
    out = frame.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], utc=True).dt.as_unit("ms")
    out = out.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    dates = out["timestamp"].dt.tz_convert("UTC").dt.tz_localize(None).dt.normalize()
    daily = pd.DataFrame(
        {
            "date": dates.to_numpy(),
            "open": out["open"].astype("float64").to_numpy(),
            "high": out["high"].astype("float64").to_numpy(),
            "low": out["low"].astype("float64").to_numpy(),
            "close": out["close"].astype("float64").to_numpy(),
            "adj_close": out["close"].astype("float64").to_numpy(),
            "volume": out["volume"].astype("float64").to_numpy(),
            "ticker": "PEOPLE",
        }
    )
    mask = daily[["date", "open", "high", "low", "close", "adj_close", "volume"]].notna().all(axis=1)
    daily = daily.loc[mask].reset_index(drop=True)
    return daily[DAILY_COLUMNS]


def _store_intraday(
    root: Path,
    interval: str,
    symbol: str,
    frame: pd.DataFrame,
    sources: list[dict[str, Any]],
    notes: list[str],
    *,
    stats: dict[str, Any],
    row_count_check: dict[str, Any],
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
    entry["row_count_check"] = row_count_check
    entry["stats"] = stats
    update_dataset(root, f"intraday_{interval}_{symbol}", entry)
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    market = validation["market"]
    venue = (
        "Binance public klines (free, no key)"
        if market == "crypto"
        else "Yahoo Finance via yfinance (free, no key)"
    )
    if any("syncster" in s.get("name", "") for s in sources):
        venue = f"{venue} + HF syncster 1m derived {interval} bars"
    manifest = load_manifest(root)
    venues = dict(manifest.get("venues") or {})
    venues[f"intraday.{interval}.{symbol}"] = venue
    manifest["venues"] = venues
    save_manifest(manifest, root)
    return {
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
        "stats": stats,
        "row_count_check": row_count_check,
    }


def build_gld_5m(root: Path, *, log: Callable[[str], None] = print) -> dict[str, Any]:
    """Build GLD 5m from Yahoo GLD 5m (60d) and derived syncster GLD 1m older bars."""
    raw = fetch_syncster_1m("GLD", log=log)
    raw_rows = int(len(raw))
    raw_first = _iso(pd.to_datetime(raw["ts"], utc=True).min())
    raw_last = _iso(pd.to_datetime(raw["ts"], utc=True).max())
    older, sync_stats = derive_nyse_bars_from_1m(raw, "GLD", 5)
    recent_raw = fetch_yahoo_recent("GLD", "5m", "60d", "GLD", log=log)
    recent = filter_nyse_sessions(
        drop_fetch_day(recent_raw, tz=NY_TZ, day=FETCH_DATE)
    )
    if recent.empty:
        raise DataBlockError("GLD 5m: Yahoo recent frame is empty after trimming")
    merged, mstats = merge_derived_and_recent(older, recent, "GLD")
    older_first = pd.Timestamp(older["timestamp"].min())
    recent_start = recent["timestamp"].min()
    older_used = older.loc[older["timestamp"] < recent_start]
    first, last = _iso(merged["timestamp"].iloc[0]), _iso(merged["timestamp"].iloc[-1])
    sources = [
        {
            "name": "Yahoo Finance via yfinance (GLD, interval=5m, period=60d)",
            "url": "https://finance.yahoo.com/quote/GLD",
            "license": YAHOO_LICENSE,
            "rows": int(len(recent)),
            "range": [_iso(recent["timestamp"].min()), _iso(recent["timestamp"].max())],
        },
        {
            "name": (
                "HF syncster-data/historical-market-data GLD 1m resampled to 5m "
                "NYSE regular-session bars (older bars; derived only)"
            ),
            "url": SYNCSTER_URL,
            "license": SYNCSTER_LICENSE,
            "rows": int(len(older_used)),
            "range": (
                [_iso(older_used["timestamp"].min()), _iso(older_used["timestamp"].max())]
                if len(older_used)
                else None
            ),
        },
    ]
    notes = [
        (
            f"GLD 5m merged from free sources: Yahoo GLD 5m 60d ({len(recent)} rows, "
            f"{sources[0]['range'][0]}..{sources[0]['range'][1]}) preferred on the "
            f"overlap, and older 5m bars derived in memory from HF syncster GLD 1m "
            f"({raw_rows} source 1m rows, {raw_first}..{raw_last}; {len(older)} derived "
            f"bars, {sync_stats.get('partial_buckets', 0)} partial buckets counted not "
            f"filled) cut before the recent window ({len(older_used)} rows, "
            f"{_iso(older_first)}..{sources[1]['range'][1] if sources[1]['range'] else 'none'}). "
            f"Total {len(merged)} rows, {first}..{last}. In-progress local day {FETCH_DATE} "
            "dropped; raw syncster 1m file never written; no bars filled or invented."
        )
    ]
    row_count_check = {
        "source_1m_rows": raw_rows,
        "derived_older_rows_before_cut": int(len(older)),
        "derived_older_rows_used": int(len(older_used)),
        "yahoo_recent_rows": int(len(recent)),
        "overlap_timestamps_dropped": int(mstats["overlap_timestamps_dropped"]),
        "merged_rows": int(len(merged)),
        "matches": int(len(older_used) + len(recent)) == int(len(merged)),
    }
    return _store_intraday(
        root,
        "5m",
        "GLD",
        merged,
        sources,
        notes,
        stats={**sync_stats, **mstats},
        row_count_check=row_count_check,
    )


def _binance_people_frame(
    interval: str,
    *,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, int]:
    end_ts = pd.Timestamp(CRYPTO_END_UTC)
    end_ms = int(end_ts.timestamp() * 1000)
    raw = fetch_binance_klines(
        "PEOPLEUSDT",
        interval,
        end_ms=end_ms,
        symbol_label="PEOPLE",
        log=log,
    )
    if raw is None or raw.empty:
        raise DataBlockError(f"Binance PEOPLEUSDT {interval}: no rows")
    closed = filter_closed_binance(raw, interval, CRYPTO_END_UTC)
    if closed.empty:
        raise DataBlockError(f"Binance PEOPLEUSDT {interval}: no closed rows before {CRYPTO_END_UTC}")
    return closed, int(len(raw))


def build_people_intraday(
    root: Path,
    interval: str,
    *,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    closed, api_rows = _binance_people_frame(interval, log=log)
    frame = normalize_intraday(closed, "PEOPLE", integer_volume=False)
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    sources = [
        {
            "name": (
                f"Binance public klines (PEOPLEUSDT interval={interval}) via "
                "data-api.binance.vision"
            ),
            "url": "https://data-api.binance.vision/api/v3/klines",
            "license": BINANCE_LICENSE,
            "symbol": "PEOPLEUSDT",
            "interval": interval,
            "rows": int(len(frame)),
            "range": [first, last],
        }
    ]
    notes = [
        (
            f"Full Binance PEOPLEUSDT {interval} history from the first kline; 24/7 bars; "
            f"snapshot cut at {CRYPTO_END_UTC}; {api_rows} API rows fetched and "
            f"{len(frame)} closed rows written; missing bars are exchange/upstream gaps "
            "and none are filled or invented."
        )
    ]
    row_count_check = {
        "api_rows": api_rows,
        "closed_rows": int(len(frame)),
        "written_rows": int(len(frame)),
        "matches": int(len(frame)) == int(len(normalize_intraday(closed, "PEOPLE", integer_volume=False))),
    }
    return _store_intraday(
        root,
        interval,
        "PEOPLE",
        frame,
        sources,
        notes,
        stats={"api_rows": api_rows, "closed_rows": int(len(frame))},
        row_count_check=row_count_check,
    )


def build_people_daily(root: Path, *, log: Callable[[str], None] = print) -> dict[str, Any]:
    closed, api_rows = _binance_people_frame("1d", log=log)
    daily = people_daily_from_intraday(closed)
    problems = list(validate_daily(daily, "PEOPLE"))
    if list(daily.columns) != DAILY_COLUMNS:
        problems.append(f"PEOPLE: columns/order {list(daily.columns)} differ from daily schema {DAILY_COLUMNS}")
    if problems:
        raise DataBlockError(f"PEOPLE daily validation failed: {problems}")
    path = root / "data" / "daily" / "ticker=PEOPLE" / "part.parquet"
    write_parquet(daily, path, FULL_COMPRESSION_LEVEL, columns=DAILY_COLUMNS)
    first, last = str(daily["date"].iloc[0].date()), str(daily["date"].iloc[-1].date())
    source_desc = (
        "Binance public klines (PEOPLEUSDT interval=1d, data-api.binance.vision, "
        f"snapshot cut {CRYPTO_END_UTC})"
    )
    note = (
        f"PEOPLE daily token (Binance PEOPLEUSDT 1d klines) for the worked PEOPLE "
        f"examples; {len(daily)} rows, {first}..{last}; {api_rows} API rows fetched "
        f"and {len(daily)} closed rows written; missing days are exchange/upstream "
        "gaps and none are filled; float volume preserved."
    )
    manifest = load_manifest(root)
    existing = dict((manifest.get("datasets") or {}).get("daily_us_stocks") or {})
    notes = list(existing.get("notes") or [])
    if note not in notes:
        notes.append(note)
    source = existing.get("source") or source_desc
    if "PEOPLEUSDT" not in source:
        source = source.rstrip(".") + "; PEOPLE daily: Binance public klines (PEOPLEUSDT 1d, free, no key)."
    entry = scan_daily(
        root,
        source=source,
        pull_time=existing.get("pull_time") or now_utc(),
        failed_symbols=existing.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    existing_symbols = existing.get("symbols") or []
    requested = int(existing.get("requested_symbol_count") or len(existing_symbols) or entry["symbol_count"])
    if "PEOPLE" not in existing_symbols:
        requested += 1
    elif requested < entry["symbol_count"]:
        requested = int(entry["symbol_count"])
    entry["requested_symbol_count"] = requested
    missing_requested = list(existing.get("missing_requested_symbols") or [])
    entry["missing_requested_symbols"] = missing_requested
    entry["partial"] = bool(entry.get("failed_symbols") or missing_requested)
    for key in ("close_only_rule", "close_only", "exclusions", "venue_notes", "accepted_limit"):
        if key in existing:
            entry[key] = existing[key]
    update_dataset(root, "daily_us_stocks", entry)
    manifest = load_manifest(root)
    venues = dict(manifest.get("venues") or {})
    venues["daily.PEOPLE"] = "Binance public klines (PEOPLEUSDT 1d, free, no key)"
    manifest["venues"] = venues
    save_manifest(manifest, root)
    row_count_check = {
        "api_rows": api_rows,
        "closed_rows": int(len(closed)),
        "daily_rows": int(len(daily)),
        "written_rows": int(len(daily)),
        "matches": int(len(closed)) == int(len(daily)),
    }
    return {
        "path": str(path.relative_to(root)),
        "symbol": "PEOPLE",
        "interval": "1d",
        "rows": int(len(daily)),
        "first": first,
        "last": last,
        "size_bytes": int(path.stat().st_size),
        "sha256": _sha256(path),
        "sources": [
            {
                "name": source_desc,
                "url": "https://data-api.binance.vision/api/v3/klines",
                "license": BINANCE_LICENSE,
                "symbol": "PEOPLEUSDT",
                "interval": "1d",
                "rows": int(len(daily)),
                "range": [first, last],
            }
        ],
        "notes": [note],
        "validation": {"problems": [], "rows": int(len(daily)), "duplicate_dates": 0, "columns": list(DAILY_COLUMNS)},
        "row_count_check": row_count_check,
    }


def build_target_gap_fill(
    root: str | Path = ".",
    *,
    only: list[str] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Build the selected target-gap series and record the pass in the manifest."""
    root_path = Path(root)
    selected = list(only) if only else list(BUILD_KEYS)
    bad = sorted(set(selected) - set(BUILD_KEYS))
    if bad:
        raise DataBlockError(f"unknown --only item(s): {', '.join(bad)}")
    built: dict[str, Any] = {}
    for key in selected:
        log(f"[target-gap] {key}")
        if key == "GLD_5m":
            built[key] = build_gld_5m(root_path, log=log)
        elif key == "PEOPLE_daily":
            built[key] = build_people_daily(root_path, log=log)
        elif key in {"PEOPLE_5m", "PEOPLE_15m", "PEOPLE_1h", "PEOPLE_4h"}:
            interval = key.split("_", 1)[1]
            built[key] = build_people_intraday(root_path, interval, log=log)
        else:  # pragma: no cover - guarded by BUILD_KEYS
            raise DataBlockError(f"unknown target-gap key: {key}")

    manifest = load_manifest(root_path)
    block = dict(manifest.get(PASS_NAME) or {})
    block.update(built)
    all_sources = {
        key: [s.get("name") for s in info.get("sources", [])]
        for key, info in block.items()
        if isinstance(info, dict) and isinstance(info.get("sources"), list)
    }
    block.update(
        {
            "pass": PASS_NAME,
            "script": SCRIPT,
            "fetch_date": FETCH_DATE,
            "cutoff_utc": CRYPTO_END_UTC,
            "free_only": True,
            "paid_spend_usd": 0,
            "login_required": False,
            "not_free": NOT_FREE,
            "sources": dict(sorted(all_sources.items())),
            "updated_at": now_utc(),
        }
    )
    manifest[PASS_NAME] = block
    _save_manifest_pretty(root_path, manifest)
    return built
