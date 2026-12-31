"""Resample stored 1m/5m intraday files to whole-hour 1h equity bars.

The builder reads only local files already in ``data/intraday``. It writes
1-hour files in the same ``interval=1h/symbol=XXX/part.parquet`` layout with
the project intraday columns and dtypes, Parquet zstd level 17, and a manifest
entry for each built symbol.

Resampling rules:

- Bars are bucketed on whole clock hours in the source timezone. The session
  date and timezone are kept exactly as the source: the builder does not
  convert timestamps to another timezone or relabel dates.
- Only complete hours are kept. For a 5m source an hour needs 12 rows; for a
  1m source an hour needs 60 rows. A partial first or last hour in a session
  is dropped. Any other incomplete hour is also dropped rather than padded.
- Duplicate timestamps or out-of-order rows raise :class:`ResampleError`.
- By default, the builder selects symbols that have stored 5m or 1m files and
  a stored daily equity file, and excludes crypto pairs ending in ``-USD`` and
  non-equity daily series. In the current repository that selects ``QQQ`` and
  ``SPY``.
- When a symbol has both 5m and 1m files, 5m bars are primary (they have the
  longer history) and 1m bars only fill whole-hour timestamps missing from 5m.
  Existing stored 1h files for other symbols, such as IWM and CL, are not
  touched.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import pandas as pd

from .manifest import now_utc, update_dataset
from .storage import (
    FULL_COMPRESSION_LEVEL,
    INTRADAY_COLUMNS,
    write_parquet,
)
from .summarize import scan_intraday

SOURCE_INTERVALS = ("5m", "1m")
INTERVAL_MINUTES = {"1m": 1, "5m": 5}
EXPECTED_PER_HOUR = {"1m": 60, "5m": 12}
WHOLE_HOUR_BARS_PER_FULL_SESSION = 6

# Daily series that are indices, FX or another non-equity instrument.
NON_EQUITY_DAILY_SYMBOLS = frozenset({"XRP", "DXY", "EURUSD", "EURAUD", "VIX", "VIX3M"})


class ResampleError(ValueError):
    """Raised when a source frame fails a resample guard."""


def _intraday_path(root: Path, interval: str, symbol: str) -> Path:
    return root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def _source_files(root: Path) -> dict[str, dict[str, Path]]:
    """Map each stored 5m/1m symbol to its available source interval files."""
    found: dict[str, dict[str, Path]] = {}
    for interval in SOURCE_INTERVALS:
        base = root / "data" / "intraday" / f"interval={interval}"
        if not base.exists():
            continue
        for path in sorted(base.glob("symbol=*/part.parquet")):
            symbol = path.parent.name.split("=", 1)[1]
            found.setdefault(symbol, {})[interval] = path
    return found


def _daily_symbols(root: Path) -> set[str]:
    base = root / "data" / "daily"
    if not base.exists():
        return set()
    return {
        path.name.split("=", 1)[1]
        for path in base.glob("ticker=*")
        if (path / "part.parquet").exists()
    }


def _is_equity_symbol(symbol: str) -> bool:
    s = str(symbol).upper()
    if s in NON_EQUITY_DAILY_SYMBOLS:
        return False
    return not s.endswith("-USD")


def default_equity_symbols(root: str | Path = ".") -> list[str]:
    """Stored equity symbols with a 5m or 1m source file, ready to resample."""
    root_path = Path(root)
    daily = _daily_symbols(root_path)
    sources = _source_files(root_path)
    return sorted(
        symbol
        for symbol in sources
        if symbol in daily and _is_equity_symbol(symbol)
    )


def _validate_source(
    df: pd.DataFrame,
    source_interval: str,
    symbol: str | None,
    label: str,
) -> tuple[pd.Series, str, bool]:
    if source_interval not in SOURCE_INTERVALS:
        raise ResampleError(
            f"{label}: source interval must be one of {SOURCE_INTERVALS}, got {source_interval!r}"
        )
    if df is None or df.empty:
        raise ResampleError(f"{label}: source frame is empty")
    missing = [col for col in INTRADAY_COLUMNS if col not in df.columns]
    if missing:
        raise ResampleError(f"{label}: missing columns {missing}")

    ts = pd.to_datetime(df["timestamp"], errors="raise")
    if ts.dt.tz is None:
        raise ResampleError(
            f"{label}: timestamps are naive; source timezone is required and must be preserved"
        )

    dup_mask = ts.duplicated(keep=False)
    if dup_mask.any():
        examples = [pd.Timestamp(v).isoformat() for v in ts[dup_mask].head(3)]
        raise ResampleError(
            f"{label}: {int(dup_mask.sum())} duplicate timestamp row(s), "
            f"first examples {examples}"
        )

    if not ts.is_monotonic_increasing:
        bad_pos = int((ts.diff().dropna() < pd.Timedelta(0)).to_numpy().argmax()) + 1
        raise ResampleError(
            f"{label}: timestamps are out of order at row {bad_pos} "
            f"({pd.Timestamp(ts.iloc[bad_pos]).isoformat()} after "
            f"{pd.Timestamp(ts.iloc[bad_pos - 1]).isoformat()}); "
            "refusing to resample"
        )

    values = df["symbol"].astype(str)
    if values.nunique(dropna=False) != 1:
        raise ResampleError(f"{label}: symbol column must hold exactly one symbol")
    frame_symbol = str(values.iloc[0])
    if symbol is not None and frame_symbol != str(symbol):
        raise ResampleError(
            f"{label}: symbol column {frame_symbol!r} does not match requested symbol {symbol!r}"
        )
    resolved = str(symbol) if symbol is not None else frame_symbol

    volume_dtype = df["volume"].dtype
    if not pd.api.types.is_integer_dtype(volume_dtype) and not pd.api.types.is_float_dtype(volume_dtype):
        raise ResampleError(f"{label}: volume must be integer or float, got {volume_dtype}")

    for col in ("open", "high", "low", "close"):
        try:
            pd.to_numeric(df[col], errors="raise")
        except (TypeError, ValueError) as exc:
            raise ResampleError(f"{label}: non-numeric values in {col}") from exc
    return ts, resolved, bool(pd.api.types.is_integer_dtype(volume_dtype))


def resample_to_1h(
    df: pd.DataFrame,
    source_interval: str,
    symbol: str | None = None,
    label: str = "source",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return whole-hour 1h bars and metadata from one 1m or 5m source frame.

    The input must be timezone-aware, unique and sorted ascending. The output
    keeps the input timezone and session dates. Partial or incomplete hour
    buckets are dropped; no rows are filled, interpolated or invented.
    """
    if source_interval not in SOURCE_INTERVALS:
        raise ResampleError(
            f"{label}: source interval must be one of {SOURCE_INTERVALS}, got {source_interval!r}"
        )
    ts, sym, integer_volume = _validate_source(df, source_interval, symbol, label)
    source_tz = ts.dt.tz
    work = df.copy()
    work["timestamp"] = ts
    for col in ("open", "high", "low", "close"):
        work[col] = pd.to_numeric(work[col], errors="raise").astype("float64")
    work["volume"] = pd.to_numeric(work["volume"], errors="raise")
    work["symbol"] = sym

    # Work in the source timezone. ``floor("h")`` keeps the tz-aware labels
    # and ``dt.date`` is the calendar session date in that same timezone.
    work["bucket"] = ts.dt.floor("h")
    work["session"] = ts.dt.date

    grouped = work.groupby(["session", "bucket"], sort=True)
    bars = grouped.agg(
        open=("open", "first"),
        high=("high", "max"),
        low=("low", "min"),
        close=("close", "last"),
        volume=("volume", "sum"),
        symbol=("symbol", "last"),
        count=("open", "size"),
    ).reset_index()

    expected = EXPECTED_PER_HOUR[source_interval]
    complete = bars["count"] == expected
    first_bucket = bars.groupby("session")["bucket"].transform("min")
    last_bucket = bars.groupby("session")["bucket"].transform("max")
    partial_first = int(((bars["bucket"] == first_bucket) & ~complete).sum())
    partial_last = int(((bars["bucket"] == last_bucket) & ~complete).sum())
    dropped = bars.loc[~complete, ["session", "bucket", "count"]].copy()

    kept = bars.loc[complete].copy()
    kept["timestamp"] = pd.to_datetime(kept["bucket"]).dt.as_unit("ms")
    kept["volume"] = (
        kept["volume"].round().astype("int64")
        if integer_volume
        else kept["volume"].astype("float64")
    )
    out = kept[INTRADAY_COLUMNS].reset_index(drop=True)
    # Ensure a stable schema even when no complete bucket remains.
    if out.empty:
        out = pd.DataFrame(
            {
                "timestamp": pd.Series(pd.DatetimeIndex([], tz=source_tz).as_unit("ms")),
                "open": pd.Series([], dtype="float64"),
                "high": pd.Series([], dtype="float64"),
                "low": pd.Series([], dtype="float64"),
                "close": pd.Series([], dtype="float64"),
                "volume": pd.Series([], dtype="int64" if integer_volume else "float64"),
                "symbol": pd.Series([], dtype="string"),
            }
        )
    else:
        out["open"] = out["open"].astype("float64")
        out["high"] = out["high"].astype("float64")
        out["low"] = out["low"].astype("float64")
        out["close"] = out["close"].astype("float64")
        out["symbol"] = out["symbol"].astype("string")

    meta: dict[str, Any] = {
        "source_interval": source_interval,
        "source_rows": int(len(df)),
        "output_rows": int(len(out)),
        "expected_per_hour": int(expected),
        "timezone": str(source_tz),
        "sessions": int(bars["session"].nunique()),
        "dropped_partial_buckets": int((~complete).sum()),
        "dropped_partial_first": partial_first,
        "dropped_partial_last": partial_last,
        "dropped_examples": [
            {
                "timestamp": pd.Timestamp(row["bucket"]).isoformat(),
                "bars": int(row["count"]),
            }
            for _, row in dropped.head(5).iterrows()
        ],
        "first_bar": out["timestamp"].iloc[0].isoformat() if len(out) else None,
        "last_bar": out["timestamp"].iloc[-1].isoformat() if len(out) else None,
    }
    return out, meta


def _merge_hourly(candidates: list[tuple[str, pd.DataFrame]]) -> tuple[pd.DataFrame, dict[str, int]]:
    """Merge candidates in priority order; later frames only fill missing timestamps."""
    merged: pd.DataFrame | None = None
    used: dict[str, int] = {}
    for interval, frame in candidates:
        if frame.empty:
            used[interval] = 0
            continue
        if merged is None:
            merged = frame.copy()
            used[interval] = int(len(frame))
            continue
        have = set(merged["timestamp"])
        add = frame.loc[~frame["timestamp"].isin(have)].copy()
        used[interval] = int(len(add))
        if not add.empty:
            merged = pd.concat([merged, add], ignore_index=True)
    if merged is None:
        empty = pd.DataFrame(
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
        return empty, used
    merged = merged.sort_values("timestamp").reset_index(drop=True)
    return merged[INTRADAY_COLUMNS], used


def build_symbol_1h(root: str | Path, symbol: str) -> dict[str, Any]:
    """Build one stored 1h equity file from stored 5m and 1m files."""
    root_path = Path(root)
    sym = str(symbol).upper()
    paths = _source_files(root_path).get(sym, {})
    if not paths:
        raise ResampleError(f"{sym}: no stored 5m or 1m source file found")

    candidates: list[tuple[str, pd.DataFrame]] = []
    sources_meta: list[dict[str, Any]] = []
    interval_meta: dict[str, Any] = {}
    for interval in SOURCE_INTERVALS:
        path = paths.get(interval)
        if path is None:
            continue
        raw = pd.read_parquet(path)
        rel = str(path.relative_to(root_path))
        frame, meta = resample_to_1h(
            raw,
            interval,
            symbol=sym,
            label=f"{interval} {sym}",
        )
        candidates.append((interval, frame))
        interval_meta[interval] = meta
        first_src = pd.Timestamp(raw["timestamp"].min()).isoformat()
        last_src = pd.Timestamp(raw["timestamp"].max()).isoformat()
        sources_meta.append(
            {
                "name": (
                    f"stored intraday {interval} {sym} file resampled to "
                    "whole-hour 1h bars"
                ),
                "path": rel,
                "interval": interval,
                "rows": int(len(raw)),
                "range": [first_src, last_src],
                "whole_hour_bars": int(len(frame)),
                "rows_after_priority_merge": None,
            }
        )

    merged, used = _merge_hourly(candidates)
    if merged.empty:
        raise ResampleError(
            f"{sym}: no complete whole-hour bars remain after dropping partial buckets"
        )
    for source in sources_meta:
        source["rows_after_priority_merge"] = int(used.get(source["interval"], 0))

    out_path = _intraday_path(root_path, "1h", sym)
    write_parquet(merged, out_path, FULL_COMPRESSION_LEVEL)

    dropped_total = sum(int(interval_meta[i]["dropped_partial_buckets"]) for i in interval_meta)
    dropped_first = sum(int(interval_meta[i]["dropped_partial_first"]) for i in interval_meta)
    dropped_last = sum(int(interval_meta[i]["dropped_partial_last"]) for i in interval_meta)
    notes = [
        (
            "Derived from stored 5m/1m files in data/intraday by "
            "marketdb.resample_intraday; no download and no paid data. "
            "Whole clock-hour bars only in the source timezone (UTC): timestamps "
            "are floored to the hour, session dates and timezone match the source, "
            "and only complete hours are kept (12 source rows for 5m, 60 for 1m). "
            f"Partial first/last hour buckets dropped: {dropped_first}/{dropped_last}; "
            f"all incomplete hour buckets dropped: {dropped_total}. "
            "5m bars are primary; 1m bars fill only whole-hour timestamps absent "
            "from 5m. No bars are filled or invented."
        ),
        (
            "Source files with duplicate timestamps or out-of-order rows fail the "
            "build (ResampleError); all source frames passed those guards."
        ),
    ]
    entry = scan_intraday(
        root_path,
        interval="1h",
        symbol=sym,
        sources=sources_meta,
        pull_time=now_utc(),
        failed=[],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
        expected_bars_per_day=WHOLE_HOUR_BARS_PER_FULL_SESSION,
    )
    entry["resampling"] = {
        "method": "whole clock-hour resample in source timezone; complete hours only",
        "builder": "src/marketdb/resample_intraday.py",
        "source_intervals": [i for i, _ in candidates],
        "primary_interval": "5m",
        "fill_interval": "1m",
        "bars_from_source": {i: int(len(f)) for i, f in candidates},
        "bars_after_merge": {i: int(v) for i, v in used.items()},
        "output_rows": int(len(merged)),
        "dropped_partial_buckets": int(dropped_total),
        "dropped_partial_first": int(dropped_first),
        "dropped_partial_last": int(dropped_last),
        "timezone": interval_meta[next(iter(interval_meta))]["timezone"],
        "first_bar": pd.Timestamp(merged["timestamp"].iloc[0]).isoformat(),
        "last_bar": pd.Timestamp(merged["timestamp"].iloc[-1]).isoformat(),
        "source_interval_details": interval_meta,
    }
    update_dataset(root_path, f"intraday_1h_{sym}", entry)
    return {
        "symbol": sym,
        "path": str(out_path.relative_to(root_path)),
        "rows": int(len(merged)),
        "first": entry["date_range"][0],
        "last": entry["date_range"][1],
        "bytes": int(out_path.stat().st_size),
        "compression": {"codec": "zstd", "level": FULL_COMPRESSION_LEVEL},
        "dropped_partial_buckets": int(dropped_total),
        "dropped_partial_first": int(dropped_first),
        "dropped_partial_last": int(dropped_last),
        "bars_from_source": entry["resampling"]["bars_from_source"],
        "bars_after_merge": entry["resampling"]["bars_after_merge"],
    }


def build_resampled_1h(
    root: str | Path = ".",
    symbols: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Build 1h equity files for ``symbols`` (default: stored equity sources)."""
    root_path = Path(root)
    selected = (
        sorted({str(s).upper() for s in symbols})
        if symbols
        else default_equity_symbols(root_path)
    )
    if not selected:
        raise ResampleError("no equity symbols with stored 5m or 1m files found")
    return [build_symbol_1h(root_path, symbol) for symbol in selected]


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=repo_root)
    parser.add_argument(
        "--symbols",
        nargs="+",
        help="Symbols to build (default: stored equity symbols with 5m/1m files)",
    )
    args = parser.parse_args(argv)
    results = build_resampled_1h(args.repo_root.resolve(), args.symbols)
    for result in results:
        print(
            f"[resample 1h {result['symbol']}] rows={result['rows']} "
            f"range={result['first']}..{result['last']} bytes={result['bytes']} "
            f"partial_dropped={result['dropped_partial_buckets']}"
        )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
