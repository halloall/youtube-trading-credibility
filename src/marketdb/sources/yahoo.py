"""Yahoo Finance downloads through yfinance (daily, 5m, 1m)."""

from __future__ import annotations

from typing import Callable

import pandas as pd
import yfinance as yf

from ..retry import with_retries
from ..storage import normalize_daily, normalize_intraday


def _single_ticker_frame(raw: pd.DataFrame, ticker: str) -> pd.DataFrame | None:
    """Extract one ticker's columns from a yfinance frame (with or without MultiIndex)."""
    if raw is None or raw.empty:
        return None
    frame = raw
    if isinstance(frame.columns, pd.MultiIndex):
        level0 = frame.columns.get_level_values(0)
        level1 = frame.columns.get_level_values(1)
        if ticker in level0:
            frame = raw[ticker]
        elif ticker in level1:
            frame = raw.xs(ticker, axis=1, level=1)
        else:
            return None
        if isinstance(frame, pd.Series):
            return None
    frame = frame.dropna(how="all")
    if frame.empty:
        return None
    return frame


def fetch_daily_yahoo(
    tickers: list[str],
    *,
    period: str | None = "max",
    start: str | None = None,
    end: str | None = None,
    batch_size: int = 20,
    attempts: int = 3,
    log: Callable[[str], None] = print,
) -> tuple[dict[str, pd.DataFrame], list[str], list[str]]:
    """Download daily bars for many tickers. Returns (frames, failed, notes)."""
    frames: dict[str, pd.DataFrame] = {}
    failed: list[str] = []
    notes: list[str] = []
    tickers = list(dict.fromkeys(tickers))
    batches = [tickers[i : i + batch_size] for i in range(0, len(tickers), batch_size)]
    for n, batch in enumerate(batches, 1):
        kwargs = dict(
            tickers=batch if len(batch) > 1 else batch[0],
            interval="1d",
            auto_adjust=False,
            actions=False,
            group_by="ticker",
            threads=len(batch) > 1,
            progress=False,
        )
        if start is not None:
            kwargs["start"] = start
        else:
            kwargs["period"] = period or "max"
        if end is not None:
            kwargs["end"] = end

        def job():
            return yf.download(**kwargs)

        try:
            raw = with_retries(job, attempts=attempts, what=f"yahoo daily batch {n}/{len(batches)}", log=log)
        except Exception as exc:  # noqa: BLE001
            notes.append(f"daily batch {n} ({batch[0]}..{batch[-1]}) failed: {exc!r}")
            failed.extend(batch)
            log(f"[yahoo daily] batch {n}/{len(batches)} failed: {exc!r}")
            continue

        batch_ok = 0
        for ticker in batch:
            sub = _single_ticker_frame(raw, ticker)
            if sub is None:
                # Retry single ticker once before recording failure.
                try:
                    single_kwargs = dict(kwargs, tickers=ticker, threads=False, group_by="column")
                    single = with_retries(
                        lambda t=ticker, k=single_kwargs: yf.download(**k),
                        attempts=attempts,
                        what=f"yahoo daily {t}",
                        log=log,
                    )
                    sub = _single_ticker_frame(single, ticker)
                except Exception as exc:  # noqa: BLE001
                    notes.append(f"daily {ticker} failed: {exc!r}")
                    sub = None
            if sub is None or sub.empty:
                failed.append(ticker)
                continue
            try:
                df = normalize_daily(sub, ticker)
                if df.empty:
                    failed.append(ticker)
                    continue
                frames[ticker] = df
                batch_ok += 1
            except Exception as exc:  # noqa: BLE001
                notes.append(f"daily {ticker} normalise failed: {exc!r}")
                failed.append(ticker)
        log(f"[yahoo daily] batch {n}/{len(batches)}: ok={batch_ok}/{len(batch)} total_ok={len(frames)}")
    return frames, failed, notes


def fetch_intraday_yahoo(
    ticker: str,
    interval: str,
    *,
    period: str,
    integer_volume: bool,
    attempts: int = 3,
    log: Callable[[str], None] = print,
) -> pd.DataFrame | None:
    """Download one ticker's recent intraday bars from Yahoo and normalise to UTC."""
    kwargs = dict(
        tickers=ticker,
        period=period,
        interval=interval,
        auto_adjust=False,
        prepost=False,
        actions=False,
        group_by="column",
        threads=False,
        progress=False,
    )

    def job():
        return yf.download(**kwargs)

    raw = with_retries(job, attempts=attempts, what=f"yahoo {interval} {ticker}", log=log)
    sub = _single_ticker_frame(raw, ticker)
    if sub is None or sub.empty:
        return None
    sub = sub.copy()
    sub.index = pd.DatetimeIndex(sub.index)
    if sub.index.tz is None:
        raise ValueError(f"yahoo {ticker} {interval}: index has no timezone")
    sub.index = sub.index.tz_convert("UTC")
    sub.index.name = "timestamp"
    sub = sub.reset_index()
    rename = {"Adj Close": "adj_close"}
    sub = sub.rename(columns=rename)
    sub.columns = [str(c).lower().replace(" ", "_") for c in sub.columns]
    sub = sub[["timestamp", "open", "high", "low", "close", "volume"]]
    df = normalize_intraday(sub, ticker, integer_volume=integer_volume)
    return df if not df.empty else None
