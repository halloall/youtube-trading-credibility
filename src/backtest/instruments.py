"""Per-symbol instrument metadata: tick size, tick value and point value.

All values are exchange contract facts (not fitted parameters).  The repo's
stored plain ``ES`` daily series is Eversource Energy stock, and its plain
``CL`` daily series is Colgate-Palmolive stock; futures series are stored
under the Yahoo continuous symbols (``ES=F``, ``NQ``, ``MNQ=F``, ``MES=F``).
NQ is stored as ``NQ`` and ``NQ=F`` interchangeably for futures data.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class InstrumentSpec:
    """Contract metadata for one futures root or the default unit instrument."""

    symbol: str
    tick_size: float
    tick_value: float
    point_value: float
    asset_class: str = "future"


FUTURES_INSTRUMENTS: dict[str, InstrumentSpec] = {
    "NQ": InstrumentSpec("NQ", 0.25, 5.0, 20.0),
    "ES": InstrumentSpec("ES", 0.25, 12.5, 50.0),
    "MNQ": InstrumentSpec("MNQ", 0.25, 0.5, 2.0),
    "MES": InstrumentSpec("MES", 0.25, 1.25, 5.0),
}

UNIT_TICK_SIZE = 0.01
UNIT_TICK_VALUE = 0.01


def resolve_instrument(asset: str | None) -> InstrumentSpec:
    """Return real contract metadata for a stored asset symbol.

    Plain ``ES`` and ``CL`` keep the unit stock/ETF tick because the stored
    daily series under those tickers are equities, not futures.  Continuous
    futures tickers (``ES=F`` and friends) map to their futures contract.
    """
    raw = str(asset or "").strip().upper()
    if raw in ("NQ", "NQ=F"):
        return FUTURES_INSTRUMENTS["NQ"]
    if raw == "ES=F":
        return FUTURES_INSTRUMENTS["ES"]
    if raw in ("MNQ", "MNQ=F"):
        return FUTURES_INSTRUMENTS["MNQ"]
    if raw in ("MES", "MES=F"):
        return FUTURES_INSTRUMENTS["MES"]
    asset_class = "other"
    if raw == "GLD":
        asset_class = "etf"
    elif raw and raw not in ("BTC-USD", "ETH-USD") and not raw.endswith("-USD"):
        asset_class = "equity"
    return InstrumentSpec(raw or "UNIT", UNIT_TICK_SIZE, UNIT_TICK_VALUE, 1.0, asset_class)


def default_costs_for_asset(asset: str | None) -> dict[str, float]:
    """Return the default tick fields for a generated spec."""
    inst = resolve_instrument(asset)
    return {"tick_size": float(inst.tick_size), "tick_value": float(inst.tick_value)}
