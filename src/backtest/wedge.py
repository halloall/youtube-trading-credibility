"""Causal wedge breakout, structural stop and measured-move target blocks.

The block follows the stored ChartMini wedge guide: reaction highs and lows
inside a 15-to-50-candle compression define converging trendlines that slope
in the same direction; a close fully outside the boundary triggers the entry.
A falling wedge breaks upward (long) and a rising wedge breaks downward
(short).  The stop is beyond the last internal reaction extreme or the
breakout bar extreme, and the measured-move target adds (long) or subtracts
(short) the base height from the breakout close.  Every numeric input is
required in the spec; this module has no defaults.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def _positive_int(block: dict[str, Any], field: str) -> int:
    value = block.get(field)
    if (
        field not in block
        or isinstance(value, bool)
        or not isinstance(value, (int, np.integer))
        or int(value) < 1
    ):
        raise ValueError(f"{field} must be a positive integer")
    return int(value)


def _positive_number(block: dict[str, Any], field: str) -> float:
    value = block.get(field)
    if (
        field not in block
        or isinstance(value, bool)
        or not isinstance(value, (int, float, np.integer, np.floating))
    ):
        raise ValueError(f"{field} must be a positive number")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{field} must be a positive number")
    return number


def validate_wedge_breakout(block: dict[str, Any], prefix: str = "entry") -> None:
    """Validate the explicit numeric fields for a wedge breakout block."""
    try:
        min_bars = _positive_int(block, "min_bars")
        max_bars = _positive_int(block, "max_bars")
        min_touches = _positive_int(block, "min_touches")
        _positive_number(block, "min_reward_risk")
    except ValueError as exc:
        raise ValueError(f"{prefix}.{exc}") from exc
    if min_bars < 2:
        raise ValueError(f"{prefix}.min_bars must be at least 2")
    if max_bars < min_bars:
        raise ValueError(f"{prefix}.max_bars must be >= min_bars")
    if min_touches < 2:
        raise ValueError(f"{prefix}.min_touches must be at least 2")


def _params(block: dict[str, Any]) -> tuple[int, int, int, float]:
    validate_wedge_breakout(block)
    return (
        int(block["min_bars"]),
        int(block["max_bars"]),
        int(block["min_touches"]),
        float(block["min_reward_risk"]),
    )


def _line_value(value: float, slope: float, base_index: int, index: int) -> float:
    return value + slope * float(index - base_index)


def _reaction_points(high: np.ndarray, low: np.ndarray, start: int, end: int) -> tuple[list[int], list[int]]:
    """Return interior strict reaction-high and reaction-low indices in [start, end]."""
    highs: list[int] = []
    lows: list[int] = []
    for j in range(start + 1, end - 1):
        if not (
            np.isfinite(high[j - 1])
            and np.isfinite(high[j])
            and np.isfinite(high[j + 1])
        ):
            continue
        if high[j] > high[j - 1] and high[j] > high[j + 1]:
            highs.append(j)
        if low[j] < low[j - 1] and low[j] < low[j + 1]:
            lows.append(j)
    return highs, lows


def _touches_high(high: np.ndarray, low: np.ndarray, points: list[int], first: int, slope: float) -> int:
    count = 0
    for p in points:
        line = _line_value(float(high[first]), slope, first, p)
        bar_range = float(high[p] - low[p])
        if abs(float(high[p]) - line) <= max(bar_range, 1e-12):
            count += 1
    return count


def _touches_low(high: np.ndarray, low: np.ndarray, points: list[int], first: int, slope: float) -> int:
    count = 0
    for p in points:
        line = _line_value(float(low[first]), slope, first, p)
        bar_range = float(high[p] - low[p])
        if abs(float(low[p]) - line) <= max(bar_range, 1e-12):
            count += 1
    return count


def wedge_signal_arrays(block: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    """Build and cache causal per-bar wedge signal arrays."""
    params = _params(block)
    cache = ctx.setdefault("_wedge_cache", {})
    if params in cache:
        return cache[params]
    min_bars, max_bars, min_touches, min_reward_risk = params
    open_ = np.asarray(ctx["open"], dtype=np.float64)
    high = np.asarray(ctx["high"], dtype=np.float64)
    low = np.asarray(ctx["low"], dtype=np.float64)
    close = np.asarray(ctx["close"], dtype=np.float64)
    n = int(ctx.get("n", len(close)))

    out: dict[str, Any] = {
        "long": np.zeros(n, dtype=bool),
        "short": np.zeros(n, dtype=bool),
        "base_height": np.full(n, np.nan, dtype=np.float64),
        "stop_long": np.full(n, np.nan, dtype=np.float64),
        "stop_short": np.full(n, np.nan, dtype=np.float64),
        "target_long": np.full(n, np.nan, dtype=np.float64),
        "target_short": np.full(n, np.nan, dtype=np.float64),
        "breakout_close": np.full(n, np.nan, dtype=np.float64),
    }
    if n == 0 or len(close) < n:
        cache[params] = out
        return out

    for i in range(1, n):
        if not np.isfinite(close[i]) or not np.isfinite(close[i - 1]):
            continue
        for length in range(max_bars, min_bars - 1, -1):
            start = i - length
            if start < 0:
                continue
            end = i  # pattern bars are [start, i - 1]
            if end - start < 3:
                continue
            high_points, low_points = _reaction_points(high, low, start, end)
            if len(high_points) < min_touches or len(low_points) < min_touches:
                continue
            h_first, h_last = high_points[0], high_points[-1]
            l_first, l_last = low_points[0], low_points[-1]
            if h_last <= h_first or l_last <= l_first:
                continue
            h_span = float(h_last - h_first)
            l_span = float(l_last - l_first)
            h1, h2 = float(high[h_first]), float(high[h_last])
            l1, l2 = float(low[l_first]), float(low[l_last])
            if not all(np.isfinite(v) and v > 0 for v in (h1, h2, l1, l2)):
                continue
            upper_slope = (h2 - h1) / h_span
            lower_slope = (l2 - l1) / l_span
            if upper_slope < lower_slope:
                if upper_slope > 0 and lower_slope > 0:
                    wedge_type = "rising"
                elif upper_slope < 0 and lower_slope < 0:
                    wedge_type = "falling"
                else:
                    continue
            else:
                continue
            if _touches_high(high, low, high_points, h_first, upper_slope) < min_touches:
                continue
            if _touches_low(high, low, low_points, l_first, lower_slope) < min_touches:
                continue
            upper_prev = _line_value(h2, upper_slope, h_last, i - 1)
            lower_prev = _line_value(l2, lower_slope, l_last, i - 1)
            upper_now = _line_value(h2, upper_slope, h_last, i)
            lower_now = _line_value(l2, lower_slope, l_last, i)
            if upper_prev <= lower_prev or upper_now <= lower_now:
                continue
            if upper_now <= 0 or lower_now <= 0:
                continue
            base_height = float(np.nanmax(high[start:end]) - np.nanmin(low[start:end]))
            if not np.isfinite(base_height) or base_height <= 0:
                continue
            if wedge_type == "falling":
                if not (close[i] > upper_now and close[i - 1] <= upper_prev):
                    continue
                stop = min(float(low[l_last]), float(low[i]))
                risk = float(close[i] - stop)
                if not np.isfinite(risk) or risk <= 0:
                    continue
                if base_height + 1e-12 < min_reward_risk * risk:
                    continue
                out["long"][i] = True
                out["base_height"][i] = base_height
                out["stop_long"][i] = stop
                out["target_long"][i] = float(close[i] + base_height)
                out["breakout_close"][i] = float(close[i])
                break
            else:
                if not (close[i] < lower_now and close[i - 1] >= lower_prev):
                    continue
                stop = max(float(high[h_last]), float(high[i]))
                risk = float(stop - close[i])
                if not np.isfinite(risk) or risk <= 0:
                    continue
                if base_height + 1e-12 < min_reward_risk * risk:
                    continue
                out["short"][i] = True
                out["base_height"][i] = base_height
                out["stop_short"][i] = stop
                out["target_short"][i] = float(close[i] - base_height)
                out["breakout_close"][i] = float(close[i])
                break
    cache[params] = out
    return out


def wedge_entry_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """Return the causal long or short wedge breakout mask."""
    if side not in ("long", "short"):
        raise ValueError("side must be long or short")
    arrays = wedge_signal_arrays(block, ctx)
    return np.asarray(arrays[side], dtype=bool).copy()


def wedge_stop_price(block: dict[str, Any], ctx: dict[str, Any], side: str, sig_bar: int) -> float:
    """Return the structural stop stored at a wedge signal bar."""
    arrays = wedge_signal_arrays(block, ctx)
    key = "stop_long" if side == "long" else "stop_short"
    return float(arrays[key][int(sig_bar)])


def wedge_target_price(block: dict[str, Any], ctx: dict[str, Any], side: str, sig_bar: int) -> float:
    """Return the measured-move target stored at a wedge signal bar."""
    arrays = wedge_signal_arrays(block, ctx)
    key = "target_long" if side == "long" else "target_short"
    return float(arrays[key][int(sig_bar)])
