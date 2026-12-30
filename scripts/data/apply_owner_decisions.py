#!/usr/bin/env python3
"""Apply the owner decisions of 2026-12-30 to the data and manifest.

1. Accept the 838 remaining equity intraday gaps (no paid feed; 1m license
   forbids raw copies). Recorded in manifest `accepted_limits` and notes.
2. Record HUBB/NVR per-symbol exclusions (`start_date`, `split_date`, reason)
   in the manifest; the daily files keep both symbols.
3. Rebuild daily BTC-USD from Binance BTCUSDT 1d UTC klines as the primary
   series, keeping Yahoo Finance rows only before 2017-08-17 (Binance start).
4. Record the close-only skip rule and the accepted-limit decisions in the
   manifest.

Idempotent. Does not edit any daily file other than ticker=BTC-USD.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.deepcheck import close_only_report  # noqa: E402
from marketdb.manifest import load_manifest, now_utc, save_manifest  # noqa: E402
from marketdb.sources.binance import fetch_binance_klines  # noqa: E402
from marketdb.sources.yahoo import fetch_daily_yahoo  # noqa: E402
from marketdb.storage import DAILY_COLUMNS, FULL_COMPRESSION_LEVEL, write_parquet  # noqa: E402
from marketdb.summarize import scan_daily  # noqa: E402

BTC_CUTOFF = "2017-08-17"
BTC_CUTOFF_TS = pd.Timestamp(f"{BTC_CUTOFF}T00:00:00Z")
BTC_DAILY_PATH = Path("data/daily/ticker=BTC-USD/part.parquet")

EXCLUSIONS = {
    "HUBB": {
        "start_date": "1994-10-31",
        "split_date": "1994-10-31",
        "reason": "Exclude pre-1994-10-31 rows: unconfirmed 9.86x jump; SEC 10-K shows no split factor, so earlier prices are not comparable.",
    },
    "NVR": {
        "start_date": "1993-10-01",
        "split_date": "1993-10-01",
        "reason": "Exclude pre-1993-10-01 rows: 27.33x jump from NVR L.P. to NVR, Inc.; earlier unit prices are not comparable.",
    },
}

ACCEPTED_GAPS = {
    "intraday_equity_gaps": {
        "status": "accepted",
        "accepted_on": "2026-12-30",
        "remaining_bars": 838,
        "remaining_minutes": 1070,
        "by_dataset": {
            "5m SPY": 18,
            "5m QQQ": 0,
            "1h IWM": 2,
            "15m META": 3,
            "1m SPY": 14,
            "1m QQQ": 801,
        },
        "reason": (
            "No free source in the repo can fill these bars; raw 1m copies from HF "
            "syncster-data/historical-market-data (license other) must not be copied to this "
            "public repo; no paid feed for now."
        ),
        "action": "Accepted limit; no further fill and no open flag. Exact list in docs/data-gaps.md.",
    }
}

ACCEPTED_REASON_SHORT = (
    "Accepted limit (owner decision 2026-12-30): no free source; 1m license forbids raw copies; "
    "no paid feed for now."
)

INTRADAY_ACCEPTED = {
    "intraday_5m_SPY": 18,
    "intraday_1h_IWM": 2,
    "intraday_15m_META": 3,
    "intraday_1m_SPY": 14,
    "intraday_1m_QQQ": 801,
}

DAILY_SOURCE = (
    "Yahoo Finance via yfinance for stored daily equities/ETFs and XRP-USD (stored as XRP); "
    "VIX index daily OHLC from Hugging Face thillsss/SPX-MES-VIX-data (VIX_daily.txt; derived OHLC bars only); "
    "BTC-USD daily: Yahoo Finance for history before 2017-08-17 and Binance BTCUSDT 1d klines "
    "(data-api.binance.vision, UTC 00:00-23:59) from 2017-08-17."
)

BTC_VENUE_NOTE = (
    "BTC-USD daily primary series is Binance BTCUSDT 1d klines (UTC 00:00-23:59) from 2017-08-17; "
    "Yahoo Finance BTC-USD is kept only for history before 2017-08-17 (2014-09-17..2017-08-16). "
    "Reason: the old Yahoo daily series differed >1% from Binance 5m on 224/3,421 common days "
    "(max 10.52%); the rebuilt daily series differs >1% on 0/3,421 days (max 0.5062%). "
    "Binance 1d matches the 5m/1m venue (see docs/data-quality.md)."
)

EXCLUSION_NOTE = (
    "HUBB and NVR pre-split periods are excluded from backtests through manifest "
    "datasets.daily_us_stocks.exclusions (HUBB start_date/split_date 1994-10-31, NVR 1993-10-01); "
    "both symbols stay in the daily files unchanged."
)


def _yahoo_pre_rows(root: Path, existing: pd.DataFrame) -> pd.DataFrame:
    """Keep stored Yahoo rows before the Binance start; fetch them if the file lacks them."""
    pre = existing.loc[pd.to_datetime(existing["date"], utc=True) < BTC_CUTOFF_TS].copy()
    if pre.empty:
        frames, failed, notes = fetch_daily_yahoo(["BTC-USD"], period="max", log=lambda _m: None)
        raw = frames.get("BTC-USD")
        if raw is None:
            raise RuntimeError(f"Yahoo BTC-USD download failed: failed={failed}; notes={notes}")
        raw = raw.copy()
        raw["date"] = pd.to_datetime(raw["date"], utc=True)
        raw = raw.loc[raw["date"] < BTC_CUTOFF_TS].copy()
        pre = raw
    pre["date"] = pd.to_datetime(pre["date"], utc=True).dt.tz_localize(None).dt.normalize()
    for col in ("open", "high", "low", "close", "adj_close", "volume"):
        pre[col] = pd.to_numeric(pre[col], errors="coerce").astype("float64")
    pre["ticker"] = "BTC-USD"
    return pre[["date", "open", "high", "low", "close", "adj_close", "volume", "ticker"]]


def rebuild_btc_daily(root: Path) -> dict:
    path = root / BTC_DAILY_PATH
    if not path.exists():
        raise FileNotFoundError(path)
    existing = pd.read_parquet(path)
    pre = _yahoo_pre_rows(root, existing)
    start_ms = int(BTC_CUTOFF_TS.timestamp() * 1000)
    raw = fetch_binance_klines(
        "BTCUSDT",
        "1d",
        start_ms=start_ms,
        symbol_label="BTC-USD",
        log=lambda m: print(m, flush=True),
    )
    if raw.empty:
        raise RuntimeError("Binance BTCUSDT 1d returned no rows")
    binance = pd.DataFrame(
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
    binance = binance.loc[binance["date"] >= pd.Timestamp(BTC_CUTOFF)].copy()
    out = pd.concat([pre, binance], ignore_index=True)
    out = out.drop_duplicates(subset=["date"], keep="last").sort_values("date").reset_index(drop=True)
    out = out[DAILY_COLUMNS]
    if out[["open", "high", "low", "close"]].le(0).any().any():
        raise ValueError("BTC daily has non-positive prices")
    hi = out[["open", "close"]].max(axis=1)
    lo = out[["open", "close"]].min(axis=1)
    if bool(((out["high"] < hi) | (out["low"] > lo)).any()):
        raise ValueError("BTC daily OHLC violation in Binance/Yahoo rows")
    write_parquet(out, path, FULL_COMPRESSION_LEVEL)
    print(
        f"[btc-daily] wrote rows={len(out)} pre_yahoo={len(pre)} binance={len(binance)} "
        f"range={out['date'].min().date()}..{out['date'].max().date()}"
    )

    # Overlap sanity: new Binance daily close vs last stored 5m close on the same UTC day.
    intraday_path = root / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet"
    overlap_stats: dict = {}
    if intraday_path.exists():
        intra = pd.read_parquet(intraday_path, columns=["timestamp", "close"])
        ts = pd.to_datetime(intra["timestamp"], utc=True)
        intra = intra.assign(day=ts.dt.tz_localize(None).dt.normalize())
        last_5m = intra.sort_values("timestamp").groupby("day")["close"].last()
        merged = out.assign(day=out["date"]).merge(
            last_5m.rename("close_5m"), left_on="day", right_index=True, how="inner"
        )
        merged = merged.loc[merged["day"] >= pd.Timestamp(BTC_CUTOFF)]
        diff_pct = 100.0 * (merged["close"] - merged["close_5m"]) / merged["close"]
        overlap_stats = {
            "common_days_with_5m": int(len(merged)),
            "days_abs_diff_gt_1pct": int((diff_pct.abs() > 1.0).sum()),
            "max_abs_diff_pct": round(float(diff_pct.abs().max()), 4) if len(diff_pct) else None,
            "median_abs_diff_pct": round(float(diff_pct.abs().median()), 4) if len(diff_pct) else None,
        }
    return {
        "path": str(BTC_DAILY_PATH),
        "rows_before": int(len(existing)),
        "rows_after": int(len(out)),
        "yahoo_pre_rows": int(len(pre)),
        "binance_rows": int(len(binance)),
        "yahoo_range": [str(pre["date"].min().date()), str(pre["date"].max().date())] if len(pre) else None,
        "binance_range": [str(binance["date"].min().date()), str(binance["date"].max().date())] if len(binance) else None,
        "cutoff": BTC_CUTOFF,
        "size_bytes": int(path.stat().st_size),
        "overlap_with_5m": overlap_stats,
    }


def _rebuild_close_only(root: Path, old: dict) -> dict:
    rows = rows_close = pre_flat = pre_flat_zero = pre_rows = 0
    tickers_pre = 0
    top: list[dict] = []
    for path in sorted((root / "data" / "daily").glob("ticker=*/part.parquet")):
        ticker = path.parent.name.split("=", 1)[1]
        df = pd.read_parquet(path)
        rep = close_only_report(df)
        rows += rep["rows"]
        rows_close += rep["rows_close_only"]
        pre_flat += rep["rows_close_only_before_2000"]
        pre_flat_zero += rep["rows_close_only_before_2000_zero_volume"]
        pre_rows += rep["rows_before_2000"]
        if rep["rows_close_only_before_2000"]:
            tickers_pre += 1
            top.append({"ticker": ticker, "rows": rep["rows_close_only_before_2000"]})
    top.sort(key=lambda r: (-r["rows"], r["ticker"]))
    out = dict(old or {})
    out.update(
        {
            "rows": int(rows),
            "rows_close_only": int(rows_close),
            "rows_before_2000": int(pre_rows),
            "rows_close_only_before_2000": int(pre_flat),
            "rows_close_only_before_2000_zero_volume": int(pre_flat_zero),
            "tickers_close_only_before_2000": int(tickers_pre),
            "top_tickers_before_2000": top[:10],
        }
    )
    return out


def apply(root: Path) -> dict:
    root = root.resolve()
    pull_time = now_utc()
    btc = rebuild_btc_daily(root)

    manifest = load_manifest(root)
    datasets = manifest.setdefault("datasets", {})
    old_daily = datasets.get("daily_us_stocks") or {}

    notes = [
        n
        for n in (old_daily.get("notes") or [])
        if not str(n).startswith(
            ("BTC-USD daily", "HUBB 1994-10-31", "HUBB and NVR pre-split", "Close-only rows")
        )
    ]
    notes.extend(
        [
            str((old_daily.get("close_only_rule") or {}).get("rule"))
            if (old_daily.get("close_only_rule") or {}).get("rule")
            else "Close-only rows stay in the daily files unchanged; valid for close/adj_close only.",
            EXCLUSION_NOTE,
            BTC_VENUE_NOTE,
        ]
    )

    fresh = scan_daily(
        root,
        requested_tickers=old_daily.get("symbols"),
        source=DAILY_SOURCE,
        pull_time=pull_time,
        failed_symbols=[],
        notes=list(dict.fromkeys(notes)),
        compression_level=FULL_COMPRESSION_LEVEL,
    )
    for key in (
        "path",
        "layout",
        "interval",
        "source",
        "pull_time",
        "rows",
        "date_range",
        "symbols",
        "symbol_count",
        "requested_symbol_count",
        "missing_requested_symbols",
        "failed_symbols",
        "partial",
        "columns",
        "compression",
        "gaps_noted",
        "gap_note",
        "notes",
    ):
        old_daily[key] = fresh[key]
    old_daily["updated_at"] = pull_time
    old_daily["close_only_rule"] = {
        "definition": "open == high == low == close",
        "cutoff": "2000-01-01",
        "default_ohlc_start": "2000-01-01",
        "rule": (
            "Close-only rows (open == high == low == close) stay in the daily files unchanged. "
            "They are valid for close-to-close and adj_close rules only. Rules that use open, high, "
            "low, intraday range or volume must treat close-only rows as unusable and skip them. "
            "No open/high/low values are invented. OHLC backtest blocks skip close-only rows and "
            "use DEFAULT_OHLC_START = 2000-01-01 when pre-2000 close-only rows exist."
        ),
    }
    old_daily["close_only"] = _rebuild_close_only(root, old_daily.get("close_only") or {})
    old_daily["exclusions"] = EXCLUSIONS
    old_daily["venue_notes"] = {
        "BTC-USD": BTC_VENUE_NOTE,
        "primary_daily_venue_BTC-USD": "Binance BTCUSDT 1d klines (UTC 00:00-23:59) from 2017-08-17; Yahoo only before 2017-08-17",
    }
    datasets["daily_us_stocks"] = old_daily

    for key, remaining in INTRADAY_ACCEPTED.items():
        entry = datasets.get(key)
        if not isinstance(entry, dict):
            continue
        entry_notes = [
            n for n in (entry.get("notes") or []) if "Accepted limit (owner decision 2026-12-30)" not in str(n)
        ]
        entry_notes.append(
            f"{remaining} remaining missing bars accepted as a permanent limit on 2026-12-30 "
            f"({ACCEPTED_REASON_SHORT})"
        )
        entry["notes"] = list(dict.fromkeys(entry_notes))
        entry["accepted_limit"] = {
            "status": "accepted",
            "accepted_on": "2026-12-30",
            "remaining_bars": int(remaining),
            "reason": ACCEPTED_GAPS["intraday_equity_gaps"]["reason"],
        }

    manifest["accepted_limits"] = ACCEPTED_GAPS
    venues = dict(manifest.get("venues") or {})
    venues["daily.BTC-USD"] = (
        "Binance BTCUSDT 1d klines (data-api.binance.vision, UTC 00:00-23:59) from 2017-08-17; "
        "Yahoo Finance BTC-USD kept for 2014-09-17..2017-08-16"
    )
    venues["daily.BTC-USD.history_before_2017_08"] = "Yahoo Finance BTC-USD (UTC day close), 2014-09-17..2017-08-16"
    venues.pop("daily.BTC-USD.recommended", None)
    manifest["venues"] = venues
    manifest["owner_decisions_2026_12_30"] = {
        "ran_at": pull_time,
        "script": "scripts/data/apply_owner_decisions.py",
        "accepted_intraday_gaps": ACCEPTED_GAPS["intraday_equity_gaps"],
        "close_only_skip": {
            "constant": "DEFAULT_OHLC_START",
            "value": "2000-01-01",
            "rule": "OHLC backtest blocks skip close-only rows (open==high==low==close); if the data has pre-2000 close-only rows the OHLC window starts at 2000-01-01.",
            "applied_in": ["src/backtest/defaults.py", "src/backtest/engine.py"],
        },
        "exclusions": EXCLUSIONS,
        "daily_btc": btc,
        "rerun_reason_field": "meta.rerun_reason in each rerun backtest result JSON",
    }
    save_manifest(manifest, root)
    print(
        f"[owner] manifest updated: daily rows={old_daily['rows']} close_only={old_daily['close_only']['rows_close_only']} "
        f"exclusions={list(EXCLUSIONS)}"
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    apply(args.repo_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
