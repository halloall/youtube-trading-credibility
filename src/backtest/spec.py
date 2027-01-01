"""YAML strategy spec loader and validator for the general backtest engine."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from . import defaults as dflt
from .instruments import resolve_instrument, symbol_label_issue


class SpecError(ValueError):
    """Raised when a strategy spec is missing a field or has an invalid value."""


ALLOWED_VENUES = ("binance_btc", "yahoo", "nasdaq_intraday")
ALLOWED_TIMEFRAMES = ("5m", "15m", "1h", "4h", "1d", "weekly", "monthly")
ALLOWED_SIDES = ("long", "short", "both")
ALLOWED_ENTRY_TIMINGS = ("next_open", "close_of_bar", "open_of_bar")
ALLOWED_ENTRY_BLOCKS = (
    "always",
    "htf_ema",
    "adx",
    "stoch_rsi_cross",
    "outside_bar",
    "body_multiple",
    "close_beyond_prev_extreme",
    "macd_triple_divergence",
    "qullamaggie_breakout",
    "ma_cross",
    "price_vs_ma",
    "rsi_threshold",
    "rsi_cross",
    "ema_ribbon",
    "ema_filter",
    "support_resistance",
    "breakout",
    "pullback",
    "price_action",
    "calendar_entry",
    "futures_expiration_entry",
    "trendline",
    "order_block",
    "range_midpoint",
    "pullback_depth",
    "large_down_day_volume",
    "volume_support_resistance",
    "macd_cross",
    "prev_close_break",
    "ema_vs_past",
    "rolling_vwap_discount",
    "demarker",
    "close_lowest",
    "williams_r",
    "bollinger_breakout",
    "keltner_breakout",
    "zscore",
    "momentum_cross",
    "weekday_pullback",
    "opening_range_breakout",
    "linreg_hook",
    "pair_flip",
    "vix_term_entry",
    "fomc_entry",
    "hma_trend",
    "macd_hist_hook",
    "rsi_divergence",
    "sequential_legs",
    "fair_value_gap",
    "range_band_ibs",
    "opex_week_entry",
    "opex_day_entry",
    "month_flow_schedule",
    "open_gap_below",
    "weekday_filter",
    "aux_asset_down",
    "psar",
    "body_majority",
    "consecutive_lower_closes",
    "close_above_prev_close",
    "choppiness",
    "session_vwap_reversion",
    "last_hour_extreme_entry",
    "efficiency_ratio",
    "noise_band",
    "entry_time_window",
    "wedge_breakout",
    "order_block_retest",
    "absolute_price_entry",
)
ALLOWED_EXIT_BLOCKS = (
    "close_in_profit",
    "qullamaggie_manage",
    "ema_exit",
    "time_exit",
    "calendar_exit",
    "futures_expiration_exit",
    "rsi_exit",
    "macd_cross_exit",
    "ma_cross_exit",
    "prev_high_exit",
    "prev_low_exit",
    "prev_close_exit",
    "williams_r_exit",
    "bollinger_exit",
    "typical_price_exit",
    "zscore_exit",
    "session_end_exit",
    "pair_flip_exit",
    "vix_term_exit",
    "time_of_day_exit",
    "fpo_exit",
    "hma_exit",
    "macd_hist_hook_exit",
    "rsi_divergence_exit",
    "sequential_legs_exit",
    "next_open_exit",
    "same_bar_close_exit",
    "opex_day_exit",
    "month_flow_exit",
    "close_vs_ma_exit",
    "rolling_close_highest_exit",
    "psar_exit",
    "session_vwap_exit",
)
ALLOWED_RULE_SOURCES = ("quoted", "inferred", "mixed")
ALLOWED_BLOCKERS = ("rule", "data", "both", "indicator")
ALLOWED_STOP_BLOCKS = (
    "signal_bar_extreme",
    "signal_bar_extreme_atr",
    "prev_bar_extreme_atr",
    "pair_none",
    "sequence_none",
    "none",
    "percent_from_entry",
    "swing_trail",
    "entry_minus_atr",
    "atr_trail",
    "parabolic_sar",
    "wedge_structural_stop",
    "absolute_price_stop",
    "order_block_low_stop",
)
ALLOWED_TARGET_BLOCKS = (
    "none",
    "r_ladder",
    "swing_level",
    "percent_target",
    "range_midpoint",
    "measured_move",
    "absolute_price_target",
    "order_block_r_target",
)
ALLOWED_LEVERAGE_MODES = ("spot_1x", "no_leverage")
ALLOWED_ATR_METHODS = ("sma", "wilder")
ALLOWED_SCAN_WATCHLISTS = ("sp500", "nasdaq100", "stored_daily", "stored_crypto_daily")
ALLOWED_SCAN_RANKS = ("none", "daily_return", "return", "momentum")
ALLOWED_SCAN_REBALANCE = ("daily", "weekly", "monthly", "every_n_bars")
CLAIM_ID_RE = re.compile(r"^[a-f0-9]{16}$")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_timestamp(value: Any, field: str) -> pd.Timestamp:
    try:
        ts = pd.Timestamp(value)
    except Exception as exc:  # pragma: no cover - pandas error wording varies
        raise SpecError(f"{field} must be an ISO timestamp/date") from exc
    if ts is pd.NaT:
        raise SpecError(f"{field} must be a valid timestamp")
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    return ts


def _require(cond: bool, message: str) -> None:
    if not cond:
        raise SpecError(message)


def _require_block_basis(block: dict[str, Any], prefix: str) -> None:
    basis = block.get("basis")
    _require(
        isinstance(basis, str) and bool(basis.strip()) and "\n" not in basis,
        f"{prefix}.basis is required and must be a non-empty one-line string",
    )


def _validate_calendar_block(block: dict[str, Any], prefix: str) -> None:
    month = block.get("month")
    rule = block.get("rule")
    _require(
        rule in (
            "nth_weekday",
            "day_before_nth_weekday",
            "nth_trading_day",
            "nth_last_trading_day",
            "first_trading_day_after",
        ),
        f"{prefix}.rule is invalid",
    )
    month_any = month == "any"
    _require(month_any or (_is_int(month) and 1 <= month <= 12), f"{prefix}.month must be 1..12 or 'any'")
    if month_any:
        _require(
            rule in ("nth_trading_day", "nth_last_trading_day", "day_before_nth_weekday"),
            f"{prefix}.month 'any' supports only nth_trading_day, nth_last_trading_day or day_before_nth_weekday",
        )
    if rule in ("nth_weekday", "day_before_nth_weekday"):
        _require(_is_int(block.get("nth")) and 1 <= block.get("nth", 0) <= 5, f"{prefix}.nth must be 1..5")
        _require(
            _is_int(block.get("weekday")) and 0 <= block.get("weekday", -1) <= 6,
            f"{prefix}.weekday must be 0..6 (0=Monday)",
        )
    elif rule in ("nth_trading_day", "nth_last_trading_day"):
        _require(
            _is_int(block.get("nth")) and 1 <= block.get("nth", 0) <= dflt.MONTH_TRADING_DAY_MAX,
            f"{prefix}.nth must be 1..{dflt.MONTH_TRADING_DAY_MAX}",
        )
    else:
        _require(
            _is_int(block.get("day")) and 1 <= block.get("day", 0) <= 31,
            f"{prefix}.day must be 1..31",
        )


def _validate_nested_block(block: dict[str, Any], prefix: str, group: str) -> None:
    _require(isinstance(block, dict), f"{prefix} must be a mapping")
    assert isinstance(block, dict)
    kind = block.get("block")
    if group == "entry":
        _require(
            kind in ("futures_expiration_entry", "calendar_entry", "after_previous_exit"),
            f"{prefix}.block is invalid: {kind!r}",
        )
    else:
        _require(
            kind in ("futures_expiration_exit", "calendar_exit", "time_exit"),
            f"{prefix}.block is invalid: {kind!r}",
        )
    if kind in ("futures_expiration_entry", "futures_expiration_exit"):
        _validate_futures_expiration_block(block, prefix)
    elif kind in ("calendar_entry", "calendar_exit"):
        _validate_calendar_block(block, prefix)
    elif kind == "time_exit":
        bars = block.get("bars")
        _require(
            _is_int(bars) and 1 <= bars <= dflt.SEQUENTIAL_TIME_EXIT_MAX_BARS,
            f"{prefix}.bars must be an integer 1..{dflt.SEQUENTIAL_TIME_EXIT_MAX_BARS}",
        )


def _validate_hma_block(block: dict[str, Any], prefix: str) -> None:
    _require(
        _is_int(block.get("period")) and block.get("period") >= dflt.HMA_MIN_PERIOD,
        f"{prefix}.period must be an integer >= {dflt.HMA_MIN_PERIOD}",
    )
    _require(
        block.get("relation") in ("above", "below", "rising", "falling"),
        f"{prefix}.relation must be above, below, rising or falling",
    )


def _validate_macd_hook_block(block: dict[str, Any], prefix: str) -> None:
    fast = block.get("fast")
    slow = block.get("slow")
    signal = block.get("signal")
    _require(_is_int(fast) and fast >= 1, f"{prefix}.fast must be a positive integer")
    _require(_is_int(slow) and slow > fast, f"{prefix}.slow must be an integer greater than fast")
    _require(_is_int(signal) and signal >= 1, f"{prefix}.signal must be a positive integer")
    pb = block.get("pullback_bars")
    _require(
        _is_int(pb) and pb >= dflt.MACD_HOOK_MIN_PULLBACK_BARS,
        f"{prefix}.pullback_bars must be an integer >= {dflt.MACD_HOOK_MIN_PULLBACK_BARS}",
    )
    _require(block.get("direction", "auto") in ("bullish", "bearish", "auto"), f"{prefix}.direction is invalid")
    _require(
        block.get("line_side", "any") in ("above_zero", "below_zero", "any"),
        f"{prefix}.line_side must be above_zero, below_zero or any",
    )


def _validate_rsi_divergence_block(block: dict[str, Any], prefix: str) -> None:
    _require(_is_int(block.get("rsi_period")) and block.get("rsi_period") >= 2, f"{prefix}.rsi_period must be >= 2")
    _require(
        _is_int(block.get("lookback")) and block.get("lookback") >= dflt.RSI_DIVERGENCE_MIN_LOOKBACK,
        f"{prefix}.lookback must be an integer >= {dflt.RSI_DIVERGENCE_MIN_LOOKBACK}",
    )
    _require(block.get("direction", "auto") in ("bullish", "bearish", "auto"), f"{prefix}.direction is invalid")


def _validate_futures_expiration_block(block: dict[str, Any], prefix: str) -> None:
    _require(block.get("exchange", "WTI") in ("WTI", "CL"), f"{prefix}.exchange must be WTI")
    offset = block.get("offset")
    _require(_is_int(offset) and -10 <= offset <= 10, f"{prefix}.offset must be an integer -10..10")


def validate_spec(spec: Any) -> dict[str, Any]:
    """Validate a spec dict and return it with defaults filled in.

    Raises SpecError with a concrete field message on the first problem.
    """
    _require(isinstance(spec, dict), "spec must be a YAML mapping")
    assert isinstance(spec, dict)

    claim_id = spec.get("claim_id")
    _require(isinstance(claim_id, str) and bool(CLAIM_ID_RE.match(claim_id)), "claim_id must be 16 lowercase hex characters")
    channel = spec.get("channel")
    _require(isinstance(channel, str) and bool(channel.strip()), "channel is required and must be a non-empty string")
    rule_source = spec.get("rule_source")
    _require(
        rule_source in ALLOWED_RULE_SOURCES,
        f"rule_source must be one of {ALLOWED_RULE_SOURCES}",
    )
    if "direction_source" in spec:
        _require(
            spec.get("direction_source") in ("quoted", "inferred"),
            "direction_source must be 'quoted' or 'inferred'",
        )
    if "interpretation" in spec or "defaults" in spec:
        interpretation = spec.get("interpretation")
        _require(
            interpretation in ("default", "literal"),
            "interpretation must be 'default' or 'literal'",
        )
        if interpretation == "default":
            defaults = spec.get("defaults")
            _require(
                isinstance(defaults, dict) and len(defaults) > 0,
                "default interpretation spec must have a non-empty defaults map",
            )
            assert isinstance(defaults, dict)
            for key, value in defaults.items():
                _require(isinstance(key, str) and bool(key.strip()), "defaults keys must be non-empty strings")
                if isinstance(value, list):
                    _require(len(value) > 0, f"defaults.{key} must not be an empty list")
                else:
                    _require(value is not None, f"defaults.{key} must not be null")
        else:
            _require("defaults" not in spec, "literal interpretation must not have a defaults map")

    status = spec.get("status", "ready")
    _require(status in ("ready", "blocked", "no_signal"), "status must be 'ready', 'blocked' or 'no_signal'")
    if status == "no_signal":
        sc = spec.get("signal_count")
        _require(_is_int(sc) and sc >= 0, "no_signal spec must have a non-negative integer signal_count")
    if status == "blocked":
        reason = spec.get("blocked_reason")
        _require(isinstance(reason, str) and bool(reason.strip()), "blocked spec must have a non-empty blocked_reason")
        blocker = spec.get("blocker")
        if blocker is not None:
            _require(blocker in ALLOWED_BLOCKERS, f"blocker must be one of {ALLOWED_BLOCKERS}")
            if blocker in ("data", "both"):
                needed = spec.get("needed_data")
                ok_str = isinstance(needed, str) and bool(needed.strip())
                ok_list = isinstance(needed, list) and len(needed) > 0 and all(isinstance(x, str) and x.strip() for x in needed)
                _require(ok_str or ok_list, "data-blocked spec must list needed_data (series and window)")
        out = dict(spec)
        out["status"] = "blocked"
        out["rule_source"] = rule_source
        return out

    label_issue = symbol_label_issue(spec.get("asset") if isinstance(spec.get("asset"), str) else None)
    _require(label_issue is None, str(label_issue))

    for field in ("asset", "venue", "timeframe", "side", "data", "entry", "exit", "stop", "target", "sizing", "costs"):
        _require(field in spec, f"missing required field: {field}")

    asset = spec["asset"]
    _require(isinstance(asset, str) and bool(asset.strip()), "asset must be a non-empty string")
    venue = spec["venue"]
    _require(venue in ALLOWED_VENUES, f"venue must be one of {ALLOWED_VENUES}")
    timeframe = spec["timeframe"]
    _require(timeframe in ALLOWED_TIMEFRAMES, f"unsupported timeframe: {timeframe!r}")
    if venue == "yahoo":
        _require(timeframe in ("1d", "weekly", "monthly"), "yahoo venue supports only '1d', 'weekly' or 'monthly' data")
    if venue == "binance_btc":
        _require(asset.upper() in ("BTC-USD", "BTCUSDT", "BTC"), "binance_btc venue requires asset BTC-USD")

    side = spec["side"]
    _require(side in ALLOWED_SIDES, f"side must be one of {ALLOWED_SIDES}")
    entry_timing = spec.get("entry_timing", "next_open")
    _require(entry_timing in ALLOWED_ENTRY_TIMINGS, f"entry_timing must be one of {ALLOWED_ENTRY_TIMINGS}")

    data = spec["data"]
    _require(isinstance(data, dict), "data must be a mapping")
    assert isinstance(data, dict)
    _require("start" in data, "data.start is required")
    start = _parse_timestamp(data["start"], "data.start")
    end_raw = data.get("end")
    end = None if end_raw is None else _parse_timestamp(end_raw, "data.end")
    _require(end is None or start < end, "data.start must be earlier than data.end")

    entry = spec["entry"]
    _require(isinstance(entry, list) and len(entry) > 0, "entry must be a non-empty list of blocks")
    for idx, block in enumerate(entry):
        prefix = f"entry[{idx}]"
        _require(isinstance(block, dict), f"{prefix} must be a mapping")
        assert isinstance(block, dict)
        kind = block.get("block")
        _require(kind in ALLOWED_ENTRY_BLOCKS, f"{prefix} has unknown entry block: {kind!r}")
        _require_block_basis(block, prefix)
        if kind == "calendar_entry":
            _validate_calendar_block(block, prefix)
            continue
        if kind == "futures_expiration_entry":
            _validate_futures_expiration_block(block, prefix)
            continue
        if kind == "htf_ema":
            htf_tf = block.get("timeframe", "4h")
            _require(htf_tf in ALLOWED_TIMEFRAMES, f"{prefix}.timeframe is unsupported")
            _require(htf_tf != timeframe, f"{prefix}.timeframe must be higher than the chart timeframe")
            period = block.get("period", 200)
            _require(_is_int(period) and period > 0, f"{prefix}.period must be a positive integer")
            relation = block.get("relation", "auto")
            _require(relation in ("above", "below", "auto"), f"{prefix}.relation must be above, below or auto")
        elif kind == "adx":
            period = block.get("period", 14)
            _require(_is_int(period) and period >= 2, f"{prefix}.period must be an integer >= 2")
            _require(block.get("op") in (">", ">=", "<", "<="), f"{prefix}.op must be >, >=, < or <=")
            _require(_is_number(block.get("value")), f"{prefix}.value must be a number")
        elif kind == "stoch_rsi_cross":
            for pname in ("rsi_period", "stoch_period"):
                val = block.get(pname, 14)
                _require(_is_int(val) and val >= 2, f"{prefix}.{pname} must be an integer >= 2")
            for pname in ("k_period", "d_period"):
                val = block.get(pname, 3)
                _require(_is_int(val) and val >= 1, f"{prefix}.{pname} must be a positive integer")
            oversold = block.get("oversold", 20)
            _require(_is_number(oversold) and 0 < oversold < 50, f"{prefix}.oversold must be between 0 and 50")
            direction = block.get("direction", "auto")
            _require(direction in ("bullish", "bearish", "auto"), f"{prefix}.direction must be bullish, bearish or auto")
        elif kind == "body_multiple":
            multiple = block.get("multiple")
            _require(_is_number(multiple) and multiple > 0, f"{prefix}.multiple must be a positive number")
        elif kind == "close_beyond_prev_extreme":
            mode = block.get("mode", "reversal")
            _require(mode == "reversal", f"{prefix}.mode must be 'reversal'")
        elif kind == "keltner_breakout":
            _require(_is_int(block.get("period")) and block.get("period") >= 2, f"{prefix}.period must be an integer >= 2")
            _require(_is_number(block.get("atr_mult")) and float(block.get("atr_mult")) > 0, f"{prefix}.atr_mult must be a positive number")
            _require(block.get("relation", "auto") in ("above_upper", "below_lower", "auto"), f"{prefix}.relation is invalid")
            _require(block.get("atr_method", "sma") in ALLOWED_ATR_METHODS, f"{prefix}.atr_method must be sma or wilder")
        elif kind == "fair_value_gap":
            wait_bars = block.get("wait_bars")
            _require(_is_int(wait_bars) and 1 <= wait_bars <= 250, f"{prefix}.wait_bars must be an integer 1..250")
        elif kind == "range_band_ibs":
            _require(_is_int(block.get("high_lookback")) and block.get("high_lookback") >= 2, f"{prefix}.high_lookback must be an integer >= 2")
            _require(_is_int(block.get("range_lookback")) and block.get("range_lookback") >= 2, f"{prefix}.range_lookback must be an integer >= 2")
            _require(_is_number(block.get("range_mult")) and float(block.get("range_mult")) > 0, f"{prefix}.range_mult must be a positive number")
            ibs_max = block.get("ibs_max")
            _require(_is_number(ibs_max) and 0 < float(ibs_max) < 1, f"{prefix}.ibs_max must be between 0 and 1")
        elif kind == "open_gap_below":
            lookback = block.get("lookback", 2)
            _require(_is_int(lookback) and lookback >= 1, f"{prefix}.lookback must be a positive integer")
            pct = block.get("pct")
            _require(_is_number(pct) and 0 < float(pct) < 100, f"{prefix}.pct must be between 0 and 100")
        elif kind == "weekday_filter":
            weekday = block.get("weekday", 4)
            _require(_is_int(weekday) and 0 <= weekday <= 6, f"{prefix}.weekday must be an integer 0..6 (Monday=0)")
            _require(block.get("op", "is_not") in ("is", "is_not"), f"{prefix}.op must be is or is_not")
        elif kind == "aux_asset_down":
            _require(isinstance(block.get("asset"), str) and bool(str(block.get("asset")).strip()), f"{prefix}.asset is required")
            lookback = block.get("lookback", 1)
            _require(_is_int(lookback) and lookback >= 1, f"{prefix}.lookback must be a positive integer")
        elif kind == "psar":
            step = block.get("step", dflt.PARABOLIC_SAR_STEP)
            max_step = block.get("max_step", dflt.PARABOLIC_SAR_MAX_STEP)
            _require(_is_number(step) and 0 < float(step) <= 1, f"{prefix}.step must be in (0, 1]")
            _require(_is_number(max_step) and float(step) <= float(max_step) <= 1, f"{prefix}.max_step must be in [step, 1]")
            _require(block.get("relation", "auto") in ("above", "below", "auto"), f"{prefix}.relation is invalid")
        elif kind == "body_majority":
            _require(block.get("ma_type", "ema") in ("sma", "ema"), f"{prefix}.ma_type must be sma or ema")
            _require(_is_int(block.get("period")) and block.get("period") >= 1, f"{prefix}.period must be a positive integer")
            _require(block.get("relation", "auto") in ("above", "below", "auto"), f"{prefix}.relation is invalid")
        elif kind == "consecutive_lower_closes":
            count = block.get("count")
            _require(_is_int(count) and 1 <= count <= 250, f"{prefix}.count must be an integer 1..250")
            if "weekday" in block:
                weekday = block.get("weekday")
                _require(
                    _is_int(weekday) and 0 <= weekday <= 6,
                    f"{prefix}.weekday must be an integer 0..6 (Monday=0)",
                )
        elif kind == "close_above_prev_close":
            pass
        elif kind == "choppiness":
            period = block.get("period")
            _require(_is_int(period) and period >= 2, f"{prefix}.period must be an integer >= 2")
            _require(block.get("op") in (">", ">=", "<", "<="), f"{prefix}.op must be >, >=, < or <=")
            value = block.get("value")
            _require(_is_number(value) and 0 < float(value) < 100, f"{prefix}.value must be between 0 and 100")
        elif kind == "session_vwap_reversion":
            _require(timeframe in ("5m", "15m", "1h"), f"{prefix}.session_vwap_reversion requires an intraday timeframe")
            start_time = block.get("start_time_et")
            end_time = block.get("end_time_et")
            _require(
                isinstance(start_time, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", start_time) is not None,
                f"{prefix}.start_time_et must be HH:MM (24-hour New York time)",
            )
            _require(
                isinstance(end_time, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", end_time) is not None,
                f"{prefix}.end_time_et must be HH:MM (24-hour New York time)",
            )
            _require(str(start_time) < str(end_time), f"{prefix}.start_time_et must be earlier than end_time_et")
            for pname, lower, upper in (
                ("vwap_discount_pct", 0.0, 100.0),
                ("range_position_max", 0.0, 1.0),
                ("earlier_vwap_max_pct", 0.0, 1000.0),
            ):
                _require(pname in block, f"{prefix}.{pname} is required")
                val = block.get(pname)
                _require(
                    _is_number(val) and lower < float(val) <= upper,
                    f"{prefix}.{pname} must be in ({lower}, {upper}]",
                )
            if "range_position_max" in block and _is_number(block.get("range_position_max")):
                _require(float(block.get("range_position_max")) <= 1.0, f"{prefix}.range_position_max must be <= 1")
        elif kind == "last_hour_extreme_entry":
            _require(timeframe in ("5m", "15m", "1h"), f"{prefix}.last_hour_extreme_entry requires an intraday timeframe")
        elif kind in ("opex_week_entry", "opex_day_entry"):
            pass
        elif kind == "month_flow_schedule":
            for pname in ("long_entry_nth_last", "short_entry_nth", "long_exit_nth_last"):
                val = block.get(pname)
                _require(_is_int(val) and 1 <= val <= dflt.MONTH_TRADING_DAY_MAX, f"{prefix}.{pname} must be an integer 1..{dflt.MONTH_TRADING_DAY_MAX}")
            hold = block.get("short_hold_bars")
            _require(_is_int(hold) and 1 <= hold <= 250, f"{prefix}.short_hold_bars must be an integer 1..250")
        elif kind in ("ma_cross", "price_vs_ma", "rsi_threshold", "rsi_cross", "ema_ribbon", "ema_filter", "support_resistance", "breakout", "efficiency_ratio", "noise_band", "entry_time_window", "pullback", "price_action", "ema_vs_past", "rolling_vwap_discount", "demarker", "close_lowest", "williams_r", "bollinger_breakout", "zscore", "momentum_cross", "weekday_pullback", "opening_range_breakout", "linreg_hook", "pair_flip", "vix_term_entry", "fomc_entry"):
            if kind == "ma_cross":
                _require(block.get("ma_type", "sma") in ("sma", "ema"), f"{prefix}.ma_type must be sma or ema")
                fast = block.get("fast_period")
                slow = block.get("slow_period")
                _require(_is_int(fast) and fast >= 1, f"{prefix}.fast_period must be a positive integer")
                _require(_is_int(slow) and slow > fast, f"{prefix}.slow_period must be greater than fast_period")
                _require(block.get("direction", "auto") in ("bullish", "bearish", "auto"), f"{prefix}.direction must be bullish, bearish or auto")
            elif kind == "price_vs_ma":
                _require(block.get("ma_type", "sma") in ("sma", "ema"), f"{prefix}.ma_type must be sma or ema")
                _require(_is_int(block.get("period")) and block.get("period") >= 1, f"{prefix}.period must be a positive integer")
                _require(block.get("relation", "auto") in ("above", "below", "cross_above", "cross_below", "auto"), f"{prefix}.relation is invalid")
                offset = block.get("offset", 0)
                _require(_is_int(offset) and 0 <= offset <= 20, f"{prefix}.offset must be an integer 0..20")
            elif kind == "rsi_threshold":
                _require(_is_int(block.get("period")) and block.get("period") >= 2, f"{prefix}.period must be >= 2")
                _require(block.get("op") in (">", ">=", "<", "<="), f"{prefix}.op must be >, >=, < or <=")
                _require(_is_number(block.get("value")) and 0 < float(block.get("value")) < 100, f"{prefix}.value must be between 0 and 100")
                if "short_op" in block:
                    _require(block.get("short_op") in (">", ">=", "<", "<="), f"{prefix}.short_op must be >, >=, < or <=")
                if "short_value" in block:
                    _require(_is_number(block.get("short_value")) and 0 < float(block.get("short_value")) < 100, f"{prefix}.short_value must be between 0 and 100")
            elif kind == "rsi_cross":
                _require(_is_int(block.get("period")) and block.get("period") >= 2, f"{prefix}.period must be >= 2")
                _require(_is_number(block.get("level")) and 0 < float(block.get("level")) < 100, f"{prefix}.level must be between 0 and 100")
                _require(block.get("direction", "auto") in ("bullish", "bearish", "auto"), f"{prefix}.direction must be bullish, bearish or auto")
            elif kind == "ema_ribbon":
                periods = block.get("periods")
                _require(isinstance(periods, list) and len(periods) >= 2, f"{prefix}.periods must be a list of at least two integers")
                _require(all(_is_int(x) and x >= 1 for x in periods), f"{prefix}.periods must be positive integers")
                _require(all(a < b for a, b in zip(periods, periods[1:])), f"{prefix}.periods must be strictly increasing")
                _require(block.get("direction", "auto") in ("bullish", "bearish", "auto"), f"{prefix}.direction must be bullish, bearish or auto")
            elif kind == "ema_filter":
                _require(_is_int(block.get("period")) and block.get("period") >= 1, f"{prefix}.period must be a positive integer")
                _require(block.get("relation", "auto") in ("above", "below", "cross_above", "cross_below", "auto"), f"{prefix}.relation is invalid")
            elif kind == "support_resistance":
                _require(_is_int(block.get("lookback")) and block.get("lookback") >= 2, f"{prefix}.lookback must be >= 2")
                _require(block.get("level", "auto") in ("support", "resistance", "high", "low", "auto"), f"{prefix}.level is invalid")
                _require(block.get("mode", "auto") in ("breakout", "bounce", "auto"), f"{prefix}.mode must be breakout, bounce or auto")
                for pname in ("pivot_left", "pivot_right"):
                    if pname in block:
                        _require(_is_int(block.get(pname)) and block.get(pname) >= 1, f"{prefix}.{pname} must be a positive integer")
            elif kind == "breakout":
                _require(_is_int(block.get("lookback")) and block.get("lookback") >= 1, f"{prefix}.lookback must be a positive integer")
                _require(block.get("level", "auto") in ("high", "low", "auto"), f"{prefix}.level must be high, low or auto")
                _require(isinstance(block.get("require_cross", True), bool), f"{prefix}.require_cross must be true or false")
            elif kind == "efficiency_ratio":
                _require(_is_int(block.get("period", 20)) and block.get("period", 20) >= 2, f"{prefix}.period must be an integer >= 2")
                _require(block.get("op") in (">", ">=", "<", "<="), f"{prefix}.op must be >, >=, < or <=")
                _require(_is_number(block.get("value")) and 0 <= float(block.get("value")) <= 1, f"{prefix}.value must be between 0 and 1")
            elif kind == "noise_band":
                _require(_is_int(block.get("sessions", 14)) and block.get("sessions", 14) >= 1, f"{prefix}.sessions must be a positive integer")
                for tname, tdefault in (("open_time_et", "09:30"), ("close_time_et", "16:00")):
                    tval = block.get(tname, tdefault)
                    _require(isinstance(tval, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", tval) is not None, f"{prefix}.{tname} must be HH:MM")
                open_t = block.get("open_time_et", "09:30")
                close_t = block.get("close_time_et", "16:00")
                open_h, open_m = [int(x) for x in open_t.split(":")]
                close_h, close_m = [int(x) for x in close_t.split(":")]
                _require(open_h * 60 + open_m < close_h * 60 + close_m, f"{prefix}.open_time_et must be before close_time_et")
                _require(block.get("relation", "auto") in ("above_upper", "below_lower", "auto"), f"{prefix}.relation is invalid")
            elif kind == "entry_time_window":
                for tname, tdefault in (("start_time_et", "09:40"), ("end_time_et", "15:00")):
                    tval = block.get(tname, tdefault)
                    _require(isinstance(tval, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", tval) is not None, f"{prefix}.{tname} must be HH:MM")
                start_t = block.get("start_time_et", "09:40")
                end_t = block.get("end_time_et", "15:00")
                start_h, start_m = [int(x) for x in start_t.split(":")]
                end_h, end_m = [int(x) for x in end_t.split(":")]
                _require(start_h * 60 + start_m < end_h * 60 + end_m, f"{prefix}.start_time_et must be before end_time_et")
            elif kind == "pullback":
                _require(block.get("target", "ma") in ("ma", "level"), f"{prefix}.target must be ma or level")
                _require(block.get("ma_type", "sma") in ("sma", "ema"), f"{prefix}.ma_type must be sma or ema")
                _require(_is_int(block.get("ma_period", 20)) and block.get("ma_period", 20) >= 1, f"{prefix}.ma_period must be a positive integer")
                _require(_is_int(block.get("lookback", 20)) and block.get("lookback", 20) >= 2, f"{prefix}.lookback must be >= 2")
                _require(block.get("level", "auto") in ("support", "resistance", "auto"), f"{prefix}.level is invalid")
            elif kind == "price_action":
                _require(block.get("pattern", "close_beyond_range") in ("engulfing", "close_beyond_range"), f"{prefix}.pattern must be engulfing or close_beyond_range")
                if "prev_color" in block:
                    _require(block.get("prev_color") in ("green", "red"), f"{prefix}.prev_color must be green or red")
            elif kind == "ema_vs_past":
                _require(_is_int(block.get("period")) and block.get("period") >= 1, f"{prefix}.period must be a positive integer")
                _require(_is_int(block.get("lookback")) and block.get("lookback") >= 1, f"{prefix}.lookback must be a positive integer")
                _require(block.get("relation", "auto") in ("above", "below", "auto"), f"{prefix}.relation is invalid")
            elif kind == "rolling_vwap_discount":
                _require(_is_int(block.get("period")) and block.get("period") >= 2, f"{prefix}.period must be >= 2")
                _require(_is_number(block.get("pct")) and 0 <= float(block.get("pct")) < 100, f"{prefix}.pct must be in [0, 100)")
                _require(block.get("relation", "below") in ("above", "below"), f"{prefix}.relation must be above or below")
            elif kind == "demarker":
                _require(_is_int(block.get("period")) and block.get("period") >= 2, f"{prefix}.period must be >= 2")
                _require(block.get("op") in (">", ">=", "<", "<="), f"{prefix}.op must be >, >=, < or <=")
                _require(_is_number(block.get("value")) and 0 < float(block.get("value")) < 100, f"{prefix}.value must be between 0 and 100")
            elif kind == "close_lowest":
                _require(_is_int(block.get("lookback")) and block.get("lookback") >= 2, f"{prefix}.lookback must be >= 2")
            elif kind == "williams_r":
                _require(_is_int(block.get("period", 14)) and block.get("period", 14) >= 2, f"{prefix}.period must be >= 2")
                _require(block.get("op") in (">", ">=", "<", "<="), f"{prefix}.op must be >, >=, < or <=")
                _require(_is_number(block.get("value")) and -100 <= float(block.get("value")) <= 0, f"{prefix}.value must be between -100 and 0")
            elif kind == "bollinger_breakout":
                _require(_is_int(block.get("period", 20)) and block.get("period", 20) >= 2, f"{prefix}.period must be >= 2")
                _require(_is_number(block.get("mult", 2.0)) and float(block.get("mult", 2.0)) > 0, f"{prefix}.mult must be positive")
                _require(block.get("relation", "auto") in ("above_upper", "below_lower", "auto"), f"{prefix}.relation is invalid")
            elif kind == "zscore":
                _require(_is_int(block.get("period", 20)) and block.get("period", 20) >= 2, f"{prefix}.period must be >= 2")
                _require(block.get("op") in (">", ">=", "<", "<="), f"{prefix}.op must be >, >=, < or <=")
                _require(_is_number(block.get("value")), f"{prefix}.value must be a number")
            elif kind == "momentum_cross":
                _require(_is_int(block.get("lookback", 10)) and block.get("lookback", 10) >= 1, f"{prefix}.lookback must be a positive integer")
                _require(_is_number(block.get("value", 0.0)), f"{prefix}.value must be a number")
                _require(block.get("direction", "auto") in ("bullish", "bearish", "auto"), f"{prefix}.direction is invalid")
            elif kind == "weekday_pullback":
                _require(_is_int(block.get("weekday", 0)) and 0 <= block.get("weekday", 0) <= 6, f"{prefix}.weekday must be 0..6")
            elif kind == "opening_range_breakout":
                _require(timeframe != "1d", f"{prefix}.opening_range_breakout requires an intraday timeframe")
                _require(_is_int(block.get("bars", 1)) and 1 <= block.get("bars", 1) <= 12, f"{prefix}.bars must be 1..12")
            elif kind == "linreg_hook":
                _require(_is_int(block.get("period", 3)) and block.get("period", 3) >= 2, f"{prefix}.period must be >= 2")
                _require(isinstance(block.get("require_red", True), bool), f"{prefix}.require_red must be a boolean")
            elif kind == "pair_flip":
                long_asset = block.get("long_asset")
                short_asset = block.get("short_asset")
                _require(isinstance(long_asset, str) and bool(long_asset.strip()), f"{prefix}.long_asset is required")
                _require(isinstance(short_asset, str) and bool(short_asset.strip()), f"{prefix}.short_asset is required")
                _require(str(long_asset).upper() != str(short_asset).upper(), f"{prefix}.long_asset and short_asset must differ")
                opening = block.get("opening_leg")
                _require(
                    opening in ("long_TLT_short_SPY", "long_SPY_short_TLT"),
                    f"{prefix}.opening_leg must state the opening leg (long_TLT_short_SPY or long_SPY_short_TLT)",
                )
                flat_between = block.get("flat_between_legs", False)
                _require(isinstance(flat_between, bool), f"{prefix}.flat_between_legs must be a boolean")
                opening_day = block.get("opening_day", "second_to_last_trading_day")
                _require(
                    opening_day in ("second_to_last_trading_day", "nth_last_trading_day"),
                    f"{prefix}.opening_day must be second_to_last_trading_day or nth_last_trading_day",
                )
                if opening_day == "nth_last_trading_day":
                    nth_last = block.get("opening_nth_last")
                    _require(
                        _is_int(nth_last) and 1 <= nth_last <= dflt.MONTH_TRADING_DAY_MAX,
                        f"{prefix}.opening_nth_last must be an integer 1..{dflt.MONTH_TRADING_DAY_MAX} when opening_day is nth_last_trading_day",
                    )
                elif "opening_nth_last" in block:
                    nth_last = block.get("opening_nth_last")
                    _require(
                        _is_int(nth_last) and 1 <= nth_last <= dflt.MONTH_TRADING_DAY_MAX,
                        f"{prefix}.opening_nth_last must be an integer 1..{dflt.MONTH_TRADING_DAY_MAX}",
                    )
                _require(block.get("flip_day", "first_trading_day") == "first_trading_day", f"{prefix}.flip_day must be first_trading_day")
            elif kind == "vix_term_entry":
                _require(_is_int(block.get("rsi_period", 3)) and block.get("rsi_period", 3) >= 2, f"{prefix}.rsi_period must be >= 2")
                below = block.get("rsi_below", 20.0)
                _require(_is_number(below) and 0 < float(below) < 100, f"{prefix}.rsi_below must be between 0 and 100")
                for key in ("rsi_asset", "vix_asset", "vix3m_asset"):
                    _require(isinstance(block.get(key), str) and bool(str(block.get(key)).strip()), f"{prefix}.{key} is required")
            elif kind == "fomc_entry":
                _require(_is_int(block.get("offset", -1)) and -5 <= block.get("offset", -1) <= 0, f"{prefix}.offset must be -5..0")
                _require(_is_int(block.get("low_lookback", 5)) and block.get("low_lookback", 5) >= 2, f"{prefix}.low_lookback must be >= 2")
                lookbacks = block.get("avoid_high_lookbacks", [10, 20])
                _require(
                    isinstance(lookbacks, list) and len(lookbacks) > 0 and all(_is_int(x) and x >= 2 for x in lookbacks),
                    f"{prefix}.avoid_high_lookbacks must be a non-empty list of integers >= 2",
                )
                _require(isinstance(block.get("calendar_file", "config/fomc_decision_dates.json"), str), f"{prefix}.calendar_file must be a path string")
        elif kind == "hma_trend":
            _validate_hma_block(block, prefix)
        elif kind == "macd_hist_hook":
            _validate_macd_hook_block(block, prefix)
        elif kind == "rsi_divergence":
            _validate_rsi_divergence_block(block, prefix)
        elif kind == "sequential_legs":
            legs = block.get("legs")
            _require(
                isinstance(legs, list) and len(legs) == dflt.SEQUENTIAL_LEG_COUNT,
                f"{prefix}.legs must be a list of exactly {dflt.SEQUENTIAL_LEG_COUNT} legs",
            )
            assert isinstance(legs, list)
            for leg_idx, leg in enumerate(legs):
                lprefix = f"{prefix}.legs[{leg_idx}]"
                _require(isinstance(leg, dict), f"{lprefix} must be a mapping")
                assert isinstance(leg, dict)
                _require(leg.get("side") in ("long", "short"), f"{lprefix}.side must be long or short")
                _require("entry" in leg, f"{lprefix}.entry is required")
                _require("exit" in leg, f"{lprefix}.exit is required")
                _validate_nested_block(leg["entry"], f"{lprefix}.entry", "entry")
                _validate_nested_block(leg["exit"], f"{lprefix}.exit", "exit")
                if leg_idx == 0:
                    _require(
                        leg["entry"].get("block") != "after_previous_exit",
                        f"{lprefix}.entry cannot be after_previous_exit on the first leg",
                    )
        elif kind == "trendline":
            _require(_is_int(block.get("pivot_length", 3)) and block.get("pivot_length", 3) >= 1, f"{prefix}.pivot_length must be a positive integer")
            _require(_is_int(block.get("min_touches", 2)) and block.get("min_touches", 2) >= 2, f"{prefix}.min_touches must be >= 2")
            tol = block.get("slope_tolerance_pct", 2.0)
            _require(_is_number(tol) and 0 <= tol <= 100, f"{prefix}.slope_tolerance_pct must be 0..100")
            _require(_is_int(block.get("lookback", 20)) and block.get("lookback", 20) >= 2, f"{prefix}.lookback must be >= 2")
        elif kind == "order_block":
            _require(_is_int(block.get("lookback", 20)) and block.get("lookback", 20) >= 2, f"{prefix}.lookback must be >= 2")
            _require(_is_int(block.get("pivot_length", 3)) and block.get("pivot_length", 3) >= 1, f"{prefix}.pivot_length must be a positive integer")
        elif kind == "wedge_breakout":
            try:
                from .wedge import validate_wedge_breakout

                validate_wedge_breakout(block, prefix)
            except ValueError as exc:
                raise SpecError(str(exc)) from exc
        elif kind == "order_block_retest":
            try:
                from .order_block_retest import validate_order_block_retest

                validate_order_block_retest(block, prefix)
            except ValueError as exc:
                raise SpecError(str(exc)) from exc
        elif kind == "absolute_price_entry":
            try:
                from .price_level import validate_price_level

                validate_price_level(block, prefix)
            except ValueError as exc:
                raise SpecError(str(exc)) from exc
        elif kind == "range_midpoint":
            _require(_is_int(block.get("lookback", 20)) and block.get("lookback", 20) >= 2, f"{prefix}.lookback must be >= 2")
        elif kind == "pullback_depth":
            _require(_is_int(block.get("lookback", 20)) and block.get("lookback", 20) >= 2, f"{prefix}.lookback must be >= 2")
            depth = block.get("depth_pct", 3.0)
            _require(_is_number(depth) and 0 < depth <= 100, f"{prefix}.depth_pct must be in (0, 100]")
        elif kind == "large_down_day_volume":
            _require(_is_int(block.get("lookback", 20)) and block.get("lookback", 20) >= 2, f"{prefix}.lookback must be >= 2")
            for pname in ("down_pctl", "volume_pctl"):
                val = block.get(pname, 0.10 if pname == "down_pctl" else 0.90)
                _require(_is_number(val) and 0 <= val <= 1, f"{prefix}.{pname} must be in [0, 1]")
        elif kind == "volume_support_resistance":
            _require(_is_int(block.get("lookback", 20)) and block.get("lookback", 20) >= 2, f"{prefix}.lookback must be >= 2")
            _require(_is_int(block.get("pivot_length", 3)) and block.get("pivot_length", 3) >= 1, f"{prefix}.pivot_length must be a positive integer")
            _require(_is_int(block.get("volume_lookback", 20)) and block.get("volume_lookback", 20) >= 2, f"{prefix}.volume_lookback must be >= 2")
            val = block.get("volume_pctl", 0.90)
            _require(_is_number(val) and 0 <= val <= 1, f"{prefix}.volume_pctl must be in [0, 1]")
        elif kind == "macd_cross":
            fast = block.get("fast", 12)
            slow = block.get("slow", 26)
            signal = block.get("signal", 9)
            _require(_is_int(fast) and fast >= 1, f"{prefix}.fast must be a positive integer")
            _require(_is_int(slow) and slow > fast, f"{prefix}.slow must be an integer greater than fast")
            _require(_is_int(signal) and signal >= 1, f"{prefix}.signal must be a positive integer")
            _require(block.get("direction", "auto") in ("bullish", "bearish", "auto"), f"{prefix}.direction must be bullish, bearish or auto")
        elif kind == "qullamaggie_breakout":
            gain_lookback = block.get("gain_lookback", 60)
            base_days = block.get("base_days", 20)
            min_gain = block.get("min_gain", 0.30)
            ma_period = block.get("ma_period", 20)
            _require(_is_int(gain_lookback) and gain_lookback >= 5, f"{prefix}.gain_lookback must be an integer >= 5")
            _require(_is_int(base_days) and base_days >= 5, f"{prefix}.base_days must be an integer >= 5")
            _require(_is_number(min_gain) and min_gain > 0, f"{prefix}.min_gain must be a positive number")
            _require(_is_int(ma_period) and ma_period >= 2, f"{prefix}.ma_period must be an integer >= 2")
        elif kind == "macd_triple_divergence":
            fast = block.get("fast", 12)
            slow = block.get("slow", 26)
            signal = block.get("signal", 9)
            _require(_is_int(fast) and fast >= 1, f"{prefix}.fast must be a positive integer")
            _require(_is_int(slow) and slow > fast, f"{prefix}.slow must be an integer greater than fast")
            _require(_is_int(signal) and signal >= 1, f"{prefix}.signal must be a positive integer")
            price_eps = block.get("price_eps", 0.001)
            depth_eps = block.get("depth_eps", 0.10)
            _require(_is_number(price_eps) and price_eps >= 0, f"{prefix}.price_eps must be a non-negative number")
            _require(_is_number(depth_eps) and 0 <= depth_eps < 1, f"{prefix}.depth_eps must be in [0, 1)")
            confirmation_bars = block.get("confirmation_bars", 2)
            _require(_is_int(confirmation_bars) and confirmation_bars >= 1, f"{prefix}.confirmation_bars must be a positive integer")
            chain_policy = block.get("chain_policy", "ignore_higher_low")
            _require(chain_policy in ("ignore_higher_low", "reset"), f"{prefix}.chain_policy must be 'ignore_higher_low' or 'reset'")
            price_low_mode = block.get("price_low_mode", "swing")
            _require(price_low_mode in ("swing", "trough_bar"), f"{prefix}.price_low_mode must be 'swing' or 'trough_bar'")
            for bname in ("zero_reset", "strict_pivot", "triple_each"):
                _require(isinstance(block.get(bname, {"zero_reset": True, "strict_pivot": False, "triple_each": True}[bname]), bool), f"{prefix}.{bname} must be a boolean")

    exit_blocks = spec["exit"]
    _require(isinstance(exit_blocks, list), "exit must be a list (it may be empty)")
    for idx, block in enumerate(exit_blocks):
        _require(isinstance(block, dict), f"exit[{idx}] must be a mapping")
        assert isinstance(block, dict)
        _require(block.get("block") in ALLOWED_EXIT_BLOCKS, f"exit[{idx}] has unknown exit block: {block.get('block')!r}")
        _require_block_basis(block, f"exit[{idx}]")
        if block.get("block") == "time_exit":
            bars = block.get("bars")
            _require(_is_int(bars) and 1 <= bars <= 250, f"exit[{idx}].bars must be an integer 1..250")
            _require(block.get("execution", "close") in ("close", "next_open"), f"exit[{idx}].execution must be close or next_open")
        if block.get("block") == "calendar_exit":
            _validate_calendar_block(block, f"exit[{idx}]")
        if block.get("block") == "futures_expiration_exit":
            _validate_futures_expiration_block(block, f"exit[{idx}]")
        if block.get("block") == "ema_exit":
            _require(block.get("ma_type", "ema") in ("sma", "ema"), f"exit[{idx}].ma_type must be sma or ema")
            _require(_is_int(block.get("period", 9)) and block.get("period", 9) >= 1, f"exit[{idx}].period must be a positive integer")
            _require(block.get("relation", "auto") in ("above", "below", "auto"), f"exit[{idx}].relation is invalid")
        if block.get("block") == "rsi_exit":
            _require(_is_int(block.get("period")) and block.get("period") >= 2, f"exit[{idx}].period must be >= 2")
            _require(block.get("op") in (">", ">=", "<", "<="), f"exit[{idx}].op must be >, >=, < or <=")
            _require(_is_number(block.get("value")) and 0 < float(block.get("value")) < 100, f"exit[{idx}].value must be between 0 and 100")
            _require(block.get("execution", "close") in ("close", "next_open"), f"exit[{idx}].execution must be close or next_open")
        if block.get("block") == "close_vs_ma_exit":
            _require(block.get("ma_type", "sma") in ("sma", "ema"), f"exit[{idx}].ma_type must be sma or ema")
            _require(_is_int(block.get("period")) and block.get("period") >= 1, f"exit[{idx}].period must be a positive integer")
            _require(block.get("relation", "auto") in ("above", "below", "auto"), f"exit[{idx}].relation is invalid")
        if block.get("block") == "rolling_close_highest_exit":
            _require(_is_int(block.get("lookback", 7)) and 2 <= block.get("lookback", 7) <= 250, f"exit[{idx}].lookback must be an integer 2..250")
            _require(block.get("execution", "next_open") in ("close", "next_open"), f"exit[{idx}].execution must be close or next_open")
        if block.get("block") == "psar_exit":
            step = block.get("step", dflt.PARABOLIC_SAR_STEP)
            max_step = block.get("max_step", dflt.PARABOLIC_SAR_MAX_STEP)
            _require(_is_number(step) and 0 < float(step) <= 1, f"exit[{idx}].step must be in (0, 1]")
            _require(_is_number(max_step) and float(step) <= float(max_step) <= 1, f"exit[{idx}].max_step must be in [step, 1]")
        if block.get("block") == "williams_r_exit":
            _require(_is_int(block.get("period", 14)) and block.get("period", 14) >= 2, f"exit[{idx}].period must be >= 2")
            _require(block.get("op") in (">", ">=", "<", "<="), f"exit[{idx}].op must be >, >=, < or <=")
            _require(_is_number(block.get("value")) and -100 <= float(block.get("value")) <= 0, f"exit[{idx}].value must be between -100 and 0")
        if block.get("block") == "bollinger_exit":
            _require(_is_int(block.get("period", 20)) and block.get("period", 20) >= 2, f"exit[{idx}].period must be >= 2")
            _require(_is_number(block.get("mult", 2.0)) and float(block.get("mult", 2.0)) > 0, f"exit[{idx}].mult must be positive")
            _require(block.get("relation", "auto") in ("above_upper", "below_lower", "auto"), f"exit[{idx}].relation is invalid")
        if block.get("block") == "zscore_exit":
            _require(_is_int(block.get("period", 20)) and block.get("period", 20) >= 2, f"exit[{idx}].period must be >= 2")
            _require(block.get("op") in (">", ">=", "<", "<="), f"exit[{idx}].op must be >, >=, < or <=")
            _require(_is_number(block.get("value")), f"exit[{idx}].value must be a number")
        if block.get("block") in ("prev_high_exit", "prev_low_exit", "prev_close_exit"):
            _require(_is_int(block.get("lookback", dflt.PREV_CLOSE_LOOKBACK)) and block.get("lookback", dflt.PREV_CLOSE_LOOKBACK) >= 1, f"exit[{idx}].lookback must be a positive integer")
        if block.get("block") == "typical_price_exit":
            _require(block.get("relation", "above") in ("above", "below"), f"exit[{idx}].relation must be above or below")
        if block.get("block") == "session_end_exit":
            _require(timeframe != "1d", f"exit[{idx}].session_end_exit requires an intraday timeframe")
        if block.get("block") == "session_vwap_exit":
            _require(timeframe in ("5m", "15m", "1h"), f"exit[{idx}].session_vwap_exit requires an intraday timeframe")
            threshold = block.get("threshold_pct")
            _require(
                _is_number(threshold) and float(threshold) > 0,
                f"exit[{idx}].threshold_pct must be a positive number",
            )
        if block.get("block") == "macd_cross_exit":
            fast = block.get("fast", 12)
            slow = block.get("slow", 26)
            signal = block.get("signal", 9)
            _require(_is_int(fast) and fast >= 1, f"exit[{idx}].fast must be a positive integer")
            _require(_is_int(slow) and slow > fast, f"exit[{idx}].slow must be an integer greater than fast")
            _require(_is_int(signal) and signal >= 1, f"exit[{idx}].signal must be a positive integer")
            _require(block.get("direction", "bearish") in ("bullish", "bearish"), f"exit[{idx}].direction must be bullish or bearish")
        if block.get("block") == "ma_cross_exit":
            _require(block.get("ma_type", "sma") in ("sma", "ema"), f"exit[{idx}].ma_type must be sma or ema")
            fast = block.get("fast_period")
            slow = block.get("slow_period")
            _require(_is_int(fast) and fast >= 1, f"exit[{idx}].fast_period must be a positive integer")
            _require(_is_int(slow) and slow > fast, f"exit[{idx}].slow_period must be greater than fast_period")
            _require(block.get("direction", "bearish") in ("bullish", "bearish"), f"exit[{idx}].direction must be bullish or bearish")
        if block.get("block") == "vix_term_exit":
            _require(_is_int(block.get("rsi_period", 3)) and block.get("rsi_period", 3) >= 2, f"exit[{idx}].rsi_period must be >= 2")
            above = block.get("rsi_above", 50.0)
            _require(_is_number(above) and 0 < float(above) < 100, f"exit[{idx}].rsi_above must be between 0 and 100")
            for key in ("rsi_asset", "vix_asset", "vix3m_asset"):
                _require(isinstance(block.get(key), str) and bool(str(block.get(key)).strip()), f"exit[{idx}].{key} is required")
        if block.get("block") == "time_of_day_exit":
            time_et = block.get("time_et")
            _require(
                isinstance(time_et, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", time_et) is not None,
                f"exit[{idx}].time_et must be HH:MM (24-hour New York time)",
            )
            _require(block.get("execution", "close") in ("close", "open"), f"exit[{idx}].execution must be close or open")
        if block.get("block") == "qullamaggie_manage":
            partial_after_bars = block.get("partial_after_bars", 5)
            partial_fraction = block.get("partial_fraction", 0.5)
            trail_ma_period = block.get("trail_ma_period", 10)
            _require(_is_int(partial_after_bars) and partial_after_bars >= 1, f"exit[{idx}].partial_after_bars must be a positive integer")
            _require(_is_number(partial_fraction) and 0 < partial_fraction <= 1, f"exit[{idx}].partial_fraction must be in (0, 1]")
            _require(_is_int(trail_ma_period) and trail_ma_period >= 2, f"exit[{idx}].trail_ma_period must be an integer >= 2")
            _require(isinstance(block.get("breakeven", True), bool), f"exit[{idx}].breakeven must be a boolean")
        if block.get("block") == "hma_exit":
            _validate_hma_block(block, f"exit[{idx}]")
        if block.get("block") == "macd_hist_hook_exit":
            _validate_macd_hook_block(block, f"exit[{idx}]")
        if block.get("block") == "rsi_divergence_exit":
            _validate_rsi_divergence_block(block, f"exit[{idx}]")

    if any(b.get("block") == "month_flow_exit" for b in exit_blocks):
        _require(
            any(b.get("block") == "month_flow_schedule" for b in entry),
            "exit month_flow_exit requires entry month_flow_schedule",
        )
    if any(b.get("block") == "pair_flip_exit" for b in exit_blocks):
        _require(
            any(b.get("block") == "pair_flip" for b in entry),
            "exit pair_flip_exit requires entry pair_flip",
        )
    if any(b.get("block") == "sequential_legs" for b in entry):
        _require(len(entry) == 1, "sequential_legs must be the only entry block")
    if any(b.get("block") == "sequential_legs_exit" for b in exit_blocks):
        _require(len(exit_blocks) == 1, "sequential_legs_exit must be the only exit block")

    stop = spec["stop"]
    _require(isinstance(stop, dict), "stop must be a mapping")
    assert isinstance(stop, dict)
    stop_kind = stop.get("block")
    _require(stop_kind in ALLOWED_STOP_BLOCKS, f"stop has unknown block: {stop_kind!r}")
    _require_block_basis(stop, "stop")
    if stop_kind == "signal_bar_extreme" and "adr_period" in stop:
        adr_period = stop.get("adr_period")
        _require(_is_int(adr_period) and adr_period >= 2, "stop.adr_period must be an integer >= 2")
        max_adr = stop.get("max_adr_multiple")
        _require(_is_number(max_adr) and max_adr > 0, "stop.max_adr_multiple must be a positive number when adr_period is set")
    if stop_kind in ("signal_bar_extreme_atr", "prev_bar_extreme_atr", "entry_minus_atr"):
        atr_period = stop.get("atr_period", 14)
        _require(_is_int(atr_period) and atr_period >= 1, "stop.atr_period must be a positive integer")
        atr_mult = stop.get("atr_mult", 1.0)
        _require(
            _is_number(atr_mult)
            and (float(atr_mult) > 0 if stop_kind == "entry_minus_atr" else float(atr_mult) >= 0),
            "stop.atr_mult must be positive (non-negative for legacy stops)",
        )
        atr_method = stop.get("atr_method", "sma")
        _require(atr_method in ALLOWED_ATR_METHODS, f"stop.atr_method must be one of {ALLOWED_ATR_METHODS}")
    if stop_kind == "atr_trail":
        atr_period = stop.get("atr_period", 14)
        _require(_is_int(atr_period) and atr_period >= 1, "stop.atr_period must be a positive integer")
        _require(_is_number(stop.get("initial_atr_mult")) and float(stop.get("initial_atr_mult")) > 0, "stop.initial_atr_mult must be a positive number")
        _require(_is_number(stop.get("trail_atr_mult")) and float(stop.get("trail_atr_mult")) > 0, "stop.trail_atr_mult must be a positive number")
        _require(stop.get("atr_method", "sma") in ALLOWED_ATR_METHODS, f"stop.atr_method must be one of {ALLOWED_ATR_METHODS}")
    if stop_kind == "percent_from_entry":
        pct = stop.get("pct")
        _require(_is_number(pct) and 0 < float(pct) <= 100, "stop.pct must be a positive percent <= 100")
    if stop_kind == "swing_trail":
        pct = stop.get("pct")
        _require(_is_number(pct) and 0 < float(pct) <= 100, "stop.pct must be a positive percent <= 100")
        _require(_is_int(stop.get("pivot", dflt.SWING_PIVOT_LENGTH)) and stop.get("pivot", dflt.SWING_PIVOT_LENGTH) >= 1, "stop.pivot must be a positive integer")
    if stop_kind == "parabolic_sar":
        step = stop.get("step", dflt.PARABOLIC_SAR_STEP)
        max_step = stop.get("max_step", dflt.PARABOLIC_SAR_MAX_STEP)
        _require(_is_number(step) and 0 < float(step) <= 1, "stop.step must be in (0, 1]")
        _require(_is_number(max_step) and float(step) <= float(max_step) <= 1, "stop.max_step must be in [step, 1]")
    if stop_kind == "wedge_structural_stop":
        _require(
            any(b.get("block") == "wedge_breakout" for b in entry),
            "stop.wedge_structural_stop requires an entry wedge_breakout block",
        )
    if stop_kind == "order_block_low_stop":
        _require(
            any(b.get("block") == "order_block_retest" for b in entry),
            "stop.order_block_low_stop requires an entry order_block_retest block",
        )
        try:
            from .order_block_plan import validate_order_block_low_stop

            validate_order_block_low_stop(stop, "stop")
        except ValueError as exc:
            raise SpecError(str(exc)) from exc
    if stop_kind == "absolute_price_stop":
        try:
            from .price_level import validate_price_level

            validate_price_level(stop, "stop")
        except ValueError as exc:
            raise SpecError(str(exc)) from exc

    target = spec["target"]
    _require(isinstance(target, dict), "target must be a mapping")
    assert isinstance(target, dict)
    target_kind = target.get("block")
    _require(target_kind in ALLOWED_TARGET_BLOCKS, f"target has unknown block: {target_kind!r}")
    _require_block_basis(target, "target")
    if target_kind == "percent_target":
        pct = target.get("pct")
        _require(_is_number(pct) and 0 < float(pct) <= 1000, "target.pct must be a positive percent <= 1000")
    if target_kind == "swing_level":
        _require(target.get("level", "auto") in ("high", "low", "auto"), "target.level must be high, low or auto")
        _require(_is_int(target.get("lookback", 20)) and target.get("lookback", 20) >= 1, "target.lookback must be a positive integer")
        _require(_is_int(target.get("pivot", 2)) and target.get("pivot", 2) >= 1, "target.pivot must be a positive integer")
    if target_kind == "range_midpoint":
        _require(_is_int(target.get("lookback", 20)) and target.get("lookback", 20) >= 2, "target.lookback must be >= 2")
    if target_kind == "measured_move":
        _require(
            any(b.get("block") == "wedge_breakout" for b in entry),
            "target.measured_move requires an entry wedge_breakout block",
        )
    if target_kind == "order_block_r_target":
        _require(
            any(b.get("block") == "order_block_retest" for b in entry),
            "target.order_block_r_target requires an entry order_block_retest block",
        )
        try:
            from .order_block_plan import validate_order_block_r_target

            validate_order_block_r_target(target, "target")
        except ValueError as exc:
            raise SpecError(str(exc)) from exc
    if target_kind == "absolute_price_target":
        try:
            from .price_level import validate_price_level

            validate_price_level(target, "target")
        except ValueError as exc:
            raise SpecError(str(exc)) from exc
    if stop_kind == "none" and target_kind in (
        "r_ladder",
        "swing_level",
        "range_midpoint",
        "order_block_r_target",
    ):
        _require(False, f"target block {target_kind!r} requires a price stop")
    abs_entry = next((b for b in entry if b.get("block") == "absolute_price_entry"), None)
    if abs_entry is not None and (
        stop_kind == "absolute_price_stop" or target_kind == "absolute_price_target"
    ):
        try:
            from .price_level import validate_level_relation

            validate_level_relation(
                float(abs_entry["price"]),
                float(stop["price"]) if stop_kind == "absolute_price_stop" else None,
                float(target["price"]) if target_kind == "absolute_price_target" else None,
                side,
            )
        except ValueError as exc:
            raise SpecError(str(exc)) from exc
    if target_kind == "r_ladder":
        legs = target.get("legs")
        _require(isinstance(legs, list) and len(legs) > 0, "target.legs must be a non-empty list")
        prev_r = 0.0
        total_fraction = 0.0
        for idx, leg in enumerate(legs):
            prefix = f"target.legs[{idx}]"
            _require(isinstance(leg, dict), f"{prefix} must be a mapping")
            assert isinstance(leg, dict)
            r_mult = leg.get("r_multiple")
            fraction = leg.get("fraction")
            _require(_is_number(r_mult) and r_mult > 0, f"{prefix}.r_multiple must be a positive number")
            _require(_is_number(fraction) and fraction > 0, f"{prefix}.fraction must be a positive number")
            _require(r_mult > prev_r, f"{prefix}.r_multiple must be strictly increasing")
            prev_r = float(r_mult)
            total_fraction += float(fraction)
        _require(abs(total_fraction - 1.0) <= 1e-6, "target leg fractions must sum to 1.0")
        _require(isinstance(target.get("breakeven_after_first", False), bool), "target.breakeven_after_first must be a boolean")

    sizing = spec["sizing"]
    _require(isinstance(sizing, dict), "sizing must be a mapping")
    assert isinstance(sizing, dict)
    _require(sizing.get("mode", "fixed_risk") == "fixed_risk", "sizing.mode must be 'fixed_risk'")
    risk_pct = sizing.get("risk_pct")
    _require(_is_number(risk_pct) and 0 < risk_pct <= 100, "sizing.risk_pct must be > 0 and <= 100")
    initial_equity = sizing.get("initial_equity", 10000.0)
    _require(_is_number(initial_equity) and initial_equity > 0, "sizing.initial_equity must be positive")
    leverage_mode = sizing.get("leverage_mode")
    _require(leverage_mode in ALLOWED_LEVERAGE_MODES, f"sizing.leverage_mode must be one of {ALLOWED_LEVERAGE_MODES}")
    max_leverage = sizing.get("max_leverage", 1.0)
    _require(_is_number(max_leverage) and max_leverage > 0, "sizing.max_leverage must be positive")
    _require(max_leverage <= 1.0, "sizing.max_leverage must be <= 1.0 (spot BTC cap / stock no-leverage mode)")
    if venue == "binance_btc":
        _require(leverage_mode == "spot_1x", "binance_btc specs must use sizing.leverage_mode: spot_1x")
    else:
        _require(leverage_mode == "no_leverage", f"{venue} specs must use sizing.leverage_mode: no_leverage")

    costs = spec["costs"]
    _require(isinstance(costs, dict), "costs must be a mapping")
    assert isinstance(costs, dict)
    cost_bps_side = costs.get("cost_bps_side")
    if cost_bps_side is not None:
        _require(
            _is_number(cost_bps_side) and cost_bps_side >= 0,
            "costs.cost_bps_side must be a non-negative number",
        )
        fee_rate = float(cost_bps_side) / 10000.0
    else:
        fee_rate = costs.get("fee_rate")
        _require(_is_number(fee_rate) and 0 <= fee_rate < 1, "costs.fee_rate must be a number in [0, 1)")
        cost_bps_side = float(fee_rate) * 10000.0
    _require(_is_number(fee_rate) and 0 <= fee_rate < 1, "costs.fee_rate must be a number in [0, 1)")
    slippage_ticks = costs.get("slippage_ticks", 0)
    _require(_is_number(slippage_ticks) and slippage_ticks >= 0, "costs.slippage_ticks must be a non-negative number")
    instrument = resolve_instrument(asset)
    tick_size = costs.get("tick_size", instrument.tick_size)
    _require(_is_number(tick_size) and tick_size > 0, "costs.tick_size must be a positive number")
    tick_value = costs.get("tick_value")
    if tick_value is None:
        tick_value = float(tick_size) * float(instrument.point_value)
    _require(_is_number(tick_value) and tick_value > 0, "costs.tick_value must be a positive number")
    short_borrow_rate = costs.get("short_borrow_rate_annual")
    if short_borrow_rate is not None:
        _require(
            _is_number(short_borrow_rate) and short_borrow_rate >= 0,
            "costs.short_borrow_rate_annual must be a non-negative number",
        )

    notes = spec.get("notes", [])
    _require(isinstance(notes, list) and all(isinstance(n, str) for n in notes), "notes must be a list of strings")

    scan_out: dict[str, Any] | None = None
    if spec.get("scan_universe") is not None:
        scan = spec.get("scan_universe")
        _require(isinstance(scan, dict), "scan_universe must be a mapping")
        assert isinstance(scan, dict)
        _require(venue == "yahoo", "scan_universe requires venue yahoo")
        _require(side in ("long", "short"), "scan_universe requires side long or short")
        _require(entry_timing == "close_of_bar", "scan_universe requires entry_timing close_of_bar")
        watchlist = scan.get("watchlist")
        if isinstance(watchlist, str):
            _require(
                watchlist in ALLOWED_SCAN_WATCHLISTS,
                f"scan_universe.watchlist must be one of {ALLOWED_SCAN_WATCHLISTS} or a non-empty list of stored daily tickers",
            )
        else:
            _require(
                isinstance(watchlist, list) and len(watchlist) > 0
                and all(isinstance(t, str) and bool(t.strip()) for t in watchlist),
                "scan_universe.watchlist must be a stored watchlist name or a non-empty list of tickers",
            )
        rank_by = scan.get("rank_by", "none")
        _require(rank_by in ALLOWED_SCAN_RANKS, f"scan_universe.rank_by must be one of {ALLOWED_SCAN_RANKS}")
        rank_order = scan.get("rank_order", "desc")
        _require(rank_order in ("desc", "asc"), "scan_universe.rank_order must be desc or asc")
        rank_lookback = scan.get("rank_lookback")
        if rank_by in ("return", "momentum"):
            _require(
                _is_int(rank_lookback) and rank_lookback >= 1,
                "scan_universe.rank_lookback must be a positive integer when rank_by is return or momentum",
            )
        elif rank_lookback is not None:
            _require(_is_int(rank_lookback) and rank_lookback >= 1, "scan_universe.rank_lookback must be a positive integer")
        filters = scan.get("filter", [])
        _require(isinstance(filters, list), "scan_universe.filter must be a list of entry blocks")
        for idx, block in enumerate(filters):
            _require(isinstance(block, dict), f"scan_universe.filter[{idx}] must be a mapping")
        if filters:
            temp = dict(spec)
            temp.pop("scan_universe", None)
            temp["entry"] = [dict(b) for b in filters]
            try:
                validate_spec(temp)
            except SpecError as exc:
                raise SpecError(f"scan_universe.filter invalid: {exc}") from exc
        _require(
            rank_by != "none" or len(filters) > 0,
            "scan_universe requires a stated filter or rank",
        )
        max_holdings = scan.get("max_holdings")
        _require(
            _is_int(max_holdings) and max_holdings >= 1,
            "scan_universe.max_holdings must be a positive integer",
        )
        rebalance = scan.get("rebalance", "daily")
        _require(rebalance in ALLOWED_SCAN_REBALANCE, f"scan_universe.rebalance must be one of {ALLOWED_SCAN_REBALANCE}")
        rebalance_bars = scan.get("rebalance_bars")
        if rebalance == "every_n_bars":
            _require(
                _is_int(rebalance_bars) and rebalance_bars >= 1,
                "scan_universe.rebalance_bars must be a positive integer when rebalance is every_n_bars",
            )
        elif rebalance_bars is not None:
            _require(_is_int(rebalance_bars) and rebalance_bars >= 1, "scan_universe.rebalance_bars must be a positive integer")
        scan_out = dict(scan)
        scan_out["watchlist"] = watchlist
        scan_out["rank_by"] = rank_by
        scan_out["rank_order"] = rank_order
        scan_out["filter"] = [dict(b) for b in filters]
        scan_out["max_holdings"] = int(max_holdings)
        scan_out["rebalance"] = rebalance
        if rebalance_bars is not None:
            scan_out["rebalance_bars"] = int(rebalance_bars)

    stock_universe_out: dict[str, Any] | None = None
    if spec.get("stock_universe") is not None:
        _require(
            spec.get("scan_universe") is None,
            "stock_universe cannot be combined with scan_universe",
        )
        universe = spec.get("stock_universe")
        _require(isinstance(universe, dict), "stock_universe must be a mapping")
        assert isinstance(universe, dict)
        _require(venue == "yahoo", "stock_universe requires venue yahoo")
        _require(timeframe == "1d", "stock_universe requires timeframe 1d")
        try:
            from .stock_universe import validate_stated_stock_universe

            universe_symbols = validate_stated_stock_universe(universe)
        except ValueError as exc:
            raise SpecError(str(exc)) from exc
        stock_universe_out = dict(universe)
        stock_universe_out["block"] = "stated_stock_list"
        stock_universe_out["count"] = int(universe["count"])
        stock_universe_out["symbols"] = universe_symbols

    out = dict(spec)
    out["status"] = status
    out["entry_timing"] = entry_timing
    out["notes"] = notes
    out["data"] = dict(data)
    out["data"]["start_ts"] = start
    out["data"]["end_ts"] = end
    out["sizing"] = dict(sizing)
    out["sizing"]["max_leverage"] = float(max_leverage)
    out["sizing"]["initial_equity"] = float(initial_equity)
    out["costs"] = dict(costs)
    out["costs"]["slippage_ticks"] = float(slippage_ticks)
    out["costs"]["tick_size"] = float(tick_size)
    out["costs"]["tick_value"] = float(tick_value)
    out["costs"]["fee_rate"] = float(fee_rate)
    out["costs"]["cost_bps_side"] = float(cost_bps_side)
    if short_borrow_rate is not None:
        out["costs"]["short_borrow_rate_annual"] = float(short_borrow_rate)
    out["stop"] = dict(stop)
    out["target"] = dict(target)
    out["entry"] = [dict(b) for b in entry]
    out["exit"] = [dict(b) for b in exit_blocks]
    if scan_out is not None:
        out["scan_universe"] = scan_out
    if stock_universe_out is not None:
        out["stock_universe"] = stock_universe_out
    rearm_out: dict[str, Any] | None = None
    if spec.get("rearm") is not None:
        rearm = spec["rearm"]
        _require(isinstance(rearm, dict), "rearm must be a mapping")
        assert isinstance(rearm, dict)
        trigger = rearm.get("trigger", "noise_band_inside")
        _require(trigger == "noise_band_inside", "rearm.trigger must be 'noise_band_inside'")
        reset = rearm.get("reset_on_new_session", True)
        _require(isinstance(reset, bool), "rearm.reset_on_new_session must be a boolean")
        _require(
            any(isinstance(b, dict) and b.get("block") == "noise_band" for b in entry),
            "rearm requires a noise_band entry block",
        )
        rearm_out = {"trigger": str(trigger), "reset_on_new_session": bool(reset)}
    if rearm_out is not None:
        out["rearm"] = rearm_out
    return out


def load_spec(path: str | Path) -> dict[str, Any]:
    """Load and validate one YAML strategy spec."""
    p = Path(path)
    if not p.exists():
        raise SpecError(f"spec file not found: {p}")
    try:
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise SpecError(f"invalid YAML in {p}: {exc}") from exc
    spec = validate_spec(raw)
    spec["spec_path"] = str(p)
    return spec
