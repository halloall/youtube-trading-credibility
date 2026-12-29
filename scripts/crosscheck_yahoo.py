#!/usr/bin/env python3
"""Cross-check stored data against a fresh Yahoo (yfinance) pull.

1. Daily: 30 random tickers (fixed seed) x 1 year; compare close and volume.
2. Intraday: 5m SPY and 5m QQQ, last ~60 days; compare close and volume on
   overlapping timestamps.

Network script (not run by tests). Writes data/_state/crosscheck_yahoo.json.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.storage import read_parquet  # noqa: E402

SEED = 20261229
N_DAILY = 30
DAILY_YEARS = 1


def yahoo_daily(ticker: str) -> pd.DataFrame | None:
    for attempt in range(3):
        try:
            df = yf.download(ticker, period=f"{DAILY_YEARS + 1}y", interval="1d", auto_adjust=False, progress=False, threads=False)
            if df is None or df.empty:
                raise RuntimeError("empty download")
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = [c[0] for c in df.columns]
            df = df.reset_index()
            date_col = "Date" if "Date" in df.columns else df.columns[0]
            df["date"] = pd.to_datetime(df[date_col]).dt.tz_localize(None).dt.normalize()
            return df
        except Exception as exc:  # noqa: BLE001
            print(f"[crosscheck] {ticker}: attempt {attempt + 1} failed: {exc}")
            time.sleep(1.5 * (attempt + 1))
    return None


def compare_series(local: pd.Series, ref: pd.Series) -> dict:
    """Relative error stats of local vs reference on the same index."""
    common = local.index.intersection(ref.index)
    a = local.loc[common].astype(float)
    b = ref.loc[common].astype(float)
    rel = (a / b - 1.0).replace([np.inf, -np.inf], np.nan).dropna()
    absrel = rel.abs()
    return {
        "n": int(len(common)),
        "median_abs_rel": float(absrel.median()) if len(absrel) else None,
        "max_abs_rel": float(absrel.max()) if len(absrel) else None,
        "mean_signed_rel": float(rel.mean()) if len(rel) else None,
        "n_over_1pct": int((absrel > 0.01).sum()),
        "n_exact": int((absrel <= 1e-9).sum()),
    }


def check_daily(root: Path, n: int, seed: int) -> dict:
    files = sorted((root / "data" / "daily").glob("ticker=*/part.parquet"))
    tickers = [p.parent.name.split("=", 1)[1] for p in files]
    rng = random.Random(seed)
    sample = sorted(rng.sample(tickers, min(n, len(tickers))))
    rows = []
    for ticker in sample:
        local = read_parquet(root / "data" / "daily" / f"ticker={ticker}" / "part.parquet")
        local["date"] = pd.to_datetime(local["date"]).dt.normalize()
        last = local["date"].max()
        cutoff = last - pd.DateOffset(years=DAILY_YEARS)
        loc = local[local["date"] >= cutoff].set_index("date").sort_index()
        yh = yahoo_daily(ticker)
        if yh is None:
            rows.append({"ticker": ticker, "error": "yahoo download failed"})
            continue
        ref = yh.set_index("date").sort_index()
        close = compare_series(loc["close"], ref["Close"])
        volume = compare_series(loc["volume"], ref["Volume"])
        adj = compare_series(loc["adj_close"], ref["Adj Close"]) if "Adj Close" in ref.columns else {"n": 0}
        rows.append({
            "ticker": ticker,
            "local_rows": int(len(loc)),
            "yahoo_rows": int(len(ref.loc[(ref.index >= loc.index.min()) & (ref.index <= loc.index.max())])),
            "common_dates": close["n"],
            "close": close,
            "volume": volume,
            "adj_close": adj,
        })
        print(f"[crosscheck] daily {ticker}: n={close['n']} close_med={close['median_abs_rel']} close_max={close['max_abs_rel']} vol_med={volume['median_abs_rel']} vol_max={volume['max_abs_rel']}")
    ok = [r for r in rows if "close" in r]
    summary = {
        "tickers_requested": len(sample),
        "tickers_ok": len(ok),
        "failed": [r["ticker"] for r in rows if "error" in r or r.get("close", {}).get("n", 0) == 0],
        "close_median_abs_rel": _median([r["close"]["median_abs_rel"] for r in ok]),
        "close_max_abs_rel": _max([r["close"]["max_abs_rel"] for r in ok]),
        "close_mean_signed_rel": _mean([r["close"]["mean_signed_rel"] for r in ok]),
        "close_dates_over_1pct": sum(r["close"]["n_over_1pct"] for r in ok),
        "close_dates_total": sum(r["close"]["n"] for r in ok),
        "volume_median_abs_rel": _median([r["volume"]["median_abs_rel"] for r in ok]),
        "volume_max_abs_rel": _max([r["volume"]["max_abs_rel"] for r in ok]),
        "volume_mean_signed_rel": _mean([r["volume"]["mean_signed_rel"] for r in ok]),
        "volume_dates_over_1pct": sum(r["volume"]["n_over_1pct"] for r in ok),
        "volume_dates_zero_reference": sum(1 for r in ok if r["volume"]["n"] == 0),
        "adj_close_median_abs_rel": _median([r["adj_close"]["median_abs_rel"] for r in ok if r.get("adj_close", {}).get("n")]),
        "adj_close_max_abs_rel": _max([r["adj_close"]["max_abs_rel"] for r in ok if r.get("adj_close", {}).get("n")]),
    }
    return {"seed": seed, "tickers": sample, "summary": summary, "rows": rows}


def _median(values):
    values = [v for v in values if v is not None]
    return float(np.median(values)) if values else None


def _max(values):
    values = [v for v in values if v is not None]
    return float(np.max(values)) if values else None


def _mean(values):
    values = [v for v in values if v is not None]
    return float(np.mean(values)) if values else None


def check_intraday_5m(root: Path, symbols: list[str], period: str = "60d") -> dict:
    out: dict = {}
    for symbol in symbols:
        path = root / "data" / "intraday" / "interval=5m" / f"symbol={symbol}" / "part.parquet"
        if not path.exists():
            out[symbol] = {"error": "local dataset missing"}
            continue
        local = read_parquet(path)
        loc_ts = pd.to_datetime(local["timestamp"], utc=True)
        local = local.assign(_ts=loc_ts).set_index("_ts").sort_index()
        yh = None
        for attempt in range(3):
            try:
                yh = yf.download(symbol, period=period, interval="5m", auto_adjust=False, progress=False, threads=False, prepost=False)
                if yh is None or yh.empty:
                    raise RuntimeError("empty download")
                break
            except Exception as exc:  # noqa: BLE001
                print(f"[crosscheck] {symbol} 5m: attempt {attempt + 1} failed: {exc}")
                yh = None
                time.sleep(1.5 * (attempt + 1))
        if yh is None:
            out[symbol] = {"error": "yahoo download failed"}
            continue
        if isinstance(yh.columns, pd.MultiIndex):
            yh.columns = [c[0] for c in yh.columns]
        yh.index = pd.to_datetime(yh.index, utc=True)
        ref = yh.sort_index()
        start, end = local.index.min(), local.index.max()
        ref_window = ref.loc[(ref.index >= start) & (ref.index <= end)]
        close = compare_series(local["close"], ref_window["Close"])
        volume = compare_series(local["volume"], ref_window["Volume"])
        local_ts = set(local.index)
        yahoo_ts = set(ref_window.index)
        out[symbol] = {
            "local_rows_in_window": int(len(local)),
            "yahoo_rows_in_window": int(len(ref_window)),
            "common_bars": close["n"],
            "dates_local_only": int(len(local_ts - yahoo_ts)),
            "dates_yahoo_only": int(len(yahoo_ts - local_ts)),
            "close": close,
            "volume": volume,
            "window": [str(start), str(end)],
        }
        print(f"[crosscheck] 5m {symbol}: local={len(local)} yahoo={len(ref_window)} common={close['n']} close_max={close['max_abs_rel']} vol_max={volume['max_abs_rel']}")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--n", type=int, default=N_DAILY)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--skip-daily", action="store_true")
    parser.add_argument("--skip-intraday", action="store_true")
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()
    result: dict = {"seed": args.seed}
    if not args.skip_daily:
        result["daily"] = check_daily(root, args.n, args.seed)
    if not args.skip_intraday:
        result["intraday_5m"] = check_intraday_5m(root, ["SPY", "QQQ"])
    out = root / "data" / "_state" / "crosscheck_yahoo.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, default=str) + "\n")
    print(f"[crosscheck] wrote {out}")
    if "daily" in result:
        print("[crosscheck] daily summary:", json.dumps(result["daily"]["summary"], indent=1))
    if "intraday_5m" in result:
        for symbol, entry in result["intraday_5m"].items():
            if "close" in entry:
                print(f"[crosscheck] 5m {symbol} summary:", json.dumps({k: entry[k] for k in ("common_bars", "dates_local_only", "dates_yahoo_only", "close", "volume")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
