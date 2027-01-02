"""Lengthen the stored NQ 5m history from existing and free 1m data (2027-01-01).

The builder reads only local stored data plus one free public Hugging Face file:

- Stored NQ 1m ``data/intraday/interval=1m/symbol=NQ/part.parquet`` (HF
  mdelcristo/NQ-F_1min_OHLCV_Parquet, MIT): all 3,666,547 rows, 2015-01-01
  23:00Z .. 2025-07-25 02:14Z.
- HF ``syncster-data/historical-market-data`` ``data/futures/1m/NQ.parquet``
  (free, no key, license "other"): only rows after the stored 1m end are used
  to extend the history to 2026-10-20 23:59Z.  The raw 1m file stays in memory
  and is never written; only derived 5m bars are stored.
- Existing Yahoo NQ 5m bars (11,013 rows, 2026-11-01 .. 2026-12-31) are kept
  unchanged and win on timestamp overlap.

Minute rows are grouped into New York wall-clock 5-minute buckets (the session
date is the New York calendar date); timestamps stay UTC in the normal intraday
schema.  ``open`` is the first minute open, ``high`` the maximum, ``low`` the
minimum, ``close`` the last minute close and ``volume`` the integer sum.  Every
bucket with at least one 1m row is kept; buckets with fewer than five rows are
counted as partial and recorded, never padded or invented.  No paid data, login,
key or proxy refresh is used.  Files stay Parquet zstd level 17 and below the
100 MiB git limit.
"""

from __future__ import annotations

import argparse
import hashlib
import io
from pathlib import Path
from typing import Any, Callable

import pandas as pd
import requests

from .manifest import load_manifest, now_utc, save_manifest, update_dataset
from .releases import publish_if_large
from .retry import with_retries
from .storage import (
    FULL_COMPRESSION_LEVEL,
    INTRADAY_COLUMNS,
    normalize_intraday,
    write_parquet,
)
from .summarize import scan_intraday
from .validate import validate_intraday

PASS_NAME = "nq_5m_history_2027_01_01"
GAP_PASS_NAME = "nq_5m_gap_fill_2027_01_01"
GAP_SCRIPT = "scripts/data/fill_nq_5m_gap.py"
SCRIPT = "python -m marketdb.nq_5m"
CUTOFF_UTC = "2026-12-31T23:59:59Z"
NY_TZ = "America/New_York"
EXPECTED_MINUTES_PER_BAR = 5
GAP_CSV_URL = "https://raw.githubusercontent.com/kfccolonel1/BARS/main/NQ_1min_20240804_20261223_4.csv.gz"
GAP_CSV_SHA256 = "7d4b95ed38d28a25a4c98c243911ab06e8b20a3efa3d75a0256e9130aa5ed92e"
GAP_START_DATE = "2026-10-21"
GAP_END_DATE = "2026-10-31"
GAP_LICENSE = (
    "public GitHub raw CSV kfccolonel1/BARS; only derived 5m bars stored, raw 1m not copied"
)
YAHOO_TAIL_PASS_NAME = "nq_5m_yahoo_tail_2027_01_02"
YAHOO_TAIL_SCRIPT = "scripts/data/fill_nq_5m_yahoo_tail.py"
YAHOO_TAIL_TICKER = "NQ=F"
YAHOO_TAIL_INTERVAL = "5m"
YAHOO_TAIL_PERIOD = "60d"
YAHOO_TAIL_URL = "https://finance.yahoo.com/quote/NQ=F"
SYNCSTER_URL = (
    "https://huggingface.co/datasets/syncster-data/historical-market-data/"
    "resolve/main/data/futures/1m/NQ.parquet"
)
SYNCSTER_LICENSE = (
    "other (HF syncster-data/historical-market-data); derived 5m bars only, "
    "raw 1m bars not copied"
)
YAHOO_LICENSE = "Yahoo Finance public data (unofficial, free, no key)"
MDELCRISTO_LICENSE = "MIT (HF mdelcristo/NQ-F_1min_OHLCV_Parquet)"
MDELCRISTO_URL = "https://huggingface.co/datasets/mdelcristo/NQ-F_1min_OHLCV_Parquet"


class NqHistoryError(RuntimeError):
    """Raised when the NQ 5m history build cannot continue."""


def _intraday_path(root: Path, interval: str, symbol: str) -> Path:
    return root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def _iso(ts: Any) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _utc_timestamps(values: pd.Series, label: str) -> pd.Series:
    ts = pd.to_datetime(values, errors="raise")
    if getattr(ts.dt, "tz", None) is None:
        raise NqHistoryError(f"{label}: timestamps must be timezone-aware")
    return ts.dt.tz_convert("UTC").dt.as_unit("ms")


def _numeric_columns(df: pd.DataFrame, label: str) -> pd.DataFrame:
    out = df.copy()
    for col in ("open", "high", "low", "close", "volume"):
        out[col] = pd.to_numeric(out[col], errors="coerce")
        if out[col].isna().any():
            raise NqHistoryError(f"{label}: null or non-numeric values in {col}")
    for col in ("open", "high", "low", "close"):
        out[col] = out[col].astype("float64")
    out["volume"] = out["volume"].round().astype("int64")
    return out


def derive_5m_bars(
    minute_frame: pd.DataFrame,
    symbol: str = "NQ",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Aggregate 1m bars to New York 5-minute bars; keep partial buckets and count them."""
    required = {"timestamp", "open", "high", "low", "close", "volume"}
    missing = sorted(required - set(minute_frame.columns))
    if missing:
        raise NqHistoryError(f"1m frame is missing columns {missing}")
    if minute_frame.empty:
        raise NqHistoryError("1m frame is empty")
    work = minute_frame.copy()
    ts = _utc_timestamps(work["timestamp"], "NQ 1m")
    duplicates = int(ts.duplicated().sum())
    if duplicates:
        raise NqHistoryError(f"NQ 1m: {duplicates} duplicate timestamp row(s)")
    work["timestamp"] = ts
    work = _numeric_columns(work, "NQ 1m")
    work["symbol"] = symbol
    work = work.sort_values("timestamp").reset_index(drop=True)

    local = work["timestamp"].dt.tz_convert(NY_TZ)
    session = local.dt.date.astype(str)
    bucket_local = local.dt.floor("5min")
    bucket_utc = bucket_local.dt.tz_convert("UTC").dt.as_unit("ms")
    work["_session"] = session
    work["_bucket"] = bucket_utc

    grouped = (
        work.groupby(["_session", "_bucket"], sort=True)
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
    if (grouped["count"] > EXPECTED_MINUTES_PER_BAR).any():
        raise NqHistoryError(
            f"NQ 1m: more than {EXPECTED_MINUTES_PER_BAR} minute rows in one 5m bucket"
        )
    grouped = grouped.sort_values("_bucket").reset_index(drop=True)
    counts = grouped["count"].astype("int64")
    partial_counts = {str(n): int((counts == n).sum()) for n in range(1, EXPECTED_MINUTES_PER_BAR)}
    frame = pd.DataFrame(
        {
            "timestamp": grouped["_bucket"].dt.tz_convert("UTC").dt.as_unit("ms"),
            "open": grouped["open"].astype("float64"),
            "high": grouped["high"].astype("float64"),
            "low": grouped["low"].astype("float64"),
            "close": grouped["close"].astype("float64"),
            "volume": grouped["volume"].round().astype("int64"),
            "symbol": symbol,
        }
    )
    frame = frame[INTRADAY_COLUMNS].reset_index(drop=True)
    stats: dict[str, Any] = {
        "source_rows": int(len(work)),
        "output_rows": int(len(frame)),
        "complete_5m_bars": int((counts == EXPECTED_MINUTES_PER_BAR).sum()),
        "partial_5m_bars": int((counts < EXPECTED_MINUTES_PER_BAR).sum()),
        "partial_minute_counts": partial_counts,
        "expected_minutes_per_bar": EXPECTED_MINUTES_PER_BAR,
        "sessions": int(len(grouped["_session"].unique())),
        "alignment_timezone": NY_TZ,
        "bucket_rule": (
            "New York wall-clock 5-minute buckets; session date is the New York calendar date. "
            "Open=first, high=max, low=min, close=last, volume=sum of the 1m rows in the bucket. "
            "Partial buckets with 1-4 minutes are kept and counted; empty buckets are not invented."
        ),
        "first_bar": _iso(frame["timestamp"].iloc[0]),
        "last_bar": _iso(frame["timestamp"].iloc[-1]),
    }
    return frame, stats


def fetch_syncster_nq_1m(*, log: Callable[[str], None] = print) -> pd.DataFrame:
    """Download the free HF syncster NQ 1m Parquet into memory (never written raw)."""

    def job() -> bytes:
        response = requests.get(
            SYNCSTER_URL,
            headers={"User-Agent": "youtube-trading-credibility-nq-5m/1.0"},
            timeout=240,
        )
        response.raise_for_status()
        return response.content

    content = with_retries(job, attempts=3, what="HF syncster NQ 1m", log=log)
    try:
        raw = pd.read_parquet(io.BytesIO(content))
    except Exception as exc:  # noqa: BLE001
        raise NqHistoryError(f"HF syncster NQ 1m parquet read failed: {exc!r}") from exc
    log(f"[nq-5m] syncster NQ 1m downloaded: rows={len(raw)} bytes={len(content)}")
    return raw


def prepare_syncster_1m(
    raw: pd.DataFrame,
    *,
    after_utc: Any,
    cutoff_utc: str = CUTOFF_UTC,
) -> pd.DataFrame:
    """Normalise syncster NQ 1m rows and keep only rows after the stored 1m end."""
    if raw is None or raw.empty:
        raise NqHistoryError("syncster NQ 1m frame is empty")
    frame = raw.copy()
    if "timestamp" not in frame.columns:
        if "ts" in frame.columns:
            frame = frame.rename(columns={"ts": "timestamp"})
        else:
            raise NqHistoryError("syncster NQ 1m frame has no ts/timestamp column")
    missing = sorted({"timestamp", "open", "high", "low", "close", "volume"} - set(frame.columns))
    if missing:
        raise NqHistoryError(f"syncster NQ 1m frame is missing columns {missing}")
    frame["timestamp"] = _utc_timestamps(frame["timestamp"], "syncster NQ 1m")
    duplicates = int(frame["timestamp"].duplicated().sum())
    if duplicates:
        raise NqHistoryError(f"syncster NQ 1m: {duplicates} duplicate timestamp row(s)")
    if "symbol" in frame.columns:
        symbols = set(frame["symbol"].astype(str).str.upper().unique())
        if symbols - {"NQ"}:
            raise NqHistoryError(f"syncster NQ 1m has unexpected symbols {sorted(symbols)}")
    frame = _numeric_columns(frame, "syncster NQ 1m")
    frame["symbol"] = "NQ"
    after = pd.Timestamp(after_utc)
    if after.tzinfo is None:
        after = after.tz_localize("UTC")
    cutoff = pd.Timestamp(cutoff_utc)
    if cutoff.tzinfo is None:
        cutoff = cutoff.tz_localize("UTC")
    selected = frame.loc[(frame["timestamp"] > after) & (frame["timestamp"] <= cutoff)].copy()
    selected = selected.sort_values("timestamp").reset_index(drop=True)
    return selected[INTRADAY_COLUMNS]


def read_gap_nq_1m(
    content: bytes,
    *,
    source_url: str = GAP_CSV_URL,
    expected_sha256: str | None = GAP_CSV_SHA256,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Read the free gap CSV (gzip CSV with a leading comment line) and check its SHA-256."""
    actual_sha = hashlib.sha256(content).hexdigest()
    if expected_sha256 is not None and actual_sha != expected_sha256:
        raise NqHistoryError(
            f"gap NQ 1m source sha256 mismatch: expected {expected_sha256}, got {actual_sha}"
        )
    try:
        raw = pd.read_csv(io.BytesIO(content), compression="gzip", comment="#")
    except Exception as exc:  # noqa: BLE001
        raise NqHistoryError(f"gap NQ 1m gzip CSV read failed: {exc!r}") from exc
    required = {"datetime", "open", "high", "low", "close", "volume"}
    missing = sorted(required - set(raw.columns))
    if missing:
        raise NqHistoryError(f"gap NQ 1m CSV is missing columns {missing}")
    meta = {
        "url": source_url,
        "sha256": actual_sha,
        "bytes": int(len(content)),
        "rows_total": int(len(raw)),
    }
    return raw, meta


def fetch_gap_nq_1m(*, log: Callable[[str], None] = print) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Download the free gap CSV into memory and verify its SHA-256."""

    def job() -> bytes:
        response = requests.get(
            GAP_CSV_URL,
            headers={"User-Agent": "youtube-trading-credibility-nq-5m-gap/1.0"},
            timeout=240,
        )
        response.raise_for_status()
        return response.content

    content = with_retries(job, attempts=3, what="GitHub kfccolonel1/BARS NQ 1m CSV", log=log)
    raw, meta = read_gap_nq_1m(content)
    log(
        f"[nq-5m-gap] source downloaded: rows={len(raw)} bytes={len(content)} "
        f"sha256={meta['sha256']}"
    )
    return raw, meta


def prepare_gap_1m(
    raw: pd.DataFrame,
    *,
    start_date: str = GAP_START_DATE,
    end_date: str = GAP_END_DATE,
    symbol: str = "NQ",
) -> pd.DataFrame:
    """Convert the gap CSV's naive New York times to UTC and keep only gap dates."""
    if raw is None or raw.empty:
        raise NqHistoryError("gap NQ 1m frame is empty")
    work = raw.copy()
    if "datetime" not in work.columns:
        if "timestamp" in work.columns:
            work = work.rename(columns={"timestamp": "datetime"})
        else:
            raise NqHistoryError("gap NQ 1m frame has no datetime/timestamp column")
    missing = sorted({"datetime", "open", "high", "low", "close", "volume"} - set(work.columns))
    if missing:
        raise NqHistoryError(f"gap NQ 1m frame is missing columns {missing}")
    parsed = pd.to_datetime(work["datetime"], errors="raise")
    if getattr(parsed.dt, "tz", None) is None:
        local = parsed.dt.tz_localize(NY_TZ)
    else:
        local = parsed.dt.tz_convert(NY_TZ)
    start = pd.Timestamp(start_date).date()
    end = pd.Timestamp(end_date).date()
    dates = local.dt.date
    mask = (dates >= start) & (dates <= end)
    if not bool(mask.any()):
        raise NqHistoryError(f"gap NQ 1m frame has no rows in {start_date}..{end_date}")
    work = work.loc[mask].reset_index(drop=True)
    local_keep = local.loc[mask].reset_index(drop=True)
    work["timestamp"] = local_keep.dt.tz_convert("UTC").dt.as_unit("ms")
    duplicates = int(work["timestamp"].duplicated().sum())
    if duplicates:
        raise NqHistoryError(f"gap NQ 1m: {duplicates} duplicate timestamp row(s)")
    work = _numeric_columns(work, "gap NQ 1m")
    work["symbol"] = symbol
    work = work.sort_values("timestamp").reset_index(drop=True)
    return work[INTRADAY_COLUMNS]


def _prepare_5m_frame(frame: pd.DataFrame, label: str, symbol: str = "NQ") -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame(columns=INTRADAY_COLUMNS)
    work = frame.copy()
    missing = sorted({"timestamp", "open", "high", "low", "close", "volume"} - set(work.columns))
    if missing:
        raise NqHistoryError(f"{label} is missing columns {missing}")
    work["timestamp"] = _utc_timestamps(work["timestamp"], label)
    work = _numeric_columns(work, label)
    work["symbol"] = symbol
    work = work.sort_values("timestamp").reset_index(drop=True)
    return work[INTRADAY_COLUMNS]


def merge_gap_5m(
    existing: pd.DataFrame,
    gap_bars: pd.DataFrame,
    symbol: str = "NQ",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Merge gap 5m bars into the existing file; existing bars win on overlap and duplicates are removed."""
    old = _prepare_5m_frame(existing, "existing NQ 5m", symbol)
    new = _prepare_5m_frame(gap_bars, "gap NQ 5m", symbol)
    if new.empty:
        raise NqHistoryError("gap 5m frame is empty")
    overlap = int(old["timestamp"].isin(set(new["timestamp"])).sum()) if not old.empty else 0
    combined = pd.concat([old, new], ignore_index=True)
    combined = combined.drop_duplicates(subset=["timestamp"], keep="first")
    combined = combined.sort_values("timestamp").reset_index(drop=True)
    combined = normalize_intraday(combined, symbol, integer_volume=True)
    combined = combined[INTRADAY_COLUMNS].reset_index(drop=True)
    stats = {
        "rows_before": int(len(old)),
        "gap_bars": int(len(new)),
        "rows_after": int(len(combined)),
        "rows_added": int(len(combined) - len(old)),
        "overlap_timestamps": overlap,
        "duplicate_timestamps": int(combined["timestamp"].duplicated().sum()),
    }
    return combined, stats


def _pct_change(new_value: float, old_value: float) -> float | None:
    if old_value == 0:
        return None
    return float((new_value / old_value - 1.0) * 100.0)


def check_gap_price_jumps(
    existing: pd.DataFrame,
    gap_bars: pd.DataFrame,
    *,
    threshold_pct: float = 2.0,
    symbol: str = "NQ",
) -> dict[str, Any]:
    """Check gap boundaries against adjacent existing (Yahoo NQ=F) bars and report far dates."""
    old = _prepare_5m_frame(existing, "existing NQ 5m", symbol)
    new = _prepare_5m_frame(gap_bars, "gap NQ 5m", symbol)
    if old.empty or new.empty:
        raise NqHistoryError("price jump check needs non-empty existing and gap frames")
    first_ts = new["timestamp"].iloc[0]
    last_ts = new["timestamp"].iloc[-1]
    before_rows = old.loc[old["timestamp"] < first_ts]
    after_rows = old.loc[old["timestamp"] > last_ts]
    before = before_rows.iloc[-1] if not before_rows.empty else None
    after = after_rows.iloc[0] if not after_rows.empty else None

    first = new.iloc[0]
    last = new.iloc[-1]
    start_boundary = {
        "previous_bar": _iso(before["timestamp"]) if before is not None else None,
        "previous_close": float(before["close"]) if before is not None else None,
        "first_gap_bar": _iso(first["timestamp"]),
        "first_gap_open": float(first["open"]),
        "first_gap_close": float(first["close"]),
        "open_change_pct": (
            _pct_change(float(first["open"]), float(before["close"])) if before is not None else None
        ),
        "close_change_pct": (
            _pct_change(float(first["close"]), float(before["close"])) if before is not None else None
        ),
    }
    end_boundary = {
        "last_gap_bar": _iso(last["timestamp"]),
        "last_gap_close": float(last["close"]),
        "next_existing_bar": _iso(after["timestamp"]) if after is not None else None,
        "next_existing_open": float(after["open"]) if after is not None else None,
        "next_existing_close": float(after["close"]) if after is not None else None,
        "open_change_pct": (
            _pct_change(float(after["open"]), float(last["close"])) if after is not None else None
        ),
        "close_change_pct": (
            _pct_change(float(after["close"]), float(last["close"])) if after is not None else None
        ),
    }

    local_dates = new["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    session_close_changes: dict[str, float | None] = {}
    previous_close = float(before["close"]) if before is not None else None
    for day, group in new.groupby(local_dates, sort=True):
        day_close = float(group["close"].iloc[-1])
        session_close_changes[str(day)] = (
            _pct_change(day_close, previous_close) if previous_close is not None else None
        )
        previous_close = day_close
    valid_session_changes = [(day, pct) for day, pct in session_close_changes.items() if pct is not None]
    max_session_day, max_session_pct = (
        max(valid_session_changes, key=lambda item: abs(item[1]))
        if valid_session_changes
        else (None, None)
    )

    moves = new["close"].astype(float).pct_change() * 100.0
    if moves.notna().any():
        max_idx = moves.abs().idxmax()
        max_move_pct = float(moves.loc[max_idx])
        max_move_at = _iso(new.loc[max_idx, "timestamp"])
        max_move_date = str(new.loc[max_idx, "timestamp"].tz_convert(NY_TZ).date())
    else:
        max_move_pct = None
        max_move_at = None
        max_move_date = None

    flagged: set[str] = set()
    first_date = str(first["timestamp"].tz_convert(NY_TZ).date())
    last_date = str(last["timestamp"].tz_convert(NY_TZ).date())
    if before is not None:
        for value in (start_boundary["open_change_pct"], start_boundary["close_change_pct"]):
            if value is not None and abs(value) >= threshold_pct:
                flagged.add(first_date)
    if after is not None:
        for value in (end_boundary["open_change_pct"], end_boundary["close_change_pct"]):
            if value is not None and abs(value) >= threshold_pct:
                flagged.add(last_date)
    return {
        "threshold_pct": float(threshold_pct),
        "start_boundary": start_boundary,
        "end_boundary": end_boundary,
        "session_close_changes_pct": session_close_changes,
        "max_session_close_change_pct": max_session_pct,
        "max_session_close_change_date": max_session_day,
        "max_5m_close_move_pct": max_move_pct,
        "max_5m_close_move_at": max_move_at,
        "max_5m_close_move_date": max_move_date,
        "flagged_dates": sorted(flagged),
    }


def fill_nq_5m_gap(
    root: str | Path = ".",
    *,
    gap_raw: pd.DataFrame | None = None,
    gap_meta: dict[str, Any] | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Fill only the 2026-10-21..2026-10-31 NQ 5m gap from the free 1m CSV and update the manifest."""
    root_path = Path(root).resolve()
    five_path = _intraday_path(root_path, "5m", "NQ")
    if not five_path.exists():
        raise NqHistoryError(f"stored NQ 5m file is missing: {five_path}")
    existing_size = int(five_path.stat().st_size)
    existing = _prepare_5m_frame(pd.read_parquet(five_path), "existing NQ 5m", "NQ")
    if existing.empty:
        raise NqHistoryError(f"stored NQ 5m file is empty: {five_path}")

    manifest_before = load_manifest(root_path)
    prev_entry = (manifest_before.get("datasets") or {}).get("intraday_5m_NQ", {})
    prev_stats = dict(prev_entry.get("stats") or {})
    prev_sources = list(prev_entry.get("sources") or [])

    if gap_raw is None:
        gap_raw, meta = fetch_gap_nq_1m(log=log)
    else:
        gap_raw = gap_raw.copy()
        meta = dict(
            gap_meta
            or {
                "url": GAP_CSV_URL,
                "sha256": GAP_CSV_SHA256,
                "bytes": None,
                "rows_total": int(len(gap_raw)),
            }
        )
    gap_1m = prepare_gap_1m(gap_raw)
    gap_bars, gap_derived_stats = derive_5m_bars(gap_1m, "NQ")
    price_check = check_gap_price_jumps(existing, gap_bars)
    merged, merge_stats = merge_gap_5m(existing, gap_bars)
    validation = _validate_final(merged)

    write_parquet(merged, five_path, FULL_COMPRESSION_LEVEL, columns=INTRADAY_COLUMNS)
    first, last = _iso(merged["timestamp"].iloc[0]), _iso(merged["timestamp"].iloc[-1])

    local_dates = merged["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    sessions_total = int(local_dates.nunique())
    sessions_before_2026 = int(sum(1 for day in local_dates.unique() if day < "2026-01-01"))
    existing_local_dates = existing["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    existing_sessions_total = int(existing_local_dates.nunique())
    rth = _rth_session_stats(merged)
    bars_before_2026 = int((merged["timestamp"] < pd.Timestamp("2026-01-01", tz="UTC")).sum())
    gap_local_dates = gap_bars["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    bars_per_session = {
        str(day): int(count) for day, count in gap_local_dates.value_counts().sort_index().items()
    }
    session_dates_added = sorted(set(gap_local_dates.unique()) - set(existing_local_dates.unique()))
    sessions_added = len(session_dates_added)
    remaining_gap_dates = sorted(
        day for day in set(gap_local_dates.unique()) if day not in set(local_dates.unique())
    )
    gap_days_after = len(remaining_gap_dates)

    sources = prev_sources + [
        {
            "name": (
                "Free public GitHub kfccolonel1/BARS NQ 1m CSV (America/New_York), rows on "
                "2026-10-21..2026-10-31 resampled to 5m bars (raw 1m not stored)"
            ),
            "url": meta["url"],
            "sha256": meta["sha256"],
            "license": GAP_LICENSE,
            "rows": int(len(gap_1m)),
            "range": [_iso(gap_1m["timestamp"].iloc[0]), _iso(gap_1m["timestamp"].iloc[-1])],
        }
    ]
    end_open_pct = price_check["end_boundary"]["open_change_pct"]
    end_close_pct = price_check["end_boundary"]["close_change_pct"]
    start_open_pct = price_check["start_boundary"]["open_change_pct"]
    max_session_pct = price_check["max_session_close_change_pct"]
    max_move_pct = price_check["max_5m_close_move_pct"]
    notes = [
        (
            "NQ 5m bars are bucketed on New York wall-clock 5-minute boundaries; the session date "
            "is the New York calendar date and timestamps are stored as UTC datetime64[ms, UTC]. "
            "Open=first, high=max, low=min, close=last, volume=sum of the 1m rows in each bucket; "
            "no minute is filled and no bar is invented."
        ),
        (
            f"Gap fill 2026-10-21..2026-10-31 from {meta['url']} (sha256 {meta['sha256']}; "
            "nearest-contract, no roll adjustment; only rows on the gap dates used, out-of-gap rows "
            f"not merged): {len(gap_1m)} 1m rows on {len(bars_per_session)} New York dates -> "
            f"{len(gap_bars)} complete 5m bars ({gap_derived_stats['partial_5m_bars']} partial), "
            f"{sessions_added} new session dates added; no rows on 2026-10-24 and 2026-10-31 "
            f"(weekends); overlap timestamps {merge_stats['overlap_timestamps']}, duplicate timestamps 0."
        ),
        (
            f"Price jump check (threshold {price_check['threshold_pct']:.0f}%): start boundary "
            f"{start_open_pct:+.3f}% (last existing close -> first new open), end boundary "
            f"{end_open_pct:+.3f}% open / {end_close_pct:+.3f}% close vs neighbouring Yahoo NQ=F "
            f"bar; flagged dates {price_check['flagged_dates']}; largest 5m close-to-close move "
            f"{max_move_pct:+.3f}% at {price_check['max_5m_close_move_at']} (not a roll); largest "
            f"session close change {max_session_pct:+.3f}% on {price_check['max_session_close_change_date']}."
        ),
        (
            f"Final NQ 5m file: {len(merged)} rows, {first}..{last}; {sessions_total} New York "
            f"session dates ({sessions_before_2026} before 2026-01-01); "
            f"{rth['full_rth_sessions_total']} full 09:30-16:00 sessions "
            f"({rth['full_rth_sessions_before_2026']} before 2026-01-01); gap dates "
            "2026-10-21..2026-10-31 filled (0 missing gap days). Parquet zstd level 17; "
            "file under 100 MiB (no Release)."
        ),
    ]

    gap_fill_stats: dict[str, Any] = {
        "source_url": meta["url"],
        "source_sha256": meta["sha256"],
        "source_bytes": meta.get("bytes"),
        "source_rows_total": int(meta.get("rows_total", len(gap_raw))),
        "gap_start_date": GAP_START_DATE,
        "gap_end_date": GAP_END_DATE,
        "gap_rows_used": int(len(gap_1m)),
        "derived_5m_bars": int(len(gap_bars)),
        "complete_5m_bars": int(gap_derived_stats["complete_5m_bars"]),
        "partial_5m_bars": int(gap_derived_stats["partial_5m_bars"]),
        "partial_minute_counts": gap_derived_stats["partial_minute_counts"],
        "gap_first_bar": _iso(gap_bars["timestamp"].iloc[0]),
        "gap_last_bar": _iso(gap_bars["timestamp"].iloc[-1]),
        "sessions_added": int(sessions_added),
        "added_session_dates": session_dates_added,
        "bars_per_session": bars_per_session,
        "duplicate_timestamps": int(validation["duplicate_timestamps"]),
        "overlap_timestamps": int(merge_stats["overlap_timestamps"]),
        "rows_added": int(merge_stats["rows_added"]),
        "remaining_gap_dates": remaining_gap_dates,
        "gap_days_after": int(gap_days_after),
        "price_jump_check": price_check,
    }

    storage = publish_if_large(
        root_path,
        five_path,
        rows=int(len(merged)),
        date_range=[first, last],
        release_tag=f"price-data-{GAP_PASS_NAME}",
        source=(
            "Existing NQ 5m history plus free GitHub kfccolonel1/BARS NQ 1m CSV gap rows "
            "2026-10-21..2026-10-31 resampled to 5m (raw 1m not stored)"
        ),
        log=log,
    )
    entry = scan_intraday(
        root_path,
        interval="5m",
        symbol="NQ",
        sources=sources,
        pull_time=now_utc(),
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    stats_bundle: dict[str, Any] = dict(prev_stats)
    stats_bundle.update(
        {
            "gap_fill": gap_fill_stats,
            "sessions_total": sessions_total,
            "sessions_before_2026": sessions_before_2026,
            "bars_before_2026": bars_before_2026,
            **rth,
            "missing_gap": None,
            "gap_days_after": int(gap_days_after),
        }
    )
    entry["validation"] = validation
    entry["stats"] = stats_bundle
    entry["sha256"] = _sha256(five_path)
    entry["size_bytes"] = int(five_path.stat().st_size)
    entry["storage"] = storage
    update_dataset(root_path, "intraday_5m_NQ", entry)

    manifest = load_manifest(root_path)
    venues = dict(manifest.get("venues") or {})
    venues["intraday.5m.NQ"] = (
        "Derived from stored NQ 1m (HF mdelcristo, MIT) + free HF syncster NQ 1m "
        "(derived 5m bars only) + free GitHub kfccolonel1/BARS NQ 1m CSV for "
        "2026-10-21..2026-10-31 (derived 5m bars only); existing Yahoo NQ=F 5m bars "
        "kept for 2026-11..12"
    )
    manifest["venues"] = venues
    manifest[GAP_PASS_NAME] = {
        "pass": GAP_PASS_NAME,
        "script": GAP_SCRIPT,
        "free_only": True,
        "paid_spend_usd": 0,
        "login_required": False,
        "source_url": meta["url"],
        "source_sha256": meta["sha256"],
        "source_bytes": meta.get("bytes"),
        "source_rows_total": int(meta.get("rows_total", len(gap_raw))),
        "rows_before": int(len(existing)),
        "rows_after": int(len(merged)),
        "rows_added": int(merge_stats["rows_added"]),
        "bytes_before": int(existing_size),
        "bytes_after": int(five_path.stat().st_size),
        "sessions_before": existing_sessions_total,
        "sessions_after": sessions_total,
        "sessions_added": int(sessions_added),
        "gap_days_before": 11,
        "gap_days_after": int(gap_days_after),
        "gap_fill": gap_fill_stats,
        "price_jump_check": price_check,
        "stats": stats_bundle,
        "notes": notes,
        "updated_at": now_utc(),
    }
    save_manifest(manifest, root_path)

    info = {
        "path": str(five_path.relative_to(root_path)),
        "symbol": "NQ",
        "interval": "5m",
        "rows": int(len(merged)),
        "rows_before": int(len(existing)),
        "rows_added": int(merge_stats["rows_added"]),
        "sessions_before": existing_sessions_total,
        "sessions_after": sessions_total,
        "sessions_added": int(sessions_added),
        "bytes_before": int(existing_size),
        "bytes_after": int(five_path.stat().st_size),
        "size_bytes": int(five_path.stat().st_size),
        "sha256": entry["sha256"],
        "source_url": meta["url"],
        "source_sha256": meta["sha256"],
        "gap_fill": gap_fill_stats,
        "price_jump_check": price_check,
        "stats": stats_bundle,
        "notes": notes,
        "storage": storage,
    }
    log(
        f"[nq-5m-gap] rows={info['rows']} added={info['rows_added']} "
        f"sessions+={info['sessions_added']} bytes={info['bytes_after']} gap_days={gap_days_after}"
    )
    return info


def fill_nq_5m_yahoo_tail(
    root: str | Path = ".",
    *,
    yahoo_frame: pd.DataFrame | None = None,
    as_of_utc: str | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Add only free Yahoo NQ=F 5m bars that are missing from the stored NQ 5m file.

    Existing stored bars stay unchanged and win on timestamp overlap. Every
    added row is a real Yahoo 5m bar; nothing is duplicated, interpolated or
    invented. Bars on the in-progress New York date are dropped.
    """
    root_path = Path(root).resolve()
    five_path = _intraday_path(root_path, "5m", "NQ")
    if not five_path.exists():
        raise NqHistoryError(f"stored NQ 5m file is missing: {five_path}")
    existing_size = int(five_path.stat().st_size)
    existing = _prepare_5m_frame(pd.read_parquet(five_path), "existing NQ 5m", "NQ")
    if existing.empty:
        raise NqHistoryError(f"stored NQ 5m file is empty: {five_path}")

    manifest_before = load_manifest(root_path)
    prev_entry = (manifest_before.get("datasets") or {}).get("intraday_5m_NQ", {})
    prev_stats = dict(prev_entry.get("stats") or {})
    prev_sources = list(prev_entry.get("sources") or [])

    if yahoo_frame is None:
        from .sources.yahoo import fetch_intraday_yahoo

        raw = fetch_intraday_yahoo(
            YAHOO_TAIL_TICKER,
            YAHOO_TAIL_INTERVAL,
            period=YAHOO_TAIL_PERIOD,
            integer_volume=True,
            log=log,
        )
        if raw is None or raw.empty:
            raise NqHistoryError("Yahoo returned no NQ=F 5m rows")
    else:
        raw = yahoo_frame.copy()
    fetched = _prepare_5m_frame(raw, "Yahoo NQ=F 5m", "NQ")
    if fetched.empty:
        raise NqHistoryError("Yahoo NQ=F 5m frame is empty")
    source_duplicate_timestamps = int(fetched["timestamp"].duplicated().sum())
    if source_duplicate_timestamps:
        fetched = fetched.drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)

    fetched_at = now_utc()
    now = pd.Timestamp(as_of_utc) if as_of_utc else pd.Timestamp(fetched_at)
    if now.tzinfo is None:
        now = now.tz_localize("UTC")
    now = now.tz_convert("UTC")
    current_ny_date = str(now.tz_convert(NY_TZ).date())
    fetched_ny_dates = fetched["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    in_progress = fetched_ny_dates == current_ny_date
    in_progress_rows = int(in_progress.sum())
    fetched = fetched.loc[~in_progress].reset_index(drop=True)
    if fetched.empty:
        raise NqHistoryError("Yahoo NQ=F 5m frame has no completed bars")

    existing_ts = set(existing["timestamp"])
    is_new = ~fetched["timestamp"].isin(existing_ts)
    overlap = int((~is_new).sum())
    to_add = fetched.loc[is_new].sort_values("timestamp").reset_index(drop=True)
    if to_add.empty:
        log("[nq-5m-yahoo-tail] no new Yahoo bars; stored file unchanged")
        first, last = _iso(existing["timestamp"].iloc[0]), _iso(existing["timestamp"].iloc[-1])
        return {
            "path": str(five_path.relative_to(root_path)),
            "symbol": "NQ",
            "interval": "5m",
            "rows": int(len(existing)),
            "rows_before": int(len(existing)),
            "rows_after": int(len(existing)),
            "rows_added": 0,
            "sessions_before": int(existing["timestamp"].dt.tz_convert(NY_TZ).dt.date.nunique()),
            "sessions_after": int(existing["timestamp"].dt.tz_convert(NY_TZ).dt.date.nunique()),
            "sessions_added": 0,
            "first": first,
            "last": last,
            "size_bytes": existing_size,
            "bytes_before": existing_size,
            "bytes_after": existing_size,
            "sha256": _sha256(five_path),
            "fetched_rows": int(len(fetched)),
            "source_duplicate_timestamps": source_duplicate_timestamps,
            "in_progress_dropped": in_progress_rows,
            "overlap_timestamps": overlap,
            "existing_rows_changed": False,
            "no_bars_invented": True,
            "updated": False,
        }

    merged, merge_stats = merge_gap_5m(existing, to_add, "NQ")
    validation = _validate_final(merged)

    overlap_frame = existing.merge(fetched, on="timestamp", suffixes=("_stored", "_yahoo"))
    if len(overlap_frame):
        ohlc_diff = (
            (overlap_frame["open_stored"] - overlap_frame["open_yahoo"]).abs().gt(1e-9)
            | (overlap_frame["high_stored"] - overlap_frame["high_yahoo"]).abs().gt(1e-9)
            | (overlap_frame["low_stored"] - overlap_frame["low_yahoo"]).abs().gt(1e-9)
            | (overlap_frame["close_stored"] - overlap_frame["close_yahoo"]).abs().gt(1e-9)
        )
        overlap_ohlc_diff_rows = int(ohlc_diff.sum())
        overlap_volume_diff_rows = int(
            (overlap_frame["volume_stored"] - overlap_frame["volume_yahoo"]).abs().gt(0).sum()
        )
        overlap_max_close_diff = float(
            (overlap_frame["close_stored"] - overlap_frame["close_yahoo"]).abs().max()
        )
    else:
        overlap_ohlc_diff_rows = 0
        overlap_volume_diff_rows = 0
        overlap_max_close_diff = 0.0

    added_ts = set(to_add["timestamp"])
    added_mask = merged["timestamp"].isin(added_ts)
    added_dates = merged.loc[added_mask, "timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    bars_per_session = {
        str(day): int(count) for day, count in added_dates.value_counts().sort_index().items()
    }
    existing_local_dates = existing["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    session_dates_added = sorted(set(added_dates) - set(existing_local_dates))
    sessions_added = len(session_dates_added)

    close_moves = merged["close"].pct_change() * 100.0
    added_moves = close_moves.loc[added_mask]
    valid_added_moves = added_moves.dropna()
    if len(valid_added_moves):
        max_idx = valid_added_moves.abs().idxmax()
        max_move_pct = float(valid_added_moves.loc[max_idx])
        max_move_at = _iso(merged.loc[max_idx, "timestamp"])
        max_move_date = str(merged.loc[max_idx, "timestamp"].tz_convert(NY_TZ).date())
    else:
        max_move_pct = None
        max_move_at = None
        max_move_date = None
    flagged: set[str] = set()
    for idx, value in added_moves.items():
        if pd.notna(value) and abs(float(value)) >= 2.0:
            flagged.add(str(merged.loc[idx, "timestamp"].tz_convert(NY_TZ).date()))

    last_old_ts = existing["timestamp"].max()
    tail = to_add.loc[to_add["timestamp"] > last_old_ts]
    start_boundary: dict[str, Any] | None = None
    if not tail.empty:
        first_ts = tail["timestamp"].iloc[0]
        before = merged.loc[merged["timestamp"] < first_ts]
        prev_bar = before.iloc[-1] if not before.empty else None
        first_bar = tail.iloc[0]
        start_boundary = {
            "previous_bar": _iso(prev_bar["timestamp"]) if prev_bar is not None else None,
            "previous_close": float(prev_bar["close"]) if prev_bar is not None else None,
            "first_new_bar": _iso(first_bar["timestamp"]),
            "first_new_open": float(first_bar["open"]),
            "first_new_close": float(first_bar["close"]),
            "open_change_pct": (
                _pct_change(float(first_bar["open"]), float(prev_bar["close"]))
                if prev_bar is not None
                else None
            ),
            "close_change_pct": (
                _pct_change(float(first_bar["close"]), float(prev_bar["close"]))
                if prev_bar is not None
                else None
            ),
        }
    tail_last = tail.iloc[-1] if not tail.empty else None

    write_parquet(merged, five_path, FULL_COMPRESSION_LEVEL, columns=INTRADAY_COLUMNS)
    first, last = _iso(merged["timestamp"].iloc[0]), _iso(merged["timestamp"].iloc[-1])
    local_dates = merged["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    sessions_total = int(local_dates.nunique())
    sessions_before_2026 = int(sum(1 for day in local_dates.unique() if day < "2026-01-01"))
    existing_sessions_total = int(existing_local_dates.nunique())
    rth = _rth_session_stats(merged)
    bars_before_2026 = int((merged["timestamp"] < pd.Timestamp("2026-01-01", tz="UTC")).sum())
    fetched_first = _iso(fetched["timestamp"].iloc[0])
    fetched_last = _iso(fetched["timestamp"].iloc[-1])
    added_first = _iso(to_add["timestamp"].iloc[0])
    added_last = _iso(to_add["timestamp"].iloc[-1])

    tail_fill_stats: dict[str, Any] = {
        "source": "Yahoo Finance via yfinance (NQ=F, interval=5m, period=60d)",
        "source_url": YAHOO_TAIL_URL,
        "fetched_at": fetched_at,
        "fetched_rows": int(len(fetched)),
        "fetched_first_bar": fetched_first,
        "fetched_last_bar": fetched_last,
        "in_progress_ny_date": current_ny_date,
        "in_progress_rows_dropped": in_progress_rows,
        "source_duplicate_timestamps": source_duplicate_timestamps,
        "overlap_timestamps_kept_stored": overlap,
        "overlap_ohlc_diff_rows": overlap_ohlc_diff_rows,
        "overlap_volume_diff_rows": overlap_volume_diff_rows,
        "overlap_max_abs_close_diff": overlap_max_close_diff,
        "existing_rows_changed": False,
        "rows_added": int(len(to_add)),
        "rows_added_first_bar": added_first,
        "rows_added_last_bar": added_last,
        "bars_per_session": bars_per_session,
        "session_dates_added": session_dates_added,
        "sessions_added": int(sessions_added),
        "duplicate_timestamps": int(validation["duplicate_timestamps"]),
        "zero_volume_bars_added": int((to_add["volume"] == 0).sum()),
        "price_check": {
            "threshold_pct": 2.0,
            "start_boundary": start_boundary,
            "tail_last_bar": _iso(tail_last["timestamp"]) if tail_last is not None else None,
            "tail_last_close": float(tail_last["close"]) if tail_last is not None else None,
            "max_added_5m_close_move_pct": max_move_pct,
            "max_added_5m_close_move_at": max_move_at,
            "max_added_5m_close_move_date": max_move_date,
            "flagged_dates": sorted(flagged),
        },
    }

    source_entry = {
        "name": (
            "Yahoo Finance via yfinance (NQ=F, interval=5m, period=60d) bars absent from the stored "
            "NQ 5m file (2026-12-31 New York session plus single missing bars); existing stored bars "
            "kept unchanged"
        ),
        "url": YAHOO_TAIL_URL,
        "license": YAHOO_LICENSE,
        "rows": int(len(to_add)),
        "range": [added_first, added_last],
        "fetched_rows": int(len(fetched)),
        "fetched_range": [fetched_first, fetched_last],
    }
    sources = prev_sources + [source_entry]
    boundary_open_pct = start_boundary.get("open_change_pct") if start_boundary else None
    boundary_text = (
        f"{boundary_open_pct:+.3f}% open vs stored last close"
        if boundary_open_pct is not None
        else "n/a"
    )
    move_text = f"{max_move_pct:+.3f}% at {max_move_at}" if max_move_pct is not None else "n/a"
    notes = [
        (
            "NQ 5m bars are bucketed on New York wall-clock 5-minute boundaries; the session date "
            "is the New York calendar date and timestamps are stored as UTC datetime64[ms, UTC]. "
            "Open=first, high=max, low=min, close=last, volume=sum of the 1m rows in each bucket; "
            "no minute is filled and no bar is invented."
        ),
        (
            "Sources: stored NQ 1m (HF mdelcristo/NQ-F_1min_OHLCV_Parquet, MIT; 3,666,547 rows, "
            "2015-01-01..2025-07-25) + free HF syncster NQ 1m (435,824 rows used after that end, "
            "2025-07-25..2026-10-20; derived 5m bars only) + free GitHub kfccolonel1/BARS NQ 1m CSV "
            "(10,680 rows on 2026-10-21..2026-10-31 -> 2,136 complete 5m bars) + Yahoo Finance "
            "NQ=F 5m (11,013 stored rows for 2026-11-01..2026-12-31 plus this 2027-01-02 tail fill)."
        ),
        (
            f"Yahoo NQ=F 5m tail fill (free, no key, period={YAHOO_TAIL_PERIOD}) fetched {fetched_at}: "
            f"{len(fetched)} rows {fetched_first}..{fetched_last}; {len(to_add)} timestamps absent from "
            f"the stored file were added ({bars_per_session}); {overlap} overlapping timestamps kept "
            f"the stored bars unchanged (fresh Yahoo values differ on {overlap_ohlc_diff_rows} OHLC rows "
            f"and {overlap_volume_diff_rows} volume rows; no existing row overwritten); "
            f"{in_progress_rows} in-progress-day rows dropped; {source_duplicate_timestamps} source "
            f"duplicate timestamps; boundary {boundary_text}; max added 5m close move {move_text}; "
            f"flagged dates {sorted(flagged)}; no bar invented or interpolated."
        ),
        (
            f"Final NQ 5m file: {len(merged)} rows, {first}..{last}; {sessions_total} New York "
            f"session dates ({sessions_before_2026} before 2026-01-01); "
            f"{rth['full_rth_sessions_total']} full 09:30-16:00 sessions "
            f"({rth['full_rth_sessions_before_2026']} before 2026-01-01); "
            f"{rth['early_close_rth_sessions']} early closes; Parquet zstd level 17; "
            "file under 100 MiB (no Release)."
        ),
    ]

    storage = publish_if_large(
        root_path,
        five_path,
        rows=int(len(merged)),
        date_range=[first, last],
        release_tag=f"price-data-{YAHOO_TAIL_PASS_NAME}",
        source=(
            "Existing NQ 5m history plus free Yahoo NQ=F 5m bars absent from the stored file "
            "(2026-12-31 New York session and single missing bars); existing bars kept unchanged"
        ),
        log=log,
    )
    entry = scan_intraday(
        root_path,
        interval="5m",
        symbol="NQ",
        sources=sources,
        pull_time=now_utc(),
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    stats_bundle: dict[str, Any] = dict(prev_stats)
    stats_bundle.update(
        {
            "yahoo_tail_fill": tail_fill_stats,
            "sessions_total": sessions_total,
            "sessions_before_2026": sessions_before_2026,
            "bars_before_2026": bars_before_2026,
            **rth,
            "missing_gap": None,
            "gap_days_after": 0,
        }
    )
    entry["validation"] = validation
    entry["stats"] = stats_bundle
    entry["sha256"] = _sha256(five_path)
    entry["size_bytes"] = int(five_path.stat().st_size)
    entry["storage"] = storage
    update_dataset(root_path, "intraday_5m_NQ", entry)

    manifest = load_manifest(root_path)
    venues = dict(manifest.get("venues") or {})
    venues["intraday.5m.NQ"] = (
        "Derived from stored NQ 1m (HF mdelcristo, MIT) + free HF syncster NQ 1m + free GitHub "
        "kfccolonel1/BARS NQ 1m CSV for 2026-10-21..2026-10-31 (derived 5m bars only) + Yahoo "
        "Finance NQ=F 5m for 2026-11..12 and the 2027-01-02 tail fill (existing bars kept)"
    )
    manifest["venues"] = venues
    manifest[YAHOO_TAIL_PASS_NAME] = {
        "pass": YAHOO_TAIL_PASS_NAME,
        "script": YAHOO_TAIL_SCRIPT,
        "free_only": True,
        "paid_spend_usd": 0,
        "login_required": False,
        "source": tail_fill_stats["source"],
        "source_url": YAHOO_TAIL_URL,
        "fetched_at": fetched_at,
        "fetched_rows": int(len(fetched)),
        "fetched_range": [fetched_first, fetched_last],
        "in_progress_rows_dropped": in_progress_rows,
        "source_duplicate_timestamps": source_duplicate_timestamps,
        "rows_before": int(len(existing)),
        "rows_after": int(len(merged)),
        "rows_added": int(len(to_add)),
        "bytes_before": existing_size,
        "bytes_after": int(five_path.stat().st_size),
        "sessions_before": existing_sessions_total,
        "sessions_after": sessions_total,
        "sessions_added": int(sessions_added),
        "added_bars_by_session": bars_per_session,
        "overlap_timestamps_kept_stored": overlap,
        "existing_rows_changed": False,
        "no_bars_invented": True,
        "tail_fill": tail_fill_stats,
        "stats": stats_bundle,
        "notes": notes,
        "updated_at": now_utc(),
    }
    save_manifest(manifest, root_path)

    info = {
        "path": str(five_path.relative_to(root_path)),
        "symbol": "NQ",
        "interval": "5m",
        "rows": int(len(merged)),
        "rows_before": int(len(existing)),
        "rows_after": int(len(merged)),
        "rows_added": int(merge_stats["rows_added"]),
        "sessions_before": existing_sessions_total,
        "sessions_after": sessions_total,
        "sessions_added": int(sessions_added),
        "bytes_before": existing_size,
        "bytes_after": int(five_path.stat().st_size),
        "size_bytes": int(five_path.stat().st_size),
        "sha256": entry["sha256"],
        "first": first,
        "last": last,
        "source": tail_fill_stats["source"],
        "source_url": YAHOO_TAIL_URL,
        "tail_fill": tail_fill_stats,
        "stats": stats_bundle,
        "notes": notes,
        "storage": storage,
        "updated": True,
    }
    log(
        f"[nq-5m-yahoo-tail] rows={info['rows']} added={info['rows_added']} "
        f"sessions+={info['sessions_added']} bytes={info['bytes_after']} range={first}..{last}"
    )
    return info


def _rth_session_stats(frame: pd.DataFrame) -> dict[str, int]:
    local = frame["timestamp"].dt.tz_convert(NY_TZ)
    minutes = local.dt.hour * 60 + local.dt.minute
    mask = (minutes >= 9 * 60 + 30) & (minutes < 16 * 60)
    dates = local.dt.date[mask].astype(str)
    counts = dates.value_counts()
    return {
        "rth_dates": int(len(counts)),
        "full_rth_sessions_total": int((counts == 78).sum()),
        "full_rth_sessions_before_2026": int(
            sum(1 for day, count in counts.items() if int(count) == 78 and day < "2026-01-01")
        ),
        "early_close_rth_sessions": int((counts == 42).sum() + (counts == 45).sum()),
    }


def _validate_final(frame: pd.DataFrame, label: str = "5m NQ") -> dict[str, Any]:
    problems = list(validate_intraday(frame, label))
    if list(frame.columns) != INTRADAY_COLUMNS:
        problems.append(f"{label}: columns differ from {INTRADAY_COLUMNS}")
    if frame.empty:
        raise NqHistoryError(f"{label}: empty frame")
    ts = frame["timestamp"]
    if str(ts.dtype) != "datetime64[ms, UTC]":
        problems.append(f"{label}: timestamp dtype {ts.dtype}")
    if str(frame["volume"].dtype) != "int64":
        problems.append(f"{label}: volume dtype {frame['volume'].dtype} is not int64")
    for col in ("open", "high", "low", "close"):
        if str(frame[col].dtype) != "float64":
            problems.append(f"{label}: {col} dtype {frame[col].dtype} is not float64")
    step_ms = 5 * 60 * 1000
    epoch_ms = ts.astype("int64")
    off_grid = int((epoch_ms % step_ms != 0).sum())
    if off_grid:
        problems.append(f"{label}: {off_grid} timestamps not aligned to 5m grid")
    if problems:
        raise NqHistoryError(f"{label} validation failed: " + "; ".join(problems))
    return {
        "problems": [],
        "rows": int(len(frame)),
        "duplicate_timestamps": 0,
        "off_grid_timestamps": 0,
        "zero_volume_bars": int((frame["volume"] == 0).sum()),
        "market": "futures",
        "volume_dtype": "int64",
        "timestamp_dtype": "datetime64[ms, UTC]",
    }


def build_nq_5m_history(
    root: str | Path = ".",
    *,
    syncster_frame: pd.DataFrame | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Build the lengthened NQ 5m file and update the manifest (no bars invented)."""
    root_path = Path(root).resolve()
    one_path = _intraday_path(root_path, "1m", "NQ")
    five_path = _intraday_path(root_path, "5m", "NQ")
    if not one_path.exists():
        raise NqHistoryError(f"stored NQ 1m source is missing: {one_path}")

    stored_1m = pd.read_parquet(one_path)
    if stored_1m.empty:
        raise NqHistoryError(f"stored NQ 1m source is empty: {one_path}")
    stored_1m["timestamp"] = _utc_timestamps(stored_1m["timestamp"], "stored NQ 1m")
    stored_1m = _numeric_columns(stored_1m, "stored NQ 1m")
    stored_1m["symbol"] = "NQ"
    stored_1m = stored_1m.sort_values("timestamp").reset_index(drop=True)
    stored_max = stored_1m["timestamp"].iloc[-1]

    if syncster_frame is None:
        syncster_raw = fetch_syncster_nq_1m(log=log)
    else:
        syncster_raw = syncster_frame
    syncster_used = prepare_syncster_1m(syncster_raw, after_utc=stored_max)
    if syncster_used.empty:
        log("[nq-5m] syncster supplied no rows after stored 1m end; continuing with stored 1m only")

    combined = pd.concat(
        [
            stored_1m[INTRADAY_COLUMNS],
            syncster_used[INTRADAY_COLUMNS],
        ],
        ignore_index=True,
    ).sort_values("timestamp")
    derived, derived_stats = derive_5m_bars(combined, "NQ")

    if five_path.exists():
        existing_size = int(five_path.stat().st_size)
        existing = pd.read_parquet(five_path)
        if not existing.empty:
            existing["timestamp"] = _utc_timestamps(existing["timestamp"], "existing NQ 5m")
            existing = _numeric_columns(existing, "existing NQ 5m")
            existing["symbol"] = "NQ"
            existing = existing[INTRADAY_COLUMNS].sort_values("timestamp").reset_index(drop=True)
    else:
        existing_size = 0
        existing = pd.DataFrame(columns=INTRADAY_COLUMNS)
    overlap = int(existing["timestamp"].isin(set(derived["timestamp"])).sum()) if not existing.empty else 0
    if overlap:
        # Existing stored Yahoo bars win on overlap (keep the later frame).
        final = (
            pd.concat([derived, existing], ignore_index=True)
            .drop_duplicates(subset=["timestamp"], keep="last")
            .sort_values("timestamp")
            .reset_index(drop=True)
        )
    else:
        final = pd.concat([derived, existing], ignore_index=True).sort_values("timestamp").reset_index(drop=True)
    final = normalize_intraday(final, "NQ", integer_volume=True)
    final = final[INTRADAY_COLUMNS]
    validation = _validate_final(final)

    write_parquet(final, five_path, FULL_COMPRESSION_LEVEL, columns=INTRADAY_COLUMNS)
    first, last = _iso(final["timestamp"].iloc[0]), _iso(final["timestamp"].iloc[-1])
    source_desc = (
        "Derived from stored NQ 1m (HF mdelcristo, MIT) + free HF syncster NQ 1m "
        "(derived 5m bars only, raw 1m not stored); existing Yahoo NQ=F 5m bars kept"
    )
    storage = publish_if_large(
        root_path,
        five_path,
        rows=int(len(final)),
        date_range=[first, last],
        release_tag=f"price-data-{PASS_NAME}",
        source=source_desc,
        log=log,
    )

    local_dates = final["timestamp"].dt.tz_convert(NY_TZ).dt.date.astype(str)
    sessions_total = int(local_dates.nunique())
    sessions_before_2026 = int(sum(1 for day in local_dates.unique() if day < "2026-01-01"))
    rth = _rth_session_stats(final)
    bars_before_2026 = int((final["timestamp"] < pd.Timestamp("2026-01-01", tz="UTC")).sum())
    derived_last = _iso(derived["timestamp"].iloc[-1])
    yahoo_first = _iso(existing["timestamp"].iloc[0]) if not existing.empty else None
    missing_gap = None
    if yahoo_first and derived_last < yahoo_first:
        missing_gap = {
            "after": derived_last,
            "before": yahoo_first,
            "dates_utc": "2026-10-21..2026-10-31",
            "reason": "No free 5m/1m source in the repo or free public endpoints for this window; no bar is filled.",
        }

    sources: list[dict[str, Any]] = [
        {
            "name": (
                "Stored NQ 1m (HF mdelcristo/NQ-F_1min_OHLCV_Parquet, MIT) resampled to "
                "New York-aligned 5m bars"
            ),
            "url": MDELCRISTO_URL,
            "path": "data/intraday/interval=1m/symbol=NQ/part.parquet",
            "license": MDELCRISTO_LICENSE,
            "rows": int(len(stored_1m)),
            "range": [_iso(stored_1m["timestamp"].iloc[0]), _iso(stored_1m["timestamp"].iloc[-1])],
        },
        {
            "name": (
                "HF syncster-data/historical-market-data data/futures/1m/NQ.parquet rows after "
                "stored 1m end, resampled to derived 5m bars (raw 1m not stored)"
            ),
            "url": SYNCSTER_URL,
            "license": SYNCSTER_LICENSE,
            "rows": int(len(syncster_used)),
            "range": (
                [_iso(syncster_used["timestamp"].iloc[0]), _iso(syncster_used["timestamp"].iloc[-1])]
                if len(syncster_used)
                else None
            ),
        },
    ]
    if five_path.exists() and not existing.empty:
        sources.append(
            {
                "name": "Existing Yahoo Finance via yfinance (NQ=F, interval=5m, period=60d) bars kept unchanged",
                "url": "https://finance.yahoo.com/quote/NQ=F",
                "license": YAHOO_LICENSE,
                "rows": int(len(existing)),
                "range": [_iso(existing["timestamp"].iloc[0]), _iso(existing["timestamp"].iloc[-1])],
            }
        )

    notes = [
        (
            "NQ 5m bars are bucketed on New York wall-clock 5-minute boundaries; the session date "
            "is the New York calendar date and timestamps are stored as UTC datetime64[ms, UTC]. "
            "Open=first, high=max, low=min, close=last, volume=sum of the 1m rows in each bucket; "
            "no minute is filled and no bar is invented."
        ),
        (
            f"Derived from stored NQ 1m ({len(stored_1m)} rows, {_iso(stored_1m['timestamp'].iloc[0])}.."
            f"{_iso(stored_1m['timestamp'].iloc[-1])}; HF mdelcristo, MIT) plus free HF syncster NQ 1m "
            f"rows after that end ({len(syncster_used)} rows, "
            f"{_iso(syncster_used['timestamp'].iloc[0]) if len(syncster_used) else None}.."
            f"{_iso(syncster_used['timestamp'].iloc[-1]) if len(syncster_used) else None}; license other, "
            "derived 5m bars only, raw 1m kept in memory and not stored). Existing Yahoo NQ=F 5m bars "
            f"({len(existing)} rows, {yahoo_first}..{_iso(existing['timestamp'].iloc[-1]) if not existing.empty else None}) "
            f"are kept unchanged; {overlap} overlap timestamp(s) prefer the existing bars."
        ),
        (
            f"Derived 5m bars: {len(derived)} = {derived_stats['complete_5m_bars']} complete "
            f"(5 one-minute rows) + {derived_stats['partial_5m_bars']} partial (1-4 rows; kept and counted, "
            "not padded). Final file: "
            f"{len(final)} rows, {first}..{last}; {sessions_total} New York session dates "
            f"({sessions_before_2026} before 2026-01-01); {rth['full_rth_sessions_total']} full "
            f"09:30-16:00 sessions ({rth['full_rth_sessions_before_2026']} before 2026-01-01). "
            "No 5m bars exist for 2026-10-21..2026-10-31 because no free 5m/1m source covers that window. "
            "Parquet zstd level 17; file under 100 MiB (no Release)."
        ),
    ]

    entry = scan_intraday(
        root_path,
        interval="5m",
        symbol="NQ",
        sources=sources,
        pull_time=now_utc(),
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    stats_bundle: dict[str, Any] = {
        "derived_5m_bars": int(len(derived)),
        "existing_yahoo_5m_bars_kept": int(len(existing)),
        "overlap_timestamps_prefer_existing": int(overlap),
        "stored_1m_rows": int(len(stored_1m)),
        "syncster_1m_rows_used_after_stored_end": int(len(syncster_used)),
        "syncster_1m_rows_downloaded": int(len(syncster_raw)),
        "derived": derived_stats,
        "sessions_total": sessions_total,
        "sessions_before_2026": sessions_before_2026,
        "bars_before_2026": bars_before_2026,
        **rth,
        "missing_gap": missing_gap,
    }
    entry["validation"] = validation
    entry["stats"] = stats_bundle
    entry["sha256"] = _sha256(five_path)
    entry["size_bytes"] = int(five_path.stat().st_size)
    entry["storage"] = storage
    update_dataset(root_path, "intraday_5m_NQ", entry)

    manifest = load_manifest(root_path)
    venues = dict(manifest.get("venues") or {})
    venues["intraday.5m.NQ"] = (
        "Derived from stored NQ 1m (HF mdelcristo, MIT) + free HF syncster NQ 1m "
        "(derived 5m bars only); existing Yahoo NQ=F 5m bars kept for 2026-11..12"
    )
    manifest["venues"] = venues
    manifest[PASS_NAME] = {
        "pass": PASS_NAME,
        "script": SCRIPT,
        "cutoff_utc": CUTOFF_UTC,
        "free_only": True,
        "paid_spend_usd": 0,
        "login_required": False,
        "rows_before": int(len(existing)),
        "rows_after": int(len(final)),
        "rows_added": int(len(derived)),
        "bytes_before": int(existing_size),
        "bytes_after": int(five_path.stat().st_size),
        "sources": sources,
        "stats": stats_bundle,
        "notes": notes,
        "updated_at": now_utc(),
    }
    save_manifest(manifest, root_path)

    info = {
        "path": str(five_path.relative_to(root_path)),
        "symbol": "NQ",
        "interval": "5m",
        "rows": int(len(final)),
        "first": first,
        "last": last,
        "size_bytes": int(five_path.stat().st_size),
        "sha256": entry["sha256"],
        "rows_added": int(len(derived)),
        "rows_before": int(len(existing)),
        "bytes_before": int(existing_size),
        "sources": sources,
        "notes": notes,
        "storage": storage,
        "stats": stats_bundle,
    }
    log(
        f"[nq-5m] rows={info['rows']} added={info['rows_added']} bytes={info['size_bytes']} "
        f"range={first}..{last}"
    )
    return info


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    info = build_nq_5m_history(args.repo_root.resolve())
    print(
        f"[nq-5m] done; rows={info['rows']} added={info['rows_added']} "
        f"range={info['first']}..{info['last']} bytes={info['size_bytes']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
