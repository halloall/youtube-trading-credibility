"""MACD triple-divergence strategy: detector and trade simulator.

Rule card: docs/strategies/macd-triple-divergence.md
All rule choices are parameters so the same code can run the robustness variants.
No network access is used here; input is the repo's 5m BTC-USD Parquet file.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

TIMEFRAMES = {
    "4h": {"rule": "4h", "delta": pd.Timedelta(hours=4), "expected_5m": 48},
    "15m": {"rule": "15min", "delta": pd.Timedelta(minutes=15), "expected_5m": 3},
}


@dataclass(frozen=True)
class StrategyParams:
    """Rule-card parameters for the divergence detector."""

    fast: int = 12
    slow: int = 26
    signal: int = 9
    price_eps: float = 0.001        # lower low / higher high must exceed this fraction
    depth_eps: float = 0.10         # histogram trough must be >=10% shallower
    zero_reset: bool = True         # zero-axis crossing resets the divergence chain
    confirmation_bars: int = 2      # second consecutive shortening bar confirms
    chain_policy: str = "ignore_higher_low"  # or "reset"
    price_low_mode: str = "swing"   # or "trough_bar"
    strict_pivot: bool = False      # False: last bar of an equal-value plateau is the pivot
    triple_each: bool = True        # chain length >= 3 emits triple on every further trough


@dataclass(frozen=True)
class CostParams:
    """Binance BTCUSDT spot costs."""

    enabled: bool = True
    fee_rate: float = 0.0005        # taker fee per side (0.05%)
    tick_size: float = 0.01         # BTCUSDT price tick in USD
    slippage_ticks: int = 1         # adverse ticks per fill


@dataclass(frozen=True)
class TradeParams:
    """Entry sizing, stop and exit parameters."""

    sizing: str = "risk_1pct"       # "fixed_notional" or "risk_1pct"
    initial_equity: float = 1.0
    risk_pct: float = 0.01          # 1% of equity at stop
    max_leverage: float = 1.0       # notional <= 1x equity
    stop_atr_mult: float = 0.0      # 0 = confirmation bar low/high only
    atr_period: int = 14
    exit_mode: str = "target"       # "target" or "trailing"
    target_r: float = 1.1           # target = 1.1 x stop distance
    trailing_r: float = 1.0         # trailing distance = 1.0 x initial risk


# ---------------------------------------------------------------------------
# Indicators
# ---------------------------------------------------------------------------

def ema_sma_seeded(values: np.ndarray, period: int) -> np.ndarray:
    """EMA seeded with the SMA of the first `period` values (TA-Lib style)."""
    x = np.asarray(values, dtype=np.float64)
    out = np.full(len(x), np.nan, dtype=np.float64)
    if len(x) < period or period <= 0:
        return out
    out[period - 1] = x[:period].mean()
    alpha = 2.0 / (period + 1.0)
    for i in range(period, len(x)):
        out[i] = alpha * x[i] + (1.0 - alpha) * out[i - 1]
    return out


def macd_histogram(
    close: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9
) -> np.ndarray:
    """Standard MACD histogram: (EMA_fast - EMA_slow) - EMA_signal.

    EMA_fast/EMA_slow are SMA-seeded. The signal EMA is SMA-seeded on the MACD
    line. The first valid histogram bar is index slow + signal - 2 (33 for
    12/26/9); earlier bars are NaN.
    """
    close = np.asarray(close, dtype=np.float64)
    n = len(close)
    hist = np.full(n, np.nan, dtype=np.float64)
    if n < slow + signal - 1 or slow <= fast:
        return hist
    ema_fast = ema_sma_seeded(close, fast)
    ema_slow = ema_sma_seeded(close, slow)
    macd_line = ema_fast - ema_slow
    start = slow - 1
    sig = ema_sma_seeded(macd_line[start:], signal)
    hist[start:] = macd_line[start:] - sig
    return hist


def compute_atr(
    high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14
) -> np.ndarray:
    """Simple average of True Range over the last `period` bars (SMA ATR)."""
    high = np.asarray(high, dtype=np.float64)
    low = np.asarray(low, dtype=np.float64)
    close = np.asarray(close, dtype=np.float64)
    n = len(close)
    tr = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return tr
    tr[0] = high[0] - low[0]
    if n > 1:
        prev_close = close[:-1]
        tr[1:] = np.maximum(
            high[1:] - low[1:],
            np.maximum(np.abs(high[1:] - prev_close), np.abs(low[1:] - prev_close)),
        )
    out = np.full(n, np.nan, dtype=np.float64)
    if n >= period:
        csum = np.concatenate(([0.0], np.cumsum(tr)))
        out[period - 1:] = (csum[period:] - csum[:-period]) / period
    return out


# ---------------------------------------------------------------------------
# Data loading / resampling
# ---------------------------------------------------------------------------

def load_btc_5m(path: str | Path) -> pd.DataFrame:
    """Load the repo's 5m BTC-USD Parquet file (timestamps UTC, sorted, unique)."""
    df = pd.read_parquet(path)
    if "timestamp" not in df.columns:
        raise ValueError("5m BTC file must have a 'timestamp' column")
    df = df.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
    df = df.set_index("timestamp")
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    else:
        df.index = df.index.tz_convert("UTC")
    return df[["open", "high", "low", "close", "volume"]]


def resample_5m(df_5m: pd.DataFrame, timeframe: str) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Resample 5m bars to UTC-midnight-aligned 4h or 15m bars.

    Buckets are left-labelled and left-closed: 4h buckets are 00:00, 04:00, ...,
    20:00 UTC; 15m buckets are 00:00, 00:15, .... Only buckets with at least one
    5m bar become bars; no missing bars are fabricated. Partial buckets caused by
    exchange outages or the data boundary are kept and counted in the metadata.
    """
    if timeframe not in TIMEFRAMES:
        raise ValueError(f"unsupported timeframe: {timeframe}")
    meta = TIMEFRAMES[timeframe]
    rule = meta["rule"]
    df = df_5m[["open", "high", "low", "close", "volume"]]
    agg = df.resample(rule, label="left", closed="left", origin="epoch").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    counts = df["open"].resample(rule, label="left", closed="left", origin="epoch").count()
    keep = counts > 0
    agg = agg.loc[keep]
    counts = counts.loc[keep]
    info = {
        "timeframe": timeframe,
        "bars": int(len(agg)),
        "expected_5m_per_bar": int(meta["expected_5m"]),
        "partial_buckets": int((counts < meta["expected_5m"]).sum()),
        "first_bar": agg.index[0].isoformat() if len(agg) else None,
        "last_bar": agg.index[-1].isoformat() if len(agg) else None,
        "missing_5m_bars_vs_grid": int(
            (agg.index[-1] - agg.index[0]) / pd.Timedelta(minutes=5) + 1 - counts.sum()
        )
        if len(agg)
        else 0,
    }
    return agg, info


# ---------------------------------------------------------------------------
# Divergence detector
# ---------------------------------------------------------------------------

def detect_signals(df: pd.DataFrame, params: StrategyParams = StrategyParams()) -> list[dict[str, Any]]:
    """Scan bars and return confirmed double/triple divergence signals.

    The scan is strictly causal. At bar t it only uses bars 0..t. A trough at
    bar k is known at bar k+1 (first shortening bar). A confirmed signal is
    known at the close of the confirmation bar; entry is at the next bar's open.
    """
    if params.chain_policy not in ("ignore_higher_low", "reset"):
        raise ValueError("chain_policy must be 'ignore_higher_low' or 'reset'")
    if params.price_low_mode not in ("swing", "trough_bar"):
        raise ValueError("price_low_mode must be 'swing' or 'trough_bar'")

    high = df["high"].to_numpy(dtype=np.float64)
    low = df["low"].to_numpy(dtype=np.float64)
    close = df["close"].to_numpy(dtype=np.float64)
    n = len(df)
    idx = df.index
    hist = macd_histogram(close, params.fast, params.slow, params.signal)
    signals: list[dict[str, Any]] = []

    for side in ("long", "short"):
        is_long = side == "long"
        anchor: dict[str, Any] | None = None
        chain_len = 0
        pending: dict[str, Any] | None = None

        for t in range(n):
            x = hist[t]
            if not np.isfinite(x):
                continue

            # 1) Advance an active confirmation sequence (created at bar t-1).
            if pending is not None:
                prev_h = hist[t - 1]
                progressed = (x > prev_h) if is_long else (x < prev_h)
                if progressed:
                    pending["stage"] += 1
                    if pending["stage"] >= params.confirmation_bars:
                        sig = dict(pending)
                        sig.update(
                            {
                                "side": side,
                                "confirm_bar": t,
                                "confirm_ts": idx[t],
                                "entry_bar": t + 1 if t + 1 < n else None,
                                "entry_ts": idx[t + 1] if t + 1 < n else None,
                            }
                        )
                        for k in ("stage",):
                            sig.pop(k, None)
                        signals.append(sig)
                        pending = None
                else:
                    pending = None

            # 2) Detect a histogram trough/peak at bar k = t-1, confirmed by bar t turning.
            if t >= 2:
                k = t - 1
                hk, hk_prev, hk_next = hist[k], hist[k - 1], x
                if not np.isfinite(hk_prev):
                    hk_prev = np.nan
                if is_long:
                    below_axis = hk < 0.0
                    pivot = (hk < hk_prev) if params.strict_pivot else (hk <= hk_prev)
                    turning = hk_next > hk and pivot
                else:
                    below_axis = hk > 0.0
                    pivot = (hk > hk_prev) if params.strict_pivot else (hk >= hk_prev)
                    turning = hk_next < hk and pivot

                if below_axis and turning and np.isfinite(hk_prev):
                    # Zero-axis crossing between the anchor trough and this trough.
                    if anchor is not None and params.zero_reset:
                        seg = hist[anchor["bar"] + 1 : k + 1]
                        if is_long:
                            crossed = bool(np.nanmax(seg) >= 0.0)
                        else:
                            crossed = bool(np.nanmin(seg) <= 0.0)
                        if crossed:
                            anchor = None
                            chain_len = 0

                    prev_anchor: dict[str, Any] | None = None
                    price: float
                    if anchor is None:
                        price = float(low[k] if is_long else high[k])
                        anchor = {"bar": k, "price": price, "hist": float(hk)}
                        chain_len = 1
                    else:
                        if params.price_low_mode == "swing":
                            seg_low = low[anchor["bar"] + 1 : k + 1]
                            seg_high = high[anchor["bar"] + 1 : k + 1]
                            price = float(np.nanmin(seg_low) if is_long else np.nanmax(seg_high))
                        else:
                            price = float(low[k] if is_long else high[k])
                        if is_long:
                            price_ok = price <= anchor["price"] * (1.0 - params.price_eps)
                        else:
                            price_ok = price >= anchor["price"] * (1.0 + params.price_eps)
                        depth_ok = abs(hk) <= (1.0 - params.depth_eps) * abs(anchor["hist"])

                        if params.chain_policy == "ignore_higher_low" and depth_ok and not price_ok:
                            # Shallower histogram at a non-lower low: not part of the
                            # lower-low sequence. Keep the anchor unchanged.
                            pass
                        elif price_ok and depth_ok:
                            prev_anchor = anchor
                            chain_len += 1
                            anchor = {"bar": k, "price": price, "hist": float(hk)}
                        else:
                            # Histogram not clearly shallower (similar or deeper):
                            # momentum did not weaken; restart the chain here.
                            chain_len = 1
                            anchor = {"bar": k, "price": price, "hist": float(hk)}

                    if (
                        prev_anchor is not None
                        and chain_len >= 2
                        and (params.triple_each or chain_len <= 3)
                    ):
                        kind = "double" if chain_len == 2 else "triple"
                        candidate = {
                            "kind": kind,
                            "chain_len": chain_len,
                            "trough_bar": k,
                            "trough_ts": idx[k],
                            "prev_bar": prev_anchor["bar"],
                            "prev_ts": idx[prev_anchor["bar"]],
                            "trough_hist": float(hk),
                            "prev_hist": float(prev_anchor["hist"]),
                            "trough_price": float(price),
                            "prev_price": float(prev_anchor["price"]),
                        }
                        if params.confirmation_bars <= 1:
                            sig = dict(candidate)
                            sig.update(
                                {
                                    "side": side,
                                    "confirm_bar": t,
                                    "confirm_ts": idx[t],
                                    "entry_bar": t + 1 if t + 1 < n else None,
                                    "entry_ts": idx[t + 1] if t + 1 < n else None,
                                }
                            )
                            signals.append(sig)
                        else:
                            candidate["stage"] = 1
                            pending = candidate

            # 3) A zero-axis close (or cross) ends the chain for future troughs.
            if params.zero_reset and anchor is not None:
                if (is_long and x >= 0.0) or ((not is_long) and x <= 0.0):
                    anchor = None
                    chain_len = 0

    signals.sort(
        key=lambda s: (
            s["entry_bar"] if s["entry_bar"] is not None else n + 1,
            s["confirm_bar"],
            s["side"],
        )
    )
    return signals


# ---------------------------------------------------------------------------
# Trade simulation and metrics
# ---------------------------------------------------------------------------

def _window_metrics(
    equity_curve: np.ndarray,
    initial_equity: float,
    trades: list[dict[str, Any]],
    exposure_bars: int,
    years: float,
) -> dict[str, Any]:
    curve = np.concatenate(([initial_equity], equity_curve))
    peaks = np.maximum.accumulate(curve)
    with np.errstate(divide="ignore", invalid="ignore"):
        dd = np.where(peaks > 0, (peaks - curve) / peaks, 0.0)
    max_dd = float(np.max(dd)) if len(dd) else 0.0
    final_equity = float(curve[-1])
    total_return = final_equity / initial_equity - 1.0
    if final_equity > 0 and years > 0:
        annualized = float((final_equity / initial_equity) ** (1.0 / years) - 1.0)
    else:
        annualized = None

    pnls = [t["pnl"] for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    breakeven = [p for p in pnls if p == 0]
    gross_profit = float(sum(wins))
    gross_loss = float(-sum(losses))
    if not trades:
        profit_factor = None
    elif gross_loss > 0:
        profit_factor = gross_profit / gross_loss
    elif gross_profit > 0:
        profit_factor = None  # no losing trades: infinite (documented)
    else:
        profit_factor = 0.0

    win_trades = [t for t in trades if t["pnl"] > 0]
    loss_trades = [t for t in trades if t["pnl"] < 0]

    def _mean(vals: list[float]) -> float | None:
        return float(np.mean(vals)) if vals else None

    def _median(vals: list[float]) -> float | None:
        return float(np.median(vals)) if vals else None

    win_r = [t["r_multiple"] for t in win_trades if t["r_multiple"] is not None]
    loss_r = [t["r_multiple"] for t in loss_trades if t["r_multiple"] is not None]

    return {
        "trades_total": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "breakeven": len(breakeven),
        "win_rate": (len(wins) / len(trades)) if trades else None,
        "profit_factor": profit_factor,
        "total_return": float(total_return),
        "annualized_return": annualized,
        "max_drawdown": max_dd,
        "avg_win_R": _mean(win_r),
        "avg_loss_R": _mean(loss_r),
        "median_win_R": _median(win_r),
        "median_loss_R": _median(loss_r),
        "avg_win_account_pct": _mean([t["pnl_pct"] for t in win_trades]),
        "avg_loss_account_pct": _mean([t["pnl_pct"] for t in loss_trades]),
        "exposure": (exposure_bars / len(equity_curve)) if len(equity_curve) else None,
        "final_equity": final_equity,
        "years": float(years),
    }


def simulate_run(
    df: pd.DataFrame,
    signals: list[dict[str, Any]],
    window_start: str | pd.Timestamp,
    timeframe: str,
    run_id: str,
    strategy: StrategyParams = StrategyParams(),
    costs: CostParams = CostParams(),
    trade: TradeParams = TradeParams(),
) -> dict[str, Any]:
    """Simulate one backtest run (one timeframe, window, cost and sizing mode)."""
    if timeframe not in TIMEFRAMES:
        raise ValueError(f"unsupported timeframe: {timeframe}")
    if trade.sizing not in ("fixed_notional", "risk_1pct"):
        raise ValueError("sizing must be 'fixed_notional' or 'risk_1pct'")
    if trade.exit_mode not in ("target", "trailing"):
        raise ValueError("exit_mode must be 'target' or 'trailing'")

    n = len(df)
    idx = df.index
    o = df["open"].to_numpy(dtype=np.float64)
    h = df["high"].to_numpy(dtype=np.float64)
    l = df["low"].to_numpy(dtype=np.float64)
    c = df["close"].to_numpy(dtype=np.float64)
    bar_interval = TIMEFRAMES[timeframe]["delta"]
    ws = pd.Timestamp(window_start)
    if ws.tzinfo is None:
        ws = ws.tz_localize("UTC")
    else:
        ws = ws.tz_convert("UTC")
    start_idx = int(idx.searchsorted(ws, side="left"))
    if start_idx >= n:
        raise ValueError(f"window start {ws} is after the last bar {idx[-1]}")
    nb = n - start_idx
    equity0 = float(trade.initial_equity)
    years = (idx[-1] + bar_interval - idx[start_idx]).total_seconds() / (365.25 * 86400.0)

    atr = compute_atr(h, l, c, trade.atr_period) if trade.stop_atr_mult > 0 else None
    slip = (costs.slippage_ticks * costs.tick_size) if costs.enabled else 0.0
    fee_rate = costs.fee_rate if costs.enabled else 0.0

    equity_curve = np.full(nb, equity0, dtype=np.float64)
    equity = equity0
    cursor = 0
    last_exit_bar = start_idx - 1
    exposure_bars = 0
    trades: list[dict[str, Any]] = []
    signal_records: list[dict[str, Any]] = []
    counts = {
        "signals_total": 0,
        "signals_double": 0,
        "signals_triple": 0,
        "signals_long": 0,
        "signals_short": 0,
        "signals_no_next_bar": 0,
        "skipped_position_open": 0,
        "skipped_invalid_stop": 0,
        "skipped_no_equity": 0,
    }

    ordered = sorted(
        signals,
        key=lambda s: (
            s["entry_bar"] if s["entry_bar"] is not None else n + 1,
            s["confirm_bar"],
            s["side"],
        ),
    )

    for sig in ordered:
        e = sig["entry_bar"]
        cbar = sig["confirm_bar"]
        if e is None or e >= n:
            if cbar >= start_idx:
                counts["signals_no_next_bar"] += 1
                if sig["kind"] == "triple":
                    rec = _signal_record(sig, idx, run_id, "skipped_no_next_bar", None)
                    signal_records.append(rec)
            continue
        if e < start_idx:
            continue
        is_long = sig["side"] == "long"
        sign = 1.0 if is_long else -1.0

        counts["signals_total"] += 1
        counts[f"signals_{sig['kind']}"] += 1
        counts[f"signals_{sig['side']}"] += 1

        status = "traded"
        trade_rec: dict[str, Any] | None = None

        if e <= last_exit_bar:
            status = "skipped_position_open"
            counts["skipped_position_open"] += 1
        else:
            entry_ref = float(o[e])
            stop_base = float(l[cbar] if is_long else h[cbar])
            stop_ref = stop_base
            if trade.stop_atr_mult > 0:
                a = atr[cbar]
                if np.isfinite(a):
                    stop_ref = stop_base - sign * trade.stop_atr_mult * float(a)
                else:
                    stop_ref = np.nan
            valid = np.isfinite(stop_ref) and (
                (entry_ref > stop_ref) if is_long else (entry_ref < stop_ref)
            )
            equity_before = float(equity)
            if not valid:
                status = "skipped_invalid_stop"
                counts["skipped_invalid_stop"] += 1
            elif trade.sizing == "risk_1pct" and equity_before <= 0:
                status = "skipped_no_equity"
                counts["skipped_no_equity"] += 1
            else:
                entry_fill = entry_ref + sign * slip
                r_dist = abs(entry_ref - stop_ref)
                if trade.sizing == "fixed_notional":
                    size = equity0 / entry_fill
                    pnl_base = equity0
                else:
                    stop_dist_fill = abs(entry_fill - stop_ref)
                    risk_amount = trade.risk_pct * equity_before
                    size_risk = risk_amount / stop_dist_fill
                    size_cap = trade.max_leverage * equity_before / entry_fill
                    size = min(size_risk, size_cap)
                    pnl_base = equity_before

                entry_fee = fee_rate * size * entry_fill
                target_ref: float | None = None
                if trade.exit_mode == "target":
                    target_ref = entry_ref + sign * trade.target_r * r_dist
                trail_distance = trade.trailing_r * r_dist

                stop_active = stop_ref
                exit_raw = np.nan
                exit_reason = ""
                x = n - 1
                exited = False
                for j in range(e, n):
                    op, hi, lo = float(o[j]), float(h[j]), float(l[j])
                    if is_long:
                        if op <= stop_active:
                            exit_raw = op
                            exit_reason = "trailing_stop" if trade.exit_mode == "trailing" else "stop_loss"
                            x = j
                            exited = True
                            break
                        hit_stop = lo <= stop_active
                        hit_target = trade.exit_mode == "target" and op >= target_ref
                        if hit_target:
                            exit_raw = op
                            exit_reason = "take_profit"
                            x = j
                            exited = True
                            break
                        if hit_stop and trade.exit_mode == "target" and hi >= target_ref:
                            # Both stop and target inside the bar: assume stop first.
                            exit_raw = stop_active
                            exit_reason = "stop_loss"
                            x = j
                            exited = True
                            break
                        if hit_stop:
                            exit_raw = stop_active
                            exit_reason = "trailing_stop" if trade.exit_mode == "trailing" else "stop_loss"
                            x = j
                            exited = True
                            break
                        if trade.exit_mode == "target" and hi >= target_ref:
                            exit_raw = float(target_ref)
                            exit_reason = "take_profit"
                            x = j
                            exited = True
                            break
                    else:
                        if op >= stop_active:
                            exit_raw = op
                            exit_reason = "trailing_stop" if trade.exit_mode == "trailing" else "stop_loss"
                            x = j
                            exited = True
                            break
                        hit_stop = hi >= stop_active
                        hit_target = trade.exit_mode == "target" and op <= target_ref
                        if hit_target:
                            exit_raw = op
                            exit_reason = "take_profit"
                            x = j
                            exited = True
                            break
                        if hit_stop and trade.exit_mode == "target" and lo <= target_ref:
                            exit_raw = stop_active
                            exit_reason = "stop_loss"
                            x = j
                            exited = True
                            break
                        if hit_stop:
                            exit_raw = stop_active
                            exit_reason = "trailing_stop" if trade.exit_mode == "trailing" else "stop_loss"
                            x = j
                            exited = True
                            break
                        if trade.exit_mode == "target" and lo <= target_ref:
                            exit_raw = float(target_ref)
                            exit_reason = "take_profit"
                            x = j
                            exited = True
                            break
                    if trade.exit_mode == "trailing":
                        # Ratchet at this bar's close; active from the next bar.
                        if is_long:
                            stop_active = max(stop_active, hi - trail_distance)
                        else:
                            stop_active = min(stop_active, lo + trail_distance)
                if not exited:
                    x = n - 1
                    exit_raw = float(c[x])
                    exit_reason = "end_of_data"

                exit_fill = float(exit_raw) - sign * slip
                exit_fee = fee_rate * size * exit_fill
                fees = entry_fee + exit_fee
                pnl = sign * size * (exit_fill - entry_fill) - fees
                risk_dollars = abs(entry_fill - stop_ref) * size
                r_multiple = (pnl / risk_dollars) if risk_dollars > 0 else None

                # Mark-to-market equity curve: flat before entry, unrealized at
                # each close until exit, realized at the exit bar.
                e_rel = e - start_idx
                eq_curve_start = cursor
                if e_rel > eq_curve_start:
                    equity_curve[eq_curve_start:e_rel] = equity
                for j in range(e, x):
                    unreal = sign * size * (float(c[j]) - entry_fill)
                    equity_curve[j - start_idx] = equity_before - entry_fee + unreal
                equity_curve[x - start_idx] = equity_before + pnl
                cursor = x - start_idx + 1
                equity = equity_before + pnl
                last_exit_bar = x
                exposure_bars += (x - e + 1)

                trade_rec = {
                    "run_id": run_id,
                    "kind": sig["kind"],
                    "side": sig["side"],
                    "chain_len": sig["chain_len"],
                    "signal_confirm_ts": idx[cbar].isoformat(),
                    "signal_entry_ts": idx[e].isoformat(),
                    "entry_bar": int(e),
                    "confirm_bar": int(cbar),
                    "prev_trough_ts": idx[sig["prev_bar"]].isoformat(),
                    "trough_ts": idx[sig["trough_bar"]].isoformat(),
                    "prev_hist": float(sig["prev_hist"]),
                    "trough_hist": float(sig["trough_hist"]),
                    "prev_price": float(sig["prev_price"]),
                    "trough_price": float(sig["trough_price"]),
                    "entry_ref": entry_ref,
                    "entry": float(entry_fill),
                    "stop": float(stop_ref),
                    "target": float(target_ref) if target_ref is not None else None,
                    "exit": exit_fill,
                    "exit_ts": idx[x].isoformat(),
                    "exit_bar": int(x),
                    "exit_reason": exit_reason,
                    "bars_held": int(x - e + 1),
                    "size": float(size),
                    "notional_entry": float(size * entry_fill),
                    "risk_dollars": float(risk_dollars),
                    "fees": float(fees),
                    "pnl": float(pnl),
                    "pnl_pct": float(100.0 * pnl / pnl_base),
                    "r_multiple": float(r_multiple) if r_multiple is not None else None,
                    "won": bool(pnl > 0),
                    "equity_before": float(equity_before),
                    "equity_after": float(equity_before + pnl),
                }
                trades.append(trade_rec)

        rec = _signal_record(sig, idx, run_id, status, trade_rec)
        signal_records.append(rec)

    if cursor < nb:
        equity_curve[cursor:] = equity

    metrics = _window_metrics(equity_curve, equity0, trades, exposure_bars, years)
    metrics.update(counts)
    metrics["trades_double"] = sum(1 for t in trades if t["kind"] == "double")
    metrics["trades_triple"] = sum(1 for t in trades if t["kind"] == "triple")
    metrics["trades_long"] = sum(1 for t in trades if t["side"] == "long")
    metrics["trades_short"] = sum(1 for t in trades if t["side"] == "short")
    metrics["trades_triple_long"] = sum(
        1 for t in trades if t["kind"] == "triple" and t["side"] == "long"
    )
    metrics["trades_triple_short"] = sum(
        1 for t in trades if t["kind"] == "triple" and t["side"] == "short"
    )
    metrics["triple_wins"] = sum(1 for t in trades if t["kind"] == "triple" and t["won"])
    metrics["triple_losses"] = sum(
        1 for t in trades if t["kind"] == "triple" and t["pnl"] < 0
    )
    metrics["window_start"] = ws.isoformat()
    metrics["first_bar"] = idx[start_idx].isoformat()
    metrics["window_end"] = (idx[-1] + bar_interval).isoformat()
    metrics["costs_enabled"] = bool(costs.enabled)
    metrics["sizing"] = trade.sizing
    metrics["exit_mode"] = trade.exit_mode
    metrics["target_r"] = trade.target_r if trade.exit_mode == "target" else None
    metrics["trailing_r"] = trade.trailing_r if trade.exit_mode == "trailing" else None
    metrics["stop_atr_mult"] = trade.stop_atr_mult
    metrics["run_id"] = run_id
    metrics["timeframe"] = timeframe

    # Triple signals (traded and skipped) with full trade details when traded.
    triple_signals = [r for r in signal_records if r["kind"] == "triple"]
    metrics["triple_signals_detail"] = triple_signals
    return {"metrics": metrics, "trades": trades, "signal_records": signal_records}


def _signal_record(
    sig: dict[str, Any],
    idx: pd.DatetimeIndex,
    run_id: str,
    status: str,
    trade_rec: dict[str, Any] | None,
) -> dict[str, Any]:
    e = sig["entry_bar"]
    cbar = sig["confirm_bar"]
    base: dict[str, Any] = {
        "run_id": run_id,
        "kind": sig["kind"],
        "side": sig["side"],
        "chain_len": int(sig["chain_len"]),
        "confirm_ts": idx[cbar].isoformat(),
        "entry_ts": idx[e].isoformat() if e is not None and e < len(idx) else None,
        "prev_trough_ts": idx[sig["prev_bar"]].isoformat(),
        "trough_ts": idx[sig["trough_bar"]].isoformat(),
        "prev_hist": float(sig["prev_hist"]),
        "trough_hist": float(sig["trough_hist"]),
        "prev_price": float(sig["prev_price"]),
        "trough_price": float(sig["trough_price"]),
        "status": status,
    }
    if trade_rec is not None:
        for key in (
            "entry_ref",
            "entry",
            "stop",
            "target",
            "exit",
            "exit_ts",
            "exit_reason",
            "pnl",
            "pnl_pct",
            "r_multiple",
            "won",
        ):
            base[key] = trade_rec[key]
    base["traded"] = trade_rec is not None
    return base


def jsonable(value: Any) -> Any:
    """Convert numpy / pandas / NaN values into strict JSON-compatible objects."""
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        value = float(value)
    if isinstance(value, float):
        if not np.isfinite(value):
            return None
        return value
    return value
