"""Symbol resolution rule: futures resolve to Yahoo futures tickers, stocks stay stocks.

Rule (documented in docs/data.md):
- A known futures root resolves to the Yahoo futures ticker with the ``=F`` suffix:
  ``ES -> ES=F``, ``NQ -> NQ=F``.  An explicit ``=F`` ticker stays as it is.
- FX pairs used by the stored data resolve to their Yahoo pair ticker:
  ``EURUSD -> EURUSD=X``, ``EURAUD -> EURAUD=X`` and ``DXY -> DX-Y.NYB``.
- Every other symbol is a stock/ETF and keeps its own ticker unchanged:
  ``MRVL -> MRVL``.  No suffix is added.

Stored series are never silently moved or rewritten.  The stored ``ES`` daily and
1h files are Eversource Energy stock, so new ES futures files are stored under
``ES=F`` and cannot collide with them.  Existing NQ futures files were already
stored under ``NQ``; new NQ futures files use the same stored symbol while the
Yahoo request ticker is still ``NQ=F``.
"""

from __future__ import annotations

from dataclasses import dataclass

FUTURES_ROOTS = frozenset({"ES", "NQ", "MES", "MNQ", "CL", "YM", "GC", "SI"})
FUTURES_STORED_SYMBOLS = {"ES": "ES=F"}
FX_YAHOO_TICKERS = {
    "EURUSD": "EURUSD=X",
    "EURAUD": "EURAUD=X",
    "DXY": "DX-Y.NYB",
}


@dataclass(frozen=True)
class ResolvedSymbol:
    """Result of the ticker resolution rule."""

    symbol: str
    yahoo_ticker: str
    asset_class: str  # "future", "fx" or "stock"


def resolve_symbol(raw_symbol: str) -> ResolvedSymbol:
    """Resolve one project symbol to its stored symbol and Yahoo ticker."""
    token = str(raw_symbol).strip().upper()
    if not token:
        raise ValueError("symbol must not be empty")
    if token in FX_YAHOO_TICKERS:
        return ResolvedSymbol(symbol=token, yahoo_ticker=FX_YAHOO_TICKERS[token], asset_class="fx")
    if token.endswith("=F"):
        root = token[:-2]
        stored = FUTURES_STORED_SYMBOLS.get(root, root)
        return ResolvedSymbol(symbol=stored, yahoo_ticker=token, asset_class="future")
    if token in FUTURES_ROOTS:
        stored = FUTURES_STORED_SYMBOLS.get(token, token)
        return ResolvedSymbol(symbol=stored, yahoo_ticker=f"{token}=F", asset_class="future")
    return ResolvedSymbol(symbol=token, yahoo_ticker=token, asset_class="stock")


def resolve_yahoo_ticker(raw_symbol: str) -> str:
    """Yahoo Finance request ticker for a project symbol."""
    return resolve_symbol(raw_symbol).yahoo_ticker


def resolve_stored_symbol(raw_symbol: str) -> str:
    """Stored folder/column symbol for a project symbol."""
    return resolve_symbol(raw_symbol).symbol


def is_futures_symbol(symbol: str) -> bool:
    """True for a futures root or an explicit Yahoo futures ticker (``...=F``)."""
    token = str(symbol).strip().upper()
    return token.endswith("=F") or token in FUTURES_ROOTS
