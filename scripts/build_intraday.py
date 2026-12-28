#!/usr/bin/env python3
"""Build intraday datasets: 5m SPY/QQQ/BTC-USD and 1m SPY/QQQ/BTC-USD.

Never mixes intervals. Timestamps are UTC and timezone-aware.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.manifest import now_utc, update_dataset  # noqa: E402
from marketdb.sources.binance import fetch_binance_klines  # noqa: E402
from marketdb.sources.fork import ensure_fork_checkout, read_fork_symbol  # noqa: E402
from marketdb.sources.yahoo import fetch_intraday_yahoo  # noqa: E402
from marketdb.storage import FULL_COMPRESSION_LEVEL, merge_frames, read_parquet, write_parquet  # noqa: E402
from marketdb.summarize import scan_intraday  # noqa: E402

YAHOO_INTERVALS = {"5m": "60d", "1m": "7d"}
EQUITY_SYMBOLS = {"5m": ["SPY", "QQQ"], "1m": ["SPY", "QQQ"]}
FORK_SYMBOLS = {"5m": ["QQQ"], "1m": ["QQQ", "BTC-USD"]}


def dataset_key(interval: str, symbol: str) -> str:
    return f"intraday_{interval}_{symbol}"


def intraday_path(repo_root: Path, interval: str, symbol: str) -> Path:
    return repo_root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def write_intraday(repo_root: Path, interval: str, symbol: str, df: pd.DataFrame, sources, pull_time, failed, notes):
    path = intraday_path(repo_root, interval, symbol)
    write_parquet(df, path, FULL_COMPRESSION_LEVEL)
    entry = scan_intraday(
        repo_root,
        interval=interval,
        symbol=symbol,
        sources=sources,
        pull_time=pull_time,
        failed=failed,
        notes=notes,
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    update_dataset(repo_root, dataset_key(interval, symbol), entry)
    print(
        f"[intraday {interval} {symbol}] rows={entry['rows']} range={entry['date_range']} "
        f"partial={entry['partial']}"
    )
    return entry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--fork-dir", type=Path, default=None, help="path to halloall/download/history")
    parser.add_argument("--skip-binance", action="store_true")
    parser.add_argument("--skip-yahoo", action="store_true")
    parser.add_argument("--only", choices=["5m", "1m"], help="build only one interval")
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()
    pull_time = now_utc()

    fork_dir = None
    try:
        fork_dir = ensure_fork_checkout(repo_root, args.fork_dir)
        print(f"[intraday] fork history dir: {fork_dir}")
    except Exception as exc:  # noqa: BLE001
        print(f"[intraday] no fork checkout available: {exc!r}")

    intervals = [args.only] if args.only else ["5m", "1m"]
    status = 0

    for interval in intervals:
        # ---- equities from Yahoo + fork ----
        for symbol in EQUITY_SYMBOLS[interval]:
            parts: list[pd.DataFrame] = []
            sources: list[dict] = []
            failed: list[str] = []
            notes: list[str] = []
            if symbol in FORK_SYMBOLS[interval] and fork_dir is not None:
                try:
                    fork_df = read_fork_symbol(fork_dir, interval, symbol, integer_volume=True)
                    if fork_df is not None and not fork_df.empty:
                        parts.append(fork_df)
                        sources.append(
                            {
                                "name": "halloall/download fork Yahoo snapshot",
                                "url": "https://github.com/halloall/download",
                                "path": f"history/{interval}/{symbol}.parquet",
                                "rows": int(len(fork_df)),
                                "range": [
                                    fork_df["timestamp"].min().isoformat(),
                                    fork_df["timestamp"].max().isoformat(),
                                ],
                            }
                        )
                except Exception as exc:  # noqa: BLE001
                    failed.append(f"fork:{symbol}")
                    notes.append(f"fork {interval} {symbol} failed: {exc!r}")
            if not args.skip_yahoo:
                try:
                    yf_df = fetch_intraday_yahoo(
                        symbol, interval, period=YAHOO_INTERVALS[interval], integer_volume=True
                    )
                    if yf_df is not None and not yf_df.empty:
                        if parts:
                            # Fresh Yahoo snapshot wins overlapping timestamps.
                            parts.append(yf_df)
                        else:
                            parts.append(yf_df)
                        sources.append(
                            {
                                "name": "Yahoo Finance via yfinance",
                                "url": "https://finance.yahoo.com",
                                "period_requested": YAHOO_INTERVALS[interval],
                                "rows": int(len(yf_df)),
                                "range": [
                                    yf_df["timestamp"].min().isoformat(),
                                    yf_df["timestamp"].max().isoformat(),
                                ],
                            }
                        )
                    else:
                        notes.append(f"yahoo {interval} {symbol}: no rows returned")
                except Exception as exc:  # noqa: BLE001
                    failed.append(f"yahoo:{symbol}")
                    notes.append(f"yahoo {interval} {symbol} failed: {exc!r}")
                    print(f"[intraday {interval} {symbol}] yahoo failed: {exc!r}")
            if not parts:
                failed.append("no_data")
                print(f"[intraday {interval} {symbol}] no data collected")
                status = 2
                continue
            merged = merge_frames(parts, "timestamp")
            write_intraday(repo_root, interval, symbol, merged, sources, pull_time, failed, notes)

        # ---- BTC-USD ----
        if interval == "5m" and not args.skip_binance:
            parts, sources, failed, notes = [], [], [], []
            # Full build: always pull from the first kline. refresh.py does incremental pulls.
            try:
                new = fetch_binance_klines("BTCUSDT", "5m", start_ms=None)
                if new is not None and not new.empty:
                    parts.append(new)
                    sources.append(
                        {
                            "name": "Binance public REST API klines (BTCUSDT)",
                            "url": "https://data-api.binance.vision/api/v3/klines",
                            "symbol": "BTCUSDT",
                            "interval": "5m",
                            "rows_this_pull": int(len(new)),
                            "range_this_pull": [new["timestamp"].min().isoformat(), new["timestamp"].max().isoformat()],
                        }
                    )
                else:
                    notes.append("binance returned no new rows")
            except Exception as exc:  # noqa: BLE001
                failed.append("binance:BTCUSDT")
                notes.append(f"binance 5m failed: {exc!r}")
                print(f"[intraday 5m BTC-USD] binance failed: {exc!r}")
            if parts:
                merged = merge_frames(parts, "timestamp")
                write_intraday(repo_root, "5m", "BTC-USD", merged, sources, pull_time, failed, notes)
            else:
                status = 2
        elif interval == "5m" and args.skip_binance:
            print("[intraday 5m BTC-USD] skipped binance")
        else:
            # 1m BTC-USD: fork snapshot + fresh Yahoo 1m.
            symbol = "BTC-USD"
            parts, sources, failed, notes = [], [], [], []
            if fork_dir is not None:
                try:
                    fork_df = read_fork_symbol(fork_dir, interval, symbol, integer_volume=False)
                    if fork_df is not None and not fork_df.empty:
                        parts.append(fork_df)
                        sources.append(
                            {
                                "name": "halloall/download fork Yahoo snapshot",
                                "url": "https://github.com/halloall/download",
                                "path": f"history/{interval}/{symbol}.parquet",
                                "rows": int(len(fork_df)),
                                "range": [
                                    fork_df["timestamp"].min().isoformat(),
                                    fork_df["timestamp"].max().isoformat(),
                                ],
                            }
                        )
                except Exception as exc:  # noqa: BLE001
                    failed.append(f"fork:{symbol}")
                    notes.append(f"fork {interval} {symbol} failed: {exc!r}")
            if not args.skip_yahoo:
                try:
                    yf_df = fetch_intraday_yahoo(
                        symbol, interval, period=YAHOO_INTERVALS[interval], integer_volume=False
                    )
                    if yf_df is not None and not yf_df.empty:
                        parts.append(yf_df)
                        sources.append(
                            {
                                "name": "Yahoo Finance via yfinance",
                                "url": "https://finance.yahoo.com",
                                "period_requested": YAHOO_INTERVALS[interval],
                                "rows": int(len(yf_df)),
                                "range": [
                                    yf_df["timestamp"].min().isoformat(),
                                    yf_df["timestamp"].max().isoformat(),
                                ],
                            }
                        )
                    else:
                        notes.append(f"yahoo {interval} {symbol}: no rows returned")
                except Exception as exc:  # noqa: BLE001
                    failed.append(f"yahoo:{symbol}")
                    notes.append(f"yahoo {interval} {symbol} failed: {exc!r}")
                    print(f"[intraday {interval} {symbol}] yahoo failed: {exc!r}")
            if parts:
                merged = merge_frames(parts, "timestamp")
                write_intraday(repo_root, interval, symbol, merged, sources, pull_time, failed, notes)
            else:
                status = 2

    return status


if __name__ == "__main__":
    raise SystemExit(main())
