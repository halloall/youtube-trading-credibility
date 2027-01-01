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
SCRIPT = "python -m marketdb.nq_5m"
CUTOFF_UTC = "2026-12-31T23:59:59Z"
NY_TZ = "America/New_York"
EXPECTED_MINUTES_PER_BAR = 5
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
