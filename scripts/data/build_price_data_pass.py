#!/usr/bin/env python3
"""Build the missing free price series for blocked specs (2026-12-29 pass).

Series built:
- XRP daily: Yahoo Finance via yfinance (`XRP-USD`), stored as ticker XRP.
- ETH 4h: Binance public klines ETHUSDT via data-api.binance.vision, no key.
- NQ 1m: Hugging Face `mdelcristo/NQ-F_1min_OHLCV_Parquet` (MIT), 2015-2025 files.
- CL 1h: Yahoo Finance via yfinance (`CL=F`, interval=1h, 730 days).
- META 15m: derived from HF `syncster-data/historical-market-data` META 1m
  (license "other": derived 15m bars only, raw 1m bars are not copied).
- QQQ 5m gap fill: derived from the same HF syncster QQQ 1m (derived bars only)
  and merged into the existing QQQ 5m file, keeping existing rows on overlaps.

All outputs use the repo schemas, Parquet zstd 17, and refresh
`data/manifest.json`.
"""

from __future__ import annotations

import argparse
import io
import sys
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.manifest import load_manifest, now_utc, save_manifest, update_dataset  # noqa: E402
from marketdb.sources.binance import fetch_binance_klines  # noqa: E402
from marketdb.sources.yahoo import fetch_daily_yahoo, fetch_intraday_yahoo  # noqa: E402
from marketdb.storage import (  # noqa: E402
    FULL_COMPRESSION_LEVEL,
    normalize_daily,
    normalize_intraday,
    write_parquet,
)
from marketdb.summarize import scan_daily, scan_intraday  # noqa: E402

UA = {"User-Agent": "youtube-trading-credibility-data/1.0"}
NQ_BASE = "https://huggingface.co/datasets/mdelcristo/NQ-F_1min_OHLCV_Parquet/resolve/main"
SYNC_BASE = "https://huggingface.co/datasets/syncster-data/historical-market-data/resolve/main"
SYNC_META_URL = f"{SYNC_BASE}/data/stocks/1m/M/META.parquet"
SYNC_QQQ_URL = f"{SYNC_BASE}/data/stocks/1m/Q/QQQ.parquet"


def _download(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as resp:  # noqa: S310 - fixed public URL
        dest.write_bytes(resp.read())
    return dest


def _write_daily(root: Path, ticker: str, df: pd.DataFrame) -> dict:
    path = root / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
    write_parquet(df, path, FULL_COMPRESSION_LEVEL)
    return {
        "path": str(path.relative_to(root)),
        "rows": int(len(df)),
        "first": df["date"].min().date().isoformat(),
        "last": df["date"].max().date().isoformat(),
        "size_bytes": int(path.stat().st_size),
    }


def _write_intraday(root: Path, interval: str, symbol: str, df: pd.DataFrame) -> dict:
    path = root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"
    write_parquet(df, path, FULL_COMPRESSION_LEVEL)
    return {
        "path": str(path.relative_to(root)),
        "rows": int(len(df)),
        "first": pd.Timestamp(df["timestamp"].min()).isoformat(),
        "last": pd.Timestamp(df["timestamp"].max()).isoformat(),
        "size_bytes": int(path.stat().st_size),
    }


def _syncster_regular_bars(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Derive regular-session bars from syncster 1m data (license other, derived only)."""
    out = df.copy()
    out["ts"] = pd.to_datetime(out["ts"], utc=True)
    out = out.sort_values("ts").drop_duplicates("ts", keep="last")
    local = out["ts"].dt.tz_convert("America/New_York")
    mask = (local.dt.time >= pd.Timestamp("09:30").time()) & (local.dt.time < pd.Timestamp("16:00").time())
    reg = out.loc[mask].copy()
    reg["local"] = local[mask].dt.tz_localize(None)
    reg = reg.set_index("local")
    frames = []
    for day, daydf in reg.groupby(reg.index.date):
        origin = pd.Timestamp(f"{day} 09:30:00")
        agg = daydf.resample(rule, label="left", closed="left", origin=origin).agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
        )
        count = daydf["open"].resample(rule, label="left", closed="left", origin=origin).count()
        frames.append(agg[count > 0])
    bars = pd.concat(frames)
    bars.index = bars.index.tz_localize("America/New_York").tz_convert("UTC")
    bars = bars.rename_axis("timestamp").reset_index()
    # Keep only bars on the NYSE regular-session grid: a bar may not start at or
    # after the early-close bell (13:00 ET) and holidays are excluded.
    import numpy as np
    import exchange_calendars as xc

    cal = xc.get_calendar("XNYS")
    ts = pd.DatetimeIndex(bars["timestamp"])
    local = ts.tz_convert("America/New_York")
    days = pd.DatetimeIndex(local.normalize()).tz_localize(None)
    keep = np.zeros(len(ts), dtype=bool)
    for day in days.unique():
        day = pd.Timestamp(day)
        if day < cal.first_session or day > cal.last_session or not cal.is_session(day):
            continue
        keep |= np.asarray((days == day) & (ts >= cal.session_open(day)) & (ts < cal.session_close(day)))
    return bars.loc[keep].reset_index(drop=True)


def _load_syncster(url: str, cache: Path) -> pd.DataFrame:
    path = _download(url, cache)
    return pd.read_parquet(path)


def _load_nq_1m(cache: Path) -> pd.DataFrame:
    frames = []
    for year in range(2015, 2026):
        path = _download(f"{NQ_BASE}/NQ_1min_{year}.parquet", cache / f"NQ_1min_{year}.parquet")
        frames.append(pd.read_parquet(path))
    raw = pd.concat(frames, ignore_index=True)
    raw["timestamp"] = pd.to_datetime(raw["timestamp"]).dt.tz_localize("UTC")
    return normalize_intraday(raw, "NQ", integer_volume=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    cache = root / "data" / "_cache" / "price_data_pass"
    pull_time = now_utc()
    built: dict[str, dict] = {}

    # 1) XRP daily from Yahoo (same daily source as the other crypto daily series).
    frames, failed, notes_yf = fetch_daily_yahoo(["XRP-USD"], period="max", log=lambda _m: None)
    if failed or "XRP-USD" not in frames:
        raise RuntimeError(f"XRP-USD daily download failed; failed={failed}; notes={notes_yf}")
    xrp = normalize_daily(frames["XRP-USD"].copy(), "XRP")
    built["XRP_daily"] = _write_daily(root, "XRP", xrp)

    # 2) ETH 4h from Binance public klines.
    eth = fetch_binance_klines("ETHUSDT", "4h", symbol_label="ETH-USD", log=lambda _m: None)
    if eth.empty:
        raise RuntimeError("ETHUSDT 4h download returned no rows")
    built["ETH_4h"] = _write_intraday(root, "4h", "ETH-USD", eth)

    # 3) NQ 1m from Hugging Face mdelcristo dataset (MIT).
    nq = _load_nq_1m(cache)
    built["NQ_1m"] = _write_intraday(root, "1m", "NQ", nq)

    # 4) CL 1h from Yahoo (730 days).
    cl_raw = fetch_intraday_yahoo("CL=F", "1h", period="730d", integer_volume=True, log=lambda _m: None)
    if cl_raw is None or cl_raw.empty:
        raise RuntimeError("CL=F 1h download returned no rows")
    cl = normalize_intraday(cl_raw, "CL", integer_volume=True)
    built["CL_1h"] = _write_intraday(root, "1h", "CL", cl)

    # 5) META 15m derived from syncster META 1m.
    meta_raw = _load_syncster(SYNC_META_URL, cache / "sync_META_1m.parquet")
    meta15 = normalize_intraday(_syncster_regular_bars(meta_raw, "15min"), "META", integer_volume=True)
    built["META_15m"] = _write_intraday(root, "15m", "META", meta15)

    # 6) QQQ 5m gap fill derived from syncster QQQ 1m; keep existing rows on overlap.
    qqq_existing_path = root / "data" / "intraday" / "interval=5m" / "symbol=QQQ" / "part.parquet"
    existing = pd.read_parquet(qqq_existing_path)
    existing["timestamp"] = pd.to_datetime(existing["timestamp"], utc=True)
    qqq_raw = _load_syncster(SYNC_QQQ_URL, cache / "sync_QQQ_1m.parquet")
    qqq5 = normalize_intraday(_syncster_regular_bars(qqq_raw, "5min"), "QQQ", integer_volume=True)
    lo = pd.Timestamp(existing["timestamp"].min())
    hi = pd.Timestamp(existing["timestamp"].max())
    fill = qqq5[(qqq5["timestamp"] >= lo) & (qqq5["timestamp"] <= hi)].copy()
    have = set(existing["timestamp"])
    added = fill[~fill["timestamp"].isin(have)]
    merged = pd.concat([existing, added], ignore_index=True).sort_values("timestamp")
    merged = normalize_intraday(merged, "QQQ", integer_volume=True)
    built["QQQ_5m_fill"] = {
        **_write_intraday(root, "5m", "QQQ", merged),
        "added_rows": int(len(added)),
        "added_first": added["timestamp"].min().isoformat() if len(added) else None,
        "added_last": added["timestamp"].max().isoformat() if len(added) else None,
    }

    # Refresh manifest entries.
    manifest = load_manifest(root)
    existing_daily = (manifest.get("datasets") or {}).get("daily_us_stocks") or {}
    notes = list(existing_daily.get("notes") or [])
    notes.append(
        "Added 2026-12-29: XRP daily (ticker XRP) from Yahoo Finance via yfinance XRP-USD, full history."
    )
    daily_entry = scan_daily(
        root,
        source=(
            existing_daily.get("source")
            or "Yahoo Finance via yfinance for stored daily equities/ETFs; VIX index daily OHLC from "
            "Hugging Face thillsss/SPX-MES-VIX-data (VIX_daily.txt; derived OHLC bars only)."
        ),
        pull_time=existing_daily.get("pull_time") or pull_time,
        failed_symbols=existing_daily.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    daily_entry["source"] = (
        "Yahoo Finance via yfinance for stored daily equities/ETFs and XRP-USD (stored as XRP); VIX index "
        "daily OHLC from Hugging Face thillsss/SPX-MES-VIX-data (VIX_daily.txt; derived OHLC bars only)."
    )
    update_dataset(root, "daily_us_stocks", daily_entry)

    def _entry(interval: str, symbol: str, source: dict, notes_list: list[str]) -> None:
        entry = scan_intraday(
            root,
            interval=interval,
            symbol=symbol,
            sources=[source],
            pull_time=pull_time,
            failed=[],
            notes=notes_list,
            compression_level=FULL_COMPRESSION_LEVEL,
        )
        update_dataset(root, f"intraday_{interval}_{symbol}", entry)

    _entry(
        "4h",
        "ETH-USD",
        {
            "name": "Binance public klines ETHUSDT interval=4h via data-api.binance.vision",
            "url": "https://data-api.binance.vision",
            "license": "Binance public market data (free, no key)",
            "rows": built["ETH_4h"]["rows"],
            "range": [built["ETH_4h"]["first"], built["ETH_4h"]["last"]],
        },
        ["Crypto 24/7 bars; incomplete current bar dropped; no bars filled."],
    )
    _entry(
        "1m",
        "NQ",
        {
            "name": "Hugging Face mdelcristo/NQ-F_1min_OHLCV_Parquet (NQ_1min_2015..2025.parquet)",
            "url": NQ_BASE,
            "license": "MIT",
            "rows": built["NQ_1m"]["rows"],
            "range": [built["NQ_1m"]["first"], built["NQ_1m"]["last"]],
        },
        [
            "Source timestamps are naive and match CME UTC session hours (session opens 23:00Z / 18:00 ET); "
            "treated as UTC. Duplicate timestamps dropped keeping last; no bars filled. 2026 and 30s bars are not in this dataset."
        ],
    )
    _entry(
        "1h",
        "CL",
        {
            "name": "Yahoo Finance via yfinance (CL=F, interval=1h, period=730d)",
            "url": "https://query1.finance.yahoo.com/",
            "symbol": "CL=F",
            "interval": "1h",
            "license": "Yahoo Finance public data (unofficial, free)",
            "rows": built["CL_1h"]["rows"],
            "range": [built["CL_1h"]["first"], built["CL_1h"]["last"]],
        },
        ["Yahoo intraday history is limited to 730 days; this is the full available window."],
    )
    _entry(
        "15m",
        "META",
        {
            "name": "HF syncster-data/historical-market-data META 1m resampled to 15m regular-session bars",
            "url": SYNC_META_URL,
            "license": "other (HF syncster-data/historical-market-data); derived 15m bars only, raw 1m bars not copied",
            "rows": built["META_15m"]["rows"],
            "range": [built["META_15m"]["first"], built["META_15m"]["last"]],
        },
        [
            "Derived from 1m source rows (2016-01-04..2026-10-23) using regular session 09:30-16:00 New York only; "
            "OHLCV resampled on 15m buckets, empty buckets skipped, no bars filled."
        ],
    )

    qqq_entry = scan_intraday(
        root,
        interval="5m",
        symbol="QQQ",
        sources=[
            {
                "name": "halloall/download fork 5m (from 2025-10-28 to 2026-01-23) + yfinance (~60 days)",
                "url": "https://github.com/halloall/download",
                "rows": int(len(existing)),
                "range": [existing["timestamp"].min().isoformat(), existing["timestamp"].max().isoformat()],
            },
            {
                "name": "HF syncster-data/historical-market-data QQQ 1m resampled to 5m regular-session bars (gap fill only)",
                "url": SYNC_QQQ_URL,
                "license": "other (HF syncster-data/historical-market-data); derived 5m bars only, raw 1m bars not copied",
                "rows": built["QQQ_5m_fill"]["added_rows"],
                "range": [built["QQQ_5m_fill"]["added_first"], built["QQQ_5m_fill"]["added_last"]],
            },
        ],
        pull_time=pull_time,
        failed=[],
        notes=[
            "Filled the 2026-01-26..2026-10-23 login gap with 5m bars derived from HF syncster QQQ 1m (license other; "
            "derived bars only). Existing stored rows win on overlapping timestamps; no bars invented. "
            "MNQ futures volume is still not stored."
        ],
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    update_dataset(root, "intraday_5m_QQQ", qqq_entry)

    manifest = load_manifest(root)
    manifest.setdefault("price_data_pass_2026_12_29", built)
    save_manifest(manifest, root)

    for key, info in built.items():
        print(f"[price pass] {key}: {info}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
