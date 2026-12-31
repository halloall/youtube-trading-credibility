"""Fill the missing free series around the ES futures ticker collision (2026-12-31).

All sources are free Yahoo Finance via yfinance (no paid API, no login, no key):
- ES 5m, ES 15m, ES 1h: ES resolves to Yahoo ES=F (E-mini S&P 500 future).
  These files are stored under symbol ``ES=F`` so they cannot collide with the
  already stored ``ES`` daily and 1h Eversource Energy stock series, which stay
  unchanged.
- NQ 15m: NQ resolves to Yahoo NQ=F; it is stored under the existing stored NQ
  symbol used by NQ 1d/1m/5m/1h futures files.
- MRVL 5m: a stock symbol stays a stock; stored under symbol MRVL.
- EURAUD daily: FX pair resolves to Yahoo EURAUD=X; stored under ticker EURAUD.

Yahoo intraday is fetched one symbol at a time (``fetch_intraday_yahoo`` uses a
single ticker with ``threads=False``).  The in-progress local day 2026-12-31 is
dropped.  Files are Parquet with zstd level 17.  Files at or below 100 MiB stay
in git; a file above that limit uses the Release rule in ``marketdb.releases``.
No bar is filled or invented.  A series the free source cannot give is skipped
with the reason recorded in the manifest pass block.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

import pandas as pd

from .fetch_data_block import (
    YAHOO_LICENSE,
    _daily_path,
    _iso,
    _sha256,
    _write_intraday,
    clip_start,
    drop_fetch_day,
    filter_nyse_sessions,
)
from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .releases import publish_if_large
from .sources.yahoo import fetch_daily_yahoo, fetch_intraday_yahoo
from .storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    normalize_intraday,
    write_parquet,
)
from .summarize import scan_daily
from .symbols import resolve_symbol
from .validate import validate_daily

PASS_NAME = "es_ticker_fill_2026_12_31"
FETCH_DATE = "2026-12-31"
SCRIPT = "python -m marketdb.fetch_ticker_fill"
NY_TZ = "America/New_York"
YAHOO_DAILY_SOURCE = "Yahoo Finance via yfinance (daily; auto_adjust=False; Yahoo Adj Close)"

# Every job names the project symbol; symbols.resolve_symbol gives the Yahoo
# request ticker and the collision-free stored symbol.
FILL_JOBS: dict[str, dict[str, Any]] = {
    "ES_5m": {
        "symbol": "ES",
        "interval": "5m",
        "period": "60d",
        "start_utc": "2026-11-01T00:00:00Z",
    },
    "ES_15m": {
        "symbol": "ES",
        "interval": "15m",
        "period": "60d",
        "start_utc": "2026-11-01T00:00:00Z",
    },
    "ES_1h": {
        "symbol": "ES",
        "interval": "1h",
        "period": "2y",
        "start_utc": "2025-01-01T00:00:00Z",
    },
    "NQ_15m": {
        "symbol": "NQ",
        "interval": "15m",
        "period": "60d",
        "start_utc": "2026-11-01T00:00:00Z",
    },
    "MRVL_5m": {
        "symbol": "MRVL",
        "interval": "5m",
        "period": "60d",
        "start_utc": "2026-10-01T00:00:00Z",
    },
    "EURAUD_daily": {
        "symbol": "EURAUD",
        "interval": "1d",
        "period": "max",
    },
}
BUILD_KEYS = tuple(FILL_JOBS)

TICKER_RULE = {
    "module": "src/marketdb/symbols.py",
    "rule": (
        "Futures root symbols resolve to Yahoo futures tickers with the =F suffix "
        "(ES -> ES=F, NQ -> NQ=F). Stock/ETF symbols keep their own ticker unchanged "
        "(MRVL -> MRVL). FX pairs resolve to Yahoo =X pairs (EURAUD -> EURAUD=X, "
        "EURUSD -> EURUSD=X)."
    ),
    "stored_symbols": {
        "ES_futures": "ES=F",
        "ES_stock_existing": "ES (Eversource Energy, unchanged)",
        "NQ_futures": "NQ (existing stored name; Yahoo request NQ=F)",
        "MRVL": "MRVL",
        "EURAUD": "EURAUD (Yahoo request EURAUD=X)",
    },
    "existing_series_changed": False,
    "collision_note": (
        "Stored data/daily/ticker=ES and data/intraday/interval=1h/symbol=ES are "
        "Eversource Energy stock and were left unchanged; new ES futures files use "
        "symbol=ES=F so they cannot collide."
    ),
}


class TickerFillError(RuntimeError):
    """Raised when one requested series cannot be fetched or built."""


def _yahoo_quote_url(ticker: str) -> str:
    return f"https://finance.yahoo.com/quote/{quote(ticker, safe='')}"


def fetch_intraday_job(
    job: dict[str, Any],
    *,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, list[dict[str, Any]], list[str]]:
    """Fetch one Yahoo intraday series (one symbol at a time) and prepare it."""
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
    except Exception as exc:  # noqa: BLE001 - source failure is recorded as skipped
        raise TickerFillError(
            f"Yahoo {resolved.yahoo_ticker} {interval} fetch failed: {type(exc).__name__}: {exc}"
        ) from exc
    if raw is None or raw.empty:
        raise TickerFillError(f"Yahoo {resolved.yahoo_ticker} {interval} returned no rows")
    frame = normalize_intraday(raw, resolved.symbol, integer_volume=True)
    frame = drop_fetch_day(frame, tz=NY_TZ, day=FETCH_DATE)
    frame = clip_start(frame, job.get("start_utc"))
    if resolved.asset_class == "stock":
        frame = filter_nyse_sessions(frame)
    if frame.empty:
        raise TickerFillError(
            f"Yahoo {resolved.yahoo_ticker} {interval} has no rows after dropping {FETCH_DATE} and clipping"
        )
    first, last = _iso(frame["timestamp"].iloc[0]), _iso(frame["timestamp"].iloc[-1])
    sources = [
        {
            "name": (
                f"Yahoo Finance via yfinance ({resolved.yahoo_ticker}, "
                f"interval={interval}, period={job['period']})"
            ),
            "url": _yahoo_quote_url(resolved.yahoo_ticker),
            "license": YAHOO_LICENSE,
            "rows": int(len(frame)),
            "range": [first, last],
        }
    ]
    if resolved.asset_class == "future":
        role = f"futures {resolved.yahoo_ticker} (CME hours)"
        if resolved.yahoo_ticker == "ES=F":
            role += "; stored as symbol ES=F so it cannot collide with stored ES Eversource Energy stock (symbol ES kept unchanged)"
    elif resolved.asset_class == "fx":
        role = f"FX {resolved.yahoo_ticker}"
    else:
        role = f"stock {resolved.yahoo_ticker} (NYSE regular session only, 09:30-16:00 New York)"
    clip_note = (
        f" Bars before {job['start_utc']} are dropped to keep the rolling {job['period']} window repeatable."
        if job.get("start_utc")
        else ""
    )
    notes = [
        f"Yahoo Finance {role}; {len(frame)} rows, {first}..{last}; the in-progress local "
        f"day {FETCH_DATE} is dropped; no bars are filled or invented.{clip_note}"
    ]
    return frame, sources, notes


def fetch_daily_job(
    job: dict[str, Any],
    *,
    log: Callable[[str], None] = print,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Fetch one Yahoo daily series and prepare it for the daily schema."""
    resolved = resolve_symbol(job["symbol"])
    try:
        frames, failed, fetch_notes = fetch_daily_yahoo(
            [resolved.yahoo_ticker],
            period=job["period"],
            log=log,
        )
    except Exception as exc:  # noqa: BLE001 - source failure is recorded as skipped
        raise TickerFillError(
            f"Yahoo {resolved.yahoo_ticker} daily fetch failed: {type(exc).__name__}: {exc}"
        ) from exc
    if failed or resolved.yahoo_ticker not in frames:
        raise TickerFillError(
            f"Yahoo {resolved.yahoo_ticker} daily returned no usable rows; failed={failed}; notes={fetch_notes}"
        )
    source_frame = frames[resolved.yahoo_ticker]
    repaired = int(source_frame.attrs.get("repaired_ohlc_rows", 0))
    frame = source_frame.copy()
    frame["ticker"] = resolved.symbol
    frame = frame[DAILY_COLUMNS]
    dates = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
    frame = frame.loc[dates != FETCH_DATE].reset_index(drop=True)
    if frame.empty:
        raise TickerFillError(f"Yahoo {resolved.yahoo_ticker} daily has no rows after dropping {FETCH_DATE}")
    problems = list(validate_daily(frame, resolved.symbol))
    if list(frame.columns) != DAILY_COLUMNS:
        problems.append(
            f"{resolved.symbol}: columns/order {list(frame.columns)} differ from daily schema {DAILY_COLUMNS}"
        )
    if not pd.api.types.is_datetime64_any_dtype(frame["date"]):
        problems.append(f"{resolved.symbol}: date dtype {frame['date'].dtype} is not a datetime dtype")
    if set(frame["ticker"].astype(str).unique()) != {resolved.symbol}:
        problems.append(f"{resolved.symbol}: ticker column must hold exactly {resolved.symbol}")
    if problems:
        raise TickerFillError(f"{resolved.symbol} daily validation failed: {problems}")
    return frame, {"repaired_ohlc_rows": repaired, "fetch_notes": list(fetch_notes)}


def build_intraday_job(
    root: Path,
    key: str,
    job: dict[str, Any],
    *,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fetch, validate, write and record one intraday fill job."""
    resolved = resolve_symbol(job["symbol"])
    frame, sources, notes = fetch_intraday_job(job, log=log)
    info = _write_intraday(
        root,
        job["interval"],
        resolved.symbol,
        frame,
        sources,
        notes,
    )
    storage = publish_if_large(
        root,
        root / info["path"],
        rows=info["rows"],
        date_range=[info["first"], info["last"]],
        release_tag=f"price-data-{FETCH_DATE}",
        source=sources[0]["name"],
        log=log,
    )
    info["storage_rule"] = {
        "limit_bytes": storage["limit_bytes"],
        "release": bool(storage["release"]),
    }
    info["key"] = key
    return info


def build_daily_job(
    root: Path,
    key: str,
    job: dict[str, Any],
    *,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fetch, validate, write and record one daily fill job."""
    resolved = resolve_symbol(job["symbol"])
    frame, meta = fetch_daily_job(job, log=log)
    path = _daily_path(root, resolved.symbol)
    write_parquet(frame, path, FULL_COMPRESSION_LEVEL, columns=DAILY_COLUMNS)
    first, last = str(frame["date"].iloc[0].date()), str(frame["date"].iloc[-1].date())
    source_desc = f"Yahoo Finance via yfinance ({resolved.yahoo_ticker}, interval=1d, period={job['period']})"
    note = (
        f"{resolved.symbol} daily FX bars (Yahoo {resolved.yahoo_ticker}, Yahoo Adj Close) "
        f"for the AUD cross claims; {len(frame)} rows, {first}..{last}; the in-progress "
        f"{FETCH_DATE} row is dropped; {meta['repaired_ohlc_rows']} rows had open/close "
        "outside high/low and high/low were widened to contain them (open/close unchanged); "
        "no rows are filled."
    )
    manifest = load_manifest(root)
    existing = dict((manifest.get("datasets") or {}).get("daily_us_stocks") or {})
    notes = list(existing.get("notes") or [])
    if note not in notes:
        notes.append(note)
    daily_entry = scan_daily(
        root,
        source=existing.get("source") or YAHOO_DAILY_SOURCE,
        pull_time=existing.get("pull_time") or now_utc(),
        failed_symbols=existing.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    existing_symbols = existing.get("symbols") or []
    requested = int(
        existing.get("requested_symbol_count")
        or len(existing_symbols)
        or daily_entry["symbol_count"]
    )
    if resolved.symbol not in existing_symbols:
        requested += 1
    elif requested < daily_entry["symbol_count"]:
        requested = int(daily_entry["symbol_count"])
    daily_entry["requested_symbol_count"] = requested
    missing_requested = list(existing.get("missing_requested_symbols") or [])
    daily_entry["missing_requested_symbols"] = missing_requested
    daily_entry["partial"] = bool(daily_entry.get("failed_symbols") or missing_requested)
    for extra_key in ("close_only_rule", "close_only", "exclusions", "venue_notes", "accepted_limit"):
        if extra_key in existing:
            daily_entry[extra_key] = existing[extra_key]
    update_dataset(root, "daily_us_stocks", daily_entry)

    manifest = load_manifest(root)
    venues = dict(manifest.get("venues") or {})
    venues[f"daily.{resolved.symbol}"] = (
        f"Yahoo Finance via yfinance ({resolved.yahoo_ticker} FX daily, interval=1d, "
        f"period={job['period']}; free, no key)"
    )
    manifest["venues"] = venues
    save_manifest(manifest, root)

    storage = publish_if_large(
        root,
        path,
        rows=int(len(frame)),
        date_range=[first, last],
        release_tag=f"price-data-{FETCH_DATE}",
        source=source_desc,
        log=log,
    )
    gaps = [
        item
        for item in daily_entry.get("gaps_noted", [])
        if item.get("ticker") == resolved.symbol
    ]
    return {
        "key": key,
        "path": str(path.relative_to(root)),
        "symbol": resolved.symbol,
        "yahoo_ticker": resolved.yahoo_ticker,
        "interval": "1d",
        "rows": int(len(frame)),
        "first": first,
        "last": last,
        "size_bytes": int(path.stat().st_size),
        "sha256": _sha256(path),
        "sources": [
            {
                "name": source_desc,
                "url": _yahoo_quote_url(resolved.yahoo_ticker),
                "license": YAHOO_LICENSE,
                "rows": int(len(frame)),
                "range": [first, last],
            }
        ],
        "notes": [note],
        "repaired_ohlc_rows": int(meta["repaired_ohlc_rows"]),
        "missing_trading_days_vs_SPY": int(
            (gaps[0].get("missing_trading_days_vs_SPY", 0) if gaps else 0)
        ),
        "validation": {
            "problems": [],
            "rows": int(len(frame)),
            "duplicate_dates": 0,
            "columns": list(DAILY_COLUMNS),
            "dtype": "date32 on disk",
        },
        "storage_rule": {
            "limit_bytes": storage["limit_bytes"],
            "release": bool(storage["release"]),
        },
    }


def build_ticker_fill(
    root: str | Path = ".",
    *,
    only: list[str] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Build the requested series, record skipped series with reasons, save manifest."""
    root_path = Path(root)
    selected = list(only) if only else list(BUILD_KEYS)
    bad = sorted(set(selected) - set(BUILD_KEYS))
    if bad:
        raise TickerFillError(f"unknown --only item(s): {', '.join(bad)}")
    built: dict[str, Any] = {}
    skipped: dict[str, str] = {}
    for key in selected:
        job = FILL_JOBS[key]
        log(f"[ticker-fill] {key}")
        try:
            if job["interval"] == "1d":
                info = build_daily_job(root_path, key, job, log=log)
            else:
                info = build_intraday_job(root_path, key, job, log=log)
        except TickerFillError as exc:
            skipped[key] = str(exc)
            log(f"[ticker-fill] SKIP {key}: {exc}")
            continue
        built[key] = info
        log(
            f"[ticker-fill] {key}: rows={info['rows']} bytes={info['size_bytes']} "
            f"range={info['first']}..{info['last']}"
        )

    manifest = load_manifest(root_path)
    venues = dict(manifest.get("venues") or {})
    for key, info in built.items():
        job = FILL_JOBS[key]
        resolved = resolve_symbol(job["symbol"])
        if job["interval"] == "1d":
            venues[f"daily.{resolved.symbol}"] = (
                f"Yahoo Finance via yfinance ({resolved.yahoo_ticker} FX daily, "
                f"interval=1d, period={job['period']}; free, no key)"
            )
        else:
            label = "futures" if resolved.asset_class == "future" else "equity"
            venues[f"intraday.{job['interval']}.{resolved.symbol}"] = (
                f"Yahoo Finance via yfinance ({resolved.yahoo_ticker} {label}, "
                f"interval={job['interval']}, period={job['period']}; free, no key)"
            )
    manifest["venues"] = venues

    block = dict(manifest.get(PASS_NAME) or {})
    block.update(built)
    block.update(
        {
            "pass": PASS_NAME,
            "script": SCRIPT,
            "fetch_date": FETCH_DATE,
            "free_only": True,
            "paid_spend_usd": 0,
            "login_required": False,
            "ticker_rule": TICKER_RULE,
            "skipped": skipped,
            "skipped_note": (
                "Every requested series was fetched; none skipped."
                if not skipped and not only
                else "Skipped series and reasons are in this 'skipped' map; no bar was filled."
            ),
            "cap_note": (
                "No threshold, cap or cost change; TOTAL_CAP_NEW_SYMBOLS and every other "
                "guard/cap in fetch_equity_1h.py and elsewhere were left untouched."
            ),
            "updated_at": now_utc(),
        }
    )
    manifest[PASS_NAME] = block
    save_manifest(manifest, root_path)
    return {"built": built, "skipped": skipped}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument(
        "--only",
        default=None,
        help=f"comma-separated subset of {','.join(BUILD_KEYS)} (default: all)",
    )
    args = parser.parse_args(argv)
    only = None
    if args.only:
        only = [item.strip() for item in args.only.split(",") if item.strip()]
        bad = sorted(set(only) - set(BUILD_KEYS))
        if bad:
            parser.error(f"unknown --only item(s): {', '.join(bad)}")
    result = build_ticker_fill(args.repo_root.resolve(), only=only)
    for key, info in result["built"].items():
        print(
            f"[ticker-fill] {key}: rows={info['rows']} bytes={info['size_bytes']} "
            f"range={info['first']}..{info['last']} path={info['path']}"
        )
    for key, reason in result["skipped"].items():
        print(f"[ticker-fill] skipped {key}: {reason}")
    print(f"[ticker-fill] done; built={len(result['built'])} skipped={len(result['skipped'])}; manifest updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
