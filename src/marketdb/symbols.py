"""Symbol resolution rule: futures resolve to Yahoo futures tickers, stocks stay stocks.

Rule (documented in docs/data.md):
- A known futures root resolves to the Yahoo futures ticker with the ``=F`` suffix:
  ``ES -> ES=F``, ``NQ -> NQ=F``.  An explicit ``=F`` ticker stays as it is.
- FX pairs used by the stored data resolve to their Yahoo pair ticker:
  ``EURUSD -> EURUSD=X``, ``EURAUD -> EURAUD=X`` and ``DXY -> DX-Y.NYB``.
- Known index/volatility/rate symbols resolve to their Yahoo caret ticker:
  ``VIX -> ^VIX``, ``VIX3M -> ^VIX3M``, ``TNX -> ^TNX``, ``NDX -> ^NDX``
  (and the other stored indices below).
- Every other symbol is a stock/ETF and keeps its own ticker unchanged:
  ``MRVL -> MRVL``.  No suffix is added.

Stored series are never silently moved or rewritten.  The stored ``ES`` daily and
1h files are Eversource Energy stock, and the stored ``CL`` daily file is Colgate
stock, so new futures files are stored under ``ES=F`` / ``CL=F`` (and the other
new roots use ``ROOT=F`` too) so they cannot collide.  Existing ``NQ`` futures
files were already stored under ``NQ``; new NQ futures files use the same stored
symbol while the Yahoo request ticker is still ``NQ=F``.
"""

from __future__ import annotations

from dataclasses import dataclass

FUTURES_ROOTS = frozenset(
    {"ES", "NQ", "MES", "MNQ", "CL", "YM", "GC", "SI", "MGC", "SIL", "MYM", "M2K"}
)
# New futures roots are stored under their Yahoo ``=F`` ticker so they cannot
# collide with stock tickers (ES = Eversource Energy, CL = Colgate-Palmolive).
# NQ is deliberately absent: existing NQ futures files are stored under ``NQ``.
FUTURES_STORED_SYMBOLS = {
    "ES": "ES=F",
    "CL": "CL=F",
    "GC": "GC=F",
    "YM": "YM=F",
    "SI": "SI=F",
    "MES": "MES=F",
    "MNQ": "MNQ=F",
    "MGC": "MGC=F",
    "SIL": "SIL=F",
    "MYM": "MYM=F",
    "M2K": "M2K=F",
}
FX_YAHOO_TICKERS = {
    "EURUSD": "EURUSD=X",
    "EURAUD": "EURAUD=X",
    "DXY": "DX-Y.NYB",
}
INDEX_YAHOO_TICKERS = {
    "VIX": "^VIX",
    "VIX3M": "^VIX3M",
    "TNX": "^TNX",
    "FTSE": "^FTSE",
    "NDX": "^NDX",
    "SPX": "^GSPC",
    "DJI": "^DJI",
    "RUT": "^RUT",
}
INDEX_STORED_SYMBOLS = {yahoo: symbol for symbol, yahoo in INDEX_YAHOO_TICKERS.items()}


@dataclass(frozen=True)
class ResolvedSymbol:
    """Result of the ticker resolution rule."""

    symbol: str
    yahoo_ticker: str
    asset_class: str  # "future", "fx", "index" or "stock"


def resolve_symbol(raw_symbol: str) -> ResolvedSymbol:
    """Resolve one project symbol to its stored symbol and Yahoo ticker."""
    token = str(raw_symbol).strip().upper()
    if not token:
        raise ValueError("symbol must not be empty")
    if token in FX_YAHOO_TICKERS:
        return ResolvedSymbol(symbol=token, yahoo_ticker=FX_YAHOO_TICKERS[token], asset_class="fx")
    if token.startswith("^"):
        if token in INDEX_STORED_SYMBOLS:
            return ResolvedSymbol(
                symbol=INDEX_STORED_SYMBOLS[token],
                yahoo_ticker=token,
                asset_class="index",
            )
    if token in INDEX_YAHOO_TICKERS:
        return ResolvedSymbol(
            symbol=token,
            yahoo_ticker=INDEX_YAHOO_TICKERS[token],
            asset_class="index",
        )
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
