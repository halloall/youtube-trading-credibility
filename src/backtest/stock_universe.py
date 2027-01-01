"""Explicit stated stock-universe block and stored daily-bar loader.

The block records an explicit stock count and complete symbol roster instead
of guessing a watchlist from the current index.  It validates that the roster
length matches the stated count, rejects forbidden plain futures roots and
loads stored daily bars only.  It does not fetch data and does not choose a
proxy universe.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

PROHIBITED_PLAIN_FUTURES = frozenset({"GC", "SI", "HG", "NG", "ZB", "ZN", "6E", "6J"})


def validate_stated_stock_universe(
    block: dict[str, Any], prefix: str = "stock_universe"
) -> list[str]:
    """Validate the explicit roster/count fields and return clean symbols."""
    if not isinstance(block, dict):
        raise ValueError(f"{prefix} must be a mapping")
    if block.get("block") != "stated_stock_list":
        raise ValueError(f"{prefix}.block must be 'stated_stock_list'")
    count = block.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError(f"{prefix}.count must be a positive integer")
    raw_symbols = block.get("symbols")
    if not isinstance(raw_symbols, list) or not raw_symbols:
        raise ValueError(f"{prefix}.symbols must be a non-empty list of tickers")
    symbols: list[str] = []
    seen: set[str] = set()
    for raw in raw_symbols:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"{prefix}.symbols must contain non-empty ticker strings")
        symbol = raw.strip().upper()
        if symbol in PROHIBITED_PLAIN_FUTURES:
            raise ValueError(
                f"{prefix}.symbols must not contain prohibited plain futures contract {symbol!r}"
            )
        if symbol in seen:
            raise ValueError(f"{prefix}.symbols contains duplicate ticker {symbol!r}")
        seen.add(symbol)
        symbols.append(symbol)
    if len(symbols) != int(count):
        raise ValueError(
            f"{prefix}.count must equal len(symbols): count={int(count)} symbols={len(symbols)}"
        )
    return symbols


def resolve_stated_stock_universe(
    block: dict[str, Any], root: str | Path = "."
) -> list[str]:
    """Return the explicit roster after checking every daily file is stored."""
    symbols = validate_stated_stock_universe(block)
    root_path = Path(root)
    missing = [
        symbol
        for symbol in symbols
        if not (root_path / "data" / "daily" / f"ticker={symbol}" / "part.parquet").exists()
    ]
    if missing:
        raise FileNotFoundError(
            "stock_universe symbols missing stored daily bars: " + ", ".join(missing)
        )
    return symbols


def load_stated_stock_universe_frames(
    block: dict[str, Any], root: str | Path = "."
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Load stored daily OHLCV frames for every explicitly listed symbol.

    Symbols are independent: frames are not intersected or aligned, because a
    stock can start later than the period start.  No resampling, adjustment or
    fetching is done here.
    """
    symbols = resolve_stated_stock_universe(block, root)
    root_path = Path(root)
    frames: dict[str, pd.DataFrame] = {}
    source_rows = 0
    first_bar: str | None = None
    last_bar: str | None = None
    for symbol in symbols:
        path = root_path / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
        raw = pd.read_parquet(path)
        if "date" not in raw.columns:
            raise ValueError(f"daily ticker file must have a date column: {path}")
        raw = raw.sort_values("date").drop_duplicates("date", keep="last")
        index = pd.to_datetime(raw["date"], utc=True)
        frame = raw.set_index(index)[["open", "high", "low", "close", "volume"]].astype(float)
        frames[symbol] = frame
        source_rows += int(len(frame))
        if len(frame):
            first = frame.index[0].isoformat()
            last = frame.index[-1].isoformat()
            first_bar = first if first_bar is None else min(first_bar, first)
            last_bar = last if last_bar is None else max(last_bar, last)
    meta = {
        "block": "stated_stock_list",
        "count": len(symbols),
        "symbols": symbols,
        "source_rows": source_rows,
        "first_bar": first_bar,
        "last_bar": last_bar,
        "price_adjustment": "stored OHLC (unadjusted)",
    }
    return frames, meta
