"""Composable, causal indicator building blocks for the general backtest engine.

All array functions accept array-like inputs and return float64 numpy arrays.
Leading values that cannot be computed yet are NaN. No function reads future
bars: value at index i only uses inputs at indices <= i (HTF EMA maps completed
higher-timeframe buckets by their availability time).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _arr(values: Any) -> np.ndarray:
    return np.asarray(values, dtype=np.float64)


def _check_period(period: int, name: str = "period") -> int:
    if isinstance(period, bool) or not isinstance(period, (int, np.integer)) or period < 1:
        raise ValueError(f"{name} must be a positive integer")
    return int(period)


def _rolling_extreme(values: np.ndarray, period: int, kind: str) -> np.ndarray:
    s = pd.Series(_arr(values))
    if kind == "min":
        return s.rolling(period, min_periods=period).min().to_numpy(dtype=np.float64)
    return s.rolling(period, min_periods=period).max().to_numpy(dtype=np.float64)


def sma(values: Any, period: int) -> np.ndarray:
    """Simple moving average over the last `period` complete inputs."""
    x = _arr(values)
    p = _check_period(period)
    out = np.full(len(x), np.nan, dtype=np.float64)
    if len(x) < p:
        return out
    if p == 1:
        return x.copy()
    valid = np.isfinite(x)
    cs = np.concatenate(([0.0], np.cumsum(np.where(valid, x, 0.0))))
    counts = np.concatenate(([0], np.cumsum(valid)))
    sums = cs[p:] - cs[:-p]
    cnt = counts[p:] - counts[:-p]
    ok = cnt == p
    out[p - 1 :][ok] = sums[ok] / p
    return out


def ema(values: Any, period: int) -> np.ndarray:
    """EMA seeded with the SMA of the first `period` values (TA-Lib style)."""
    x = _arr(values)
    p = _check_period(period)
    out = np.full(len(x), np.nan, dtype=np.float64)
    if len(x) < p:
        return out
    if p == 1:
        return x.copy()
    out[p - 1] = float(np.mean(x[:p]))
    alpha = 2.0 / (p + 1.0)
    for i in range(p, len(x)):
        out[i] = alpha * x[i] + (1.0 - alpha) * out[i - 1]
    return out


def macd(
    close: Any, fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Standard MACD: returns (macd_line, signal_line, histogram)."""
    c = _arr(close)
    f = _check_period(fast, "fast")
    s = _check_period(slow, "slow")
    sig_p = _check_period(signal, "signal")
    if f >= s:
        raise ValueError("fast must be smaller than slow")
    n = len(c)
    line = ema(c, f) - ema(c, s)
    sig = np.full(n, np.nan, dtype=np.float64)
    start = s - 1
    if n - start >= sig_p:
        sig[start:] = ema(line[start:], sig_p)
    hist = line - sig
    return line, sig, hist


def true_range(high: Any, low: Any, close: Any) -> np.ndarray:
    """True range per bar; first bar uses high - low."""
    h, l, c = _arr(high), _arr(low), _arr(close)
    if not (len(h) == len(l) == len(c)):
        raise ValueError("high, low and close must have the same length")
    n = len(c)
    tr = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return tr
    tr[0] = h[0] - l[0]
    if n > 1:
        prev_close = c[:-1]
        tr[1:] = np.maximum(
            h[1:] - l[1:],
            np.maximum(np.abs(h[1:] - prev_close), np.abs(l[1:] - prev_close)),
        )
    return tr


def atr(
    high: Any, low: Any, close: Any, period: int = 14, method: str = "sma"
) -> np.ndarray:
    """Average true range.

    method="sma" (default, matching the repo's existing cost/stop convention and
    the video's description of a 14-day average daily range); method="wilder"
    uses Wilder's RMA seeded with the mean of the first `period` true ranges.
    """
    p = _check_period(period)
    tr = true_range(high, low, close)
    n = len(tr)
    if method == "sma":
        return sma(tr, p)
    if method != "wilder":
        raise ValueError("atr method must be 'sma' or 'wilder'")
    out = np.full(n, np.nan, dtype=np.float64)
    if n < p:
        return out
    out[p - 1] = float(np.mean(tr[:p]))
    for i in range(p, n):
        out[i] = (out[i - 1] * (p - 1) + tr[i]) / p
    return out


def rsi(close: Any, period: int = 14) -> np.ndarray:
    """Wilder RSI. First valid value is at index `period`."""
    c = _arr(close)
    p = _check_period(period)
    n = len(c)
    out = np.full(n, np.nan, dtype=np.float64)
    if n <= p:
        return out
    delta = np.diff(c)
    gains = np.maximum(delta, 0.0)
    losses = np.maximum(-delta, 0.0)
    avg_gain = float(np.mean(gains[:p]))
    avg_loss = float(np.mean(losses[:p]))
    if avg_gain == 0.0 and avg_loss == 0.0:
        out[p] = 50.0
    elif avg_loss == 0.0:
        out[p] = 100.0
    elif avg_gain == 0.0:
        out[p] = 0.0
    else:
        out[p] = 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    for i in range(p, n - 1):
        avg_gain = (avg_gain * (p - 1) + gains[i]) / p
        avg_loss = (avg_loss * (p - 1) + losses[i]) / p
        if avg_gain == 0.0 and avg_loss == 0.0:
            out[i + 1] = 50.0
        elif avg_loss == 0.0:
            out[i + 1] = 100.0
        elif avg_gain == 0.0:
            out[i + 1] = 0.0
        else:
            out[i + 1] = 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    return out


def stoch_rsi(
    close: Any,
    rsi_period: int = 14,
    stoch_period: int = 14,
    k_period: int = 3,
    d_period: int = 3,
) -> tuple[np.ndarray, np.ndarray]:
    """Stochastic RSI oscillator: returns (%K, %D), both 0..100.

    Raw stochastic = 100 * (RSI - lowest RSI) / (highest RSI - lowest RSI) over
    `stoch_period`; %K = SMA(raw, k_period); %D = SMA(%K, d_period). If the RSI
    range is zero, raw is set to 0.0.
    """
    rp = _check_period(rsi_period, "rsi_period")
    sp = _check_period(stoch_period, "stoch_period")
    kp = _check_period(k_period, "k_period")
    dp = _check_period(d_period, "d_period")
    r = rsi(close, rp)
    n = len(r)
    raw = np.full(n, np.nan, dtype=np.float64)
    lo = _rolling_extreme(r, sp, "min")
    hi = _rolling_extreme(r, sp, "max")
    valid = np.isfinite(r) & np.isfinite(lo) & np.isfinite(hi)
    denom = hi - lo
    with np.errstate(divide="ignore", invalid="ignore"):
        raw[valid & (denom > 0)] = 100.0 * (r[valid & (denom > 0)] - lo[valid & (denom > 0)]) / denom[valid & (denom > 0)]
    raw[valid & (denom == 0)] = 0.0
    k = sma(raw, kp)
    d = sma(k, dp)
    return k, d


def _wilder_smooth(values: np.ndarray, period: int) -> np.ndarray:
    x = _arr(values)
    out = np.full(len(x), np.nan, dtype=np.float64)
    if len(x) < period:
        return out
    out[period - 1] = float(np.mean(x[:period]))
    for i in range(period, len(x)):
        out[i] = (out[i - 1] * (period - 1) + x[i]) / period
    return out


def adx(high: Any, low: Any, close: Any, period: int = 14) -> np.ndarray:
    """Wilder's Average Directional Index (standard ADX, 0..100).

    First valid value is at index 2*period - 2 (index 26 for period 14).
    """
    h, l, c = _arr(high), _arr(low), _arr(close)
    p = _check_period(period)
    n = len(c)
    out = np.full(n, np.nan, dtype=np.float64)
    if n < 2 * p - 1:
        return out
    tr = true_range(h, l, c)
    plus_dm = np.zeros(n, dtype=np.float64)
    minus_dm = np.zeros(n, dtype=np.float64)
    up = h[1:] - h[:-1]
    down = l[:-1] - l[1:]
    plus_dm[1:] = np.where((up > down) & (up > 0.0), up, 0.0)
    minus_dm[1:] = np.where((down > up) & (down > 0.0), down, 0.0)
    tr_s = _wilder_smooth(tr, p)
    plus_s = _wilder_smooth(plus_dm, p)
    minus_s = _wilder_smooth(minus_dm, p)
    with np.errstate(divide="ignore", invalid="ignore"):
        plus_di = np.where(tr_s > 0, 100.0 * plus_s / tr_s, np.nan)
        minus_di = np.where(tr_s > 0, 100.0 * minus_s / tr_s, np.nan)
        denom = plus_di + minus_di
        dx = np.where(
            np.isfinite(denom) & (denom > 0),
            100.0 * np.abs(plus_di - minus_di) / denom,
            np.where(np.isfinite(denom), 0.0, np.nan),
        )
    dx_s = _wilder_smooth(dx[p - 1 :], p)
    out[p - 1 :] = dx_s
    return out


def swing_high(high: Any, lookback: int, include_current: bool = True) -> np.ndarray:
    """Rolling highest high over `lookback` bars.

    include_current=False uses the previous `lookback` bars only (known before
    the current bar's high is complete).
    """
    p = _check_period(lookback, "lookback")
    h = _arr(high)
    if not include_current:
        prev = np.full(len(h), np.nan, dtype=np.float64)
        if len(h) > 1:
            prev[1:] = h[:-1]
        h = prev
    return _rolling_extreme(h, p, "max")


def swing_low(low: Any, lookback: int, include_current: bool = True) -> np.ndarray:
    """Rolling lowest low over `lookback` bars (see swing_high)."""
    p = _check_period(lookback, "lookback")
    l = _arr(low)
    if not include_current:
        prev = np.full(len(l), np.nan, dtype=np.float64)
        if len(l) > 1:
            prev[1:] = l[:-1]
        l = prev
    return _rolling_extreme(l, p, "min")


def volume_sma(volume: Any, period: int = 20) -> np.ndarray:
    """Simple moving average of volume."""
    return sma(volume, period)


def htf_ema(
    index: Any,
    close: Any,
    timeframe: str = "4h",
    period: int = 200,
    bar_delta: Any | None = None,
) -> np.ndarray:
    """Higher-timeframe EMA aligned causally to lower-timeframe bars.

    Higher-timeframe bars are left-labelled/left-closed buckets (UTC epoch).
    A bucket with start t is complete at t + timeframe. The lower-timeframe bar
    at index timestamp t with duration `bar_delta` closes at t + bar_delta; it
    receives the EMA of the last bucket completed at or before its close.
    """
    timestamps = pd.DatetimeIndex(index)
    if timestamps.tz is None:
        timestamps = timestamps.tz_localize("UTC")
    else:
        timestamps = timestamps.tz_convert("UTC")
    x = _arr(close)
    if len(timestamps) != len(x):
        raise ValueError("index and close must have the same length")
    if len(x) == 0:
        return np.array([], dtype=np.float64)
    bucket_delta = pd.Timedelta(timeframe)
    if bar_delta is None:
        if len(timestamps) >= 2:
            ns = np.diff(timestamps.asi8)
            delta_ns = int(np.median(ns))
            bar_delta = pd.Timedelta(delta_ns, unit="ns")
        else:
            bar_delta = bucket_delta
    else:
        bar_delta = pd.Timedelta(bar_delta)
    series = pd.Series(x, index=timestamps)
    htf_close = (
        series.resample(timeframe, label="left", closed="left", origin="epoch")
        .last()
        .dropna()
    )
    if len(htf_close) == 0:
        return np.full(len(x), np.nan, dtype=np.float64)
    htf_values = ema(htf_close.to_numpy(dtype=np.float64), period)
    available = htf_close.index + bucket_delta
    aligned = pd.Series(htf_values, index=available).reindex(
        timestamps + bar_delta, method="ffill"
    )
    return aligned.to_numpy(dtype=np.float64)
