"""Backtests for YouTube trading strategies (starting with MACD triple divergence)."""

from .macd_triple_divergence import (
    CostParams,
    StrategyParams,
    TradeParams,
    compute_atr,
    detect_signals,
    load_btc_5m,
    macd_histogram,
    resample_5m,
    simulate_run,
)

__all__ = [
    "CostParams",
    "StrategyParams",
    "TradeParams",
    "compute_atr",
    "detect_signals",
    "load_btc_5m",
    "macd_histogram",
    "resample_5m",
    "simulate_run",
]
