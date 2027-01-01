"""Absolute price-level blocks for the backtest engine.

The level and the stop/target prices are explicit numbers from the claim and
are used in the asset's own quote currency. No default price or buffer exists.
The entry triggers once on a fresh crossing/touch of the level, not on every
bar that remains beyond it.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def _level_price(block: dict[str, Any]) -> float:
    raw = block.get("price") if isinstance(block, dict) else None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError("price is required and must be a positive number")
    price = float(raw)
    if not math.isfinite(price) or price <= 0:
        raise ValueError("price is required and must be a positive number")
    return price


def validate_price_level(block: dict[str, Any], prefix: str = "block") -> float:
    """Validate a required positive absolute price and return it as float."""
    raw = block.get("price") if isinstance(block, dict) else None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"{prefix}.price is required and must be a positive number")
    price = float(raw)
    if not math.isfinite(price) or price <= 0:
        raise ValueError(f"{prefix}.price is required and must be a positive number")
    return price


def _entry_side(side: str) -> str:
    if side not in ("long", "short"):
        raise ValueError("side must be long or short")
    return side


def absolute_level_entry_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """True at the first fresh touch/cross of the fixed absolute price.

    Long: prior bar low is above the level and current bar low is at or below
    it (price falls to/touches the level). Short: prior bar high is below the
    level and current bar high is at or above it. Bar 0 never signals.
    """
    price = _level_price(block)
    side = _entry_side(side)
    n = int(ctx["n"])
    out = np.zeros(n, dtype=bool)
    if n < 2:
        return out
    high = np.asarray(ctx["high"], dtype=np.float64)
    low = np.asarray(ctx["low"], dtype=np.float64)
    if side == "long":
        out[1:] = (low[:-1] > price) & (low[1:] <= price)
    else:
        out[1:] = (high[:-1] < price) & (high[1:] >= price)
    return out


def absolute_level_stop_price(block: dict[str, Any], ctx: dict[str, Any], side: str) -> float:
    """Return the explicit absolute stop price."""
    return _level_price(block)


def absolute_level_target_price(block: dict[str, Any], ctx: dict[str, Any], side: str) -> float:
    """Return the explicit absolute target price."""
    return _level_price(block)


def validate_level_relation(
    entry_price: float,
    stop_price: float | None,
    target_price: float | None,
    side: str,
) -> None:
    """Validate long/short ordering of present absolute levels.

    Long requires stop < entry < target; short requires stop > entry > target.
    Missing stop or target is allowed. Side ``both`` skips the directional
    check because one level cannot be both above and below entry; other sides
    raise ValueError.
    """
    if side not in ("long", "short", "both"):
        raise ValueError("side must be long, short or both")
    if side == "both":
        return
    entry = float(entry_price)
    if stop_price is not None:
        stop = float(stop_price)
        if side == "long" and not stop < entry:
            raise ValueError("long stop must be below entry")
        if side == "short" and not stop > entry:
            raise ValueError("short stop must be above entry")
    if target_price is not None:
        target = float(target_price)
        if side == "long" and not target > entry:
            raise ValueError("long target must be above entry")
        if side == "short" and not target < entry:
            raise ValueError("short target must be below entry")
