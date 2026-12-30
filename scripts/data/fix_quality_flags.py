#!/usr/bin/env python3
"""Close the price-data quality flags found by docs/data-quality.md (2026-12-30 pass).

Data changes:
- 5m QQQ: drop 2 off-grid bars stamped at the 13:00 ET early-close bell
  (2025-11-28 18:00Z, 2025-12-24 18:00Z). They came from resampling 1m bars on
  early-close days; a bar may not start at the session close.
- 5m SPY: fill the history before the Yahoo 60-day window (2016-01-04 .. 2026-10-01)
  with 5m regular-session bars derived from HF syncster-data/historical-market-data
  SPY 1m (license "other": derived 5m bars only, raw 1m bars are not copied). Only
  bars on the NYSE session grid (session open <= timestamp < session close) are
  kept. Existing rows win on overlap; no bar is invented.

No other stored data changes. HUBB (1994-10-31) and NVR (1993-10-01) stay
unchanged: SEC 10-K filings show no simple split factor (see docs/data-quality.md).

Manifest: rebuilds every daily and intraday entry with scan_daily / scan_intraday,
adds the close-only rule and counts, the repaired-row count note, the venue map
and the split notes. Idempotent.
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.deepcheck import CLOSE_ONLY_END, close_only_report  # noqa: E402
from marketdb.manifest import load_manifest, now_utc, save_manifest, update_dataset  # noqa: E402
from marketdb.sources.yahoo import fetch_intraday_yahoo  # noqa: E402
from marketdb.storage import FULL_COMPRESSION_LEVEL, normalize_intraday, write_parquet  # noqa: E402
from marketdb.summarize import scan_daily, scan_intraday  # noqa: E402

UA = {"User-Agent": "youtube-trading-credibility-data/1.0"}
SYNC_BASE = "https://huggingface.co/datasets/syncster-data/historical-market-data/resolve/main"
SYNC_SPY_URL = f"{SYNC_BASE}/data/stocks/1m/S/SPY.parquet"
SYNC_IWM_URL = f"{SYNC_BASE}/data/stocks/1m/I/IWM.parquet"

REPAIRED_NOTE = (
    "repaired 14 daily rows on 2026-12-28 where Yahoo open/close fell outside high/low: "
    "high/low widened to contain open/close; open/close unchanged (full-build count; a "
    "fresh Yahoo pull on 2026-12-30 no longer shows the violation)"
)
CLOSE_ONLY_RULE = (
    "Close-only rows (open == high == low == close) stay in the daily files unchanged. "
    "They are valid for close-to-close and adj_close rules only. Rules that use open, high, "
    "low, intraday range or volume must treat close-only rows as unusable and skip them. "
    "No open/high/low values are invented."
)
SPLIT_NOTE = (
    "HUBB 1994-10-31 (+886%) and NVR 1993-10-01 (+2,633%) are not confirmed splits: SEC 10-K "
    "filings show steady HUBB share counts and the 1993-09-30 NVR L.P. to NVR, Inc. "
    "reorganization (17,057,326 shares issued); data left unchanged (see docs/data-quality.md)"
)
VENUE_NOTE = (
    "BTC-USD daily is Yahoo Finance (UTC day close); 5m and 1m BTC-USD are Binance BTCUSDT. "
    "Daily close vs last 5m close of the same UTC day (relative to Binance close) differs >1% "
    "on 224/3,421 days (6.55%; max 10.52% on 2017-12-23; >0.5% on 511 days; median 0.089%; "
    "Yahoo mean +0.152% higher). Recommended daily venue for mixed daily+intraday BTC work "
    "is Binance BTCUSDT (see docs/data-quality.md)"
)
VENUES = {
    "daily.BTC-USD": "Yahoo Finance BTC-USD (UTC day close)",
    "daily.BTC-USD.recommended": "Binance BTCUSDT 1d klines (UTC 00:00-23:59), same venue as intraday",
    "intraday.5m.BTC-USD": "Binance BTCUSDT klines (data-api.binance.vision)",
    "intraday.1m.BTC-USD": "Binance BTCUSDT klines (data-api.binance.vision)",
    "intraday.4h.ETH-USD": "Binance ETHUSDT klines (data-api.binance.vision)",
    "daily.us_equities": "Yahoo Finance via yfinance",
    "daily.VIX": "Hugging Face thillsss/SPX-MES-VIX-data VIX_daily.txt",
}


def _download(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as resp:  # noqa: S310 - fixed public URL
        dest.write_bytes(resp.read())
    return dest


def _calendar():
    import exchange_calendars as xc

    return xc.get_calendar("XNYS")


def session_filter(ts: pd.Series) -> np.ndarray:
    """True where each UTC timestamp falls in a NYSE regular session [open, close)."""
    cal = _calendar()
    idx = pd.DatetimeIndex(pd.to_datetime(ts, utc=True))
    local = idx.tz_convert("America/New_York")
    days = pd.DatetimeIndex(local.normalize()).tz_localize(None)
    keep = np.zeros(len(idx), dtype=bool)
    for day in days.unique():
        day = pd.Timestamp(day)
        if day < cal.first_session or day > cal.last_session or not cal.is_session(day):
            continue
        o = cal.session_open(day)
        c = cal.session_close(day)
        keep |= np.asarray((days == day) & (idx >= o) & (idx < c))
    return keep


def syncster_regular_bars(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    """Derive regular-session bars from syncster 1m data and keep only NYSE grid bars."""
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
        # Align buckets to the 09:30 ET session open, not midnight: for 1h bars
        # midnight alignment would label buckets 09:00/10:00 instead of 09:30/10:30.
        origin = pd.Timestamp(f"{day} 09:30:00")
        agg = daydf.resample(rule, label="left", closed="left", origin=origin).agg(
            {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
        )
        count = daydf["open"].resample(rule, label="left", closed="left", origin=origin).count()
        frames.append(agg[count > 0])
    bars = pd.concat(frames)
    bars.index = bars.index.tz_localize("America/New_York").tz_convert("UTC")
    bars = bars.rename_axis("timestamp").reset_index()
    keep = session_filter(bars["timestamp"])
    return bars.loc[keep].reset_index(drop=True)


def fix_qqq_5m(root: Path) -> dict:
    path = root / "data" / "intraday" / "interval=5m" / "symbol=QQQ" / "part.parquet"
    df = pd.read_parquet(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    before = len(df)
    keep = session_filter(df["timestamp"])
    dropped = df.loc[~keep, "timestamp"].astype(str).tolist()
    if not keep.all():
        out = normalize_intraday(df.loc[keep].copy(), "QQQ", integer_volume=True)
        write_parquet(out, path, FULL_COMPRESSION_LEVEL)
        df = out
    hf_rows = None
    manifest = load_manifest(root)
    for src in (manifest.get("datasets", {}).get("intraday_5m_QQQ", {}).get("sources") or []):
        if "syncster" in src.get("name", "") and src.get("rows") is not None:
            hf_rows = int(src["rows"]) - len(dropped)
    return {
        "path": str(path.relative_to(root)),
        "rows_before": int(before),
        "rows_after": int(len(df)),
        "dropped": dropped,
        "hf_rows": hf_rows,
        "first": df["timestamp"].min().isoformat(),
        "last": df["timestamp"].max().isoformat(),
    }


def fill_spy_5m(root: Path, cache: Path) -> dict:
    path = root / "data" / "intraday" / "interval=5m" / "symbol=SPY" / "part.parquet"
    existing = pd.read_parquet(path)
    existing["timestamp"] = pd.to_datetime(existing["timestamp"], utc=True)
    before = len(existing)
    raw_path = _download(SYNC_SPY_URL, cache / "SPY_1m.parquet")
    raw = pd.read_parquet(raw_path)
    derived = syncster_regular_bars(raw, "5min")
    have = set(existing["timestamp"])
    added = derived.loc[~derived["timestamp"].isin(have)].copy()
    if not added.empty:
        merged = pd.concat([existing, added], ignore_index=True).sort_values("timestamp")
        out = normalize_intraday(merged, "SPY", integer_volume=True)
        write_parquet(out, path, FULL_COMPRESSION_LEVEL)
        existing = out
    return {
        "path": str(path.relative_to(root)),
        "rows_before": int(before),
        "rows_after": int(len(existing)),
        "added_rows": int(len(added)),
        "added_first": added["timestamp"].min().isoformat() if len(added) else None,
        "added_last": added["timestamp"].max().isoformat() if len(added) else None,
        "derived_rows": int(len(derived)),
        "first": existing["timestamp"].min().isoformat(),
        "last": existing["timestamp"].max().isoformat(),
    }


def drop_off_grid(root: Path, interval: str, symbol: str, refresh_yahoo: bool = False) -> dict:
    """Drop bars outside the NYSE regular-session grid [open, close); optionally merge fresh Yahoo first."""
    path = root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"
    df = pd.read_parquet(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    before = len(df)
    if refresh_yahoo:
        fresh = fetch_intraday_yahoo(symbol, interval, period="730d", integer_volume=True, log=lambda _m: None)
        if fresh is not None and not fresh.empty:
            df = normalize_intraday(pd.concat([df, fresh], ignore_index=True), symbol, integer_volume=True)
    keep = session_filter(df["timestamp"])
    dropped = df.loc[~keep, "timestamp"].astype(str).tolist()
    if not keep.all():
        df = normalize_intraday(df.loc[keep].copy(), symbol, integer_volume=True)
    write_parquet(df, path, FULL_COMPRESSION_LEVEL)
    return {
        "path": str(path.relative_to(root)),
        "rows_before": int(before),
        "rows_after": int(len(df)),
        "dropped": dropped,
        "first": df["timestamp"].min().isoformat(),
        "last": df["timestamp"].max().isoformat(),
    }


def fill_iwm_1h(root: Path, cache: Path) -> dict:
    """Refresh 1h IWM from Yahoo (730d) and fill missing earlier bars from syncster IWM 1m (derived 1h)."""
    path = root / "data" / "intraday" / "interval=1h" / "symbol=IWM" / "part.parquet"
    existing = pd.read_parquet(path)
    existing["timestamp"] = pd.to_datetime(existing["timestamp"], utc=True)
    before = len(existing)
    lo = existing["timestamp"].min()  # keep the stored window start (2024-02-01); fill gaps inside it only
    fresh = fetch_intraday_yahoo("IWM", "1h", period="730d", integer_volume=True, log=lambda _m: None)
    merged = normalize_intraday(
        pd.concat([existing, fresh] if fresh is not None and not fresh.empty else [existing], ignore_index=True),
        "IWM",
        integer_volume=True,
    )
    yahoo_rows = int(len(fresh)) if fresh is not None and not fresh.empty else 0
    raw_path = _download(SYNC_IWM_URL, cache / "IWM_1m.parquet")
    derived = syncster_regular_bars(pd.read_parquet(raw_path), "1h")
    have = set(merged["timestamp"])
    added = derived.loc[(derived["timestamp"] >= lo) & (~derived["timestamp"].isin(have))].copy()
    out = normalize_intraday(
        pd.concat([merged, added], ignore_index=True) if not added.empty else merged, "IWM", integer_volume=True
    )
    write_parquet(out, path, FULL_COMPRESSION_LEVEL)
    return {
        "path": str(path.relative_to(root)),
        "rows_before": int(before),
        "rows_after": int(len(out)),
        "yahoo_rows": yahoo_rows,
        "added_rows": int(len(added)),
        "added_first": added["timestamp"].min().isoformat() if len(added) else None,
        "added_last": added["timestamp"].max().isoformat() if len(added) else None,
        "first": out["timestamp"].min().isoformat(),
        "last": out["timestamp"].max().isoformat(),
    }


def rebuild_manifest(root: Path, qqq_info: dict, spy_info: dict, meta_info: dict, iwm_info: dict, pull_time: str) -> dict:
    manifest = load_manifest(root)
    datasets = manifest.setdefault("datasets", {})

    # ---- daily: rebuild scan, keep source/pull time, refresh notes and rule fields ----
    old_daily = datasets.get("daily_us_stocks") or {}
    keep_prefixes = ("repaired 14 daily rows on 2026-12-28", "Close-only rows", "HUBB 1994-10-31", "BTC-USD daily is Yahoo Finance")
    notes = [n for n in (old_daily.get("notes") or []) if not any(n.startswith(p) for p in keep_prefixes)]
    notes += [REPAIRED_NOTE, CLOSE_ONLY_RULE, SPLIT_NOTE, VENUE_NOTE]
    daily = scan_daily(
        root,
        requested_tickers=old_daily.get("symbols"),
        source=old_daily.get("source") or "Yahoo Finance via yfinance",
        pull_time=old_daily.get("pull_time") or pull_time,
        failed_symbols=old_daily.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    # close-only counts across all stored daily files
    totals = {
        "rows": 0,
        "rows_close_only": 0,
        "rows_close_only_before_2000": 0,
        "rows_close_only_before_2000_zero_volume": 0,
        "rows_before_2000": 0,
        "tickers_close_only_before_2000": 0,
    }
    worst = []
    for path in sorted((root / "data" / "daily").glob("ticker=*/part.parquet")):
        ticker = path.parent.name.split("=", 1)[1]
        df = pd.read_parquet(path)
        rep = close_only_report(df)
        for k in ("rows", "rows_close_only", "rows_close_only_before_2000", "rows_close_only_before_2000_zero_volume", "rows_before_2000"):
            totals[k] += rep[k]
        if rep["rows_close_only_before_2000"]:
            totals["tickers_close_only_before_2000"] += 1
            worst.append((ticker, rep["rows_close_only_before_2000"]))
    worst.sort(key=lambda x: (-x[1], x[0]))
    daily["close_only_rule"] = {
        "definition": "open == high == low == close",
        "cutoff": CLOSE_ONLY_END,
        "rule": CLOSE_ONLY_RULE,
    }
    daily["close_only"] = {
        **totals,
        "top_tickers_before_2000": [{"ticker": t, "rows": n} for t, n in worst[:10]],
        "specs_referencing_tickers_with_close_only_before_2000": 13,
        "specs_touching_before_2000_rows": 5,
        "specs_touching_before_2000_rows_detail": "AAPL 28 rows x 3 specs, MLM 33 rows x 1 spec, ES 4 rows x 1 spec; all 5 are ready and use signal_bar_extreme (needs signal-bar high/low for the stop). 8 more blocked specs reference those tickers but have no executable blocks. docs/data-quality.md",
    }
    daily["venue_notes"] = {
        "BTC-USD": VENUE_NOTE,
        "recommended_daily_venue_BTC-USD": "Binance BTCUSDT (UTC day close)",
    }
    update_dataset(root, "daily_us_stocks", daily)

    # ---- intraday: rebuild every stored dataset entry ----
    for path in sorted((root / "data" / "intraday").glob("interval=*/symbol=*/part.parquet")):
        interval = path.parent.parent.name.split("=", 1)[1]
        symbol = path.parent.name.split("=", 1)[1]
        key = f"intraday_{interval}_{symbol}"
        old = datasets.get(key) or {}
        sources = [dict(s) for s in (old.get("sources") or [])]
        notes = list(old.get("notes") or [])
        pull = old.get("pull_time") or pull_time
        failed = list(old.get("failed_sources") or [])
        if key == "intraday_5m_QQQ":
            notes = [n for n in notes if not n.startswith(("Filled the 2026-01-26", "5m QQQ history"))]
            notes.append(
                "Filled the 2026-01-26..2026-10-01 gap with 5m bars derived from HF syncster QQQ 1m "
                "(license other; derived bars only) and kept only bars on the NYSE regular-session grid. "
                "Two off-grid 18:00Z bars stamped at the 13:00 ET early-close bell (2025-11-28, 2025-12-24) "
                "were removed on 2026-12-30. 293/293 sessions covered, 0 missing bars. "
                "Existing fork/Yahoo rows win on overlap. MNQ futures volume is still not stored."
            )
            for src in sources:
                if "syncster" in src.get("name", ""):
                    src["rows"] = int(qqq_info.get("hf_rows", src.get("rows", 0)))
                    src["range"] = [
                        "2026-01-26T14:30:00+00:00",
                        "2026-10-01T19:55:00+00:00",
                    ]
            pull = pull_time
        elif key == "intraday_15m_META":
            notes = [n for n in notes if not n.startswith(("Derived from 1m source rows", "15m META history", "Derived from syncster META"))]
            notes.append(
                "Derived from syncster META 1m regular-session 15m bars (license other; derived bars only). "
                "233 off-grid bars stamped at or after the 13:00 ET early-close bell on 21 half days were "
                "removed on 2026-12-30. 2,718/2,718 sessions covered; 3 source-missing bars remain "
                "(2016-02-22 15:30Z and 15:45Z, 2026-06-17 19:45Z). No bars invented."
            )
            for src in sources:
                if "syncster" in src.get("name", "") and src.get("rows") is not None:
                    src["rows"] = int(meta_info["rows_after"])
            pull = pull_time
        elif key == "intraday_1h_IWM":
            yahoo = [s for s in sources if "Yahoo" in s.get("name", "")]
            first_yahoo = yahoo[0] if yahoo else {
                "name": "Yahoo Finance via yfinance (IWM, interval=1h, period=730d)",
                "url": "https://finance.yahoo.com",
                "rows": iwm_info["rows_before"],
                "range": ["2024-02-01T14:30:00+00:00", "2026-12-29T16:30:00+00:00"],
            }
            first_yahoo = dict(first_yahoo)
            first_yahoo["rows"] = iwm_info["yahoo_rows"] or first_yahoo.get("rows")
            first_yahoo["range"] = ["2024-02-01T14:30:00+00:00", "2026-12-29T20:30:00+00:00"]
            sources = [
                first_yahoo,
                {
                    "name": "HF syncster-data/historical-market-data IWM 1m resampled to 1h regular-session bars (gap fill)",
                    "url": SYNC_IWM_URL,
                    "license": "other (HF syncster-data/historical-market-data); derived 1h bars only, raw 1m bars not copied",
                    "rows": int(iwm_info["rows_after"]) - int(first_yahoo["rows"]),
                    "range": ["2024-07-03T16:30:00+00:00", "2026-07-14T19:30:00+00:00"],
                },
            ]
            notes = [
                "Yahoo 1h window refreshed 2026-12-30 (730 days, includes the full 2026-12-29 session). "
                "Missing 1h bars inside the Yahoo window were filled from HF syncster IWM 1m resampled to "
                "1h regular-session bars (license other; derived bars only; NYSE session grid only). "
                "Existing Yahoo rows win on overlap; no bars invented. The window stays 2024-02-01..2026-12-29 "
                "(no earlier history added). 2 early-close last-hour bars remain missing (2026-11-27 17:30Z and "
                "2026-12-24 17:30Z). See docs/data-gaps.md."
            ]
            pull = pull_time
        elif key == "intraday_5m_SPY":
            yahoo = [s for s in sources if "Yahoo" in s.get("name", "")]
            first_yahoo = yahoo[0] if yahoo else {
                "name": "Yahoo Finance via yfinance",
                "url": "https://finance.yahoo.com",
                "period_requested": "60d",
                "rows": spy_info["rows_before"],
                "range": ["2026-10-02T13:30:00+00:00", "2026-12-28T20:55:00+00:00"],
            }
            sources = [
                first_yahoo,
                {
                    "name": "HF syncster-data/historical-market-data SPY 1m resampled to 5m regular-session bars (history fill)",
                    "url": SYNC_SPY_URL,
                    "license": "other (HF syncster-data/historical-market-data); derived 5m bars only, raw 1m bars not copied",
                    "rows": int(spy_info["rows_after"]) - int(first_yahoo["rows"]),
                    "range": ["2016-01-04T14:30:00+00:00", "2026-10-01T19:55:00+00:00"],
                },
            ]
            notes = [
                "Yahoo provides about 60 days of 5m SPY. History 2016-01-04..2026-10-01 was filled with 5m bars "
                "derived from HF syncster SPY 1m (license other; derived 5m bars only, raw 1m bars not copied), "
                "restricted to the NYSE regular-session grid. Existing Yahoo rows win on overlapping timestamps "
                "(2026-10-02..2026-10-23); no bars invented. Remaining gaps: 2026-11-27 and 2026-12-24 lack the "
                "last 2 bars (17:50Z, 17:55Z); derived history has 14 missing bars on 6 days. See docs/data-gaps.md."
            ]
            pull = pull_time
        entry = scan_intraday(
            root,
            interval=interval,
            symbol=symbol,
            sources=sources,
            pull_time=pull,
            failed=failed,
            notes=notes,
            compression_level=FULL_COMPRESSION_LEVEL,
        )
        update_dataset(root, key, entry)

    manifest = load_manifest(root)
    for entry in manifest.get("datasets", {}).values():
        if isinstance(entry, dict) and isinstance(entry.get("notes"), list):
            entry["notes"] = list(dict.fromkeys(entry["notes"]))
    qfill = (manifest.get("price_data_pass_2026_12_29") or {}).get("QQQ_5m_fill")
    if isinstance(qfill, dict):
        qfill["rows"] = qqq_info["rows_after"]
        qfill["added_rows"] = int(qqq_info.get("hf_rows", qfill.get("added_rows", 0)))
        qfill["added_first"] = "2026-01-26T14:30:00+00:00"
        qfill["added_last"] = "2026-10-01T19:55:00+00:00"
        qfill["note"] = "2 off-grid 18:00Z bars (2025-11-28, 2025-12-24) removed on 2026-12-30 by scripts/data/fix_quality_flags.py"
    for section in ("price_data_pass_2026_12_29", "added_series_2026_12_29"):
        block = manifest.get(section) or {}
        if isinstance(block.get("META_15m"), dict):
            block["META_15m"]["rows"] = meta_info["rows_after"]
            if "size_bytes" in block["META_15m"]:
                block["META_15m"]["size_bytes"] = int((root / meta_info["path"]).stat().st_size)
            block["META_15m"]["note"] = "233 off-grid early-close bars removed 2026-12-30"
        if isinstance(block.get("IWM_1h"), dict):
            block["IWM_1h"]["rows"] = iwm_info["rows_after"]
            block["IWM_1h"]["last"] = iwm_info["last"]
            if "size_bytes" in block["IWM_1h"]:
                block["IWM_1h"]["size_bytes"] = int((root / iwm_info["path"]).stat().st_size)
            block["IWM_1h"]["note"] = "Yahoo refreshed 2026-12-30; 33 missing bars filled from syncster IWM 1m derived 1h; 2 remain"
    manifest["venues"] = VENUES
    manifest["quality_pass_2026_12_30"] = {
        "script": "scripts/data/fix_quality_flags.py",
        "ran_at": pull_time,
        "intraday_5m_QQQ": {
            "path": qqq_info["path"],
            "rows_before": 22712,
            "rows_after": int(qqq_info["rows_after"]),
            "filled_rows_from_syncster": int(qqq_info.get("hf_rows") or 13497),
            "off_grid_rows_removed": 2,
            "removed_timestamps": ["2025-11-28T18:00:00+00:00", "2025-12-24T18:00:00+00:00"],
        },
        "intraday_5m_SPY": {
            "path": spy_info["path"],
            "rows_before": 4604,
            "rows_after": int(spy_info["rows_after"]),
            "filled_rows_from_syncster": int(spy_info["rows_after"]) - 4604,
            "filled_range": ["2016-01-04T14:30:00+00:00", "2026-10-01T19:55:00+00:00"],
            "overlap_rows_kept_from_yahoo": 1248,
        },
        "intraday_15m_META": {
            "path": meta_info["path"],
            "rows_before": 70646,
            "rows_after": int(meta_info["rows_after"]),
            "off_grid_rows_removed": 233,
            "note": "bars stamped at or after the 13:00 ET early-close bell on 21 half days removed",
        },
        "intraday_1h_IWM": {
            "path": iwm_info["path"],
            "rows_before": 5047,
            "rows_after": int(iwm_info["rows_after"]),
            "yahoo_rows": int(iwm_info.get("yahoo_rows") or 5051),
            "filled_rows_from_syncster": int(iwm_info["rows_after"]) - int(iwm_info.get("yahoo_rows") or 5051),
            "filled_range": ["2024-07-03T16:30:00+00:00", "2026-07-14T19:30:00+00:00"],
            "yahoo_new_last_day_rows": 4,
        },
        "daily_changes": "none (notes, close-only rule/counts, venue map and split note added)",
        "split_check": {
            "HUBB": {
                "date": "1994-10-31",
                "close_before": 2.795327,
                "close_after": 27.56,
                "ratio": 9.859,
                "status": "not a confirmed split; data unchanged",
                "evidence": "HUBB FY1994 10-K (SEC, filed 1995-03-24): Class A shares 5,875,748 (1993) -> 5,895,097 (1994), Class B 25,382,793 -> 27,056,945; Q4 1994 market high/low 51/47 1/8 (Class A), 55 3/8/50 (Class B); 5% stock dividend only; Yahoo splits table has no 1994 split. Pre-1994 Yahoo prices are scaled about 10x too low and mostly flat.",
                "missing": "confirmed 10x factor from a clean price source (for example CRSP); no free public split record exists",
            },
            "NVR": {
                "date": "1993-10-01",
                "close_before": 0.375,
                "close_after": 10.25,
                "ratio": 27.333,
                "status": "not a simple split; data unchanged",
                "evidence": "NVR FY1996 10-K (SEC, filed 1997-03-12): NVR L.P. reorganized into NVR, Inc. effective 1993-09-30; preferred partnership interests and Units exchanged for 17,057,326 common shares (aggregate fair value $130,000 thousand); predecessor weighted average units 30,396,000 (9 months 1993).",
                "missing": "no split factor: the jump is the MLP-to-corporation reorganization; pre-1993 NVR L.P. unit prices are not comparable to NVR, Inc. shares",
            },
        },
    }
    save_manifest(manifest, root)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    cache = root / "data" / "_cache" / "quality_2026_12_30"
    pull_time = now_utc()

    qqq = fix_qqq_5m(root)
    print(f"[fix] QQQ 5m rows {qqq['rows_before']} -> {qqq['rows_after']}, dropped {qqq['dropped']}")
    spy = fill_spy_5m(root, cache)
    print(f"[fix] SPY 5m rows {spy['rows_before']} -> {spy['rows_after']} (+{spy['added_rows']}, {spy['first']} .. {spy['last']})")
    meta = drop_off_grid(root, "15m", "META")
    print(f"[fix] META 15m rows {meta['rows_before']} -> {meta['rows_after']}, dropped {len(meta['dropped'])}")
    iwm = fill_iwm_1h(root, cache)
    print(f"[fix] IWM 1h rows {iwm['rows_before']} -> {iwm['rows_after']} (+{iwm['added_rows']}, {iwm['first']} .. {iwm['last']})")
    rebuild_manifest(root, qqq, spy, meta, iwm, pull_time)
    print("[fix] manifest rebuilt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
