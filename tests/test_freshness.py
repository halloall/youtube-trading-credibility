"""Offline tests for scripts/data/check_freshness.py with synthetic Parquet data."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "data" / "check_freshness.py"


def load_freshness():
    spec = importlib.util.spec_from_file_location("check_freshness", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def write_daily(data_dir: Path, dates: list[str], ticker: str = "AAA") -> None:
    path = data_dir / "daily" / f"ticker={ticker}" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame({"date": pd.to_datetime(dates), "close": [1.0] * len(dates)})
    df.to_parquet(path, index=False)


def write_intraday(data_dir: Path, interval: str, stamps: list[str], symbol: str = "BTC-USD") -> None:
    path = data_dir / "intraday" / f"interval={interval}" / f"symbol={symbol}" / "part.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    ts = pd.to_datetime(stamps, utc=True).as_unit("ms")
    df = pd.DataFrame({"timestamp": ts, "close": [1.0] * len(stamps)})
    df.to_parquet(path, index=False)


def make_data(tmp_path: Path, *, daily: list[str], btc5: list[str], btc1: list[str]) -> Path:
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "manifest.json").write_text(json.dumps({"schema": 1, "datasets": {}}))
    write_daily(data_dir, daily)
    write_intraday(data_dir, "5m", btc5)
    write_intraday(data_dir, "1m", btc1)
    return data_dir


def test_trading_days_across_weekend():
    cf = load_freshness()
    # Friday 2026-12-25 -> Monday 2026-12-28 counts only Monday.
    assert cf.trading_days_between(date(2026, 12, 25), date(2026, 12, 28)) == 1
    # Saturday -> Monday also counts only Monday.
    assert cf.trading_days_between(date(2026, 12, 26), date(2026, 12, 28)) == 1
    # Friday -> Sunday counts zero weekdays.
    assert cf.trading_days_between(date(2026, 12, 25), date(2026, 12, 27)) == 0
    # Same day counts zero.
    assert cf.trading_days_between(date(2026, 12, 28), date(2026, 12, 28)) == 0
    # Two full weeks: Mon 2026-12-14 -> Mon 2026-12-28 = 10 weekdays.
    assert cf.trading_days_between(date(2026, 12, 14), date(2026, 12, 28)) == 10


def test_fresh_data_passes(tmp_path):
    cf = load_freshness()
    data_dir = make_data(
        tmp_path,
        daily=["2026-12-24", "2026-12-28"],
        btc5=["2026-12-28 23:10:00+00:00", "2026-12-28 23:15:00+00:00"],
        btc1=["2026-12-28 23:20:00+00:00", "2026-12-28 23:21:00+00:00"],
    )
    now = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
    rows, ok = cf.check_freshness(data_dir, now=now)
    assert ok is True
    by_group = {row["group"]: row for row in rows}
    assert by_group["daily_equities"]["newest"] == "2026-12-28"
    assert by_group["daily_equities"]["age_days"] == "1"  # one weekday after Monday
    assert by_group["btc_5m"]["status"] == "OK"
    assert by_group["btc_5m"]["enforced"] is False
    assert by_group["btc_1m"]["status"] == "OK"


def test_stale_daily_fails(tmp_path):
    cf = load_freshness()
    data_dir = make_data(
        tmp_path,
        daily=["2026-12-24", "2026-12-28"],
        btc5=["2027-01-05 12:00:00+00:00"],
        btc1=["2027-01-05 12:00:00+00:00"],
    )
    # 2026-12-28 -> 2027-01-06 = 7 weekdays (Dec 29,30,31, Jan 1,4,5,6) > 5.
    now = datetime(2027, 1, 6, 12, 0, tzinfo=timezone.utc)
    rows, ok = cf.check_freshness(data_dir, now=now)
    assert ok is False
    by_group = {row["group"]: row for row in rows}
    assert by_group["daily_equities"]["age_days"] == "7"
    assert by_group["daily_equities"]["status"] == "FAIL"
    assert by_group["btc_5m"]["status"] == "OK"


def test_stale_btc_5m_is_reported_but_not_enforced(tmp_path):
    cf = load_freshness()
    data_dir = make_data(
        tmp_path,
        daily=["2026-12-28"],
        btc5=["2026-12-24 12:00:00+00:00"],
        btc1=["2026-12-28 23:21:00+00:00"],
    )
    now = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
    rows, ok = cf.check_freshness(data_dir, now=now)
    assert ok is True
    by_group = {row["group"]: row for row in rows}
    assert by_group["daily_equities"]["status"] == "OK"
    assert by_group["btc_5m"]["status"] == "OLD"
    assert by_group["btc_5m"]["enforced"] is False
    assert float(by_group["btc_5m"]["age_days"]) > 3
    assert "not enforced" in by_group["btc_5m"]["detail"]
    assert "manual" in by_group["btc_5m"]["detail"]


def test_cli_btc_5m_age_alone_does_not_fail(tmp_path):
    data_dir = make_data(
        tmp_path,
        daily=["2026-12-28"],
        btc5=["2026-12-24 12:00:00+00:00"],
        btc1=["2026-12-28 23:21:00+00:00"],
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--data-dir", str(data_dir), "--now", "2026-12-29T12:00:00Z"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "PASS" in result.stdout
    assert "btc_5m" in result.stdout
    assert "OLD" in result.stdout


def test_stale_forward_price_file_fails(tmp_path):
    cf = load_freshness()
    data_dir = make_data(
        tmp_path,
        daily=["2026-12-24", "2026-12-28"],
        btc5=["2026-12-28 23:10:00+00:00"],
        btc1=["2026-12-28 23:20:00+00:00"],
    )
    daily_path = data_dir / "daily" / "ticker=AAA" / "part.parquet"
    row_count = len(pd.read_parquet(daily_path))
    digest = hashlib.sha256(daily_path.read_bytes()).hexdigest()
    forward_dir = data_dir / "forward"
    forward_dir.mkdir(parents=True, exist_ok=True)
    (forward_dir / "summary.json").write_text(
        json.dumps(
            {
                "price_files": {
                    "AAA": {
                        "path": "data/daily/ticker=AAA/part.parquet",
                        "exists": True,
                        "rows": row_count,
                        "sha256": digest,
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    now = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)

    rows, ok = cf.check_freshness(data_dir, now=now)
    assert ok is True
    by_group = {row["group"]: row for row in rows}
    assert by_group["forward_prices"]["status"] == "OK"
    assert "1 price files match stored forward results" in by_group["forward_prices"]["detail"]

    changed = pd.read_parquet(daily_path)
    changed["close"] = [2.0] * len(changed)
    changed.to_parquet(daily_path, index=False)
    rows, ok = cf.check_freshness(data_dir, now=now)
    assert ok is False
    by_group = {row["group"]: row for row in rows}
    assert by_group["forward_prices"]["status"] == "FAIL"
    assert "AAA" in by_group["forward_prices"]["detail"]


def test_cli_override_flag(tmp_path):
    data_dir = make_data(
        tmp_path,
        daily=["2026-12-28"],
        btc5=["2026-12-24 12:00:00+00:00"],
        btc1=["2026-12-28 23:21:00+00:00"],
    )
    base = [sys.executable, str(SCRIPT), "--data-dir", str(data_dir), "--now", "2027-01-06T12:00:00Z"]
    stale = subprocess.run(base, capture_output=True, text=True)
    assert stale.returncode == 1
    assert "FAIL" in stale.stdout

    override = subprocess.run(base + ["--max-staleness-days", "30"], capture_output=True, text=True)
    assert override.returncode == 0
    assert "PASS" in override.stdout
