"""Binance public REST API (BTCUSDT klines). No API key needed."""

from __future__ import annotations

import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable

import pandas as pd
import requests

from ..retry import with_retries
from ..storage import normalize_intraday

# api.binance.com blocks some cloud regions; the public market-data mirror does not.
BASE_URLS = [
    "https://data-api.binance.vision",
    "https://api.binance.com",
]
PAGE_LIMIT = 1000
INTERVAL_MS = {"1m": 60_000, "2m": 120_000, "5m": 300_000, "15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


def _get_klines(
    base_url: str,
    symbol: str,
    interval: str,
    start_ms: int | None,
    limit: int,
    end_ms: int | None = None,
) -> list:
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    if start_ms is not None:
        params["startTime"] = int(start_ms)
    if end_ms is not None:
        params["endTime"] = int(end_ms)

    def job():
        resp = requests.get(f"{base_url}/api/v3/klines", params=params, timeout=30)
        if resp.status_code in (418, 429):
            retry_after = float(resp.headers.get("Retry-After", "10"))
            time.sleep(min(retry_after, 60))
            resp.raise_for_status()
        resp.raise_for_status()
        return resp.json()

    return with_retries(job, attempts=5, base_delay=1.5, what=f"binance {interval} startTime={start_ms}")


def _select_base_url(symbol: str, interval: str, start_ms: int) -> str:
    last_error: Exception | None = None
    for url in BASE_URLS:
        try:
            probe = _get_klines(url, symbol, interval, start_ms, 1)
            if isinstance(probe, list):
                return url
        except Exception as exc:  # noqa: BLE001
            last_error = exc
    raise RuntimeError(f"Binance unavailable on {BASE_URLS}: {last_error!r}")


def _fetch_range(
    base_url: str,
    symbol: str,
    interval: str,
    lo: int,
    hi: int,
    log: Callable[[str], None],
) -> list[list]:
    rows: list[list] = []
    cursor = lo
    while cursor <= hi:
        batch = _get_klines(base_url, symbol, interval, cursor, PAGE_LIMIT, end_ms=hi)
        if not isinstance(batch, list) or not batch:
            break
        rows.extend(batch)
        last_open = int(batch[-1][0])
        if len(batch) < PAGE_LIMIT:
            break
        next_cursor = last_open + 1
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return rows


def fetch_binance_klines(
    symbol: str,
    interval: str,
    *,
    start_ms: int | None = None,
    end_ms: int | None = None,
    workers: int = 8,
    symbol_label: str = "BTC-USD",
    log: Callable[[str], None] = print,
) -> pd.DataFrame:
    """Fetch klines in parallel time ranges. Incomplete (still open) bars are dropped."""
    if interval not in INTERVAL_MS:
        raise ValueError(f"unsupported interval {interval}")
    step = INTERVAL_MS[interval]
    now_ms = int(time.time() * 1000)
    lo_all = 0 if start_ms is None else int(start_ms)
    hi_all = now_ms if end_ms is None else min(int(end_ms), now_ms)
    if start_ms is not None and start_ms > hi_all:
        return pd.DataFrame()

    base_url = _select_base_url(symbol, interval, lo_all if start_ms is not None else 0)
    probe = _get_klines(base_url, symbol, interval, lo_all, 1, end_ms=hi_all)
    if not probe:
        return pd.DataFrame()
    first_open = int(probe[0][0])
    total_bars = (hi_all - first_open) // step + 1
    if start_ms is None:
        lo_all = first_open
    total_bars = max(1, (hi_all - lo_all) // step + 1)
    bars_per_worker = math.ceil(total_bars / max(1, workers))
    ranges = []
    for k in range(workers):
        lo = lo_all + k * bars_per_worker * step
        hi = min(hi_all, lo_all + (k + 1) * bars_per_worker * step - 1)
        if lo <= hi and lo <= hi_all:
            ranges.append((lo, hi))

    log(f"[binance {interval}] {total_bars} bars in {len(ranges)} ranges over {base_url}")
    rows: list[list] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_fetch_range, base_url, symbol, interval, lo, hi, log): (lo, hi)
            for lo, hi in ranges
        }
        for fut in as_completed(futures):
            lo, hi = futures[fut]
            try:
                part = fut.result()
            except Exception as exc:  # noqa: BLE001
                raise RuntimeError(f"Binance range {lo}..{hi} failed: {exc!r}") from exc
            rows.extend(part)
            log(f"[binance {interval}] range {pd.to_datetime(lo, unit='ms', utc=True)}.."
                f"{pd.to_datetime(hi, unit='ms', utc=True)} rows={len(part)}")

    if not rows:
        return pd.DataFrame()
    raw = pd.DataFrame(
        rows,
        columns=[
            "open_time", "open", "high", "low", "close", "volume", "close_time",
            "quote_volume", "trades", "taker_base", "taker_quote", "ignore",
        ],
    )
    raw = raw.drop_duplicates(subset=["open_time"]).sort_values("open_time")
    raw["open_time"] = raw["open_time"].astype("int64")
    # Drop bars that are still open (close time in the future).
    raw = raw[(raw["open_time"] + step) <= now_ms]
    df = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(raw["open_time"], unit="ms", utc=True),
            "open": raw["open"],
            "high": raw["high"],
            "low": raw["low"],
            "close": raw["close"],
            "volume": raw["volume"],
        }
    )
    out = normalize_intraday(df, symbol_label, integer_volume=False)
    log(f"[binance {interval}] fetched rows={len(out)}")
    return out
