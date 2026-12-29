"""Cost-assumption helpers for backtests.

The headline cost is 5 basis points per side of commission/fee plus 1 tick of
adverse slippage per fill. The optimistic view keeps the same slippage and
uses 2 basis points per side of commission/fee.
"""

from __future__ import annotations

from typing import Any

from .defaults import CURRENT_COST_BPS_SIDE, LOW_COST_BPS_SIDE

BPS_PER_SIDE = 10000.0
COST_SCENARIOS_BPS_SIDE = (CURRENT_COST_BPS_SIDE, LOW_COST_BPS_SIDE)


def cost_bps_side_from_fee_rate(fee_rate: float) -> float:
    return round(float(fee_rate) * BPS_PER_SIDE, 6)


def fee_rate_from_cost_bps_side(cost_bps_side: float) -> float:
    return float(cost_bps_side) / BPS_PER_SIDE


def cost_scenario_key(cost_bps_side: float) -> str:
    value = float(cost_bps_side)
    if value.is_integer():
        return str(int(value))
    return f"{value:g}"


def apply_cost_bps_side(spec: dict[str, Any], cost_bps_side: float) -> dict[str, Any]:
    """Return a copy of a validated spec with commission set in bp per side."""
    out = dict(spec)
    costs = dict(out.get("costs") or {})
    costs["fee_rate"] = fee_rate_from_cost_bps_side(cost_bps_side)
    costs["cost_bps_side"] = float(cost_bps_side)
    out["costs"] = costs
    return out
