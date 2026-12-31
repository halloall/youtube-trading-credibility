"""Fetch missing 1-hour free series: crypto (Binance) and indices (Yahoo).

This pass fills the 1-hour gaps for stored symbols outside the equity/ETF
universe handled by ``fetch_equity_1h.py``:

- Crypto 1h full history from Binance public klines (no key, no login):
  ETH-USD, DOGE-USD, SOL-USD, BNB-USD and XRP (BTC-USD 1h is already stored).
- DXY, VIX and VIX3M 1h from Yahoo Finance via yfinance (period=2y, the free
  1h window), with zero volume kept as reported by the source.

Storage rule: Parquet zstd level 17 at the normal path when the compressed
file is at or below 100 MiB; above that, the file goes to a GitHub Release and
``data/releases/index.json`` records the release tag, asset name, row count and
date range. No bars are filled or invented. Every source is free; no paid API
and no login.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Callable

import pandas as pd

from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .releases import publish_if_large
from .sources.binance import fetch_binance_klines
from .sources.yahoo import fetch_intraday_yahoo
from .storage import FULL_COMPRESSION_LEVEL, normalize_intraday, write_parquet
from .summarize import scan_intraday
from .validate import validate_intraday

PASS_NAME = "free_1h_2026_12_31"
SCRIPT = "scripts/data/build_free_1h.py"
CRYPTO_1H: dict[str, str] = {
    "ETH-USD": "ETHUSDT",
    "DOGE-USD": "DOGEUSDT",
    "SOL-USD": "SOLUSDT",
    "BNB-USD": "BNBUSDT",
    "XRP": "XRPUSDT",
}
YAHOO_INDEX_1H: dict[str, str] = {
    "DXY": "DX-Y.NYB",
    "VIX": "^VIX",
    "VIX3M": "^VIX3M",
}
YAHOO_PERIOD = "2y"
YAHOO_TIMEOUT_NOTE = "Yahoo Finance 1h via yfinance, period=2y (no API key)"


class Free1hError(RuntimeError):
    """Raised when a free 1h series fetch or build cannot continue."""


def _iso(ts: Any) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").isoformat()


def _path(root: Path, interval: str, symbol: str) -> Path:
    return root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _grid_problems(frame: pd.DataFrame, symbol: str) -> list[str]:
    """Check the validate.py 1h grid rule: aligned to 30 min, spacing >= 1h."""
    ts = pd.to_datetime(frame["timestamp"], utc=True).dt.as_unit("ms")
    problems: list[str] = []
    if int(ts.duplicated().sum()):
        problems.append(f"{symbol}: {int(ts.duplicated().sum())} duplicate timestamps")
    epoch_ms = ts.astype("int64")
    if interval_problems := int((epoch_ms % (30 * 60 * 1000) != 0).sum()):
        problems.append(f"{symbol}: {interval_problems} timestamps not aligned to the 1h grid")
    if len(ts) >= 2 and (ts.diff().dropna() < pd.Timedelta(hours=1)).any():
        problems.append(f"{symbol}: bars closer than 1h")
    return problems


def _crypto_stats(frame: pd.DataFrame) -> dict[str, Any]:
    ts = pd.DatetimeIndex(pd.to_datetime(frame["timestamp"], utc=True).dt.as_unit("ms"))
    grid = pd.date_range(ts.min(), ts.max(), freq="1h", tz="UTC").as_unit("ms")
    missing = grid.difference(ts)
    return {
        "rows": int(len(frame)),
        "first_bar": _iso(ts.min()),
        "last_bar": _iso(ts.max()),
        "grid": "24/7, one 1h bar per hour, UTC epoch aligned",
        "expected_bars": int(len(grid)),
        "missing_bars": int(len(missing)),
        "missing_examples": [_iso(value) for value in missing[:5]],
        "off_grid_bars": int(len(ts.difference(grid))),
        "duplicate_timestamps": int(ts.duplicated().sum()),
        "zero_volume_bars": int((pd.to_numeric(frame["volume"], errors="coerce") <= 0).sum()),
    }


def _yahoo_stats(frame: pd.DataFrame) -> dict[str, Any]:
    ts = pd.to_datetime(frame["timestamp"], utc=True).dt.as_unit("ms")
    return {
        "rows": int(len(frame)),
        "first_bar": _iso(ts.min()),
        "last_bar": _iso(ts.max()),
        "grid": "source trading hours (not a 24/7 or NYSE grid)",
        "duplicate_timestamps": int(ts.duplicated().sum()),
        "off_grid_bars": int((ts.astype("int64") % (30 * 60 * 1000) != 0).sum()),
        "zero_volume_bars": int((pd.to_numeric(frame["volume"], errors="coerce") <= 0).sum()),
    }


def _update_venue(root: Path, venue_key: str, text: str) -> None:
    manifest = load_manifest(root)
    venues = dict(manifest.get("venues") or {})
    venues[venue_key] = text
    manifest["venues"] = venues
    save_manifest(manifest, root)


def build_crypto_1h(
    root: str | Path = ".",
    symbol: str = "DOGE-USD",
    *,
    frame: pd.DataFrame | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fetch and store full Binance 1h history for one crypto pair."""
    root_path = Path(root)
    out_path = _path(root_path, "1h", symbol)
    if out_path.exists():
        return {"status": "skipped_existing", "symbol": symbol, "path": str(out_path.relative_to(root_path))}
    if symbol not in CRYPTO_1H:
        raise Free1hError(f"unknown crypto 1h symbol {symbol}; choices {sorted(CRYPTO_1H)}")
    binance_symbol = CRYPTO_1H[symbol]
    pull_time = now_utc()
    log(f"[free 1h {symbol}] Binance {binance_symbol} 1h full history")
    if frame is None:
        raw = fetch_binance_klines(
            binance_symbol,
            "1h",
            symbol_label=symbol,
            log=log,
        )
    else:
        raw = frame
    if raw is None or raw.empty:
        raise Free1hError(f"Binance {binance_symbol} 1h returned no rows")
    clean = normalize_intraday(raw, symbol, integer_volume=False)
    problems = validate_intraday(clean, symbol) + _grid_problems(clean, symbol)
    if problems:
        raise Free1hError(f"{symbol} 1h validation failed: " + "; ".join(problems))
    stats = _crypto_stats(clean)
    write_parquet(clean, out_path, FULL_COMPRESSION_LEVEL)
    storage = publish_if_large(
        root_path,
        out_path,
        rows=stats["rows"],
        date_range=[stats["first_bar"], stats["last_bar"]],
        release_tag=f"price-data-{PASS_NAME}",
        source=f"Binance {binance_symbol} 1h klines",
        log=log,
    )
    size_bytes = int(storage["bytes"])
    source = {
        "name": f"Binance public REST API klines ({binance_symbol} interval=1h)",
        "url": "https://data-api.binance.vision/api/v3/klines",
        "symbol": binance_symbol,
        "interval": "1h",
        "license": "Binance public market data (free, no key)",
        "rows": stats["rows"],
        "range": [stats["first_bar"], stats["last_bar"]],
    }
    notes = [
        f"Full Binance {binance_symbol} 1h history from the first kline; 24/7 bars; "
        "the still-open current bar is dropped; missing bars are exchange gaps and no bars are filled or invented.",
        f"Parquet zstd level 17; {size_bytes} bytes; "
        + ("stored in git." if not storage["release"] else f"published to Release {storage['release_tag']} asset {storage['asset_name']}."),
    ]
    entry = scan_intraday(
        root_path,
        interval="1h",
        symbol=symbol,
        sources=[source],
        pull_time=pull_time,
        failed=[],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    entry["validation"] = {**stats, "problems": []}
    entry["fetch"] = {
        "pass": PASS_NAME,
        "script": SCRIPT,
        "source": "binance_public_klines",
        "binance_symbol": binance_symbol,
        "interval": "1h",
        "incomplete_bar_rule": "drop bars where open_time + 1h > pull time",
    }
    entry["storage"] = storage
    update_dataset(root_path, f"intraday_1h_{symbol}", entry)
    _update_venue(
        root_path,
        f"intraday.1h.{symbol}",
        f"Binance {binance_symbol} 1h klines (data-api.binance.vision)",
    )
    result = {
        "status": "built",
        "symbol": symbol,
        "interval": "1h",
        "path": str(out_path.relative_to(root_path)),
        "rows": stats["rows"],
        "first": stats["first_bar"],
        "last": stats["last_bar"],
        "size_bytes": size_bytes,
        "sha256": _sha256(out_path) if out_path.exists() else None,
        "missing_bars": stats["missing_bars"],
        "zero_volume_bars": stats["zero_volume_bars"],
        "source": source["name"],
        "source_url": source["url"],
        "storage": storage,
    }
    log(
        f"[free 1h {symbol}] PASS rows={stats['rows']} range={stats['first_bar']}..{stats['last_bar']} "
        f"bytes={size_bytes} missing={stats['missing_bars']}"
    )
    return result


def build_yahoo_index_1h(
    root: str | Path = ".",
    symbol: str = "DXY",
    *,
    frame: pd.DataFrame | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fetch and store the newest-2-years Yahoo 1h history for one index."""
    root_path = Path(root)
    out_path = _path(root_path, "1h", symbol)
    if out_path.exists():
        return {"status": "skipped_existing", "symbol": symbol, "path": str(out_path.relative_to(root_path))}
    if symbol not in YAHOO_INDEX_1H:
        raise Free1hError(f"unknown Yahoo index 1h symbol {symbol}; choices {sorted(YAHOO_INDEX_1H)}")
    yahoo_symbol = YAHOO_INDEX_1H[symbol]
    pull_time = now_utc()
    log(f"[free 1h {symbol}] Yahoo {yahoo_symbol} 1h period=2y")
    if frame is None:
        raw = fetch_intraday_yahoo(
            yahoo_symbol,
            "1h",
            period=YAHOO_PERIOD,
            integer_volume=True,
            log=log,
        )
    else:
        raw = frame
    if raw is None or raw.empty:
        raise Free1hError(f"Yahoo {yahoo_symbol} 1h returned no rows")
    clean = normalize_intraday(raw, symbol, integer_volume=True)
    now = pd.Timestamp.now(tz="UTC")
    clean = clean.loc[clean["timestamp"] + pd.Timedelta(hours=1) <= now].reset_index(drop=True)
    if clean.empty:
        raise Free1hError(f"Yahoo {yahoo_symbol} 1h has no complete bars")
    problems = validate_intraday(clean, symbol) + _grid_problems(clean, symbol)
    if problems:
        raise Free1hError(f"{symbol} 1h validation failed: " + "; ".join(problems))
    stats = _yahoo_stats(clean)
    write_parquet(clean, out_path, FULL_COMPRESSION_LEVEL)
    storage = publish_if_large(
        root_path,
        out_path,
        rows=stats["rows"],
        date_range=[stats["first_bar"], stats["last_bar"]],
        release_tag=f"price-data-{PASS_NAME}",
        source=f"Yahoo Finance {yahoo_symbol} 1h",
        log=log,
    )
    size_bytes = int(storage["bytes"])
    source = {
        "name": f"Yahoo Finance via yfinance ({yahoo_symbol}, interval=1h, period=2y)",
        "url": "https://query1.finance.yahoo.com/",
        "symbol": yahoo_symbol,
        "interval": "1h",
        "period_requested": YAHOO_PERIOD,
        "rows": stats["rows"],
        "range": [stats["first_bar"], stats["last_bar"]],
    }
    notes = [
        f"Yahoo Finance {yahoo_symbol} 1h bars for the free 2-year 1h window; current incomplete hour dropped. "
        "Source trading hours are kept as reported (zero volume for the index); breaks, weekends and holidays are not filled.",
        f"Parquet zstd level 17; {size_bytes} bytes; "
        + ("stored in git." if not storage["release"] else f"published to Release {storage['release_tag']} asset {storage['asset_name']}."),
    ]
    entry = scan_intraday(
        root_path,
        interval="1h",
        symbol=symbol,
        sources=[source],
        pull_time=pull_time,
        failed=[],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    entry["validation"] = {**stats, "problems": []}
    entry["fetch"] = {
        "pass": PASS_NAME,
        "script": SCRIPT,
        "source": "yahoo_finance",
        "yahoo_symbol": yahoo_symbol,
        "interval": "1h",
        "period_requested": YAHOO_PERIOD,
        "incomplete_bar_rule": "drop bars where bar start + 1h > pull time",
    }
    entry["storage"] = storage
    update_dataset(root_path, f"intraday_1h_{symbol}", entry)
    _update_venue(
        root_path,
        f"intraday.1h.{symbol}",
        f"Yahoo Finance via yfinance ({yahoo_symbol}, interval=1h, period=2y)",
    )
    result = {
        "status": "built",
        "symbol": symbol,
        "interval": "1h",
        "path": str(out_path.relative_to(root_path)),
        "rows": stats["rows"],
        "first": stats["first_bar"],
        "last": stats["last_bar"],
        "size_bytes": size_bytes,
        "sha256": _sha256(out_path) if out_path.exists() else None,
        "zero_volume_bars": stats["zero_volume_bars"],
        "source": source["name"],
        "source_url": source["url"],
        "storage": storage,
    }
    log(
        f"[free 1h {symbol}] PASS rows={stats['rows']} range={stats['first_bar']}..{stats['last_bar']} "
        f"bytes={size_bytes}"
    )
    return result


def build_free_1h(
    root: str | Path = ".",
    *,
    only: list[str] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Build missing crypto and index 1h series and record the pass in the manifest."""
    root_path = Path(root)
    targets = list(dict.fromkeys(only)) if only else list(CRYPTO_1H) + list(YAHOO_INDEX_1H)
    built: dict[str, Any] = {}
    skipped: dict[str, str] = {}
    failed: dict[str, str] = {}
    for symbol in targets:
        if symbol in CRYPTO_1H:
            builder = build_crypto_1h
        elif symbol in YAHOO_INDEX_1H:
            builder = build_yahoo_index_1h
        else:
            failed[symbol] = f"unsupported symbol {symbol}"
            continue
        try:
            result = builder(root_path, symbol, log=log)
        except Exception as exc:  # noqa: BLE001 - recorded in the pass report
            failed[symbol] = f"{type(exc).__name__}: {exc}"
            log(f"[free 1h {symbol}] FAILED: {failed[symbol]}")
            continue
        if result.get("status") == "skipped_existing":
            skipped[symbol] = "already stored; no duplicate written"
        else:
            built[symbol] = result
    manifest = load_manifest(root_path)
    block = dict(manifest.get("free_1h_2026_12_31") or {})
    built_all = dict(block.get("built") or {})
    built_all.update(built)
    skipped_all = dict(block.get("skipped_existing") or {})
    skipped_all.update(skipped)
    failed_all = dict(block.get("failed") or {})
    for symbol in list(failed_all):
        if symbol in built_all:
            failed_all.pop(symbol)
    failed_all.update(failed)
    block.update(
        {
            "pass": PASS_NAME,
            "fetch_date": "2026-12-31",
            "script": SCRIPT,
            "sources": "Binance public klines (crypto 1h) and Yahoo Finance via yfinance (DXY, VIX, VIX3M 1h)",
            "free_only": True,
            "paid_spend_usd": 0,
            "login_required": False,
            "storage_rule": "Parquet zstd 17; <=100 MiB in git; >100 MiB to a GitHub Release with data/releases/index.json",
            "built": built_all,
            "skipped_existing": skipped_all,
            "failed": failed_all,
            "updated_at": now_utc(),
        }
    )
    manifest["free_1h_2026_12_31"] = block
    save_manifest(manifest, root_path)
    return {"built": built, "skipped_existing": skipped, "failed": failed}
