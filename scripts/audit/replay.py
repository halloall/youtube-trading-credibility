"""Small independent replayer for the ten audited backtest specs.

This module deliberately does not import anything from ``src.backtest``.
It reads the stored YAML specs, the stored Parquet price files, the FOMC
calendar file and the daily close-only / manifest rules, then rebuilds the
signals, fills, fees, sizing, stops, targets and exits from scratch.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OHLC_START = "2000-01-01"

OHLC_ENTRY_BLOCKS = {
    "always",
    "breakout",
    "momentum_cross",
    "fomc_entry",
    "outside_bar",
    "body_multiple",
    "close_beyond_prev_extreme",
    "ma_cross",
    "calendar_entry",
}
OHLC_STOP_BLOCKS = {"signal_bar_extreme", "signal_bar_extreme_atr", "prev_bar_extreme_atr"}
OHLC_TARGET_BLOCKS = {"swing_level"}
OHLC_EXIT_BLOCKS = {"prev_high_exit", "fpo_exit"}


def load_spec(claim_id: str, root: Path = ROOT) -> dict[str, Any]:
    path = root / "specs" / f"{claim_id}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _resample_5m(df: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    rules = {"1h": ("1h", 12), "4h": ("4h", 48), "1d": ("1D", 288)}
    if timeframe not in rules:
        raise ValueError(f"unsupported resample timeframe: {timeframe}")
    rule, _expected = rules[timeframe]
    kwargs: dict[str, Any] = {"label": "left", "closed": "left"}
    if timeframe != "1d":
        kwargs["origin"] = "epoch"
    agg = df.resample(rule, **kwargs).agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    counts = df["open"].resample(rule, **kwargs).count()
    return agg.loc[counts > 0]


def _manifest_exclusion(root: Path, ticker: str) -> str | None:
    path = root / "data" / "manifest.json"
    if not path.is_file():
        return None
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    exclusions = (manifest.get("datasets") or {}).get("daily_us_stocks", {}).get("exclusions") or {}
    rule = exclusions.get(ticker) or exclusions.get(ticker.upper())
    if isinstance(rule, dict) and rule.get("start_date"):
        return str(rule["start_date"])
    return None


def load_bars(spec: dict[str, Any], root: Path = ROOT) -> pd.DataFrame:
    venue = str(spec["venue"])
    timeframe = str(spec["timeframe"])
    asset = str(spec["asset"])
    if venue == "yahoo":
        path = root / "data" / "daily" / f"ticker={asset}" / "part.parquet"
        raw = pd.read_parquet(path)
        exclusion = _manifest_exclusion(root, asset)
        if exclusion:
            dates = pd.to_datetime(raw["date"], utc=True)
            raw = raw.loc[dates >= pd.Timestamp(exclusion, tz="UTC")].reset_index(drop=True)
        raw = raw.sort_values("date").drop_duplicates("date", keep="last")
        dt = pd.to_datetime(raw["date"], utc=True)
        raw = raw.set_index(dt)
        raw.index.name = "date"
        bars = raw[["open", "high", "low", "close", "volume"]].astype(float)
        if timeframe not in ("1d",):
            raise ValueError(f"auditor supports daily yahoo specs, got {timeframe}")
        return bars
    if venue == "binance_btc":
        path = root / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet"
        raw = pd.read_parquet(path)
        raw = raw.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
        raw = raw.set_index("timestamp")
        idx = pd.DatetimeIndex(raw.index)
        raw.index = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
        raw = raw[["open", "high", "low", "close", "volume"]].astype(float)
        return _resample_5m(raw, timeframe)
    if venue == "nasdaq_intraday":
        direct = root / "data" / "intraday" / f"interval={timeframe}" / f"symbol={asset}" / "part.parquet"
        fallback = root / "data" / "intraday" / "interval=5m" / f"symbol={asset}" / "part.parquet"
        path = direct if direct.is_file() else fallback
        raw = pd.read_parquet(path)
        raw = raw.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
        raw = raw.set_index("timestamp")
        idx = pd.DatetimeIndex(raw.index)
        raw.index = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
        raw = raw[["open", "high", "low", "close", "volume"]].astype(float)
        if path == direct:
            return raw
        return _resample_5m(raw, timeframe)
    raise ValueError(f"unsupported venue: {venue}")


def _block_uses_ohlc(block: dict[str, Any] | None) -> bool:
    if not isinstance(block, dict):
        return False
    kind = block.get("block")
    # Conservative: every supported block in this audit except close-only rules
    # is treated according to whether it reads open/high/low.
    if kind in {"always", "ma_cross", "momentum_cross", "calendar_entry", "time_of_day_exit", "same_bar_close_exit", "ma_cross_exit"}:
        return False
    if kind in {"breakout", "fomc_entry", "outside_bar", "body_multiple", "close_beyond_prev_extreme"}:
        return True
    if kind in {"prev_high_exit", "fpo_exit"}:
        return True
    if kind in OHLC_STOP_BLOCKS or kind in OHLC_TARGET_BLOCKS:
        return True
    return kind in OHLC_ENTRY_BLOCKS or kind in OHLC_EXIT_BLOCKS


def spec_uses_ohlc(spec: dict[str, Any]) -> bool:
    for key in ("entry", "exit"):
        for block in spec.get(key) or []:
            if _block_uses_ohlc(block):
                return True
    return _block_uses_ohlc(spec.get("stop")) or _block_uses_ohlc(spec.get("target"))


def close_only_rule_applies(spec: dict[str, Any]) -> bool:
    return spec.get("venue") == "yahoo" and spec.get("timeframe") in ("1d", "weekly", "monthly")


def close_only_mask(bars: pd.DataFrame, spec: dict[str, Any]) -> np.ndarray:
    o = bars["open"].to_numpy(dtype=float)
    h = bars["high"].to_numpy(dtype=float)
    l = bars["low"].to_numpy(dtype=float)
    c = bars["close"].to_numpy(dtype=float)
    raw = (o == h) & (h == l) & (l == c)
    if not close_only_rule_applies(spec):
        return np.zeros(len(bars), dtype=bool)
    return raw


def window_indices(bars: pd.DataFrame, spec: dict[str, Any]) -> tuple[int, int]:
    data = spec["data"]
    start = pd.Timestamp(data["start"])
    start = start.tz_localize("UTC") if start.tzinfo is None else start.tz_convert("UTC")
    end_raw = data.get("end")
    end = None if end_raw is None else pd.Timestamp(end_raw)
    if end is not None:
        end = end.tz_localize("UTC") if end.tzinfo is None else end.tz_convert("UTC")
    if spec_uses_ohlc(spec) and close_only_rule_applies(spec):
        mask = close_only_mask(bars, spec)
        cutoff = pd.Timestamp(DEFAULT_OHLC_START, tz="UTC")
        if bool((mask & (bars.index < cutoff)).any()):
            if start < cutoff:
                start = cutoff
    start_idx = int(bars.index.searchsorted(start, side="left"))
    end_idx = len(bars) if end is None else int(bars.index.searchsorted(end, side="left"))
    return start_idx, min(end_idx, len(bars))


def sma(values: np.ndarray, period: int) -> np.ndarray:
    return pd.Series(values, dtype=float).rolling(period, min_periods=period).mean().to_numpy()


def _prev(values: np.ndarray) -> np.ndarray:
    out = np.full(len(values), np.nan, dtype=float)
    if len(values) > 1:
        out[1:] = values[:-1]
    return out


def ma_cross(close: np.ndarray, fast_period: int, slow_period: int, direction: str) -> np.ndarray:
    fast = sma(close, fast_period)
    slow = sma(close, slow_period)
    fp, sp = _prev(fast), _prev(slow)
    finite = np.isfinite(fast) & np.isfinite(slow) & np.isfinite(fp) & np.isfinite(sp)
    if direction == "bullish":
        return finite & (fast > slow) & (fp <= sp)
    return finite & (fast < slow) & (fp >= sp)


def momentum_cross(close: np.ndarray, lookback: int, value: float, direction: str) -> np.ndarray:
    n = len(close)
    mom = np.full(n, np.nan, dtype=float)
    if n > lookback:
        mom[lookback:] = close[lookback:] - close[:-lookback]
    pm = _prev(mom)
    finite = np.isfinite(mom) & np.isfinite(pm)
    if direction == "bullish":
        return finite & (mom > value) & (pm <= value)
    return finite & (mom < value) & (pm >= value)


def breakout_mask(high: np.ndarray, low: np.ndarray, close: np.ndarray, lookback: int, level: str) -> np.ndarray:
    prior_h = pd.Series(high, dtype=float).rolling(lookback, min_periods=lookback).max().shift(1).to_numpy()
    prior_l = pd.Series(low, dtype=float).rolling(lookback, min_periods=lookback).min().shift(1).to_numpy()
    pc = _prev(close)
    if level == "high":
        return np.isfinite(prior_h) & np.isfinite(pc) & (close > prior_h) & (pc <= prior_h)
    return np.isfinite(prior_l) & np.isfinite(pc) & (close < prior_l) & (pc >= prior_l)


def prev_high_exit(high: np.ndarray, close: np.ndarray, lookback: int) -> np.ndarray:
    prior = np.full(len(close), np.nan, dtype=float)
    if len(close) > lookback:
        prior[lookback:] = high[:-lookback]
    return np.isfinite(close) & np.isfinite(prior) & (close > prior)


def calendar_entry_mask(block: dict[str, Any], index: pd.DatetimeIndex) -> np.ndarray:
    idx = index.tz_convert("UTC") if index.tz is not None else index.tz_localize("UTC")
    rule = str(block["rule"])
    month_raw = block.get("month", "any")
    base = np.ones(len(idx), dtype=bool) if month_raw == "any" else np.asarray(idx.month == int(month_raw))
    if rule == "day_before_nth_weekday":
        nth = int(block["nth"])
        weekday = int(block["weekday"])
        target = base & (idx.day_of_week.to_numpy() == weekday) & (idx.day.to_numpy() > 7 * (nth - 1)) & (
            idx.day.to_numpy() <= 7 * nth
        )
        out = np.zeros(len(idx), dtype=bool)
        if len(idx) > 1:
            out[:-1] = target[1:]
        return out
    raise ValueError(f"auditor does not implement calendar rule {rule}")


def time_of_day_mask(index: pd.DatetimeIndex, time_et: str) -> np.ndarray:
    et = index.tz_convert(ZoneInfo("America/New_York"))
    hh, mm = [int(x) for x in time_et.split(":")]
    minutes = et.hour.to_numpy() * 60 + et.minute.to_numpy()
    return minutes >= hh * 60 + mm


def fomc_entry_mask(block: dict[str, Any], index: pd.DatetimeIndex, close: np.ndarray, root: Path) -> np.ndarray:
    et = index.tz_convert(ZoneInfo("America/New_York"))
    dates = pd.DatetimeIndex(et.tz_localize(None).normalize())
    uniq: list[pd.Timestamp] = []
    last_pos: list[int] = []
    for i, d in enumerate(dates):
        if not uniq or d != uniq[-1]:
            uniq.append(d)
            last_pos.append(i)
        else:
            last_pos[-1] = i
    out = np.zeros(len(index), dtype=bool)
    if not uniq:
        return out
    calendar_path = root / str(block.get("calendar_file") or "config/fomc_decision_dates.json")
    fomc_dates = {pd.Timestamp(d).normalize() for d in json.loads(calendar_path.read_text(encoding="utf-8")).get("dates", [])}
    daily_close = np.array([close[pos] for pos in last_pos], dtype=float)
    low_lb = int(block.get("low_lookback", 5))
    high_lbs = [int(x) for x in (block.get("avoid_high_lookbacks") or [10, 20])]
    for k, d in enumerate(uniq):
        if k + 1 >= len(uniq):
            continue
        if uniq[k + 1] not in fomc_dates:
            continue
        if k + 1 < low_lb:
            continue
        cur = float(daily_close[k])
        if not np.isfinite(cur):
            continue
        window_low = daily_close[k - low_lb + 1 : k + 1]
        if not np.all(np.isfinite(window_low)) or cur > float(np.min(window_low)):
            continue
        avoid = False
        for lb in high_lbs:
            start = max(0, k + 1 - lb)
            win = daily_close[start : k + 1]
            if len(win) and np.all(np.isfinite(win)) and cur >= float(np.max(win)):
                avoid = True
                break
        if avoid:
            continue
        out[last_pos[k]] = True
    return out


def true_range(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    n = len(close)
    tr = np.full(n, np.nan, dtype=float)
    if n == 0:
        return tr
    tr[0] = high[0] - low[0]
    if n > 1:
        prev_c = close[:-1]
        tr[1:] = np.maximum(
            high[1:] - low[1:],
            np.maximum(np.abs(high[1:] - prev_c), np.abs(low[1:] - prev_c)),
        )
    return tr


def atr_sma(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int) -> np.ndarray:
    return sma(true_range(high, low, close), period)


def entry_block_mask(block: dict[str, Any], side: str, bars: pd.DataFrame, close: np.ndarray, root: Path) -> np.ndarray:
    kind = block["block"]
    o = bars["open"].to_numpy(dtype=float)
    h = bars["high"].to_numpy(dtype=float)
    l = bars["low"].to_numpy(dtype=float)
    idx = bars.index
    if kind == "always":
        return np.ones(len(bars), dtype=bool)
    if kind == "calendar_entry":
        return calendar_entry_mask(block, idx)
    if kind == "ma_cross":
        direction = block.get("direction", "bullish")
        return ma_cross(close, int(block["fast_period"]), int(block["slow_period"]), direction)
    if kind == "momentum_cross":
        direction = block.get("direction", "bullish" if side == "long" else "bearish")
        return momentum_cross(close, int(block.get("lookback", 10)), float(block.get("value", 0.0)), direction)
    if kind == "breakout":
        level = block.get("level", "high" if side == "long" else "low")
        return breakout_mask(h, l, close, int(block.get("lookback", 20)), level)
    if kind == "fomc_entry":
        return fomc_entry_mask(block, idx, close, root)
    if kind == "outside_bar":
        hp, lp = _prev(h), _prev(l)
        return np.isfinite(hp) & np.isfinite(lp) & (h > hp) & (l < lp)
    if kind == "body_multiple":
        body = np.abs(close - o)
        prev_body = _prev(body)
        multiple = float(block["multiple"])
        return np.isfinite(prev_body) & (prev_body > 0) & (body >= multiple * prev_body)
    if kind == "close_beyond_prev_extreme":
        hp, lp = _prev(h), _prev(l)
        finite = np.isfinite(hp) & np.isfinite(lp)
        if side == "long":
            return finite & (close < lp)
        return finite & (close > hp)
    raise ValueError(f"auditor does not implement entry block {kind}")


def build_exit_events(block: dict[str, Any], side: str, bars: pd.DataFrame, close: np.ndarray) -> tuple[str, np.ndarray] | None:
    kind = block["block"]
    if kind == "same_bar_close_exit":
        return kind, np.ones(len(bars), dtype=bool)
    if kind == "ma_cross_exit":
        direction = block.get("direction", "bearish")
        return kind, ma_cross(close, int(block["fast_period"]), int(block["slow_period"]), direction)
    if kind == "prev_high_exit":
        return kind, prev_high_exit(bars["high"].to_numpy(dtype=float), close, int(block.get("lookback", 1)))
    if kind == "time_of_day_exit":
        return kind, time_of_day_mask(bars.index, str(block.get("time_et", "13:00")))
    if kind == "fpo_exit":
        return None
    raise ValueError(f"auditor does not implement exit block {kind}")


def stop_price(
    block: dict[str, Any],
    side: str,
    sig_bar: int,
    bars: pd.DataFrame,
    atr_values: np.ndarray | None,
) -> float:
    low = bars["low"].to_numpy(dtype=float)
    high = bars["high"].to_numpy(dtype=float)
    kind = block["block"]
    if kind == "signal_bar_extreme":
        return float(low[sig_bar]) if side == "long" else float(high[sig_bar])
    if kind == "prev_bar_extreme_atr":
        prev = sig_bar - 1
        if prev < 0 or atr_values is None:
            return float("nan")
        a = float(atr_values[sig_bar])
        if not np.isfinite(a):
            return float("nan")
        mult = float(block.get("atr_mult", 1.0))
        return float(low[prev] - mult * a) if side == "long" else float(high[prev] + mult * a)
    raise ValueError(f"auditor does not implement stop block {kind}")


def target_ladder(
    block: dict[str, Any],
    side: str,
    entry_ref: float,
    stop_ref: float,
) -> list[dict[str, float]]:
    kind = block["block"]
    if kind == "none":
        return []
    if kind != "r_ladder":
        raise ValueError(f"auditor does not implement target block {kind}")
    sign = 1.0 if side == "long" else -1.0
    risk = abs(entry_ref - stop_ref)
    legs: list[dict[str, float]] = []
    for leg in block.get("legs") or []:
        legs.append(
            {
                "price": float(entry_ref + sign * float(leg["r_multiple"]) * risk),
                "r_multiple": float(leg["r_multiple"]),
                "fraction": float(leg["fraction"]),
                "filled": False,
            }
        )
    return legs


def prepare_signals(bars: pd.DataFrame, spec: dict[str, Any], root: Path = ROOT) -> dict[str, Any]:
    close = bars["close"].to_numpy(dtype=float)
    o = bars["open"].to_numpy(dtype=float)
    h = bars["high"].to_numpy(dtype=float)
    l = bars["low"].to_numpy(dtype=float)
    side_spec = spec["side"]
    sides = ["long", "short"] if side_spec == "both" else [side_spec]
    uses_ohlc = spec_uses_ohlc(spec)
    close_only = close_only_mask(bars, spec) if close_only_rule_applies(spec) else np.zeros(len(bars), dtype=bool)
    signals: dict[str, np.ndarray] = {}
    for side in sides:
        mask = np.ones(len(bars), dtype=bool)
        for block in spec.get("entry") or []:
            mask &= entry_block_mask(block, side, bars, close, root)
        if uses_ohlc:
            mask &= ~close_only
        signals[side] = mask
    exit_events: list[tuple[str, np.ndarray]] = []
    fpo = False
    for block in spec.get("exit") or []:
        if block.get("block") == "fpo_exit":
            fpo = True
            continue
        ev = build_exit_events(block, sides[0], bars, close)
        if ev is not None:
            exit_events.append(ev)
    atr_values = None
    stop = spec["stop"]
    if stop["block"] == "prev_bar_extreme_atr":
        atr_values = atr_sma(h, l, close, int(stop.get("atr_period", 14)))
    return {
        "sides": sides,
        "signals": signals,
        "exit_events": exit_events,
        "exit_fpo": fpo,
        "close_only": close_only,
        "uses_ohlc": uses_ohlc,
        "atr": atr_values,
        "high": h,
        "low": l,
        "open": o,
        "close": close,
    }


def simulate(
    bars: pd.DataFrame,
    spec: dict[str, Any],
    prepared: dict[str, Any],
    cost_bps_side: float,
    start_idx: int,
    end_idx: int,
) -> dict[str, Any]:
    """Bar-by-bar independent simulation at one cost level."""
    o = prepared["open"]
    h = prepared["high"]
    l = prepared["low"]
    c = prepared["close"]
    close_only = prepared["close_only"]
    uses_ohlc = prepared["uses_ohlc"]
    close_only_rule = close_only_rule_applies(spec)
    atr_values = prepared["atr"]
    index = bars.index
    sides = prepared["sides"]
    signals = prepared["signals"]
    exit_events = prepared["exit_events"]
    exit_fpo = bool(prepared["exit_fpo"])

    timing = str(spec.get("entry_timing", "next_open"))
    costs = spec["costs"]
    fee_rate = float(cost_bps_side) / 10000.0
    tick_size = float(costs.get("tick_size", 0.01))
    slip = float(costs.get("slippage_ticks", 1.0)) * tick_size
    sizing = spec["sizing"]
    risk_pct = float(sizing.get("risk_pct", 1.0)) / 100.0
    initial_equity = float(sizing.get("initial_equity", 10000.0))
    max_leverage = min(float(sizing.get("max_leverage", 1.0)), 1.0)
    equity = initial_equity
    stop = spec["stop"]
    target_block = spec["target"]

    pending: dict[str, Any] | None = None
    position: dict[str, Any] | None = None
    trades: list[dict[str, Any]] = []
    counts = {
        "signals_total": 0,
        "signals_long": 0,
        "signals_short": 0,
        "skipped_position_open": 0,
        "skipped_invalid_stop": 0,
        "skipped_no_next_bar": 0,
        "skipped_close_only": 0,
    }

    def close_only_bar(i: int) -> bool:
        return bool(uses_ohlc and close_only_rule and close_only[i])

    def open_position(side: str, sig_bar: int, entry_bar: int, entry_raw: float, equity_before: float) -> tuple[dict[str, Any] | None, str | None]:
        sign = 1.0 if side == "long" else -1.0
        if uses_ohlc and close_only_rule and close_only[entry_bar]:
            return None, "skipped_close_only"
        stop_ref = stop_price(stop, side, sig_bar, bars, atr_values)
        if not np.isfinite(stop_ref) or stop_ref <= 0:
            return None, "skipped_invalid_stop"
        entry_fill = float(entry_raw) + sign * slip
        if not np.isfinite(entry_fill) or entry_fill <= 0 or not np.isfinite(entry_raw):
            return None, "skipped_invalid_stop"
        if (sign > 0 and float(entry_raw) <= stop_ref) or (sign < 0 and float(entry_raw) >= stop_ref):
            return None, "skipped_invalid_stop"
        if equity_before <= 0:
            return None, "skipped_invalid_stop"
        risk_amount = risk_pct * equity_before
        stop_dist_fill = abs(entry_fill - stop_ref)
        if stop_dist_fill <= 0 or not np.isfinite(stop_dist_fill):
            return None, "skipped_invalid_stop"
        size = min(risk_amount / stop_dist_fill, max_leverage * equity_before / entry_fill)
        if not np.isfinite(size) or size <= 0:
            return None, "skipped_invalid_stop"
        targets = target_ladder(target_block, side, float(entry_raw), stop_ref)
        entry_fee = fee_rate * size * entry_fill
        return {
            "side": side,
            "sign": sign,
            "sig_bar": int(sig_bar),
            "entry_bar": int(entry_bar),
            "entry_ref": float(entry_raw),
            "entry_fill": float(entry_fill),
            "stop_ref": float(stop_ref),
            "stop_active": float(stop_ref),
            "equity_before": float(equity_before),
            "orig_size": float(size),
            "remaining": float(size),
            "entry_fee": float(entry_fee),
            "fees": float(entry_fee),
            "realized_cash": float(-entry_fee),
            "exit_raw_weighted": 0.0,
            "exit_fill_weighted": 0.0,
            "exits": [],
            "targets": targets,
            "risk_dollars": float(stop_dist_fill * size),
            "stop_distance_frac": float(stop_dist_fill / entry_fill),
        }, None

    def exit_leg(pos: dict[str, Any], bar: int, exit_size: float, raw_fill: float, reason: str) -> None:
        sign = pos["sign"]
        exit_fill = float(raw_fill) - sign * slip
        exit_fee = fee_rate * exit_size * exit_fill
        cash = sign * exit_size * (exit_fill - pos["entry_fill"]) - exit_fee
        pos["realized_cash"] += cash
        pos["fees"] += exit_fee
        pos["remaining"] = max(0.0, pos["remaining"] - exit_size)
        pos["exit_raw_weighted"] += exit_size * float(raw_fill)
        pos["exit_fill_weighted"] += exit_size * exit_fill
        pos["exits"].append(
            {
                "timestamp": index[bar].isoformat(),
                "bar": int(bar),
                "raw": float(raw_fill),
                "fill": float(exit_fill),
                "size": float(exit_size),
                "fraction": float(exit_size / pos["orig_size"]),
                "fee": float(exit_fee),
                "reason": reason,
            }
        )

    def finish_position(pos: dict[str, Any], bar: int) -> None:
        nonlocal equity, position
        pnl = float(pos["realized_cash"])
        equity = float(pos["equity_before"] + pnl)
        orig = pos["orig_size"]
        exit_raw = pos["exit_raw_weighted"] / orig if orig > 0 else None
        exit_fill = pos["exit_fill_weighted"] / orig if orig > 0 else None
        trades.append(
            {
                "side": pos["side"],
                "signal_ts": index[pos["sig_bar"]].isoformat(),
                "signal_bar": int(pos["sig_bar"]),
                "entry_ts": index[pos["entry_bar"]].isoformat(),
                "entry_bar": int(pos["entry_bar"]),
                "entry_ref": float(pos["entry_ref"]),
                "entry": float(pos["entry_fill"]),
                "stop": float(pos["stop_ref"]),
                "targets": [
                    {"price": t["price"], "r_multiple": t["r_multiple"], "fraction": t["fraction"]}
                    for t in pos["targets"]
                ],
                "exit_ts": index[bar].isoformat(),
                "exit_bar": int(bar),
                "exit_raw": float(exit_raw),
                "exit": float(exit_fill),
                "exit_reason": pos["exits"][-1]["reason"],
                "exits": pos["exits"],
                "size": float(orig),
                "notional_entry": float(orig * pos["entry_fill"]),
                "risk_dollars": float(pos["risk_dollars"]),
                "stop_distance_frac": float(pos["stop_distance_frac"]),
                "fees": float(pos["fees"]),
                "pnl": pnl,
                "won": bool(pnl > 0.0),
                "equity_before": float(pos["equity_before"]),
                "equity_after": float(equity),
            }
        )
        position = None

    for i in range(start_idx, end_idx):
        bar_ok = not close_only_bar(i)
        # 1) next-open entry from previous bar's pending signal
        if position is None and pending is not None:
            side = pending["side"]
            sig_bar = pending["sig_bar"]
            pending = None
            pos, err = open_position(side, sig_bar, i, float(o[i]), equity)
            if pos is None:
                counts[err or "skipped_invalid_stop"] += 1
            else:
                position = pos

        # 2) manage open position: FPO open exit, stop first, targets, event exits, FPO close, end of data
        if position is not None:
            pos = position
            sign = pos["sign"]
            if exit_fpo and i > pos["entry_bar"] and sign * (float(o[i]) - pos["entry_fill"]) > 0:
                exit_leg(pos, i, pos["remaining"], float(o[i]), "fpo_open")
                finish_position(pos, i)
            if position is not None:
                pos = position
                sign = pos["sign"]
                stop_level = pos["stop_active"]
                if sign > 0:
                    stop_hit = bool(bar_ok and l[i] <= stop_level)
                    raw_stop = min(float(o[i]), stop_level) if o[i] <= stop_level else stop_level
                else:
                    stop_hit = bool(bar_ok and h[i] >= stop_level)
                    raw_stop = max(float(o[i]), stop_level) if o[i] >= stop_level else stop_level
                if stop_hit:
                    exit_leg(pos, i, pos["remaining"], raw_stop, "stop_loss")
                    finish_position(pos, i)
                else:
                    for leg in pos["targets"]:
                        if pos["remaining"] <= 1e-12:
                            break
                        if leg["filled"]:
                            continue
                        hit = bool(bar_ok and (h[i] >= leg["price"] if sign > 0 else l[i] <= leg["price"]))
                        if not hit:
                            break
                        exit_size = min(pos["orig_size"] * leg["fraction"], pos["remaining"])
                        if exit_size <= 0:
                            continue
                        raw_fill = float(leg["price"])
                        if sign > 0 and o[i] > raw_fill:
                            raw_fill = float(o[i])
                        if sign < 0 and o[i] < raw_fill:
                            raw_fill = float(o[i])
                        exit_leg(pos, i, exit_size, raw_fill, "target_1")
                        leg["filled"] = True
                    if pos["remaining"] <= 1e-12:
                        finish_position(pos, i)
                    else:
                        for event_name, event_mask in exit_events:
                            if event_name == "same_bar_close_exit" and i - pos["entry_bar"] < 0:
                                continue
                            if bool(event_mask[i]):
                                exit_leg(pos, i, pos["remaining"], float(c[i]), event_name)
                                finish_position(pos, i)
                                break
                    if position is not None and exit_fpo and i > pos["entry_bar"] and sign * (float(c[i]) - pos["entry_fill"]) > 0:
                        exit_leg(pos, i, pos["remaining"], float(c[i]), "fpo_close")
                        finish_position(pos, i)
                    elif position is not None and i == end_idx - 1:
                        exit_leg(pos, i, pos["remaining"], float(c[i]), "end_of_data")
                        finish_position(pos, i)

        # 3) close-of-bar signals if flat after exits
        if position is None:
            sig_sides = [s for s in sides if bool(signals[s][i])]
            for s in sig_sides:
                counts["signals_total"] += 1
                counts[f"signals_{s}"] += 1
            if sig_sides:
                if timing == "next_open":
                    if i + 1 >= end_idx:
                        counts["skipped_no_next_bar"] += len(sig_sides)
                    else:
                        pending = {"side": sig_sides[0], "sig_bar": i}
                        counts["skipped_position_open"] += max(0, len(sig_sides) - 1)
                elif timing == "close_of_bar":
                    if i >= end_idx - 1:
                        counts["skipped_no_next_bar"] += len(sig_sides)
                    else:
                        side = sig_sides[0]
                        pos, err = open_position(side, i, i, float(c[i]), equity)
                        if pos is None:
                            counts[err or "skipped_invalid_stop"] += 1
                        else:
                            position = pos
                        counts["skipped_position_open"] += max(0, len(sig_sides) - 1)
                else:
                    raise ValueError(f"unknown entry timing: {timing}")
        else:
            for s in sides:
                if bool(signals[s][i]):
                    counts["signals_total"] += 1
                    counts[f"signals_{s}"] += 1
                    counts["skipped_position_open"] += 1

    pnls = [float(t["pnl"]) for t in trades]
    gross_profit = float(sum(p for p in pnls if p > 0))
    gross_loss = float(-sum(p for p in pnls if p < 0))
    if gross_loss > 0:
        profit_factor: float | None = gross_profit / gross_loss
    elif gross_profit > 0:
        profit_factor = None
    else:
        profit_factor = 0.0
    final_equity = float(equity)
    return {
        "metrics": {
            "trades": len(trades),
            "win_rate": (sum(1 for p in pnls if p > 0) / len(trades)) if trades else None,
            "profit_factor": profit_factor,
            "total_return": final_equity / initial_equity - 1.0,
            "final_equity": final_equity,
            "initial_equity": initial_equity,
            "wins": sum(1 for p in pnls if p > 0),
            "losses": sum(1 for p in pnls if p < 0),
            "breakeven": sum(1 for p in pnls if p == 0),
            **counts,
        },
        "trades": trades,
    }
