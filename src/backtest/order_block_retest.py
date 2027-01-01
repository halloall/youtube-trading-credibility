"""Order-block retest entry block (whole-candle block, causal).

The rule follows the stored Whitman Trading post: a confirmed swing high/low is
broken by a close, the block is the last opposing candle within ``lookback``
bars before the break, and the first valid return within
``invalidation_bars`` bars signals an entry at that bar's close.  A close
through the block skips that day but does not invalidate the block.  A newer
break replaces an older block.  All numeric fields are required; this module
has no defaults.
"""

from __future__ import annotations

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


def validate_order_block_retest(block: dict[str, Any], prefix: str = "entry") -> None:
    """Validate the explicit numeric fields for an order-block retest block."""
    for field in ("swing_bars", "lookback", "invalidation_bars"):
        try:
            _positive_int(block, field)
        except ValueError as exc:
            raise ValueError(f"{prefix}.{field} must be a positive integer") from exc


def _swing_masks(
    high: np.ndarray, low: np.ndarray, swing_bars: int
) -> tuple[np.ndarray, np.ndarray]:
    n = len(high)
    swing_high = np.zeros(n, dtype=bool)
    swing_low = np.zeros(n, dtype=bool)
    if n < 2 * swing_bars + 1:
        return swing_high, swing_low
    for s in range(swing_bars, n - swing_bars):
        left_h = high[s - swing_bars : s]
        right_h = high[s + 1 : s + swing_bars + 1]
        if (
            np.isfinite(high[s])
            and np.all(np.isfinite(left_h))
            and np.all(np.isfinite(right_h))
            and high[s] >= float(np.max(left_h))
            and high[s] >= float(np.max(right_h))
        ):
            swing_high[s] = True
        left_l = low[s - swing_bars : s]
        right_l = low[s + 1 : s + swing_bars + 1]
        if (
            np.isfinite(low[s])
            and np.all(np.isfinite(left_l))
            and np.all(np.isfinite(right_l))
            and low[s] <= float(np.min(left_l))
            and low[s] <= float(np.min(right_l))
        ):
            swing_low[s] = True
    return swing_high, swing_low


def _last_opposing_candle(
    open_: np.ndarray, close: np.ndarray, start: int, end: int, side: str
) -> int | None:
    """Return the newest opposing candle index in [start, end] (inclusive)."""
    for b in range(end, start - 1, -1):
        if not (np.isfinite(open_[b]) and np.isfinite(close[b])):
            continue
        if side == "long" and close[b] < open_[b]:
            return b
        if side == "short" and close[b] > open_[b]:
            return b
    return None


def order_block_retest_setup_arrays(
    block: dict[str, Any], ctx: dict[str, Any], side: str
) -> dict[str, np.ndarray]:
    """Return causal entry mask and the whole-candle block bounds per signal.

    ``block_low`` and ``block_high`` are filled only on bars that signal an
    entry.  The entry block itself does not consume them, but order-block plan
    stop/target blocks use them to keep the planned risk tied to the signal's
    block instead of to a later block.
    """
    if side not in ("long", "short"):
        raise ValueError("side must be long or short")
    validate_order_block_retest(block)
    swing_bars = int(block["swing_bars"])
    lookback = int(block["lookback"])
    invalidation_bars = int(block["invalidation_bars"])

    open_ = np.asarray(ctx["open"], dtype=np.float64)
    high = np.asarray(ctx["high"], dtype=np.float64)
    low = np.asarray(ctx["low"], dtype=np.float64)
    close = np.asarray(ctx["close"], dtype=np.float64)
    n = int(ctx.get("n", len(close)))
    cache = ctx.setdefault("_order_block_retest_cache", {})
    cache_key = (side, swing_bars, lookback, invalidation_bars)
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    out = {
        "mask": np.zeros(n, dtype=bool),
        "block_low": np.full(n, np.nan, dtype=np.float64),
        "block_high": np.full(n, np.nan, dtype=np.float64),
    }
    if n == 0 or len(close) < n:
        cache[cache_key] = out
        return out

    swing_high, swing_low = _swing_masks(high, low, swing_bars)
    pivot_mask = swing_high if side == "long" else swing_low

    # Each swing pivot is eligible for a breakout on the first bar strictly
    # after its confirmation bar (i > s + swing_bars).
    pending: list[int] = []
    active: dict[str, Any] | None = None

    for i in range(n):
        eligible = i - swing_bars - 1
        if eligible >= swing_bars and eligible < n and pivot_mask[eligible]:
            pending.append(eligible)

        # Find first closes through any unbroken confirmed swing pivot.
        broken: list[int] = []
        for s in pending:
            level = high[s] if side == "long" else low[s]
            if not np.isfinite(level) or not np.isfinite(close[i]):
                continue
            if (side == "long" and close[i] > level) or (
                side == "short" and close[i] < level
            ):
                broken.append(s)
        if broken:
            for s in broken:
                pending.remove(s)
            # A newer break replaces an older block; use the newest pivot
            # broken on this bar when several break together.
            s = max(broken)
            b = _last_opposing_candle(
                open_, close, max(0, i - lookback), i - 1, side
            )
            active = None
            if b is not None:
                active = {
                    "break_bar": i,
                    "block_low": float(low[b]),
                    "block_high": float(high[b]),
                }
            continue

        if active is None:
            continue
        if i > int(active["break_bar"]) + invalidation_bars:
            active = None
            continue
        if i <= int(active["break_bar"]):
            continue

        block_low = float(active["block_low"])
        block_high = float(active["block_high"])
        if side == "long":
            touches = low[i] <= block_high and high[i] >= block_low
            not_through = close[i] >= block_low
        else:
            touches = high[i] >= block_low and low[i] <= block_high
            not_through = close[i] <= block_high
        if touches and not_through:
            out["mask"][i] = True
            out["block_low"][i] = block_low
            out["block_high"][i] = block_high
            active = None

    cache[cache_key] = out
    return out


def order_block_retest_mask(
    block: dict[str, Any], ctx: dict[str, Any], side: str
) -> np.ndarray:
    """Return the causal entry mask for an order-block retest setup."""
    return order_block_retest_setup_arrays(block, ctx, side)["mask"]
