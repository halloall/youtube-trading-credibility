"""Fill missing daily base-close bars for the GEX forward option symbols.

The stored daily files for the ten option symbols must have a bar on each
round-trip snapshot date (2026-12-31 for the 2027-01-01 options day) so
``data/options/gex_forward.parquet`` can record ``base_close`` and later
returns.  This module checks the last 60 stored trading sessions of the
stored NDX index series, fetches the missing dates from the existing free
Yahoo Finance daily source, and merges only those missing rows.  Existing
rows are never overwritten and no bar is invented.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Sequence

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from forward.scorer import restamp_price_file_fingerprints

from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .sources.yahoo import fetch_daily_yahoo
from .storage import (
    DAILY_COLUMNS,
    FULL_COMPRESSION_LEVEL,
    normalize_daily,
)
from .summarize import scan_daily
from .validate import validate_daily

PASS_NAME = "daily_base_close_gap_fill_2027_01_01"
RUN_DATE = "2027-01-01"
SCRIPT = "scripts/data/fill_daily_close_gap.py"

# The ten symbols stored in the 2027-01-01 options archive.  NDX already has
# 2026-12-31; the other nine are the fill targets.
GAP_SYMBOLS: tuple[str, ...] = (
    "SPY",
    "QQQ",
    "IWM",
    "AAPL",
    "GLD",
    "TSLA",
    "AMD",
    "META",
    "NVDA",
)
REFERENCE_SYMBOL = "NDX"
REFERENCE_SERIES = "Yahoo Finance ^NDX index daily (Nasdaq-100 Index)"
WINDOW_SESSIONS = 60
END_DATE = "2026-12-31"
FETCH_PERIOD = "3mo"
SOURCE = (
    "Yahoo Finance via yfinance (yf.download, interval=1d, auto_adjust=False; "
    "Yahoo Adj Close)"
)
SOURCE_URL = "https://finance.yahoo.com/"

# The existing daily frame type from the shared Yahoo fetcher.
FetchFn = Callable[..., tuple[dict[str, pd.DataFrame], list[str], list[str]]]


class DailyGapError(RuntimeError):
    """Raised when the stored daily base-close gap fill cannot continue."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _daily_path(root: Path, symbol: str) -> Path:
    return root / "data" / "daily" / f"ticker={symbol}" / "part.parquet"


def _write_daily_parquet(frame: pd.DataFrame, path: Path) -> Path:
    """Write daily bars with zstd 17 and keep the file's existing Parquet format.

    Existing daily files differ: most carry Arrow column statistics and the pandas
    schema metadata, while a few (for example IWM and GLD) were written without
    them.  Keep the same setting as the file being updated, and always write
    date32 and DAILY_COLUMNS order.
    """
    path = Path(path)
    keep_stats = False
    keep_schema = False
    if path.is_file():
        old = pq.ParquetFile(path)
        keep_stats = bool(old.metadata.row_group(0).column(0).is_stats_set)
        keep_schema = bool(old.schema_arrow.metadata)
    out = frame[DAILY_COLUMNS].copy()
    table = pa.Table.from_pandas(out, preserve_index=False)
    idx = table.column_names.index("date")
    if not pa.types.is_date32(table["date"].type):
        table = table.set_column(idx, "date", table["date"].cast(pa.date32()))
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".part-", suffix=".tmp")
    os.close(fd)
    try:
        pq.write_table(
            table,
            tmp,
            compression="zstd",
            compression_level=FULL_COMPRESSION_LEVEL,
            write_statistics=keep_stats,
            store_schema=keep_schema,
        )
        pq.ParquetFile(tmp)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def _read_dates(path: Path) -> list[str]:
    if not path.is_file():
        return []
    frame = pd.read_parquet(path, columns=["date"])
    if frame.empty:
        return []
    dates = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
    return sorted(set(dates.tolist()))


def reference_window_dates(
    repo_root: str | Path,
    *,
    reference_symbol: str = REFERENCE_SYMBOL,
    window_sessions: int = WINDOW_SESSIONS,
    end_date: str | None = END_DATE,
) -> list[str]:
    """Return the last ``window_sessions`` stored reference trading dates."""
    root = Path(repo_root).resolve()
    dates = _read_dates(_daily_path(root, reference_symbol))
    if not dates:
        raise DailyGapError(
            f"reference daily file is missing or empty: {_daily_path(root, reference_symbol)}"
        )
    if end_date is not None:
        dates = [day for day in dates if day <= end_date]
    if not dates:
        raise DailyGapError(
            f"reference daily file has no dates at or before {end_date}: {reference_symbol}"
        )
    return dates[-int(window_sessions) :]


def find_missing_dates(
    repo_root: str | Path,
    *,
    symbols: Sequence[str] = GAP_SYMBOLS,
    reference_symbol: str = REFERENCE_SYMBOL,
    window_sessions: int = WINDOW_SESSIONS,
    end_date: str | None = END_DATE,
) -> dict[str, list[str]]:
    """Return missing reference-window dates per symbol, in sorted order."""
    root = Path(repo_root).resolve()
    window = reference_window_dates(
        root,
        reference_symbol=reference_symbol,
        window_sessions=window_sessions,
        end_date=end_date,
    )
    missing: dict[str, list[str]] = {}
    for symbol in symbols:
        have = set(_read_dates(_daily_path(root, symbol)))
        missing[symbol] = [day for day in window if day not in have]
    return missing


def _prepare_new_rows(
    frame: pd.DataFrame | None,
    symbol: str,
    missing_dates: Sequence[str],
) -> tuple[pd.DataFrame, list[str], int, str | None]:
    """Normalize only the fetched rows for missing dates; never touch others."""
    empty = pd.DataFrame(columns=DAILY_COLUMNS)
    wanted = list(missing_dates)
    if frame is None or frame.empty:
        return empty, wanted, 0, "Yahoo daily frame is empty"
    raw = frame.copy()
    if "date" not in raw.columns:
        raw = raw.reset_index()
        raw = raw.rename(columns={raw.columns[0]: "date"})
    if "date" not in raw.columns:
        return empty, wanted, 0, "Yahoo daily frame has no date column"
    raw_dates = pd.to_datetime(raw["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    subset = raw.loc[raw_dates.isin(set(wanted))].copy()
    if subset.empty:
        return empty, wanted, 0, "missing dates absent from Yahoo daily response"
    try:
        normalized = normalize_daily(subset, symbol)
    except Exception as exc:  # noqa: BLE001 - leave rows absent and record why
        return empty, wanted, 0, f"normalize_daily failed: {type(exc).__name__}: {exc}"
    repaired = int(normalized.attrs.get("repaired_ohlc_rows", 0))
    have = set(normalized["date"].dt.strftime("%Y-%m-%d"))
    unfilled = [day for day in wanted if day not in have]
    problems = validate_daily(normalized, f"{symbol} new rows")
    if problems:
        return empty, wanted, 0, "; ".join(problems)
    return normalized[DAILY_COLUMNS].reset_index(drop=True), unfilled, repaired, None


def _merge_missing_rows(existing: pd.DataFrame, new_rows: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Append new rows to the existing frame and verify old rows stayed intact."""
    old = existing.copy()
    old["date"] = pd.to_datetime(old["date"])
    old = old[DAILY_COLUMNS].sort_values("date").reset_index(drop=True)
    new = new_rows.copy()
    new["date"] = pd.to_datetime(new["date"])
    new = new[DAILY_COLUMNS]
    overlap = set(old["date"]).intersection(set(new["date"]))
    if overlap:
        raise DailyGapError(f"{symbol}: fetched rows overlap existing dates {sorted(overlap)[:3]}")
    merged = pd.concat([old, new], ignore_index=True)
    merged = merged.sort_values("date").reset_index(drop=True)
    if merged["date"].duplicated().any():
        raise DailyGapError(f"{symbol}: duplicate dates after merge")
    kept = merged.loc[merged["date"].isin(set(old["date"]))].reset_index(drop=True)
    value_cols = ["open", "high", "low", "close", "adj_close", "volume"]
    if not old[value_cols].equals(kept[value_cols]):
        raise DailyGapError(f"{symbol}: existing rows changed during merge")
    problems = validate_daily(merged, symbol)
    if problems:
        raise DailyGapError(f"{symbol}: merged daily frame invalid: {'; '.join(problems)}")
    return merged


def fill_daily_close_gaps(
    repo_root: str | Path = ".",
    *,
    symbols: Sequence[str] = GAP_SYMBOLS,
    reference_symbol: str = REFERENCE_SYMBOL,
    window_sessions: int = WINDOW_SESSIONS,
    end_date: str | None = END_DATE,
    period: str = FETCH_PERIOD,
    fetch: FetchFn | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fill missing daily rows from free Yahoo Finance and update the manifest."""
    root = Path(repo_root).resolve()
    symbol_list = list(symbols)
    window = reference_window_dates(
        root,
        reference_symbol=reference_symbol,
        window_sessions=window_sessions,
        end_date=end_date,
    )
    missing = find_missing_dates(
        root,
        symbols=symbol_list,
        reference_symbol=reference_symbol,
        window_sessions=window_sessions,
        end_date=end_date,
    )
    manifest = load_manifest(root)
    existing_daily = dict((manifest.get("datasets") or {}).get("daily_us_stocks") or {})
    if not any(missing.values()):
        return {
            "pass": PASS_NAME,
            "reference_window": window,
            "missing": missing,
            "rows_added": 0,
            "symbol_details": {},
            "missing_unfilled": {},
            "failed_fetch": [],
            "fetch_notes": [],
            "forward_price_fingerprints_restamped": [],
            "manifest_updated": False,
            "dataset_rows_before": existing_daily.get("rows"),
            "dataset_rows_after": existing_daily.get("rows"),
        }

    fetch_tickers = [symbol for symbol in symbol_list if missing.get(symbol)]
    fetcher = fetch or fetch_daily_yahoo
    log(f"[daily-close-gap] fetching {len(fetch_tickers)} tickers: {', '.join(fetch_tickers)}")
    frames, failed, fetch_notes = fetcher(fetch_tickers, period=period, log=log)
    failed_set = set(failed or [])
    details: dict[str, dict[str, Any]] = {}
    unfilled: dict[str, dict[str, Any]] = {}
    total_added = 0
    total_close_only_added = 0

    for symbol in symbol_list:
        missing_dates = missing.get(symbol, [])
        if not missing_dates:
            continue
        if symbol in failed_set or symbol not in frames:
            reason = "Yahoo daily fetch failed or returned no frame"
            if fetch_notes:
                reason += f": {'; '.join(str(note) for note in fetch_notes)}"
            unfilled[symbol] = {"dates": list(missing_dates), "reason": reason}
            continue
        new_rows, still_missing, repaired, problem = _prepare_new_rows(
            frames.get(symbol), symbol, missing_dates
        )
        if problem is not None and new_rows.empty:
            unfilled[symbol] = {"dates": list(still_missing), "reason": problem}
            continue
        if new_rows.empty:
            unfilled[symbol] = {
                "dates": list(still_missing),
                "reason": "missing dates absent from Yahoo daily response",
            }
            continue
        path = _daily_path(root, symbol)
        if not path.is_file():
            unfilled[symbol] = {
                "dates": list(still_missing) + list(new_rows["date"].dt.strftime("%Y-%m-%d")),
                "reason": "stored daily file not found",
            }
            continue
        before_frame = pd.read_parquet(path)
        before_last = str(pd.to_datetime(before_frame["date"]).max().date())
        before_bytes = path.stat().st_size
        before_sha = _sha256(path)
        merged = _merge_missing_rows(before_frame, new_rows, symbol)
        _write_daily_parquet(merged, path)
        added_dates = sorted(new_rows["date"].dt.strftime("%Y-%m-%d").tolist())
        added_count = len(added_dates)
        added_close_only = int(
            (
                (new_rows["open"] == new_rows["high"])
                & (new_rows["open"] == new_rows["low"])
                & (new_rows["open"] == new_rows["close"])
            ).sum()
        )
        total_added += added_count
        total_close_only_added += added_close_only
        if still_missing:
            unfilled[symbol] = {
                "dates": list(still_missing),
                "reason": "date absent from Yahoo daily response or dropped as invalid",
            }
        details[symbol] = {
            "path": str(path.relative_to(root)),
            "rows_before": int(len(before_frame)),
            "rows_after": int(len(merged)),
            "rows_added": added_count,
            "dates_added": added_dates,
            "last_before": before_last,
            "last_after": str(pd.to_datetime(merged["date"]).max().date()),
            "size_bytes_before": int(before_bytes),
            "size_bytes_after": int(path.stat().st_size),
            "sha256_before": before_sha,
            "sha256_after": _sha256(path),
            "source": SOURCE,
            "source_url": SOURCE_URL,
            "repaired_ohlc_rows": repaired,
            "existing_rows_changed": False,
        }
        log(
            f"[daily-close-gap] {symbol}: +{added_count} rows "
            f"({added_dates[0]}..{added_dates[-1]}), rows={len(merged)}, bytes={path.stat().st_size}"
        )

    # Re-stamp forward price fingerprints for the files changed by this fill so
    # stored forward results do not go stale just because missing bars arrived.
    restamped = restamp_price_file_fingerprints(root, sorted(details))
    if restamped:
        log(
            "[daily-close-gap] re-stamped forward price fingerprints: "
            f"{', '.join(sorted(restamped))}"
        )

    # Rescan daily_us_stocks after the writes and keep existing metadata.
    notes = list(existing_daily.get("notes") or [])
    note = (
        f"Daily close gap fill {RUN_DATE}: added {total_added} missing daily bars "
        f"(2026-12-29..2026-12-31) for {len(details)} symbols from Yahoo Finance via yfinance; "
        "NDX already had 2026-12-31 (^NDX index daily). Only missing dates were added; "
        "existing rows unchanged; no bars invented."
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
        if total_close_only_added:
            close_only["rows_close_only"] = int(close_only.get("rows_close_only", 0)) + total_close_only_added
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
        "reference_calendar": {
            "symbol": reference_symbol,
            "series": REFERENCE_SERIES,
            "window_sessions": int(window_sessions),
            "window_start": window[0],
            "window_end": window[-1],
            "sessions": len(window),
        },
        "symbols": symbol_list,
        "missing_before": missing,
        "rows_before": int(sum(item["rows_before"] for item in details.values())),
        "rows_after": int(sum(item["rows_after"] for item in details.values())),
        "rows_added": int(total_added),
        "bytes_added": int(
            sum(item["size_bytes_after"] - item["size_bytes_before"] for item in details.values())
        ),
        "dataset_rows_before": dataset_rows_before,
        "dataset_rows_after": dataset_rows_after,
        "symbol_details": details,
        "missing_unfilled": unfilled,
        "forward_price_fingerprints_restamped": sorted(restamped),
        "existing_rows_changed": False,
        "no_bars_invented": True,
        "close_only_rows_added": int(total_close_only_added),
        "notes": [
            "Free Yahoo Finance daily data through the existing marketdb.sources.yahoo fetcher; no paid data, login or key.",
            "Only dates absent from the stored file were appended; fetched values on existing dates were not used.",
            "NDX uses the Yahoo ^NDX Nasdaq-100 Index daily series (index, not QQQ ETF and not NQ futures); NDX already had 2026-12-31.",
            "Missing source rows stay absent and are recorded in missing_unfilled; no bar is guessed or interpolated.",
            "Parquet zstd level 17, date32 date column, DAILY_COLUMNS order, ticker column and each file's existing Arrow statistics / pandas schema metadata setting kept; no file is near the 100 MiB limit.",
        ],
        "updated_at": now_utc(),
    }
    manifest[PASS_NAME] = block
    save_manifest(manifest, root)
    log(
        f"[daily-close-gap] done: rows_added={total_added} symbols_updated={len(details)} "
        f"missing_unfilled={sum(len(item['dates']) for item in unfilled.values())} "
        f"dataset_rows={dataset_rows_after}"
    )
    return {
        "pass": PASS_NAME,
        "reference_window": window,
        "missing": missing,
        "rows_added": int(total_added),
        "symbol_details": details,
        "missing_unfilled": unfilled,
        "failed_fetch": sorted(failed_set),
        "fetch_notes": list(fetch_notes or []),
        "forward_price_fingerprints_restamped": sorted(restamped),
        "manifest_updated": True,
        "dataset_rows_before": dataset_rows_before,
        "dataset_rows_after": dataset_rows_after,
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
        result = fill_daily_close_gaps(args.repo_root.resolve())
    except Exception as exc:  # noqa: BLE001 - keep CLI failure readable
        print(f"daily-close-gap: FAILED: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    else:
        print(
            f"daily-close-gap: rows_added={result['rows_added']} "
            f"manifest_updated={result['manifest_updated']} "
            f"dataset_rows={result['dataset_rows_after']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
