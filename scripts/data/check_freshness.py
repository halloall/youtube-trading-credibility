#!/usr/bin/env python3
"""Read-only data-freshness check for CI.

Reads data/manifest.json and the stored Parquet parts, finds the newest
timestamp per source group, prints a short table and exits 1 when:
- the newest daily equity date is older than 5 trading days (weekday calendar,
  no holiday library), or
- a daily price file used by stored forward results no longer matches the
  SHA-256 hash and row count recorded in data/forward/summary.json.

BTC 5m is reported against its 3-calendar-day expectation but not enforced:
the stored snapshot is refreshed only by manual `scripts/refresh.py`, never
by a scheduled job. BTC 1m is also shown for information only.
`--max-staleness-days` overrides the daily and BTC age limits. This script
never writes into data/.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from forward.scorer import (  # noqa: E402
    check_forward_price_freshness,
    format_stale_price_files,
)

DEFAULT_DAILY_LIMIT = 5
DEFAULT_BTC_5M_LIMIT = 3
DEFAULT_BTC_1M_LIMIT = 3
BTC_SYMBOLS = ("BTC-USD", "BTCUSD")


def trading_days_between(newest: date, today: date) -> int:
    """Count weekdays after `newest` up to and including `today`."""
    if newest >= today:
        return 0
    count = 0
    day = newest + timedelta(days=1)
    while day <= today:
        if day.weekday() < 5:
            count += 1
        day += timedelta(days=1)
    return count


def load_manifest(data_dir: Path) -> dict:
    path = data_dir / "manifest.json"
    if not path.exists():
        raise FileNotFoundError(f"manifest not found: {path}")
    return json.loads(path.read_text())


def _resolve_path(root: Path, rel: str | None, fallback: Path) -> Path:
    if not rel:
        return fallback
    path = Path(rel)
    if path.is_absolute():
        return path
    if path.parts and path.parts[0] == "data":
        return root.joinpath(*path.parts)
    return root / path


def _newest_daily_date(daily_dir: Path) -> date | None:
    latest: date | None = None
    files = sorted(daily_dir.glob("ticker=*/*.parquet"))
    for path in files:
        if not path.is_file():
            continue
        ticker = path.parent.name.split("=", 1)[1]
        if ticker in BTC_SYMBOLS:
            continue  # equity group only; BTC trades 24/7
        df = pd.read_parquet(path, columns=["date"])
        if df.empty:
            continue
        value = pd.to_datetime(df["date"]).max()
        if pd.isna(value):
            continue
        day = value.date()
        if latest is None or day > latest:
            latest = day
    return latest


def _btc_files(data_dir: Path, root: Path, manifest: dict, interval: str) -> list[Path]:
    datasets = manifest.get("datasets") or {}
    candidates: list[Path] = []
    for key in (f"intraday_{interval}_BTC-USD", f"intraday_{interval}_BTCUSD"):
        entry = datasets.get(key) or {}
        candidates.append(
            _resolve_path(
                root,
                entry.get("path"),
                data_dir / "intraday" / f"interval={interval}" / "symbol=BTC-USD" / "part.parquet",
            )
        )
    for symbol in BTC_SYMBOLS:
        candidates.append(data_dir / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet")
    candidates.extend(sorted((data_dir / "intraday" / f"interval={interval}").glob("symbol=BTC*/*.parquet")))
    seen: set[Path] = set()
    existing: list[Path] = []
    for path in candidates:
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        existing.append(path)
    return existing


def _newest_btc_timestamp(data_dir: Path, root: Path, manifest: dict, interval: str) -> pd.Timestamp | None:
    latest: pd.Timestamp | None = None
    for path in _btc_files(data_dir, root, manifest, interval):
        df = pd.read_parquet(path, columns=["timestamp"])
        if df.empty:
            continue
        value = pd.to_datetime(df["timestamp"], utc=True).max()
        if pd.isna(value):
            continue
        value = value.tz_convert("UTC")
        if latest is None or value > latest:
            latest = value
    return latest


def _parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def check_freshness(
    data_dir: Path,
    *,
    now: datetime | None = None,
    max_staleness_days: int | None = None,
) -> tuple[list[dict], bool]:
    """Return table rows and whether all required groups are fresh."""
    data_dir = Path(data_dir)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    today = now.date()
    root = data_dir.parent

    daily_limit = max_staleness_days if max_staleness_days is not None else DEFAULT_DAILY_LIMIT
    btc5_limit = max_staleness_days if max_staleness_days is not None else DEFAULT_BTC_5M_LIMIT
    btc1_limit = max_staleness_days if max_staleness_days is not None else DEFAULT_BTC_1M_LIMIT

    manifest = load_manifest(data_dir)
    datasets = manifest.get("datasets") or {}
    daily_dir = _resolve_path(root, (datasets.get("daily_us_stocks") or {}).get("path"), data_dir / "daily")
    if not daily_dir.exists():
        daily_dir = data_dir / "daily"

    rows: list[dict] = []
    ok = True

    # Daily equities: age counted in trading days (weekdays).
    newest_daily = _newest_daily_date(daily_dir)
    if newest_daily is None:
        rows.append({
            "group": "daily_equities",
            "newest": "MISSING",
            "age_days": "n/a",
            "status": "FAIL",
            "detail": f"trading days n/a (limit {daily_limit})",
            "enforced": True,
        })
        ok = False
    else:
        age_days = trading_days_between(newest_daily, today)
        fresh = age_days <= daily_limit
        rows.append({
            "group": "daily_equities",
            "newest": newest_daily.isoformat(),
            "age_days": str(age_days),
            "status": "OK" if fresh else "FAIL",
            "detail": f"trading days {age_days} (limit {daily_limit})",
            "enforced": True,
        })
        ok = ok and fresh

    # BTC 5m: age in calendar days, reported against its expectation but not
    # enforced because no scheduled workflow refreshes the stored snapshot.
    btc5 = _newest_btc_timestamp(data_dir, root, manifest, "5m")
    if btc5 is None:
        rows.append({
            "group": "btc_5m",
            "newest": "MISSING",
            "age_days": "n/a",
            "status": "FAIL",
            "detail": f"no data (limit {btc5_limit}, missing stored snapshot)",
            "enforced": True,
        })
        ok = False
    else:
        age5 = max(0.0, (now - btc5.to_pydatetime()).total_seconds() / 86400.0)
        fresh5 = age5 <= btc5_limit
        rows.append({
            "group": "btc_5m",
            "newest": btc5.isoformat(),
            "age_days": f"{age5:.2f}",
            "status": "OK" if fresh5 else "OLD",
            "detail": (
                f"calendar days {age5:.2f} (limit {btc5_limit}, not enforced; "
                "updated only by manual scripts/refresh.py)"
            ),
            "enforced": False,
        })

    # BTC 1m: shown for information, not enforced.
    btc1 = _newest_btc_timestamp(data_dir, root, manifest, "1m")
    if btc1 is None:
        rows.append({
            "group": "btc_1m",
            "newest": "MISSING",
            "age_days": "n/a",
            "status": "INFO",
            "detail": "no data (not enforced)",
            "enforced": False,
        })
    else:
        age1 = max(0.0, (now - btc1.to_pydatetime()).total_seconds() / 86400.0)
        rows.append({
            "group": "btc_1m",
            "newest": btc1.isoformat(),
            "age_days": f"{age1:.2f}",
            "status": "OK" if age1 <= btc1_limit else "OLD",
            "detail": f"calendar days {age1:.2f} (limit {btc1_limit}, not enforced)",
            "enforced": False,
        })

    # Stored forward results: daily price files must match recorded fingerprints.
    forward_dir = root / "data" / "forward"
    forward_summary = forward_dir / "summary.json"
    forward_calls = forward_dir / "calls.json"
    if forward_summary.is_file() or forward_calls.is_file():
        try:
            stale_forward = check_forward_price_freshness(root)
        except Exception as exc:  # unreadable parquet or malformed state must fail loudly
            stale_forward = [
                {"ticker": "forward_summary", "reason": f"check_failed: {exc}"}
            ]
        if stale_forward:
            rows.append({
                "group": "forward_prices",
                "newest": "STALE",
                "age_days": "n/a",
                "status": "FAIL",
                "detail": "stale price series: " + format_stale_price_files(stale_forward),
                "enforced": True,
            })
            ok = False
        else:
            fingerprint_count = 0
            try:
                summary = json.loads(forward_summary.read_text(encoding="utf-8"))
                if isinstance(summary, dict):
                    fingerprint_count = len(summary.get("price_files") or {})
            except (OSError, json.JSONDecodeError):
                fingerprint_count = 0
            rows.append({
                "group": "forward_prices",
                "newest": "MATCH",
                "age_days": "0",
                "status": "OK",
                "detail": f"{fingerprint_count} price files match stored forward results",
                "enforced": True,
            })
    else:
        rows.append({
            "group": "forward_prices",
            "newest": "none",
            "age_days": "n/a",
            "status": "INFO",
            "detail": "no stored forward results (not enforced)",
            "enforced": False,
        })

    return rows, ok


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data", help="path to the data directory")
    parser.add_argument(
        "--max-staleness-days",
        type=int,
        default=None,
        help="override the 5 trading-day daily and 3 calendar-day BTC display limits",
    )
    parser.add_argument("--now", default=None, help="reference UTC time (ISO 8601), for tests")
    args = parser.parse_args(argv)

    now = _parse_now(args.now)
    try:
        rows, ok = check_freshness(args.data_dir, now=now, max_staleness_days=args.max_staleness_days)
    except FileNotFoundError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    print(f"{'group':<16} {'newest':<30} {'age_days':>10}  status")
    for row in rows:
        print(f"{row['group']:<16} {row['newest']:<30} {row['age_days']:>10}  {row['status']}")
    print()
    for row in rows:
        if row["group"] in ("daily_equities", "btc_5m", "forward_prices"):
            print(f"{row['group']}: {row['detail']}")
    if ok:
        print("PASS: required data is fresh")
        return 0
    print("FAIL: stale or missing required data")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
