"""Order-block plan blocks: dynamic block-low stop and 3R next-open target.

Both blocks follow the stored Whitman Trading order-block rule:

* Stop: after a close under the block, sell at the next open.
* Target: after a close at least ``r_multiple`` times the planned risk above
  the buy price, sell at the next open.  Planned risk is the distance from
  the buy price down to the low of the block (short mirror: up to the high).

The block low/high is dynamic and comes from the ``order_block_retest`` signal
that opened the position.  Every field is explicit; this module has no
defaults and does not create a price stop that fills intrabar.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from . import order_block_retest as order_block_retest_block


def _require_choice(block: dict[str, Any], field: str, expected: str, prefix: str) -> None:
    value = block.get(field) if isinstance(block, dict) else None
    if value != expected:
        raise ValueError(f"{prefix}.{field} must be {expected!r}")


def _positive_number(block: dict[str, Any], field: str, prefix: str) -> float:
    value = block.get(field) if isinstance(block, dict) else None
    if (
        field not in block
        or isinstance(value, bool)
        or not isinstance(value, (int, float, np.integer, np.floating))
    ):
        raise ValueError(f"{prefix}.{field} must be a positive number")
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{prefix}.{field} must be a positive number")
    return number


def validate_order_block_low_stop(block: dict[str, Any], prefix: str = "stop") -> None:
    """Validate explicit fields for the dynamic block-low stop."""
    if not isinstance(block, dict):
        raise ValueError(f"{prefix} must be a mapping")
    _require_choice(block, "trigger", "close_through_block", prefix)
    _require_choice(block, "execution", "next_open", prefix)


def validate_order_block_r_target(block: dict[str, Any], prefix: str = "target") -> None:
    """Validate explicit fields for the R-multiple next-open target."""
    if not isinstance(block, dict):
        raise ValueError(f"{prefix} must be a mapping")
    _positive_number(block, "r_multiple", prefix)
    _require_choice(block, "trigger", "close_at_target", prefix)
    _require_choice(block, "execution", "next_open", prefix)


def _entry_block(ctx: dict[str, Any]) -> dict[str, Any] | None:
    spec = ctx.get("spec") or {}
    return next(
        (
            block
            for block in (spec.get("entry") or [])
            if isinstance(block, dict) and block.get("block") == "order_block_retest"
        ),
        None,
    )


def order_block_levels_at_signal(
    ctx: dict[str, Any], side: str, sig_bar: int
) -> tuple[float, float]:
    """Return the whole-candle block (low, high) attached to a signal bar."""
    entry = _entry_block(ctx)
    if entry is None:
        return float("nan"), float("nan")
    arrays = order_block_retest_block.order_block_retest_setup_arrays(entry, ctx, side)
    mask = arrays["mask"]
    if not (0 <= int(sig_bar) < len(mask)) or not bool(mask[int(sig_bar)]):
        return float("nan"), float("nan")
    return (
        float(arrays["block_low"][int(sig_bar)]),
        float(arrays["block_high"][int(sig_bar)]),
    )


def order_block_low_stop_price(
    block: dict[str, Any], ctx: dict[str, Any], side: str, sig_bar: int
) -> float:
    """Return the dynamic block-low (long) or block-high (short) stop level."""
    if side not in ("long", "short"):
        raise ValueError("side must be long or short")
    validate_order_block_low_stop(block)
    block_low, block_high = order_block_levels_at_signal(ctx, side, sig_bar)
    level = block_low if side == "long" else block_high
    return level if np.isfinite(level) else float("nan")


def order_block_r_target_price(
    block: dict[str, Any],
    side: str,
    entry_price: float,
    block_low: float,
    block_high: float,
) -> float:
    """Return the fixed R-multiple target set at entry from the dynamic block."""
    if side not in ("long", "short"):
        raise ValueError("side must be long or short")
    validate_order_block_r_target(block)
    r_multiple = float(block["r_multiple"])
    entry = float(entry_price)
    if not np.isfinite(entry) or entry <= 0:
        return float("nan")
    if side == "long":
        low = float(block_low)
        if not np.isfinite(low) or low <= 0 or entry <= low:
            return float("nan")
        return float(entry + r_multiple * (entry - low))
    high = float(block_high)
    if not np.isfinite(high) or high <= 0 or entry >= high:
        return float("nan")
    return float(entry - r_multiple * (high - entry))
