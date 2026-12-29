"""Run the full MACD triple-divergence study: 16 main runs + robustness."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from .macd_triple_divergence import (
    CostParams,
    StrategyParams,
    TradeParams,
    detect_signals,
    jsonable,
    load_btc_5m,
    resample_5m,
    simulate_run,
)

PRIMARY_STRATEGY = StrategyParams()
COSTS_ON = CostParams(enabled=True, fee_rate=0.0005, tick_size=0.01, slippage_ticks=1)
COSTS_OFF = CostParams(enabled=False)

WINDOWS = [
    {
        "id": "2017-08",
        "start": "2017-08-17T00:00:00Z",
        "label": "2017-08 (Binance 5m data start)",
    },
    {
        "id": "2022-07",
        "start": "2022-07-01T00:00:00Z",
        "label": "2022-07 (creator window)",
    },
]

TIMEFRAME_ORDER = ["4h", "15m"]
SIZING_ORDER = ["fixed_notional", "risk_1pct"]


def _trade_cfg(sizing: str, **kwargs: Any) -> TradeParams:
    base = dict(sizing=sizing, initial_equity=1.0, risk_pct=0.01, max_leverage=1.0,
                stop_atr_mult=0.0, atr_period=14, exit_mode="target", target_r=1.1, trailing_r=1.0)
    base.update(kwargs)
    return TradeParams(**base)


def _strip_detail(metrics: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in metrics.items() if k != "triple_signals_detail"}


def run_suite(data_path: str | Path) -> dict[str, Any]:
    """Execute all main and robustness runs and return a JSON-ready result dict."""
    data_path = Path(data_path)
    df_5m = load_btc_5m(data_path)
    bars: dict[str, pd.DataFrame] = {}
    resample_info: dict[str, Any] = {}
    signals: dict[str, list[dict[str, Any]]] = {}
    for tf in TIMEFRAME_ORDER:
        df, info = resample_5m(df_5m, tf)
        bars[tf] = df
        resample_info[tf] = info
        signals[tf] = detect_signals(df, PRIMARY_STRATEGY)

    runs: list[dict[str, Any]] = []
    all_trades: list[dict[str, Any]] = []

    # ---- 16 main runs -----------------------------------------------------
    for tf in TIMEFRAME_ORDER:
        df = bars[tf]
        for window in WINDOWS:
            for costs_on in (True, False):
                costs = COSTS_ON if costs_on else COSTS_OFF
                for sizing in SIZING_ORDER:
                    run_id = (
                        f"{tf}__{window['id']}__"
                        f"{'costs' if costs_on else 'nocost'}__{sizing}"
                    )
                    res = simulate_run(
                        df,
                        signals[tf],
                        window["start"],
                        tf,
                        run_id,
                        strategy=PRIMARY_STRATEGY,
                        costs=costs,
                        trade=_trade_cfg(sizing),
                    )
                    m = res["metrics"]
                    m["window_id"] = window["id"]
                    m["window_label"] = window["label"]
                    m["costs_label"] = "costs" if costs_on else "no costs"
                    runs.append(m)
                    for t in res["trades"]:
                        all_trades.append(
                            {
                                **t,
                                "timeframe": tf,
                                "window_id": window["id"],
                                "costs_enabled": costs_on,
                                "sizing": sizing,
                            }
                        )

    # ---- Robustness: stop width, target, exit style (costs on) -----------
    stop_target_rows: list[dict[str, Any]] = []
    variants = [
        {"variant": "baseline", "exit_mode": "target", "target_r": 1.1, "stop_atr_mult": 0.0},
        {"variant": "stop_1.0_atr", "exit_mode": "target", "target_r": 1.1, "stop_atr_mult": 1.0},
        {"variant": "stop_1.5_atr", "exit_mode": "target", "target_r": 1.1, "stop_atr_mult": 1.5},
        {"variant": "target_2R", "exit_mode": "target", "target_r": 2.0, "stop_atr_mult": 0.0},
        {"variant": "trailing_1R", "exit_mode": "trailing", "target_r": None, "stop_atr_mult": 0.0},
    ]
    for tf in TIMEFRAME_ORDER:
        df = bars[tf]
        for window in WINDOWS:
            for sizing in SIZING_ORDER:
                for v in variants:
                    kwargs: dict[str, Any] = {
                        "exit_mode": v["exit_mode"],
                        "stop_atr_mult": v["stop_atr_mult"],
                    }
                    if v["exit_mode"] == "target":
                        kwargs["target_r"] = float(v["target_r"])
                    else:
                        kwargs["trailing_r"] = 1.0
                    run_id = f"rob__{tf}__{window['id']}__{sizing}__{v['variant']}"
                    res = simulate_run(
                        df,
                        signals[tf],
                        window["start"],
                        tf,
                        run_id,
                        strategy=PRIMARY_STRATEGY,
                        costs=COSTS_ON,
                        trade=_trade_cfg(sizing, **kwargs),
                    )
                    m = _strip_detail(res["metrics"])
                    stop_target_rows.append(
                        {
                            "group": "stop_and_target",
                            "variant": v["variant"],
                            "timeframe": tf,
                            "window_id": window["id"],
                            "window_start": window["start"],
                            "sizing": sizing,
                            "costs_enabled": True,
                            "stop_atr_mult": v["stop_atr_mult"],
                            "exit_mode": v["exit_mode"],
                            "target_r": v["target_r"],
                            "trailing_r": 1.0 if v["exit_mode"] == "trailing" else None,
                            **m,
                        }
                    )

    # ---- Robustness: start shifted by 6 months (costs on) -----------------
    start_shift_rows: list[dict[str, Any]] = []
    shifts = [
        ("2017-08", "2017-08-17T00:00:00Z", "baseline"),
        ("2018-02", "2018-02-17T00:00:00Z", "start+6m"),
        ("2022-07", "2022-07-01T00:00:00Z", "baseline"),
        ("2023-01", "2023-01-01T00:00:00Z", "start+6m"),
        ("2022-01", "2022-01-01T00:00:00Z", "start-6m"),
    ]
    for tf in TIMEFRAME_ORDER:
        df = bars[tf]
        for start_id, start_ts, variant in shifts:
            for sizing in SIZING_ORDER:
                run_id = f"rob__{tf}__shift_{start_id}__{sizing}"
                res = simulate_run(
                    df,
                    signals[tf],
                    start_ts,
                    tf,
                    run_id,
                    strategy=PRIMARY_STRATEGY,
                    costs=COSTS_ON,
                    trade=_trade_cfg(sizing),
                )
                m = _strip_detail(res["metrics"])
                start_shift_rows.append(
                    {
                        "group": "start_shift",
                        "variant": variant,
                        "timeframe": tf,
                        "window_id": start_id,
                        "window_start": start_ts,
                        "sizing": sizing,
                        "costs_enabled": True,
                        "stop_atr_mult": 0.0,
                        "exit_mode": "target",
                        "target_r": 1.1,
                        "trailing_r": None,
                        **m,
                    }
                )

    # ---- Rule-detail sensitivity for the 4h 2022-07 triple count ----------
    tf = "4h"
    df = bars[tf]
    window = WINDOWS[1]  # 2022-07
    sensitivity_specs: list[tuple[str, dict[str, Any]]] = [
        ("baseline", {}),
        ("chain_policy=reset", {"chain_policy": "reset"}),
        ("price_eps=0", {"price_eps": 0.0}),
        ("price_eps=0.0005", {"price_eps": 0.0005}),
        ("price_eps=0.0025", {"price_eps": 0.0025}),
        ("price_eps=0.005", {"price_eps": 0.005}),
        ("depth_eps=0", {"depth_eps": 0.0}),
        ("depth_eps=0.05", {"depth_eps": 0.05}),
        ("depth_eps=0.15", {"depth_eps": 0.15}),
        ("depth_eps=0.20", {"depth_eps": 0.20}),
        ("depth_eps=0.25", {"depth_eps": 0.25}),
        ("depth_eps=0.30", {"depth_eps": 0.30}),
        ("depth_eps=0.40", {"depth_eps": 0.40}),
        ("zero_reset=False", {"zero_reset": False}),
        ("confirmation_bars=1", {"confirmation_bars": 1}),
        ("confirmation_bars=3", {"confirmation_bars": 3}),
        ("price_low_mode=trough_bar", {"price_low_mode": "trough_bar"}),
        ("strict_pivot=True", {"strict_pivot": True}),
        ("triple_each=False", {"triple_each": False}),
        ("reset+depth_eps=0.20", {"chain_policy": "reset", "depth_eps": 0.20}),
        ("ignore_higher_low+depth_eps=0.20", {"depth_eps": 0.20}),
        ("ignore_higher_low+depth_eps=0.25", {"depth_eps": 0.25}),
    ]
    sensitivity_rows: list[dict[str, Any]] = []
    for label, overrides in sensitivity_specs:
        sp = StrategyParams(**{**asdict(PRIMARY_STRATEGY), **overrides})
        sig = detect_signals(df, sp)
        run_id = f"sens__4h__2022-07__{label}"
        res = simulate_run(
            df,
            sig,
            window["start"],
            tf,
            run_id,
            strategy=sp,
            costs=COSTS_ON,
            trade=_trade_cfg("risk_1pct"),
        )
        m = _strip_detail(res["metrics"])
        tri_detail = res["metrics"]["triple_signals_detail"]
        tri_long = [t for t in tri_detail if t["side"] == "long"]
        tri_short = [t for t in tri_detail if t["side"] == "short"]
        sensitivity_rows.append(
            {
                "variant": label,
                "overrides": overrides,
                "timeframe": tf,
                "window_id": window["id"],
                "sizing": "risk_1pct",
                "costs_enabled": True,
                **m,
                "triple_long_signals": len(tri_long),
                "triple_long_traded": sum(1 for t in tri_long if t["traded"]),
                "triple_long_wins": sum(1 for t in tri_long if t.get("won")),
                "triple_short_signals": len(tri_short),
                "triple_short_traded": sum(1 for t in tri_short if t["traded"]),
                "triple_short_wins": sum(1 for t in tri_short if t.get("won")),
            }
        )

    # Two-way grid: chain policy x depth threshold (triple signal counts).
    grid_rows: list[dict[str, Any]] = []
    for policy in ("ignore_higher_low", "reset"):
        for de in (0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40):
            sp = StrategyParams(**{**asdict(PRIMARY_STRATEGY), "chain_policy": policy, "depth_eps": de})
            sig = detect_signals(df, sp)
            res = simulate_run(
                df,
                sig,
                window["start"],
                tf,
                f"grid__{policy}__{de}",
                strategy=sp,
                costs=COSTS_ON,
                trade=_trade_cfg("risk_1pct"),
            )
            m = _strip_detail(res["metrics"])
            grid_rows.append(
                {
                    "chain_policy": policy,
                    "depth_eps": de,
                    "signals_double": m["signals_double"],
                    "signals_triple": m["signals_triple"],
                    "trades_triple": m["trades_triple"],
                    "triple_wins": m["triple_wins"],
                    "total_return": m["total_return"],
                    "trades_total": m["trades_total"],
                }
            )

    try:
        display_path = str(data_path.resolve().relative_to(Path(__file__).resolve().parents[2]))
    except ValueError:
        display_path = str(data_path)

    result = {
        "meta": {
            "strategy_id": "macd-triple-divergence",
            "video": {
                "id": "946sFU0XHCc",
                "channel": "投机实验室",
                "published": "2026-12-09",
                "title": "MACD triple divergence",
            },
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "data": {
                "path": display_path,
                "rows_5m": int(len(df_5m)),
                "start_5m": df_5m.index[0].isoformat(),
                "end_5m": df_5m.index[-1].isoformat(),
                "resampled": resample_info,
                "note": "5m BTC-USD Binance file from the repo; no network data was pulled.",
            },
            "primary_params": asdict(PRIMARY_STRATEGY),
            "costs_on": asdict(COSTS_ON),
            "costs_off": asdict(COSTS_OFF),
            "trade_defaults": {
                "fixed_notional": asdict(_trade_cfg("fixed_notional")),
                "risk_1pct": asdict(_trade_cfg("risk_1pct")),
            },
            "metric_notes": {
                "profit_factor": "null with winning trades means infinite (no losing trades); null with no trades means n/a.",
                "pnl_units": "All PnL and equity values are in units of initial equity (initial equity = 1.0). pnl_pct = percent of account.",
                "exposure": "Share of bars in the test window with an open position (entry bar through exit bar inclusive).",
                "annualized": "CAGR from first window bar open to last bar end, 365.25-day year.",
                "risk_sizing": "1% of current equity at the planned stop distance, notional capped at 1x equity (no leverage).",
                "fixed_notional": "Notional = 100% of initial equity on every trade (1x, no compounding of size).",
            },
        },
        "runs": runs,
        "robustness": {
            "stop_and_target": stop_target_rows,
            "start_shift": start_shift_rows,
            "rule_sensitivity_4h_2022_07": sensitivity_rows,
            "rule_grid_4h_2022_07": grid_rows,
        },
    }
    result = jsonable(result)
    return {"result": result, "trades": all_trades}


def trades_dataframe(trades: list[dict[str, Any]]) -> pd.DataFrame:
    cols = [
        "run_id", "timeframe", "window_id", "costs_enabled", "sizing", "kind", "side",
        "chain_len", "signal_confirm_ts", "signal_entry_ts", "trough_ts",
        "prev_trough_ts", "prev_hist", "trough_hist", "prev_price", "trough_price",
        "entry_ref", "entry", "stop", "target", "exit", "exit_ts", "exit_reason",
        "bars_held", "size", "notional_entry", "risk_dollars", "fees", "pnl",
        "pnl_pct", "r_multiple", "won", "equity_before", "equity_after",
    ]
    if not trades:
        return pd.DataFrame(columns=cols)
    df = pd.DataFrame(trades)
    for c in cols:
        if c not in df.columns:
            df[c] = None
    return df[cols]
