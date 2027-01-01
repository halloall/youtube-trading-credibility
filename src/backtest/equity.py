"""Equity (stock and ETF) backtest path on daily and 1-hour stored bars.

This wrapper reuses the general backtest engine for rule evaluation, fixed-risk
sizing (1% of equity by default, notional capped at 1x), conservative intrabar
stop and target handling, costs at 5 bp and 2 bp per side, the buy-and-hold
benchmark and the 200-run random-entry control. It adds two things the general
path does not have:

1. Strict equity data loading from stored repo bars only: daily bars come from
   ``data/daily/ticker=<SYMBOL>/part.parquet`` and 1-hour bars come from
   ``data/intraday/interval=1h/symbol=<SYMBOL>/part.parquet``. There is no
   fallback to 5-minute bars and no resampling. A symbol without a stored
   1-hour file is left out with a clear error.
2. A short borrow fee: ``short_borrow_rate_annual`` times the short entry
   notional, prorated by bars held (``bars_held * bar_hours / (24 * 365.25)``).
   The default is 3.0% per year. Longs are cash-funded at 1x with no margin
   interest; short-sale proceeds are held as cash collateral; cash earns 0% on
   both sides.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd

from .costs import apply_cost_bps_side, cost_scenario_key
from .defaults import CURRENT_COST_BPS_SIDE, LOW_COST_BPS_SIDE
from .engine import _apply_daily_exclusion, run_analysis
from .spec import SpecError, load_spec, validate_spec

DEFAULT_SHORT_BORROW_RATE_ANNUAL = 0.03
"""Default short borrow fee: 3.0% per year on the short entry notional.

This is a generic large-cap general-collateral placeholder, not a per-name
locate quote. Hard-to-borrow stocks can cost much more or be unavailable.
"""

EQUITY_CASH_YIELD_ANNUAL = 0.0
"""Cash yield on idle cash and short-sale collateral: 0% per year, both sides."""

EQUITY_TIMEFRAMES = ("1d", "1h")
DAYS_PER_YEAR = 365.25

NON_EQUITY_DAILY_SUFFIXES = ("-USD",)
"""Crypto pairs such as BTC-USD and ETH-USD are not equities."""

NON_EQUITY_DAILY_SYMBOLS = frozenset({"XRP", "DXY", "EURUSD", "EURAUD", "VIX", "VIX3M", "NQ"})
"""Stored daily series that are crypto, indices, FX or futures, not stocks or ETFs."""

NON_EQUITY_1H_SYMBOLS = {
    "CL": "WTI crude oil futures (CL=F), not a stock (the daily ticker CL is Colgate-Palmolive)",
    "NQ": "E-mini Nasdaq-100 futures (NQ=F), not a stock (added by the 2026-12-31 data-block pass)",
    "ES=F": "E-mini S&P 500 futures (ES=F), not a stock (the daily ticker ES is Eversource Energy stock)",
}
"""1-hour files whose symbol collides with a stock ticker but is not equity data."""

UNSUPPORTED_ENTRY_BLOCKS = frozenset(
    {"pair_flip", "sequential_legs", "month_flow_schedule", "vix_term_entry"}
)
UNSUPPORTED_EXIT_BLOCKS = frozenset(
    {"pair_flip_exit", "sequential_legs_exit", "month_flow_exit", "vix_term_exit"}
)


class EquityBacktestError(ValueError):
    """Raised when a spec cannot run on the equity path."""


class MissingEquityBarsError(EquityBacktestError):
    """Raised when a symbol has no stored bars for the requested equity timeframe."""


def _raw_daily_symbols(root: Path) -> list[str]:
    base = root / "data" / "daily"
    if not base.exists():
        return []
    return sorted(
        p.name.split("=", 1)[1]
        for p in base.glob("ticker=*")
        if (p / "part.parquet").exists()
    )


def _raw_intraday_symbols(root: Path, timeframe: str = "1h") -> list[str]:
    base = root / "data" / "intraday" / f"interval={timeframe}"
    if not base.exists():
        return []
    return sorted(
        p.name.split("=", 1)[1]
        for p in base.glob("symbol=*")
        if (p / "part.parquet").exists()
    )


def _is_equity_symbol(symbol: str) -> bool:
    s = str(symbol).upper()
    if s in NON_EQUITY_DAILY_SYMBOLS:
        return False
    return not any(s.endswith(suffix) for suffix in NON_EQUITY_DAILY_SUFFIXES)


def equity_symbols(root: str | Path = ".", timeframe: str = "1d") -> list[str]:
    """Return stored equity symbols that have bars for ``timeframe``.

    ``1d`` uses stored daily files and drops crypto, FX and index series.
    ``1h`` uses only stored 1-hour files with no fallback or resampling, and
    excludes non-equity collisions such as the WTI ``CL`` futures file.
    """
    root_path = Path(root)
    tf = str(timeframe)
    if tf not in EQUITY_TIMEFRAMES:
        raise EquityBacktestError("equity timeframe must be '1d' or '1h'")
    if tf == "1d":
        return [s for s in _raw_daily_symbols(root_path) if _is_equity_symbol(s)]
    symbols: list[str] = []
    for s in _raw_intraday_symbols(root_path, "1h"):
        if s in NON_EQUITY_1H_SYMBOLS or not _is_equity_symbol(s):
            continue
        symbols.append(s)
    return symbols


def equity_1h_coverage(root: str | Path = ".") -> dict[str, Any]:
    """Report which stored equity symbols have 1-hour bars and which do not."""
    root_path = Path(root)
    daily = equity_symbols(root_path, "1d")
    available = equity_symbols(root_path, "1h")
    available_set = set(available)
    raw_1h = _raw_intraday_symbols(root_path, "1h")
    excluded = {
        s: NON_EQUITY_1H_SYMBOLS[s]
        for s in raw_1h
        if s in NON_EQUITY_1H_SYMBOLS
    }
    missing = [s for s in daily if s not in available_set]
    return {
        "timeframe": "1h",
        "available": available,
        "excluded_non_equity": excluded,
        "daily_equity_count": len(daily),
        "missing_count": len(missing),
        "missing": missing,
    }


def load_equity_bars(
    symbol: str, timeframe: str, root: str | Path = "."
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load stored daily or 1-hour bars for one equity symbol.

    No network call, no paid data, no 5-minute fallback and no resampling.
    Missing 1-hour bars raise :class:`MissingEquityBarsError`.
    """
    root_path = Path(root)
    tf = str(timeframe)
    sym = str(symbol).upper()
    if tf not in EQUITY_TIMEFRAMES:
        raise EquityBacktestError("equity timeframe must be '1d' or '1h'")
    available = set(equity_symbols(root_path, tf))
    if sym not in available:
        if tf == "1h":
            if sym in NON_EQUITY_1H_SYMBOLS:
                raise MissingEquityBarsError(
                    f"{sym} has no stock 1-hour bars: {NON_EQUITY_1H_SYMBOLS[sym]}"
                )
            raise MissingEquityBarsError(
                f"{sym} has no stored 1-hour bars; left out of the equity 1-hour path"
            )
        raise MissingEquityBarsError(
            f"{sym} has no stored daily equity bars; left out of the equity daily path"
        )
    if tf == "1d":
        path = root_path / "data" / "daily" / f"ticker={sym}" / "part.parquet"
        raw = pd.read_parquet(path)
        if "date" not in raw.columns:
            raise ValueError("daily ticker file must have a date column")
        raw = _apply_daily_exclusion(root_path, sym, raw)
        raw = raw.sort_values("date").drop_duplicates("date", keep="last")
        dt = pd.to_datetime(raw["date"], utc=True)
        raw = raw.set_index(dt)
        raw.index.name = "date"
        bars = raw[["open", "high", "low", "close", "volume"]].astype(float)
        meta: dict[str, Any] = {
            "symbol": sym,
            "asset": sym,
            "venue": "yahoo",
            "timeframe": tf,
            "source_path": str(path.relative_to(root_path)),
            "source_rows": int(len(bars)),
            "bars": int(len(bars)),
            "first_bar": bars.index[0].isoformat() if len(bars) else None,
            "last_bar": bars.index[-1].isoformat() if len(bars) else None,
            "price_adjustment": "stored OHLC (unadjusted)",
            "resampling": None,
            "partial_buckets": 0,
        }
        return bars, meta
    path = root_path / "data" / "intraday" / "interval=1h" / f"symbol={sym}" / "part.parquet"
    raw = pd.read_parquet(path)
    if "timestamp" not in raw.columns:
        raise ValueError("intraday file must have a timestamp column")
    raw = raw.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    raw = raw.set_index("timestamp")
    raw.index = pd.DatetimeIndex(raw.index)
    if raw.index.tz is None:
        raw.index = raw.index.tz_localize("UTC")
    else:
        raw.index = raw.index.tz_convert("UTC")
    bars = raw[["open", "high", "low", "close", "volume"]].astype(float)
    meta = {
        "symbol": sym,
        "asset": sym,
        "venue": "nasdaq_intraday",
        "timeframe": tf,
        "source_path": str(path.relative_to(root_path)),
        "source_rows": int(len(bars)),
        "bars": int(len(bars)),
        "first_bar": bars.index[0].isoformat() if len(bars) else None,
        "last_bar": bars.index[-1].isoformat() if len(bars) else None,
        "price_adjustment": "stored OHLC (unadjusted)",
        "resampling": "stored 1-hour bars used directly (no resampling)",
        "partial_buckets": 0,
    }
    return bars, meta


def _resolve_borrow_rate(spec: dict[str, Any], value: float | None) -> float:
    if value is None:
        raw: Any = spec.get("costs", {}).get(
            "short_borrow_rate_annual", DEFAULT_SHORT_BORROW_RATE_ANNUAL
        )
    else:
        raw = value
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise EquityBacktestError("short_borrow_rate_annual must be a number")
    rate = float(raw)
    if not math.isfinite(rate) or rate < 0.0:
        raise EquityBacktestError("short_borrow_rate_annual must be a finite non-negative number")
    return rate


def _prepare_equity_spec(
    spec: dict[str, Any],
    short_borrow_rate_annual: float | None,
) -> tuple[dict[str, Any], str, str, float]:
    work = copy.deepcopy(spec)
    if work.get("status", "ready") != "ready":
        raise EquityBacktestError("equity backtest requires a spec with status ready")
    timeframe = str(work.get("timeframe") or "")
    if timeframe not in EQUITY_TIMEFRAMES:
        raise EquityBacktestError("equity backtest supports only '1d' and '1h' timeframes")
    asset = str(work.get("asset") or "").strip().upper()
    if not asset:
        raise EquityBacktestError("equity backtest requires an asset symbol")
    if work.get("scan_universe") is not None:
        raise EquityBacktestError("scan_universe is not supported on the single-symbol equity path")
    if work.get("stock_universe") is not None:
        raise EquityBacktestError("stock_universe is not supported on the single-symbol equity path")
    for block in work.get("entry") or []:
        if isinstance(block, dict) and block.get("block") in UNSUPPORTED_ENTRY_BLOCKS:
            raise EquityBacktestError(
                f"entry block {block.get('block')!r} is not supported on the equity path"
            )
    for block in work.get("exit") or []:
        if isinstance(block, dict) and block.get("block") in UNSUPPORTED_EXIT_BLOCKS:
            raise EquityBacktestError(
                f"exit block {block.get('block')!r} is not supported on the equity path"
            )
    # Data selection is fixed by timeframe: stored daily bars for 1d, stored
    # 1-hour bars for 1h. Normalise the venue so the engine applies its daily
    # close-only rule only to daily stock bars.
    work["venue"] = "yahoo" if timeframe == "1d" else "nasdaq_intraday"
    rate = _resolve_borrow_rate(work, short_borrow_rate_annual)
    costs = dict(work.get("costs") or {})
    costs["short_borrow_rate_annual"] = rate
    work["costs"] = costs
    try:
        validated = validate_spec(work)
    except SpecError:
        raise
    return validated, asset, timeframe, rate


def _scenario_payload(analysis: dict[str, Any], cost_bps_side: float) -> dict[str, Any]:
    trades = analysis.get("trades") or []
    return {
        "cost_bps_side": float(cost_bps_side),
        "total_fees": float(sum(float(t.get("fees") or 0.0) for t in trades)),
        "total_borrow_cost": float(sum(float(t.get("borrow_cost") or 0.0) for t in trades)),
        "metrics": analysis["metrics"],
        "benchmark": analysis["benchmark"],
        "random_control": analysis["random_control"],
        "matched_exit_random_control": analysis.get("matched_exit_random_control"),
        "walk_forward": analysis["walk_forward"],
        "yearly": analysis["yearly"],
        "trades": trades,
    }


def run_equity_analysis(
    df: pd.DataFrame,
    spec: dict[str, Any],
    data_meta: dict[str, Any] | None = None,
    *,
    short_borrow_rate_annual: float | None = None,
    random_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Run the equity path on a prepared bar frame (daily or 1-hour).

    Returns both cost scenarios: 5 bp per side (headline) and 2 bp per side
    (optimistic), each with metrics, trades, buy-and-hold benchmark, the
    200-run random-entry control, walk-forward and yearly slices.
    """
    validated, asset, timeframe, rate = _prepare_equity_spec(
        spec, short_borrow_rate_annual
    )
    scenarios: dict[str, dict[str, Any]] = {}
    for bps in (CURRENT_COST_BPS_SIDE, LOW_COST_BPS_SIDE):
        scenario_spec = apply_cost_bps_side(validated, bps)
        analysis = run_analysis(
            df,
            scenario_spec,
            data_meta,
            random_runs=random_runs,
            seed=seed,
        )
        scenarios[cost_scenario_key(bps)] = _scenario_payload(analysis, bps)
    return {
        "claim_id": validated.get("claim_id"),
        "channel": validated.get("channel"),
        "title": validated.get("title"),
        "spec_path": validated.get("spec_path"),
        "symbol": asset,
        "asset": asset,
        "timeframe": timeframe,
        "side": validated.get("side"),
        "venue": validated.get("venue"),
        "short_borrow_rate_annual": rate,
        "cash_yield_annual": EQUITY_CASH_YIELD_ANNUAL,
        "assumptions": {
            "short_borrow_rate_annual": rate,
            "borrow_formula": (
                "short_borrow_rate_annual * short entry notional * bars_held * bar_hours / (24 * 365.25); "
                "partial exits prorated by exited fraction"
            ),
            "borrow_default_rate_annual": DEFAULT_SHORT_BORROW_RATE_ANNUAL,
            "cash_yield_annual": EQUITY_CASH_YIELD_ANNUAL,
            "long_funding": "cash-funded at 1x; no margin loan or margin interest; cash earns 0%",
            "short_funding": (
                "1x notional; short-sale proceeds held as cash collateral at 0% return; "
                "borrow fee accrues on short entry notional"
            ),
            "cost_bps_side_headline": CURRENT_COST_BPS_SIDE,
            "cost_bps_side_low": LOW_COST_BPS_SIDE,
            "slippage": (
                f"{validated['costs'].get('slippage_ticks')} tick(s) of "
                f"{validated['costs'].get('tick_size')} adverse per fill in both views"
            ),
            "sizing": (
                f"fixed risk {validated['sizing'].get('risk_pct')}% of current equity per trade; "
                f"notional cap {validated['sizing'].get('max_leverage')}x"
            ),
        },
        "cost_bps_side": CURRENT_COST_BPS_SIDE,
        "low_cost_bps_side": LOW_COST_BPS_SIDE,
        "data": data_meta or {},
        "scenarios": scenarios,
    }


def run_equity_backtest(
    spec: dict[str, Any] | str | Path,
    root: str | Path = ".",
    *,
    short_borrow_rate_annual: float | None = None,
    random_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Load stored equity bars for a spec and run both cost scenarios."""
    root_path = Path(root)
    if isinstance(spec, (str, Path)):
        validate_loaded = load_spec(Path(spec) if Path(spec).is_absolute() else root_path / spec)
        original = validate_loaded
    else:
        original = validate_spec(copy.deepcopy(spec))
    timeframe = str(original.get("timeframe") or "")
    if timeframe not in EQUITY_TIMEFRAMES:
        raise EquityBacktestError("equity backtest supports only '1d' and '1h' timeframes")
    symbol = str(original.get("asset") or "").strip().upper()
    bars, data_meta = load_equity_bars(symbol, timeframe, root_path)
    return run_equity_analysis(
        bars,
        original,
        data_meta,
        short_borrow_rate_annual=short_borrow_rate_annual,
        random_runs=random_runs,
        seed=seed,
    )


def summarize_equity_result(result: dict[str, Any]) -> list[dict[str, Any]]:
    """Compact rows for both cost views: trades, PF, average return, benchmark."""
    rows: list[dict[str, Any]] = []
    for bps in (CURRENT_COST_BPS_SIDE, LOW_COST_BPS_SIDE):
        scenario = result["scenarios"][cost_scenario_key(bps)]
        metrics = scenario["metrics"]
        benchmark = scenario["benchmark"]
        random_rc = scenario["random_control"].get("total_return", {})
        matched_rc = (scenario.get("matched_exit_random_control") or {}).get("total_return", {})
        rows.append(
            {
                "cost_bps_side": float(bps),
                "trades": metrics.get("trades"),
                "profit_factor": metrics.get("profit_factor"),
                "avg_trade_return_pct": metrics.get("expectancy_account_pct"),
                "total_return": metrics.get("total_return"),
                "max_drawdown": metrics.get("max_drawdown"),
                "benchmark_total_return": benchmark.get("total_return"),
                "benchmark_max_drawdown": benchmark.get("max_drawdown"),
                "random_control_runs": scenario["random_control"].get("runs"),
                "random_control_percentile": random_rc.get("percentile"),
                "matched_exit_random_control_percentile": matched_rc.get("percentile"),
                "total_fees": scenario.get("total_fees"),
                "total_borrow_cost": scenario.get("total_borrow_cost"),
            }
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run one ready rule from a spec through the stored-data equity path."
    )
    parser.add_argument("--spec", required=True, help="Path to a ready spec YAML file")
    parser.add_argument("--root", default=".", help="Repository root")
    parser.add_argument(
        "--borrow-rate",
        type=float,
        default=None,
        help=(
            "Annual short borrow rate as a decimal (0.03 = 3.0%% per year). "
            "Defaults to costs.short_borrow_rate_annual in the spec, then 0.03."
        ),
    )
    parser.add_argument("--random-runs", type=int, default=200)
    args = parser.parse_args(argv)
    result = run_equity_backtest(
        args.spec,
        root=args.root,
        short_borrow_rate_annual=args.borrow_rate,
        random_runs=args.random_runs,
    )
    summary = {
        "claim_id": result.get("claim_id"),
        "symbol": result.get("symbol"),
        "timeframe": result.get("timeframe"),
        "side": result.get("side"),
        "short_borrow_rate_annual": result.get("short_borrow_rate_annual"),
        "cash_yield_annual": result.get("cash_yield_annual"),
        "data": result.get("data"),
        "cost_scenarios": summarize_equity_result(result),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
