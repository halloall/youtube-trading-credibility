"""Per-symbol instrument metadata: tick size, tick value and point value.

All values are exchange contract facts (not fitted parameters).  The repo's
stored plain ``ES`` daily series is Eversource Energy stock, and its plain
``CL`` daily series is Colgate-Palmolive stock; futures series are stored
under the Yahoo continuous symbols (``ES=F``, ``NQ``, ``MNQ=F``, ``MES=F``).
NQ is stored as ``NQ`` and ``NQ=F`` interchangeably for futures data.

Stored continuous contracts use the collision-free ``=F`` suffix for every
root that shares letters with a stock ticker (CL, ES, YM, GC, SI, HG, NG, ZB,
ZN, 6E, 6J).  A plain root label is a stock label, never a futures contract.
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
    "CL": InstrumentSpec("CL", 0.01, 10.0, 1000.0),
    "YM": InstrumentSpec("YM", 1.0, 5.0, 5.0),
    "GC": InstrumentSpec("GC", 0.10, 10.0, 100.0),
    "SI": InstrumentSpec("SI", 0.005, 25.0, 5000.0),
    "HG": InstrumentSpec("HG", 0.0005, 12.5, 25000.0),
    "NG": InstrumentSpec("NG", 0.001, 10.0, 10000.0),
    "ZB": InstrumentSpec("ZB", 0.03125, 31.25, 1000.0),
    "ZN": InstrumentSpec("ZN", 0.015625, 15.625, 1000.0),
    "6E": InstrumentSpec("6E", 0.00005, 6.25, 125000.0),
    "6J": InstrumentSpec("6J", 0.0000005, 6.25, 12500000.0),
}

FUTURES_CONTRACT_ALIASES: dict[str, str] = {
    "NQ": "NQ",
    "NQ=F": "NQ",
    "ES=F": "ES",
    "MNQ": "MNQ",
    "MNQ=F": "MNQ",
    "MES": "MES",
    "MES=F": "MES",
    "CL=F": "CL",
    "YM=F": "YM",
    "GC=F": "GC",
    "SI=F": "SI",
    "HG=F": "HG",
    "NG=F": "NG",
    "ZB=F": "ZB",
    "ZN=F": "ZN",
    "6E=F": "6E",
    "6J=F": "6J",
}

CONTRACT_SYMBOL_BY_ROOT: dict[str, str] = {
    "NQ": "NQ=F",
    "ES": "ES=F",
    "MNQ": "MNQ=F",
    "MES": "MES=F",
    "CL": "CL=F",
    "YM": "YM=F",
    "GC": "GC=F",
    "SI": "SI=F",
    "HG": "HG=F",
    "NG": "NG=F",
    "ZB": "ZB=F",
    "ZN": "ZN=F",
    "6E": "6E=F",
    "6J": "6J=F",
}

STOCK_LABEL_FUTURES_ROOTS: frozenset[str] = frozenset(
    {"CL", "ES", "YM", "GC", "SI", "HG", "NG", "ZB", "ZN", "6E", "6J"}
)
"""Plain symbols that name a futures root but are stock-ticker labels."""

INDEX_SYMBOLS: frozenset[str] = frozenset(
    {"FTSE", "DXY", "VIX", "VIX3M", "SPX", "NDX", "RUT", "DJI", "TNX"}
)
COMMODITY_SYMBOLS: frozenset[str] = frozenset({"GOLD", "XAU"})
CRYPTO_SYMBOLS: frozenset[str] = frozenset(
    {"BTC", "ETH", "XRP", "SOL", "DOGE", "BNB", "BTCUSDT", "PEOPLE"}
)
FX_CCY_CODES: frozenset[str] = frozenset(
    {
        "USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "NZD", "CNY",
        "HKD", "SGD", "SEK", "NOK", "MXN", "ZAR", "TRY", "INR", "KRW", "BRL",
    }
)

UNIT_TICK_SIZE = 0.01
UNIT_TICK_VALUE = 0.01


def _is_fx_pair(raw: str) -> bool:
    return (
        len(raw) == 6
        and raw[:3] in FX_CCY_CODES
        and raw[3:] in FX_CCY_CODES
        and raw[:3] != raw[3:]
    )


def contract_symbol_for(root: str) -> str | None:
    """Return the stored continuous-contract symbol for a futures root."""
    return CONTRACT_SYMBOL_BY_ROOT.get(str(root or "").strip().upper())


def resolve_instrument(asset: str | None) -> InstrumentSpec:
    """Return real contract metadata for a stored asset symbol.

    Plain ``ES``, ``CL``, ``YM`` and the other stock-colliding futures roots
    keep the unit stock/ETF tick because the stored plain series are equities,
    not futures.  Continuous futures tickers (``ES=F`` and friends) map to
    their futures contract.
    """
    raw = str(asset or "").strip().upper()
    if raw in FUTURES_CONTRACT_ALIASES:
        return FUTURES_INSTRUMENTS[FUTURES_CONTRACT_ALIASES[raw]]
    if raw in COMMODITY_SYMBOLS:
        return InstrumentSpec(raw, UNIT_TICK_SIZE, UNIT_TICK_VALUE, 1.0, "commodity")
    if raw in INDEX_SYMBOLS:
        return InstrumentSpec(raw, UNIT_TICK_SIZE, UNIT_TICK_VALUE, 1.0, "index")
    if _is_fx_pair(raw):
        return InstrumentSpec(raw, UNIT_TICK_SIZE, UNIT_TICK_VALUE, 1.0, "fx")
    if raw in CRYPTO_SYMBOLS or raw.endswith("-USD") or raw.endswith("-USDT"):
        return InstrumentSpec(raw, UNIT_TICK_SIZE, UNIT_TICK_VALUE, 1.0, "crypto")
    asset_class = "other"
    if raw == "GLD":
        asset_class = "etf"
    elif raw:
        asset_class = "equity"
    return InstrumentSpec(raw or "UNIT", UNIT_TICK_SIZE, UNIT_TICK_VALUE, 1.0, asset_class)


def symbol_label_issue(asset: str | None) -> str | None:
    """Return a reason when a plain futures root resolves to a stock label.

    ``CL``, ``ES``, ``YM``, ``GC``, ``SI``, ``HG``, ``NG``, ``ZB``, ``ZN``,
    ``6E`` and ``6J`` are exchange futures roots.  In this store the plain
    symbol is a stock ticker or is not a stored contract; only the ``=F``
    series is the real contract data.
    """
    raw = str(asset or "").strip().upper()
    if raw not in STOCK_LABEL_FUTURES_ROOTS:
        return None
    if resolve_instrument(raw).asset_class != "equity":
        return None
    contract = contract_symbol_for(raw) or f"{raw}=F"
    return (
        f"asset {raw} is a stock-ticker label that collides with the {raw} futures root; "
        f"the stored plain {raw} series is the wrong asset (equity, not futures); use {contract}"
    )


def default_costs_for_asset(asset: str | None) -> dict[str, float]:
    """Return the default tick fields for a generated spec."""
    inst = resolve_instrument(asset)
    return {"tick_size": float(inst.tick_size), "tick_value": float(inst.tick_value)}
