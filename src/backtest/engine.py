"""General composable backtest engine (Phase 4).

The engine is spec-driven: entry/exit blocks are evaluated once from causal
indicator arrays, then a bar-by-bar numpy loop simulates entries, intrabar
stops, target ladders, close-based exits and costs. It supports one open
position at a time, fixed-risk sizing capped at 1x equity, a buy-and-hold
benchmark, a 200-run random-entry control, a 70/30 walk-forward split and
year-by-year runs.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from . import defaults as dflt
from .instruments import resolve_instrument
from . import indicators as ind
from . import order_block_plan as order_block_plan_block
from . import order_block_retest as order_block_retest_block
from . import price_level as price_level_block
from . import wedge as wedge_block
from .macd_triple_divergence import StrategyParams as MacdStrategyParams
from .macd_triple_divergence import detect_signals as detect_macd_signals
from .spec import SpecError, validate_spec


TIMEFRAME_DELTA = {
    "5m": pd.Timedelta(minutes=5),
    "15m": pd.Timedelta(minutes=15),
    "1h": pd.Timedelta(hours=1),
    "4h": pd.Timedelta(hours=4),
    "1d": pd.Timedelta(days=1),
    "weekly": pd.Timedelta(days=7),
    "monthly": pd.Timedelta(days=30),
}

BINANCE_RULES = {
    "5m": ("5min", 1),
    "15m": ("15min", 3),
    "1h": ("1h", 12),
    "4h": ("4h", 48),
    "1d": ("1D", 288),
}

# Blocks that read open, high, low or volume. Close-only daily rows
# (open == high == low == close) are unusable for these blocks and are skipped
# (owner decision 2026-12-30).
OHLC_ENTRY_BLOCKS = frozenset(
    {
        "adx",
        "qullamaggie_breakout",
        "outside_bar",
        "body_multiple",
        "close_beyond_prev_extreme",
        "macd_triple_divergence",
        "support_resistance",
        "breakout",
        "pullback",
        "price_action",
        "trendline",
        "order_block",
        "range_midpoint",
        "pullback_depth",
        "large_down_day_volume",
        "volume_support_resistance",
        "prev_close_break",
        "rolling_vwap_discount",
        "demarker",
        "williams_r",
        "keltner_breakout",
        "weekday_pullback",
        "opening_range_breakout",
        "linreg_hook",
        "rsi_divergence",
        "fair_value_gap",
        "range_band_ibs",
        "open_gap_below",
        "body_majority",
        "psar",
        "choppiness",
        "session_vwap_reversion",
        "last_hour_extreme_entry",
        "wedge_breakout",
        "order_block_retest",
        "absolute_price_entry",
    }
)
OHLC_EXIT_BLOCKS = frozenset(
    {
        "prev_high_exit",
        "williams_r_exit",
        "typical_price_exit",
        "rsi_divergence_exit",
        "next_open_exit",
        "fpo_exit",
        "psar_exit",
        "session_vwap_exit",
    }
)
OHLC_STOP_BLOCKS = frozenset(
    {
        "signal_bar_extreme",
        "signal_bar_extreme_atr",
        "prev_bar_extreme_atr",
        "entry_minus_atr",
        "atr_trail",
        "swing_trail",
        "parabolic_sar",
        "wedge_structural_stop",
        "order_block_low_stop",
    }
)
OHLC_TARGET_BLOCKS = frozenset(
    {"swing_level", "range_midpoint", "measured_move", "order_block_r_target"}
)
CLOSE_ONLY_TIMEFRAMES = frozenset({"1d", "weekly", "monthly"})


def _block_uses_ohlc(block: dict[str, Any] | None) -> bool:
    if not isinstance(block, dict):
        return False
    kind = block.get("block")
    if kind in OHLC_ENTRY_BLOCKS or kind in OHLC_EXIT_BLOCKS:
        return True
    if kind in OHLC_STOP_BLOCKS or kind in OHLC_TARGET_BLOCKS:
        return True
    if kind == "sequential_legs":
        for leg in block.get("legs") or []:
            if isinstance(leg, dict) and (
                _block_uses_ohlc(leg.get("entry")) or _block_uses_ohlc(leg.get("exit"))
            ):
                return True
    return False


def _spec_uses_ohlc_blocks(spec: dict[str, Any]) -> bool:
    for key in ("entry", "exit"):
        for block in spec.get(key) or []:
            if _block_uses_ohlc(block):
                return True
    return _block_uses_ohlc(spec.get("stop")) or _block_uses_ohlc(spec.get("target"))


def _close_only_mask_for_frame(df: pd.DataFrame) -> np.ndarray:
    o = df["open"].to_numpy(dtype=np.float64)
    h = df["high"].to_numpy(dtype=np.float64)
    l = df["low"].to_numpy(dtype=np.float64)
    c = df["close"].to_numpy(dtype=np.float64)
    return np.asarray((o == h) & (h == l) & (l == c), dtype=bool)


def _close_only_rule_applies(spec: dict[str, Any]) -> bool:
    """Close-only rows exist in stored Yahoo daily bars, not in intraday or BTC data."""
    return spec.get("venue") == "yahoo" and spec.get("timeframe") in CLOSE_ONLY_TIMEFRAMES


def _has_close_only_before_cutoff(df: pd.DataFrame, spec: dict[str, Any]) -> bool:
    if not _close_only_rule_applies(spec) or len(df) == 0:
        return False
    mask = _close_only_mask_for_frame(df)
    if not bool(mask.any()):
        return False
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_convert("UTC") if idx.tz is not None else idx.tz_localize("UTC")
    cutoff = pd.Timestamp(dflt.DEFAULT_OHLC_START, tz="UTC")
    return bool((mask & np.asarray(idx < cutoff)).any())


def _mask_close_only(mask: np.ndarray, block: dict[str, Any] | None, ctx: dict[str, Any]) -> np.ndarray:
    """Skip close-only rows for OHLC blocks (no-op for close-only-safe blocks)."""
    if not _block_uses_ohlc(block) or not ctx.get("close_only_rule"):
        return mask
    close_only = ctx.get("close_only")
    if close_only is None:
        return mask
    return np.asarray(mask, dtype=bool) & ~np.asarray(close_only, dtype=bool)


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def _resample_binance(df_5m: pd.DataFrame, timeframe: str) -> tuple[pd.DataFrame, dict[str, Any]]:
    if timeframe not in BINANCE_RULES:
        raise ValueError(f"unsupported Binance timeframe: {timeframe}")
    rule, expected = BINANCE_RULES[timeframe]
    bars = df_5m[["open", "high", "low", "close", "volume"]]
    kwargs: dict[str, Any] = {"label": "left", "closed": "left"}
    if timeframe != "1d":
        kwargs["origin"] = "epoch"
    agg = bars.resample(rule, **kwargs).agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    )
    counts = bars["open"].resample(rule, **kwargs).count()
    keep = counts > 0
    agg = agg.loc[keep]
    counts = counts.loc[keep]
    info = {
        "bars": int(len(agg)),
        "expected_5m_per_bar": int(expected),
        "partial_buckets": int((counts < expected).sum()) if len(counts) else 0,
        "first_bar": agg.index[0].isoformat() if len(agg) else None,
        "last_bar": agg.index[-1].isoformat() if len(agg) else None,
    }
    return agg, info


def _resample_daily(df: pd.DataFrame, timeframe: str) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Resample stored daily bars to weekly (W-FRI) or monthly calendar bars.

    The bar timestamp is the last actual trading day in the period, so a
    monthly/weekly close is observed only when that trading day closes. Open is
    the first bar's open, high/low are the period extremes, close is the last
    close and volume is summed. The unfinished final period is kept as a partial
    bucket and is reported in metadata; no bars are fabricated.
    """
    if timeframe not in ("weekly", "monthly"):
        raise ValueError(f"unsupported daily resampling timeframe: {timeframe}")
    idx = df.index
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")
    naive = idx.tz_localize(None)
    period = naive.to_period("W-FRI" if timeframe == "weekly" else "M")
    rows: list[dict[str, float]] = []
    stamps: list[pd.Timestamp] = []
    keys: list[Any] = []
    for key, group in df.groupby(period, sort=True):
        if group.empty:
            continue
        rows.append(
            {
                "open": float(group["open"].iloc[0]),
                "high": float(group["high"].max()),
                "low": float(group["low"].min()),
                "close": float(group["close"].iloc[-1]),
                "volume": float(group["volume"].sum()),
            }
        )
        stamps.append(pd.Timestamp(group.index[-1]))
        keys.append(key)
    out = pd.DataFrame(rows, index=pd.DatetimeIndex(stamps, name=df.index.name))
    if out.index.tz is None:
        out.index = out.index.tz_localize("UTC")
    else:
        out.index = out.index.tz_convert("UTC")
    partial = 0
    if keys and len(naive):
        last_period_end = pd.Timestamp(keys[-1].end_time).normalize()
        if naive[-1].normalize() < last_period_end:
            partial = 1
    info = {
        "bars": int(len(out)),
        "partial_buckets": int(partial),
        "first_bar": out.index[0].isoformat() if len(out) else None,
        "last_bar": out.index[-1].isoformat() if len(out) else None,
    }
    return out, info


def _daily_exclusions(root: Path) -> dict[str, dict[str, Any]]:
    """Read per-symbol start-date exclusions from data/manifest.json."""
    path = root / "data" / "manifest.json"
    if not path.exists():
        return {}
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    daily = (manifest.get("datasets") or {}).get("daily_us_stocks") or {}
    exclusions = daily.get("exclusions") or {}
    return exclusions if isinstance(exclusions, dict) else {}


def _apply_daily_exclusion(root: Path, ticker: str, raw: pd.DataFrame) -> pd.DataFrame:
    """Exclude pre-split daily rows listed in the manifest for this ticker."""
    exclusions = _daily_exclusions(root)
    rule = exclusions.get(ticker) or exclusions.get(str(ticker).upper())
    if not isinstance(rule, dict) or not rule.get("start_date") or raw.empty:
        return raw
    cutoff = pd.Timestamp(str(rule["start_date"]), tz="UTC")
    dates = pd.to_datetime(raw["date"], utc=True)
    return raw.loc[dates >= cutoff].reset_index(drop=True)


def _read_daily_bars(root: Path, ticker: str) -> pd.DataFrame:
    path = root / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
    if not path.exists():
        raise FileNotFoundError(f"market data file not found: {path}")
    raw = pd.read_parquet(path)
    if "date" not in raw.columns:
        raise ValueError("daily ticker file must have a date column")
    raw = _apply_daily_exclusion(root, ticker, raw)
    raw = raw.sort_values("date").drop_duplicates("date", keep="last")
    dt = pd.to_datetime(raw["date"], utc=True)
    raw = raw.set_index(dt)
    raw.index.name = "date"
    return raw[["open", "high", "low", "close", "volume"]].astype(float)


def _pair_block(spec: dict[str, Any]) -> dict[str, Any] | None:
    for block in spec.get("entry") or []:
        if isinstance(block, dict) and block.get("block") == "pair_flip":
            return block
    return None


def _sequential_block(spec: dict[str, Any]) -> dict[str, Any] | None:
    for block in spec.get("entry") or []:
        if isinstance(block, dict) and block.get("block") == "sequential_legs":
            return block
    return None


def _load_pair_data(spec: dict[str, Any], root: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    block = _pair_block(spec)
    assert block is not None
    long_asset = str(block["long_asset"]).upper()
    short_asset = str(block["short_asset"]).upper()
    long_df = _read_daily_bars(root, long_asset)
    short_df = _read_daily_bars(root, short_asset)
    common = long_df.index.intersection(short_df.index).sort_values()
    if len(common) == 0:
        raise ValueError(f"pair assets {long_asset}/{short_asset} have no common daily dates")
    long_df = long_df.loc[common]
    short_df = short_df.loc[common]
    primary = "SPY" if "SPY" in (long_asset, short_asset) else long_asset
    base = _read_daily_bars(root, primary).loc[common]
    df = base.copy()
    df["pair_long_close"] = long_df["close"].to_numpy(dtype=float)
    df["pair_short_close"] = short_df["close"].to_numpy(dtype=float)
    opening_day = block.get("opening_day", "second_to_last_trading_day")
    opening_nth = block.get("opening_nth_last")
    flat = bool(block.get("flat_between_legs", False))
    if flat:
        opening_label = (
            f"{int(opening_nth)}th-to-last trading day"
            if opening_day == "nth_last_trading_day" and opening_nth is not None
            else "second-to-last trading day"
        )
        note = (
            f"At the close of the {opening_label} each month: long {long_asset} / short {short_asset} in equal dollar amounts. "
            "At the close of the first trading day of the new month: close both legs and hold cash (no exposure) until the next "
            "month's opening day; repeat each month."
        )
    else:
        note = (
            "At the close of the second-to-last trading day each month: long TLT / short SPY in equal dollar amounts. "
            "At the close of the first trading day of the new month: close both and flip to long SPY / short TLT. Repeat each month."
        )
    pair_meta: dict[str, Any] = {
        "long_asset": long_asset,
        "short_asset": short_asset,
        "opening_leg": block.get("opening_leg"),
        "opening_day": opening_day,
        "flip_day": block.get("flip_day", "first_trading_day"),
        "equal_dollar": True,
        "note": note,
    }
    if flat:
        pair_meta["flat_between_legs"] = True
        pair_meta["opening_nth_last"] = int(opening_nth) if opening_nth is not None else None
    meta = {
        "venue": spec["venue"],
        "asset": spec["asset"],
        "timeframe": spec["timeframe"],
        "source_path": f"data/daily/ticker={long_asset}/part.parquet + data/daily/ticker={short_asset}/part.parquet",
        "source_rows": int(len(common)),
        "bars": int(len(df)),
        "partial_buckets": 0,
        "first_bar": df.index[0].isoformat() if len(df) else None,
        "last_bar": df.index[-1].isoformat() if len(df) else None,
        "price_adjustment": "stored OHLC (unadjusted), common daily dates of both pair legs",
        "pair": pair_meta,
    }
    return df, meta


def _attach_aux_series(spec: dict[str, Any], bars: pd.DataFrame, root: Path) -> tuple[pd.DataFrame, list[str]]:
    wanted: list[str] = []
    for block in list(spec.get("entry") or []) + list(spec.get("exit") or []):
        if not isinstance(block, dict):
            continue
        if block.get("block") == "aux_asset_down":
            val = block.get("asset")
            if isinstance(val, str) and val.strip():
                wanted.append(val.strip().upper())
            continue
        if block.get("block") not in ("vix_term_entry", "vix_term_exit"):
            continue
        for key in ("rsi_asset", "vix_asset", "vix3m_asset"):
            val = block.get(key)
            if isinstance(val, str) and val.strip():
                wanted.append(val.strip().upper())
    out = bars.copy()
    for ticker in sorted(set(wanted)):
        aux = _read_daily_bars(root, ticker)["close"]
        aligned = aux.reindex(out.index).ffill()
        out[f"aux_{ticker}_close"] = aligned.to_numpy(dtype=float)
    return out, sorted(set(wanted))


def load_market_data(spec: dict[str, Any], root: str | Path = ".") -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load repo market data for a spec without downloading anything."""
    root = Path(root)
    venue = spec["venue"]
    timeframe = spec["timeframe"]
    asset = spec["asset"]
    if _pair_block(spec) is not None:
        return _load_pair_data(spec, root)
    if venue == "binance_btc":
        path = root / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet"
        if not path.exists():
            raise FileNotFoundError(f"market data file not found: {path}")
        raw = pd.read_parquet(path)
        if "timestamp" not in raw.columns:
            raise ValueError("5m BTC file must have a timestamp column")
        raw = raw.sort_values("timestamp").drop_duplicates("timestamp", keep="last")
        raw = raw.set_index("timestamp")
        raw.index = pd.DatetimeIndex(raw.index)
        if raw.index.tz is None:
            raw.index = raw.index.tz_localize("UTC")
        else:
            raw.index = raw.index.tz_convert("UTC")
        raw = raw[["open", "high", "low", "close", "volume"]].astype(float)
        bars, resample_info = _resample_binance(raw, timeframe)
        meta = {
            "venue": venue,
            "asset": asset,
            "timeframe": timeframe,
            "source_path": str(path.relative_to(root)),
            "source_rows": int(len(raw)),
            "source_first_timestamp": raw.index[0].isoformat() if len(raw) else None,
            "source_last_timestamp": raw.index[-1].isoformat() if len(raw) else None,
            "resampling": "UTC epoch, left-labelled, left-closed; open=first, high=max, low=min, close=last, volume=sum; partial buckets kept, no bars fabricated",
            **resample_info,
        }
        return bars, meta
    if venue == "nasdaq_intraday":
        direct_path = root / "data" / "intraday" / f"interval={timeframe}" / f"symbol={asset}" / "part.parquet"
        path = direct_path if direct_path.exists() else root / "data" / "intraday" / "interval=5m" / f"symbol={asset}" / "part.parquet"
        if not path.exists():
            raise FileNotFoundError(f"market data file not found: {path}")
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
        raw = raw[["open", "high", "low", "close", "volume"]].astype(float)
        if path == direct_path:
            bars = raw
            resample_info = {
                "bars": int(len(bars)),
                "partial_buckets": 0,
                "first_bar": bars.index[0].isoformat() if len(bars) else None,
                "last_bar": bars.index[-1].isoformat() if len(bars) else None,
            }
            resampling = "stored intraday bars used directly (no resampling)"
        else:
            bars, resample_info = _resample_binance(raw, timeframe)
            resampling = "UTC epoch, left-labelled, left-closed; open=first, high=max, low=min, close=last, volume=sum; partial buckets kept, no bars fabricated"
        meta = {
            "venue": venue,
            "asset": asset,
            "timeframe": timeframe,
            "source_path": str(path.relative_to(root)),
            "source_rows": int(len(raw)),
            "source_first_timestamp": raw.index[0].isoformat() if len(raw) else None,
            "source_last_timestamp": raw.index[-1].isoformat() if len(raw) else None,
            "resampling": resampling,
            **resample_info,
        }
        return bars, meta
    if venue == "yahoo":
        if timeframe not in ("1d", "weekly", "monthly"):
            raise ValueError("yahoo venue supports only '1d', 'weekly' or 'monthly' data")
        path = root / "data" / "daily" / f"ticker={asset}" / "part.parquet"
        if not path.exists():
            raise FileNotFoundError(f"market data file not found: {path}")
        raw = pd.read_parquet(path)
        if "date" not in raw.columns:
            raise ValueError("daily ticker file must have a date column")
        raw = _apply_daily_exclusion(root, asset, raw)
        raw = raw.sort_values("date").drop_duplicates("date", keep="last")
        dt = pd.to_datetime(raw["date"], utc=True)
        raw = raw.set_index(dt)
        raw.index.name = "date"
        bars = raw[["open", "high", "low", "close", "volume"]].astype(float)
        source_rows = int(len(bars))
        resampling = None
        resample_info: dict[str, Any] = {
            "bars": int(len(bars)),
            "partial_buckets": 0,
            "first_bar": bars.index[0].isoformat() if len(bars) else None,
            "last_bar": bars.index[-1].isoformat() if len(bars) else None,
        }
        if timeframe in ("weekly", "monthly"):
            bars, resample_info = _resample_daily(bars, timeframe)
            if timeframe == "weekly":
                resampling = (
                    "Daily bars grouped by calendar week ending Friday; timestamp = last trading bar in the week; "
                    "open=first, high=max, low=min, close=last, volume=sum; unfinished final week kept as a partial bucket; no bars fabricated"
                )
            else:
                resampling = (
                    "Daily bars grouped by calendar month; timestamp = last trading bar in the month; "
                    "open=first, high=max, low=min, close=last, volume=sum; unfinished final month kept as a partial bucket; no bars fabricated"
                )
        aux_meta: dict[str, Any] = {}
        bars, aux_tickers = _attach_aux_series(spec, bars, root)
        if aux_tickers:
            aux_meta["aux_series"] = aux_tickers
        meta = {
            "venue": venue,
            "asset": asset,
            "timeframe": timeframe,
            "source_path": str(path.relative_to(root)),
            "source_rows": source_rows,
            **resample_info,
            "first_bar": bars.index[0].isoformat() if len(bars) else None,
            "last_bar": bars.index[-1].isoformat() if len(bars) else None,
            "price_adjustment": "stored OHLC (unadjusted)",
        }
        if resampling:
            meta["resampling"] = resampling
        excl = _daily_exclusions(root).get(str(asset)) or _daily_exclusions(root).get(str(asset).upper())
        if isinstance(excl, dict) and excl.get("start_date"):
            meta["symbol_exclusion"] = excl
        if _spec_uses_ohlc_blocks(spec):
            meta["ohlc_blocks"] = True
            meta["default_ohlc_start"] = dflt.DEFAULT_OHLC_START
            meta["close_only_skip"] = (
                "OHLC blocks skip close-only rows (open==high==low==close); when pre-2000 "
                f"close-only rows exist the OHLC window starts at {dflt.DEFAULT_OHLC_START}."
            )
        meta.update(aux_meta)
        return bars, meta
    raise ValueError(f"unsupported venue: {venue}")


def window_indices(df: pd.DataFrame, spec: dict[str, Any]) -> tuple[int, int]:
    """Resolve data.start / data.end (end exclusive) to bar indices."""
    data = spec["data"]
    start = pd.Timestamp(data["start_ts"] if "start_ts" in data else data["start"])
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    else:
        start = start.tz_convert("UTC")
    if _spec_uses_ohlc_blocks(spec) and _has_close_only_before_cutoff(df, spec):
        ohlc_start = pd.Timestamp(dflt.DEFAULT_OHLC_START, tz="UTC")
        if start < ohlc_start:
            start = ohlc_start
    end_raw = data.get("end_ts", data.get("end"))
    end = None if end_raw is None else pd.Timestamp(end_raw)
    if end is not None:
        if end.tzinfo is None:
            end = end.tz_localize("UTC")
        else:
            end = end.tz_convert("UTC")
    start_idx = int(df.index.searchsorted(start, side="left"))
    end_idx = len(df) if end is None else int(df.index.searchsorted(end, side="left"))
    if start_idx >= len(df):
        raise ValueError(f"data.start {start} is after the last bar {df.index[-1]}")
    if end_idx <= start_idx:
        raise ValueError("data window contains no bars")
    return start_idx, min(end_idx, len(df))


# ---------------------------------------------------------------------------
# Rule masks and context
# ---------------------------------------------------------------------------

def _compare(values: np.ndarray, op: str, threshold: float) -> np.ndarray:
    finite = np.isfinite(values)
    out = np.zeros(len(values), dtype=bool)
    if op == ">":
        out = values > threshold
    elif op == ">=":
        out = values >= threshold
    elif op == "<":
        out = values < threshold
    elif op == "<=":
        out = values <= threshold
    else:
        raise ValueError(f"unsupported comparison op: {op}")
    return finite & out


def _prev(values: np.ndarray) -> np.ndarray:
    out = np.full(len(values), np.nan, dtype=np.float64)
    if len(values) > 1:
        out[1:] = values[:-1]
    return out


def _williams_r(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int) -> np.ndarray:
    hh = pd.Series(high).rolling(period, min_periods=period).max().to_numpy(dtype=np.float64)
    ll = pd.Series(low).rolling(period, min_periods=period).min().to_numpy(dtype=np.float64)
    denom = hh - ll
    with np.errstate(divide="ignore", invalid="ignore"):
        wr = np.where(denom > 0, -100.0 * (hh - close) / denom, np.nan)
    return wr


def _bollinger(close: np.ndarray, period: int, mult: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    s = pd.Series(close, dtype=np.float64)
    mid = s.rolling(period, min_periods=period).mean().to_numpy(dtype=np.float64)
    sd = s.rolling(period, min_periods=period).std(ddof=0).to_numpy(dtype=np.float64)
    return mid, mid + mult * sd, mid - mult * sd


def _keltner(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    period: int,
    atr_mult: float,
    atr_method: str = dflt.KELTNER_ATR_METHOD,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Keltner bands: EMA(period) +/- atr_mult * ATR(period)."""
    mid = ind.ema(close, period)
    atr_vals = ind.atr(high, low, close, period, method=atr_method)
    return mid, mid + atr_mult * atr_vals, mid - atr_mult * atr_vals


def _zscore(close: np.ndarray, period: int) -> np.ndarray:
    s = pd.Series(close, dtype=np.float64)
    mid = s.rolling(period, min_periods=period).mean().to_numpy(dtype=np.float64)
    sd = s.rolling(period, min_periods=period).std(ddof=0).to_numpy(dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, (close - mid) / sd, np.nan)


def _qullamaggie_breakout_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Daily plain-reading of the Qullamaggie breakout setup from the transcript."""
    c, h, l = ctx["close"], ctx["high"], ctx["low"]
    n = ctx["n"]
    gain_lookback = int(block.get("gain_lookback", 60))
    base_days = int(block.get("base_days", 20))
    min_gain = float(block.get("min_gain", 0.30))
    ma_period = int(block.get("ma_period", 20))
    ma = ind.sma(c, ma_period)
    half = max(1, base_days // 2)
    out = np.zeros(n, dtype=bool)
    for i in range(base_days + gain_lookback + 5, n):
        first_start = i - base_days - gain_lookback
        first_end = i - base_days
        leg_h = h[first_start:first_end]
        leg_l = l[first_start:first_end]
        if len(leg_h) == 0 or np.min(leg_l) <= 0:
            continue
        if float(np.max(leg_h) / np.min(leg_l) - 1.0) < min_gain:
            continue
        base_start = i - base_days
        base_end = i
        base_high = float(np.max(h[base_start:base_end]))
        if not (float(c[i]) > base_high):
            continue
        mid = base_start + half
        first_low = float(np.min(l[base_start:mid]))
        second_low = float(np.min(l[mid:base_end]))
        first_range = float(np.max(h[base_start:mid])) - first_low
        second_range = float(np.max(h[mid:base_end])) - second_low
        if not (second_low > first_low):
            continue
        if not (second_range < first_range):
            continue
        if not (np.isfinite(ma[i]) and np.isfinite(ma[i - 5]) and float(c[i]) > ma[i] and ma[i] > ma[i - 5]):
            continue
        out[i] = True
    return out


def _calendar_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Match daily bars on a simple calendar rule (month + nth weekday/day/day-of-month)."""
    idx = ctx["index"]
    if idx.tz is not None:
        idx = idx.tz_convert("UTC")
    month_raw = block["month"]
    month_any = month_raw == "any"
    rule = str(block["rule"])
    n = len(idx)
    base = np.ones(n, dtype=bool) if month_any else np.asarray(idx.month == int(month_raw), dtype=bool)
    out = np.zeros(n, dtype=bool)
    if rule == "nth_weekday":
        nth = int(block["nth"])
        weekday = int(block["weekday"])
        days = np.asarray(idx.day)
        weekdays = np.asarray(idx.day_of_week)
        return base & (weekdays == weekday) & (days > 7 * (nth - 1)) & (days <= 7 * nth)
    if rule == "day_before_nth_weekday":
        nth = int(block["nth"])
        weekday = int(block["weekday"])
        days = np.asarray(idx.day)
        weekdays = np.asarray(idx.day_of_week)
        target = base & (weekdays == weekday) & (days > 7 * (nth - 1)) & (days <= 7 * nth)
        out = np.zeros(n, dtype=bool)
        shift = int(dflt.CALENDAR_SIGNAL_ONE_BAR_BEFORE)
        if n > shift:
            out[: n - shift] = target[shift:]
        return out
    years = np.asarray(idx.year)
    months = np.asarray(idx.month)
    days = np.asarray(idx.day)
    keys = years.astype(np.int64) * 100 + months.astype(np.int64)
    # Iterate each year-month once; daily data has one bar per trading day.
    uniq = np.unique(keys[base]) if n else np.array([], dtype=np.int64)
    for key in uniq:
        positions = np.flatnonzero(keys == key)
        if rule == "nth_trading_day":
            nth = int(block["nth"])
            if len(positions) >= nth:
                out[positions[nth - 1]] = True
        elif rule == "nth_last_trading_day":
            nth = int(block["nth"])
            if len(positions) >= nth:
                out[positions[-nth]] = True
        elif rule == "first_trading_day_after":
            threshold = int(block["day"])
            for pos in positions:
                if int(days[pos]) > threshold:
                    out[pos] = True
                    break
    return out


def _opex_masks(ctx: dict[str, Any]) -> dict[str, np.ndarray]:
    """Monthly OPEX week and expiration-day masks from the stored trading dates."""
    cached = ctx.get("_opex_cache")
    if cached is not None:
        return cached
    dates = _session_dates(pd.DatetimeIndex(ctx["index"]), "1d")
    n = len(dates)
    out = {
        "week_signal": np.zeros(n, dtype=bool),
        "day_signal": np.zeros(n, dtype=bool),
        "expiration_exit": np.zeros(n, dtype=bool),
    }
    if n == 0:
        ctx["_opex_cache"] = out
        return out
    keys = dates.year.to_numpy() * 100 + dates.month.to_numpy()
    for key in np.unique(keys):
        positions = np.flatnonzero(keys == key)
        if len(positions) == 0:
            continue
        first_date = dates[positions[0]]
        year, month = int(first_date.year), int(first_date.month)
        first = pd.Timestamp(year=year, month=month, day=1)
        first_friday = first + pd.Timedelta(days=(4 - int(first.weekday())) % 7)
        third_friday = first_friday + pd.Timedelta(days=14)
        exp_rel: int | None = None
        for rel, pos in enumerate(positions):
            if dates[pos] <= third_friday:
                exp_rel = rel
            else:
                break
        if exp_rel is None:
            continue
        exp_pos = int(positions[exp_rel])
        out["expiration_exit"][exp_pos] = True
        if exp_rel >= 1:
            out["day_signal"][int(positions[exp_rel - 1])] = True
        monday = third_friday - pd.Timedelta(days=4)
        week_pos: int | None = None
        for pos in positions:
            if monday <= dates[pos] <= third_friday:
                week_pos = int(pos)
                break
        if week_pos is not None and week_pos > 0:
            out["week_signal"][week_pos - 1] = True
    ctx["_opex_cache"] = out
    return out


def _month_flow_masks(ctx: dict[str, Any]) -> dict[str, np.ndarray]:
    """Per-side month-start and month-end schedule masks from the spec block."""
    cached = ctx.get("_month_flow_cache")
    if cached is not None:
        return cached
    block = next(
        (b for b in ctx["spec"].get("entry") or [] if b.get("block") == "month_flow_schedule"),
        None,
    )
    if block is None:
        raise ValueError("month_flow_exit requires entry month_flow_schedule")
    dates = _session_dates(pd.DatetimeIndex(ctx["index"]), "1d")
    n = len(dates)
    out = {
        "long_entry": np.zeros(n, dtype=bool),
        "short_entry": np.zeros(n, dtype=bool),
        "long_exit": np.zeros(n, dtype=bool),
        "short_exit": np.zeros(n, dtype=bool),
    }
    if n == 0:
        ctx["_month_flow_cache"] = out
        return out
    long_entry_n = int(block["long_entry_nth_last"])
    short_entry_n = int(block["short_entry_nth"])
    long_exit_n = int(block["long_exit_nth_last"])
    short_hold = int(block["short_hold_bars"])
    keys = dates.year.to_numpy() * 100 + dates.month.to_numpy()
    for key in np.unique(keys):
        positions = np.flatnonzero(keys == key)
        count = len(positions)
        if count == 0:
            continue
        if count >= long_entry_n:
            out["long_entry"][int(positions[-long_entry_n])] = True
        if count >= long_exit_n:
            out["long_exit"][int(positions[-long_exit_n])] = True
        if count >= short_entry_n:
            entry_rel = short_entry_n - 1
            out["short_entry"][int(positions[entry_rel])] = True
            exit_rel = entry_rel + short_hold
            if exit_rel < count:
                out["short_exit"][int(positions[exit_rel])] = True
    ctx["_month_flow_cache"] = out
    return out


def _fair_value_gap_masks(block: dict[str, Any], ctx: dict[str, Any]) -> dict[str, np.ndarray]:
    """Three-candle fair-value-gap midpoint retest signals for each side."""
    h, l = ctx["high"], ctx["low"]
    n = ctx["n"]
    wait = int(block["wait_bars"])
    out = {"long": np.zeros(n, dtype=bool), "short": np.zeros(n, dtype=bool)}
    pending: dict[str, Any] | None = None
    ignore_through = -1
    for i in range(n):
        if pending is not None:
            side = str(pending["side"])
            level = float(pending["level"])
            if side == "long":
                touched = bool(np.isfinite(l[i]) and float(l[i]) <= level)
            else:
                touched = bool(np.isfinite(h[i]) and float(h[i]) >= level)
            if touched:
                out[side][i] = True
                # Entry is the next bar; the sixth bar counting entry as one closes at i + 6.
                ignore_through = i + 6
                pending = None
            elif i >= int(pending["expiry"]):
                ignore_through = i
                pending = None
        if pending is None and i > ignore_through and i >= 2:
            if np.isfinite(l[i]) and np.isfinite(h[i - 2]) and float(l[i]) > float(h[i - 2]):
                pending = {
                    "side": "long",
                    "level": float(h[i - 2] + l[i]) / 2.0,
                    "expiry": i + wait,
                }
            elif np.isfinite(h[i]) and np.isfinite(l[i - 2]) and float(h[i]) < float(l[i - 2]):
                pending = {
                    "side": "short",
                    "level": float(l[i - 2] + h[i]) / 2.0,
                    "expiry": i + wait,
                }
    return out


def _range_band_ibs_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Close below a rolling high minus a range multiple when IBS is below a threshold."""
    h, l, c = ctx["high"], ctx["low"], ctx["close"]
    high_lookback = int(block["high_lookback"])
    range_lookback = int(block["range_lookback"])
    range_mult = float(block["range_mult"])
    ibs_max = float(block["ibs_max"])
    avg_range = pd.Series(h - l).rolling(range_lookback, min_periods=range_lookback).mean().to_numpy(dtype=np.float64)
    recent_high = pd.Series(h).rolling(high_lookback, min_periods=high_lookback).max().to_numpy(dtype=np.float64)
    band = recent_high - range_mult * avg_range
    denom = h - l
    with np.errstate(divide="ignore", invalid="ignore"):
        ibs = np.where(denom > 0, (c - l) / denom, np.nan)
    finite = np.isfinite(band) & np.isfinite(ibs) & np.isfinite(c)
    return finite & (c < band) & (ibs < ibs_max)


def _wti_expiration_dates(start: pd.Timestamp, end: pd.Timestamp) -> list[pd.Timestamp]:
    """CME WTI expiration dates: 3 CME business days before the 25th of the month before delivery."""
    import exchange_calendars as xc

    cal = xc.get_calendar("CME", start=start.normalize() - pd.Timedelta(days=400), end=end.normalize() + pd.Timedelta(days=400))
    sessions = cal.sessions
    sessions_naive = sessions.tz_localize(None) if sessions.tz is not None else sessions
    out: list[pd.Timestamp] = []
    y, m = int(start.year), int(start.month)
    end_y, end_m = int(end.year), int(end.month)
    # Walk delivery months from one month before start to one month after end.
    if m == 1:
        y, m = y - 1, 12
    else:
        m -= 1
    while (y, m) <= (end_y + (1 if end_m == 12 else 0), 1 if end_m == 12 else end_m + 1):
        base_year = y if m > 1 else y - 1
        base_month = m - 1 if m > 1 else 12
        month_start = pd.Timestamp(year=base_year, month=base_month, day=1)
        month_end = month_start + pd.offsets.MonthEnd(0)
        month_sessions = sessions_naive[(sessions_naive >= month_start) & (sessions_naive <= month_end)]
        candidates = month_sessions[month_sessions.day <= 25]
        if len(candidates):
            last_before = candidates[-1]
            try:
                pos = sessions_naive.get_loc(last_before)
            except KeyError:
                pos = None
            if pos is not None and pos >= 3:
                out.append(pd.Timestamp(sessions_naive[pos - 3]))
        if m == 12:
            y, m = y + 1, 1
        else:
            m += 1
    return sorted(set(out))


def _futures_expiration_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Match bars at an offset in trading days around CME WTI expiration dates."""
    idx = ctx["index"]
    if idx.tz is not None:
        idx = idx.tz_convert("UTC").tz_localize(None)
    dates = idx.normalize()
    out = np.zeros(len(dates), dtype=bool)
    if len(dates) == 0:
        return out
    offset = int(block.get("offset", 0))
    try:
        exps = _wti_expiration_dates(pd.Timestamp(dates[0]), pd.Timestamp(dates[-1]))
    except Exception:
        return out
    dvals = dates.values
    first_day = pd.Timestamp(dates[0])
    last_day = pd.Timestamp(dates[-1])
    for exp in exps:
        if exp < first_day or exp > last_day:
            continue
        ev = exp.normalize().to_datetime64()
        pos = int(np.searchsorted(dvals, ev, side="left"))
        if pos < len(dvals) and dvals[pos] == ev:
            target = pos + offset
        elif offset == 0:
            continue
        elif offset < 0:
            target = (pos - 1) + (offset + 1)
        else:
            target = pos + (offset - 1)
        if 0 <= target < len(out):
            out[target] = True
    return out


def _session_dates(idx: pd.DatetimeIndex, timeframe: str) -> pd.DatetimeIndex:
    """Return naive session dates: UTC date for daily bars, New York date for intraday."""
    if len(idx) == 0:
        return pd.DatetimeIndex([])
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    if timeframe in ("1d", "weekly", "monthly"):
        return pd.DatetimeIndex(idx.tz_convert("UTC").tz_localize(None).normalize())
    et = idx.tz_convert(ZoneInfo("America/New_York"))
    return pd.DatetimeIndex(et.tz_localize(None).normalize())


def _daily_event_arrays(idx: pd.DatetimeIndex, nth_last: int | None = None) -> dict[str, np.ndarray]:
    """First trading day, second-to-last and optional nth-to-last trading day of each month."""
    n = len(idx)
    ftd = np.zeros(n, dtype=bool)
    stl = np.zeros(n, dtype=bool)
    nthl = np.zeros(n, dtype=bool)
    if n == 0:
        return {
            "first_trading_day": ftd,
            "second_to_last_trading_day": stl,
            "nth_last_trading_day": nthl,
            "state_after": np.zeros(0, dtype=np.int8),
        }
    dates = _session_dates(idx, "1d")
    keys = dates.year.to_numpy() * 100 + dates.month.to_numpy()
    for key in np.unique(keys):
        pos = np.flatnonzero(keys == key)
        if len(pos):
            ftd[pos[0]] = True
        if len(pos) >= 2:
            stl[pos[-2]] = True
        if nth_last is not None and nth_last >= 1 and len(pos) >= nth_last:
            nthl[pos[-int(nth_last)]] = True
    state = np.zeros(n, dtype=np.int8)
    cur = 0  # 0 = opening leg (long_asset / short_asset), 1 = flipped leg
    for i in range(n):
        if stl[i]:
            cur = 0
        if ftd[i]:
            cur = 1
        state[i] = cur
    return {
        "first_trading_day": ftd,
        "second_to_last_trading_day": stl,
        "nth_last_trading_day": nthl,
        "state_after": state,
    }


def _pair_event_arrays(ctx: dict[str, Any]) -> dict[str, np.ndarray]:
    idx = pd.DatetimeIndex(ctx["index"])
    block = _pair_block(ctx.get("spec") or {}) or {}
    if not bool(block.get("flat_between_legs", False)):
        return _daily_event_arrays(idx)
    opening_day = str(block.get("opening_day", "second_to_last_trading_day"))
    nth = int(block.get("opening_nth_last", 0)) if opening_day == "nth_last_trading_day" else None
    events = _daily_event_arrays(idx, nth_last=nth)
    open_mask = (
        events["nth_last_trading_day"]
        if opening_day == "nth_last_trading_day"
        else events["second_to_last_trading_day"]
    )
    close_mask = events["first_trading_day"]
    n = len(idx)
    state = np.full(n, -1, dtype=np.int8)
    cur = -1
    for i in range(n):
        if open_mask[i]:
            cur = 0  # opening leg only when flat-mode pair holds cash between legs
        if close_mask[i]:
            cur = -1
        state[i] = cur
    events["open_mask"] = open_mask
    events["close_mask"] = close_mask
    events["state_after"] = state
    return events


def _pair_flip_entry_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    events = _pair_event_arrays(ctx)
    pair_block = _pair_block(ctx.get("spec") or {}) or {}
    if bool(pair_block.get("flat_between_legs", False)):
        return events["open_mask"]
    # Pair simulation consumes the schedule directly; this mask exposes the
    # opening-leg (long/short pair) and flip-leg bars for tests and rule cards.
    return events["second_to_last_trading_day"] if side == "long" else events["first_trading_day"]


def _pair_flip_exit_mask(ctx: dict[str, Any]) -> np.ndarray:
    events = _pair_event_arrays(ctx)
    pair_block = _pair_block(ctx.get("spec") or {}) or {}
    if bool(pair_block.get("flat_between_legs", False)):
        return events["close_mask"]
    return events["first_trading_day"] | events["second_to_last_trading_day"]


def _fomc_dates_path(block: dict[str, Any]) -> Path:
    raw = Path(str(block.get("calendar_file") or "config/fomc_decision_dates.json"))
    if raw.is_absolute():
        return raw
    return Path(__file__).resolve().parents[2] / raw


def _load_fomc_dates(block: dict[str, Any]) -> set[pd.Timestamp]:
    path = _fomc_dates_path(block)
    if not path.exists():
        raise FileNotFoundError(f"FOMC calendar file not found: {path}")
    doc = json.loads(path.read_text(encoding="utf-8"))
    return {pd.Timestamp(d).normalize() for d in doc.get("dates") or []}


def _fomc_entry_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Last bar of a session that closes at a multi-day low before an FOMC decision.

    Sessions before a scheduled FOMC decision date (the prior trading day) are
    checked. "Multi-day low" uses `low_lookback` (documented default 5 when the
    claim says only "multi-day"). The 10/20-day-high avoidance filters use the
    closes available up to and including that session.
    """
    idx = pd.DatetimeIndex(ctx["index"])
    n = ctx["n"]
    out = np.zeros(n, dtype=bool)
    if n == 0:
        return out
    dates = _session_dates(idx, ctx["timeframe"])
    close = ctx["close"]
    fomc_dates = _load_fomc_dates(block)
    # Collect session dates in order and the last bar of each session.
    uniq: list[pd.Timestamp] = []
    last_pos: list[int] = []
    for i in range(n):
        d = dates[i]
        if not uniq or d != uniq[-1]:
            uniq.append(d)
            last_pos.append(i)
        else:
            last_pos[-1] = i
    if not uniq:
        return out
    daily_close = np.array([close[pos] for pos in last_pos], dtype=float)
    low_lb = int(block.get("low_lookback", dflt.MULTI_DAY_LOW_LOOKBACK))
    high_lbs = [int(x) for x in (block.get("avoid_high_lookbacks") or [10, 20])]
    for k, d in enumerate(uniq):
        if k + 1 >= len(uniq):
            continue
        next_d = uniq[k + 1]
        if next_d not in fomc_dates:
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


def _vix_term_masks(block: dict[str, Any], ctx: dict[str, Any]) -> tuple[np.ndarray, ...] | None:
    df = ctx["df"]
    rsi_col = f"aux_{str(block.get('rsi_asset', 'SPY')).upper()}_close"
    vix_col = f"aux_{str(block.get('vix_asset', 'VIX')).upper()}_close"
    vix3m_col = f"aux_{str(block.get('vix3m_asset', 'VIX3M')).upper()}_close"
    if rsi_col not in df.columns or vix_col not in df.columns or vix3m_col not in df.columns:
        return None
    rsi_vals = ind.rsi(df[rsi_col].to_numpy(dtype=float), int(block.get("rsi_period", 3)))
    vix = df[vix_col].to_numpy(dtype=float)
    vix3m = df[vix3m_col].to_numpy(dtype=float)
    return rsi_vals, vix, vix3m


def _vix_term_entry_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    vals = _vix_term_masks(block, ctx)
    n = ctx["n"]
    if vals is None:
        return np.zeros(n, dtype=bool)
    rsi_vals, vix, vix3m = vals
    below = float(block.get("rsi_below", 20.0))
    finite = np.isfinite(rsi_vals) & np.isfinite(vix) & np.isfinite(vix3m)
    return finite & (rsi_vals < below) & (vix < vix3m)


def _vix_term_exit_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    vals = _vix_term_masks(block, ctx)
    n = ctx["n"]
    if vals is None:
        return np.zeros(n, dtype=bool)
    rsi_vals, vix, vix3m = vals
    above = float(block.get("rsi_above", 50.0))
    finite = np.isfinite(rsi_vals) & np.isfinite(vix) & np.isfinite(vix3m)
    return finite & ((rsi_vals > above) | (vix > vix3m))


def _time_of_day_exit_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    idx = pd.DatetimeIndex(ctx["index"])
    if len(idx) == 0:
        return np.zeros(0, dtype=bool)
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    et = idx.tz_convert(ZoneInfo("America/New_York"))
    hh, mm = [int(x) for x in str(block.get("time_et", dflt.FOMC_EXIT_TIME_ET)).split(":")]
    threshold = hh * 60 + mm
    minutes = et.hour.to_numpy() * 60 + et.minute.to_numpy()
    return minutes >= threshold


def _event_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    kind = block.get("block")
    if kind in ("calendar_entry", "calendar_exit"):
        return _calendar_mask(block, ctx)
    if kind in ("futures_expiration_entry", "futures_expiration_exit"):
        return _futures_expiration_mask(block, ctx)
    raise ValueError(f"unknown calendar/event block: {kind}")


def _rolling_prev_quantile(values: np.ndarray, lookback: int, q: float) -> np.ndarray:
    """Quantile of the previous `lookback` values (current bar excluded)."""
    return pd.Series(values).rolling(lookback, min_periods=lookback).quantile(q).shift(1).to_numpy(dtype=np.float64)


def _trendline_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """Trendline touch/rejection using confirmed swing pivots and a slope tolerance."""
    h, l = ctx["high"], ctx["low"]
    n = ctx["n"]
    pivot = int(block.get("pivot_length", dflt.SWING_PIVOT_LENGTH))
    min_touches = int(block.get("min_touches", dflt.TRENDLINE_MIN_TOUCHES))
    tol = float(block.get("slope_tolerance_pct", dflt.TRENDLINE_SLOPE_TOLERANCE_PCT)) / 100.0
    lookback = int(block.get("lookback", dflt.RANGE_MIDPOINT_LOOKBACK))
    ph, pl = ind.swing_pivots(h, l, left=pivot, right=pivot)
    out = np.zeros(n, dtype=bool)
    for i in range(pivot + 2, n):
        lo = max(0, i - pivot - lookback)
        hi = i - pivot + 1
        if hi <= lo:
            continue
        pivots = np.flatnonzero((pl if side == "long" else ph)[lo:hi]) + lo
        if len(pivots) < min_touches:
            continue
        j1, j2 = int(pivots[-2]), int(pivots[-1])
        if j2 <= j1:
            continue
        series = l if side == "long" else h
        slope = (float(series[j2]) - float(series[j1])) / float(j2 - j1)
        if side == "long" and slope < 0:
            continue
        if side == "short" and slope > 0:
            continue
        line_now = float(series[j2]) + slope * float(i - j2)
        if not np.isfinite(line_now) or line_now <= 0:
            continue
        touches = 0
        for j in pivots:
            expected = float(series[j2]) + slope * float(j - j2)
            if expected > 0 and abs(float(series[j]) - expected) / expected <= tol:
                touches += 1
        if touches < min_touches:
            continue
        if side == "long":
            if float(l[i]) <= line_now * (1.0 + tol) and float(ctx["close"][i]) > line_now:
                out[i] = True
        else:
            if float(h[i]) >= line_now * (1.0 - tol) and float(ctx["close"][i]) < line_now:
                out[i] = True
    return out


def _order_block_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """Break and retest of the last opposing candle (order block)."""
    o, h, l, c = ctx["open"], ctx["high"], ctx["low"], ctx["close"]
    n = ctx["n"]
    lookback = int(block.get("lookback", dflt.ORDER_BLOCK_LOOKBACK))
    out = np.zeros(n, dtype=bool)
    for i in range(lookback + 1, n):
        if side == "long":
            for b in range(i - 1, i - lookback - 1, -1):
                if not (c[b] < o[b]):
                    continue
                block_low = float(c[b])
                block_high = float(o[b])
                if block_high <= block_low or block_high <= 0:
                    continue
                mid_close = c[b + 1 : i]
                if len(mid_close) == 0 or float(np.max(mid_close)) <= block_high:
                    break
                if float(np.min(mid_close)) < block_low:
                    break
                if float(l[i]) <= block_high and float(c[i]) > block_high:
                    out[i] = True
                break
        else:
            for b in range(i - 1, i - lookback - 1, -1):
                if not (c[b] > o[b]):
                    continue
                block_low = float(o[b])
                block_high = float(c[b])
                if block_high <= block_low or block_low <= 0:
                    continue
                mid_close = c[b + 1 : i]
                if len(mid_close) == 0 or float(np.min(mid_close)) >= block_low:
                    break
                if float(np.max(mid_close)) > block_high:
                    break
                if float(h[i]) >= block_low and float(c[i]) < block_low:
                    out[i] = True
                break
    return out


def _range_midpoint_entry_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """True in the lower half (long) or upper half (short) of the prior range."""
    lookback = int(block.get("lookback", dflt.RANGE_MIDPOINT_LOOKBACK))
    h = pd.Series(ctx["high"]).rolling(lookback, min_periods=lookback).max().shift(1).to_numpy(dtype=np.float64)
    l = pd.Series(ctx["low"]).rolling(lookback, min_periods=lookback).min().shift(1).to_numpy(dtype=np.float64)
    mid = (h + l) / 2.0
    c = ctx["close"]
    finite = np.isfinite(mid) & np.isfinite(c)
    if side == "long":
        return finite & (c <= mid)
    return finite & (c >= mid)


def _pullback_depth_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """After a breakout, close within a fixed percent depth of the box top and turning."""
    lookback = int(block.get("lookback", dflt.RANGE_MIDPOINT_LOOKBACK))
    depth = float(block.get("depth_pct", dflt.PULLBACK_DEPTH_PCT)) / 100.0
    breakout_lookback = int(block.get("breakout_lookback", lookback))
    c = ctx["close"]
    prev_c = _prev(c)
    n = ctx["n"]
    if side == "long":
        box = pd.Series(ctx["high"]).rolling(lookback, min_periods=lookback).max().shift(1).to_numpy(dtype=np.float64)
        finite = np.isfinite(box) & np.isfinite(c) & (box > 0)
        breaks = finite & (c > box)
    else:
        box = pd.Series(ctx["low"]).rolling(lookback, min_periods=lookback).min().shift(1).to_numpy(dtype=np.float64)
        finite = np.isfinite(box) & np.isfinite(c) & (box > 0)
        breaks = finite & (c < box)
    last_break = np.full(n, -1, dtype=np.int64)
    last = -1
    for i in range(n):
        last_break[i] = last
        if breaks[i]:
            last = i
    out = np.zeros(n, dtype=bool)
    valid = (last_break >= 0) & (np.arange(n) - last_break <= breakout_lookback)
    idx = np.flatnonzero(valid)
    if len(idx) == 0:
        return out
    box_at_break = box[last_break[idx]]
    closes = c[idx]
    prev_closes = prev_c[idx]
    near = np.isfinite(box_at_break) & np.isfinite(prev_closes) & (box_at_break > 0)
    near &= (np.abs(closes / box_at_break - 1.0) <= depth)
    if side == "long":
        near &= closes > prev_closes
    else:
        near &= closes < prev_closes
    out[idx[near]] = True
    return out


def _large_down_day_volume_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Large down day and huge volume, both percentile thresholds of prior bars."""
    lookback = int(block.get("lookback", dflt.VOLUME_LOOKBACK))
    down_pctl = float(block.get("down_pctl", dflt.LARGE_DOWN_DAY_PCTL))
    vol_pctl = float(block.get("volume_pctl", dflt.HUGE_VOLUME_PCTL))
    c = ctx["close"]
    prev_c = _prev(c)
    with np.errstate(divide="ignore", invalid="ignore"):
        ret = c / prev_c - 1.0
    ret = np.where(np.isfinite(ret), ret, np.nan)
    down_thresh = _rolling_prev_quantile(ret, lookback, down_pctl)
    vol_thresh = _rolling_prev_quantile(ctx["volume"], lookback, vol_pctl)
    finite = np.isfinite(ret) & np.isfinite(down_thresh) & np.isfinite(vol_thresh)
    return finite & (ret <= down_thresh) & (ret < 0) & (ctx["volume"] >= vol_thresh)


def _volume_support_resistance_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """Bounce at a swing level whose pivot bar had huge volume."""
    h, l, v, c = ctx["high"], ctx["low"], ctx["volume"], ctx["close"]
    n = ctx["n"]
    lookback = int(block.get("lookback", dflt.RANGE_MIDPOINT_LOOKBACK))
    pivot = int(block.get("pivot_length", dflt.SWING_PIVOT_LENGTH))
    vol_lb = int(block.get("volume_lookback", dflt.VOLUME_LOOKBACK))
    vol_pctl = float(block.get("volume_pctl", dflt.HUGE_VOLUME_PCTL))
    vol_thresh = _rolling_prev_quantile(v, vol_lb, vol_pctl)
    vol_ok = np.isfinite(vol_thresh) & (v >= vol_thresh)
    ph, pl = ind.swing_pivots(h, l, left=pivot, right=pivot)
    support = np.full(n, np.nan, dtype=np.float64)
    resistance = np.full(n, np.nan, dtype=np.float64)
    last_lo = np.nan
    last_lo_idx = -10**9
    last_hi = np.nan
    last_hi_idx = -10**9
    for i in range(n):
        j = i - pivot
        if j >= 0:
            if pl[j] and vol_ok[j]:
                last_lo = float(l[j])
                last_lo_idx = j
            if ph[j] and vol_ok[j]:
                last_hi = float(h[j])
                last_hi_idx = j
        if i - last_lo_idx <= lookback and np.isfinite(last_lo):
            support[i] = last_lo
        if i - last_hi_idx <= lookback and np.isfinite(last_hi):
            resistance[i] = last_hi
    out = np.zeros(n, dtype=bool)
    if side == "long":
        return np.isfinite(support) & (l <= support) & (c > support)
    return np.isfinite(resistance) & (h >= resistance) & (c < resistance)


def _macd_cross_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    """Plain MACD line/signal cross (optional threshold not used)."""
    line, sig, _ = ind.macd(
        ctx["close"],
        int(block.get("fast", 12)),
        int(block.get("slow", 26)),
        int(block.get("signal", 9)),
    )
    prev_line = _prev(line)
    prev_sig = _prev(sig)
    finite = np.isfinite(line) & np.isfinite(sig) & np.isfinite(prev_line) & np.isfinite(prev_sig)
    direction = block.get("direction", "auto")
    if direction == "auto":
        direction = "bullish" if side == "long" else "bearish"
    if direction == "bullish":
        return finite & (line > sig) & (prev_line <= prev_sig)
    return finite & (line < sig) & (prev_line >= prev_sig)


def _prev_close_break_mask(ctx: dict[str, Any], side: str) -> np.ndarray:
    """Break of the previous bar close after a candle in the trade direction."""
    c, o = ctx["close"], ctx["open"]
    prev_c = _prev(c)
    prev_o = _prev(o)
    finite = np.isfinite(c) & np.isfinite(prev_c) & np.isfinite(prev_o)
    if side == "long":
        return finite & (prev_c > prev_o) & (c > prev_c)
    return finite & (prev_c < prev_o) & (c < prev_c)


def _hma_trend_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Hull moving average trend filter (price above/below or HMA rising/falling)."""
    c = ctx["close"]
    n = ctx["n"]
    values = ind.hma(c, int(block["period"]))
    relation = str(block["relation"])
    finite = np.isfinite(values) & np.isfinite(c)
    if relation == "above":
        return finite & (c > values)
    if relation == "below":
        return finite & (c < values)
    prev = _prev(values)
    slope_finite = np.isfinite(values) & np.isfinite(prev)
    if relation == "rising":
        return slope_finite & (values > prev)
    return slope_finite & (values < prev)


def _macd_hist_hook_mask(block: dict[str, Any], ctx: dict[str, Any], direction: str) -> np.ndarray:
    """MACD histogram hook: a pullback in the histogram then a turn."""
    c = ctx["close"]
    n = ctx["n"]
    line, _signal, hist = ind.macd(
        c,
        int(block["fast"]),
        int(block["slow"]),
        int(block["signal"]),
    )
    pullback = int(block["pullback_bars"])
    line_side = str(block.get("line_side", "any"))
    out = np.zeros(n, dtype=bool)
    for i in range(pullback + 1, n):
        window = hist[i - pullback - 1 : i + 1]
        if not np.all(np.isfinite(window)) or not np.isfinite(line[i]):
            continue
        if line_side == "above_zero" and not (line[i] > 0):
            continue
        if line_side == "below_zero" and not (line[i] < 0):
            continue
        if direction == "bullish":
            pull = all(hist[j] < hist[j - 1] for j in range(i - pullback, i))
            hook = pull and hist[i] > hist[i - 1]
        else:
            pull = all(hist[j] > hist[j - 1] for j in range(i - pullback, i))
            hook = pull and hist[i] < hist[i - 1]
        if hook:
            out[i] = True
    return out


def _rsi_divergence_mask(block: dict[str, Any], ctx: dict[str, Any], direction: str) -> np.ndarray:
    """Pivot-based RSI divergence confirmed on the pivot's right-side bar."""
    c = ctx["close"]
    h, l = ctx["high"], ctx["low"]
    n = ctx["n"]
    lookback = int(block["lookback"])
    rsi_vals = ind.rsi(c, int(block["rsi_period"]))
    ph, pl = ind.swing_pivots(h, l, left=lookback, right=lookback)
    out = np.zeros(n, dtype=bool)
    if direction == "bullish":
        pivots = np.flatnonzero(pl)
        for pos in range(1, len(pivots)):
            j1, j2 = int(pivots[pos - 1]), int(pivots[pos])
            confirm = j2 + lookback
            if confirm >= n:
                break
            if not (np.isfinite(rsi_vals[j1]) and np.isfinite(rsi_vals[j2])):
                continue
            if l[j2] < l[j1] and rsi_vals[j2] > rsi_vals[j1]:
                out[confirm] = True
    else:
        pivots = np.flatnonzero(ph)
        for pos in range(1, len(pivots)):
            j1, j2 = int(pivots[pos - 1]), int(pivots[pos])
            confirm = j2 + lookback
            if confirm >= n:
                break
            if not (np.isfinite(rsi_vals[j1]) and np.isfinite(rsi_vals[j2])):
                continue
            if h[j2] > h[j1] and rsi_vals[j2] < rsi_vals[j1]:
                out[confirm] = True
    return out


def _psar_for(ctx: dict[str, Any], step: float, max_step: float) -> tuple[np.ndarray, np.ndarray]:
    key = (float(step), float(max_step))
    cache = ctx.setdefault("_psar_cache", {})
    if key not in cache:
        cache[key] = ind.parabolic_sar(ctx["high"], ctx["low"], step=key[0], max_step=key[1])
    return cache[key]


def _shift_mask_forward(mask: np.ndarray, offset: int) -> np.ndarray:
    if offset <= 0:
        return mask
    out = np.zeros(len(mask), dtype=bool)
    if offset < len(mask):
        out[offset:] = mask[:-offset]
    return out


def _et_minutes(text: str) -> int:
    hh, mm = [int(x) for x in str(text).split(":")]
    return hh * 60 + mm


def _session_vwap_arrays(ctx: dict[str, Any]) -> tuple[np.ndarray, pd.DatetimeIndex, np.ndarray, np.ndarray, np.ndarray]:
    """Cumulative regular-session VWAP and running high/low, known at each bar close."""
    key = "_session_vwap_arrays"
    cached = ctx.get(key)
    if cached is not None:
        return cached
    idx = pd.DatetimeIndex(ctx["index"])
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")
    et = idx.tz_convert(ZoneInfo("America/New_York"))
    dates = np.asarray([d.date() for d in et])
    h, l, c, vol = ctx["high"], ctx["low"], ctx["close"], ctx["volume"]
    n = len(c)
    vwap = np.full(n, np.nan, dtype=np.float64)
    run_hi = np.full(n, np.nan, dtype=np.float64)
    run_lo = np.full(n, np.nan, dtype=np.float64)
    cur = None
    pv = 0.0
    sv = 0.0
    hi = -np.inf
    lo = np.inf
    for i in range(n):
        if cur is None or dates[i] != cur:
            cur = dates[i]
            pv = 0.0
            sv = 0.0
            hi = -np.inf
            lo = np.inf
        typical = (h[i] + l[i] + c[i]) / 3.0
        volume = vol[i] if np.isfinite(vol[i]) and vol[i] > 0 else 0.0
        pv += typical * volume
        sv += volume
        vwap[i] = pv / sv if sv > 0 else np.nan
        if np.isfinite(h[i]):
            hi = max(hi, float(h[i]))
        if np.isfinite(l[i]):
            lo = min(lo, float(l[i]))
        run_hi[i] = hi
        run_lo[i] = lo
    out = (dates, et, vwap, run_hi, run_lo)
    ctx[key] = out
    return out


def _session_vwap_reversion_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    dates, et, vwap, run_hi, run_lo = _session_vwap_arrays(ctx)
    n = ctx["n"]
    c, h = ctx["close"], ctx["high"]
    start = _et_minutes(block["start_time_et"])
    end = _et_minutes(block["end_time_et"])
    minutes = et.hour.to_numpy() * 60 + et.minute.to_numpy()
    in_window = (minutes >= start) & (minutes < end)
    discount = float(block["vwap_discount_pct"]) / 100.0
    range_max = float(block["range_position_max"])
    earlier_max = float(block["earlier_vwap_max_pct"]) / 100.0
    primary = np.zeros(n, dtype=bool)
    for i in range(1, n):
        if dates[i] != dates[i - 1]:
            continue
        if not (np.isfinite(c[i]) and np.isfinite(vwap[i]) and np.isfinite(h[i - 1])):
            continue
        primary[i] = bool(
            in_window[i]
            and c[i] < vwap[i] * (1.0 - discount)
            and c[i] > h[i - 1]
        )
    earlier_ok = np.zeros(n, dtype=bool)
    cur = None
    ok = True
    for i in range(n):
        if cur is None or dates[i] != cur:
            cur = dates[i]
            ok = True
        earlier_ok[i] = ok
        if not (np.isfinite(c[i]) and np.isfinite(vwap[i]) and c[i] < vwap[i] * (1.0 + earlier_max)):
            ok = False
    mask = np.zeros(n, dtype=bool)
    s = 0
    while s < n:
        e = s
        while e + 1 < n and dates[e + 1] == dates[s]:
            e += 1
        for i in range(s + 1, e + 1):
            if not primary[i]:
                continue
            span = float(run_hi[i] - run_lo[i]) if np.isfinite(run_hi[i]) and np.isfinite(run_lo[i]) else np.nan
            if earlier_ok[i] and np.isfinite(span) and span > 0:
                pos = (float(c[i]) - float(run_lo[i])) / span
                if pos <= range_max:
                    mask[i] = True
            break
        s = e + 1
    return mask


def _session_vwap_exit_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    _, _, vwap, _, _ = _session_vwap_arrays(ctx)
    c = ctx["close"]
    threshold = float(block["threshold_pct"]) / 100.0
    return np.isfinite(c) & np.isfinite(vwap) & (c >= vwap * (1.0 + threshold))


def _last_hour_extreme_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    idx = pd.DatetimeIndex(ctx["index"])
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")
    et = idx.tz_convert(ZoneInfo("America/New_York"))
    dates = np.asarray([d.date() for d in et])
    h, l = ctx["high"], ctx["low"]
    n = ctx["n"]
    mask = np.zeros(n, dtype=bool)
    bar_delta = ctx["bar_delta"]
    s = 0
    while s < n:
        e = s
        while e + 1 < n and dates[e + 1] == dates[s]:
            e += 1
        cutoff = idx[e] + bar_delta - pd.Timedelta(hours=1)
        last = [j for j in range(s, e + 1) if idx[j] >= cutoff]
        if last:
            if side == "long":
                day_low = float(np.nanmin(l[s : e + 1]))
                last_low = float(np.nanmin(l[last]))
                if np.isfinite(day_low) and np.isfinite(last_low) and last_low <= day_low + 1e-12:
                    mask[e] = True
            else:
                day_high = float(np.nanmax(h[s : e + 1]))
                last_high = float(np.nanmax(h[last]))
                if np.isfinite(day_high) and np.isfinite(last_high) and last_high >= day_high - 1e-12:
                    mask[e] = True
        s = e + 1
    return mask


def _consecutive_lower_closes_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    c = ctx["close"]
    n = ctx["n"]
    count = int(block["count"])
    mask = np.zeros(n, dtype=bool)
    if n > count:
        for i in range(count, n):
            ok = True
            for k in range(1, count + 1):
                if not (np.isfinite(c[i - k + 1]) and np.isfinite(c[i - k]) and c[i - k + 1] < c[i - k]):
                    ok = False
                    break
            mask[i] = ok
    weekday = block.get("weekday")
    if weekday is not None:
        idx = pd.DatetimeIndex(ctx["index"])
        idx = idx.tz_convert("UTC") if idx.tz is not None else idx.tz_localize("UTC")
        mask &= idx.day_of_week.to_numpy() == int(weekday)
    return mask


def _noise_band_bounds(block: dict[str, Any], ctx: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    """Upper/lower noise boundaries from prior full sessions (no look-ahead)."""
    n = ctx["n"]
    upper = np.full(n, np.nan, dtype=np.float64)
    lower = np.full(n, np.nan, dtype=np.float64)
    idx = pd.DatetimeIndex(ctx["index"])
    if n == 0:
        return upper, lower
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")
    et = idx.tz_convert(ZoneInfo("America/New_York"))
    o, c = ctx["open"], ctx["close"]
    bar_min = ctx["bar_delta"].total_seconds() / 60.0
    if bar_min <= 0 or bar_min != int(bar_min):
        return upper, lower
    bar_min = int(bar_min)
    open_min = _et_minutes(str(block.get("open_time_et", "09:30")))
    close_min = _et_minutes(str(block.get("close_time_et", "16:00")))
    if close_min <= open_min or (close_min - open_min) % bar_min != 0:
        return upper, lower
    expected = (close_min - open_min) // bar_min
    minutes = et.hour.to_numpy() * 60 + et.minute.to_numpy()
    dates = np.asarray([d.date() for d in et])
    unique_dates = sorted(set(dates))
    calendar = None
    try:
        import exchange_calendars as xc

        calendar = xc.get_calendar(
            "XNYS",
            start=pd.Timestamp(unique_dates[0]) - pd.Timedelta(days=7),
            end=pd.Timestamp(unique_dates[-1]) + pd.Timedelta(days=7),
        )
    except Exception:
        calendar = None

    def _calendar_full_session(date: Any) -> bool:
        if calendar is None:
            return True
        try:
            session = pd.Timestamp(date)
            if not calendar.is_session(session):
                return False
            close_ts = calendar.session_close(session)
            if close_ts.tzinfo is None:
                close_ts = close_ts.tz_localize("UTC")
            close_et = close_ts.tz_convert(ZoneInfo("America/New_York"))
            return close_et.hour * 60 + close_et.minute == close_min
        except Exception:
            return True

    full_sessions: list[tuple[list[int], float, float]] = []
    lookback = int(block.get("sessions", 14))
    day_ranges: list[tuple[Any, int, int]] = []
    i = 0
    while i < n:
        date = dates[i]
        j = i
        while j + 1 < n and dates[j + 1] == date:
            j += 1
        day_ranges.append((date, i, j))
        i = j + 1
    for date, start_i, end_i in day_ranges:
        rth = [k for k in range(start_i, end_i + 1) if open_min <= minutes[k] < close_min]
        if not rth or not _calendar_full_session(date):
            continue
        times = [int(minutes[k]) for k in rth]
        if times[0] != open_min:
            continue
        today_open = float(o[rth[0]])
        if len(full_sessions) >= lookback and np.isfinite(today_open) and today_open > 0:
            prior = full_sessions[-lookback:]
            prev_close = prior[-1][2]
            slots = min(len(rth), expected)
            for slot in range(slots):
                if times[slot] != open_min + slot * bar_min:
                    break
                bar_i = rth[slot]
                moves: list[float] = []
                valid = True
                for prior_rth, prior_open, _prior_close in prior:
                    pc = float(c[prior_rth[slot]])
                    if not np.isfinite(pc) or not np.isfinite(prior_open) or prior_open <= 0:
                        valid = False
                        break
                    moves.append(abs(pc / prior_open - 1.0))
                if not valid or not moves:
                    continue
                m = float(np.mean(moves))
                upper[bar_i] = max(today_open, prev_close) * (1.0 + m)
                lower[bar_i] = min(today_open, prev_close) * (1.0 - m)
        complete = (
            len(rth) == expected
            and times[-1] + bar_min == close_min
            and all(times[t + 1] - times[t] == bar_min for t in range(len(times) - 1))
        )
        if complete:
            p0 = float(c[rth[-1]])
            if np.isfinite(today_open) and today_open > 0 and np.isfinite(p0) and p0 > 0:
                full_sessions.append((rth, today_open, p0))
    return upper, lower


def _entry_time_window_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Signal-bar mask whose entry bar clock falls inside the New York window."""
    idx = pd.DatetimeIndex(ctx["index"])
    n = len(idx)
    out = np.zeros(n, dtype=bool)
    if n == 0:
        return out
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")
    et = idx.tz_convert(ZoneInfo("America/New_York"))
    start = _et_minutes(str(block.get("start_time_et", "09:40")))
    end = _et_minutes(str(block.get("end_time_et", "15:00")))
    timing = ctx.get("entry_timing", "next_open")
    if timing == "next_open":
        if n > 1:
            entry_et = et[1:]
            mins = entry_et.hour.to_numpy() * 60 + entry_et.minute.to_numpy()
            out[:-1] = (mins >= start) & (mins < end)
    elif timing == "close_of_bar":
        close_et = et + ctx["bar_delta"]
        mins = close_et.hour.to_numpy() * 60 + close_et.minute.to_numpy()
        out = (mins >= start) & (mins < end)
    else:
        mins = et.hour.to_numpy() * 60 + et.minute.to_numpy()
        out = (mins >= start) & (mins < end)
    return out


def _entry_block_mask(block: dict[str, Any], ctx: dict[str, Any], side: str) -> np.ndarray:
    kind = block["block"]
    n = ctx["n"]
    c = ctx["close"]
    if kind == "always":
        return np.ones(n, dtype=bool)
    if kind == "consecutive_lower_closes":
        return _consecutive_lower_closes_mask(block, ctx)
    if kind == "close_above_prev_close":
        prev = _prev(c)
        return np.isfinite(c) & np.isfinite(prev) & (c > prev)
    if kind == "choppiness":
        values = ind.choppiness_index(
            ctx["high"], ctx["low"], c, int(block.get("period", 15))
        )
        return _compare(values, str(block["op"]), float(block["value"]))
    if kind == "efficiency_ratio":
        values = ind.efficiency_ratio(c, int(block.get("period", 20)))
        return _compare(values, str(block["op"]), float(block["value"]))
    if kind == "noise_band":
        upper, lower = _noise_band_bounds(block, ctx)
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "above_upper" if side == "long" else "below_lower"
        finite = np.isfinite(upper) & np.isfinite(lower) & np.isfinite(c)
        if relation == "above_upper":
            return finite & (c > upper)
        return finite & (c < lower)
    if kind == "entry_time_window":
        return np.ones(n, dtype=bool)
    if kind == "session_vwap_reversion":
        return _session_vwap_reversion_mask(block, ctx)
    if kind == "last_hour_extreme_entry":
        return _last_hour_extreme_mask(block, ctx, side)
    if kind in ("calendar_entry", "futures_expiration_entry"):
        return _event_mask(block, ctx)
    if kind == "pair_flip":
        return _pair_flip_entry_mask(block, ctx, side)
    if kind == "fair_value_gap":
        cache = ctx.setdefault("_fvg_cache", {})
        wait = int(block["wait_bars"])
        if wait not in cache:
            cache[wait] = _fair_value_gap_masks(block, ctx)
        return cache[wait][side]
    if kind == "range_band_ibs":
        if side != "long":
            return np.zeros(n, dtype=bool)
        return _range_band_ibs_mask(block, ctx)
    if kind == "opex_week_entry":
        return _opex_masks(ctx)["week_signal"]
    if kind == "opex_day_entry":
        return _opex_masks(ctx)["day_signal"]
    if kind == "month_flow_schedule":
        masks = _month_flow_masks(ctx)
        return masks["long_entry"] if side == "long" else masks["short_entry"]
    if kind == "sequential_legs":
        return np.zeros(n, dtype=bool)
    if kind == "hma_trend":
        return _hma_trend_mask(block, ctx)
    if kind == "macd_hist_hook":
        direction = str(block.get("direction", "auto"))
        if direction == "auto":
            direction = "bullish" if side == "long" else "bearish"
        return _macd_hist_hook_mask(block, ctx, direction)
    if kind == "rsi_divergence":
        direction = str(block.get("direction", "auto"))
        if direction == "auto":
            direction = "bullish" if side == "long" else "bearish"
        return _rsi_divergence_mask(block, ctx, direction)
    if kind == "vix_term_entry":
        return _vix_term_entry_mask(block, ctx)
    if kind == "fomc_entry":
        return _fomc_entry_mask(block, ctx)
    if kind == "htf_ema":
        htf = ind.htf_ema(
            ctx["index"],
            c,
            timeframe=block.get("timeframe", "4h"),
            period=int(block.get("period", 200)),
            bar_delta=ctx["bar_delta"],
        )
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "above" if side == "long" else "below"
        if relation == "above":
            return np.isfinite(htf) & (c > htf)
        return np.isfinite(htf) & (c < htf)
    if kind == "adx":
        values = ind.adx(ctx["high"], ctx["low"], c, int(block.get("period", 14)))
        return _compare(values, block["op"], float(block["value"]))
    if kind == "stoch_rsi_cross":
        k, d = ind.stoch_rsi(
            c,
            rsi_period=int(block.get("rsi_period", 14)),
            stoch_period=int(block.get("stoch_period", 14)),
            k_period=int(block.get("k_period", 3)),
            d_period=int(block.get("d_period", 3)),
        )
        k_prev = _prev(k)
        d_prev = _prev(d)
        oversold = float(block.get("oversold", 20))
        direction = block.get("direction", "auto")
        if direction == "auto":
            direction = "bullish" if side == "long" else "bearish"
        finite = np.isfinite(k) & np.isfinite(d) & np.isfinite(k_prev) & np.isfinite(d_prev)
        if direction == "bullish":
            return finite & (k_prev < oversold) & (k_prev <= d_prev) & (k > d)
        return finite & (k_prev > 100.0 - oversold) & (k_prev >= d_prev) & (k < d)
    if kind == "qullamaggie_breakout":
        return _qullamaggie_breakout_mask(block, ctx)
    if kind == "macd_triple_divergence":
        params = MacdStrategyParams(
            fast=int(block.get("fast", 12)),
            slow=int(block.get("slow", 26)),
            signal=int(block.get("signal", 9)),
            price_eps=float(block.get("price_eps", 0.001)),
            depth_eps=float(block.get("depth_eps", 0.10)),
            zero_reset=bool(block.get("zero_reset", True)),
            confirmation_bars=int(block.get("confirmation_bars", 2)),
            chain_policy=str(block.get("chain_policy", "ignore_higher_low")),
            price_low_mode=str(block.get("price_low_mode", "swing")),
            strict_pivot=bool(block.get("strict_pivot", False)),
            triple_each=bool(block.get("triple_each", True)),
        )
        cache = ctx.setdefault("_macd_signal_cache", {})
        if params not in cache:
            masks = {"long": np.zeros(n, dtype=bool), "short": np.zeros(n, dtype=bool)}
            for sig in detect_macd_signals(ctx["df"], params):
                cb = int(sig["confirm_bar"])
                sig_side = sig["side"]
                if 0 <= cb < n and sig_side in masks:
                    masks[sig_side][cb] = True
            cache[params] = masks
        return cache[params][side]
    if kind == "outside_bar":
        h, l = ctx["high"], ctx["low"]
        hp, lp = _prev(h), _prev(l)
        return np.isfinite(hp) & np.isfinite(lp) & (h > hp) & (l < lp)
    if kind == "body_multiple":
        body = np.abs(c - ctx["open"])
        prev_body = _prev(body)
        multiple = float(block["multiple"])
        return np.isfinite(prev_body) & (prev_body > 0) & (body >= multiple * prev_body)
    if kind == "close_beyond_prev_extreme":
        hp, lp = _prev(ctx["high"]), _prev(ctx["low"])
        finite = np.isfinite(hp) & np.isfinite(lp)
        if side == "long":
            return finite & (c < lp)
        return finite & (c > hp)
    if kind == "ma_cross":
        direction = block.get("direction", "auto")
        if direction == "auto":
            direction = "bullish" if side == "long" else "bearish"
        return ind.ma_cross_signal(
            c,
            int(block["fast_period"]),
            int(block["slow_period"]),
            str(block.get("ma_type", "sma")),
            str(direction),
        )
    if kind == "price_vs_ma":
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "above" if side == "long" else "below"
        base = ind.price_vs_ma_signal(
            c, int(block["period"]), str(block.get("ma_type", "sma")), str(relation)
        )
        return _shift_mask_forward(base, int(block.get("offset", 0)))
    if kind == "rsi_threshold":
        op = str(block["op"])
        value = float(block["value"])
        if side == "short":
            op = str(block.get("short_op", op))
            value = float(block.get("short_value", value))
        return ind.rsi_threshold_signal(c, int(block["period"]), op, value)
    if kind == "open_gap_below":
        lookback = int(block.get("lookback", 2))
        pct = float(block["pct"]) / 100.0
        o = ctx["open"]
        ref = np.full(n, np.nan, dtype=np.float64)
        if n > lookback:
            ref[lookback:] = c[:-lookback]
        finite = np.isfinite(o) & np.isfinite(ref) & (ref > 0)
        if side == "long":
            return finite & (o <= ref * (1.0 - pct))
        return finite & (o >= ref * (1.0 + pct))
    if kind == "weekday_filter":
        weekday = int(block.get("weekday", 4))
        op = str(block.get("op", "is_not"))
        wd = pd.DatetimeIndex(ctx["index"]).tz_convert("UTC").day_of_week.to_numpy()
        is_day = wd == weekday
        return is_day if op == "is" else ~is_day
    if kind == "aux_asset_down":
        asset = str(block["asset"]).strip().upper()
        col = f"aux_{asset}_close"
        if col not in ctx["df"].columns:
            raise ValueError(f"auxiliary series {col} is not attached")
        aux = ctx["df"][col].to_numpy(dtype=np.float64)
        lookback = int(block.get("lookback", 1))
        prior = np.full(n, np.nan, dtype=np.float64)
        prev = np.full(n, np.nan, dtype=np.float64)
        if n > lookback:
            prior[lookback:] = aux[:-lookback]
        if n > lookback + 1:
            prev[lookback + 1 :] = aux[: -(lookback + 1)]
        finite = np.isfinite(prior) & np.isfinite(prev)
        return finite & (prior < prev)
    if kind == "psar":
        sar, _trend = _psar_for(
            ctx,
            float(block.get("step", dflt.PARABOLIC_SAR_STEP)),
            float(block.get("max_step", dflt.PARABOLIC_SAR_MAX_STEP)),
        )
        relation = str(block.get("relation", "auto"))
        if relation == "auto":
            relation = "below" if side == "long" else "above"
        finite = np.isfinite(sar) & np.isfinite(c)
        if relation == "below":
            return finite & (sar < c)
        return finite & (sar > c)
    if kind == "body_majority":
        body_mid = (ctx["open"] + c) / 2.0
        ma = ind.ma_series(
            c, int(block["period"]), str(block.get("ma_type", "ema"))
        )
        relation = str(block.get("relation", "auto"))
        if relation == "auto":
            relation = "below" if side == "long" else "above"
        finite = np.isfinite(body_mid) & np.isfinite(ma)
        if relation == "below":
            return finite & (body_mid < ma)
        return finite & (body_mid > ma)
    if kind == "rsi_cross":
        direction = block.get("direction", "auto")
        if direction == "auto":
            direction = "bullish" if side == "long" else "bearish"
        return ind.rsi_cross_signal(
            c, int(block["period"]), float(block["level"]), str(direction)
        )
    if kind == "ema_ribbon":
        direction = block.get("direction", "auto")
        if direction == "auto":
            direction = "bullish" if side == "long" else "bearish"
        return ind.ema_ribbon_signal(c, [int(p) for p in block["periods"]], str(direction))
    if kind == "ema_filter":
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "above" if side == "long" else "below"
        return ind.ema_filter_signal(c, int(block["period"]), str(relation))
    if kind == "support_resistance":
        lookback = int(block.get("lookback", 20))
        left = int(block.get("pivot_left", 2))
        right = int(block.get("pivot_right", 2))
        support, resistance = ind.nearest_swing_levels(
            ctx["high"], ctx["low"], lookback=lookback, left=left, right=right
        )
        level = block.get("level", "auto")
        mode = block.get("mode", "auto")
        cp = _prev(c)
        finite_c = np.isfinite(c) & np.isfinite(cp)
        if side == "long":
            use_level = "support" if level in ("support", "low") else ("resistance" if level in ("resistance", "high") else "resistance")
            if level == "auto":
                use_level = "support" if mode == "bounce" else "resistance"
            if use_level == "support":
                sup = support
                if mode == "breakout":
                    return finite_c & np.isfinite(sup) & (c < sup) & (cp >= sup)
                return np.isfinite(sup) & (ctx["low"] <= sup) & (c > sup)
            res = resistance
            if mode == "bounce":
                return np.isfinite(res) & (ctx["high"] >= res) & (c < res)
            return finite_c & np.isfinite(res) & (c > res) & (cp <= res)
        use_level = "resistance" if level in ("resistance", "high") else ("support" if level in ("support", "low") else "support")
        if level == "auto":
            use_level = "resistance" if mode == "bounce" else "support"
        if use_level == "resistance":
            res = resistance
            if mode == "breakout":
                return finite_c & np.isfinite(res) & (c > res) & (cp <= res)
            return np.isfinite(res) & (ctx["high"] >= res) & (c < res)
        sup = support
        if mode == "bounce":
            return np.isfinite(sup) & (ctx["low"] <= sup) & (c > sup)
        return finite_c & np.isfinite(sup) & (c < sup) & (cp >= sup)
    if kind == "breakout":
        lookback = int(block.get("lookback", 20))
        level = block.get("level", "auto")
        if level == "auto":
            level = "high" if side == "long" else "low"
        require_cross = bool(block.get("require_cross", True))
        cp = _prev(c)
        if level == "high":
            prior = ind.swing_high(ctx["high"], lookback, include_current=False)
            if not require_cross:
                return np.isfinite(prior) & np.isfinite(c) & (c > prior)
            return np.isfinite(prior) & np.isfinite(cp) & (c > prior) & (cp <= prior)
        prior = ind.swing_low(ctx["low"], lookback, include_current=False)
        if not require_cross:
            return np.isfinite(prior) & np.isfinite(c) & (c < prior)
        return np.isfinite(prior) & np.isfinite(cp) & (c < prior) & (cp >= prior)
    if kind == "pullback":
        target = block.get("target", "ma")
        if target == "ma":
            period = int(block.get("ma_period", 20))
            ma = ind.ma_series(c, period, str(block.get("ma_type", "sma")))
            if side == "long":
                return np.isfinite(ma) & (ctx["low"] <= ma) & (c > ma)
            return np.isfinite(ma) & (ctx["high"] >= ma) & (c < ma)
        lookback = int(block.get("lookback", 20))
        support, resistance = ind.nearest_swing_levels(ctx["high"], ctx["low"], lookback=lookback)
        level = block.get("level", "auto")
        if side == "long":
            lvl = support if level in ("auto", "support") else resistance
            return np.isfinite(lvl) & (ctx["low"] <= lvl) & (c > lvl)
        lvl = resistance if level in ("auto", "resistance") else support
        return np.isfinite(lvl) & (ctx["high"] >= lvl) & (c < lvl)
    if kind == "price_action":
        pattern = block.get("pattern", "close_beyond_range")
        prev_color = block.get("prev_color")
        if pattern == "engulfing":
            o = ctx["open"]
            po = _prev(o)
            pc = _prev(c)
            finite = np.isfinite(po) & np.isfinite(pc)
            if side == "long":
                return finite & (pc < po) & (c > o) & (o <= pc) & (c >= po)
            return finite & (pc > po) & (c < o) & (o >= pc) & (c <= po)
        hp, lp = _prev(ctx["high"]), _prev(ctx["low"])
        finite = np.isfinite(hp) & np.isfinite(lp)
        if prev_color:
            po = _prev(ctx["open"])
            pc = _prev(c)
            finite = finite & np.isfinite(po) & np.isfinite(pc)
            finite = finite & ((pc > po) if side == "long" else (pc < po))
        if side == "long":
            return finite & (c > hp)
        return finite & (c < lp)
    if kind == "trendline":
        return _trendline_mask(block, ctx, side)
    if kind == "order_block":
        return _order_block_mask(block, ctx, side)
    if kind == "wedge_breakout":
        return wedge_block.wedge_entry_mask(block, ctx, side)
    if kind == "order_block_retest":
        return order_block_retest_block.order_block_retest_mask(block, ctx, side)
    if kind == "absolute_price_entry":
        return price_level_block.absolute_level_entry_mask(block, ctx, side)
    if kind == "range_midpoint":
        return _range_midpoint_entry_mask(block, ctx, side)
    if kind == "pullback_depth":
        return _pullback_depth_mask(block, ctx, side)
    if kind == "large_down_day_volume":
        return _large_down_day_volume_mask(block, ctx)
    if kind == "volume_support_resistance":
        return _volume_support_resistance_mask(block, ctx, side)
    if kind == "macd_cross":
        return _macd_cross_mask(block, ctx, side)
    if kind == "prev_close_break":
        return _prev_close_break_mask(ctx, side)
    if kind == "williams_r":
        wr = _williams_r(ctx["high"], ctx["low"], c, int(block.get("period", 14)))
        return _compare(wr, str(block["op"]), float(block["value"]))
    if kind == "bollinger_breakout":
        _, upper, lower = _bollinger(c, int(block.get("period", 20)), float(block.get("mult", 2.0)))
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "above_upper" if side == "long" else "below_lower"
        finite = np.isfinite(upper) & np.isfinite(lower) & np.isfinite(c)
        if relation == "above_upper":
            return finite & (c > upper)
        return finite & (c < lower)
    if kind == "keltner_breakout":
        _, upper, lower = _keltner(
            ctx["high"],
            ctx["low"],
            c,
            int(block["period"]),
            float(block["atr_mult"]),
            str(block.get("atr_method", dflt.KELTNER_ATR_METHOD)),
        )
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "above_upper" if side == "long" else "below_lower"
        finite = np.isfinite(upper) & np.isfinite(lower) & np.isfinite(c)
        if relation == "above_upper":
            return finite & (c > upper)
        return finite & (c < lower)
    if kind == "zscore":
        z = _zscore(c, int(block.get("period", 20)))
        return _compare(z, str(block["op"]), float(block["value"]))
    if kind == "momentum_cross":
        lookback = int(block.get("lookback", 10))
        value = float(block.get("value", 0.0))
        mom = np.full(n, np.nan, dtype=np.float64)
        if n > lookback:
            mom[lookback:] = c[lookback:] - c[:-lookback]
        prev_mom = _prev(mom)
        finite = np.isfinite(mom) & np.isfinite(prev_mom)
        direction = block.get("direction", "auto")
        if direction == "auto":
            direction = "bullish" if side == "long" else "bearish"
        if direction == "bullish":
            return finite & (mom > value) & (prev_mom <= value)
        return finite & (mom < value) & (prev_mom >= value)
    if kind == "weekday_pullback":
        weekday = int(block.get("weekday", 0))
        idx = ctx["index"]
        wd = np.array([d.weekday() for d in idx], dtype=int)
        if side == "long":
            prior = _prev(ctx["low"])
            return (wd == weekday) & np.isfinite(prior) & np.isfinite(c) & (c < prior)
        prior = _prev(ctx["high"])
        return (wd == weekday) & np.isfinite(prior) & np.isfinite(c) & (c > prior)
    if kind == "opening_range_breakout":
        bars = int(block.get("bars", 1))
        o = ctx["open"]
        h = ctx["high"]
        l = ctx["low"]
        first = ctx["session_first"]
        last = ctx["session_last"]
        mask = np.zeros(n, dtype=bool)
        starts = np.flatnonzero(first)
        for s in starts:
            e = s
            while e + 1 < n and not first[e + 1]:
                e += 1
            r_end = s + bars - 1
            if r_end >= e:
                continue
            rh = float(np.max(h[s : r_end + 1]))
            rl = float(np.min(l[s : r_end + 1]))
            bull = bool(c[s] > o[s])
            bear = bool(c[s] < o[s])
            for i in range(r_end + 1, e + 1):
                if side == "long":
                    if bull and c[i] > rh and c[i - 1] <= rh:
                        mask[i] = True
                        break
                else:
                    if bear and c[i] < rl and c[i - 1] >= rl:
                        mask[i] = True
                        break
        return mask
    if kind == "ema_vs_past":
        values = ind.ema(c, int(block["period"]))
        lookback = int(block.get("lookback", 1))
        past = np.full(n, np.nan, dtype=np.float64)
        if n > lookback:
            past[lookback:] = values[:-lookback]
        finite = np.isfinite(values) & np.isfinite(past)
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "above" if side == "long" else "below"
        if relation == "above":
            return finite & (values > past)
        return finite & (values < past)
    if kind == "rolling_vwap_discount":
        period = int(block.get("period", 10))
        pct = float(block.get("pct", 1.0)) / 100.0
        typical = (ctx["high"] + ctx["low"] + c) / 3.0
        pv = pd.Series(typical * ctx["volume"]).rolling(period, min_periods=period).sum().to_numpy(dtype=np.float64)
        vol = pd.Series(ctx["volume"]).rolling(period, min_periods=period).sum().to_numpy(dtype=np.float64)
        with np.errstate(divide="ignore", invalid="ignore"):
            vwap = np.where(vol > 0, pv / vol, np.nan)
        finite = np.isfinite(vwap) & np.isfinite(c)
        relation = str(block.get("relation", "below"))
        if relation == "above":
            return finite & (c >= vwap * (1.0 + pct))
        return finite & (c <= vwap * (1.0 - pct))
    if kind == "demarker":
        period = int(block.get("period", 5))
        prev_c = _prev(c)
        dmax = np.maximum(ctx["high"] - prev_c, 0.0)
        dmin = np.maximum(prev_c - ctx["low"], 0.0)
        sum_max = pd.Series(dmax).rolling(period, min_periods=period).sum().to_numpy(dtype=np.float64)
        sum_min = pd.Series(dmin).rolling(period, min_periods=period).sum().to_numpy(dtype=np.float64)
        denom = sum_max + sum_min
        with np.errstate(divide="ignore", invalid="ignore"):
            dm = np.where(denom > 0, 100.0 * sum_max / denom, np.nan)
        return _compare(dm, str(block["op"]), float(block["value"]))
    if kind == "close_lowest":
        lookback = int(block.get("lookback", 7))
        rolling_min = pd.Series(c).rolling(lookback, min_periods=lookback).min().to_numpy(dtype=np.float64)
        return np.isfinite(rolling_min) & np.isfinite(c) & (c <= rolling_min)
    if kind == "linreg_hook":
        period = int(block.get("period", 3))
        typical = (ctx["high"] + ctx["low"] + ctx["close"]) / 3.0
        slope = ind.linreg_slope(typical, period)
        prev_slope = _prev(slope)
        prev2_slope = _prev(prev_slope)
        finite = np.isfinite(slope) & np.isfinite(prev_slope) & np.isfinite(prev2_slope)
        hook = finite & (slope > prev_slope) & (prev_slope < prev2_slope)
        if block.get("require_red", True):
            hook = hook & (c < ctx["open"])
        if side == "long":
            return hook
        return finite & (slope < prev_slope) & (prev_slope > prev2_slope) & (
            (c > ctx["open"]) if block.get("require_red", True) else True
        )
    raise ValueError(f"unknown entry block: {kind}")


def _rule_exit_mask(block: dict[str, Any], ctx: dict[str, Any]) -> np.ndarray:
    """Exit condition masks that do not depend on the open position side."""
    kind = block.get("block")
    c = ctx["close"]
    n = ctx["n"]
    if kind in ("next_open_exit", "same_bar_close_exit"):
        return np.ones(n, dtype=bool)
    if kind == "rsi_exit":
        return ind.rsi_threshold_signal(c, int(block["period"]), str(block["op"]), float(block["value"]))
    if kind == "macd_cross_exit":
        line, sig, _ = ind.macd(
            c,
            int(block.get("fast", 12)),
            int(block.get("slow", 26)),
            int(block.get("signal", 9)),
        )
        prev_line = _prev(line)
        prev_sig = _prev(sig)
        finite = np.isfinite(line) & np.isfinite(sig) & np.isfinite(prev_line) & np.isfinite(prev_sig)
        if str(block.get("direction", "bearish")) == "bullish":
            return finite & (line > sig) & (prev_line <= prev_sig)
        return finite & (line < sig) & (prev_line >= prev_sig)
    if kind == "ma_cross_exit":
        return ind.ma_cross_signal(
            c,
            int(block["fast_period"]),
            int(block["slow_period"]),
            str(block.get("ma_type", "sma")),
            str(block.get("direction", "bearish")),
        )
    if kind == "prev_high_exit":
        lookback = int(block.get("lookback", 1))
        prior = np.full(n, np.nan, dtype=np.float64)
        if n > lookback:
            prior[lookback:] = ctx["high"][:-lookback]
        finite = np.isfinite(c) & np.isfinite(prior)
        return finite & (c > prior)
    if kind == "prev_low_exit":
        lookback = int(block.get("lookback", 1))
        prior = np.full(n, np.nan, dtype=np.float64)
        if n > lookback:
            prior[lookback:] = pd.Series(ctx["low"]).rolling(lookback, min_periods=lookback).min().shift(1).to_numpy(dtype=np.float64)[lookback:]
        finite = np.isfinite(c) & np.isfinite(prior)
        return finite & (c < prior)
    if kind == "rolling_close_highest_exit":
        lookback = int(block.get("lookback", 7))
        rolling_max = pd.Series(c).rolling(lookback, min_periods=lookback).max().to_numpy(dtype=np.float64)
        return np.isfinite(rolling_max) & np.isfinite(c) & (c >= rolling_max)
    if kind == "prev_close_exit":
        lookback = int(block.get("lookback", dflt.PREV_CLOSE_LOOKBACK))
        prior = np.full(n, np.nan, dtype=np.float64)
        if n > lookback:
            prior[lookback:] = c[:-lookback]
        finite = np.isfinite(c) & np.isfinite(prior)
        return finite & (c > prior)
    if kind == "williams_r_exit":
        wr = _williams_r(ctx["high"], ctx["low"], c, int(block.get("period", 14)))
        return _compare(wr, str(block["op"]), float(block["value"]))
    if kind == "bollinger_exit":
        _, upper, lower = _bollinger(c, int(block.get("period", 20)), float(block.get("mult", 2.0)))
        relation = block.get("relation", "auto")
        if relation == "auto":
            relation = "below_lower" if ctx.get("side") == "long" else "above_upper"
        finite = np.isfinite(upper) & np.isfinite(lower) & np.isfinite(c)
        if relation == "below_lower":
            return finite & (c < lower)
        return finite & (c > upper)
    if kind == "typical_price_exit":
        typical = (ctx["high"] + ctx["low"] + c) / 3.0
        finite = np.isfinite(typical) & np.isfinite(c)
        if str(block.get("relation", "above")) == "below":
            return finite & (c < typical)
        return finite & (c > typical)
    if kind == "zscore_exit":
        z = _zscore(c, int(block.get("period", 20)))
        return _compare(z, str(block["op"]), float(block["value"]))
    if kind == "session_end_exit":
        return np.asarray(ctx["session_last"], dtype=bool).copy()
    if kind == "pair_flip_exit":
        return _pair_flip_exit_mask(ctx)
    if kind == "opex_day_exit":
        return _opex_masks(ctx)["expiration_exit"]
    if kind == "month_flow_exit":
        return np.zeros(n, dtype=bool)
    if kind == "vix_term_exit":
        return _vix_term_exit_mask(block, ctx)
    if kind == "time_of_day_exit":
        return _time_of_day_exit_mask(block, ctx)
    if kind == "session_vwap_exit":
        return _session_vwap_exit_mask(block, ctx)
    if kind == "hma_exit":
        return _hma_trend_mask(block, ctx)
    if kind == "macd_hist_hook_exit":
        direction = str(block.get("direction", "auto"))
        if direction == "auto":
            direction = "bearish" if ctx.get("side") == "long" else "bullish"
        return _macd_hist_hook_mask(block, ctx, direction)
    if kind == "rsi_divergence_exit":
        direction = str(block.get("direction", "auto"))
        if direction == "auto":
            direction = "bearish" if ctx.get("side") == "long" else "bullish"
        return _rsi_divergence_mask(block, ctx, direction)
    if kind == "sequential_legs_exit":
        return np.zeros(n, dtype=bool)
    return np.zeros(n, dtype=bool)


def _prepare_sequential(ctx: dict[str, Any], block: dict[str, Any]) -> dict[str, Any]:
    """Build causal entry/exit masks for the two sequential legs."""
    legs: list[dict[str, Any]] = []
    for leg in block["legs"]:
        entry = leg["entry"]
        exit_block = leg["exit"]
        entry_kind = str(entry["block"])
        entry_mask = None if entry_kind == "after_previous_exit" else _event_mask(entry, ctx)
        if entry_mask is not None:
            entry_mask = _mask_close_only(entry_mask, entry, ctx)
        exit_kind = str(exit_block["block"])
        if exit_kind == "time_exit":
            exit_mask = None
            exit_bars = int(exit_block["bars"])
        else:
            exit_mask = _event_mask(exit_block, ctx)
            exit_mask = _mask_close_only(exit_mask, exit_block, ctx)
            exit_bars = None
        legs.append(
            {
                "side": str(leg["side"]),
                "entry_kind": entry_kind,
                "entry_mask": entry_mask,
                "exit_kind": exit_kind,
                "exit_mask": exit_mask,
                "exit_bars": exit_bars,
            }
        )
    return {"legs": legs}


def _init_context(df: pd.DataFrame, spec: dict[str, Any]) -> dict[str, Any]:
    idx = pd.DatetimeIndex(df.index)
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    else:
        idx = idx.tz_convert("UTC")
    timeframe = spec["timeframe"]
    instrument = resolve_instrument(spec.get("asset"))
    bar_delta = TIMEFRAME_DELTA[timeframe]
    o = df["open"].to_numpy(dtype=np.float64)
    h = df["high"].to_numpy(dtype=np.float64)
    l = df["low"].to_numpy(dtype=np.float64)
    c = df["close"].to_numpy(dtype=np.float64)
    v = df["volume"].to_numpy(dtype=np.float64)
    side = spec["side"]
    sides = ["long", "short"] if side == "both" else [side]
    ctx: dict[str, Any] = {
        "df": df,
        "spec": spec,
        "index": idx,
        "timeframe": timeframe,
        "bar_delta": bar_delta,
        "bar_hours": bar_delta.total_seconds() / 3600.0,
        "n": len(df),
        "open": o,
        "high": h,
        "low": l,
        "close": c,
        "volume": v,
        "side": side,
        "sides": sides,
        "entry_timing": spec.get("entry_timing", "next_open"),
        "fee_rate": float(spec["costs"]["fee_rate"]),
        "tick_size": float(spec["costs"]["tick_size"]),
        "tick_value": float(spec["costs"].get("tick_value", instrument.tick_value)),
        "point_value": float(
            float(spec["costs"].get("tick_value", instrument.tick_value))
            / float(spec["costs"]["tick_size"])
            if float(spec["costs"]["tick_size"]) > 0
            else instrument.point_value
        ),
        "slip": float(spec["costs"]["slippage_ticks"]) * float(spec["costs"]["tick_size"]),
        "short_borrow_rate_annual": float(spec["costs"].get("short_borrow_rate_annual", 0.0)),
        "risk_pct": float(spec["sizing"]["risk_pct"]) / 100.0,
        "initial_equity": float(spec["sizing"].get("initial_equity", 10000.0)),
        "max_leverage": min(float(spec["sizing"].get("max_leverage", 1.0)), 1.0),
        "exit_close_in_profit": any(b.get("block") == "close_in_profit" for b in spec["exit"]),
        "exit_fpo": any(b.get("block") == "fpo_exit" for b in spec["exit"]),
        "exit_time_bars": next(
            (
                int(b.get("bars", 1))
                for b in spec["exit"]
                if b.get("block") == "time_exit" and b.get("execution", "close") != "next_open"
            ),
            None,
        ),
        "exit_time_next_open_bars": next(
            (
                int(b.get("bars", 1))
                for b in spec["exit"]
                if b.get("block") == "time_exit" and b.get("execution", "close") == "next_open"
            ),
            None,
        ),
    }
    ctx["ohlc_blocks"] = _spec_uses_ohlc_blocks(spec)
    ctx["close_only_rule"] = _close_only_rule_applies(spec)
    ctx["close_only"] = (
        _close_only_mask_for_frame(df) if ctx["close_only_rule"] else np.zeros(len(df), dtype=bool)
    )
    dates = idx.tz_convert("UTC").normalize().to_numpy()
    ctx["session_first"] = np.r_[True, dates[1:] != dates[:-1]] if len(dates) else np.array([], dtype=bool)
    ctx["session_last"] = np.r_[dates[:-1] != dates[1:], True] if len(dates) else np.array([], dtype=bool)
    if "pair_long_close" in df.columns and "pair_short_close" in df.columns:
        ctx["pair"] = {
            "long_close": df["pair_long_close"].to_numpy(dtype=np.float64),
            "short_close": df["pair_short_close"].to_numpy(dtype=np.float64),
            "events": _pair_event_arrays(ctx),
            "opening_leg": (_pair_block(spec) or {}).get("opening_leg", "long_TLT_short_SPY"),
            "long_asset": (_pair_block(spec) or {}).get("long_asset", "TLT"),
            "short_asset": (_pair_block(spec) or {}).get("short_asset", "SPY"),
            "flat_between_legs": bool((_pair_block(spec) or {}).get("flat_between_legs", False)),
        }
    ctx["exit_event_masks"] = [
        (str(b.get("block")), _mask_close_only(_event_mask(b, ctx), b, ctx))
        for b in spec["exit"]
        if b.get("block") in ("calendar_exit", "futures_expiration_exit")
    ]
    ctx["exit_event_masks"].extend(
        (str(b.get("block")), _mask_close_only(_rule_exit_mask(b, ctx), b, ctx))
        for b in spec["exit"]
        if not (
            b.get("block") == "time_of_day_exit"
            and b.get("execution", "close") == "open"
        )
        and (
            b.get("block") in (
                "macd_cross_exit",
                "ma_cross_exit",
                "prev_high_exit",
                "williams_r_exit",
                "bollinger_exit",
                "typical_price_exit",
                "zscore_exit",
                "session_end_exit",
                "pair_flip_exit",
                "opex_day_exit",
                "vix_term_exit",
                "time_of_day_exit",
                "hma_exit",
                "macd_hist_hook_exit",
                "rsi_divergence_exit",
                "sequential_legs_exit",
                "same_bar_close_exit",
            )
            or (
                b.get("block") == "rsi_exit"
                and b.get("execution", "close") != "next_open"
            )
            or (
                b.get("block") == "rolling_close_highest_exit"
                and b.get("execution", "next_open") != "next_open"
            )
        )
    )
    ctx["exit_open_masks"] = [
        (str(b.get("block")), _mask_close_only(_rule_exit_mask(b, ctx), b, ctx))
        for b in spec["exit"]
        if b.get("block") == "time_of_day_exit"
        and b.get("execution", "close") == "open"
    ]
    ctx["exit_next_open_masks"] = [
        (str(b.get("block")), _mask_close_only(_rule_exit_mask(b, ctx), b, ctx))
        for b in spec["exit"]
        if b.get("block") in ("prev_low_exit", "prev_close_exit", "next_open_exit", "session_vwap_exit")
        or (
            b.get("block") == "rsi_exit"
            and b.get("execution", "close") == "next_open"
        )
        or (
            b.get("block") == "rolling_close_highest_exit"
            and b.get("execution", "next_open") == "next_open"
        )
    ]
    ctx["exit_side_masks"] = []
    for b in spec["exit"]:
        if b.get("block") == "close_vs_ma_exit":
            ma = ind.ma_series(
                c, int(b.get("period", 5)), str(b.get("ma_type", "sma"))
            )
            finite = np.isfinite(ma) & np.isfinite(c)
            rel = str(b.get("relation", "auto"))
            if rel == "auto":
                masks = {"long": finite & (c > ma), "short": finite & (c < ma)}
            elif rel == "above":
                masks = {"long": finite & (c > ma), "short": finite & (c > ma)}
            else:
                masks = {"long": finite & (c < ma), "short": finite & (c < ma)}
            ctx["exit_side_masks"].append(("close_vs_ma_exit", masks))
        elif b.get("block") == "psar_exit":
            sar, _trend = _psar_for(
                ctx,
                float(b.get("step", dflt.PARABOLIC_SAR_STEP)),
                float(b.get("max_step", dflt.PARABOLIC_SAR_MAX_STEP)),
            )
            finite = np.isfinite(sar) & np.isfinite(c)
            ctx["exit_side_masks"].append(
                ("psar_exit", {"long": finite & (c < sar), "short": finite & (c > sar)})
            )
    if any(b.get("block") == "month_flow_exit" for b in spec["exit"]):
        mf = _month_flow_masks(ctx)
        ctx["exit_side_masks"].append(
            ("month_flow_exit", {"long": mf["long_exit"], "short": mf["short_exit"]})
        )
    seq_block = _sequential_block(spec)
    ctx["sequential"] = _prepare_sequential(ctx, seq_block) if seq_block is not None else None
    stop = spec["stop"]
    if stop["block"] in ("signal_bar_extreme_atr", "prev_bar_extreme_atr", "entry_minus_atr", "atr_trail"):
        ctx["atr"] = ind.atr(
            h,
            l,
            c,
            period=int(stop.get("atr_period", 14)),
            method=stop.get("atr_method", "sma"),
        )
    else:
        ctx["atr"] = None
    if stop["block"] == "swing_trail":
        pivot = int(stop.get("pivot", dflt.SWING_PIVOT_LENGTH))
        ph, pl = ind.swing_pivots(h, l, left=pivot, right=pivot)
        last_hi = np.full(len(h), np.nan, dtype=np.float64)
        last_lo = np.full(len(h), np.nan, dtype=np.float64)
        cur_hi = np.nan
        cur_lo = np.nan
        for j in range(len(h)):
            p = j - pivot
            if p >= 0:
                if ph[p]:
                    cur_hi = float(h[p])
                if pl[p]:
                    cur_lo = float(l[p])
            last_hi[j] = cur_hi
            last_lo[j] = cur_lo
        ctx["swing_last_high"] = last_hi
        ctx["swing_last_low"] = last_lo
    else:
        ctx["swing_last_high"] = None
        ctx["swing_last_low"] = None
    ctx["stop_adr"] = (
        ind.sma(h - l, int(stop.get("adr_period", 20))) if "adr_period" in stop else None
    )
    q_manage = next((b for b in spec["exit"] if b.get("block") == "qullamaggie_manage"), None)
    ctx["q_manage"] = q_manage
    ctx["q_ma"] = (
        ind.sma(c, int(q_manage.get("trail_ma_period", 10))) if q_manage is not None else None
    )
    ema_exit = next((b for b in spec["exit"] if b.get("block") == "ema_exit"), None)
    if ema_exit is None:
        ctx["exit_ema_ma"] = None
        ctx["exit_ema_relation"] = None
    else:
        ma_type = str(ema_exit.get("ma_type", "ema"))
        period = int(ema_exit.get("period", 9))
        ctx["exit_ema_ma"] = ind.ma_series(c, period, ma_type)
        ctx["exit_ema_relation"] = ema_exit.get("relation", "auto")
    signals: dict[str, np.ndarray] = {}
    for s in sides:
        mask = np.ones(ctx["n"], dtype=bool)
        for block in spec["entry"]:
            block_mask = _entry_block_mask(block, ctx, s)
            mask &= _mask_close_only(block_mask, block, ctx)
        if _block_uses_ohlc(spec.get("stop")):
            mask = _mask_close_only(mask, spec.get("stop"), ctx)
        signals[s] = mask
    window_block = next((b for b in spec["entry"] if b.get("block") == "entry_time_window"), None)
    if window_block is not None:
        window_mask = _entry_time_window_mask(window_block, ctx)
        for s in sides:
            signals[s] = signals[s] & window_mask
    ctx["entry_signals"] = signals
    rearm = spec.get("rearm")
    if rearm:
        band_block = next(b for b in spec["entry"] if b.get("block") == "noise_band")
        upper, lower = _noise_band_bounds(band_block, ctx)
        finite = np.isfinite(upper) & np.isfinite(lower) & np.isfinite(c)
        ctx["rearm_inside"] = finite & (c >= lower) & (c <= upper)
        et_idx = pd.DatetimeIndex(ctx["index"])
        if et_idx.tz is None:
            et_idx = et_idx.tz_localize("UTC")
        et_dates = np.asarray([d.date() for d in et_idx.tz_convert(ZoneInfo("America/New_York"))])
        session_first = np.r_[True, et_dates[1:] != et_dates[:-1]] if len(et_dates) else np.array([], dtype=bool)
        if bool(rearm.get("reset_on_new_session", True)):
            ctx["rearm_new_session"] = session_first
        else:
            ctx["rearm_new_session"] = np.zeros(len(et_dates), dtype=bool)
    else:
        ctx["rearm_inside"] = None
        ctx["rearm_new_session"] = None
    return ctx


def prepare_context(df: pd.DataFrame, spec: dict[str, Any]) -> dict[str, Any]:
    """Validate the spec and precompute causal signal/indicator arrays."""
    spec = validate_spec(spec)
    return _init_context(df, spec)


def _stop_price(
    ctx: dict[str, Any], side: str, sig_bar: int, entry_ref: float | None = None
) -> float:
    stop = ctx["spec"]["stop"]
    kind = stop["block"]
    close_only = ctx.get("close_only")
    if (
        ctx.get("close_only_rule")
        and kind in OHLC_STOP_BLOCKS
        and close_only is not None
        and 0 <= sig_bar < len(close_only)
        and bool(close_only[sig_bar])
    ):
        return float("nan")
    if kind == "signal_bar_extreme":
        return float(ctx["low"][sig_bar]) if side == "long" else float(ctx["high"][sig_bar])
    if kind == "signal_bar_extreme_atr":
        a = float(ctx["atr"][sig_bar])
        if not np.isfinite(a):
            return float("nan")
        mult = float(stop.get("atr_mult", 1.0))
        if side == "long":
            return float(ctx["low"][sig_bar] - mult * a)
        return float(ctx["high"][sig_bar] + mult * a)
    if kind == "prev_bar_extreme_atr":
        prev = int(sig_bar) - 1
        if prev < 0:
            return float("nan")
        a = float(ctx["atr"][sig_bar])
        if not np.isfinite(a):
            return float("nan")
        mult = float(stop.get("atr_mult", 1.0))
        if side == "long":
            return float(ctx["low"][prev] - mult * a)
        return float(ctx["high"][prev] + mult * a)
    if kind in ("percent_from_entry", "swing_trail"):
        if entry_ref is None or not np.isfinite(entry_ref) or entry_ref <= 0:
            return float("nan")
        pct = float(stop["pct"]) / 100.0
        if side == "long":
            return float(entry_ref * (1.0 - pct))
        return float(entry_ref * (1.0 + pct))
    if kind == "entry_minus_atr":
        if entry_ref is None or not np.isfinite(entry_ref) or not np.isfinite(entry_ref) or entry_ref <= 0:
            return float("nan")
        a = float(ctx["atr"][sig_bar]) if ctx.get("atr") is not None else float("nan")
        if not np.isfinite(a):
            return float("nan")
        mult = float(stop.get("atr_mult", 1.0))
        if side == "long":
            return float(entry_ref - mult * a)
        return float(entry_ref + mult * a)
    if kind == "atr_trail":
        if entry_ref is None or not np.isfinite(entry_ref) or entry_ref <= 0:
            return float("nan")
        a = float(ctx["atr"][sig_bar]) if ctx.get("atr") is not None else float("nan")
        if not np.isfinite(a):
            return float("nan")
        mult = float(stop.get("initial_atr_mult", 2.0))
        if side == "long":
            return float(entry_ref - mult * a)
        return float(entry_ref + mult * a)
    if kind == "parabolic_sar":
        sar, _trend = _psar_for(
            ctx,
            float(stop.get("step", dflt.PARABOLIC_SAR_STEP)),
            float(stop.get("max_step", dflt.PARABOLIC_SAR_MAX_STEP)),
        )
        return float(sar[sig_bar]) if 0 <= sig_bar < len(sar) else float("nan")
    if kind == "wedge_structural_stop":
        wedge_entry = next(
            (b for b in ctx["spec"]["entry"] if b.get("block") == "wedge_breakout"),
            None,
        )
        if wedge_entry is None:
            return float("nan")
        return wedge_block.wedge_stop_price(wedge_entry, ctx, side, sig_bar)
    if kind == "absolute_price_stop":
        return price_level_block.absolute_level_stop_price(stop, ctx, side)
    if kind == "order_block_low_stop":
        return order_block_plan_block.order_block_low_stop_price(stop, ctx, side, sig_bar)
    if kind == "none":
        return float("nan")
    raise ValueError(f"unknown stop block: {kind}")


def _target_ladder(
    ctx: dict[str, Any], side: str, entry_ref: float, stop_ref: float | None, sig_bar: int
) -> list[dict[str, Any]]:
    target = ctx["spec"]["target"]
    kind = target["block"]
    if kind == "none":
        return []
    close_only = ctx.get("close_only")
    if (
        ctx.get("close_only_rule")
        and kind in OHLC_TARGET_BLOCKS
        and close_only is not None
        and 0 <= sig_bar < len(close_only)
        and bool(close_only[sig_bar])
    ):
        return []
    sign = 1.0 if side == "long" else -1.0
    risk = 0.0 if stop_ref is None else abs(entry_ref - stop_ref)
    legs: list[dict[str, Any]] = []
    if kind == "swing_level":
        level = target.get("level", "auto")
        if level == "auto":
            level = "high" if side == "long" else "low"
        lookback = int(target.get("lookback", 20))
        pivot = int(target.get("pivot", 2))
        cache = ctx.setdefault("_sr_cache", {})
        key = (pivot,)
        if key not in cache:
            cache[key] = ind.swing_pivots(ctx["high"], ctx["low"], left=pivot, right=pivot)
        ph, pl = cache[key]
        start = max(0, sig_bar - lookback)
        end = min(len(ctx["close"]), sig_bar - pivot + 1)
        price = np.nan
        if risk > 0 and end > start:
            if level == "high":
                idxs = np.flatnonzero(ph[start:end]) + start
                vals = ctx["high"][idxs]
                vals = vals[np.isfinite(vals) & (vals > float(entry_ref))]
                if len(vals):
                    price = float(np.min(vals))
            else:
                idxs = np.flatnonzero(pl[start:end]) + start
                vals = ctx["low"][idxs]
                vals = vals[np.isfinite(vals) & (vals < float(entry_ref))]
                if len(vals):
                    price = float(np.max(vals))
        if not np.isfinite(price) or risk <= 0:
            return []
        legs.append(
            {
                "price": price,
                "r_multiple": float(abs(price - entry_ref) / risk),
                "fraction": 1.0,
                "filled": False,
            }
        )
        return legs
    if kind == "percent_target":
        pct = float(target["pct"])
        price = float(entry_ref * (1.0 + sign * pct / 100.0))
        legs.append(
            {
                "price": price,
                "r_multiple": float(abs(price - entry_ref) / risk) if risk > 0 else None,
                "fraction": 1.0,
                "filled": False,
            }
        )
        return legs
    if kind == "measured_move":
        wedge_entry = next(
            (b for b in ctx["spec"]["entry"] if b.get("block") == "wedge_breakout"),
            None,
        )
        if wedge_entry is None:
            return []
        price = wedge_block.wedge_target_price(wedge_entry, ctx, side, sig_bar)
        above = price > float(entry_ref) if side == "long" else price < float(entry_ref)
        if np.isfinite(price) and above:
            legs.append(
                {
                    "price": float(price),
                    "r_multiple": float(abs(price - entry_ref) / risk) if risk > 0 else None,
                    "fraction": 1.0,
                    "filled": False,
                }
            )
        return legs
    if kind == "absolute_price_target":
        price = price_level_block.absolute_level_target_price(target, ctx, side)
        above = price > float(entry_ref) if side == "long" else price < float(entry_ref)
        if np.isfinite(price) and above:
            legs.append(
                {
                    "price": float(price),
                    "r_multiple": float(abs(price - entry_ref) / risk) if risk > 0 else None,
                    "fraction": 1.0,
                    "filled": False,
                }
            )
        return legs
    if kind == "order_block_r_target":
        block_low, block_high = order_block_plan_block.order_block_levels_at_signal(
            ctx, side, sig_bar
        )
        price = order_block_plan_block.order_block_r_target_price(
            target, side, float(entry_ref), block_low, block_high
        )
        above = price > float(entry_ref) if side == "long" else price < float(entry_ref)
        if np.isfinite(price) and above:
            legs.append(
                {
                    "price": float(price),
                    "r_multiple": float(target["r_multiple"]),
                    "fraction": 1.0,
                    "filled": False,
                }
            )
        return legs
    if kind == "range_midpoint":
        lookback = int(target.get("lookback", dflt.RANGE_MIDPOINT_LOOKBACK))
        start = max(0, sig_bar - lookback)
        end = sig_bar
        if risk > 0 and end > start:
            hh = float(np.max(ctx["high"][start:end]))
            ll = float(np.min(ctx["low"][start:end]))
            price = (hh + ll) / 2.0
            above = price > float(entry_ref) if side == "long" else price < float(entry_ref)
            if np.isfinite(price) and above:
                legs.append(
                    {
                        "price": float(price),
                        "r_multiple": float(abs(price - entry_ref) / risk),
                        "fraction": 1.0,
                        "filled": False,
                    }
                )
        return legs
    if kind != "r_ladder":
        raise ValueError(f"unknown target block: {kind}")
    for leg in target["legs"]:
        legs.append(
            {
                "price": float(entry_ref + sign * float(leg["r_multiple"]) * risk),
                "r_multiple": float(leg["r_multiple"]),
                "fraction": float(leg["fraction"]),
                "filled": False,
            }
        )
    return legs


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

def _profit_factor(pnls: list[float]) -> float | None:
    if not pnls:
        return None
    gross_profit = float(sum(p for p in pnls if p > 0))
    gross_loss = float(-sum(p for p in pnls if p < 0))
    if gross_loss > 0:
        return gross_profit / gross_loss
    if gross_profit > 0:
        return None  # infinite, no losing trades
    return 0.0


def _mean(values: list[float]) -> float | None:
    return float(np.mean(values)) if values else None


def _window_metrics(
    equity_curve: np.ndarray,
    initial_equity: float,
    trades: list[dict[str, Any]],
    exposure_bars: int,
    close_exposure_bars: int,
    years: float,
    counts: dict[str, int],
    window_start: str | None,
    window_end: str | None,
    bars: int,
) -> dict[str, Any]:
    curve = np.concatenate(([initial_equity], equity_curve if len(equity_curve) else np.array([initial_equity])))
    peaks = np.maximum.accumulate(curve)
    with np.errstate(divide="ignore", invalid="ignore"):
        dd = np.where(peaks > 0, (peaks - curve) / peaks, 0.0)
    max_dd = float(np.max(dd)) if len(dd) else 0.0
    final_equity = float(curve[-1])
    total_return = final_equity / initial_equity - 1.0 if initial_equity > 0 else None
    annualized = None
    if final_equity > 0 and years > 0 and initial_equity > 0:
        annualized = float((final_equity / initial_equity) ** (1.0 / years) - 1.0)
    pnls = [float(t["pnl"]) for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    breakeven = [p for p in pnls if p == 0]
    win_trades = [t for t in trades if t["pnl"] > 0]
    loss_trades = [t for t in trades if t["pnl"] < 0]
    r_values = [float(t["r_multiple"]) for t in trades if t["r_multiple"] is not None]
    win_r = [float(t["r_multiple"]) for t in win_trades if t["r_multiple"] is not None]
    loss_r = [float(t["r_multiple"]) for t in loss_trades if t["r_multiple"] is not None]
    avg_hold_bars = _mean([float(t["bars_held"]) for t in trades])
    avg_hold_hours = _mean([float(t["hold_hours"]) for t in trades])
    out = {
        "trades": len(trades),
        "trades_total": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "breakeven": len(breakeven),
        "win_rate": (len(wins) / len(trades)) if trades else None,
        "profit_factor": _profit_factor(pnls),
        "expectancy_R": _mean(r_values),
        "median_R": _mean([float(np.median(r_values))]) if r_values else None,
        "avg_win_R": _mean(win_r),
        "avg_loss_R": _mean(loss_r),
        "median_win_R": _mean([float(np.median(win_r))]) if win_r else None,
        "median_loss_R": _mean([float(np.median(loss_r))]) if loss_r else None,
        "expectancy_account_pct": _mean([float(t["pnl_pct"]) for t in trades]),
        "total_return": total_return,
        "annualized_return": annualized,
        "max_drawdown": max_dd,
        "avg_hold_bars": avg_hold_bars,
        "avg_hold_hours": avg_hold_hours,
        "avg_hold_days": (avg_hold_hours / 24.0) if avg_hold_hours is not None else None,
        "exposure": min(1.0, exposure_bars / bars) if bars else None,
        "close_exposure": min(1.0, close_exposure_bars / bars) if bars else None,
        "final_equity": final_equity,
        "initial_equity": initial_equity,
        "years": float(years),
        "avg_win_account_pct": _mean([float(t["pnl_pct"]) for t in win_trades]),
        "avg_loss_account_pct": _mean([float(t["pnl_pct"]) for t in loss_trades]),
        "bars": int(bars),
        "window_start": window_start,
        "window_end": window_end,
    }
    out.update({k: int(v) for k, v in counts.items()})
    return out


def _pair_leg_return(leg: int, long_close: np.ndarray, short_close: np.ndarray, entry_bar: int, exit_bar: int) -> float:
    """Equal-dollar return of pair leg 0 (long/short) or leg 1 (flipped)."""
    if entry_bar < 0 or exit_bar < 0 or entry_bar >= len(long_close) or exit_bar >= len(long_close):
        return 0.0
    lr = float(long_close[exit_bar] / long_close[entry_bar] - 1.0)
    sr = float(short_close[exit_bar] / short_close[entry_bar] - 1.0)
    return 0.5 * lr - 0.5 * sr if int(leg) == 0 else -0.5 * lr + 0.5 * sr


def _pair_costs(notional: float, long_price: float, short_price: float, fee_rate: float, slip: float) -> tuple[float, float]:
    """Return (open_cost, close_cost) for two equal-dollar legs.

    One turnover (open or close) trades 0.5 * equity in each asset, so fees are
    fee_rate * equity and adverse slippage is 0.5 * equity * slip * (1/P_long + 1/P_short).
    """
    if notional <= 0 or long_price <= 0 or short_price <= 0:
        return 0.0, 0.0
    fee = fee_rate * notional
    slip_cost = slip * 0.5 * notional * (1.0 / long_price + 1.0 / short_price)
    cost = float(fee + slip_cost)
    return cost, cost


def _simulate_pair_context(
    ctx: dict[str, Any],
    start_idx: int,
    end_idx: int,
    initial_equity: float | None = None,
    ) -> dict[str, Any]:
    """Simulate the scheduled two-position long/short ETF pair flip."""
    spec = ctx["spec"]
    idx = ctx["index"]
    n = ctx["n"]
    pair = ctx["pair"]
    lc = pair["long_close"]
    sc = pair["short_close"]
    state_after = pair["events"]["state_after"]
    bar_delta = ctx["bar_delta"]
    bar_hours = ctx["bar_hours"]
    fee_rate = ctx["fee_rate"]
    slip = ctx["slip"]
    equity0 = float(initial_equity if initial_equity is not None else ctx["initial_equity"])
    long_asset = str(pair.get("long_asset", "TLT"))
    short_asset = str(pair.get("short_asset", "SPY"))
    nb = end_idx - start_idx
    years = max(0.0, ((idx[end_idx - 1] + bar_delta) - idx[start_idx]).total_seconds() / (365.25 * 86400.0))
    equity_curve = np.empty(nb, dtype=np.float64)
    trades: list[dict[str, Any]] = []
    counts = {
        "signals_total": 0,
        "signals_long": 0,
        "signals_short": 0,
        "skipped_position_open": 0,
        "skipped_invalid_stop": 0,
        "skipped_stop_too_wide": 0,
        "skipped_no_equity": 0,
        "skipped_no_next_bar": 0,
        "skipped_invalid_target": 0,
        "skipped_close_only": 0,
    }
    if nb <= 0 or len(lc) != n or len(sc) != n:
        metrics = _window_metrics(
            np.array([], dtype=float), equity0, trades, 0, 0, 0.0, counts,
            idx[start_idx].isoformat() if start_idx < n else None, None, 0,
        )
        return {"metrics": metrics, "trades": trades}

    def make_trade(leg: int, entry_bar: int, exit_bar: int, equity_before: float, capital: float, entry_cost: float, close_cost: float) -> dict[str, Any]:
        gross = capital * (1.0 + _pair_leg_return(leg, lc, sc, entry_bar, exit_bar))
        after_close = gross - close_cost
        pnl = after_close - equity_before
        bars_held = max(1, int(exit_bar - entry_bar))
        side_label = f"long {long_asset}/short {short_asset}" if leg == 0 else f"long {short_asset}/short {long_asset}"
        scheduled_exit = bool(pair.get("flat_between_legs", False))
        exit_reason = (
            "end_of_data"
            if exit_bar >= end_idx - 1
            else ("pair_flat_exit" if scheduled_exit else "pair_flip")
        )
        record = {
            "side": side_label,
            "pair_leg": "A" if leg == 0 else "B",
            "signal_ts": idx[entry_bar].isoformat(),
            "signal_bar": int(entry_bar),
            "entry_ts": idx[entry_bar].isoformat(),
            "entry_bar": int(entry_bar),
            "entry_ref": float(lc[entry_bar]),
            "entry": float(lc[entry_bar]),
            "stop": None,
            "stop_initial": None,
            "targets": [],
            "exit_ts": idx[exit_bar].isoformat(),
            "exit_bar": int(exit_bar),
            "exit_raw": float(lc[exit_bar]),
            "exit": float(lc[exit_bar]),
            "exit_reason": exit_reason,
            "exits": [
                {
                    "timestamp": idx[exit_bar].isoformat(),
                    "bar": int(exit_bar),
                    "raw": float(lc[exit_bar]),
                    "fill": float(lc[exit_bar]),
                    "size": float(capital),
                    "fraction": 1.0,
                    "fee": float(close_cost),
                    "reason": exit_reason,
                }
            ],
            "bars_held": int(bars_held),
            "hold_hours": float(bars_held * bar_hours),
            "size": float(capital),
            "notional_entry": float(capital),
            "risk_dollars": None,
            "stop_distance_frac": None,
            "fees": float(entry_cost + close_cost),
            "pnl": float(pnl),
            "pnl_pct": float(100.0 * pnl / equity_before) if equity_before > 0 else None,
            "r_multiple": None,
            "won": bool(pnl > 0.0),
            "equity_before": float(equity_before),
            "equity_after": float(after_close),
            "entry_cost": float(entry_cost),
            "close_cost": float(close_cost),
        }
        return record

    # State at the close of each bar. Continuous mode always holds leg A or B.
    # Flat mode holds leg A only from the scheduled opening close through the
    # first-trading-day exit close, then stays in cash (state -1) until the next
    # scheduled opening close.
    flat_mode = bool(pair.get("flat_between_legs", False))

    def open_position(leg: int, bar: int, equity_before: float) -> dict[str, Any]:
        open_cost, _ = _pair_costs(equity_before, lc[bar], sc[bar], fee_rate, slip)
        return {
            "leg": int(leg),
            "entry_bar": int(bar),
            "equity_before": float(equity_before),
            "capital": float(equity_before - open_cost),
            "entry_cost": float(open_cost),
        }

    def close_position(pos: dict[str, Any], bar: int) -> dict[str, Any]:
        pos_leg = int(pos["leg"])
        _, close_cost = _pair_costs(
            float(pos["capital"]) * (1.0 + _pair_leg_return(pos_leg, lc, sc, int(pos["entry_bar"]), bar)),
            lc[bar], sc[bar], fee_rate, slip,
        )
        record = make_trade(
            pos_leg,
            int(pos["entry_bar"]),
            bar,
            float(pos["equity_before"]),
            float(pos["capital"]),
            float(pos["entry_cost"]),
            close_cost,
        )
        trades.append(record)
        return record

    leg = int(state_after[start_idx])
    equity = equity0
    position: dict[str, Any] | None = (open_position(leg, start_idx, equity) if leg >= 0 else None)
    equity_curve[0] = float(position["capital"]) if position is not None else float(equity)
    exposure_bars = 1 if position is not None else 0
    for j in range(start_idx + 1, end_idx):
        active_bar = position is not None
        target_leg = int(state_after[j])
        is_end = j == end_idx - 1
        if position is not None:
            pos_leg = int(position["leg"])
            if target_leg != pos_leg or is_end:
                record = close_position(position, j)
                equity = float(record["equity_after"])
                position = None
                if target_leg >= 0 and not is_end:
                    position = open_position(target_leg, j, equity)
                    active_bar = True
                    equity_curve[j - start_idx] = float(position["capital"])
                else:
                    equity_curve[j - start_idx] = float(equity)
            else:
                equity_curve[j - start_idx] = float(position["capital"]) * (
                    1.0 + _pair_leg_return(pos_leg, lc, sc, int(position["entry_bar"]), j)
                )
        else:
            if target_leg >= 0 and not is_end:
                position = open_position(target_leg, j, equity)
                active_bar = True
                equity_curve[j - start_idx] = float(position["capital"])
            else:
                equity_curve[j - start_idx] = float(equity)
        if active_bar:
            exposure_bars += 1
    counts["signals_total"] = len(trades)
    counts["signals_long"] = sum(1 for t in trades if t.get("pair_leg") == "A")
    counts["signals_short"] = sum(1 for t in trades if t.get("pair_leg") == "B")
    close_exposure = exposure_bars
    metrics = _window_metrics(
        equity_curve,
        equity0,
        trades,
        exposure_bars,
        close_exposure,
        years,
        counts,
        idx[start_idx].isoformat(),
        (idx[end_idx - 1] + bar_delta).isoformat(),
        nb,
    )
    return {"metrics": metrics, "trades": trades}


def _sequential_leg_summary(trades: list[dict[str, Any]]) -> dict[str, Any]:
    """Per-leg trade count, win rate, profit factor and compounded return."""
    out: dict[str, Any] = {}
    for leg_label in ("leg1", "leg2"):
        leg_trades = [t for t in trades if t.get("leg") == leg_label]
        pnls = [float(t["pnl"]) for t in leg_trades]
        compounded = 1.0
        for t in leg_trades:
            eq = float(t.get("equity_before") or 0.0)
            if eq > 0:
                compounded *= 1.0 + float(t["pnl"]) / eq
        wins = sum(1 for p in pnls if p > 0)
        pcts = [float(t["pnl_pct"]) for t in leg_trades if t.get("pnl_pct") is not None]
        out[leg_label] = {
            "trades": int(len(leg_trades)),
            "wins": int(wins),
            "win_rate": (wins / len(leg_trades)) if leg_trades else None,
            "profit_factor": _profit_factor(pnls),
            "compounded_return": float(compounded - 1.0),
            "total_pnl": float(sum(pnls)),
            "avg_trade_pct": float(np.mean(pcts)) if pcts else None,
        }
    return out


def _simulate_sequential_context(
    ctx: dict[str, Any],
    start_idx: int,
    end_idx: int,
    initial_equity: float | None = None,
) -> dict[str, Any]:
    """Simulate the stated two-leg sequential position (leg one then leg two).

    Each leg is a separate all-in 1x notional position on the single spec
    asset. Entries and event exits fill at the close; a next-day time exit
    fills at the close of the stated number of bars later. The second leg can
    enter at the same close where the first leg exits (immediate flip).
    """
    spec = ctx["spec"]
    seq = ctx["sequential"]
    leg_defs = seq["legs"]
    idx = ctx["index"]
    c = ctx["close"]
    n = ctx["n"]
    fee_rate = ctx["fee_rate"]
    slip = ctx["slip"]
    bar_delta = ctx["bar_delta"]
    bar_hours = ctx["bar_hours"]
    equity0 = float(initial_equity if initial_equity is not None else ctx["initial_equity"])
    nb = end_idx - start_idx
    years = max(0.0, ((idx[end_idx - 1] + bar_delta) - idx[start_idx]).total_seconds() / (365.25 * 86400.0))
    equity_curve = np.full(nb, equity0, dtype=np.float64)
    trades: list[dict[str, Any]] = []
    counts = {
        "signals_total": 0,
        "signals_long": 0,
        "signals_short": 0,
        "skipped_position_open": 0,
        "skipped_invalid_stop": 0,
        "skipped_stop_too_wide": 0,
        "skipped_no_equity": 0,
        "skipped_no_next_bar": 0,
        "skipped_invalid_target": 0,
        "skipped_close_only": 0,
    }
    if nb <= 0:
        metrics = _window_metrics(
            equity_curve, equity0, trades, 0, 0, 0.0, counts,
            idx[start_idx].isoformat() if start_idx < n else None, None, 0,
        )
        return {"metrics": metrics, "trades": trades}

    equity = equity0
    position: dict[str, Any] | None = None
    leg_idx = 0
    exposure_bars = 0

    def open_position(li: int, bar: int) -> bool:
        nonlocal position
        if equity <= 0:
            counts["skipped_no_equity"] += 1
            return False
        leg = leg_defs[li]
        side = str(leg["side"])
        sign = 1.0 if side == "long" else -1.0
        raw = float(c[bar])
        fill = raw + sign * slip
        if not np.isfinite(raw) or not np.isfinite(fill) or fill <= 0:
            counts["skipped_invalid_stop"] += 1
            return False
        size = float(equity / fill)
        entry_fee = float(fee_rate * size * fill)
        position = {
            "leg_index": int(li),
            "leg": f"leg{li + 1}",
            "side": side,
            "sign": sign,
            "entry_bar": int(bar),
            "entry_raw": raw,
            "entry_fill": float(fill),
            "size": size,
            "equity_before": float(equity),
            "entry_fee": entry_fee,
        }
        counts["signals_total"] += 1
        counts[f"signals_{side}"] += 1
        return True

    def close_position(bar: int, reason: str) -> int:
        nonlocal equity, position
        assert position is not None
        pos = position
        sign = pos["sign"]
        raw = float(c[bar])
        fill = raw - sign * slip
        exit_fee = float(fee_rate * pos["size"] * fill)
        pnl = float(sign * pos["size"] * (fill - pos["entry_fill"]) - pos["entry_fee"] - exit_fee)
        equity = float(pos["equity_before"] + pnl)
        bars_held = max(1, int(bar - pos["entry_bar"]))
        record = {
            "leg": pos["leg"],
            "leg_index": int(pos["leg_index"]),
            "side": pos["side"],
            "signal_ts": idx[pos["entry_bar"]].isoformat(),
            "signal_bar": int(pos["entry_bar"]),
            "entry_ts": idx[pos["entry_bar"]].isoformat(),
            "entry_bar": int(pos["entry_bar"]),
            "entry_raw": float(pos["entry_raw"]),
            "entry": float(pos["entry_fill"]),
            "exit_ts": idx[bar].isoformat(),
            "exit_bar": int(bar),
            "exit_raw": raw,
            "exit": float(fill),
            "exit_reason": reason,
            "bars_held": int(bars_held),
            "hold_hours": float(bars_held * bar_hours),
            "size": float(pos["size"]),
            "notional_entry": float(pos["size"] * pos["entry_fill"]),
            "fees": float(pos["entry_fee"] + exit_fee),
            "pnl": pnl,
            "pnl_pct": float(100.0 * pnl / pos["equity_before"]) if pos["equity_before"] > 0 else None,
            "r_multiple": None,
            "won": bool(pnl > 0.0),
            "equity_before": float(pos["equity_before"]),
            "equity_after": float(equity),
        }
        trades.append(record)
        position = None
        return int(pos["leg_index"])

    for i in range(start_idx, end_idx):
        active = False
        just_closed: int | None = None
        if position is not None:
            active = True
            pos = position
            leg = leg_defs[pos["leg_index"]]
            bars_held = i - pos["entry_bar"]
            should_exit = False
            reason = "event_exit"
            if leg["exit_bars"] is not None:
                if bars_held >= int(leg["exit_bars"]):
                    should_exit = True
                    reason = "time_exit"
            elif i > pos["entry_bar"] and leg["exit_mask"] is not None and bool(leg["exit_mask"][i]):
                should_exit = True
            if should_exit:
                closed_leg = close_position(i, reason)
                just_closed = closed_leg
                leg_idx = 1 if closed_leg == 0 else 0
        if position is None and i < end_idx - 1:
            leg = leg_defs[leg_idx]
            entry_ok = False
            if leg["entry_kind"] == "after_previous_exit":
                entry_ok = just_closed == leg_idx - 1
            elif leg["entry_mask"] is not None:
                entry_ok = bool(leg["entry_mask"][i])
            if entry_ok and open_position(leg_idx, i):
                active = True
        if position is not None:
            active = True
            pos = position
            unreal = pos["sign"] * pos["size"] * (float(c[i]) - pos["entry_fill"]) - pos["entry_fee"]
            equity_curve[i - start_idx] = float(pos["equity_before"] + unreal)
        else:
            equity_curve[i - start_idx] = equity
        if active:
            exposure_bars += 1

    if position is not None:
        close_position(end_idx - 1, "end_of_data")
        equity_curve[-1] = equity
    counts["signals_total"] = len(trades)
    counts["signals_long"] = sum(1 for t in trades if t["side"] == "long")
    counts["signals_short"] = sum(1 for t in trades if t["side"] == "short")
    metrics = _window_metrics(
        equity_curve,
        equity0,
        trades,
        exposure_bars,
        exposure_bars,
        years,
        counts,
        idx[start_idx].isoformat(),
        (idx[end_idx - 1] + bar_delta).isoformat(),
        nb,
    )
    return {"metrics": metrics, "trades": trades}


def simulate_context(
    ctx: dict[str, Any],
    start_idx: int | None = None,
    end_idx: int | None = None,
    initial_equity: float | None = None,
) -> dict[str, Any]:
    """Simulate one window from a prepared context. Returns metrics and trades."""
    spec = ctx["spec"]
    df = ctx["df"]
    idx = ctx["index"]
    o, h, l, c = ctx["open"], ctx["high"], ctx["low"], ctx["close"]
    n = ctx["n"]
    if start_idx is None or end_idx is None:
        start_idx, end_idx = window_indices(df, spec)
    start_idx = int(start_idx)
    end_idx = int(end_idx)
    if not (0 <= start_idx < end_idx <= n):
        raise ValueError("invalid simulation window indices")
    if "pair" in ctx:
        return _simulate_pair_context(ctx, start_idx, end_idx, initial_equity)
    if ctx.get("sequential") is not None:
        return _simulate_sequential_context(ctx, start_idx, end_idx, initial_equity)
    timing = ctx["entry_timing"]
    slip = ctx["slip"]
    fee_rate = ctx["fee_rate"]
    borrow_rate = float(ctx.get("short_borrow_rate_annual", 0.0))
    bar_delta = ctx["bar_delta"]
    bar_hours = ctx["bar_hours"]
    equity0 = float(initial_equity if initial_equity is not None else ctx["initial_equity"])
    equity = equity0
    nb = end_idx - start_idx
    years = max(0.0, ((idx[end_idx - 1] + bar_delta) - idx[start_idx]).total_seconds() / (365.25 * 86400.0))
    equity_curve = np.full(nb, equity0, dtype=np.float64)
    trades: list[dict[str, Any]] = []
    counts = {
        "signals_total": 0,
        "signals_long": 0,
        "signals_short": 0,
        "skipped_position_open": 0,
        "skipped_invalid_stop": 0,
        "skipped_stop_too_wide": 0,
        "skipped_no_equity": 0,
        "skipped_no_next_bar": 0,
        "skipped_invalid_target": 0,
        "skipped_close_only": 0,
        "skipped_rearm": 0,
    }
    exposure_bars = 0
    close_exposure_bars = 0
    pending: dict[str, Any] | None = None
    position: dict[str, Any] | None = None
    rearm_inside = ctx.get("rearm_inside")
    rearm_new_session = ctx.get("rearm_new_session")
    rearm_enabled = rearm_inside is not None
    armed = True

    def held_bars(entry_bar: int, exit_bar: int) -> int:
        return max(1, int(exit_bar) - int(entry_bar) + (1 if timing == "next_open" else 0))

    def build_position(
        side: str, sig_bar: int, entry_bar: int, entry_raw: float, equity_before: float
    ) -> tuple[dict[str, Any] | None, str | None]:
        sign = 1.0 if side == "long" else -1.0
        close_only = ctx.get("close_only")
        if (
            ctx.get("ohlc_blocks")
            and ctx.get("close_only_rule")
            and close_only is not None
            and 0 <= entry_bar < len(close_only)
            and bool(close_only[entry_bar])
        ):
            return None, "skipped_close_only"
        stop_kind = spec["stop"]["block"]
        entry_fill = float(entry_raw) + sign * slip
        if not np.isfinite(entry_fill) or entry_fill <= 0 or not np.isfinite(entry_raw):
            return None, "skipped_invalid_stop"
        stop_ref: float | None
        if stop_kind == "none":
            stop_ref = None
            if equity_before <= 0:
                return None, "skipped_no_equity"
            size_cap = ctx["max_leverage"] * equity_before / entry_fill
            size = float(size_cap)
            if not np.isfinite(size) or size <= 0:
                return None, "skipped_no_equity"
            risk_dollars = 0.0
            stop_distance_frac = None
        else:
            stop_ref = _stop_price(ctx, side, sig_bar, float(entry_raw))
            if not np.isfinite(stop_ref) or stop_ref <= 0:
                return None, "skipped_invalid_stop"
            # Stop validity is checked on the raw entry price (before slippage), matching
            # the existing MACD rule card; slippage only shifts the fill against the trade.
            if (sign > 0 and float(entry_raw) <= stop_ref) or (sign < 0 and float(entry_raw) >= stop_ref):
                return None, "skipped_invalid_stop"
            stop_adr = ctx.get("stop_adr")
            if stop_adr is not None:
                adr_val = float(stop_adr[sig_bar]) if 0 <= sig_bar < len(stop_adr) else float("nan")
                adr_mult = float(ctx["spec"]["stop"].get("max_adr_multiple", 1.0))
                if not np.isfinite(adr_val) or abs(float(entry_raw) - stop_ref) > adr_mult * adr_val:
                    return None, "skipped_stop_too_wide"
            if equity_before <= 0:
                return None, "skipped_no_equity"
            risk_amount = ctx["risk_pct"] * equity_before
            stop_dist_fill = abs(entry_fill - stop_ref)
            if stop_dist_fill <= 0 or not np.isfinite(stop_dist_fill):
                return None, "skipped_invalid_stop"
            size_risk = risk_amount / stop_dist_fill
            size_cap = ctx["max_leverage"] * equity_before / entry_fill
            size = float(min(size_risk, size_cap))
            if not np.isfinite(size) or size <= 0:
                return None, "skipped_no_equity"
            risk_dollars = float(stop_dist_fill * size)
            stop_distance_frac = float(stop_dist_fill / entry_fill)
        targets = _target_ladder(ctx, side, float(entry_raw), stop_ref, int(sig_bar))
        if spec["target"].get("block") in ("swing_level", "order_block_r_target"):
            if not targets:
                return None, "skipped_invalid_target"
            tgt_price = float(targets[0]["price"])
            if (sign > 0 and tgt_price <= float(entry_raw)) or (sign < 0 and tgt_price >= float(entry_raw)):
                return None, "skipped_invalid_target"
        trail_trigger: float | None = None
        if stop_kind == "swing_trail":
            swing_src = ctx.get("swing_last_high") if side == "long" else ctx.get("swing_last_low")
            if swing_src is not None and 0 <= sig_bar < len(swing_src):
                val = float(swing_src[sig_bar])
                if np.isfinite(val):
                    trail_trigger = val
        target_spec = spec["target"]
        entry_fee = fee_rate * size * entry_fill
        return {
            "side": side,
            "sign": sign,
            "sig_bar": int(sig_bar),
            "entry_bar": int(entry_bar),
            "entry_ts": idx[entry_bar].isoformat(),
            "entry_ref": float(entry_raw),
            "entry_fill": float(entry_fill),
            "stop_ref": None if stop_ref is None else float(stop_ref),
            "stop_active": None if stop_ref is None else float(stop_ref),
            "stop_moved": False,
            "trail_trigger": trail_trigger,
            "trail_extreme": None,
            "trail_armed": False,
            "q_partial_done": False,
            "equity_before": float(equity_before),
            "orig_size": float(size),
            "remaining_size": float(size),
            "entry_fee": float(entry_fee),
            "fees": float(entry_fee),
            "borrow_cost": 0.0,
            "realized_cash": float(-entry_fee),
            "exit_value": 0.0,
            "exit_raw_value": 0.0,
            "exits": [],
            "last_exit_reason": "",
            "last_exit_bar": None,
            "targets": targets,
            "breakeven_after_first": bool(target_spec.get("breakeven_after_first", False)),
            "risk_dollars": risk_dollars,
            "stop_distance_frac": stop_distance_frac,
        }, None

    def exit_leg(pos: dict[str, Any], bar: int, exit_size: float, raw_fill: float, reason: str) -> None:
        sign = pos["sign"]
        exit_fill = float(raw_fill) - sign * slip
        exit_fee = fee_rate * exit_size * exit_fill
        cash = sign * exit_size * (exit_fill - pos["entry_fill"]) - exit_fee
        borrow_cost = 0.0
        if sign < 0 and borrow_rate > 0.0 and pos["orig_size"] > 0.0:
            fraction = exit_size / pos["orig_size"]
            borrow_cost = (
                borrow_rate
                * pos["orig_size"]
                * pos["entry_fill"]
                * fraction
                * (held_bars(pos["entry_bar"], bar) * bar_hours / (24.0 * 365.25))
            )
            cash -= borrow_cost
            pos["borrow_cost"] += borrow_cost
        pos["realized_cash"] += cash
        pos["fees"] += exit_fee
        pos["remaining_size"] = max(0.0, pos["remaining_size"] - exit_size)
        pos["exit_value"] += exit_size * exit_fill
        pos["exit_raw_value"] += exit_size * float(raw_fill)
        pos["exits"].append(
            {
                "timestamp": idx[bar].isoformat(),
                "bar": int(bar),
                "raw": float(raw_fill),
                "fill": float(exit_fill),
                "size": float(exit_size),
                "fraction": float(exit_size / pos["orig_size"]),
                "fee": float(exit_fee),
                "borrow_cost": float(borrow_cost),
                "reason": reason,
            }
        )
        pos["last_exit_reason"] = reason
        pos["last_exit_bar"] = int(bar)

    def close_position(pos: dict[str, Any], bar: int) -> None:
        nonlocal equity
        exit_bar = int(bar)
        entry_bar = int(pos["entry_bar"])
        bars_held = held_bars(entry_bar, exit_bar)
        pnl = float(pos["realized_cash"])
        equity = float(pos["equity_before"] + pnl)
        sign = pos["sign"]
        weighted_exit = (
            float(pos["exit_value"] / pos["orig_size"]) if pos["orig_size"] > 0 else None
        )
        weighted_exit_raw = (
            float(pos["exit_raw_value"] / pos["orig_size"]) if pos["orig_size"] > 0 else None
        )
        risk_dollars = float(pos["risk_dollars"])
        r_multiple = (pnl / risk_dollars) if risk_dollars > 0 else None
        record = {
            "side": pos["side"],
            "signal_ts": idx[pos["sig_bar"]].isoformat(),
            "signal_bar": int(pos["sig_bar"]),
            "entry_ts": pos["entry_ts"],
            "entry_bar": entry_bar,
            "entry_ref": float(pos["entry_ref"]),
            "entry": float(pos["entry_fill"]),
            "stop": None if pos["stop_ref"] is None else float(pos["stop_ref"]),
            "stop_initial": None if pos["stop_ref"] is None else float(pos["stop_ref"]),
            "targets": [
                {
                    "price": float(t["price"]),
                    "r_multiple": None if t["r_multiple"] is None else float(t["r_multiple"]),
                    "fraction": float(t["fraction"]),
                }
                for t in pos["targets"]
            ],
            "exit_ts": idx[exit_bar].isoformat(),
            "exit_bar": exit_bar,
            "exit_raw": weighted_exit_raw,
            "exit": weighted_exit,
            "exit_reason": pos["last_exit_reason"],
            "exits": pos["exits"],
            "bars_held": int(bars_held),
            "hold_hours": float(bars_held * bar_hours),
            "size": float(pos["orig_size"]),
            "notional_entry": float(pos["orig_size"] * pos["entry_fill"]),
            "risk_dollars": risk_dollars,
            "stop_distance_frac": None if pos["stop_distance_frac"] is None else float(pos["stop_distance_frac"]),
            "fees": float(pos["fees"]),
            "borrow_cost": float(pos["borrow_cost"]),
            "pnl": pnl,
            "pnl_pct": float(100.0 * pnl / pos["equity_before"]) if pos["equity_before"] > 0 else None,
            "r_multiple": float(r_multiple) if r_multiple is not None else None,
            "won": bool(pnl > 0.0),
            "equity_before": float(pos["equity_before"]),
            "equity_after": float(equity),
        }
        trades.append(record)

    for i in range(start_idx, end_idx):
        active_bar = False
        if rearm_enabled and rearm_new_session is not None and bool(rearm_new_session[i]):
            armed = True
        ohlc_bar_ok = not (
            ctx.get("ohlc_blocks")
            and ctx.get("close_only_rule")
            and ctx.get("close_only") is not None
            and bool(ctx["close_only"][i])
        )
        # 0) Open-of-bar entry when the rule enters at this bar's open.
        if timing == "open_of_bar":
            open_sides = [s for s in ctx["sides"] if bool(ctx["entry_signals"][s][i])]
            for s in open_sides:
                counts["signals_total"] += 1
                counts[f"signals_{s}"] += 1
            if open_sides:
                if rearm_enabled and not armed:
                    counts["skipped_rearm"] += len(open_sides)
                elif position is not None or pending is not None:
                    for _ in open_sides:
                        counts["skipped_position_open"] += 1
                else:
                    side = open_sides[0]
                    pos, err = build_position(side, i, i, float(o[i]), equity)
                    if pos is None:
                        counts[err or "skipped_invalid_stop"] += 1
                    else:
                        position = pos
                        active_bar = True
                        armed = False
                    for _ in open_sides[1:]:
                        counts["skipped_position_open"] += 1

        # 1) Next-open entry from a signal on the previous bar.
        if position is None and pending is not None:
            side = pending["side"]
            sig_bar = pending["sig_bar"]
            pending = None
            pos, err = build_position(side, sig_bar, i, float(o[i]), equity)
            if pos is None:
                counts[err or "skipped_invalid_stop"] += 1
            else:
                position = pos
                active_bar = True
                armed = False

        # 2) Manage an open position during this bar: next-open exits from a
        # previous close condition, then stop first (conservative), then target
        # ladder, then close-in-profit / end-of-window.
        if position is not None:
            pos = position
            for event_name, event_mask in ctx.get("exit_next_open_masks") or []:
                if (
                    ohlc_bar_ok
                    and i - pos["entry_bar"] >= dflt.NEXT_OPEN_EXIT_DELAY_BARS
                    and i > 0
                    and bool(event_mask[i - 1])
                ):
                    active_bar = True
                    exit_leg(pos, i, pos["remaining_size"], float(o[i]), event_name)
                    close_position(pos, i)
                    position = None
                    break
            if position is not None:
                time_open_bars = ctx.get("exit_time_next_open_bars")
                if time_open_bars is not None and i - pos["entry_bar"] >= int(time_open_bars):
                    active_bar = True
                    exit_leg(pos, i, pos["remaining_size"], float(o[i]), "time_exit")
                    close_position(pos, i)
                    position = None
        if position is not None:
            pos = position
            stop_block = spec["stop"]["block"]
            target_block = spec["target"]["block"]
            if i > pos["entry_bar"] and ohlc_bar_ok:
                prev_close = float(c[i - 1])
                sign = pos["sign"]
                if stop_block == "order_block_low_stop" and pos.get("stop_ref") is not None:
                    level = float(pos["stop_ref"])
                    if (sign > 0 and prev_close < level) or (sign < 0 and prev_close > level):
                        active_bar = True
                        exit_leg(pos, i, pos["remaining_size"], float(o[i]), "order_block_stop")
                        close_position(pos, i)
                        position = None
                if (
                    position is not None
                    and target_block == "order_block_r_target"
                    and pos["targets"]
                ):
                    level = float(pos["targets"][0]["price"])
                    if (sign > 0 and prev_close >= level) or (sign < 0 and prev_close <= level):
                        active_bar = True
                        exit_leg(pos, i, pos["remaining_size"], float(o[i]), "order_block_target")
                        close_position(pos, i)
                        position = None
        if position is not None:
            pos = position
            for event_name, event_mask in ctx.get("exit_open_masks") or []:
                if ohlc_bar_ok and i > pos["entry_bar"] and bool(event_mask[i]):
                    active_bar = True
                    exit_leg(pos, i, pos["remaining_size"], float(o[i]), event_name)
                    close_position(pos, i)
                    position = None
                    break
        if position is not None:
            active_bar = True
            pos = position
            sign = pos["sign"]
            if ohlc_bar_ok and ctx.get("exit_fpo") and i > pos["entry_bar"] and sign * (float(o[i]) - pos["entry_fill"]) > 0:
                exit_leg(pos, i, pos["remaining_size"], float(o[i]), "fpo_open")
                close_position(pos, i)
                position = None
        if position is not None:
            active_bar = True
            pos = position
            sign = pos["sign"]
            stop_kind = spec["stop"]["block"]
            if stop_kind == "swing_trail":
                if not pos["trail_armed"]:
                    trigger = pos.get("trail_trigger")
                    extreme = pos.get("trail_extreme")
                    reached = bool(
                        trigger is not None
                        and extreme is not None
                        and (extreme >= trigger if sign > 0 else extreme <= trigger)
                    )
                    if reached:
                        pos["trail_armed"] = True
                        pos["stop_moved"] = True
                        if sign > 0:
                            pos["stop_active"] = max(float(pos["stop_active"]), float(pos["entry_fill"]))
                        else:
                            pos["stop_active"] = min(float(pos["stop_active"]), float(pos["entry_fill"]))
                if pos["trail_armed"] and i > 0:
                    swing_src = ctx.get("swing_last_low") if sign > 0 else ctx.get("swing_last_high")
                    if swing_src is not None:
                        lvl = float(swing_src[i - 1])
                        if np.isfinite(lvl):
                            if sign > 0 and lvl > float(pos["stop_active"]):
                                pos["stop_active"] = lvl
                                pos["stop_moved"] = True
                            elif sign < 0 and lvl < float(pos["stop_active"]):
                                pos["stop_active"] = lvl
                                pos["stop_moved"] = True
            stop_level = pos["stop_active"]
            stop_hit = False
            raw_stop = None
            if stop_kind != "order_block_low_stop" and stop_level is not None:
                if sign > 0:
                    stop_hit = bool(ohlc_bar_ok and l[i] <= stop_level)
                    raw_stop = min(float(o[i]), stop_level) if o[i] <= stop_level else stop_level
                else:
                    stop_hit = bool(ohlc_bar_ok and h[i] >= stop_level)
                    raw_stop = max(float(o[i]), stop_level) if o[i] >= stop_level else stop_level
            if stop_hit:
                if pos["stop_moved"] and abs(float(stop_level) - pos["entry_fill"]) <= 1e-12:
                    reason = "breakeven_stop"
                elif (
                    stop_kind in ("swing_trail", "atr_trail")
                    and pos["stop_moved"]
                    and (
                        (sign > 0 and float(stop_level) > pos["entry_fill"])
                        or (sign < 0 and float(stop_level) < pos["entry_fill"])
                    )
                ):
                    reason = "atr_trail_stop" if stop_kind == "atr_trail" else "swing_trail_stop"
                else:
                    reason = "stop_loss"
                exit_leg(pos, i, pos["remaining_size"], float(raw_stop), reason)
                close_position(pos, i)
                position = None
            else:
                for leg_idx, leg in enumerate(pos["targets"]):
                    if pos["remaining_size"] <= 1e-12:
                        break
                    if leg["filled"]:
                        continue
                    hit = bool(
                        spec["target"]["block"] != "order_block_r_target"
                        and ohlc_bar_ok
                        and (h[i] >= leg["price"] if sign > 0 else l[i] <= leg["price"])
                    )
                    if not hit:
                        break
                    exit_size = min(pos["orig_size"] * leg["fraction"], pos["remaining_size"])
                    if exit_size <= 0:
                        continue
                    raw_fill = float(leg["price"])
                    if sign > 0 and o[i] > raw_fill:
                        raw_fill = float(o[i])
                    if sign < 0 and o[i] < raw_fill:
                        raw_fill = float(o[i])
                    exit_leg(pos, i, exit_size, raw_fill, f"target_{leg_idx + 1}")
                    leg["filled"] = True
                    if leg_idx == 0 and pos["breakeven_after_first"] and pos["remaining_size"] > 1e-12:
                        pos["stop_moved"] = True
                        if sign > 0:
                            pos["stop_active"] = max(pos["stop_active"], pos["entry_fill"])
                        else:
                            pos["stop_active"] = min(pos["stop_active"], pos["entry_fill"])
                if pos["remaining_size"] <= 1e-12:
                    close_position(pos, i)
                    position = None
                else:
                    q_manage = ctx.get("q_manage")
                    if q_manage is not None and position is not None:
                        age_bars = i - pos["entry_bar"] + 1
                        partial_after_bars = int(q_manage.get("partial_after_bars", 5))
                        if not pos["q_partial_done"] and age_bars >= partial_after_bars:
                            partial_fraction = float(q_manage.get("partial_fraction", 0.5))
                            exit_size = min(pos["orig_size"] * partial_fraction, pos["remaining_size"])
                            if exit_size > 0:
                                exit_leg(pos, i, exit_size, float(c[i]), "partial_after_days")
                                if q_manage.get("breakeven", True) and pos["remaining_size"] > 1e-12:
                                    pos["stop_moved"] = True
                                    if pos["sign"] > 0:
                                        pos["stop_active"] = max(pos["stop_active"], pos["entry_fill"])
                                    else:
                                        pos["stop_active"] = min(pos["stop_active"], pos["entry_fill"])
                                pos["q_partial_done"] = True
                            if pos["remaining_size"] <= 1e-12:
                                close_position(pos, i)
                                position = None
                        if position is not None and pos["q_partial_done"]:
                            ma_vals = ctx.get("q_ma")
                            if ma_vals is not None:
                                ma_val = float(ma_vals[i])
                                if np.isfinite(ma_val) and (
                                    (pos["sign"] > 0 and float(c[i]) < ma_val)
                                    or (pos["sign"] < 0 and float(c[i]) > ma_val)
                                ):
                                    exit_leg(pos, i, pos["remaining_size"], float(c[i]), "ma_trail_exit")
                                    close_position(pos, i)
                                    position = None
                    exit_ma = ctx.get("exit_ema_ma")
                    if position is not None and exit_ma is not None and np.isfinite(exit_ma[i]):
                        rel = ctx.get("exit_ema_relation", "auto")
                        if rel == "auto":
                            rel = "below" if pos["side"] == "long" else "above"
                        ema_fire = (c[i] < exit_ma[i]) if rel == "below" else (c[i] > exit_ma[i])
                        if ema_fire:
                            exit_leg(pos, i, pos["remaining_size"], float(c[i]), "ema_exit")
                            close_position(pos, i)
                            position = None
                    if position is not None:
                        for event_name, by_side in ctx.get("exit_side_masks") or []:
                            if bool(by_side[pos["side"]][i]):
                                exit_leg(pos, i, pos["remaining_size"], float(c[i]), event_name)
                                close_position(pos, i)
                                position = None
                                break
                    if position is not None:
                        for event_name, event_mask in ctx.get("exit_event_masks") or []:
                            if (
                                event_name == "same_bar_close_exit"
                                and i - pos["entry_bar"] < dflt.SAME_BAR_EXIT_OFFSET_BARS
                            ):
                                continue
                            if bool(event_mask[i]):
                                exit_leg(pos, i, pos["remaining_size"], float(c[i]), event_name)
                                close_position(pos, i)
                                position = None
                                break
                    time_bars = ctx.get("exit_time_bars")
                    if (
                        position is not None
                        and time_bars is not None
                        and i - pos["entry_bar"] >= int(time_bars)
                    ):
                        exit_leg(pos, i, pos["remaining_size"], float(c[i]), "time_exit")
                        close_position(pos, i)
                        position = None
                    fpo_close = bool(ctx.get("exit_fpo")) and i > pos["entry_bar"]
                    if position is not None and (ctx["exit_close_in_profit"] or fpo_close) and sign * (c[i] - pos["entry_fill"]) > 0:
                        reason = "close_in_profit" if ctx["exit_close_in_profit"] else "fpo_close"
                        exit_leg(pos, i, pos["remaining_size"], float(c[i]), reason)
                        close_position(pos, i)
                        position = None
                    elif position is not None and i == end_idx - 1:
                        exit_leg(pos, i, pos["remaining_size"], float(c[i]), "end_of_data")
                        close_position(pos, i)
                        position = None

        # 3) Signals at this bar's close (if flat after exits) for next open or close entry.
        if timing != "open_of_bar" and position is None:
            sig_sides = [s for s in ctx["sides"] if bool(ctx["entry_signals"][s][i])]
            for s in sig_sides:
                counts["signals_total"] += 1
                counts[f"signals_{s}"] += 1
            if sig_sides:
                if rearm_enabled and not armed:
                    counts["skipped_rearm"] += len(sig_sides)
                elif timing == "next_open":
                    if i + 1 >= end_idx:
                        for _ in sig_sides:
                            counts["skipped_no_next_bar"] += 1
                    else:
                        pending = {"side": sig_sides[0], "sig_bar": i}
                        for _ in sig_sides[1:]:
                            counts["skipped_position_open"] += 1
                else:  # close_of_bar
                    if i >= end_idx - 1:
                        for _ in sig_sides:
                            counts["skipped_no_next_bar"] += 1
                    else:
                        side = sig_sides[0]
                        pos, err = build_position(side, i, i, float(c[i]), equity)
                        if pos is None:
                            counts[err or "skipped_invalid_stop"] += 1
                        else:
                            position = pos
                            active_bar = True
                            armed = False
                        for _ in sig_sides[1:]:
                            counts["skipped_position_open"] += 1
        elif timing != "open_of_bar":
            for s in ctx["sides"]:
                if bool(ctx["entry_signals"][s][i]):
                    counts["signals_total"] += 1
                    counts[f"signals_{s}"] += 1
                    counts["skipped_position_open"] += 1

        # 4) Bar-end accounting.
        if active_bar:
            exposure_bars += 1
        if position is not None:
            close_exposure_bars += 1
            pos = position
            stop_block = spec["stop"]["block"]
            if stop_block in ("swing_trail", "atr_trail"):
                skip_extreme = i == pos["entry_bar"] and timing == "close_of_bar"
                cur_ext = float(h[i]) if pos["sign"] > 0 else float(l[i])
                if not skip_extreme and np.isfinite(cur_ext):
                    prev_ext = pos.get("trail_extreme")
                    if prev_ext is None:
                        pos["trail_extreme"] = cur_ext
                    elif pos["sign"] > 0:
                        pos["trail_extreme"] = max(float(prev_ext), cur_ext)
                    else:
                        pos["trail_extreme"] = min(float(prev_ext), cur_ext)
                if stop_block == "atr_trail" and not skip_extreme:
                    atr_vals = ctx.get("atr")
                    extreme = pos.get("trail_extreme")
                    if (
                        atr_vals is not None
                        and extreme is not None
                        and np.isfinite(atr_vals[i])
                        and pos.get("stop_active") is not None
                    ):
                        mult = float(spec["stop"].get("trail_atr_mult", 3.5))
                        if pos["sign"] > 0:
                            candidate = float(extreme) - mult * float(atr_vals[i])
                            if np.isfinite(candidate) and candidate > float(pos["stop_active"]):
                                pos["stop_active"] = candidate
                                pos["stop_moved"] = True
                        else:
                            candidate = float(extreme) + mult * float(atr_vals[i])
                            if np.isfinite(candidate) and candidate < float(pos["stop_active"]):
                                pos["stop_active"] = candidate
                                pos["stop_moved"] = True
            pending_borrow = 0.0
            if pos["sign"] < 0 and borrow_rate > 0.0 and pos["orig_size"] > 0.0:
                pending_borrow = (
                    borrow_rate
                    * pos["orig_size"]
                    * pos["entry_fill"]
                    * (pos["remaining_size"] / pos["orig_size"])
                    * (held_bars(pos["entry_bar"], i) * bar_hours / (24.0 * 365.25))
                )
            equity_curve[i - start_idx] = (
                pos["equity_before"]
                + pos["realized_cash"]
                + pos["sign"] * pos["remaining_size"] * (float(c[i]) - pos["entry_fill"])
                - pending_borrow
            )
        else:
            equity_curve[i - start_idx] = equity

        if rearm_enabled and position is None and not armed and bool(rearm_inside[i]):
            armed = True

    metrics = _window_metrics(
        equity_curve,
        equity0,
        trades,
        exposure_bars,
        close_exposure_bars,
        years,
        counts,
        idx[start_idx].isoformat(),
        (idx[end_idx - 1] + bar_delta).isoformat(),
        nb,
    )
    return {"metrics": metrics, "trades": trades}


# ---------------------------------------------------------------------------
# Benchmark, walk-forward, yearly and random-entry control
# ---------------------------------------------------------------------------

def buy_and_hold(ctx: dict[str, Any], start_idx: int, end_idx: int) -> dict[str, Any]:
    """Buy-and-hold benchmark with the same costs and window (1x notional)."""
    o, c = ctx["open"], ctx["close"]
    idx = ctx["index"]
    slip = ctx["slip"]
    fee_rate = ctx["fee_rate"]
    bar_delta = ctx["bar_delta"]
    nb = end_idx - start_idx
    years = max(0.0, ((idx[end_idx - 1] + bar_delta) - idx[start_idx]).total_seconds() / (365.25 * 86400.0))
    entry_raw = float(o[start_idx])
    entry_fill = entry_raw + slip
    exit_raw = float(c[end_idx - 1])
    exit_fill = exit_raw - slip
    initial = 1.0
    size = initial / entry_fill
    entry_fee = fee_rate * size * entry_fill
    exit_fee = fee_rate * size * exit_fill
    pnl = size * (exit_fill - entry_fill) - entry_fee - exit_fee
    final = initial + pnl
    curve = np.empty(nb, dtype=np.float64)
    for j in range(start_idx, end_idx):
        curve[j - start_idx] = initial - entry_fee + size * (float(c[j]) - entry_fill)
    curve[-1] = final
    full = np.concatenate(([initial], curve))
    peaks = np.maximum.accumulate(full)
    with np.errstate(divide="ignore", invalid="ignore"):
        dd = np.where(peaks > 0, (peaks - full) / peaks, 0.0)
    max_dd = float(np.max(dd)) if len(dd) else 0.0
    annualized = None
    if final > 0 and years > 0:
        try:
            annualized = float((final / initial) ** (1.0 / years) - 1.0)
        except OverflowError:
            annualized = None
    return {
        "label": "buy_and_hold",
        "entry_ts": idx[start_idx].isoformat(),
        "exit_ts": (idx[end_idx - 1] + bar_delta).isoformat(),
        "entry_ref": entry_raw,
        "entry": entry_fill,
        "exit_ref": exit_raw,
        "exit": exit_fill,
        "size": float(size),
        "fees": float(entry_fee + exit_fee),
        "total_return": float(final / initial - 1.0),
        "annualized_return": annualized,
        "max_drawdown": max_dd,
        "exposure": 1.0,
        "bars": int(nb),
        "years": float(years),
    }


PROFITABILITY_GUARD_RULE = (
    "If the actual total return after costs is zero or negative, the total-return "
    "percentile is capped at 0.0: a losing strategy gets no credit for beating a "
    "random control that lost more. The unguarded value is kept as raw_percentile. "
    "Random draws, trades, exits, sizing and costs are unchanged."
)


def _dist_stats(
    values: list[float],
    actual: float | None,
    *,
    profitability_guard: bool = False,
) -> dict[str, Any]:
    arr = np.asarray([v for v in values if v is not None and np.isfinite(v)], dtype=np.float64)
    raw_percentile = (
        float(np.mean(arr <= actual)) if len(arr) and actual is not None else None
    )
    percentile = raw_percentile
    out: dict[str, Any] = {
        "count": int(len(arr)),
        "mean": float(np.mean(arr)) if len(arr) else None,
        "median": float(np.median(arr)) if len(arr) else None,
        "p05": float(np.percentile(arr, 5)) if len(arr) else None,
        "p95": float(np.percentile(arr, 95)) if len(arr) else None,
        "min": float(np.min(arr)) if len(arr) else None,
        "max": float(np.max(arr)) if len(arr) else None,
        "actual": actual,
        "percentile": percentile,
    }
    if profitability_guard:
        actual_value = None if actual is None else float(actual)
        triggered = bool(
            len(arr)
            and actual_value is not None
            and np.isfinite(actual_value)
            and actual_value <= 0.0
        )
        applied = bool(
            triggered and raw_percentile is not None and raw_percentile > 0.0
        )
        if applied:
            out["percentile"] = 0.0
        out["raw_percentile"] = raw_percentile
        out["profitability_guard"] = {
            "rule": PROFITABILITY_GUARD_RULE,
            "triggered": triggered,
            "applied": applied,
        }
    return out


def random_entry_control(
    ctx: dict[str, Any],
    trades: list[dict[str, Any]],
    start_idx: int,
    end_idx: int,
    actual_metrics: dict[str, Any],
    n_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Random-entry control with the same trade count and hold-time multiset.

    Each run reruns the actual number of trades with the actual sides, hold
    lengths and stop-distance fractions (shuffled together), but entry bars are
    drawn uniformly from the same data window. Each random trade is entered at
    the spec's entry timing (next open or close) and exits at the close after
    the matched hold time. Stops/targets are not applied; this isolates whether
    the entry timing adds value over being in the market for similar durations.
    Trades may overlap and are compounded in random-entry date order.
    """
    spec = ctx["spec"]
    timing = ctx["entry_timing"]
    slip = ctx["slip"]
    fee_rate = ctx["fee_rate"]
    borrow_rate = float(ctx.get("short_borrow_rate_annual", 0.0))
    bar_hours = float(ctx["bar_hours"])
    risk_pct = ctx["risk_pct"]
    max_leverage = ctx["max_leverage"]
    initial_equity = float(actual_metrics.get("initial_equity") or ctx["initial_equity"])
    o, c = ctx["open"], ctx["close"]
    window_bars = end_idx - start_idx

    sides = [t["side"] for t in trades]
    holds = [int(t["bars_held"]) for t in trades]
    stop_fracs = [
        None if t.get("stop_distance_frac") is None else float(t.get("stop_distance_frac", 0.01))
        for t in trades
    ]
    n_trades = len(trades)
    description = (
        "Random entry bars drawn uniformly in the same window, same side mix and "
        "same hold-time multiset as actual trades; fixed exit after matched hold; "
        "no stop/target; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order."
    )
    if borrow_rate > 0.0:
        description += " Short random trades pay the same annual borrow rate on entry notional for the matched hold."
    if n_trades == 0:
        return {
            "runs": int(n_runs),
            "seed": int(seed),
            "trade_count": 0,
            "method": description,
            "note": "no actual trades to match",
            "total_return": _dist_stats([], actual_metrics.get("total_return"), profitability_guard=True),
            "win_rate": _dist_stats([], actual_metrics.get("win_rate")),
            "profit_factor": _dist_stats([], actual_metrics.get("profit_factor")),
            "expectancy_R": _dist_stats([], actual_metrics.get("expectancy_R")),
            "max_drawdown": _dist_stats([], actual_metrics.get("max_drawdown")),
        }

    rng = np.random.default_rng(int(seed))
    total_returns: list[float] = []
    win_rates: list[float] = []
    profit_factors: list[float | None] = []
    expectancies: list[float] = []
    drawdowns: list[float] = []
    positive_runs = 0
    for _ in range(int(n_runs)):
        perm = rng.permutation(n_trades)
        candidates: list[dict[str, Any]] = []
        for j in range(n_trades):
            k = int(perm[j])
            side = sides[k]
            hold = holds[k]
            stop_frac = stop_fracs[k]
            if timing in ("next_open", "open_of_bar"):
                lo = start_idx
                hi = end_idx - hold
                if hi < lo:
                    continue
                r = int(rng.integers(lo, hi + 1))
                entry_bar = r
                exit_bar = r + hold - 1
                entry_raw = float(o[entry_bar])
                exit_raw = float(c[exit_bar])
            else:
                lo = start_idx
                hi = end_idx - 1 - hold
                if hi < lo:
                    continue
                r = int(rng.integers(lo, hi + 1))
                entry_bar = r
                exit_bar = r + hold
                entry_raw = float(c[entry_bar])
                exit_raw = float(c[exit_bar])
            candidates.append(
                {
                    "side": side,
                    "hold": hold,
                    "stop_frac": stop_frac,
                    "entry_bar": entry_bar,
                    "entry_raw": entry_raw,
                    "exit_raw": exit_raw,
                }
            )
        candidates.sort(key=lambda x: (x["entry_bar"], x["side"]))
        equity = initial_equity
        peak = equity
        max_dd = 0.0
        pnls: list[float] = []
        rs: list[float] = []
        for tr in candidates:
            sign = 1.0 if tr["side"] == "long" else -1.0
            entry_fill = float(tr["entry_raw"]) + sign * slip
            exit_fill = float(tr["exit_raw"]) - sign * slip
            stop_frac = tr["stop_frac"]
            stop_dist = None if stop_frac is None else abs(entry_fill) * float(stop_frac)
            if entry_fill <= 0 or equity <= 0 or (stop_dist is not None and stop_dist <= 0):
                pnls.append(0.0)
                rs.append(0.0)
                continue
            if stop_dist is None:
                size = max_leverage * equity / entry_fill
            else:
                size = min(risk_pct * equity / stop_dist, max_leverage * equity / entry_fill)
            if not np.isfinite(size) or size <= 0:
                pnls.append(0.0)
                rs.append(0.0)
                continue
            fees = fee_rate * size * (entry_fill + exit_fill)
            borrow_cost = 0.0
            if sign < 0 and borrow_rate > 0.0:
                borrow_cost = (
                    borrow_rate
                    * size
                    * entry_fill
                    * (float(tr["hold"]) * bar_hours / (24.0 * 365.25))
                )
            pnl = sign * size * (exit_fill - entry_fill) - fees - borrow_cost
            risk_dollars = 0.0 if stop_dist is None else stop_dist * size
            r_mult = pnl / risk_dollars if risk_dollars > 0 else 0.0
            pnls.append(float(pnl))
            rs.append(float(r_mult))
            equity += pnl
            peak = max(peak, equity)
            if peak > 0:
                max_dd = max(max_dd, (peak - equity) / peak)
        total_returns.append(float(equity / initial_equity - 1.0))
        if equity > initial_equity:
            positive_runs += 1
        win_rates.append(float(sum(1 for p in pnls if p > 0) / len(pnls)) if pnls else 0.0)
        pf = _profit_factor(pnls)
        profit_factors.append(pf)
        finite_rs = [r for r in rs if r is not None and np.isfinite(r)]
        expectancies.append(float(np.mean(finite_rs)) if finite_rs else 0.0)
        drawdowns.append(float(max_dd))

    pf_values = [p for p in profit_factors if p is not None]
    actual_pf = actual_metrics.get("profit_factor")
    return {
        "runs": int(n_runs),
        "seed": int(seed),
        "trade_count": int(n_trades),
        "method": description,
        "positive_runs": int(positive_runs),
        "positive_run_rate": float(positive_runs / n_runs) if n_runs else None,
        "profit_factor_infinite_runs": int(sum(1 for p in profit_factors if p is None)),
        "total_return": _dist_stats(total_returns, actual_metrics.get("total_return"), profitability_guard=True),
        "win_rate": _dist_stats(win_rates, actual_metrics.get("win_rate")),
        "profit_factor": _dist_stats(pf_values, actual_pf if actual_pf is not None else None),
        "expectancy_R": _dist_stats(expectancies, actual_metrics.get("expectancy_R")),
        "max_drawdown": _dist_stats(drawdowns, actual_metrics.get("max_drawdown")),
    }

def _matched_exit_single_trade(
    ctx: dict[str, Any],
    side: str,
    entry_bar: int,
    sig_bar: int,
    entry_raw: float,
    end_idx: int,
    equity_before: float = 1.0,
) -> dict[str, Any] | None:
    """Simulate one random entry with the rule's own exit logic.

    This is the single-position path of ``simulate_context`` reduced to one
    entry at ``entry_bar``/``sig_bar``. It is linear in equity_before, so the
    matched-exit control evaluates each unique (side, entry_bar) once with
    equity_before=1.0 and scales the result when compounding runs.
    """
    spec = ctx["spec"]
    o, h, l, c = ctx["open"], ctx["high"], ctx["low"], ctx["close"]
    slip = ctx["slip"]
    fee_rate = ctx["fee_rate"]
    borrow_rate = float(ctx.get("short_borrow_rate_annual", 0.0))
    bar_hours = ctx["bar_hours"]
    timing = ctx["entry_timing"]
    sign = 1.0 if side == "long" else -1.0
    if not np.isfinite(entry_raw) or equity_before <= 0.0:
        return None
    entry_fill = float(entry_raw) + sign * slip
    if not np.isfinite(entry_fill) or entry_fill <= 0.0:
        return None

    stop_kind = spec["stop"]["block"]
    if stop_kind == "none":
        stop_ref = None
        size = float(ctx["max_leverage"] * equity_before / entry_fill)
        risk_dollars = 0.0
    else:
        stop_ref = _stop_price(ctx, side, int(sig_bar), float(entry_raw))
        if not np.isfinite(stop_ref) or stop_ref <= 0.0:
            return None
        if (sign > 0 and float(entry_raw) <= stop_ref) or (
            sign < 0 and float(entry_raw) >= stop_ref
        ):
            return None
        stop_adr = ctx.get("stop_adr")
        if stop_adr is not None:
            adr_val = (
                float(stop_adr[sig_bar])
                if 0 <= sig_bar < len(stop_adr)
                else float("nan")
            )
            adr_mult = float(spec["stop"].get("max_adr_multiple", 1.0))
            if not np.isfinite(adr_val) or abs(float(entry_raw) - stop_ref) > adr_mult * adr_val:
                return None
        risk_amount = ctx["risk_pct"] * equity_before
        stop_dist_fill = abs(entry_fill - stop_ref)
        if not np.isfinite(stop_dist_fill) or stop_dist_fill <= 0.0:
            return None
        size = float(
            min(
                risk_amount / stop_dist_fill,
                ctx["max_leverage"] * equity_before / entry_fill,
            )
        )
        if not np.isfinite(size) or size <= 0.0:
            return None
        risk_dollars = float(stop_dist_fill * size)
    if not np.isfinite(size) or size <= 0.0:
        return None

    targets = _target_ladder(ctx, side, float(entry_raw), stop_ref, int(sig_bar))
    if spec["target"].get("block") in ("swing_level", "order_block_r_target"):
        if not targets:
            return None
        tgt_price = float(targets[0]["price"])
        if (sign > 0 and tgt_price <= float(entry_raw)) or (
            sign < 0 and tgt_price >= float(entry_raw)
        ):
            return None

    trail_trigger = None
    if stop_kind == "swing_trail":
        swing_src = ctx.get("swing_last_high") if side == "long" else ctx.get("swing_last_low")
        if swing_src is not None and 0 <= sig_bar < len(swing_src):
            val = float(swing_src[sig_bar])
            if np.isfinite(val):
                trail_trigger = val

    pos: dict[str, Any] = {
        "side": side,
        "sign": sign,
        "entry_bar": int(entry_bar),
        "entry_fill": float(entry_fill),
        "stop_ref": None if stop_ref is None else float(stop_ref),
        "stop_active": None if stop_ref is None else float(stop_ref),
        "stop_moved": False,
        "trail_trigger": trail_trigger,
        "trail_extreme": None,
        "trail_armed": False,
        "q_partial_done": False,
        "orig_size": float(size),
        "remaining_size": float(size),
        "realized_cash": float(-fee_rate * size * entry_fill),
        "risk_dollars": float(risk_dollars),
        "targets": targets,
        "breakeven_after_first": bool(spec["target"].get("breakeven_after_first", False)),
    }

    def held_bars(eb: int, xb: int) -> int:
        return max(1, int(xb) - int(eb) + (1 if timing == "next_open" else 0))

    def exit_leg(bar: int, exit_size: float, raw_fill: float, reason: str) -> None:
        exit_fill = float(raw_fill) - sign * slip
        exit_fee = fee_rate * exit_size * exit_fill
        cash = sign * exit_size * (exit_fill - pos["entry_fill"]) - exit_fee
        if sign < 0 and borrow_rate > 0.0 and pos["orig_size"] > 0.0:
            fraction = exit_size / pos["orig_size"]
            borrow = (
                borrow_rate
                * pos["orig_size"]
                * pos["entry_fill"]
                * fraction
                * (held_bars(pos["entry_bar"], bar) * bar_hours / (24.0 * 365.25))
            )
            cash -= borrow
        pos["realized_cash"] += cash
        pos["remaining_size"] = max(0.0, pos["remaining_size"] - exit_size)
        pos["last_exit_reason"] = reason
        pos["last_exit_bar"] = int(bar)

    i_start = int(entry_bar) + 1 if timing == "close_of_bar" else int(entry_bar)
    exit_bar: int | None = None
    last_reason = ""
    for i in range(i_start, int(end_idx)):
        ohlc_bar_ok = not (
            ctx.get("ohlc_blocks")
            and ctx.get("close_only_rule")
            and ctx.get("close_only") is not None
            and bool(ctx["close_only"][i])
        )
        # Next-open exits.
        if pos["remaining_size"] > 0.0:
            for event_name, event_mask in ctx.get("exit_next_open_masks") or []:
                if (
                    ohlc_bar_ok
                    and i - pos["entry_bar"] >= dflt.NEXT_OPEN_EXIT_DELAY_BARS
                    and i > 0
                    and bool(event_mask[i - 1])
                ):
                    exit_leg(i, pos["remaining_size"], float(o[i]), event_name)
                    break
            if pos["remaining_size"] > 1e-12:
                tb = ctx.get("exit_time_next_open_bars")
                if tb is not None and i - pos["entry_bar"] >= int(tb):
                    exit_leg(i, pos["remaining_size"], float(o[i]), "time_exit")
            if pos["remaining_size"] > 1e-12:
                stop_block = spec["stop"]["block"]
                target_block = spec["target"]["block"]
                if i > pos["entry_bar"] and ohlc_bar_ok:
                    prev_close = float(c[i - 1])
                    if stop_block == "order_block_low_stop" and pos.get("stop_ref") is not None:
                        level = float(pos["stop_ref"])
                        if (sign > 0 and prev_close < level) or (sign < 0 and prev_close > level):
                            exit_leg(i, pos["remaining_size"], float(o[i]), "order_block_stop")
                    if (
                        pos["remaining_size"] > 1e-12
                        and target_block == "order_block_r_target"
                        and pos["targets"]
                    ):
                        level = float(pos["targets"][0]["price"])
                        if (sign > 0 and prev_close >= level) or (sign < 0 and prev_close <= level):
                            exit_leg(i, pos["remaining_size"], float(o[i]), "order_block_target")
        # Open exits.
        if pos["remaining_size"] > 1e-12:
            for event_name, event_mask in ctx.get("exit_open_masks") or []:
                if ohlc_bar_ok and i > pos["entry_bar"] and bool(event_mask[i]):
                    exit_leg(i, pos["remaining_size"], float(o[i]), event_name)
                    break
        if pos["remaining_size"] > 1e-12:
            if (
                ohlc_bar_ok
                and ctx.get("exit_fpo")
                and i > pos["entry_bar"]
                and sign * (float(o[i]) - pos["entry_fill"]) > 0.0
            ):
                exit_leg(i, pos["remaining_size"], float(o[i]), "fpo_open")
        if pos["remaining_size"] > 1e-12:
            if stop_kind == "swing_trail":
                if not pos["trail_armed"]:
                    trigger = pos.get("trail_trigger")
                    extreme = pos.get("trail_extreme")
                    reached = bool(
                        trigger is not None
                        and extreme is not None
                        and (extreme >= trigger if sign > 0 else extreme <= trigger)
                    )
                    if reached:
                        pos["trail_armed"] = True
                        pos["stop_moved"] = True
                        if sign > 0:
                            pos["stop_active"] = max(float(pos["stop_active"]), float(pos["entry_fill"]))
                        else:
                            pos["stop_active"] = min(float(pos["stop_active"]), float(pos["entry_fill"]))
                if pos["trail_armed"] and i > 0:
                    swing_src = ctx.get("swing_last_low") if sign > 0 else ctx.get("swing_last_high")
                    if swing_src is not None:
                        lvl = float(swing_src[i - 1])
                        if np.isfinite(lvl):
                            if sign > 0 and lvl > float(pos["stop_active"]):
                                pos["stop_active"] = lvl
                                pos["stop_moved"] = True
                            elif sign < 0 and lvl < float(pos["stop_active"]):
                                pos["stop_active"] = lvl
                                pos["stop_moved"] = True
            stop_level = pos["stop_active"]
            stop_hit = False
            raw_stop = None
            if stop_kind != "order_block_low_stop" and stop_level is not None:
                if sign > 0:
                    stop_hit = bool(ohlc_bar_ok and l[i] <= stop_level)
                    raw_stop = min(float(o[i]), stop_level) if o[i] <= stop_level else stop_level
                else:
                    stop_hit = bool(ohlc_bar_ok and h[i] >= stop_level)
                    raw_stop = max(float(o[i]), stop_level) if o[i] >= stop_level else stop_level
            if stop_hit:
                if pos["stop_moved"] and abs(float(stop_level) - pos["entry_fill"]) <= 1e-12:
                    reason = "breakeven_stop"
                elif (
                    stop_kind in ("swing_trail", "atr_trail")
                    and pos["stop_moved"]
                    and (
                        (sign > 0 and float(stop_level) > pos["entry_fill"])
                        or (sign < 0 and float(stop_level) < pos["entry_fill"])
                    )
                ):
                    reason = "atr_trail_stop" if stop_kind == "atr_trail" else "swing_trail_stop"
                else:
                    reason = "stop_loss"
                exit_leg(i, pos["remaining_size"], float(raw_stop), reason)
            else:
                for leg_idx, leg in enumerate(pos["targets"]):
                    if pos["remaining_size"] <= 1e-12:
                        break
                    if leg["filled"]:
                        continue
                    hit = bool(
                        spec["target"]["block"] != "order_block_r_target"
                        and ohlc_bar_ok
                        and (h[i] >= leg["price"] if sign > 0 else l[i] <= leg["price"])
                    )
                    if not hit:
                        break
                    exit_size = min(pos["orig_size"] * leg["fraction"], pos["remaining_size"])
                    if exit_size <= 0.0:
                        continue
                    raw_fill = float(leg["price"])
                    if sign > 0 and o[i] > raw_fill:
                        raw_fill = float(o[i])
                    if sign < 0 and o[i] < raw_fill:
                        raw_fill = float(o[i])
                    exit_leg(i, exit_size, raw_fill, f"target_{leg_idx + 1}")
                    leg["filled"] = True
                    if leg_idx == 0 and pos["breakeven_after_first"] and pos["remaining_size"] > 1e-12:
                        pos["stop_moved"] = True
                        if sign > 0:
                            pos["stop_active"] = max(pos["stop_active"], pos["entry_fill"])
                        else:
                            pos["stop_active"] = min(pos["stop_active"], pos["entry_fill"])
                if pos["remaining_size"] > 1e-12:
                    q_manage = ctx.get("q_manage")
                    if q_manage is not None:
                        age_bars = i - pos["entry_bar"] + 1
                        partial_after_bars = int(q_manage.get("partial_after_bars", 5))
                        if not pos["q_partial_done"] and age_bars >= partial_after_bars:
                            partial_fraction = float(q_manage.get("partial_fraction", 0.5))
                            exit_size = min(
                                pos["orig_size"] * partial_fraction, pos["remaining_size"]
                            )
                            if exit_size > 0.0:
                                exit_leg(i, exit_size, float(c[i]), "partial_after_days")
                                if q_manage.get("breakeven", True) and pos["remaining_size"] > 1e-12:
                                    pos["stop_moved"] = True
                                    if sign > 0:
                                        pos["stop_active"] = max(pos["stop_active"], pos["entry_fill"])
                                    else:
                                        pos["stop_active"] = min(pos["stop_active"], pos["entry_fill"])
                                pos["q_partial_done"] = True
                        if pos["remaining_size"] > 1e-12 and pos["q_partial_done"]:
                            ma_vals = ctx.get("q_ma")
                            if ma_vals is not None:
                                ma_val = float(ma_vals[i])
                                if np.isfinite(ma_val) and (
                                    (sign > 0 and float(c[i]) < ma_val)
                                    or (sign < 0 and float(c[i]) > ma_val)
                                ):
                                    exit_leg(i, pos["remaining_size"], float(c[i]), "ma_trail_exit")
                    exit_ma = ctx.get("exit_ema_ma")
                    if (
                        pos["remaining_size"] > 1e-12
                        and exit_ma is not None
                        and np.isfinite(exit_ma[i])
                    ):
                        rel = ctx.get("exit_ema_relation", "auto")
                        if rel == "auto":
                            rel = "below" if side == "long" else "above"
                        fire = (c[i] < exit_ma[i]) if rel == "below" else (c[i] > exit_ma[i])
                        if fire:
                            exit_leg(i, pos["remaining_size"], float(c[i]), "ema_exit")
                    if pos["remaining_size"] > 1e-12:
                        for event_name, by_side in ctx.get("exit_side_masks") or []:
                            if bool(by_side[side][i]):
                                exit_leg(i, pos["remaining_size"], float(c[i]), event_name)
                                break
                    if pos["remaining_size"] > 1e-12:
                        for event_name, event_mask in ctx.get("exit_event_masks") or []:
                            if (
                                event_name == "same_bar_close_exit"
                                and i - pos["entry_bar"] < dflt.SAME_BAR_EXIT_OFFSET_BARS
                            ):
                                continue
                            if bool(event_mask[i]):
                                exit_leg(i, pos["remaining_size"], float(c[i]), event_name)
                                break
                    tb = ctx.get("exit_time_bars")
                    if pos["remaining_size"] > 1e-12 and tb is not None and i - pos["entry_bar"] >= int(tb):
                        exit_leg(i, pos["remaining_size"], float(c[i]), "time_exit")
                    fpo_close = bool(ctx.get("exit_fpo")) and i > pos["entry_bar"]
                    if (
                        pos["remaining_size"] > 1e-12
                        and (ctx["exit_close_in_profit"] or fpo_close)
                        and sign * (c[i] - pos["entry_fill"]) > 0.0
                    ):
                        reason = "close_in_profit" if ctx["exit_close_in_profit"] else "fpo_close"
                        exit_leg(i, pos["remaining_size"], float(c[i]), reason)
                    elif pos["remaining_size"] > 1e-12 and i == int(end_idx) - 1:
                        exit_leg(i, pos["remaining_size"], float(c[i]), "end_of_data")
        if pos["remaining_size"] <= 1e-12:
            exit_bar = int(pos.get("last_exit_bar", i))
            last_reason = str(pos.get("last_exit_reason", ""))
            break
        # Bar-end trailing-stop update.
        if stop_kind in ("swing_trail", "atr_trail"):
            skip_extreme = i == pos["entry_bar"] and timing == "close_of_bar"
            cur_ext = float(h[i]) if sign > 0 else float(l[i])
            if not skip_extreme and np.isfinite(cur_ext):
                prev_ext = pos.get("trail_extreme")
                if prev_ext is None:
                    pos["trail_extreme"] = cur_ext
                elif sign > 0:
                    pos["trail_extreme"] = max(float(prev_ext), cur_ext)
                else:
                    pos["trail_extreme"] = min(float(prev_ext), cur_ext)
            if stop_kind == "atr_trail" and not skip_extreme:
                atr_vals = ctx.get("atr")
                extreme = pos.get("trail_extreme")
                if (
                    atr_vals is not None
                    and extreme is not None
                    and np.isfinite(atr_vals[i])
                    and pos.get("stop_active") is not None
                ):
                    mult = float(spec["stop"].get("trail_atr_mult", 3.5))
                    if sign > 0:
                        cand = float(extreme) - mult * float(atr_vals[i])
                        if np.isfinite(cand) and cand > float(pos["stop_active"]):
                            pos["stop_active"] = cand
                            pos["stop_moved"] = True
                    else:
                        cand = float(extreme) + mult * float(atr_vals[i])
                        if np.isfinite(cand) and cand < float(pos["stop_active"]):
                            pos["stop_active"] = cand
                            pos["stop_moved"] = True
    if exit_bar is None:
        exit_bar = pos.get("last_exit_bar")
    if exit_bar is None:
        raise RuntimeError("matched-exit trade did not exit")
    pnl = float(pos["realized_cash"])
    risk_dollars = float(pos["risk_dollars"])
    r_mult = pnl / risk_dollars if risk_dollars > 0.0 else 0.0
    return {
        "exit_bar": int(exit_bar),
        "exit_reason": last_reason,
        "pnl": pnl,
        "pnl_frac": pnl / equity_before,
        "r_multiple": r_mult,
        "bars_held": max(
            1, int(exit_bar) - int(entry_bar) + (1 if timing == "next_open" else 0)
        ),
        "size": float(pos["orig_size"]),
        "risk_dollars": risk_dollars,
    }


def matched_exit_random_entry_control(
    ctx: dict[str, Any],
    trades: list[dict[str, Any]],
    start_idx: int,
    end_idx: int,
    actual_metrics: dict[str, Any],
    n_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Random-entry control that uses the rule's own exit logic.

    The random entry draw matches ``random_entry_control`` exactly: the same
    seed, RNG sequence, per-run trade permutation, side mix, hold-time draw
    bounds and uniform entry bars in the same window. After entry, each trade
    follows the rule's own stop, target ladder, trailing stop, time/session
    exit and other exit blocks, with the same fees, slippage, sizing and 1x
    cap. Trades are compounded in entry-date order. Random entries whose rule
    stop or target is invalid are skipped, as in the actual engine.
    """
    spec = ctx["spec"]
    timing = ctx["entry_timing"]
    o, c = ctx["open"], ctx["close"]
    initial_equity = float(actual_metrics.get("initial_equity") or ctx["initial_equity"])
    sides = [t["side"] for t in trades]
    holds = [int(t["bars_held"]) for t in trades]
    n_trades = len(trades)
    description = (
        "Matched-exit control: same random entry draws, side mix, hold-time "
        "draw bounds, seed and run count as the random-entry control; each "
        "random trade uses the rule's own stop, target, trailing stop, "
        "time/session exit and other exit blocks; same fees/slippage/risk "
        "sizing, 1x cap, compounded in entry-date order."
    )
    if ctx.get("short_borrow_rate_annual", 0.0) and float(ctx["short_borrow_rate_annual"]) > 0.0:
        description += " Short random trades pay the same annual borrow rate on entry notional for the held bars."
    if ctx.get("ohlc_blocks") and ctx.get("close_only_rule"):
        description += " Close-only/stale-bar OHLC restrictions from the rule are applied."
    if n_trades == 0:
        return {
            "runs": int(n_runs),
            "seed": int(seed),
            "trade_count": 0,
            "method": description,
            "note": "no actual trades to match",
            "total_return": _dist_stats([], actual_metrics.get("total_return"), profitability_guard=True),
            "win_rate": _dist_stats([], actual_metrics.get("win_rate")),
            "profit_factor": _dist_stats([], actual_metrics.get("profit_factor")),
            "expectancy_R": _dist_stats([], actual_metrics.get("expectancy_R")),
            "max_drawdown": _dist_stats([], actual_metrics.get("max_drawdown")),
        }

    rng = np.random.default_rng(int(seed))
    outcome_cache: dict[tuple[str, int], tuple[float, float] | None] = {}
    total_returns: list[float] = []
    win_rates: list[float] = []
    profit_factors: list[float | None] = []
    expectancies: list[float] = []
    drawdowns: list[float] = []
    positive_runs = 0
    for _ in range(int(n_runs)):
        perm = rng.permutation(n_trades)
        candidates: list[tuple[int, str, float, float]] = []
        for j in range(n_trades):
            k = int(perm[j])
            side = sides[k]
            hold = holds[k]
            if timing in ("next_open", "open_of_bar"):
                lo = start_idx
                hi = end_idx - hold
                if hi < lo:
                    continue
                r = int(rng.integers(lo, hi + 1))
                entry_raw = float(o[r])
                sig_bar = r - 1 if timing == "next_open" and r > start_idx else r
            else:
                lo = start_idx
                hi = end_idx - 1 - hold
                if hi < lo:
                    continue
                r = int(rng.integers(lo, hi + 1))
                entry_raw = float(c[r])
                sig_bar = r
            key = (side, r)
            if key not in outcome_cache:
                out = _matched_exit_single_trade(
                    ctx,
                    side,
                    r,
                    int(sig_bar),
                    entry_raw,
                    end_idx,
                    equity_before=1.0,
                )
                outcome_cache[key] = (
                    None
                    if out is None
                    else (float(out["pnl_frac"]), float(out["r_multiple"]))
                )
            cached = outcome_cache[key]
            if cached is None:
                continue
            candidates.append((r, side, cached[0], cached[1]))
        candidates.sort(key=lambda x: (x[0], x[1]))
        equity = initial_equity
        peak = equity
        max_dd = 0.0
        pnls: list[float] = []
        rs: list[float] = []
        for _bar, _side, pnl_frac, r_mult in candidates:
            if equity <= 0.0:
                pnls.append(0.0)
                rs.append(0.0)
                continue
            pnl = equity * pnl_frac
            pnls.append(float(pnl))
            rs.append(float(r_mult))
            equity += pnl
            peak = max(peak, equity)
            if peak > 0.0:
                max_dd = max(max_dd, (peak - equity) / peak)
        total_returns.append(float(equity / initial_equity - 1.0))
        if equity > initial_equity:
            positive_runs += 1
        win_rates.append(float(sum(1 for p in pnls if p > 0.0) / len(pnls)) if pnls else 0.0)
        profit_factors.append(_profit_factor(pnls))
        finite_rs = [r for r in rs if r is not None and np.isfinite(r)]
        expectancies.append(float(np.mean(finite_rs)) if finite_rs else 0.0)
        drawdowns.append(float(max_dd))

    pf_values = [p for p in profit_factors if p is not None]
    actual_pf = actual_metrics.get("profit_factor")
    return {
        "runs": int(n_runs),
        "seed": int(seed),
        "trade_count": int(n_trades),
        "method": description,
        "positive_runs": int(positive_runs),
        "positive_run_rate": float(positive_runs / n_runs) if n_runs else None,
        "profit_factor_infinite_runs": int(sum(1 for p in profit_factors if p is None)),
        "total_return": _dist_stats(total_returns, actual_metrics.get("total_return"), profitability_guard=True),
        "win_rate": _dist_stats(win_rates, actual_metrics.get("win_rate")),
        "profit_factor": _dist_stats(pf_values, actual_pf if actual_pf is not None else None),
        "expectancy_R": _dist_stats(expectancies, actual_metrics.get("expectancy_R")),
        "max_drawdown": _dist_stats(drawdowns, actual_metrics.get("max_drawdown")),
    }


def _matched_exit_control_for_special(random_control: dict[str, Any]) -> dict[str, Any]:
    """Reuse the pair/sequential control where no stop/target exit path exists."""
    matched = copy.deepcopy(random_control)
    matched["method"] = (
        str(random_control.get("method", "")).rstrip()
        + " Matched-exit control: pair/sequential specs use the same pair or leg "
        "exit schedule; there is no stop/target/time exit to recompute."
    )
    matched["matched_exit_note"] = (
        "pair/sequential exit schedule already matched; values equal the existing control"
    )
    return matched


def _pair_random_control(
    ctx: dict[str, Any],
    trades: list[dict[str, Any]],
    start_idx: int,
    end_idx: int,
    actual_metrics: dict[str, Any],
    n_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Random-date control for the scheduled pair flip.

    Each actual leg (same side mix and hold-time multiset) is placed at a
    uniformly random entry bar in the same window, using the same underlying
    pair leg returns and the same fee/slippage model; trades may overlap and are
    compounded in date order.
    """
    pair = ctx["pair"]
    lc = pair["long_close"]
    sc = pair["short_close"]
    fee_rate = ctx["fee_rate"]
    slip = ctx["slip"]
    initial_equity = float(actual_metrics.get("initial_equity") or ctx["initial_equity"])
    n_trades = len(trades)
    description = (
        "Random entry bars drawn uniformly in the same window with the actual pair-leg side mix "
        "and hold-time multiset; same equal-dollar leg returns, fees and slippage; no stop/target; "
        "compounded in entry-date order."
    )
    if n_trades == 0:
        return {
            "runs": int(n_runs),
            "seed": int(seed),
            "trade_count": 0,
            "method": description,
            "note": "no actual trades to match",
            "total_return": _dist_stats([], actual_metrics.get("total_return"), profitability_guard=True),
            "win_rate": _dist_stats([], actual_metrics.get("win_rate")),
            "profit_factor": _dist_stats([], actual_metrics.get("profit_factor")),
            "expectancy_R": _dist_stats([], actual_metrics.get("expectancy_R")),
            "max_drawdown": _dist_stats([], actual_metrics.get("max_drawdown")),
        }
    legs = [0 if t.get("pair_leg") == "A" else 1 for t in trades]
    holds = [int(t["bars_held"]) for t in trades]
    rng = np.random.default_rng(int(seed))
    total_returns: list[float] = []
    win_rates: list[float] = []
    profit_factors: list[float | None] = []
    expectancies: list[float] = []
    drawdowns: list[float] = []
    positive_runs = 0
    for _ in range(int(n_runs)):
        perm = rng.permutation(n_trades)
        candidates: list[dict[str, Any]] = []
        for j in range(n_trades):
            k = int(perm[j])
            hold = max(1, holds[k])
            if end_idx - 1 - hold < start_idx:
                continue
            entry_bar = int(rng.integers(start_idx, end_idx - hold))
            exit_bar = entry_bar + hold
            leg = legs[k]
            lr = float(lc[exit_bar] / lc[entry_bar] - 1.0)
            sr = float(sc[exit_bar] / sc[entry_bar] - 1.0)
            ret = 0.5 * lr - 0.5 * sr if leg == 0 else -0.5 * lr + 0.5 * sr
            candidates.append({"entry_bar": entry_bar, "exit_bar": exit_bar, "leg": leg, "ret": ret})
        candidates.sort(key=lambda x: x["entry_bar"])
        equity = initial_equity
        peak = equity
        max_dd = 0.0
        pnls: list[float] = []
        for tr in candidates:
            e = int(tr["entry_bar"])
            x = min(len(lc) - 1, int(tr["exit_bar"]))
            open_cost, _ = _pair_costs(1.0, float(lc[e]), float(sc[e]), fee_rate, slip)
            capital = 1.0 - open_cost
            gross = capital * (1.0 + float(tr["ret"]))
            _, close_cost = _pair_costs(gross, float(lc[x]), float(sc[x]), fee_rate, slip)
            unit_after = gross - close_cost
            pnl_frac = unit_after - 1.0
            pnl = equity * pnl_frac
            pnls.append(float(pnl))
            equity += pnl
            peak = max(peak, equity)
            if peak > 0:
                max_dd = max(max_dd, (peak - equity) / peak)
        total_returns.append(float(equity / initial_equity - 1.0))
        if equity > initial_equity:
            positive_runs += 1
        win_rates.append(float(sum(1 for p in pnls if p > 0) / len(pnls)) if pnls else 0.0)
        profit_factors.append(_profit_factor(pnls))
        expectancies.append(0.0)
        drawdowns.append(float(max_dd))
    pf_values = [p for p in profit_factors if p is not None]
    return {
        "runs": int(n_runs),
        "seed": int(seed),
        "trade_count": int(n_trades),
        "method": description,
        "positive_runs": int(positive_runs),
        "positive_run_rate": float(positive_runs / n_runs) if n_runs else None,
        "profit_factor_infinite_runs": int(sum(1 for p in profit_factors if p is None)),
        "total_return": _dist_stats(total_returns, actual_metrics.get("total_return"), profitability_guard=True),
        "win_rate": _dist_stats(win_rates, actual_metrics.get("win_rate")),
        "profit_factor": _dist_stats(pf_values, actual_metrics.get("profit_factor")),
        "expectancy_R": _dist_stats(expectancies, actual_metrics.get("expectancy_R")),
        "max_drawdown": _dist_stats(drawdowns, actual_metrics.get("max_drawdown")),
    }


def _sequential_random_control(
    ctx: dict[str, Any],
    trades: list[dict[str, Any]],
    start_idx: int,
    end_idx: int,
    actual_metrics: dict[str, Any],
    n_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Random-date control for the two-leg sequential position.

    Each actual leg (same long/short side mix and hold-bar multiset) is placed
    at a uniformly random entry bar in the same window and uses the same
    close-to-close 1x notional cost model, compounded in entry-date order.
    """
    c = ctx["close"]
    slip = ctx["slip"]
    fee_rate = ctx["fee_rate"]
    initial_equity = float(actual_metrics.get("initial_equity") or ctx["initial_equity"])
    n_trades = len(trades)
    description = (
        "Random entry bars drawn uniformly in the same window with the actual leg "
        "side mix and hold-bar multiset; close entry and close exit after matched "
        "hold; same fees/slippage, 1x notional, compounded in entry-date order."
    )
    if n_trades == 0:
        return {
            "runs": int(n_runs),
            "seed": int(seed),
            "trade_count": 0,
            "method": description,
            "note": "no actual trades to match",
            "total_return": _dist_stats([], actual_metrics.get("total_return"), profitability_guard=True),
            "win_rate": _dist_stats([], actual_metrics.get("win_rate")),
            "profit_factor": _dist_stats([], actual_metrics.get("profit_factor")),
            "expectancy_R": _dist_stats([], actual_metrics.get("expectancy_R")),
            "max_drawdown": _dist_stats([], actual_metrics.get("max_drawdown")),
        }
    sides = [t["side"] for t in trades]
    holds = [max(1, int(t["bars_held"])) for t in trades]
    rng = np.random.default_rng(int(seed))
    total_returns: list[float] = []
    win_rates: list[float] = []
    profit_factors: list[float | None] = []
    expectancies: list[float] = []
    drawdowns: list[float] = []
    positive_runs = 0
    for _ in range(int(n_runs)):
        perm = rng.permutation(n_trades)
        candidates: list[dict[str, Any]] = []
        for j in range(n_trades):
            k = int(perm[j])
            hold = holds[k]
            if end_idx - 1 - hold < start_idx:
                continue
            entry_bar = int(rng.integers(start_idx, end_idx - hold))
            exit_bar = entry_bar + hold
            candidates.append(
                {
                    "side": sides[k],
                    "entry_bar": entry_bar,
                    "exit_bar": exit_bar,
                }
            )
        candidates.sort(key=lambda x: x["entry_bar"])
        equity = initial_equity
        peak = equity
        max_dd = 0.0
        pnls: list[float] = []
        rs: list[float] = []
        for tr in candidates:
            sign = 1.0 if tr["side"] == "long" else -1.0
            e = int(tr["entry_bar"])
            x = min(len(c) - 1, int(tr["exit_bar"]))
            entry_fill = float(c[e]) + sign * slip
            exit_fill = float(c[x]) - sign * slip
            if equity <= 0 or entry_fill <= 0 or exit_fill <= 0:
                pnls.append(0.0)
                rs.append(0.0)
                continue
            size = equity / entry_fill
            fees = fee_rate * size * (entry_fill + exit_fill)
            pnl = sign * size * (exit_fill - entry_fill) - fees
            pnls.append(float(pnl))
            rs.append(float(pnl / equity) if equity > 0 else 0.0)
            equity += pnl
            peak = max(peak, equity)
            if peak > 0:
                max_dd = max(max_dd, (peak - equity) / peak)
        total_returns.append(float(equity / initial_equity - 1.0))
        if equity > initial_equity:
            positive_runs += 1
        win_rates.append(float(sum(1 for p in pnls if p > 0) / len(pnls)) if pnls else 0.0)
        profit_factors.append(_profit_factor(pnls))
        finite_rs = [r for r in rs if r is not None and np.isfinite(r)]
        expectancies.append(float(np.mean(finite_rs)) if finite_rs else 0.0)
        drawdowns.append(float(max_dd))
    pf_values = [p for p in profit_factors if p is not None]
    return {
        "runs": int(n_runs),
        "seed": int(seed),
        "trade_count": int(n_trades),
        "method": description,
        "positive_runs": int(positive_runs),
        "positive_run_rate": float(positive_runs / n_runs) if n_runs else None,
        "profit_factor_infinite_runs": int(sum(1 for p in profit_factors if p is None)),
        "total_return": _dist_stats(total_returns, actual_metrics.get("total_return"), profitability_guard=True),
        "win_rate": _dist_stats(win_rates, actual_metrics.get("win_rate")),
        "profit_factor": _dist_stats(pf_values, actual_metrics.get("profit_factor")),
        "expectancy_R": _dist_stats(expectancies, actual_metrics.get("expectancy_R")),
        "max_drawdown": _dist_stats(drawdowns, actual_metrics.get("max_drawdown")),
    }


def run_analysis(
    df: pd.DataFrame,
    spec: dict[str, Any],
    data_meta: dict[str, Any] | None = None,
    random_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Run primary backtest, benchmark, random control, walk-forward and yearly slices."""
    ctx = prepare_context(df, spec)
    spec = ctx["spec"]
    start_idx, end_idx = window_indices(df, spec)
    primary = simulate_context(ctx, start_idx, end_idx)
    metrics = primary["metrics"]
    trades = primary["trades"]
    benchmark = buy_and_hold(ctx, start_idx, end_idx)
    if "pair" in ctx:
        random_control = _pair_random_control(
            ctx, trades, start_idx, end_idx, metrics, n_runs=random_runs, seed=seed
        )
        matched_control = _matched_exit_control_for_special(random_control)
    elif ctx.get("sequential") is not None:
        random_control = _sequential_random_control(
            ctx, trades, start_idx, end_idx, metrics, n_runs=random_runs, seed=seed
        )
        matched_control = _matched_exit_control_for_special(random_control)
    else:
        random_control = random_entry_control(
            ctx, trades, start_idx, end_idx, metrics, n_runs=random_runs, seed=seed
        )
        matched_control = matched_exit_random_entry_control(
            ctx, trades, start_idx, end_idx, metrics, n_runs=random_runs, seed=seed
        )

    window_start = df.index[start_idx]
    window_end = df.index[end_idx - 1] + ctx["bar_delta"]
    split_time = window_start + 0.7 * (window_end - window_start)
    # Match the index time unit so searchsorted never fails on sub-unit offsets
    # (daily files can use datetime64[s] while split_time is finer).
    split_time = split_time.floor(getattr(df.index, "unit", "ns") or "ns")
    split_idx = int(df.index.searchsorted(split_time, side="left"))
    split_idx = max(start_idx + 1, min(end_idx - 1, split_idx))
    is_res = simulate_context(ctx, start_idx, split_idx)
    oos_res = simulate_context(ctx, split_idx, end_idx)
    walk_forward = {
        "split_fraction": 0.7,
        "split_time": df.index[split_idx].isoformat(),
        "in_sample": {
            "start": df.index[start_idx].isoformat(),
            "end": df.index[split_idx].isoformat(),
            "bars": int(split_idx - start_idx),
            "metrics": is_res["metrics"],
            "benchmark": buy_and_hold(ctx, start_idx, split_idx),
            "trades": is_res["trades"],
        },
        "out_of_sample": {
            "start": df.index[split_idx].isoformat(),
            "end": (df.index[end_idx - 1] + ctx["bar_delta"]).isoformat(),
            "bars": int(end_idx - split_idx),
            "metrics": oos_res["metrics"],
            "benchmark": buy_and_hold(ctx, split_idx, end_idx),
            "trades": oos_res["trades"],
        },
    }

    yearly: list[dict[str, Any]] = []
    first_year = int(df.index[start_idx].year)
    last_year = int(df.index[end_idx - 1].year)
    for year in range(first_year, last_year + 1):
        y_start_ts = pd.Timestamp(year=year, month=1, day=1, tz="UTC")
        y_end_ts = pd.Timestamp(year=year + 1, month=1, day=1, tz="UTC")
        ys = max(start_idx, int(df.index.searchsorted(y_start_ts, side="left")))
        ye = min(end_idx, int(df.index.searchsorted(y_end_ts, side="left")))
        if ye <= ys:
            continue
        y_res = simulate_context(ctx, ys, ye)
        yearly.append(
            {
                "year": year,
                "start": df.index[ys].isoformat(),
                "end": (df.index[ye - 1] + ctx["bar_delta"]).isoformat(),
                "bars": int(ye - ys),
                "metrics": y_res["metrics"],
                "benchmark": buy_and_hold(ctx, ys, ye),
            }
        )

    out: dict[str, Any] = {
        "context": {
            "start_idx": int(start_idx),
            "end_idx": int(end_idx),
            "bars": int(end_idx - start_idx),
            "timeframe": ctx["timeframe"],
            "bar_hours": ctx["bar_hours"],
            "entry_timing": ctx["entry_timing"],
            "side": ctx["side"],
        },
        "metrics": metrics,
        "trades": trades,
        "benchmark": benchmark,
        "random_control": random_control,
        "matched_exit_random_control": matched_control,
        "walk_forward": walk_forward,
        "yearly": yearly,
    }
    if ctx.get("sequential") is not None:
        out["sequential_legs"] = _sequential_leg_summary(trades)
    return out


# ---------------------------------------------------------------------------
# Scan universe (cross-sectional watchlist rotation)
# ---------------------------------------------------------------------------

def _scan_universe_block(spec: dict[str, Any]) -> dict[str, Any] | None:
    block = spec.get("scan_universe")
    return block if isinstance(block, dict) else None


def _stored_daily_tickers(root: Path) -> list[str]:
    daily_dir = root / "data" / "daily"
    if not daily_dir.exists():
        return []
    out: list[str] = []
    for path in sorted(daily_dir.glob("ticker=*")):
        if path.is_dir() and (path / "part.parquet").exists():
            out.append(path.name.split("=", 1)[1])
    return out


def _resolve_scan_watchlist(block: dict[str, Any], root: Path) -> list[str]:
    raw = block.get("watchlist")
    if isinstance(raw, str):
        if raw in ("sp500", "nasdaq100"):
            universe_path = root / "data" / "universe.json"
            if not universe_path.exists():
                raise FileNotFoundError(f"universe file not found: {universe_path}")
            doc = json.loads(universe_path.read_text(encoding="utf-8"))
            names = doc.get(raw) or []
        elif raw == "stored_daily":
            names = _stored_daily_tickers(root)
        elif raw == "stored_crypto_daily":
            names = [t for t in _stored_daily_tickers(root) if t.upper().endswith("-USD")]
        else:
            raise ValueError(f"unknown scan_universe.watchlist: {raw!r}")
    elif isinstance(raw, list):
        names = raw
    else:
        raise ValueError("scan_universe.watchlist must be a watchlist name or list of tickers")
    clean: list[str] = []
    seen: set[str] = set()
    for name in names:
        ticker = str(name).strip().upper()
        if not ticker or ticker in seen:
            continue
        clean.append(ticker)
        seen.add(ticker)
    if not clean:
        raise ValueError("scan_universe.watchlist resolved to no tickers")
    missing = [
        t for t in clean if not (root / "data" / "daily" / f"ticker={t}" / "part.parquet").exists()
    ]
    if missing:
        raise FileNotFoundError(
            "scan_universe.watchlist tickers missing stored daily data: " + ", ".join(missing)
        )
    return clean


def load_scan_data(
    spec: dict[str, Any], root: str | Path = "."
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Load stored daily bars for a scan-universe watchlist on their common dates."""
    root = Path(root)
    spec = validate_spec(spec)
    block = _scan_universe_block(spec)
    if block is None:
        raise ValueError("spec has no scan_universe block")
    tickers = _resolve_scan_watchlist(block, root)
    timeframe = spec["timeframe"]
    raw_frames: dict[str, pd.DataFrame] = {}
    for ticker in tickers:
        bars = _read_daily_bars(root, ticker)
        if timeframe in ("weekly", "monthly"):
            bars, _ = _resample_daily(bars, timeframe)
        raw_frames[ticker] = bars
    common = raw_frames[tickers[0]].index
    for ticker in tickers[1:]:
        common = common.intersection(raw_frames[ticker].index)
    common = common.sort_values()
    if len(common) == 0:
        raise ValueError(
            f"scan_universe watchlist {tickers} has no common {timeframe} dates in stored data"
        )
    frames = {ticker: raw_frames[ticker].loc[common].copy() for ticker in tickers}
    meta = {
        "venue": spec["venue"],
        "asset": spec["asset"],
        "timeframe": timeframe,
        "source_path": f"data/daily/ticker={{{','.join(tickers)}}}/part.parquet",
        "watchlist": tickers,
        "symbols": len(tickers),
        "source_rows": int(sum(len(raw_frames[t]) for t in tickers)),
        "bars": int(len(common)),
        "partial_buckets": 0,
        "first_bar": common[0].isoformat() if len(common) else None,
        "last_bar": common[-1].isoformat() if len(common) else None,
        "price_adjustment": "stored OHLC (unadjusted), common dates across all watchlist tickers",
        "scan_universe": {
            "watchlist": tickers,
            "rank_by": block.get("rank_by", "none"),
            "rank_order": block.get("rank_order", "desc"),
            "rank_lookback": block.get("rank_lookback"),
            "max_holdings": int(block["max_holdings"]),
            "rebalance": block.get("rebalance", "daily"),
            "rebalance_bars": block.get("rebalance_bars"),
            "filter_blocks": [str(b.get("block")) for b in block.get("filter") or []],
        },
    }
    return frames, meta


def _scan_filter_masks(spec: dict[str, Any], frames: dict[str, pd.DataFrame]) -> dict[str, np.ndarray]:
    block = _scan_universe_block(spec) or {}
    filters = block.get("filter") or []
    if not filters:
        return {}
    side = spec["side"]
    masks: dict[str, np.ndarray] = {}
    for ticker, df in frames.items():
        temp = dict(spec)
        temp.pop("scan_universe", None)
        temp["entry"] = [dict(b) for b in filters]
        ctx = prepare_context(df, temp)
        masks[ticker] = ctx["entry_signals"][side].astype(bool)
    return masks


def prepare_scan_context(frames: dict[str, pd.DataFrame], spec: dict[str, Any]) -> dict[str, Any]:
    """Validate a scan-universe spec and precompute causal watchlist filters."""
    spec = validate_spec(spec)
    block = _scan_universe_block(spec)
    if block is None:
        raise ValueError("spec has no scan_universe block")
    tickers = list(frames.keys())
    if not tickers:
        raise ValueError("scan_universe has no loaded frames")
    idx = frames[tickers[0]].index
    for ticker in tickers[1:]:
        if not frames[ticker].index.equals(idx):
            raise ValueError("scan_universe frames must share one aligned index")
    timeframe = spec["timeframe"]
    bar_delta = TIMEFRAME_DELTA[timeframe]
    return {
        "spec": spec,
        "frames": frames,
        "tickers": tickers,
        "index": idx,
        "n": len(idx),
        "block": block,
        "filter_masks": _scan_filter_masks(spec, frames),
        "max_holdings": int(block["max_holdings"]),
        "rank_by": str(block.get("rank_by", "none")),
        "rank_order": str(block.get("rank_order", "desc")),
        "rank_lookback": int(block.get("rank_lookback") or 1),
        "rebalance": str(block.get("rebalance", "daily")),
        "rebalance_bars": block.get("rebalance_bars"),
        "bar_delta": bar_delta,
        "bar_hours": float(bar_delta.total_seconds() / 3600.0),
        "fee_rate": float(spec["costs"]["fee_rate"]),
        "slip": float(spec["costs"]["slippage_ticks"]) * float(spec["costs"]["tick_size"]),
        "side": str(spec["side"]),
        "initial_equity": float(spec["sizing"].get("initial_equity", 10000.0)),
    }


def _scan_rank_value(
    close: np.ndarray, j: int, rank_by: str, lookback: int
) -> float | None:
    if rank_by == "none":
        return 0.0
    lb = 1 if rank_by == "daily_return" else int(lookback)
    if j - lb < 0:
        return None
    p0 = float(close[j - lb])
    p1 = float(close[j])
    if not (np.isfinite(p0) and np.isfinite(p1)) or p0 <= 0 or p1 <= 0:
        return None
    return float(p1 / p0 - 1.0)


def _scan_rebalance_mask(
    idx: pd.DatetimeIndex, start_idx: int, end_idx: int, mode: str, rebalance_bars: Any
) -> np.ndarray:
    nb = end_idx - start_idx
    mask = np.zeros(nb, dtype=bool)
    for j in range(start_idx, end_idx):
        off = j - start_idx
        if off == 0:
            mask[off] = True
            continue
        if mode == "daily":
            mask[off] = True
        elif mode == "weekly":
            prev_iso = idx[j - 1].date().isocalendar()
            cur_iso = idx[j].date().isocalendar()
            mask[off] = (prev_iso[0], prev_iso[1]) != (cur_iso[0], cur_iso[1])
        elif mode == "monthly":
            mask[off] = (idx[j - 1].year, idx[j - 1].month) != (idx[j].year, idx[j].month)
        else:
            mask[off] = off % max(1, int(rebalance_bars or 1)) == 0
    return mask


def _simulate_scan_context(
    ctx: dict[str, Any],
    start_idx: int,
    end_idx: int,
    initial_equity: float | None = None,
) -> dict[str, Any]:
    """Simulate equal-weight rotation across the scan universe at each rebalance close."""
    spec = ctx["spec"]
    idx = ctx["index"]
    n = ctx["n"]
    frames = ctx["frames"]
    tickers = ctx["tickers"]
    bar_delta = ctx["bar_delta"]
    bar_hours = ctx["bar_hours"]
    fee_rate = ctx["fee_rate"]
    slip = ctx["slip"]
    side = ctx["side"]
    sign = 1.0 if side == "long" else -1.0
    equity0 = float(initial_equity if initial_equity is not None else ctx["initial_equity"])
    nb = end_idx - start_idx
    years = max(0.0, ((idx[end_idx - 1] + bar_delta) - idx[start_idx]).total_seconds() / (365.25 * 86400.0))
    equity_curve = np.empty(nb, dtype=np.float64)
    trades: list[dict[str, Any]] = []
    counts = {
        "signals_total": 0,
        "signals_long": 0,
        "signals_short": 0,
        "skipped_position_open": 0,
        "skipped_invalid_stop": 0,
        "skipped_stop_too_wide": 0,
        "skipped_no_equity": 0,
        "skipped_no_next_bar": 0,
        "skipped_invalid_target": 0,
        "skipped_close_only": 0,
    }
    if nb <= 0:
        metrics = _window_metrics(
            np.array([], dtype=float), equity0, trades, 0, 0, 0.0, counts,
            idx[start_idx].isoformat() if start_idx < n else None, None, 0,
        )
        return {"metrics": metrics, "trades": trades}
    closes = {t: frames[t]["close"].to_numpy(dtype=np.float64) for t in tickers}
    rebalance_mask = _scan_rebalance_mask(
        idx, start_idx, end_idx, ctx["rebalance"], ctx["rebalance_bars"]
    )
    cash = equity0
    positions: dict[str, dict[str, Any]] = {}
    exposure_bars = 0

    def position_value(ticker: str, pos: dict[str, Any], bar: int) -> float:
        raw = float(closes[ticker][bar])
        if not np.isfinite(raw):
            return float(pos["notional"])
        return float(pos["notional"] + sign * pos["units"] * (raw - pos["entry_fill"]))

    def mark_equity(bar: int) -> float:
        return float(cash + sum(position_value(t, p, bar) for t, p in positions.items()))

    def close_position(ticker: str, bar: int, reason: str) -> None:
        nonlocal cash
        pos = positions.pop(ticker)
        raw = float(closes[ticker][bar])
        exit_fill = raw - sign * slip
        exit_value = float(pos["notional"] + sign * pos["units"] * (exit_fill - pos["entry_fill"]))
        exit_fee = float(fee_rate * pos["units"] * exit_fill)
        cash += exit_value - exit_fee
        bars_held = max(1, int(bar - pos["entry_bar"]))
        pnl = float(exit_value - exit_fee - pos["notional"] - pos["entry_fee"])
        trades.append(
            {
                "side": side,
                "scan_ticker": ticker,
                "symbol": ticker,
                "signal_ts": idx[pos["entry_bar"]].isoformat(),
                "signal_bar": int(pos["entry_bar"]),
                "entry_ts": idx[pos["entry_bar"]].isoformat(),
                "entry_bar": int(pos["entry_bar"]),
                "entry_ref": float(pos["entry_raw"]),
                "entry": float(pos["entry_fill"]),
                "stop": None,
                "stop_initial": None,
                "targets": [],
                "exit_ts": idx[bar].isoformat(),
                "exit_bar": int(bar),
                "exit_raw": float(raw),
                "exit": float(exit_fill),
                "exit_reason": reason,
                "bars_held": int(bars_held),
                "hold_hours": float(bars_held * bar_hours),
                "size": float(pos["units"]),
                "notional_entry": float(pos["notional"]),
                "fees": float(pos["entry_fee"] + exit_fee),
                "pnl": pnl,
                "pnl_pct": float(100.0 * pnl / pos["equity_before"]) if pos["equity_before"] > 0 else None,
                "r_multiple": None,
                "won": bool(pnl > 0.0),
                "equity_before": float(pos["equity_before"]),
                "equity_after": float(pos["equity_before"] + pnl),
            }
        )

    def select_targets(bar: int) -> list[str]:
        ranked: list[tuple[float, int, str]] = []
        for order, ticker in enumerate(tickers):
            raw = float(closes[ticker][bar])
            if not np.isfinite(raw) or raw <= 0:
                continue
            mask = ctx["filter_masks"].get(ticker)
            if mask is not None and not bool(mask[bar]):
                continue
            score = _scan_rank_value(closes[ticker], bar, ctx["rank_by"], ctx["rank_lookback"])
            if score is None:
                continue
            ranked.append((score, order, ticker))
        if ctx["rank_by"] != "none":
            if ctx["rank_order"] == "asc":
                ranked.sort(key=lambda x: (x[0], x[2]))
            else:
                ranked.sort(key=lambda x: (-x[0], x[2]))
        else:
            ranked.sort(key=lambda x: x[1])
        return [ticker for _, _, ticker in ranked[: ctx["max_holdings"]]]

    def open_position(ticker: str, bar: int, notional: float) -> None:
        nonlocal cash
        raw = float(closes[ticker][bar])
        entry_fill = raw + sign * slip
        entry_fee = float(fee_rate * notional)
        units = float(notional / entry_fill)
        pos = {
            "entry_bar": int(bar),
            "entry_raw": float(raw),
            "entry_fill": float(entry_fill),
            "notional": float(notional),
            "entry_fee": float(entry_fee),
            "units": float(units),
            "equity_before": float(mark_equity(bar)),
        }
        cash -= notional + entry_fee
        positions[ticker] = pos

    for j in range(start_idx, end_idx):
        active_bar = bool(positions)
        is_final = j == end_idx - 1
        if is_final:
            for ticker in sorted(list(positions)):
                close_position(ticker, j, "end_of_data")
            equity_curve[j - start_idx] = float(cash)
        else:
            if bool(rebalance_mask[j - start_idx]):
                targets = select_targets(j)
                target_set = set(targets)
                for ticker in sorted(list(positions)):
                    if ticker not in target_set:
                        close_position(ticker, j, "scan_rebalance")
                equity_now = mark_equity(j)
                target_notional = equity_now / float(ctx["max_holdings"])
                for ticker in targets:
                    if ticker in positions:
                        continue
                    affordable = cash / (1.0 + fee_rate) if cash > 0 else 0.0
                    notional = min(target_notional, affordable)
                    if notional <= 1e-12:
                        continue
                    open_position(ticker, j, notional)
            equity_curve[j - start_idx] = mark_equity(j)
        if positions or active_bar:
            exposure_bars += 1
    counts["signals_total"] = len(trades)
    counts["signals_long"] = sum(1 for t in trades if t["side"] == "long")
    counts["signals_short"] = sum(1 for t in trades if t["side"] == "short")
    metrics = _window_metrics(
        equity_curve,
        equity0,
        trades,
        exposure_bars,
        exposure_bars,
        years,
        counts,
        idx[start_idx].isoformat(),
        (idx[end_idx - 1] + bar_delta).isoformat(),
        nb,
    )
    return {"metrics": metrics, "trades": trades}


def _scan_buy_hold(ctx: dict[str, Any], start_idx: int, end_idx: int) -> dict[str, Any]:
    """Equal-weight buy-and-hold benchmark of the scan watchlist with same costs/window."""
    idx = ctx["index"]
    frames = ctx["frames"]
    tickers = ctx["tickers"]
    slip = ctx["slip"]
    fee_rate = ctx["fee_rate"]
    bar_delta = ctx["bar_delta"]
    nb = end_idx - start_idx
    years = max(0.0, ((idx[end_idx - 1] + bar_delta) - idx[start_idx]).total_seconds() / (365.25 * 86400.0))
    initial = 1.0
    weight = initial / len(tickers)
    units: dict[str, float] = {}
    entry_fills: dict[str, float] = {}
    entry_fees: dict[str, float] = {}
    for ticker in tickers:
        entry_raw = float(frames[ticker]["close"].iloc[start_idx])
        entry_fill = entry_raw + slip
        units[ticker] = weight / entry_fill
        entry_fills[ticker] = entry_fill
        entry_fees[ticker] = fee_rate * weight
    curve = np.empty(nb, dtype=np.float64)
    for j in range(start_idx, end_idx):
        total = 0.0
        for ticker in tickers:
            raw = float(frames[ticker]["close"].iloc[j])
            total += weight - entry_fees[ticker] + units[ticker] * (raw - entry_fills[ticker])
        curve[j - start_idx] = total
    final = 0.0
    exit_fees_total = 0.0
    for ticker in tickers:
        raw = float(frames[ticker]["close"].iloc[end_idx - 1])
        exit_fill = raw - slip
        exit_fee = fee_rate * units[ticker] * exit_fill
        exit_fees_total += exit_fee
        final += weight - entry_fees[ticker] + units[ticker] * (exit_fill - entry_fills[ticker]) - exit_fee
    curve[-1] = final
    full = np.concatenate(([initial], curve))
    peaks = np.maximum.accumulate(full)
    with np.errstate(divide="ignore", invalid="ignore"):
        dd = np.where(peaks > 0, (peaks - full) / peaks, 0.0)
    max_dd = float(np.max(dd)) if len(dd) else 0.0
    annualized = None
    if final > 0 and years > 0:
        try:
            annualized = float((final / initial) ** (1.0 / years) - 1.0)
        except OverflowError:
            annualized = None
    return {
        "label": "equal_weight_watchlist_buy_and_hold",
        "entry_ts": idx[start_idx].isoformat(),
        "exit_ts": (idx[end_idx - 1] + bar_delta).isoformat(),
        "entry_ref": 1.0,
        "entry": 1.0,
        "exit_ref": float(final / initial),
        "exit": float(final / initial),
        "size": 1.0,
        "fees": float(sum(entry_fees.values()) + exit_fees_total),
        "total_return": float(final / initial - 1.0),
        "annualized_return": annualized,
        "max_drawdown": max_dd,
        "exposure": 1.0,
        "bars": int(nb),
        "years": float(years),
    }


def _scan_random_control(
    ctx: dict[str, Any],
    trades: list[dict[str, Any]],
    start_idx: int,
    end_idx: int,
    actual_metrics: dict[str, Any],
    n_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Random-entry control matching scan trade count, ticker/side mix and hold bars."""
    frames = ctx["frames"]
    fee_rate = ctx["fee_rate"]
    slip = ctx["slip"]
    initial_equity = float(actual_metrics.get("initial_equity") or ctx["initial_equity"])
    n_trades = len(trades)
    description = (
        "Random entry bars drawn uniformly in the same window with the actual scan-ticker side mix "
        "and hold-bar multiset; close entry/exit after matched hold, same fees/slippage, 1x notional, "
        "compounded in entry-date order."
    )
    if n_trades == 0:
        return {
            "runs": int(n_runs),
            "seed": int(seed),
            "trade_count": 0,
            "method": description,
            "note": "no actual trades to match",
            "total_return": _dist_stats([], actual_metrics.get("total_return"), profitability_guard=True),
            "win_rate": _dist_stats([], actual_metrics.get("win_rate")),
            "profit_factor": _dist_stats([], actual_metrics.get("profit_factor")),
            "expectancy_R": _dist_stats([], actual_metrics.get("expectancy_R")),
            "max_drawdown": _dist_stats([], actual_metrics.get("max_drawdown")),
        }
    tickers = [str(t.get("scan_ticker") or ctx["tickers"][0]) for t in trades]
    sides = [t["side"] for t in trades]
    holds = [max(1, int(t["bars_held"])) for t in trades]
    rng = np.random.default_rng(int(seed))
    total_returns: list[float] = []
    win_rates: list[float] = []
    profit_factors: list[float | None] = []
    expectancies: list[float] = []
    drawdowns: list[float] = []
    positive_runs = 0
    for _ in range(int(n_runs)):
        perm = rng.permutation(n_trades)
        candidates: list[dict[str, Any]] = []
        for j in range(n_trades):
            k = int(perm[j])
            hold = holds[k]
            if end_idx - 1 - hold < start_idx:
                continue
            entry_bar = int(rng.integers(start_idx, end_idx - hold))
            exit_bar = entry_bar + hold
            candidates.append(
                {
                    "ticker": tickers[k],
                    "side": sides[k],
                    "entry_bar": entry_bar,
                    "exit_bar": exit_bar,
                }
            )
        candidates.sort(key=lambda x: x["entry_bar"])
        equity = initial_equity
        peak = equity
        max_dd = 0.0
        pnls: list[float] = []
        rs: list[float] = []
        for tr in candidates:
            ticker = tr["ticker"] if tr["ticker"] in frames else ctx["tickers"][0]
            close = frames[ticker]["close"].to_numpy(dtype=np.float64)
            sign = 1.0 if tr["side"] == "long" else -1.0
            e = int(tr["entry_bar"])
            x = min(len(close) - 1, int(tr["exit_bar"]))
            entry_fill = float(close[e]) + sign * slip
            exit_fill = float(close[x]) - sign * slip
            if equity <= 0 or entry_fill <= 0 or exit_fill <= 0:
                pnls.append(0.0)
                rs.append(0.0)
                continue
            size = equity / entry_fill
            fees = fee_rate * size * (entry_fill + exit_fill)
            pnl = sign * size * (exit_fill - entry_fill) - fees
            pnls.append(float(pnl))
            rs.append(float(pnl / equity) if equity > 0 else 0.0)
            equity += pnl
            peak = max(peak, equity)
            if peak > 0:
                max_dd = max(max_dd, (peak - equity) / peak)
        total_returns.append(float(equity / initial_equity - 1.0))
        if equity > initial_equity:
            positive_runs += 1
        win_rates.append(float(sum(1 for p in pnls if p > 0) / len(pnls)) if pnls else 0.0)
        profit_factors.append(_profit_factor(pnls))
        finite_rs = [r for r in rs if r is not None and np.isfinite(r)]
        expectancies.append(float(np.mean(finite_rs)) if finite_rs else 0.0)
        drawdowns.append(float(max_dd))
    pf_values = [p for p in profit_factors if p is not None]
    return {
        "runs": int(n_runs),
        "seed": int(seed),
        "trade_count": int(n_trades),
        "method": description,
        "positive_runs": int(positive_runs),
        "positive_run_rate": float(positive_runs / n_runs) if n_runs else None,
        "profit_factor_infinite_runs": int(sum(1 for p in profit_factors if p is None)),
        "total_return": _dist_stats(total_returns, actual_metrics.get("total_return"), profitability_guard=True),
        "win_rate": _dist_stats(win_rates, actual_metrics.get("win_rate")),
        "profit_factor": _dist_stats(pf_values, actual_metrics.get("profit_factor")),
        "expectancy_R": _dist_stats(expectancies, actual_metrics.get("expectancy_R")),
        "max_drawdown": _dist_stats(drawdowns, actual_metrics.get("max_drawdown")),
    }


def run_scan_analysis(
    frames: dict[str, pd.DataFrame],
    spec: dict[str, Any],
    data_meta: dict[str, Any] | None = None,
    random_runs: int = 200,
    seed: int = 20261229,
) -> dict[str, Any]:
    """Run scan-universe rotation backtest, benchmark, random control and splits."""
    ctx = prepare_scan_context(frames, spec)
    idx = ctx["index"]
    first_frame = frames[ctx["tickers"][0]]
    start_idx, end_idx = window_indices(first_frame, ctx["spec"])
    primary = _simulate_scan_context(ctx, start_idx, end_idx)
    metrics = primary["metrics"]
    trades = primary["trades"]
    benchmark = _scan_buy_hold(ctx, start_idx, end_idx)
    random_control = _scan_random_control(
        ctx, trades, start_idx, end_idx, metrics, n_runs=random_runs, seed=seed
    )
    window_start = idx[start_idx]
    window_end = idx[end_idx - 1] + ctx["bar_delta"]
    split_time = window_start + 0.7 * (window_end - window_start)
    split_time = split_time.floor(getattr(idx, "unit", "ns") or "ns")
    split_idx = int(idx.searchsorted(split_time, side="left"))
    split_idx = max(start_idx + 1, min(end_idx - 1, split_idx))
    is_res = _simulate_scan_context(ctx, start_idx, split_idx)
    oos_res = _simulate_scan_context(ctx, split_idx, end_idx)
    walk_forward = {
        "split_fraction": 0.7,
        "split_time": idx[split_idx].isoformat(),
        "in_sample": {
            "start": idx[start_idx].isoformat(),
            "end": idx[split_idx].isoformat(),
            "bars": int(split_idx - start_idx),
            "metrics": is_res["metrics"],
            "benchmark": _scan_buy_hold(ctx, start_idx, split_idx),
            "trades": is_res["trades"],
        },
        "out_of_sample": {
            "start": idx[split_idx].isoformat(),
            "end": (idx[end_idx - 1] + ctx["bar_delta"]).isoformat(),
            "bars": int(end_idx - split_idx),
            "metrics": oos_res["metrics"],
            "benchmark": _scan_buy_hold(ctx, split_idx, end_idx),
            "trades": oos_res["trades"],
        },
    }
    yearly: list[dict[str, Any]] = []
    first_year = int(idx[start_idx].year)
    last_year = int(idx[end_idx - 1].year)
    for year in range(first_year, last_year + 1):
        y_start_ts = pd.Timestamp(year=year, month=1, day=1, tz="UTC")
        y_end_ts = pd.Timestamp(year=year + 1, month=1, day=1, tz="UTC")
        ys = max(start_idx, int(idx.searchsorted(y_start_ts, side="left")))
        ye = min(end_idx, int(idx.searchsorted(y_end_ts, side="left")))
        if ye <= ys:
            continue
        y_res = _simulate_scan_context(ctx, ys, ye)
        yearly.append(
            {
                "year": year,
                "start": idx[ys].isoformat(),
                "end": (idx[ye - 1] + ctx["bar_delta"]).isoformat(),
                "bars": int(ye - ys),
                "metrics": y_res["metrics"],
                "benchmark": _scan_buy_hold(ctx, ys, ye),
            }
        )
    return {
        "context": {
            "start_idx": int(start_idx),
            "end_idx": int(end_idx),
            "bars": int(end_idx - start_idx),
            "timeframe": ctx["spec"]["timeframe"],
            "bar_hours": ctx["bar_hours"],
            "entry_timing": ctx["spec"]["entry_timing"],
            "side": ctx["side"],
            "watchlist": ctx["tickers"],
            "scan_universe": spec.get("scan_universe"),
        },
        "metrics": metrics,
        "trades": trades,
        "benchmark": benchmark,
        "random_control": random_control,
        "walk_forward": walk_forward,
        "yearly": yearly,
    }
