"""Parquet storage and frame normalisation for the market database.

Conventions (see AGENTS.md):
- daily: data/daily/ticker=XXX/part.parquet, columns
  date, open, high, low, close, adj_close, volume, ticker
- intraday: data/intraday/interval=XX/symbol=XXX/part.parquet, columns
  timestamp, open, high, low, close, volume, symbol
- Parquet with zstd. Full datasets use level 17, tracked samples level 3.
- Intraday timestamps are UTC and timezone-aware (datetime64[ms, UTC]).
- Daily `date` is the trading date (date32, YYYY-MM-DD).
- Prices are float64. Volume is int64 for equities; float64 for crypto
  because BTC volume is fractional.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

DAILY_COLUMNS = ["date", "open", "high", "low", "close", "adj_close", "volume", "ticker"]
INTRADAY_COLUMNS = ["timestamp", "open", "high", "low", "close", "volume", "symbol"]
PRICE_COLUMNS = ["open", "high", "low", "close"]

FULL_COMPRESSION_LEVEL = 17
SAMPLE_COMPRESSION_LEVEL = 3


def write_parquet(df: pd.DataFrame, path: Path | str, compression_level: int, columns: list[str] | None = None) -> Path:
    """Write df atomically as Parquet with zstd at the given level."""
    path = Path(path)
    if path.suffix != ".parquet":
        raise ValueError(f"Output must end in .parquet: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    if columns is not None:
        out = out[columns]
    table = pa.Table.from_pandas(out, preserve_index=False)
    if "date" in table.column_names:
        idx = table.column_names.index("date")
        col = table["date"]
        if not pa.types.is_date32(col.type):
            col = col.cast(pa.date32())
        table = table.set_column(idx, "date", col)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".part-", suffix=".tmp")
    os.close(fd)
    try:
        pq.write_table(
            table,
            tmp,
            compression="zstd",
            compression_level=compression_level,
            store_schema=False,
            write_statistics=False,
        )
        # Read back the metadata so a corrupt write never replaces good data.
        pq.ParquetFile(tmp)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def normalize_daily(df: pd.DataFrame, ticker: str) -> pd.DataFrame:
    """Normalise a daily frame to the project schema, sorted, deduped (last wins)."""
    out = df.copy()
    out.columns = [str(c).lower().replace(" ", "_") for c in out.columns]
    if "date" not in out.columns:
        out = out.reset_index()
        out = out.rename(columns={out.columns[0]: "date"})
    for col in ("open", "high", "low", "close", "adj_close", "volume"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out = out.dropna(subset=["date", "open", "high", "low", "close", "adj_close", "volume"])
    out["date"] = pd.to_datetime(out["date"]).dt.tz_localize(None).dt.normalize()
    for col in ("open", "high", "low", "close", "adj_close"):
        out[col] = out[col].astype("float64")
    out["volume"] = out["volume"].round().astype("int64")
    out["ticker"] = str(ticker)
    out = out.drop_duplicates(subset=["date"], keep="last").sort_values("date")
    out = out[DAILY_COLUMNS].reset_index(drop=True)
    # Yahoo sometimes reports open/close slightly outside high/low on the current session.
    # Widen high/low to contain open/close and record the count in attrs (never change open/close).
    hi_needed = out[["open", "close"]].max(axis=1)
    lo_needed = out[["open", "close"]].min(axis=1)
    repaired = (out["high"] < hi_needed) | (out["low"] > lo_needed)
    n_repaired = int(repaired.sum())
    if n_repaired:
        out.loc[repaired, "high"] = out.loc[repaired, ["high", "open", "close"]].max(axis=1)
        out.loc[repaired, "low"] = out.loc[repaired, ["low", "open", "close"]].min(axis=1)
    out.attrs["repaired_ohlc_rows"] = n_repaired
    return out


def normalize_intraday(df: pd.DataFrame, symbol: str, integer_volume: bool = False) -> pd.DataFrame:
    """Normalise an intraday frame. Timestamps must already be UTC and tz-aware."""
    out = df.copy()
    out.columns = [str(c).lower().replace(" ", "_") for c in out.columns]
    if "timestamp" not in out.columns:
        out = out.reset_index()
        out = out.rename(columns={out.columns[0]: "timestamp"})
    ts = pd.to_datetime(out["timestamp"], utc=False, errors="raise")
    if ts.dt.tz is None:
        raise ValueError(f"{symbol}: naive timestamps are not allowed; localise the source timezone first")
    out["timestamp"] = ts.dt.tz_convert("UTC").dt.as_unit("ms")
    for col in ("open", "high", "low", "close", "volume"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out = out.dropna(subset=["timestamp", "open", "high", "low", "close"])
    for col in ("open", "high", "low", "close"):
        out[col] = out[col].astype("float64")
    if integer_volume:
        if out["volume"].isna().any():
            out["volume"] = out["volume"].fillna(0)
        out["volume"] = out["volume"].round().astype("int64")
    else:
        out["volume"] = out["volume"].astype("float64")
    out["symbol"] = str(symbol)
    out = out.drop_duplicates(subset=["timestamp"], keep="last").sort_values("timestamp")
    return out[INTRADAY_COLUMNS].reset_index(drop=True)


def merge_frames(frames: list[pd.DataFrame], key: str) -> pd.DataFrame:
    """Concatenate frames, keeping the last row for duplicate keys, sorted."""
    frames = [f for f in frames if f is not None and not f.empty]
    if not frames:
        return pd.DataFrame()
    prepared = []
    for frame in frames:
        item = frame.copy()
        if key == "date":
            # Parquet date32 reads back as datetime.date objects; unify to datetime64.
            item["date"] = pd.to_datetime(item["date"])
        elif key == "timestamp":
            item["timestamp"] = pd.to_datetime(item["timestamp"], utc=True).dt.as_unit("ms")
        prepared.append(item)
    out = pd.concat(prepared, ignore_index=True)
    out = out.drop_duplicates(subset=[key], keep="last").sort_values(key)
    return out.reset_index(drop=True)


def read_parquet(path: Path | str) -> pd.DataFrame:
    return pd.read_parquet(path)
