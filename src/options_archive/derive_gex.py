"""Derive dealer-convention GEX estimates from stored CBOE option chains.

The free Bullflow closing summary reports only total net GEX.  This module
computes call GEX, put GEX, net GEX, total open interest and an estimated
gamma flip strike from the stored CBOE chain snapshot.

Convention: calls are positive and puts are negative; each contract's weight
is ``gamma * open_interest * underlying_price ** 2``.  This is dollar gamma
per 1% move: the 100 contract multiplier and the 0.01 move factor cancel.

The value is an estimate from one delayed snapshot, not observed dealer
positioning.  The 1% open-interest shift reported as a flip range reclassifies
up to 1% of each strike's combined call+put open interest between calls and
puts, capped by the open interest on the side moved from.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

import pyarrow.parquet as pq

GEX_SOURCE_BULLFLOW = "bullflow"
GEX_SOURCE_CBOE_DERIVED = "cboe_derived"
GEX_SCOPE_ROOT = "root"
GEX_SCOPE_BOTH_ROOTS = "both_roots"
OI_SHIFT_FRACTION = 0.01


def _finite_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _expiry_iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        return text


def _find_flip_strike(
    strike_weights: Mapping[float, float], spot: float | None
) -> float | None:
    """Return the zero crossing nearest spot for a strike-weight profile."""
    if spot is None or spot <= 0:
        return None
    scale = spot * spot
    profile: list[tuple[float, float]] = []
    cumulative = 0.0
    for strike in sorted(strike_weights):
        weight = strike_weights[strike]
        if weight == 0.0:
            continue
        cumulative += weight * scale
        profile.append((strike, cumulative))
    crossings: list[float] = []
    for (k1, v1), (k2, v2) in zip(profile, profile[1:]):
        if v1 == v2:
            continue
        if not ((v1 < 0.0 <= v2) or (v1 > 0.0 >= v2)):
            continue
        if v2 == 0.0:
            flip = k2
        else:
            flip = k1 + (0.0 - v1) / (v2 - v1) * (k2 - k1)
        crossings.append(flip)
    if not crossings:
        return None
    return min(crossings, key=lambda value: (abs(value - spot), value))


def _empty_metrics() -> dict[str, Any]:
    return {
        "call_gex": 0.0,
        "put_gex": 0.0,
        "net_gex": 0.0,
        "total_open_interest": 0,
        "gamma_flip_strike": None,
        "gamma_flip_strike_low": None,
        "gamma_flip_strike_high": None,
        "underlying_price": None,
        "row_count": 0,
        "strike_count": 0,
        "source": GEX_SOURCE_CBOE_DERIVED,
    }


def compute_gex_metrics(
    rows: Iterable[Mapping[str, Any]],
    *,
    oi_shift_fraction: float = OI_SHIFT_FRACTION,
) -> dict[str, Any]:
    """Compute GEX metrics for one group of chain rows (symbol or expiry)."""
    items = list(rows)
    if not items:
        return _empty_metrics()

    spot: float | None = None
    for row in items:
        candidate = _finite_float(row.get("underlying_price"))
        if candidate is not None and candidate > 0:
            spot = candidate
            break

    total_oi = 0.0
    call_weight = 0.0
    put_weight = 0.0
    # strike -> [call gamma*OI, put gamma*OI, call OI, put OI]
    by_strike: dict[float, list[float]] = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])

    for row in items:
        oi = _finite_float(row.get("open_interest"))
        oi_valid = oi is not None and oi > 0
        if oi_valid:
            total_oi += oi
        gamma = _finite_float(row.get("gamma"))
        strike = _finite_float(row.get("strike"))
        option_type = str(row.get("option_type") or "").strip().lower()
        if not oi_valid or gamma is None or strike is None:
            continue
        if option_type not in ("call", "put"):
            continue
        bucket = by_strike[strike]
        weighted = gamma * oi
        if option_type == "call":
            bucket[0] += weighted
            bucket[2] += oi
            call_weight += weighted
        else:
            bucket[1] += weighted
            bucket[3] += oi
            put_weight += weighted

    total_open_interest = int(round(total_oi))
    strike_count = len(by_strike)
    call_gex: float | None
    put_gex: float | None
    net_gex: float | None
    base_flip: float | None = None
    flip_low: float | None = None
    flip_high: float | None = None

    if spot is None:
        call_gex = None
        put_gex = None
        net_gex = None
    else:
        scale = spot * spot
        call_gex = call_weight * scale
        put_gex = -put_weight * scale
        net_gex = call_gex + put_gex
        if call_gex == 0.0:
            call_gex = 0.0
        if put_gex == 0.0:
            put_gex = 0.0
        if net_gex == 0.0:
            net_gex = 0.0

        base_profile: dict[float, float] = {}
        up_profile: dict[float, float] = {}
        down_profile: dict[float, float] = {}
        fraction = max(0.0, float(oi_shift_fraction))
        for strike, (cw, pw, co, po) in by_strike.items():
            base = cw - pw
            base_profile[strike] = base
            if po > 0.0:
                delta = min(fraction * (co + po), po)
                gp = pw / po
                up_profile[strike] = base + 2.0 * delta * gp
            else:
                up_profile[strike] = base
            if co > 0.0:
                delta = min(fraction * (co + po), co)
                gc = cw / co
                down_profile[strike] = base - 2.0 * delta * gc
            else:
                down_profile[strike] = base

        base_flip = _find_flip_strike(base_profile, spot)
        if base_flip is not None:
            up_flip = _find_flip_strike(up_profile, spot)
            down_flip = _find_flip_strike(down_profile, spot)
            flip_low = min(up_flip, base_flip) if up_flip is not None else None
            flip_high = (
                max(down_flip, base_flip) if down_flip is not None else None
            )
            if flip_low is not None and flip_high is not None and flip_low > flip_high:
                flip_low, flip_high = flip_high, flip_low

    return {
        "call_gex": call_gex,
        "put_gex": put_gex,
        "net_gex": net_gex,
        "total_open_interest": total_open_interest,
        "gamma_flip_strike": base_flip,
        "gamma_flip_strike_low": flip_low,
        "gamma_flip_strike_high": flip_high,
        "underlying_price": spot,
        "row_count": len(items),
        "strike_count": strike_count,
        "source": GEX_SOURCE_CBOE_DERIVED,
    }


def _sum_numeric(values: Iterable[float | None], *, as_int: bool = False) -> Any:
    numeric = [value for value in values if value is not None]
    if as_int:
        return int(round(sum(numeric))) if numeric else 0
    return float(sum(numeric)) if numeric else 0.0


def _row_option_root(row: Mapping[str, Any], symbol: str) -> str:
    """Return the raw option root, falling back to the symbol for old rows."""
    root = str(row.get("option_root") or "").strip().upper()
    return root or symbol


def derive_gex_from_rows(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Compute GEX metrics per symbol root, per expiry and in total.

    Every root gets its own ``scope='root'`` row.  A symbol with more than one
    root also gets one ``option_root='both_roots'`` / ``scope='both_roots'``
    row that combines all of its roots.  A symbol with one root gets no
    combined row.  ``per_expiry`` rows stay root-scoped; the grand total adds
    root rows once so combined rows are not double-counted.
    """
    items = list(rows)
    by_symbol: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in items:
        symbol = str(row.get("symbol") or "").strip().upper()
        by_symbol[symbol].append(row)

    symbols = sorted(by_symbol)
    per_symbol: list[dict[str, Any]] = []
    per_expiry: list[dict[str, Any]] = []
    combined_by_symbol: dict[str, dict[str, Any]] = {}
    for symbol in symbols:
        symbol_rows = by_symbol[symbol]
        by_root: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
        for row in symbol_rows:
            by_root[_row_option_root(row, symbol)].append(row)
        roots = sorted(by_root)
        root_metrics: dict[str, dict[str, Any]] = {}
        for root in roots:
            root_rows = by_root[root]
            metrics = compute_gex_metrics(root_rows)
            root_metrics[root] = metrics
            per_symbol.append(
                {
                    "symbol": symbol,
                    "option_root": root,
                    "scope": GEX_SCOPE_ROOT,
                    "expiry": None,
                    **metrics,
                }
            )

            by_expiry: dict[str | None, list[Mapping[str, Any]]] = defaultdict(list)
            for row in root_rows:
                by_expiry[_expiry_iso(row.get("expiry"))].append(row)
            expiry_keys = sorted(
                by_expiry, key=lambda key: (key is None, key or "")
            )
            for expiry in expiry_keys:
                expiry_metrics = compute_gex_metrics(by_expiry[expiry])
                per_expiry.append(
                    {
                        "symbol": symbol,
                        "option_root": root,
                        "scope": GEX_SCOPE_ROOT,
                        "expiry": expiry,
                        **expiry_metrics,
                    }
                )

        if len(roots) > 1:
            combined = compute_gex_metrics(symbol_rows)
            combined_by_symbol[symbol] = combined
            per_symbol.append(
                {
                    "symbol": symbol,
                    "option_root": GEX_SCOPE_BOTH_ROOTS,
                    "scope": GEX_SCOPE_BOTH_ROOTS,
                    "expiry": None,
                    **combined,
                }
            )
        else:
            combined_by_symbol[symbol] = root_metrics[roots[0]]

    root_rows_for_total = [
        row for row in per_symbol if row.get("scope") == GEX_SCOPE_ROOT
    ]
    total_call = _sum_numeric(m["call_gex"] for m in root_rows_for_total)
    total_put = _sum_numeric(m["put_gex"] for m in root_rows_for_total)
    total_net = _sum_numeric(m["net_gex"] for m in root_rows_for_total)
    total_oi = _sum_numeric(
        (m["total_open_interest"] for m in root_rows_for_total), as_int=True
    )
    total: dict[str, Any] = {
        "symbol": "ALL",
        "expiry": None,
        "call_gex": total_call,
        "put_gex": total_put,
        "net_gex": total_net,
        "total_open_interest": total_oi,
        "gamma_flip_strike": None,
        "gamma_flip_strike_low": None,
        "gamma_flip_strike_high": None,
        "underlying_price": None,
        "row_count": len(items),
        "strike_count": sum(m["strike_count"] for m in root_rows_for_total),
        "source": GEX_SOURCE_CBOE_DERIVED,
    }
    if len(symbols) == 1:
        only = combined_by_symbol[symbols[0]]
        total["gamma_flip_strike"] = only["gamma_flip_strike"]
        total["gamma_flip_strike_low"] = only["gamma_flip_strike_low"]
        total["gamma_flip_strike_high"] = only["gamma_flip_strike_high"]
        total["underlying_price"] = only["underlying_price"]
    elif len(symbols) > 1:
        total["gamma_flip_note"] = "multi_symbol"

    return {
        "source": GEX_SOURCE_CBOE_DERIVED,
        "row_count": len(items),
        "symbols": symbols,
        "per_symbol": per_symbol,
        "per_expiry": per_expiry,
        "total": total,
    }


def derive_gex_for_day(path: str | Path) -> dict[str, Any]:
    """Read a day's ``chains.parquet`` and compute derived GEX metrics."""
    candidate = Path(path)
    if candidate.is_dir():
        chains_path = candidate / "chains.parquet"
    else:
        chains_path = candidate
    if not chains_path.is_file():
        raise FileNotFoundError(f"chains parquet not found: {chains_path}")
    rows = pq.read_table(str(chains_path)).to_pylist()
    result = derive_gex_from_rows(rows)
    result["chains_path"] = str(chains_path.resolve())
    return result
