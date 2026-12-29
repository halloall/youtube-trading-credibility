#!/usr/bin/env python3
"""Validate stored datasets: duplicate timestamps, OHLC sanity, monotonic time, columns, tz, interval grid."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.storage import read_parquet  # noqa: E402
from marketdb.validate import validate_daily, validate_intraday  # noqa: E402

INTERVAL_STEP = {
    "1m": pd.Timedelta(minutes=1),
    "5m": pd.Timedelta(minutes=5),
    "15m": pd.Timedelta(minutes=15),
    "1h": pd.Timedelta(hours=1),
    "4h": pd.Timedelta(hours=4),
}


def check_intraday_grid(df: pd.DataFrame, interval: str, label: str) -> list[str]:
    problems: list[str] = []
    step = INTERVAL_STEP.get(interval)
    if step is None:
        return [f"{label}: unknown interval folder interval={interval}"]
    ts = pd.to_datetime(df["timestamp"], utc=True)
    if len(ts) >= 2 and (ts.diff().dropna() < step).any():
        problems.append(f"{label}: bars closer than interval {interval} (mixed intervals?)")
    # Every timestamp must sit on the interval grid. Hourly sources differ:
    # equity Yahoo bars start on the half hour (09:30 New York = 13:30/14:30
    # UTC), while futures Yahoo bars can sit on the UTC epoch hour. For 1h,
    # accept either fixed half-hour offset (multiples of 30 minutes).
    epoch_ms = ts.astype("int64")
    step_ms = int(step.value // 1_000_000)
    if interval == "1h":
        if (epoch_ms % (step_ms // 2) != 0).any():
            problems.append(f"{label}: timestamps not aligned to {interval} grid")
    elif (epoch_ms % step_ms != 0).any():
        problems.append(f"{label}: timestamps not aligned to {interval} grid")
    return problems


def validate_daily_tree(root: Path) -> tuple[int, int, list[str]]:
    files = sorted((root / "data" / "daily").glob("ticker=*/part.parquet"))
    checked, rows, problems = 0, 0, []
    for path in files:
        label = str(path.relative_to(root))
        try:
            df = read_parquet(path)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{label}: cannot read ({exc!r})")
            continue
        checked += 1
        rows += len(df)
        probs = validate_daily(df, label)
        folder_ticker = path.parent.name.split("=", 1)[1]
        if not df.empty and "ticker" in df.columns and set(df["ticker"].unique()) != {folder_ticker}:
            probs.append(f"{label}: ticker column does not match folder name {folder_ticker}")
        problems.extend(probs)
    return checked, rows, problems


def validate_intraday_tree(root: Path) -> tuple[int, int, list[str]]:
    base = root / "data" / "intraday"
    files = sorted(base.glob("interval=*/symbol=*/part.parquet"))
    checked, rows, problems = 0, 0, []
    for path in files:
        label = str(path.relative_to(root))
        interval = path.parent.parent.name.split("=", 1)[1]
        symbol = path.parent.name.split("=", 1)[1]
        try:
            df = read_parquet(path)
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{label}: cannot read ({exc!r})")
            continue
        checked += 1
        rows += len(df)
        probs = validate_intraday(df, label)
        if not df.empty and "symbol" in df.columns and set(df["symbol"].unique()) != {symbol}:
            probs.append(f"{label}: symbol column does not match folder name {symbol}")
        if not df.empty and "timestamp" in df.columns:
            probs.extend(check_intraday_grid(df, interval, label))
        problems.extend(probs)
    return checked, rows, problems


def validate_sample_tree(root: Path) -> tuple[int, int, list[str]]:
    sample = root / "data" / "sample"
    checked, rows, problems = 0, 0, []
    for ticker_dir in sorted((sample / "daily").glob("ticker=*")):
        parts = sorted(ticker_dir.glob("*.parquet"))
        if not parts:
            continue
        label = str(ticker_dir.relative_to(root))
        frames = [read_parquet(p) for p in parts]
        df = pd.concat(frames, ignore_index=True).sort_values("date").reset_index(drop=True)
        checked += 1
        rows += len(df)
        problems.extend(validate_daily(df, label))
        folder_ticker = ticker_dir.name.split("=", 1)[1]
        if not df.empty and "ticker" in df.columns and set(df["ticker"].unique()) != {folder_ticker}:
            problems.append(f"{label}: ticker column does not match folder name {folder_ticker}")
    for path in sorted((sample / "intraday").glob("interval=*/symbol=*/part.parquet")):
        label = str(path.relative_to(root))
        interval = path.parent.parent.name.split("=", 1)[1]
        df = read_parquet(path)
        checked += 1
        rows += len(df)
        problems.extend(validate_intraday(df, label))
        problems.extend(check_intraday_grid(df, interval, label))
    return checked, rows, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--samples", action="store_true", help="also validate data/sample")
    parser.add_argument("--data-only", action="store_true", help="validate data/daily and data/intraday only")
    args = parser.parse_args(argv)
    root = args.repo_root.resolve()

    all_problems: list[str] = []
    if not args.data_only:
        s_checked, s_rows, s_probs = validate_sample_tree(root)
        print(f"[validate] samples: files={s_checked} rows={s_rows} problems={len(s_probs)}")
        all_problems.extend(s_probs)

    d_checked, d_rows, d_probs = validate_daily_tree(root)
    print(f"[validate] daily: files={d_checked} rows={d_rows} problems={len(d_probs)}")
    all_problems.extend(d_probs)

    i_checked, i_rows, i_probs = validate_intraday_tree(root)
    print(f"[validate] intraday: files={i_checked} rows={i_rows} problems={len(i_probs)}")
    all_problems.extend(i_probs)

    if all_problems:
        print(f"[validate] FAILED with {len(all_problems)} problems")
        for problem in all_problems[:50]:
            print("  -", problem)
        return 1
    if d_checked + i_checked + (0 if args.data_only else s_checked) == 0:
        print("[validate] no datasets found")
        return 1
    print("[validate] OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
