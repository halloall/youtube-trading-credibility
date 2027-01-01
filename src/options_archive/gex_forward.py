"""Forward record of stored CBOE-derived GEX snapshots and later returns.

One row is stored per stored options day and symbol in
``data/options/gex_forward.parquet``.  The row uses the symbol-wide GEX row:
``scope=both_roots`` when a symbol has more than one option root, otherwise
its single ``scope=root`` row.  Derived GEX values are copied from that row.
The spot price comes from the stored ``chains.parquet`` because
``gex.parquet`` does not keep it.

Return fields are close-to-close returns from the daily close on the snapshot
date to the close of the 1st, 5th, 21st and 63rd stored daily bar after that
date (next day, 1 week, 1 month and 1 quarter).  A horizon stays ``null``
while the daily bars do not yet reach it, or when the base close is missing.
The file is rewritten idempotently: a row key is ``(date, symbol)``, so a
rerun updates returns in place and never duplicates a row.

This module only records data.  It makes no predictive claim.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

import pyarrow as pa
import pyarrow.parquet as pq

GEX_FORWARD_COLUMNS = (
    "date",
    "symbol",
    "option_root",
    "scope",
    "snapshot_date",
    "snapshot_timestamp",
    "net_gex",
    "call_gex",
    "put_gex",
    "total_open_interest",
    "gamma_flip_strike",
    "underlying_price",
    "flip_distance_pct",
    "base_close",
    "return_next_day",
    "return_1w",
    "return_1m",
    "return_1q",
)

# Return column, number of stored daily bars after the snapshot date.
RETURN_HORIZONS: tuple[tuple[str, int], ...] = (
    ("return_next_day", 1),
    ("return_1w", 5),
    ("return_1m", 21),
    ("return_1q", 63),
)
RETURN_FIELDS = tuple(field for field, _bars in RETURN_HORIZONS)

GEX_FORWARD_SCHEMA = pa.schema(
    [
        pa.field("date", pa.string()),
        pa.field("symbol", pa.string()),
        pa.field("option_root", pa.string()),
        pa.field("scope", pa.string()),
        pa.field("snapshot_date", pa.string()),
        pa.field("snapshot_timestamp", pa.string()),
        pa.field("net_gex", pa.float64()),
        pa.field("call_gex", pa.float64()),
        pa.field("put_gex", pa.float64()),
        pa.field("total_open_interest", pa.int64()),
        pa.field("gamma_flip_strike", pa.float64()),
        pa.field("underlying_price", pa.float64()),
        pa.field("flip_distance_pct", pa.float64()),
        pa.field("base_close", pa.float64()),
        pa.field("return_next_day", pa.float64()),
        pa.field("return_1w", pa.float64()),
        pa.field("return_1m", pa.float64()),
        pa.field("return_1q", pa.float64()),
    ]
)

GEX_SCOPE_ROOT = "root"
GEX_SCOPE_BOTH_ROOTS = "both_roots"


def _finite_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _as_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10])
    except ValueError:
        return None


def _date_text(value: Any) -> str | None:
    parsed = _as_date(value)
    return parsed.isoformat() if parsed is not None else None


def _text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    text = str(value).strip()
    return text or None


def load_daily_closes(daily_dir: str | Path, symbol: str) -> dict[date, float]:
    """Read stored daily closes for one symbol keyed by trading date."""
    path = Path(daily_dir) / f"ticker={symbol}" / "part.parquet"
    if not path.is_file():
        return {}
    table = pq.read_table(str(path), columns=["date", "close"])
    closes: dict[date, float] = {}
    for row in table.to_pylist():
        day = _as_date(row.get("date"))
        close = _finite_float(row.get("close"))
        if day is None or close is None or close <= 0:
            continue
        closes[day] = close
    return dict(sorted(closes.items()))


def compute_forward_returns(
    base_date: date | None,
    base_close: float | None,
    closes: Mapping[date, float],
) -> dict[str, float | None]:
    """Return close-to-close returns for the 1/5/21/63 stored bars after base."""
    result: dict[str, float | None] = {field: None for field in RETURN_FIELDS}
    base = _finite_float(base_close)
    if base_date is None or base is None or base <= 0:
        return result
    later_dates = sorted(day for day in closes if day > base_date)
    for field, bars in RETURN_HORIZONS:
        if len(later_dates) < bars:
            continue
        exit_close = _finite_float(closes.get(later_dates[bars - 1]))
        if exit_close is None or exit_close <= 0:
            continue
        result[field] = exit_close / base - 1.0
    return result


def _scope(row: Mapping[str, Any]) -> str:
    return str(row.get("scope") or "").strip().lower()


def _root(row: Mapping[str, Any]) -> str:
    return str(row.get("option_root") or "").strip()


def _select_wide_row(symbol: str, rows: list[Mapping[str, Any]]) -> Mapping[str, Any]:
    """Pick the symbol-wide GEX row: both_roots first, then root matching symbol."""
    for row in rows:
        if _scope(row) == GEX_SCOPE_BOTH_ROOTS:
            return row
    root_rows = [row for row in rows if _scope(row) == GEX_SCOPE_ROOT]
    if not root_rows:
        # Old single-row gex files had no scope/option_root columns.
        for row in rows:
            if _root(row).upper() == symbol or not _root(row):
                return row
        return rows[0]
    for row in root_rows:
        if _root(row).upper() == symbol:
            return row
    return sorted(root_rows, key=lambda row: _root(row).upper())[0]


def _resolve_snapshot(
    symbol: str,
    rows: list[Mapping[str, Any]],
    chosen: Mapping[str, Any],
    day_date: str,
    chain_timestamp: str | None,
    existing: Mapping[str, Any] | None,
) -> tuple[str | None, str | None]:
    """Find snapshot date/time; both_roots rows carry it on the root row."""
    preferred_roots = sorted(
        (
            row
            for row in rows
            if _scope(row) == GEX_SCOPE_ROOT
            and _root(row).upper() == symbol
        ),
        key=lambda row: _root(row).upper(),
    )
    candidates: list[Mapping[str, Any]] = [chosen, *preferred_roots, *rows]
    if existing is not None:
        candidates.append(existing)

    snapshot_date: str | None = None
    snapshot_timestamp: str | None = None
    for row in candidates:
        if snapshot_date is None:
            snapshot_date = _date_text(row.get("snapshot_date"))
        if snapshot_timestamp is None:
            snapshot_timestamp = _text(row.get("snapshot_timestamp"))
        if snapshot_date is not None and snapshot_timestamp is not None:
            break
    if snapshot_timestamp is None:
        snapshot_timestamp = chain_timestamp
    if snapshot_date is None:
        snapshot_date = _date_text(snapshot_timestamp)
    if snapshot_date is None:
        snapshot_date = day_date
    return snapshot_date, snapshot_timestamp


def _load_chains_lookup(chains_path: Path) -> tuple[dict[str, float], dict[str, str]]:
    """Return first valid spot and source timestamp per symbol from chains."""
    spots: dict[str, float] = {}
    timestamps: dict[str, str] = {}
    if not chains_path.is_file():
        return spots, timestamps
    schema_names = set(pq.read_schema(str(chains_path)).names)
    if "symbol" not in schema_names or "underlying_price" not in schema_names:
        return spots, timestamps
    columns = ["symbol", "underlying_price"]
    if "source_timestamp" in schema_names:
        columns.append("source_timestamp")
    table = pq.read_table(str(chains_path), columns=columns)
    for row in table.to_pylist():
        symbol = str(row.get("symbol") or "").strip().upper()
        if not symbol:
            continue
        if symbol not in spots:
            spot = _finite_float(row.get("underlying_price"))
            if spot is not None and spot > 0:
                spots[symbol] = spot
        if symbol not in timestamps:
            stamp = _text(row.get("source_timestamp"))
            if stamp is not None:
                timestamps[symbol] = stamp
    return spots, timestamps


def _normalize_row(row: Mapping[str, Any]) -> dict[str, Any]:
    """Build a row in exact schema order with safe types."""
    def f(key: str) -> float | None:
        return _finite_float(row.get(key))

    total_oi_value = _finite_float(row.get("total_open_interest"))
    total_oi = (
        int(round(total_oi_value)) if total_oi_value is not None else None
    )
    normalized: dict[str, Any] = {
        "date": _date_text(row.get("date")),
        "symbol": str(row.get("symbol") or "").strip().upper() or None,
        "option_root": _text(row.get("option_root")),
        "scope": _text(row.get("scope")),
        "snapshot_date": _date_text(row.get("snapshot_date")),
        "snapshot_timestamp": _text(row.get("snapshot_timestamp")),
        "net_gex": f("net_gex"),
        "call_gex": f("call_gex"),
        "put_gex": f("put_gex"),
        "total_open_interest": total_oi,
        "gamma_flip_strike": f("gamma_flip_strike"),
        "underlying_price": f("underlying_price"),
        "flip_distance_pct": f("flip_distance_pct"),
        "base_close": f("base_close"),
    }
    for field in RETURN_FIELDS:
        normalized[field] = f(field)
    return normalized


def _row_key(row: Mapping[str, Any]) -> tuple[str, str] | None:
    day = _date_text(row.get("date"))
    symbol = str(row.get("symbol") or "").strip().upper()
    if day is None or not symbol:
        return None
    return day, symbol


def _read_existing_rows(output_path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    if not output_path.is_file():
        return {}
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    for original in pq.read_table(str(output_path)).to_pylist():
        key = _row_key(original)
        if key is None:
            continue
        rows[key] = _normalize_row(original)
    return rows


def _stored_day_dirs(options_dir: Path) -> list[Path]:
    if not options_dir.is_dir():
        return []
    days: list[Path] = []
    for candidate in sorted(options_dir.iterdir(), key=lambda path: path.name):
        if not candidate.is_dir():
            continue
        if len(candidate.name) != 10:
            continue
        if _date_text(candidate.name) is None:
            continue
        if (candidate / "gex.parquet").is_file():
            days.append(candidate)
    return days


def update_gex_forward(
    repo_root: str | Path = ".",
    *,
    options_dir: str | Path | None = None,
    daily_dir: str | Path | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Append stored option days and fill due returns in gex_forward.parquet."""
    root = Path(repo_root)
    options_path = Path(options_dir) if options_dir is not None else root / "data" / "options"
    daily_path = Path(daily_dir) if daily_dir is not None else root / "data" / "daily"
    output = (
        Path(output_path)
        if output_path is not None
        else options_path / "gex_forward.parquet"
    )

    existing = _read_existing_rows(output)
    merged: dict[tuple[str, str], dict[str, Any]] = dict(existing)
    days = _stored_day_dirs(options_path)
    daily_cache: dict[str, dict[date, float]] = {}

    for day_dir in days:
        day_date = day_dir.name
        gex_rows = pq.read_table(str(day_dir / "gex.parquet")).to_pylist()
        by_symbol: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
        for gex_row in gex_rows:
            symbol = str(gex_row.get("symbol") or "").strip().upper()
            if symbol:
                by_symbol[symbol].append(gex_row)

        chains_spots: dict[str, float] | None = None
        chains_timestamps: dict[str, str] | None = None
        chains_checked = False
        for symbol in sorted(by_symbol):
            key = (day_date, symbol)
            previous = merged.get(key)
            symbol_rows = by_symbol[symbol]
            chosen = _select_wide_row(symbol, symbol_rows)

            # Chains are only needed for a new row (spot is already stored on
            # an existing row when it was created).
            if previous is not None:
                spot = _finite_float(previous.get("underlying_price"))
                chain_timestamp = _text(previous.get("snapshot_timestamp"))
            else:
                spot = None
                chain_timestamp = None
            if not chains_checked and (
                previous is None or spot is None
            ):
                chains_spots, chains_timestamps = _load_chains_lookup(
                    day_dir / "chains.parquet"
                )
                chains_checked = True
            if chains_spots is not None:
                if spot is None:
                    spot = chains_spots.get(symbol)
                if chain_timestamp is None:
                    chain_timestamp = (chains_timestamps or {}).get(symbol)

            snapshot_date, snapshot_timestamp = _resolve_snapshot(
                symbol,
                symbol_rows,
                chosen,
                day_date,
                chain_timestamp,
                previous,
            )
            flip = _finite_float(chosen.get("gamma_flip_strike"))
            flip_distance: float | None = None
            if flip is not None and spot is not None and spot > 0:
                flip_distance = (flip - spot) / spot * 100.0

            closes = daily_cache.get(symbol)
            if closes is None:
                closes = load_daily_closes(daily_path, symbol)
                daily_cache[symbol] = closes
            snapshot_day = _as_date(snapshot_date)
            base_close = (
                _finite_float(closes.get(snapshot_day))
                if snapshot_day is not None
                else None
            )
            returns = compute_forward_returns(snapshot_day, base_close, closes)

            row: dict[str, Any] = {
                "date": day_date,
                "symbol": symbol,
                "option_root": _text(chosen.get("option_root")),
                "scope": _text(chosen.get("scope")),
                "snapshot_date": snapshot_date,
                "snapshot_timestamp": snapshot_timestamp,
                "net_gex": chosen.get("net_gex"),
                "call_gex": chosen.get("call_gex"),
                "put_gex": chosen.get("put_gex"),
                "total_open_interest": chosen.get("total_open_interest"),
                "gamma_flip_strike": chosen.get("gamma_flip_strike"),
                "underlying_price": spot,
                "flip_distance_pct": flip_distance,
                "base_close": base_close,
                **returns,
            }
            merged[key] = _normalize_row(row)

    ordered = [
        merged[key]
        for key in sorted(merged, key=lambda item: (item[0], item[1]))
    ]
    table = pa.Table.from_pylist(ordered, schema=GEX_FORWARD_SCHEMA)
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_path = output.with_name(output.name + ".tmp")
    try:
        pq.write_table(
            table,
            str(temp_path),
            compression="zstd",
            compression_level=17,
        )
        temp_path.replace(output)
    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise

    rows_per_symbol = Counter(row["symbol"] for row in ordered)
    filled_by_horizon = {
        field: sum(1 for row in ordered if row.get(field) is not None)
        for field in RETURN_FIELDS
    }
    filled_returns = sum(filled_by_horizon.values())
    return {
        "path": str(output),
        "days": len(days),
        "stored_days": [day.name for day in days],
        "rows": len(ordered),
        "rows_per_symbol": dict(sorted(rows_per_symbol.items())),
        "returns_filled": filled_returns,
        "filled_by_horizon": filled_by_horizon,
        "base_close_missing": sum(
            1 for row in ordered if row.get("base_close") is None
        ),
    }


def summarize_gex_forward(
    output_path: str | Path,
    *,
    options_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Read gex_forward.parquet and return report counts."""
    path = Path(output_path)
    rows = pq.read_table(str(path)).to_pylist() if path.is_file() else []
    rows_per_symbol = Counter(row.get("symbol") for row in rows)
    filled_by_horizon = {
        field: sum(1 for row in rows if row.get(field) is not None)
        for field in RETURN_FIELDS
    }
    day_values = sorted(
        {
            str(row.get("date"))
            for row in rows
            if row.get("date") is not None
        }
    )
    if options_dir is not None:
        stored_days = [day.name for day in _stored_day_dirs(Path(options_dir))]
        day_values = sorted(set(day_values) | set(stored_days))
    return {
        "path": str(path),
        "days": len(day_values),
        "stored_days": day_values,
        "rows": len(rows),
        "rows_per_symbol": dict(sorted(rows_per_symbol.items())),
        "returns_filled": sum(filled_by_horizon.values()),
        "filled_by_horizon": filled_by_horizon,
        "base_close_missing": sum(
            1 for row in rows if row.get("base_close") is None
        ),
    }
