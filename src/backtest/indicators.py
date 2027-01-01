"""Composable, causal indicator building blocks for the general backtest engine.

All array functions accept array-like inputs and return float64 numpy arrays.
Leading values that cannot be computed yet are NaN. No function reads future
bars: value at index i only uses inputs at indices <= i (HTF EMA maps completed
higher-timeframe buckets by their availability time).
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from . import defaults as dflt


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


def wma(values: Any, period: int) -> np.ndarray:
    """Linearly weighted moving average over the last `period` complete inputs."""
    x = _arr(values)
    p = _check_period(period)
    out = np.full(len(x), np.nan, dtype=np.float64)
    if len(x) < p:
        return out
    weights = np.arange(1, p + 1, dtype=np.float64)
    wsum = float(weights.sum())
    for i in range(p - 1, len(x)):
        win = x[i - p + 1 : i + 1]
        if np.all(np.isfinite(win)):
            out[i] = float(np.dot(win, weights) / wsum)
    return out


def hma(values: Any, period: int) -> np.ndarray:
    """Hull moving average: WMA(2 * WMA(period/2) - WMA(period), sqrt(period)).

    Uses the standard Hull formula with half = period // 2 and
    sqrt_period = round(sqrt(period)) (see defaults.HMA_HALF_DIVISOR and
    defaults.HMA_SQRT_ROUNDING). The period is required from the claim.
    """
    x = _arr(values)
    p = _check_period(period)
    if p < dflt.HMA_MIN_PERIOD:
        raise ValueError(f"HMA period must be >= {dflt.HMA_MIN_PERIOD}")
    half = max(1, p // dflt.HMA_HALF_DIVISOR)
    if dflt.HMA_SQRT_ROUNDING == "nearest":
        sqrt_p = max(1, int(round(math.sqrt(p))))
    else:
        sqrt_p = max(1, int(math.sqrt(p)))
    raw = 2.0 * wma(x, half) - wma(x, p)
    return wma(raw, sqrt_p)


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


def efficiency_ratio(close: Any, period: int = 20) -> np.ndarray:
    """Kaufman efficiency ratio: |close - close[p]| / sum(|close changes|, p)."""
    c = _arr(close)
    p = _check_period(period)
    n = len(c)
    out = np.full(n, np.nan, dtype=np.float64)
    if n <= p:
        return out
    delta = np.abs(np.diff(c))
    path = pd.Series(delta).rolling(p, min_periods=p).sum().to_numpy(dtype=np.float64)
    denom = path[p - 1 :]
    change = np.abs(c[p:] - c[:-p])
    with np.errstate(divide="ignore", invalid="ignore"):
        out[p:] = np.where(denom > 0, change / denom, np.nan)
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


def ma_series(close: Any, period: int, ma_type: str = "sma") -> np.ndarray:
    """Return a moving average: simple ('sma') or exponential ('ema')."""
    kind = str(ma_type or "sma").lower()
    if kind == "sma":
        return sma(close, period)
    if kind == "ema":
        return ema(close, period)
    raise ValueError("ma_type must be 'sma' or 'ema'")


def ma_cross_signal(
    close: Any,
    fast_period: int,
    slow_period: int,
    ma_type: str = "sma",
    direction: str = "bullish",
) -> np.ndarray:
    """Mask where the fast MA crosses the slow MA on the current close."""
    f = _check_period(fast_period, "fast_period")
    s = _check_period(slow_period, "slow_period")
    if f >= s:
        raise ValueError("fast_period must be smaller than slow_period")
    c = _arr(close)
    fast = ma_series(c, f, ma_type)
    slow = ma_series(c, s, ma_type)
    out = np.zeros(len(c), dtype=bool)
    if len(c) < 2:
        return out
    finite = np.isfinite(fast) & np.isfinite(slow)
    finite_prev = np.r_[False, finite[:-1]]
    fp = np.r_[np.nan, fast[:-1]]
    sp = np.r_[np.nan, slow[:-1]]
    if str(direction).lower() == "bullish":
        return finite & finite_prev & (fast > slow) & (fp <= sp)
    if str(direction).lower() == "bearish":
        return finite & finite_prev & (fast < slow) & (fp >= sp)
    raise ValueError("direction must be 'bullish' or 'bearish'")


def price_vs_ma_signal(
    close: Any,
    period: int,
    ma_type: str = "sma",
    relation: str = "above",
) -> np.ndarray:
    """Mask for price above/below a MA, or for a price/MA cross."""
    c = _arr(close)
    ma = ma_series(c, _check_period(period), ma_type)
    finite = np.isfinite(ma) & np.isfinite(c)
    rel = str(relation or "above").lower()
    if rel == "above":
        return finite & (c > ma)
    if rel == "below":
        return finite & (c < ma)
    if len(c) < 2:
        return np.zeros(len(c), dtype=bool)
    cp = np.r_[np.nan, c[:-1]]
    mp = np.r_[np.nan, ma[:-1]]
    both = finite & np.isfinite(cp) & np.isfinite(mp)
    if rel == "cross_above":
        return both & (c > ma) & (cp <= mp)
    if rel == "cross_below":
        return both & (c < ma) & (cp >= mp)
    raise ValueError("relation must be above, below, cross_above or cross_below")


def rsi_threshold_signal(
    close: Any, period: int = 14, op: str = "<", value: float = 30.0
) -> np.ndarray:
    """Mask for RSI above/below a numeric threshold."""
    r = rsi(close, period)
    finite = np.isfinite(r)
    out = np.zeros(len(r), dtype=bool)
    if op == ">":
        out = r > value
    elif op == ">=":
        out = r >= value
    elif op == "<":
        out = r < value
    elif op == "<=":
        out = r <= value
    else:
        raise ValueError("op must be >, >=, < or <=")
    return finite & out


def rsi_cross_signal(
    close: Any, period: int = 14, level: float = 30.0, direction: str = "bullish"
) -> np.ndarray:
    """Mask for RSI crossing above/below a level on the current close."""
    r = rsi(close, period)
    out = np.zeros(len(r), dtype=bool)
    if len(r) < 2:
        return out
    rp = np.r_[np.nan, r[:-1]]
    both = np.isfinite(r) & np.isfinite(rp)
    d = str(direction or "bullish").lower()
    if d == "bullish":
        return both & (rp <= level) & (r > level)
    if d == "bearish":
        return both & (rp >= level) & (r < level)
    raise ValueError("direction must be 'bullish' or 'bearish'")


def ema_ribbon_signal(
    close: Any, periods: list[int] | tuple[int, ...], direction: str = "bullish"
) -> np.ndarray:
    """Mask where fast-to-slow EMAs are stacked in order (bullish or bearish)."""
    ps = [int(p) for p in periods]
    if len(ps) < 2:
        raise ValueError("ema_ribbon needs at least two periods")
    if any(p < 1 for p in ps) or any(a >= b for a, b in zip(ps, ps[1:])):
        raise ValueError("ema_ribbon periods must be strictly increasing positive integers")
    c = _arr(close)
    values = [ema(c, p) for p in ps]
    finite = np.ones(len(c), dtype=bool)
    for v in values:
        finite &= np.isfinite(v)
    out = np.zeros(len(c), dtype=bool)
    d = str(direction or "bullish").lower()
    if d not in ("bullish", "bearish"):
        raise ValueError("direction must be 'bullish' or 'bearish'")
    for i in range(len(ps) - 1):
        if d == "bullish":
            out |= values[i] > values[i + 1]
        else:
            out |= values[i] < values[i + 1]
    # Require every adjacent pair to be aligned, not just one pair.
    aligned = np.ones(len(c), dtype=bool)
    for i in range(len(ps) - 1):
        if d == "bullish":
            aligned &= values[i] > values[i + 1]
        else:
            aligned &= values[i] < values[i + 1]
    return finite & aligned


def ema_filter_signal(
    close: Any, period: int = 200, relation: str = "above"
) -> np.ndarray:
    """Single-EMA filter: price above/below/crossing one EMA."""
    return price_vs_ma_signal(close, period, "ema", relation)


def swing_pivots(
    high: Any, low: Any, left: int = 2, right: int = 2
) -> tuple[np.ndarray, np.ndarray]:
    """Boolean masks of confirmed swing-high and swing-low pivot bars.

    A pivot is confirmed only after `right` later bars exist, so the masks are
    causal when used by `nearest_swing_levels`.
    """
    h, l = _arr(high), _arr(low)
    if len(h) != len(l):
        raise ValueError("high and low must have the same length")
    lb = _check_period(left, "left")
    rb = _check_period(right, "right")
    n = len(h)
    ph = np.zeros(n, dtype=bool)
    pl = np.zeros(n, dtype=bool)
    for i in range(lb, n - rb):
        left_h = h[i - lb : i]
        right_h = h[i + 1 : i + rb + 1]
        if np.all(np.isfinite(left_h)) and np.all(np.isfinite(right_h)) and np.isfinite(h[i]):
            if h[i] > np.max(left_h) and h[i] >= np.max(right_h):
                ph[i] = True
        left_l = l[i - lb : i]
        right_l = l[i + 1 : i + rb + 1]
        if np.all(np.isfinite(left_l)) and np.all(np.isfinite(right_l)) and np.isfinite(l[i]):
            if l[i] < np.min(left_l) and l[i] <= np.min(right_l):
                pl[i] = True
    return ph, pl


def nearest_swing_levels(
    high: Any,
    low: Any,
    lookback: int = 20,
    left: int = 2,
    right: int = 2,
) -> tuple[np.ndarray, np.ndarray]:
    """Causal nearest confirmed swing-low support and swing-high resistance.

    At bar i, uses the latest confirmed pivot on or before bar i - right whose
    distance from i is at most `lookback`. Returns (support, resistance); NaN
    before the first suitable pivot or after the lookback has expired.
    """
    h, l = _arr(high), _arr(low)
    lb = _check_period(lookback, "lookback")
    ph, pl = swing_pivots(h, l, left=left, right=right)
    n = len(h)
    support = np.full(n, np.nan, dtype=np.float64)
    resistance = np.full(n, np.nan, dtype=np.float64)
    last_hi = np.nan
    last_hi_idx = -10**9
    last_lo = np.nan
    last_lo_idx = -10**9
    for i in range(n):
        j = i - int(right)
        if j >= 0:
            if ph[j]:
                last_hi = h[j]
                last_hi_idx = j
            if pl[j]:
                last_lo = l[j]
                last_lo_idx = j
        if i - last_hi_idx <= lb and np.isfinite(last_hi):
            resistance[i] = last_hi
        if i - last_lo_idx <= lb and np.isfinite(last_lo):
            support[i] = last_lo
    return support, resistance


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


def parabolic_sar(
    high: Any, low: Any, step: float = 0.02, max_step: float = 0.2
) -> tuple[np.ndarray, np.ndarray]:
    """Standard Wilder Parabolic SAR. Returns (sar, trend) with trend +1 long / -1 short.

    Uses TradingView's default acceleration factor step 0.02 and maximum 0.2.
    SAR at bar i is computed from bars up to and including i (causal). A reversal
    on bar i sets SAR to the prior extreme point and flips the trend on the same bar.
    """
    h, l = _arr(high), _arr(low)
    if len(h) != len(l):
        raise ValueError("high and low must have the same length")
    n = len(h)
    sar = np.full(n, np.nan, dtype=np.float64)
    trend = np.zeros(n, dtype=np.int8)
    if n == 0:
        return sar, trend
    if n == 1:
        sar[0] = l[0] if np.isfinite(l[0]) else np.nan
        trend[0] = 1 if np.isfinite(l[0]) else 0
        return sar, trend
    s = float(step)
    smax = float(max_step)
    if not (np.isfinite(s) and s > 0 and np.isfinite(smax) and smax >= s):
        raise ValueError("step must be > 0 and max_step must be >= step")
    # Seed the initial trend from the first two closes-of-range proxies (high/low mids).
    t = 1 if (h[1] + l[1]) >= (h[0] + l[0]) else -1
    af = s
    if t == 1:
        ep = float(h[1]) if np.isfinite(h[1]) else float(h[0])
        cur = float(l[0]) if np.isfinite(l[0]) else float(l[1])
        if np.isfinite(l[1]):
            cur = min(cur, float(l[1]))
    else:
        ep = float(l[1]) if np.isfinite(l[1]) else float(l[0])
        cur = float(h[0]) if np.isfinite(h[0]) else float(h[1])
        if np.isfinite(h[1]):
            cur = max(cur, float(h[1]))
    sar[0] = cur
    trend[0] = t
    sar[1] = cur
    trend[1] = t
    for i in range(2, n):
        if not (np.isfinite(h[i]) and np.isfinite(l[i]) and np.isfinite(cur) and np.isfinite(ep)):
            sar[i] = cur
            trend[i] = t
            continue
        prev_cur = cur
        if t == 1:
            cur = prev_cur + af * (ep - prev_cur)
            # SAR cannot be above the prior two bars' lows.
            prior_low = float(np.nanmin(l[i - 2 : i]))
            if np.isfinite(prior_low):
                cur = min(cur, prior_low)
            if float(l[i]) < cur:
                # Reversal to short: SAR becomes the prior extreme high.
                t = -1
                cur = float(ep)
                ep = float(l[i])
                af = s
            else:
                if float(h[i]) > ep:
                    ep = float(h[i])
                    af = min(smax, af + s)
        else:
            cur = prev_cur + af * (ep - prev_cur)
            prior_high = float(np.nanmax(h[i - 2 : i]))
            if np.isfinite(prior_high):
                cur = max(cur, prior_high)
            if float(h[i]) > cur:
                # Reversal to long: SAR becomes the prior extreme low.
                t = 1
                cur = float(ep)
                ep = float(h[i])
                af = s
            else:
                if float(l[i]) < ep:
                    ep = float(l[i])
                    af = min(smax, af + s)
        sar[i] = cur
        trend[i] = t
    return sar, trend


def choppiness_index(high: Any, low: Any, close: Any, period: int = 15) -> np.ndarray:
    """Choppiness Index (Bill Dreiss), 0..100; first valid value at index `period - 1`.

    CI = 100 * log10(sum(TR, period) / (highest_high - lowest_low)) / log10(period).
    Uses true range and the rolling high/low over the same window, so only bars
    up to the current one are read.
    """
    h, l, c = _arr(high), _arr(low), _arr(close)
    p = _check_period(period)
    n = len(c)
    out = np.full(n, np.nan, dtype=np.float64)
    if p < 2 or n < p:
        return out
    tr = true_range(h, l, c)
    tr_sum = pd.Series(tr).rolling(p, min_periods=p).sum().to_numpy(dtype=np.float64)
    hi = pd.Series(h).rolling(p, min_periods=p).max().to_numpy(dtype=np.float64)
    lo = pd.Series(l).rolling(p, min_periods=p).min().to_numpy(dtype=np.float64)
    span = hi - lo
    valid = np.isfinite(tr_sum) & np.isfinite(span) & (span > 0) & (tr_sum > 0)
    out[valid] = 100.0 * np.log10(tr_sum[valid] / span[valid]) / np.log10(float(p))
    return np.clip(out, 0.0, 100.0)


def linreg_slope(values: Any, period: int = 3) -> np.ndarray:
    """Rolling linear-regression slope over the last `period` values.

    x is 0..period-1 within each window; slope = cov(x, y) / var(x). Only bars
    up to the current one are used, so the series is causal.
    """
    y = _arr(values)
    p = _check_period(period)
    out = np.full(len(y), np.nan, dtype=np.float64)
    if p < 2 or len(y) < p:
        return out
    x = np.arange(p, dtype=np.float64)
    x_centered = x - x.mean()
    denom = float(np.dot(x_centered, x_centered))
    for i in range(p - 1, len(y)):
        window = y[i - p + 1 : i + 1]
        if not np.all(np.isfinite(window)):
            continue
        out[i] = float(np.dot(x_centered, window - window.mean()) / denom)
    return out
