#!/usr/bin/env python3
"""Write tiny samples for git under data/sample with zstd level 3.

- daily: AAPL and MSFT for the last 1 year of stored data (split into small parts).
- intraday: 5m SPY for the last 2 trading days.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.manifest import load_manifest, now_utc, save_manifest  # noqa: E402
from marketdb.storage import SAMPLE_COMPRESSION_LEVEL, read_parquet, write_parquet  # noqa: E402

SAMPLE_DAILY_TICKERS = ["AAPL", "MSFT"]
SAMPLE_MAX_ROWS_PER_PART = 126  # small Parquet parts stay under ~4.5 KB for git


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    repo_root = args.repo_root.resolve()
    sample_root = repo_root / "data" / "sample"
    samples: dict[str, dict] = {}

    # Daily samples: 1 year ending at the latest stored AAPL date.
    daily_root = repo_root / "data" / "daily"
    for ticker in SAMPLE_DAILY_TICKERS:
        src = daily_root / f"ticker={ticker}" / "part.parquet"
        if not src.exists():
            print(f"[samples] missing {src}; skipping")
            continue
        df = read_parquet(src).sort_values("date")
        end = pd.to_datetime(df["date"]).max()
        start = end - pd.DateOffset(years=1)
        cut = df[pd.to_datetime(df["date"]) >= start].reset_index(drop=True)
        part_dir = sample_root / "daily" / f"ticker={ticker}"
        part_dir.mkdir(parents=True, exist_ok=True)
        for old_part in part_dir.glob("part*.parquet"):
            old_part.unlink()
        n_parts = 0
        for i in range(0, len(cut), SAMPLE_MAX_ROWS_PER_PART):
            dst = part_dir / f"part-{n_parts:03d}.parquet"
            write_parquet(cut.iloc[i : i + SAMPLE_MAX_ROWS_PER_PART].reset_index(drop=True), dst, SAMPLE_COMPRESSION_LEVEL)
            n_parts += 1
        key = f"sample_daily_{ticker}"
        samples[key] = {
            "path": f"data/sample/daily/ticker={ticker}/part-*.parquet",
            "parts": n_parts,
            "rows": int(len(cut)),
            "date_range": [pd.to_datetime(cut["date"]).min().date().isoformat(), pd.to_datetime(cut["date"]).max().date().isoformat()],
            "compression": {"codec": "zstd", "level": SAMPLE_COMPRESSION_LEVEL},
            "source": f"cut from data/daily/ticker={ticker}/part.parquet; split into {n_parts} small Parquet files for git",
        }
        print(f"[samples] {part_dir.relative_to(repo_root)} rows={len(cut)} parts={n_parts}")

    # Intraday sample: 5m SPY, last 2 stored dates.
    src = repo_root / "data" / "intraday" / "interval=5m" / "symbol=SPY" / "part.parquet"
    if src.exists():
        df = read_parquet(src).sort_values("timestamp")
        dates = sorted(df["timestamp"].dt.tz_convert("UTC").dt.date.unique())
        last_days = set(dates[-2:])
        cut = df[df["timestamp"].dt.tz_convert("UTC").dt.date.isin(last_days)].reset_index(drop=True)
        dst = sample_root / "intraday" / "interval=5m" / "symbol=SPY" / "part.parquet"
        write_parquet(cut, dst, SAMPLE_COMPRESSION_LEVEL)
        samples["sample_intraday_5m_SPY"] = {
            "path": str(dst.relative_to(repo_root)),
            "rows": int(len(cut)),
            "date_range": [cut["timestamp"].min().isoformat(), cut["timestamp"].max().isoformat()],
            "compression": {"codec": "zstd", "level": SAMPLE_COMPRESSION_LEVEL},
            "source": "cut from data/intraday/interval=5m/symbol=SPY/part.parquet",
        }
        print(f"[samples] {dst.relative_to(repo_root)} rows={len(cut)}")
    else:
        print(f"[samples] missing {src}; skipping")

    manifest = load_manifest(repo_root)
    manifest["samples"] = samples
    manifest["samples_updated_at"] = now_utc()
    save_manifest(manifest, repo_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
