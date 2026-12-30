#!/usr/bin/env python3
"""Add new bars idempotently to the local datasets and update the manifest.

- Daily: fetch from a small overlap before each ticker's last stored date, merge (new wins);
  new universe members are fetched with full history. Daily BTC-USD is refreshed from Binance
  BTCUSDT 1d klines from 2017-08-17 (Yahoo rows before 2017-08-17 stay).
- Intraday 5m: Binance BTC-USD from last bar + 1ms; Yahoo 60d for SPY/QQQ (+ fork if present).
- Intraday 1m: Binance BTC-USD from last bar + 1ms; Yahoo 7d for SPY/QQQ (+ fork if present).
Run twice: the second run must not change row counts or date ranges.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.manifest import load_manifest, now_utc, save_manifest, update_dataset  # noqa: E402
from marketdb.sources.binance import fetch_binance_klines  # noqa: E402
from marketdb.sources.fork import ensure_fork_checkout, read_fork_symbol  # noqa: E402
from marketdb.sources.yahoo import fetch_daily_yahoo, fetch_intraday_yahoo  # noqa: E402
from marketdb.storage import FULL_COMPRESSION_LEVEL, merge_frames, read_parquet, write_parquet  # noqa: E402
from marketdb.summarize import constituents_entry, scan_daily, scan_intraday  # noqa: E402
from marketdb.universe import load_or_fetch_universe  # noqa: E402

DAILY_SOURCE = (
    "Yahoo Finance via yfinance (yf.download, interval=1d, auto_adjust=False; Yahoo Adj Close) "
    "for daily equities/ETFs and XRP-USD; VIX index daily OHLC from Hugging Face "
    "thillsss/SPX-MES-VIX-data (VIX_daily.txt; derived OHLC bars only); BTC-USD daily: Yahoo "
    "Finance for history before 2017-08-17 and Binance BTCUSDT 1d klines "
    "(data-api.binance.vision, UTC 00:00-23:59) from 2017-08-17."
)
BTC_DAILY_CUTOFF = "2017-08-17"
BTC_DAILY_CUTOFF_TS = pd.Timestamp(f"{BTC_DAILY_CUTOFF}T00:00:00Z")
YAHOO_PERIODS = {"5m": "60d", "1m": "7d"}
EQUITY_INTRADAY = {"5m": ["SPY", "QQQ"], "1m": ["SPY", "QQQ"]}
FORK_INTRADAY = {"5m": ["QQQ"], "1m": ["QQQ"]}


def dataset_key(interval: str, symbol: str) -> str:
    return f"intraday_{interval}_{symbol}"


def intraday_path(repo_root: Path, interval: str, symbol: str) -> Path:
    return repo_root / "data" / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"


def append_source(previous_entry: dict | None, new_source: dict) -> list[dict]:
    sources = list((previous_entry or {}).get("sources", []))
    sources.append(new_source)
    return sources[-8:]


def refresh_daily(repo_root: Path, universe: dict, log=print, skip_binance: bool = False) -> None:
    out_root = repo_root / "data" / "daily"
    existing = sorted(p.parent.name.split("=", 1)[1] for p in out_root.glob("ticker=*/part.parquet"))
    requested = universe["all_tickers"]
    new_tickers = [t for t in requested if t not in existing]
    pull_time = now_utc()
    failed: list[str] = []
    notes: list[str] = []
    previous_entry = (load_manifest(repo_root).get("datasets") or {}).get("daily_us_stocks") or {}

    existing_last: dict[str, pd.Timestamp] = {}
    btc_last: pd.Timestamp | None = None
    for ticker in existing:
        df = read_parquet(out_root / f"ticker={ticker}" / "part.parquet")
        if not df.empty:
            last = pd.to_datetime(df["date"]).max()
            if ticker == "BTC-USD":
                btc_last = last
            else:
                existing_last[ticker] = last

    if existing_last:
        min_last = min(existing_last.values())
        start = (min_last - pd.Timedelta(days=10)).date().isoformat()
        end = (pd.Timestamp.now(tz="UTC") + pd.Timedelta(days=2)).date().isoformat()
        log(f"[refresh daily] incremental from {start} for {len(existing_last)} tickers")
        frames, failed, notes = fetch_daily_yahoo(sorted(existing_last), start=start, end=end, log=log)
        repaired = sum(int(df.attrs.get("repaired_ohlc_rows", 0)) for df in frames.values())
        if repaired:
            notes.append(
                f"repaired {repaired} daily rows where Yahoo open/close fell outside high/low: "
                "high/low widened to contain open/close; open/close unchanged"
            )
        for ticker, new_df in frames.items():
            path = out_root / f"ticker={ticker}" / "part.parquet"
            old = read_parquet(path)
            merged = merge_frames([old, new_df], "date")
            write_parquet(merged, path, FULL_COMPRESSION_LEVEL)
        log(f"[refresh daily] updated {len(frames)} tickers, failed={len(failed)}")

    if btc_last is not None and not skip_binance:
        btc_path = out_root / "ticker=BTC-USD" / "part.parquet"
        old = read_parquet(btc_path)
        start_ts = max(pd.Timestamp(btc_last) - pd.Timedelta(days=10), pd.Timestamp(BTC_DAILY_CUTOFF))
        start_ms = int(pd.Timestamp(start_ts, tz="UTC").timestamp() * 1000)
        try:
            raw = fetch_binance_klines(
                "BTCUSDT", "1d", start_ms=start_ms, symbol_label="BTC-USD", log=lambda _m: None
            )
            if raw is not None and not raw.empty:
                new_btc = pd.DataFrame(
                    {
                        "date": pd.to_datetime(raw["timestamp"], utc=True).dt.tz_localize(None).dt.normalize(),
                        "open": raw["open"].astype("float64"),
                        "high": raw["high"].astype("float64"),
                        "low": raw["low"].astype("float64"),
                        "close": raw["close"].astype("float64"),
                        "adj_close": raw["close"].astype("float64"),
                        "volume": raw["volume"].astype("float64"),
                        "ticker": "BTC-USD",
                    }
                )
                new_btc = new_btc.loc[new_btc["date"] >= pd.Timestamp(BTC_DAILY_CUTOFF)]
                merged = merge_frames([old, new_btc], "date")
                write_parquet(merged, btc_path, FULL_COMPRESSION_LEVEL)
                notes.append(
                    "BTC-USD daily refreshed from Binance BTCUSDT 1d klines (UTC 00:00-23:59); "
                    "Yahoo Finance rows before 2017-08-17 kept"
                )
                log(f"[refresh daily BTC-USD] binance rows={len(new_btc)} merged={len(merged)}")
            else:
                notes.append("binance 1d returned no new BTC-USD rows")
        except Exception as exc:  # noqa: BLE001
            failed.append("binance:BTCUSDT:daily")
            notes.append(f"binance daily BTC refresh failed: {exc!r}")
            log(f"[refresh daily BTC-USD] binance failed: {exc!r}")

    if new_tickers:
        log(f"[refresh daily] fetching full history for {len(new_tickers)} new tickers")
        frames_new, failed_new, notes_new = fetch_daily_yahoo(new_tickers, period="max", log=log)
        for ticker, df in frames_new.items():
            write_parquet(df, out_root / f"ticker={ticker}" / "part.parquet", FULL_COMPRESSION_LEVEL)
        failed += failed_new
        notes += notes_new

    existing_notes = [
        n for n in (previous_entry.get("notes") or []) if "incremental refresh" not in str(n)
    ]
    merged_notes = list(
        dict.fromkeys(existing_notes + (notes or []) + ["incremental refresh; overlapping rows keep the latest pull"])
    )
    entry = scan_daily(
        repo_root,
        requested_tickers=requested,
        source=previous_entry.get("source") or DAILY_SOURCE,
        pull_time=pull_time,
        failed_symbols=failed,
        notes=merged_notes,
    )
    for key in ("close_only_rule", "close_only", "exclusions", "venue_notes"):
        if key in previous_entry:
            entry[key] = previous_entry[key]
    update_dataset(repo_root, "daily_us_stocks", entry)
    manifest = load_manifest(repo_root)
    manifest["constituents"] = constituents_entry(universe)
    save_manifest(manifest, repo_root)
    print(
        f"[refresh daily] rows={entry['rows']} symbols={entry['symbol_count']} "
        f"range={entry['date_range']} failed={len(failed)}"
    )


def _write_intraday(repo_root, interval, symbol, df, sources, pull_time, failed, notes):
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
    print(f"[refresh {interval} {symbol}] rows={entry['rows']} range={entry['date_range']} partial={entry['partial']}")


def refresh_intraday(repo_root: Path, fork_dir: Path | None, log=print, skip_binance: bool = False) -> None:
    manifest = load_manifest(repo_root)
    datasets = manifest.get("datasets", {})
    pull_time = now_utc()

    def previous(interval: str, symbol: str) -> dict | None:
        return datasets.get(dataset_key(interval, symbol))

    # ---- 5m and 1m BTC-USD from Binance (incremental) ----
    for interval in ("5m", "1m"):
        if skip_binance:
            continue
        symbol = "BTC-USD"
        path = intraday_path(repo_root, interval, symbol)
        parts, failed, notes = [], [], []
        sources = list((previous(interval, symbol) or {}).get("sources", []))
        start_ms = None
        if path.exists():
            old = read_parquet(path)
            if not old.empty:
                parts.append(old)
                start_ms = int(pd.Timestamp(old["timestamp"].max()).value // 1_000_000) + 1
        else:
            old = None
        try:
            new = fetch_binance_klines("BTCUSDT", interval, start_ms=start_ms)
            if new is not None and not new.empty:
                parts.append(new)
                sources.append(
                    {
                        "name": "Binance public REST API klines (BTCUSDT)",
                        "url": "https://data-api.binance.vision/api/v3/klines",
                        "symbol": "BTCUSDT",
                        "interval": interval,
                        "rows_this_pull": int(len(new)),
                        "range_this_pull": [new["timestamp"].min().isoformat(), new["timestamp"].max().isoformat()],
                        "pulled_at": pull_time,
                    }
                )
            else:
                notes.append("binance returned no new rows")
        except Exception as exc:  # noqa: BLE001
            failed.append("binance:BTCUSDT")
            notes.append(f"binance refresh failed: {exc!r}")
            log(f"[refresh {interval} BTC-USD] binance failed: {exc!r}")
        if parts:
            merged = merge_frames(parts, "timestamp")
            _write_intraday(repo_root, interval, symbol, merged, sources[-8:], pull_time, failed, notes)
        else:
            log(f"[refresh {interval} BTC-USD] no data available")

    # ---- 5m and 1m equities from Yahoo (+ fork) ----
    for interval in ("5m", "1m"):
        symbols = list(EQUITY_INTRADAY[interval])
        for symbol in symbols:
            integer_volume = symbol != "BTC-USD"
            path = intraday_path(repo_root, interval, symbol)
            parts, failed, notes = [], [], []
            sources = list((previous(interval, symbol) or {}).get("sources", []))
            if path.exists():
                old = read_parquet(path)
                if not old.empty:
                    parts.append(old)
            if symbol in FORK_INTRADAY[interval] and fork_dir is not None:
                try:
                    fork_df = read_fork_symbol(fork_dir, interval, symbol, integer_volume=integer_volume)
                    if fork_df is not None and not fork_df.empty:
                        parts.append(fork_df)
                except Exception as exc:  # noqa: BLE001
                    failed.append(f"fork:{symbol}")
                    notes.append(f"fork refresh failed: {exc!r}")
            try:
                yf_df = fetch_intraday_yahoo(symbol, interval, period=YAHOO_PERIODS[interval], integer_volume=integer_volume)
                if yf_df is not None and not yf_df.empty:
                    parts.append(yf_df)
                    sources.append(
                        {
                            "name": "Yahoo Finance via yfinance",
                            "url": "https://finance.yahoo.com",
                            "period_requested": YAHOO_PERIODS[interval],
                            "rows_this_pull": int(len(yf_df)),
                            "range_this_pull": [yf_df["timestamp"].min().isoformat(), yf_df["timestamp"].max().isoformat()],
                            "pulled_at": pull_time,
                        }
                    )
                else:
                    notes.append("yahoo returned no rows")
            except Exception as exc:  # noqa: BLE001
                failed.append(f"yahoo:{symbol}")
                notes.append(f"yahoo refresh failed: {exc!r}")
                log(f"[refresh {interval} {symbol}] yahoo failed: {exc!r}")
            if parts:
                merged = merge_frames(parts, "timestamp")
                _write_intraday(repo_root, interval, symbol, merged, sources[-8:], pull_time, failed, notes)
            else:
                log(f"[refresh {interval} {symbol}] no data available")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--fork-dir", type=Path, default=None, help="path to halloall/download/history")
    parser.add_argument("--daily-only", action="store_true")
    parser.add_argument("--intraday-only", action="store_true")
    parser.add_argument("--skip-binance", action="store_true")
    parser.add_argument("--refresh-universe", action="store_true")
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()

    if not args.intraday_only:
        universe = load_or_fetch_universe(repo_root, refresh=args.refresh_universe)
        refresh_daily(repo_root, universe, skip_binance=args.skip_binance)

    if not args.daily_only:
        fork_dir = None
        try:
            fork_dir = ensure_fork_checkout(repo_root, args.fork_dir)
        except Exception as exc:  # noqa: BLE001
            print(f"[refresh] no fork checkout available: {exc!r}")
        refresh_intraday(repo_root, fork_dir, skip_binance=args.skip_binance)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
