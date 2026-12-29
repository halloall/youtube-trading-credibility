"""Fetch and cache the US stock universe: S&P 500 + Nasdaq 100 + ETFs and BTC."""

from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from .retry import with_retries

SP500_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
NDX_URL = "https://en.wikipedia.org/wiki/List_of_NASDAQ-100_companies"
EXTRA_TICKERS = ["SPY", "QQQ", "BTC-USD", "GLD", "USO"]
HEADERS = {"User-Agent": "Mozilla/5.0 (youtube-trading-credibility market data pipeline)"}


def yahoo_symbol(symbol: str) -> str:
    """Convert a Wikipedia symbol to the Yahoo ticker format (BRK.B -> BRK-B)."""
    return symbol.strip().upper().replace(".", "-")


def _parse_table(url: str, symbol_cols: tuple[str, ...]) -> pd.DataFrame:
    def fetch() -> pd.DataFrame:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        for table in pd.read_html(io.StringIO(resp.text)):
            cols = [str(c) for c in table.columns]
            for col in symbol_cols:
                if col in cols and len(table) >= 50:
                    out = table[[col] + [c for c in cols if c in ("GICS Sector", "Sector", "Security", "Company")]]
                    out = out[out[col].astype(str).str.strip() != ""]
                    return out
        raise ValueError(f"No constituents table found at {url}")

    return with_retries(fetch, what=f"universe {url}")


def fetch_universe(log=print) -> dict:
    """Fetch S&P 500 and Nasdaq 100 constituents from Wikipedia."""
    sp = _parse_table(SP500_URL, ("Symbol", "Ticker"))
    ndx = _parse_table(NDX_URL, ("Ticker", "Symbol"))

    def clean(table: pd.DataFrame, symbol_col: str) -> list[dict]:
        items = []
        for _, row in table.iterrows():
            raw = str(row[symbol_col]).strip()
            if not raw or raw.lower() == "nan":
                continue
            items.append({"symbol": raw, "yahoo": yahoo_symbol(raw)})
        # Dedupe while keeping order.
        seen: set[str] = set()
        unique = []
        for item in items:
            if item["yahoo"] not in seen:
                seen.add(item["yahoo"])
                unique.append(item)
        return unique

    sp_items = clean(sp, "Symbol" if "Symbol" in sp.columns else "Ticker")
    ndx_items = clean(ndx, "Ticker" if "Ticker" in ndx.columns else "Symbol")
    retrieved = datetime.now(timezone.utc).isoformat(timespec="seconds")
    universe = {
        "retrieved_at": retrieved,
        "sources": [
            {"name": "Wikipedia: List of S&P 500 companies", "url": SP500_URL, "symbols": len(sp_items)},
            {"name": "Wikipedia: Nasdaq-100", "url": NDX_URL, "symbols": len(ndx_items)},
        ],
        "sp500": sorted({i["yahoo"] for i in sp_items}),
        "nasdaq100": sorted({i["yahoo"] for i in ndx_items}),
        "extra": EXTRA_TICKERS,
        "all_tickers": sorted({i["yahoo"] for i in sp_items} | {i["yahoo"] for i in ndx_items} | set(EXTRA_TICKERS)),
        "notes": "Symbols are converted to Yahoo format (BRK.B -> BRK-B). Constituents change over time; "
        "this is the list at retrieved_at. History before a company joined an index is still its own trading history.",
    }
    log(
        f"[universe] S&P 500={len(universe['sp500'])}, Nasdaq-100={len(universe['nasdaq100'])}, "
        f"total unique with extras={len(universe['all_tickers'])}"
    )
    return universe


def load_or_fetch_universe(repo_root: Path, refresh: bool = False, log=print) -> dict:
    """Load data/universe.json, or fetch it when missing or refresh is set."""
    path = Path(repo_root) / "data" / "universe.json"
    if path.exists() and not refresh:
        universe = json.loads(path.read_text())
        log(f"[universe] cached {len(universe['all_tickers'])} tickers from {path}")
        return universe
    try:
        universe = fetch_universe(log=log)
    except Exception as exc:  # noqa: BLE001
        if path.exists():
            log(f"[universe] fetch failed ({exc!r}); falling back to cached {path}")
            return json.loads(path.read_text())
        raise
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(universe, indent=2) + "\n")
    tmp.replace(path)
    return universe
