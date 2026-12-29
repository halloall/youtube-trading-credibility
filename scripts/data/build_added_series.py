#!/usr/bin/env python3
"""Build the added data series for blocked specs.

- VIX daily: public Hugging Face dataset `thillsss/SPX-MES-VIX-data`
  (`VIX_daily.txt`; derived OHLC bars only, no raw copy).
- VIXY daily and VIX3M daily: Yahoo Finance via yfinance (no Hugging Face
  dataset with these series was found).
- IWM 1h and YM 5m: Yahoo Finance via yfinance (no Hugging Face dataset with
  these series was found; free public fallback, same source as existing repo).

All outputs use the repo schemas, Parquet zstd 17, and refresh
`data/manifest.json`.
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.manifest import load_manifest, now_utc, save_manifest, update_dataset  # noqa: E402
from marketdb.sources.yahoo import fetch_daily_yahoo, fetch_intraday_yahoo  # noqa: E402
from marketdb.storage import (  # noqa: E402
    FULL_COMPRESSION_LEVEL,
    normalize_daily,
    normalize_intraday,
    write_parquet,
)
from marketdb.summarize import scan_daily, scan_intraday  # noqa: E402

VIX_HF_URL = "https://huggingface.co/datasets/thillsss/SPX-MES-VIX-data/resolve/main/VIX_daily.txt"


def _fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "youtube-trading-credibility-data/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - fixed public URL
        return resp.read().decode("utf-8")


def _vix_from_hf() -> pd.DataFrame:
    text = _fetch_text(VIX_HF_URL)
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for row in reader:
        rows.append(
            {
                "date": row["datetime"].split(" ")[0],
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
                "adj_close": float(row["close"]),
                "volume": 0,
            }
        )
    raw = pd.DataFrame(rows)
    return normalize_daily(raw, "VIX")


def _daily_from_yahoo(symbols: list[str], *, mapping: dict[str, str]) -> dict[str, pd.DataFrame]:
    fetch_symbols = [mapping.get(sym, sym) for sym in symbols]
    frames, failed, notes = fetch_daily_yahoo(fetch_symbols, period="max", log=lambda _m: None)
    out: dict[str, pd.DataFrame] = {}
    for sym in symbols:
        fetched = mapping.get(sym, sym)
        raw = frames.get(fetched)
        if raw is None:
            raise RuntimeError(f"daily download failed for {sym} ({fetched}); failed={failed}; notes={notes}")
        out[sym] = normalize_daily(raw.copy(), sym)
    return out


def _write_daily(repo_root: Path, ticker: str, df: pd.DataFrame) -> dict:
    path = repo_root / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
    write_parquet(df, path, FULL_COMPRESSION_LEVEL)
    return {
        "path": str(path.relative_to(repo_root)),
        "rows": int(len(df)),
        "first": df["date"].min().date().isoformat(),
        "last": df["date"].max().date().isoformat(),
    }


def _write_intraday(
    repo_root: Path,
    interval: str,
    symbol: str,
    df: pd.DataFrame,
    source: str,
) -> dict:
    path = repo_root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"
    write_parquet(df, path, FULL_COMPRESSION_LEVEL)
    return {
        "path": str(path.relative_to(repo_root)),
        "rows": int(len(df)),
        "first": pd.Timestamp(df["timestamp"].min()).isoformat(),
        "last": pd.Timestamp(df["timestamp"].max()).isoformat(),
        "source": source,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    pull_time = now_utc()

    built: dict[str, dict] = {}

    # Daily: VIX from Hugging Face, VIXY and VIX3M from free Yahoo fallback.
    vix = _vix_from_hf()
    built["VIX"] = _write_daily(root, "VIX", vix)
    daily = _daily_from_yahoo(["VIXY", "VIX3M"], mapping={"VIX3M": "^VIX3M"})
    for ticker, frame in daily.items():
        built[ticker] = _write_daily(root, ticker, frame)

    # Intraday: IWM 1h (730d) and YM 5m (60d) from free Yahoo fallback.
    iwm = fetch_intraday_yahoo("IWM", "1h", period="730d", integer_volume=True, log=lambda _m: None)
    if iwm is None or iwm.empty:
        raise RuntimeError("IWM 1h download returned no rows")
    iwm = normalize_intraday(iwm, "IWM", integer_volume=True)
    built["IWM_1h"] = _write_intraday(root, "1h", "IWM", iwm, "Yahoo Finance via yfinance interval=1h period=730d")

    ym = fetch_intraday_yahoo("YM=F", "5m", period="60d", integer_volume=True, log=lambda _m: None)
    if ym is None or ym.empty:
        raise RuntimeError("YM 5m download returned no rows")
    ym = normalize_intraday(ym, "YM", integer_volume=True)
    built["YM_5m"] = _write_intraday(root, "5m", "YM", ym, "Yahoo Finance via yfinance YM=F interval=5m period=60d")

    # Refresh the daily manifest entry while preserving the existing source text.
    manifest = load_manifest(root)
    existing_daily = (manifest.get("datasets") or {}).get("daily_us_stocks") or {}
    notes = list(existing_daily.get("notes") or [])
    notes.append(
        "Added 2026-12-29: VIX daily OHLC from Hugging Face thillsss/SPX-MES-VIX-data "
        "(VIX_daily.txt, derived OHLC bars only); VIXY and VIX3M daily from Yahoo Finance "
        "via yfinance (no matching Hugging Face series found)."
    )
    daily_entry = scan_daily(
        root,
        source=(
            existing_daily.get("source")
            or "Yahoo Finance via yfinance (daily; VIX from Hugging Face thillsss/SPX-MES-VIX-data)"
        ),
        pull_time=existing_daily.get("pull_time") or pull_time,
        failed_symbols=existing_daily.get("failed_symbols") or [],
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    daily_entry["source"] = (
        "Yahoo Finance via yfinance for stored daily equities/ETFs; VIX index daily OHLC from "
        "Hugging Face thillsss/SPX-MES-VIX-data (VIX_daily.txt; derived OHLC bars only)."
    )
    update_dataset(root, "daily_us_stocks", daily_entry)

    # Intraday entries.
    for interval, symbol, df, source_url, period in (
        ("1h", "IWM", iwm, "https://query1.finance.yahoo.com/", "730d"),
        ("5m", "YM", ym, "https://query1.finance.yahoo.com/", "60d"),
    ):
        sources = [
            {
                "name": f"Yahoo Finance via yfinance ({symbol}, interval={interval}, period={period})",
                "url": source_url,
                "symbol": "YM=F" if symbol == "YM" else symbol,
                "interval": interval,
                "rows": int(len(df)),
                "range": [
                    pd.Timestamp(df["timestamp"].min()).isoformat(),
                    pd.Timestamp(df["timestamp"].max()).isoformat(),
                ],
            }
        ]
        entry = scan_intraday(
            root,
            interval=interval,
            symbol=symbol,
            sources=sources,
            pull_time=pull_time,
            failed=[],
            notes=[
                "No public Hugging Face dataset with this exact series was found; used the same free "
                "Yahoo Finance source as the existing intraday datasets."
            ],
            compression_level=FULL_COMPRESSION_LEVEL,
        )
        update_dataset(root, f"intraday_{interval}_{symbol}", entry)

    manifest = load_manifest(root)
    manifest.setdefault("added_series_2026_12_29", built)
    save_manifest(manifest, root)

    for key, info in built.items():
        print(f"[added] {key}: {info}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
