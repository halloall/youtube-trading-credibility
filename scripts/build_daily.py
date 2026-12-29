#!/usr/bin/env python3
"""Build daily OHLCV for S&P 500 + Nasdaq 100 constituents plus SPY, QQQ, BTC-USD, GLD, USO."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.manifest import load_manifest, now_utc, save_manifest, update_dataset  # noqa: E402
from marketdb.storage import FULL_COMPRESSION_LEVEL, write_parquet  # noqa: E402
from marketdb.sources.yahoo import fetch_daily_yahoo  # noqa: E402
from marketdb.summarize import constituents_entry, scan_daily  # noqa: E402
from marketdb.universe import load_or_fetch_universe  # noqa: E402

DAILY_SOURCE = "Yahoo Finance via yfinance (yf.download, interval=1d, auto_adjust=False; Yahoo Adj Close)"
# Yahoo has no plain DXY quote. DX-Y.NYB is the ICE US Dollar Index series;
# it is stored under ticker=DXY so claims that name the dollar index can map.
FETCH_SYMBOL_MAP = {"DXY": "DX-Y.NYB", "EURUSD": "EURUSD=X"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--tickers", help="comma-separated subset (default: full universe)")
    parser.add_argument("--refresh-universe", action="store_true")
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()

    universe = load_or_fetch_universe(repo_root, refresh=args.refresh_universe)
    tickers = [t.strip() for t in args.tickers.split(",")] if args.tickers else universe["all_tickers"]
    pull_time = now_utc()
    print(f"[daily] fetching {len(tickers)} tickers, full history")

    fetch_tickers = [FETCH_SYMBOL_MAP.get(t, t) for t in tickers]
    fetched_frames, failed_fetched, notes = fetch_daily_yahoo(fetch_tickers, period="max")
    frames: dict[str, object] = {}
    failed: list[str] = []
    for ticker in tickers:
        fetched = FETCH_SYMBOL_MAP.get(ticker, ticker)
        df = fetched_frames.get(fetched)
        if df is None:
            failed.append(ticker)
            continue
        if fetched != ticker:
            df = df.copy()
            df["ticker"] = ticker
            df.attrs.update(fetched_frames[fetched].attrs)
        frames[ticker] = df
    _ = failed_fetched

    out_root = repo_root / "data" / "daily"
    repaired = 0
    for ticker, df in frames.items():
        repaired += int(df.attrs.get("repaired_ohlc_rows", 0))
        write_parquet(df, out_root / f"ticker={ticker}" / "part.parquet", FULL_COMPRESSION_LEVEL)
    if repaired:
        notes.append(
            f"repaired {repaired} daily rows where Yahoo open/close fell outside high/low: "
            "high/low widened to contain open/close; open/close unchanged"
        )
    print(f"[daily] wrote {len(frames)} tickers, failed={len(failed)}, ohlc_repaired={repaired}")

    entry = scan_daily(
        repo_root,
        requested_tickers=tickers,
        source=DAILY_SOURCE,
        pull_time=pull_time,
        failed_symbols=failed,
        notes=notes,
    )
    update_dataset(repo_root, "daily_us_stocks", entry)
    manifest = load_manifest(repo_root)
    manifest["constituents"] = constituents_entry(universe)
    save_manifest(manifest, repo_root)

    print(
        f"[daily] rows={entry['rows']} symbols={entry['symbol_count']} "
        f"range={entry['date_range']} failed={len(failed)} partial={entry['partial']}"
    )
    if failed:
        print(f"[daily] failed tickers: {', '.join(failed)}")
    return 0 if frames else 2


if __name__ == "__main__":
    raise SystemExit(main())
