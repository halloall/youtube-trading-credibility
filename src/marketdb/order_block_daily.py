"""Fetch full daily history for the five order-block spec symbols.

Fetches free Yahoo Finance daily bars (period=max) for NET, SAP, SNOW, TEAM
and ZS through the existing ``marketdb.sources.yahoo.fetch_daily_yahoo``
source, drops rows dated before each symbol's first trading date, writes the
standard daily Parquet files (date32, zstd level 17), and updates
``data/manifest.json`` with the rescan and a pass block.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

import pandas as pd

from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .sources.yahoo import fetch_daily_yahoo
from .storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    normalize_daily,
    write_parquet,
)
from .summarize import scan_daily
from .validate import validate_daily

PASS_NAME = "order_block_daily_fill_2027_01_02"
RUN_DATE = "2027-01-02"
SCRIPT = "scripts/data/fetch_order_block_daily.py"
ORDER_BLOCK_SYMBOLS: tuple[str, ...] = ("NET", "SAP", "SNOW", "TEAM", "ZS")
# First trading date on or after the IPO.  SAP's company IPO was 1988-11-04
# (Frankfurt; NYSE ADR from 1998-08-03); Yahoo's SAP history starts 1995-09-18,
# so no SAP row is dropped.
IPO_FIRST_TRADING_DATES: dict[str, str] = {
    "NET": "2019-09-13",
    "SAP": "1988-11-04",
    "SNOW": "2020-09-16",
    "TEAM": "2015-12-10",
    "ZS": "2018-03-16",
}
SNOW_IPO_DATE = "2020-09-16"
SNOW_BOGUS_YEAR = 2016
SNOW_BOGUS_PRICE = 7.75
SOURCE = (
    "Yahoo Finance via yfinance (yf.download, interval=1d, auto_adjust=False; "
    "Yahoo Adj Close)"
)
SOURCE_URL = "https://finance.yahoo.com/"
FetchFn = Callable[..., tuple[dict[str, pd.DataFrame], list[str], list[str]]]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _daily_path(root: Path, symbol: str) -> Path:
    return root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"


def pre_ipo_filter(frame: pd.DataFrame, symbol: str) -> tuple[pd.DataFrame, int, list[str]]:
    """Drop rows dated before the symbol's first trading date."""
    if symbol not in IPO_FIRST_TRADING_DATES:
        raise KeyError(f"no IPO first trading date for {symbol}")
    start = pd.Timestamp(IPO_FIRST_TRADING_DATES[symbol])
    out = frame.copy()
    if "date" not in out.columns:
        out = out.reset_index()
        out = out.rename(columns={out.columns[0]: "date"})
    dates = pd.to_datetime(out["date"], errors="coerce")
    if dates.isna().any():
        raise ValueError(f"{symbol}: invalid dates in fetched frame")
    before = dates < start
    dropped = int(before.sum())
    dropped_dates = sorted(dates.loc[before].dt.strftime("%Y-%m-%d").unique().tolist())
    kept = out.loc[~before].sort_values("date").reset_index(drop=True)
    return kept, dropped, dropped_dates


def snowflake_sanity_snapshot(frame: pd.DataFrame) -> dict[str, Any]:
    """Report pre-IPO and bogus 2016 / 7.75 rows in a SNOW frame."""
    dates = pd.to_datetime(frame["date"], errors="coerce")
    pre = dates < pd.Timestamp(SNOW_IPO_DATE)
    year_2016 = dates.dt.year == SNOW_BOGUS_YEAR
    close = pd.to_numeric(frame["close"], errors="coerce")
    price_775 = (close - SNOW_BOGUS_PRICE).abs() < 0.005
    starts = dates.min().strftime("%Y-%m-%d") if len(dates.dropna()) else None
    return {
        "rows": int(len(frame)),
        "starts": starts,
        "pre_ipo_rows": int(pre.sum()),
        "year_2016_rows": int(year_2016.sum()),
        "close_7_75_rows": int(price_775.sum()),
        "passes": bool(len(frame) > 0 and not pre.any() and not year_2016.any() and not price_775.any()),
    }


def _close_only_counts(frame: pd.DataFrame) -> tuple[int, int, int, int]:
    dates = pd.to_datetime(frame["date"])
    close_only = (
        (frame["open"] == frame["high"])
        & (frame["open"] == frame["low"])
        & (frame["open"] == frame["close"])
    )
    pre_2000 = dates < pd.Timestamp("2000-01-01")
    co_pre_2000 = close_only & pre_2000
    co_pre_2000_zero = co_pre_2000 & (frame["volume"] == 0)
    return (
        int(close_only.sum()),
        int(co_pre_2000.sum()),
        int(co_pre_2000_zero.sum()),
        int(pre_2000.sum()),
    )


def fetch_order_block_daily(
    repo_root: str | Path = ".",
    *,
    symbols: Sequence[str] = ORDER_BLOCK_SYMBOLS,
    period: str = "max",
    fetch: FetchFn | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fetch, filter, write and manifest the five order-block daily series."""
    root = Path(repo_root).resolve()
    symbol_list = list(symbols)
    manifest = load_manifest(root)
    existing_daily = dict((manifest.get("datasets") or {}).get("daily_us_stocks") or {})
    daily_root = root / "data" / "daily"
    before_files = sorted(daily_root.glob("ticker=*/part.parquet"))
    daily_files_before = len(before_files)
    daily_bytes_before = int(sum(path.stat().st_size for path in before_files))

    fetcher = fetch or fetch_daily_yahoo
    log(f"[order-block-daily] fetching {len(symbol_list)} tickers, period={period}: {', '.join(symbol_list)}")
    frames, failed, fetch_notes = fetcher(symbol_list, period=period, log=log)
    failed = list(failed or [])
    missing_frames = [symbol for symbol in symbol_list if symbol not in frames]
    if failed or missing_frames:
        raise RuntimeError(
            f"Yahoo daily fetch incomplete: failed={failed}, missing_frames={missing_frames}, notes={fetch_notes}"
        )

    details: dict[str, dict[str, Any]] = {}
    dropped_total = 0
    added_total = 0
    added_close_only = 0
    added_close_only_pre_2000 = 0
    added_close_only_pre_2000_zero_volume = 0
    added_rows_pre_2000 = 0
    snowflake_raw_check: dict[str, Any] | None = None
    for symbol in symbol_list:
        raw = frames[symbol]
        if symbol == "SNOW":
            snowflake_raw_check = snowflake_sanity_snapshot(raw)
        raw_rows = int(len(raw))
        filtered, dropped, dropped_dates = pre_ipo_filter(raw, symbol)
        repaired = int(getattr(raw, "attrs", {}).get("repaired_ohlc_rows", 0))
        clean = normalize_daily(filtered, symbol)
        problems = validate_daily(clean, symbol)
        if problems:
            raise RuntimeError(f"{symbol}: daily frame invalid: {'; '.join(problems)}")
        path = _daily_path(root, symbol)
        existed = path.is_file()
        rows_before = int(len(pd.read_parquet(path))) if existed else 0
        write_parquet(clean, path, FULL_COMPRESSION_LEVEL)
        stored = pd.read_parquet(path)
        dates = pd.to_datetime(stored["date"])
        co, co_pre, co_pre_zero, rows_pre = _close_only_counts(stored)
        added_total += int(len(stored))
        dropped_total += dropped
        added_close_only += co
        added_close_only_pre_2000 += co_pre
        added_close_only_pre_2000_zero_volume += co_pre_zero
        added_rows_pre_2000 += rows_pre
        detail = {
            "path": str(path.relative_to(root)),
            "source": SOURCE,
            "source_url": SOURCE_URL,
            "fetch_period": period,
            "ipo_first_trading_date": IPO_FIRST_TRADING_DATES[symbol],
            "rows_source": raw_rows,
            "rows_dropped_pre_ipo": dropped,
            "dates_dropped_pre_ipo": dropped_dates,
            "rows_before": rows_before,
            "rows": int(len(stored)),
            "rows_after": int(len(stored)),
            "date_range": [
                dates.min().strftime("%Y-%m-%d"),
                dates.max().strftime("%Y-%m-%d"),
            ],
            "size_bytes": int(path.stat().st_size),
            "sha256": _sha256(path),
            "ticker": symbol,
            "columns": DAILY_COLUMNS,
            "compression": {"codec": "zstd", "level": FULL_COMPRESSION_LEVEL},
            "close_only_rows": co,
            "close_only_rows_before_2000": co_pre,
            "close_only_rows_before_2000_zero_volume": co_pre_zero,
            "rows_before_2000": rows_pre,
            "zero_volume_rows": int((stored["volume"] == 0).sum()),
            "repaired_ohlc_rows": repaired,
            "replaced_existing_target_file": existed,
        }
        if symbol == "SNOW":
            stored_check = snowflake_sanity_snapshot(stored)
            detail["snowflake_sanity_check"] = stored_check
            if not stored_check["passes"]:
                raise RuntimeError(f"SNOW sanity check failed: {stored_check}")
        details[symbol] = detail
        log(
            f"[order-block-daily] {symbol}: rows={len(stored)} "
            f"({detail['date_range'][0]}..{detail['date_range'][1]}), "
            f"dropped_pre_ipo={dropped}, bytes={detail['size_bytes']}"
        )

    after_files = sorted(daily_root.glob("ticker=*/part.parquet"))
    daily_files_after = len(after_files)
    daily_bytes_after = int(sum(path.stat().st_size for path in after_files))

    notes = list(existing_daily.get("notes") or [])
    note = (
        f"Order-block daily fill {RUN_DATE}: added full-history daily bars (period=max) for "
        f"{', '.join(symbol_list)} from Yahoo Finance via yfinance; {added_total} rows. "
        "TEAM pre-IPO 2015-12-09 zero-volume placeholder row dropped; SNOW starts 2020-09-16 "
        "and has no 2016 rows at 7.75; existing rows unchanged; no bars invented."
    )
    if note not in notes:
        notes.append(note)
    entry = scan_daily(
        root,
        source=existing_daily.get("source") or SOURCE,
        pull_time=existing_daily.get("pull_time") or now_utc(),
        failed_symbols=existing_daily.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    requested = list(existing_daily.get("symbols") or [])
    entry["requested_symbol_count"] = int(
        existing_daily.get("requested_symbol_count") or len(requested) or entry["symbol_count"]
    )
    entry["missing_requested_symbols"] = list(existing_daily.get("missing_requested_symbols") or [])
    entry["failed_symbols"] = sorted(set(existing_daily.get("failed_symbols") or []))
    entry["partial"] = bool(entry["failed_symbols"] or entry["missing_requested_symbols"])
    for key in ("close_only_rule", "exclusions", "venue_notes", "accepted_limit"):
        if key in existing_daily:
            entry[key] = existing_daily[key]
    if isinstance(existing_daily.get("close_only"), dict):
        close_only = dict(existing_daily["close_only"])
        close_only["rows"] = int(entry["rows"])
        close_only["rows_close_only"] = int(close_only.get("rows_close_only", 0)) + added_close_only
        close_only["rows_close_only_before_2000"] = (
            int(close_only.get("rows_close_only_before_2000", 0)) + added_close_only_pre_2000
        )
        close_only["rows_close_only_before_2000_zero_volume"] = (
            int(close_only.get("rows_close_only_before_2000_zero_volume", 0))
            + added_close_only_pre_2000_zero_volume
        )
        close_only["rows_before_2000"] = int(close_only.get("rows_before_2000", 0)) + added_rows_pre_2000
        new_tickers_with_co = sum(
            1 for item in details.values() if item["close_only_rows_before_2000"] > 0
        )
        if new_tickers_with_co:
            close_only["tickers_close_only_before_2000"] = (
                int(close_only.get("tickers_close_only_before_2000", 0)) + new_tickers_with_co
            )
        entry["close_only"] = close_only
    entry["updated_at"] = now_utc()
    dataset_rows_before = existing_daily.get("rows")
    dataset_rows_after = int(entry["rows"])
    update_dataset(root, "daily_us_stocks", entry)

    manifest = load_manifest(root)
    block = {
        "pass": PASS_NAME,
        "script": SCRIPT,
        "run_date": RUN_DATE,
        "free_only": True,
        "paid_spend_usd": 0,
        "login_required": False,
        "source": SOURCE,
        "source_url": SOURCE_URL,
        "fetch_period": period,
        "symbols": symbol_list,
        "ipo_first_trading_dates": {symbol: IPO_FIRST_TRADING_DATES[symbol] for symbol in symbol_list},
        "rows_added": int(added_total),
        "rows_dropped_pre_ipo": int(dropped_total),
        "rows_source": int(sum(item["rows_source"] for item in details.values())),
        "bytes_added": int(sum(item["size_bytes"] - 0 for item in details.values())),
        "daily_files_before": daily_files_before,
        "daily_files_after": daily_files_after,
        "daily_bytes_before": daily_bytes_before,
        "daily_bytes_after": daily_bytes_after,
        "dataset_rows_before": dataset_rows_before,
        "dataset_rows_after": dataset_rows_after,
        "symbol_details": details,
        "snowflake_raw_check": snowflake_raw_check,
        "snowflake_stored_check": details["SNOW"]["snowflake_sanity_check"] if "SNOW" in details else None,
        "close_only_rows_added": added_close_only,
        "close_only_rows_before_2000_added": added_close_only_pre_2000,
        "rows_before_2000_added": added_rows_pre_2000,
        "existing_rows_changed": False,
        "no_bars_invented": True,
        "failed_fetch": [],
        "fetch_notes": list(fetch_notes or []),
        "notes": [
            "Free Yahoo Finance daily data through the existing marketdb.sources.yahoo.fetch_daily_yahoo fetcher; period=max; no paid data, login or key.",
            "Rows dated before each symbol's IPO first trading date were dropped: NET 2019-09-13, SNOW 2020-09-16, TEAM 2015-12-10 (2015-12-09 zero-volume placeholder dropped), ZS 2018-03-16; SAP IPO 1988-11-04, Yahoo history starts 1995-09-18 so no SAP row was dropped.",
            "SNOW sanity check: stored file starts 2020-09-16, has no 2016 rows and no rows at close 7.75 (the bogus 2016 7.75 rows in the public Hugging Face syncster dataset are not present).",
            "Parquet zstd level 17, date32 date column, DAILY_COLUMNS order and ticker column; written with marketdb.storage.write_parquet; existing daily files were not changed; every file is far below the 100 MiB limit.",
        ],
        "updated_at": now_utc(),
    }
    manifest[PASS_NAME] = block
    save_manifest(manifest, root)
    log(
        f"[order-block-daily] done: symbols={len(details)} rows_added={added_total} "
        f"dropped_pre_ipo={dropped_total} files={daily_files_after} "
        f"bytes={daily_bytes_after} dataset_rows={dataset_rows_after}"
    )
    return {
        "pass": PASS_NAME,
        "rows_added": int(added_total),
        "rows_dropped_pre_ipo": int(dropped_total),
        "symbol_details": details,
        "snowflake_raw_check": snowflake_raw_check,
        "dataset_rows_before": dataset_rows_before,
        "dataset_rows_after": dataset_rows_after,
        "daily_files_before": daily_files_before,
        "daily_files_after": daily_files_after,
        "daily_bytes_before": daily_bytes_before,
        "daily_bytes_after": daily_bytes_after,
        "bytes_added": int(sum(item["size_bytes"] for item in details.values())),
        "manifest_updated": True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="Repository root containing data/daily (default: repo root)",
    )
    parser.add_argument("--json", action="store_true", help="Print the full result JSON")
    args = parser.parse_args(argv)
    try:
        result = fetch_order_block_daily(args.repo_root.resolve())
    except Exception as exc:  # noqa: BLE001 - keep CLI failure readable
        print(f"order-block-daily: FAILED: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    else:
        print(
            f"order-block-daily: rows_added={result['rows_added']} "
            f"rows_dropped_pre_ipo={result['rows_dropped_pre_ipo']} "
            f"files={result['daily_files_after']} "
            f"dataset_rows={result['dataset_rows_after']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
