#!/usr/bin/env python3
"""Generate YAML strategy specs automatically from cluster representatives.

Reads data/claims/clusters.json, picks the top eligible clusters
(credible creators uncapped, non-credible cap 8 per channel, 40 overall),
and writes specs/<representative_claim_id>.yaml
for new representatives. Missing indicators become `status: blocked` with
`blocker: indicator`; vague rule fields use documented plain defaults.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from claims.cluster import select_top_clusters  # noqa: E402
from backtest import defaults as dflt  # noqa: E402
from backtest.instruments import (  # noqa: E402
    STOCK_LABEL_FUTURES_ROOTS,
    contract_symbol_for,
    default_costs_for_asset,
)
from backtest.priority import build_queue  # noqa: E402
from backtest.spec import validate_spec  # noqa: E402

NAMED_INDICATORS = {
    "MACD",
    "RSI",
    "STOCH_RSI",
    "ADX",
    "ATR",
    "EMA",
    "SMA",
    "MA",
    "KDJ",
    "VWAP",
    "BOLLINGER",
    "VOLUME",
    "FIBONACCI",
    "SUPPORT_RESISTANCE",
    "DIVERGENCE",
    "CROSS",
    "WILLIAMS_R",
    "LINREG",
}
ENTRY_SUPPORTED = {"ADX", "STOCH_RSI", "MACD", "EMA", "SMA", "MA", "RSI", "SUPPORT_RESISTANCE", "CROSS", "WILLIAMS_R", "LINREG"}
TIMEFRAME_MAP = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "1h": "1h",
    "4h": "4h",
    "daily": "1d",
    "1d": "1d",
    "weekly": "weekly",
    "monthly": "monthly",
}
ABOVE_OPS = {"above", "breaks_above", "cross_above", "break_above", "crosses_above"}
BELOW_OPS = {"below", "breaks_below", "cross_below", "break_below", "crosses_below"}
LONG_WORDS = ("做多", "买入", "买点", "多头", "long", "buy", "bullish", "涨过", "向上")
SHORT_WORDS = ("做空", "卖出", "空单", "空头", "short", "sell", "bearish", "跌破", "破位", "向下")


class SpecBlock(Exception):
    def __init__(
        self,
        blocker: str,
        reason: str,
        *,
        indicator: str | None = None,
        needed_data: list[str] | None = None,
    ) -> None:
        super().__init__(reason)
        self.blocker = blocker
        self.reason = " ".join(str(reason).split())
        self.indicator = indicator
        self.needed_data = needed_data


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    number = _as_number(value)
    if number is None or not float(number).is_integer():
        return None
    return int(number)


def _one_line(value: Any, limit: int = 400) -> str:
    return " ".join(str(value or "").split())[:limit]


def _cn_number(text: str) -> int | None:
    digits = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
    if not text:
        return None
    if "十" in text:
        parts = text.split("十", 1)
        tens = digits.get(parts[0], 1) if parts[0] else 1
        ones = digits.get(parts[1], 0) if len(parts) > 1 and parts[1] else 0
        return tens * 10 + ones
    if len(text) == 1 and text in digits:
        return digits[text]
    return None


def _parse_periods(text: str) -> list[int]:
    # Prefer numbers attached directly to a moving-average name, so price
    # examples elsewhere in the quoted sentence cannot become the period.
    attached = [int(x) for x in re.findall(r"(?:EMA|SMA|MA|ema|sma|ma)\s*(\d+)", text)]
    attached += [int(x) for x in re.findall(r"(?<![A-Za-z0-9])(\d+)\s*(?:EMA|SMA|MA|ema|sma|ma)", text)]
    attached += [
        int(x)
        for x in re.findall(
            r"(?<![A-Za-z0-9])(\d+)\s*(?:-|\s)*(?:period|day|bar|日|天)?\s*"
            r"(?:moving\s+average(?:s)?|moving\s+avg)",
            text,
            re.I,
        )
    ]
    for tok in re.findall(r"([一二两三四五六七八九十]+)\s*(?:EMA|SMA|MA|ema|sma|ma)", text):
        n = _cn_number(tok)
        if n:
            attached.append(n)
    if attached:
        return sorted(set(v for v in attached if 1 <= v <= 500))
    vals = [int(x) for x in re.findall(r"(?<![A-Za-z])(\d+)\s*(?:日|根|天|bar|bars)", text, re.I)]
    for tok in re.findall(r"[一二两三四五六七八九十]+", text):
        n = _cn_number(tok)
        if n and 1 <= n <= 500:
            vals.append(n)
    return sorted(set(v for v in vals if 1 <= v <= 500))


def _parse_default_ma_periods(text: str) -> list[int]:
    vals = _parse_periods(text)
    return vals or [20]


def _parse_macd_params(text: str) -> tuple[int, int, int] | None:
    m = re.search(
        r"(?:快线|fast)[^0-9]{0,12}(\d+).*?(?:慢线|slow)[^0-9]{0,12}(\d+).*?(?:平滑|信号|signal)[^0-9]{0,12}(\d+)",
        text,
        re.I,
    )
    if not m:
        m = re.search(r"MACD[^0-9]{0,18}(\d+)[^0-9]{1,12}(\d+)[^0-9]{1,12}(\d+)", text, re.I)
    if m:
        fast, slow, signal = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if fast < slow:
            return fast, slow, signal
    if "默认" in text or "default" in text.lower() or re.search(r"十二.*二十六.*九|12.*26.*9", text):
        return 12, 26, 9
    return None


def _unsupported_indicator_names(rn: dict[str, Any]) -> list[str]:
    unsupported: set[str] = set()
    for block in rn.get("entry_blocks") or []:
        ind = str(block.get("indicator") or "").strip().upper()
        text = str(block.get("text") or "").lower()
        if ind == "RSI" and ("stoch" in text or "随机" in text):
            continue
        if ind in NAMED_INDICATORS and ind not in ENTRY_SUPPORTED:
            unsupported.add(ind)
    stop = rn.get("stop_rule") or {}
    stop_ind = str(stop.get("indicator") or "").strip().upper()
    if stop_ind in NAMED_INDICATORS and stop_ind not in ("ATR",):
        unsupported.add(stop_ind)
    target = rn.get("target_rule") or {}
    target_ind = str(target.get("indicator") or "").strip().upper()
    if str(target.get("block") or "").lower() == "exit_condition" and target_ind in ("EMA", "SMA", "MA", "WILLIAMS_R"):
        pass
    elif target_ind in NAMED_INDICATORS:
        unsupported.add(target_ind)
    return sorted(unsupported)


def infer_direction(rn: dict[str, Any]) -> tuple[str | None, str | None]:
    """Return (direction, source). Quoted direction wins; else infer from rule."""
    quoted = str(rn.get("direction") or "").strip().lower()
    if quoted in ("long", "short", "both"):
        return quoted, "quoted"
    ops: set[str] = set()
    for block in rn.get("entry_blocks") or []:
        if not isinstance(block, dict):
            continue
        kind = str(block.get("block") or "").lower()
        ind = str(block.get("indicator") or "").strip().upper()
        if kind == "price_action" and ind in ("RANGE",):
            continue
        op = str(block.get("operator") or "").strip().lower()
        if op in ABOVE_OPS:
            ops.add("long")
        elif op in BELOW_OPS:
            ops.add("short")
    if ops:
        if ops == {"long"}:
            return "long", "inferred"
        if ops == {"short"}:
            return "short", "inferred"
        return None, None
    texts = " ".join(
        str(b.get("text") or "")
        for b in (rn.get("entry_blocks") or [])
        if isinstance(b, dict) and str(b.get("block") or "").lower() not in ("divergence",)
    ).lower()
    has_long = any(w in texts for w in LONG_WORDS)
    has_short = any(w in texts for w in SHORT_WORDS)
    if has_long and not has_short:
        return "long", "inferred"
    if has_short and not has_long:
        return "short", "inferred"
    return None, None


def _map_ma_block(
    *,
    ind_name: str,
    op: str,
    text: str,
    side: str,
    basis: str,
    notes: list[str],
) -> dict[str, Any]:
    periods = _parse_periods(text)
    is_ema = ind_name == "EMA" or "ema" in text.lower()
    if is_ema and (len(periods) >= 2 or "排列" in text or "ribbon" in text.lower()):
        if len(periods) < 2:
            periods = [10, 20, 50]
            notes.append("EMA ribbon periods were not numeric in the claim; plain default 10/20/50 used in basis.")
            basis = basis + " Plain default ribbon periods 10/20/50 because the claim gives no numbers."
        direction = "bullish" if side == "long" else "bearish"
        if op in BELOW_OPS:
            direction = "bearish"
        elif op in ABOVE_OPS:
            direction = "bullish"
        return {"block": "ema_ribbon", "basis": basis, "periods": periods[:5], "direction": direction}
    period = periods[0] if periods else 20
    if not periods:
        notes.append("MA period was not numeric in the claim; plain default 20 used in basis.")
        basis = basis + " Plain default 20-period MA because the claim gives no period."
    if is_ema:
        relation = "above" if side == "long" else "below"
        if op in ABOVE_OPS:
            relation = "cross_above" if "cross" in op or op == "breaks_above" else "above"
        elif op in BELOW_OPS:
            relation = "cross_below" if "cross" in op or op == "breaks_below" else "below"
        return {"block": "ema_filter", "basis": basis, "period": period, "relation": relation}
    relation = "above" if side == "long" else "below"
    if op in ABOVE_OPS:
        relation = "cross_above" if "cross" in op or op == "breaks_above" else "above"
    elif op in BELOW_OPS:
        relation = "cross_below" if "cross" in op or op == "breaks_below" else "below"
    return {
        "block": "price_vs_ma",
        "basis": basis,
        "ma_type": "sma",
        "period": period,
        "relation": relation,
    }


MONTH_WORDS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}
ORDINAL_WORDS = {
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "1st": 1, "2nd": 2, "3rd": 3, "4th": 4, "5th": 5,
}
WEEKDAY_WORDS = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}


def _parse_calendar_open_before_rule(text: str) -> dict[str, Any] | None:
    """Read 'short at the third-Friday open' into a prior-bar calendar signal."""
    lower = " ".join(str(text or "").lower().split())
    m = re.search(
        r"\b(" + "|".join(ORDINAL_WORDS) + r")\s+(" + "|".join(WEEKDAY_WORDS) + r")\b[^.]{0,25}\bopen\b",
        lower,
    )
    if not m:
        return None
    month: int | str = "any"
    for name, number in MONTH_WORDS.items():
        if re.search(rf"\b{name}\b", lower):
            month = number
            break
    return {
        "rule": "day_before_nth_weekday",
        "month": month,
        "nth": ORDINAL_WORDS[m.group(1)],
        "weekday": WEEKDAY_WORDS[m.group(2)],
    }


def _parse_calendar_rule(text: str, mode: str = "entry") -> dict[str, Any] | None:
    """Read simple prose calendar rules into reusable calendar block fields."""
    lower = " ".join(str(text or "").lower().split())
    month: int | str | None = None
    for name, number in MONTH_WORDS.items():
        if re.search(rf"\b{name}\b", lower):
            month = number
            break
    if month is None and re.search(r"\b(?:of|each|every|the)\s+(?:calendar\s+)?month\b", lower):
        month = "any"
    if month is None and re.search(
        r"\b(" + "|".join(ORDINAL_WORDS) + r")\s+(" + "|".join(WEEKDAY_WORDS) + r")\b",
        lower,
    ):
        month = "any"
    if month is None:
        return None
    m = re.search(
        r"first\s+trading\s+day\b.*?after\s+(?:calendar\s+day\s+|the\s+)?(?:(?:"
        + "|".join(MONTH_WORDS)
        + r")\s+)?(\d{1,2})(?:st|nd|rd|th)?",
        lower,
    )
    if m:
        return {"rule": "first_trading_day_after", "month": month, "day": int(m.group(1))}
    if month == "any":
        if mode == "entry":
            m = re.search(r"\bsecond\s+last\s+trading(?:\s+day)?\b|\bsecond[- ]to[- ]last\s+trading(?:\s+day)?\b", lower)
            if m:
                return {"rule": "nth_last_trading_day", "month": month, "nth": 2}
        m = re.search(r"\blast\s+trading\s+(?:day|session)\b", lower)
        if m:
            return {"rule": "nth_last_trading_day", "month": month, "nth": 1}
        m = re.search(r"\blast\s+close\s+of\s+the\s+month\b", lower)
        if m:
            return {"rule": "nth_last_trading_day", "month": month, "nth": 1}
        m = re.search(r"\bfirst\s+(?:trading\s+day|close)\s+of\s+the\s+(?:next|following)\s+month\b", lower)
        if m:
            return {"rule": "nth_trading_day", "month": month, "nth": 1}
    m = re.search(r"\b(" + "|".join(ORDINAL_WORDS) + r")\s+trading\s+day\b", lower)
    if m:
        return {"rule": "nth_trading_day", "month": month, "nth": ORDINAL_WORDS[m.group(1)]}
    m = re.search(
        r"\b(" + "|".join(ORDINAL_WORDS) + r")\s+(" + "|".join(WEEKDAY_WORDS) + r")\b",
        lower,
    )
    if m:
        return {
            "rule": "nth_weekday",
            "month": month,
            "nth": ORDINAL_WORDS[m.group(1)],
            "weekday": WEEKDAY_WORDS[m.group(2)],
        }
    return None


def _parse_futures_expiration(text: str, mode: str = "entry") -> int | None:
    """Return trading-day offset around WTI futures expiration, or None."""
    lower = " ".join(str(text or "").lower().split())
    if "expir" not in lower:
        return None
    if "first trading day after" in lower and "expir" in lower:
        return 1
    on_expiration = bool(
        re.search(
            r"\bon\s+(?:wti\s+)?(?:crude\s+oil\s+)?(?:futures\s+)?expir(?:ation)?\s+day\b",
            lower,
        )
    ) or "on expiration day" in lower
    if mode == "exit":
        if on_expiration:
            return 0
        if re.search(r"\bbefore\b.*\bexpir", lower):
            return -1
        return None
    if re.search(r"\bbefore\b.*\bexpir", lower):
        return -1
    if on_expiration:
        return 0
    return None


def _effective_asset(rep: dict[str, Any], rn: dict[str, Any]) -> Any:
    """Prefer the instrument named in the executable rule over a title ticker."""
    text = " ".join(
        [
            str(rep.get("entry_rule") or ""),
            str(rep.get("exit_rule") or ""),
            str(rep.get("target_rule") or ""),
        ]
    ).lower()
    for asset in rep.get("assets") or []:
        symbol = str(asset).strip().lower()
        if symbol and re.search(rf"(?<![a-z0-9]){re.escape(symbol)}(?![a-z0-9])", text):
            return asset
    return rn.get("asset")


def _map_entry_blocks(
    rn: dict[str, Any], chart_tf: str | None, side: str, context: str = ""
) -> tuple[list[dict[str, Any]], list[str]]:
    blocks: list[dict[str, Any]] = []
    notes: list[str] = []
    seen: set[str] = set()

    def add(block: dict[str, Any]) -> None:
        key = json.dumps({k: v for k, v in block.items() if k != "basis"}, sort_keys=True, default=str)
        if key not in seen:
            seen.add(key)
            blocks.append(block)

    for raw_block in rn.get("entry_blocks") or []:
        if not isinstance(raw_block, dict):
            continue
        kind = str(raw_block.get("block") or "").strip().lower()
        ind = str(raw_block.get("indicator") or "").strip().upper()
        op = str(raw_block.get("operator") or "").strip().lower()
        text = _one_line(raw_block.get("text"), 1200)
        lower = text.lower()
        combined = " ".join([text, context]).lower()
        basis = f"Cluster representative rule: {text}" if text else "Cluster representative rule."

        if kind in ("generic", "pullback", "price_action"):
            cal_open = _parse_calendar_open_before_rule(text) or _parse_calendar_open_before_rule(context)
            if cal_open is not None and ("open" in combined and any(w in combined for w in ("short", "buy", "long"))):
                add(
                    {
                        "block": "calendar_entry",
                        "basis": basis + " Calendar rule enters at the stated nth-weekday open, so the signal fires on the previous trading bar.",
                        **cal_open,
                    }
                )
                continue
            if re.search(r"\bbuy(?:ing)?\b[^.]{0,30}\bclose\b.*?\bsell(?:ing)?\b[^.]{0,30}\bnext\s+open\b", combined):
                add(
                    {
                        "block": "always",
                        "basis": basis + " Stated rule: buy at the close and sell at the next open.",
                    }
                )
                continue
            if re.search(r"\bbuy(?:ing)?\b[^.]{0,30}\bopen\b.*?\bsell(?:ing)?\b[^.]{0,30}\bclose\b", combined):
                add(
                    {
                        "block": "always",
                        "basis": basis + " Stated rule: buy at the open and sell at the close.",
                    }
                )
                continue
            if "200-day moving average" in combined and "price above" in combined and "price below" in combined:
                add(
                    {
                        "block": "price_vs_ma",
                        "basis": basis + " Quote: price above the 200-day moving average, stay in the market (buy).",
                        "ma_type": dflt.PLAIN_MOVING_AVERAGE_TYPE,
                        "period": 200,
                        "relation": "above",
                    }
                )
                continue
            if "expir" not in lower:
                cal = _parse_calendar_rule(text, mode="entry")
                if cal is not None:
                    add(
                        {
                            "block": "calendar_entry",
                            "basis": basis,
                            **cal,
                        }
                    )
                    continue

        if kind == "generic":
            lower_text = lower
            if "expir" in lower_text and ("buy" in lower_text or "short" in lower_text or "sell" in lower_text):
                offset = _parse_futures_expiration(text)
                if offset is not None:
                    add(
                        {
                            "block": "futures_expiration_entry",
                            "basis": basis + " WTI expiration date from CME rule: 3 CME business days before the 25th of the month before delivery.",
                            "exchange": "WTI",
                            "offset": offset,
                        }
                    )
                    continue
            cal = _parse_calendar_rule(text, mode="entry")
            if cal is not None:
                add(
                    {
                        "block": "calendar_entry",
                        "basis": basis,
                        **cal,
                    }
                )
                continue
            raise SpecBlock("rule", "Entry rule is only a generic mention with no executable condition.")
        if kind == "divergence":
            if ind not in ("MACD", "") and not ("macd" in lower or "背离" in text):
                continue
            if ind == "" and "macd" not in lower and "背离" not in text:
                continue
            params = _parse_macd_params(text)
            if params is None:
                params = (12, 26, 9)
                notes.append("MACD parameters were implicit; plain default 12/26/9 used in basis.")
                basis = basis + " Plain default MACD parameters 12/26/9 because the claim gives no numbers."
            fast, slow, signal = params
            add(
                {
                    "block": "macd_triple_divergence",
                    "basis": basis,
                    "fast": fast,
                    "slow": slow,
                    "signal": signal,
                    "confirmation_bars": 2,
                }
            )
            continue
        if kind == "linreg_hook":
            period = _as_int(raw_block.get("period")) or 3
            red = bool(re.search(r"\b(?:red|close\s+is\s+lower\s+than\s+the\s+open|down\s+day)\b", lower))
            add(
                {
                    "block": "linreg_hook",
                    "basis": basis,
                    "period": period,
                    "require_red": red,
                }
            )
            continue
        if kind == "pullback":
            if any(b.get("block") == "linreg_hook" for b in blocks) and re.search(
                r"\b(?:red|close\s+is\s+lower\s+than\s+the\s+open|down\s+day)\b", lower
            ):
                for b in blocks:
                    if b.get("block") == "linreg_hook":
                        b["require_red"] = True
                continue
            if "均线" in text or "ma" in lower or "ema" in lower:
                periods = _parse_periods(text)
                period = periods[-1] if periods else 20
                if not periods:
                    notes.append("Pullback MA period was not numeric; plain default 20 used in basis.")
                    basis = basis + " Plain default 20-period SMA pullback because the claim gives no period."
                add(
                    {
                        "block": "pullback",
                        "basis": basis,
                        "target": "ma",
                        "ma_type": "ema" if "ema" in lower else "sma",
                        "ma_period": period,
                        "lookback": 20,
                    }
                )
            else:
                lookback = 20
                level = "support" if side == "long" else ("resistance" if side == "short" else "auto")
                add(
                    {
                        "block": "pullback",
                        "basis": basis + " Plain default nearest swing support/resistance with a 20-bar lookback.",
                        "target": "level",
                        "level": "auto",
                        "lookback": lookback,
                        "ma_type": "sma",
                        "ma_period": 20,
                    }
                )
            continue
        if kind == "indicator_condition":
            if ind in ("ADX",):
                value = _as_number(raw_block.get("value"))
                if value is None:
                    raise SpecBlock("rule", "ADX entry condition has no numeric threshold in the claim.")
                spec_op = ">" if op in ABOVE_OPS else ("<" if op in BELOW_OPS else None)
                if spec_op is None:
                    raise SpecBlock("rule", f"ADX comparison operator is not clear ({op or 'missing'}).")
                item: dict[str, Any] = {"block": "adx", "basis": basis, "op": spec_op, "value": value}
                period = _as_int(raw_block.get("period"))
                if period is not None and period >= 2:
                    item["period"] = period
                add(item)
                continue
            if ind in ("STOCH_RSI", "RSI") and (ind == "STOCH_RSI" or "stoch" in lower or "随机" in text):
                value = _as_number(raw_block.get("value"))
                if value is None:
                    value = 20.0
                    notes.append("Stoch RSI oversold value was not numeric; plain default 20 used in basis.")
                    basis = basis + " Plain default Stoch RSI 20 threshold because the claim gives no number."
                direction = "bullish"
                if op in BELOW_OPS or "死叉" in text or "cross_below" in lower:
                    direction = "bearish" if side == "short" else "bullish"
                elif "金叉" in text or "cross_above" in lower:
                    direction = "bullish"
                add(
                    {
                        "block": "stoch_rsi_cross",
                        "basis": basis,
                        "oversold": value,
                        "direction": direction,
                    }
                )
                continue
            if ind == "WILLIAMS_R":
                value = _as_number(raw_block.get("value"))
                if value is None:
                    raise SpecBlock("rule", "Williams %R threshold is missing from the claim.")
                if op in ABOVE_OPS or op in ("above", "over", "cross_above"):
                    spec_op = ">"
                elif op in BELOW_OPS or op in ("below", "under", "cross_below"):
                    spec_op = "<"
                else:
                    raise SpecBlock("rule", f"Williams %R comparison operator is not clear ({op or 'missing'}).")
                period = _as_int(raw_block.get("period")) or 14
                if _as_int(raw_block.get("period")) is None:
                    notes.append("Williams %R period not stated; plain default 14 used in basis.")
                    basis = basis + " Plain default 14-period Williams %R because the claim gives no period."
                add(
                    {
                        "block": "williams_r",
                        "basis": basis,
                        "period": period,
                        "op": spec_op,
                        "value": value,
                    }
                )
                continue
            if ind == "RSI":
                if "背离" in text or "diverg" in lower:
                    notes.append("RSI divergence mention ignored because it has no numeric threshold.")
                    continue
                value = _as_number(raw_block.get("value"))
                if op in ("cross_above", "cross_below") or "金叉" in text or "死叉" in text or "cross" in lower:
                    level = value if value is not None else (30.0 if side == "long" else 70.0)
                    direction = "bullish" if side == "long" else "bearish"
                    if op == "cross_above" or "金叉" in text:
                        direction = "bullish"
                    elif op == "cross_below" or "死叉" in text:
                        direction = "bearish"
                    item = {"block": "rsi_cross", "basis": basis, "period": 14, "level": level, "direction": direction}
                    add(item)
                    continue
                threshold = value
                if threshold is None:
                    if op in BELOW_OPS or side == "long":
                        threshold = 30.0
                    else:
                        threshold = 70.0
                    notes.append("RSI threshold was not numeric; plain default 30/70 used in basis.")
                    basis = basis + " Plain default RSI 30/70 threshold because the claim gives no number."
                spec_op = "<" if op in BELOW_OPS else ">"
                rsi_period = _as_int(raw_block.get("period")) or 14
                if _as_int(raw_block.get("period")) is None:
                    notes.append("RSI period not stated; plain default 14 used in basis.")
                    basis = basis + " Plain default 14-period RSI because the claim gives no period."
                add({"block": "rsi_threshold", "basis": basis, "period": rsi_period, "op": spec_op, "value": threshold})
                continue
            if ind in ("EMA", "MA", "SMA"):
                add(_map_ma_block(ind_name=ind, op=op, text=text, side=side, basis=basis, notes=notes))
                continue
            if ind == "MACD":
                if "背离" in text or "diverg" in lower or "macd" in lower:
                    params = _parse_macd_params(text)
                    if params is None:
                        params = (12, 26, 9)
                        basis = basis + " Plain default MACD parameters 12/26/9 because the claim gives no numbers."
                    fast, slow, signal = params
                    add(
                        {
                            "block": "macd_triple_divergence",
                            "basis": basis,
                            "fast": fast,
                            "slow": slow,
                            "signal": signal,
                            "confirmation_bars": 2,
                        }
                    )
                    continue
                notes.append("MACD mention without a separate condition ignored.")
                continue
            if ind == "SUPPORT_RESISTANCE":
                add(
                    {
                        "block": "support_resistance",
                        "basis": basis + " Plain default 20-bar swing-pivot lookback.",
                        "lookback": 20,
                        "level": "auto",
                        "mode": "auto",
                    }
                )
                continue
            notes.append(f"Informational condition ignored ({kind} / {ind or 'no indicator'}).")
            continue
        if kind == "breakout":
            if ind in ("MA", "EMA", "SMA"):
                add(_map_ma_block(ind_name=ind, op=op, text=text, side=side, basis=basis, notes=notes))
                continue
            if ind and ind not in ("PRICE", "HIGH", "LOW", "CLOSE", "OPEN", "RANGE", ""):
                raise SpecBlock("rule", f"Unsupported breakout indicator: {ind}.")
            lookback = 20
            level = "high" if op in ABOVE_OPS else ("low" if op in BELOW_OPS else "auto")
            if op not in ABOVE_OPS and op not in BELOW_OPS:
                level = "high" if side == "long" else "low"
            nums = [int(n) for n in re.findall(r"(\d+)\s*(?:根|日|天|bar|bars)", text, re.I)]
            if nums:
                lookback = max(2, nums[0])
            add(
                {
                    "block": "breakout",
                    "basis": basis + " Plain default 20-bar breakout lookback when the claim gives no number."
                    if not nums
                    else basis,
                    "lookback": lookback,
                    "level": level,
                }
            )
            continue
        if kind == "price_action":
            action_words = r"(?:\bbuy(?:ing)?\b|\bshort(?:ing)?\b|\bsell(?:ing)?\b|\blong\b|\benter\b|\bentry\b|买入|卖出|做多|做空|进场|开仓)"
            if text and not re.search(action_words, lower):
                raise SpecBlock("rule", "Entry sentence describes market behavior but gives no executable buy or sell action.")
            if "expir" in lower and re.search(r"\b(buy|buying|short|shorting|sell|selling)\b", lower):
                offset = _parse_futures_expiration(text)
                if offset is not None:
                    add(
                        {
                            "block": "futures_expiration_entry",
                            "basis": basis + " WTI expiration date from CME rule: 3 CME business days before the 25th of the month before delivery.",
                            "exchange": "WTI",
                            "offset": offset,
                        }
                    )
                    continue
            if ind in ("SUPPORT_RESISTANCE", "SUPPORT", "RESISTANCE", "LEVEL"):
                level = "resistance" if ("resistance" in lower or op in ABOVE_OPS or side == "short") else "support"
                mode = "breakout" if op in BELOW_OPS and side == "long" else "bounce"
                add(
                    {
                        "block": "support_resistance",
                        "basis": basis + " Plain default 20-bar swing-pivot lookback.",
                        "lookback": 20,
                        "level": level,
                        "mode": mode,
                    }
                )
                continue
            if ind in ("RANGE",):
                notes.append("Range comment without a concrete price-action trigger ignored.")
                continue
            pattern = "engulfing" if ("engulf" in lower or "吞没" in text) else "close_beyond_range"
            add(
                {
                    "block": "price_action",
                    "basis": basis,
                    "pattern": pattern,
                }
            )
            continue
        if kind == "crossover":
            if ind in ("RSI", "STOCH_RSI"):
                value = _as_number(raw_block.get("value"))
                level = value if value is not None else 30.0
                direction = "bullish" if op in ABOVE_OPS or side == "long" else "bearish"
                add({"block": "rsi_cross", "basis": basis, "period": 14, "level": level, "direction": direction})
                continue
            periods = _parse_periods(text) or [10, 20]
            fast, slow = (periods[0], periods[1]) if len(periods) >= 2 else (periods[0], periods[0] * 2)
            direction = "bullish" if side == "long" else "bearish"
            add(
                {
                    "block": "ma_cross",
                    "basis": basis,
                    "ma_type": "ema" if ind == "EMA" else "sma",
                    "fast_period": fast,
                    "slow_period": slow,
                    "direction": direction,
                }
            )
            continue
        notes.append(f"Unsupported entry block ignored: {kind}.")
        if kind not in ("breakout", "pullback", "indicator_condition", "price_action", "divergence", "crossover"):
            raise SpecBlock("rule", f"No existing backtest entry block matches the claim entry rule ({kind or 'unknown'} / {ind or 'no indicator'}).")

    # Breakout and pullback are often two translations of one "breakout then
    # pullback" sentence. Keep the pullback resume rule to avoid requiring both
    # conditions on the same bar.
    if any(b.get("block") == "pullback" for b in blocks) and any(b.get("block") == "breakout" for b in blocks):
        blocks = [b for b in blocks if b.get("block") != "breakout"]
        notes.append("Breakout and pullback were stated together; kept the pullback resume entry.")

    if not blocks:
        raise SpecBlock("rule", "Entry rule has no supported executable block.")
    return blocks, notes


def _map_stop(stop: dict[str, Any], side: str, notes: list[str]) -> dict[str, Any]:
    block = str(stop.get("block") or "").strip().lower()
    ind = str(stop.get("indicator") or "").strip().lower()
    op = str(stop.get("operator") or "").strip().lower()
    value = _as_number(stop.get("value"))
    text = _one_line(stop.get("text"))
    basis = f"Cluster representative stop rule: {text}" if text else "Cluster representative stop rule."

    if block == "atr" or ind == "atr":
        if value is None:
            value = 1.0
            notes.append("ATR stop multiplier was not numeric; plain default 1.0 used in basis.")
            basis = basis + " Plain default 1.0 ATR multiplier because the claim gives no number."
        spec: dict[str, Any] = {
            "block": "signal_bar_extreme_atr",
            "basis": basis,
            "atr_mult": value,
            "atr_method": "sma",
        }
        period = _as_int(stop.get("period"))
        if period is not None and period >= 1:
            spec["atr_period"] = period
        return spec
    if block == "price_level":
        expected_ind = "low" if side == "long" else ("high" if side == "short" else None)
        expected_op = "below" if side == "long" else ("above" if side == "short" else None)
        notes.append("Stop uses a price-level rule; plain default signal-bar extreme used in basis.")
        return {
            "block": "signal_bar_extreme",
            "basis": basis + " Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).",
        }
    raise SpecBlock("rule", f"No existing backtest stop block matches the claim stop rule ({block or 'unknown'} / {ind or 'no indicator'}).")


def _map_target(
    target: dict[str, Any], side: str, notes: list[str], context: str = ""
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    block = str(target.get("block") or "").strip().lower()
    ind = str(target.get("indicator") or "").strip().lower()
    op = str(target.get("operator") or "").strip().lower()
    text = _one_line(target.get("text"))
    lower = text.lower()
    basis = f"Cluster representative target rule: {text}" if text else "Cluster representative target rule."
    combined = " ".join([text, context]).lower()

    if block == "percentage":
        if re.search(r"average\s+(?:loss|gain)|has\s+resulted|over\s+\d+\s+trades|returns?\s+on\s+the", lower):
            notes.append("Claimed result percentage was not used as a target; target left none.")
            exp_offset = _parse_futures_expiration(text, "exit")
            if exp_offset is not None:
                return (
                    {"block": "none", "basis": basis + " Reported result percentage is not a target; event exit is modeled as an exit block."},
                    [
                        {
                            "block": "futures_expiration_exit",
                            "basis": basis + " WTI expiration date from CME rule: 3 CME business days before the 25th of the month before delivery.",
                            "exchange": "WTI",
                            "offset": exp_offset,
                        }
                    ],
                )
            raise SpecBlock("rule", "Percentage in the claim is a reported result, not an executable exit target.")
        raise SpecBlock("rule", "Percentage target is not anchored to entry price in a reproducible way in the claim.")
    if block == "r_multiple":
        value = _as_number(target.get("value"))
        if value is None or value <= 0:
            raise SpecBlock("rule", "R-multiple target has no explicit positive value in the claim.")
        fraction = _as_number(target.get("fraction"))
        if fraction is None:
            fraction = 1.0
        if fraction <= 0 or fraction > 1:
            raise SpecBlock("rule", "Target fraction is outside (0, 1].")
        if abs(fraction - 1.0) > 1e-9:
            raise SpecBlock("rule", "Partial R target does not sum to 1.0; the remaining target is not given.")
        return (
            {
                "block": "r_ladder",
                "basis": basis,
                "breakeven_after_first": False,
                "legs": [{"r_multiple": value, "fraction": fraction}],
            },
            [],
        )
    if block == "swing_level":
        return (
            {
                "block": "swing_level",
                "basis": basis,
                "level": target.get("level", "auto"),
                "lookback": int(target.get("lookback", 20)),
                "pivot": int(target.get("pivot", 2)),
            },
            [],
        )
    if block == "price_level":
        notes.append("Target uses a relative price level; plain default 2R target used in basis.")
        return (
            {
                "block": "r_ladder",
                "basis": basis + " Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.",
                "breakeven_after_first": False,
                "legs": [{"r_multiple": 2.0, "fraction": 1.0}],
            },
            [],
        )
    if block == "exit_condition":
        if "sell the next open" in combined or "selling the next open" in combined:
            return (
                {"block": "none", "basis": basis + " Exit is the stated next open; no fixed price target."},
                [
                    {
                        "block": "next_open_exit",
                        "basis": basis + " Sell at the next open after entry.",
                    }
                ],
            )
        if "buy the open and sell the close" in combined or "covers at that session" in combined:
            return (
                {"block": "none", "basis": basis + " Exit is the stated session close; no fixed price target."},
                [
                    {
                        "block": "same_bar_close_exit",
                        "basis": basis + " Sell at the close of the entry session.",
                    }
                ],
            )
        if "200-day moving average" in combined and "price below" in combined and (
            "get out" in combined or "sell" in combined
        ):
            return (
                {
                    "block": "none",
                    "basis": basis + " Exit is the stated 200-day moving average rule; no fixed price target.",
                },
                [
                    {
                        "block": "ema_exit",
                        "basis": basis + " Quote: price below the 200-day moving average, get out (sell).",
                        "ma_type": dflt.PLAIN_MOVING_AVERAGE_TYPE,
                        "period": 200,
                        "relation": "below",
                    }
                ],
            )
        if "inclusion" in lower:
            raise SpecBlock(
                "rule",
                "Exit is tied to a Nasdaq-100 index-inclusion event; no historical additions calendar or constituent stock data is stored, and QQQ is not the stock being added.",
            )
        if "immediately go long" in lower:
            raise SpecBlock(
                "rule",
                "Rule has two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec.",
            )
        if re.search(
            r"\bclose\s+above\s+(?:the\s+)?(?:preceding|previous|prior)\s+close\b",
            lower,
        ):
            return (
                {"block": "none", "basis": basis + " Previous-close exit is modeled as an exit block; no price target."},
                [
                    {
                        "block": "prev_close_exit",
                        "basis": basis + " Daily close is above the preceding close; sell at the next open.",
                        "lookback": 1,
                    }
                ],
            )
        cal = _parse_calendar_rule(text, mode="exit")
        cal_basis = basis
        if cal is None:
            m = re.search(
                r"sell(?:s|ing)?\s+at\s+the\s+close\s+of\s+the\s+(first|second|third|fourth|fifth)\s+trading\s+day\s+in\s+("
                + "|".join(MONTH_WORDS)
                + r")",
                combined,
            )
            if m:
                cal = {
                    "rule": "nth_trading_day",
                    "month": MONTH_WORDS[m.group(2)],
                    "nth": ORDINAL_WORDS[m.group(1)],
                }
                cal_basis = basis + " Stated exit: " + _one_line(m.group(0), 200) + "."
        if cal is not None:
            return (
                {"block": "none", "basis": cal_basis + " Calendar exit is modeled as an exit block; no price target."},
                [
                    {
                        "block": "calendar_exit",
                        "basis": cal_basis + " Exit at the close when the bar matches the stated calendar date.",
                        **cal,
                    }
                ],
            )
        exp_offset = _parse_futures_expiration(text, "exit")
        if exp_offset is not None and ("sell" in lower or "cover" in lower or "exit" in lower or "close" in lower):
            return (
                {"block": "none", "basis": basis + " Event exit is modeled as an exit block; no price target."},
                [
                    {
                        "block": "futures_expiration_exit",
                        "basis": basis + " WTI expiration date from CME rule: 3 CME business days before the 25th of the month before delivery.",
                        "exchange": "WTI",
                        "offset": exp_offset,
                    }
                ],
            )
        if "following trading day" in lower or "next trading day" in lower or "next day" in lower:
            return (
                {"block": "none", "basis": basis + " Time exit is modeled as an exit block; no price target."},
                [
                    {
                        "block": "time_exit",
                        "basis": basis + " Exit at the close of the next trading bar after entry.",
                        "bars": 1,
                    }
                ],
            )
        if ind == "williams_r":
            value = _as_number(target.get("value"))
            if value is None:
                raise SpecBlock("rule", "Williams %R exit threshold is missing from the claim.")
            if op in ABOVE_OPS or op in ("above", "over"):
                spec_op = ">"
            elif op in BELOW_OPS or op in ("below", "under"):
                spec_op = "<"
            else:
                raise SpecBlock("rule", f"Williams %R exit operator is not clear ({op or 'missing'}).")
            period = _as_int(target.get("period")) or 14
            if _as_int(target.get("period")) is None:
                notes.append("Williams %R exit period not stated; plain default 14 used in basis.")
                basis = basis + " Plain default 14-period Williams %R exit because the claim gives no period."
            exits: list[dict[str, Any]] = []
            if re.search(r"\b(?:yesterday'?s|prior|previous)\s+high\b|\bhigher\s+than\s+yesterday'?s\s+high\b", lower):
                exits.append(
                    {
                        "block": "prev_high_exit",
                        "basis": basis + " Sell when today's close is above yesterday's high.",
                        "lookback": 1,
                    }
                )
            exits.append(
                {
                    "block": "williams_r_exit",
                    "basis": basis + " Sell when Williams %R closes above the stated threshold.",
                    "period": period,
                    "op": spec_op,
                    "value": value,
                }
            )
            return (
                {"block": "none", "basis": basis + " Exit is set by the stated rule; no fixed price target."},
                exits,
            )
        if ind in ("ema", "sma", "ma"):
            periods = _parse_periods(text)
            period = periods[0] if periods else (9 if ind == "ema" else 20)
            ma_type = "ema" if ind == "ema" else "sma"
            if not periods:
                notes.append("Exit MA period was not numeric; plain default used in basis.")
                basis = basis + f" Plain default {period}-period {ma_type.upper()} exit because the claim gives no period."
            rel = "auto"
            if op in ABOVE_OPS:
                rel = "above"
            elif op in BELOW_OPS:
                rel = "below"
            return (
                {"block": "none", "basis": basis},
                [
                    {
                        "block": "ema_exit",
                        "basis": basis + f" Exit when price closes {rel if rel != 'auto' else 'against the trade side of'} {period}-period {ma_type.upper()}.",
                        "ma_type": ma_type,
                        "period": period,
                        "relation": rel,
                    }
                ],
            )
        if ind in ("close", "price", "") and re.search(
            r"\b(?:bounces?\s+back|rebounds?|pullback|profit|in\s+profit|trailing)\b",
            lower,
        ):
            notes.append("Exit uses a discretionary price bounce; plain default close_in_profit exit used in basis.")
            return (
                {"block": "none", "basis": basis},
                [
                    {
                        "block": "close_in_profit",
                        "basis": basis + " Plain default close_in_profit exit because the claim states a discretionary price-bounce exit without an indicator threshold.",
                    }
                ],
            )
        raise SpecBlock("rule", f"No existing backtest exit condition matches the claim target rule ({ind or 'no indicator'}).")
    raise SpecBlock("rule", f"No existing backtest target block matches the claim target rule ({block or 'unknown'}).")


def _resolve_market(
    asset_raw: Any,
    timeframe_raw: Any,
    root: Path,
) -> tuple[str, str, str, str]:
    if not asset_raw or not timeframe_raw:
        raise SpecBlock("rule", "Asset or timeframe is missing from the rule, so no market data can be selected.")
    asset = str(asset_raw).strip().upper()
    colliding_root = asset in STOCK_LABEL_FUTURES_ROOTS
    contract = contract_symbol_for(asset) if colliding_root else None
    if asset in ("GOLD", "XAU"):
        asset = "GLD"
    elif colliding_root and contract:
        asset = contract
    if asset == "ETH":
        asset = "ETH-USD"
    tf_raw = str(timeframe_raw).strip().lower()
    tf = TIMEFRAME_MAP.get(tf_raw)
    if tf is None:
        raise SpecBlock("data", f"No stored market data for unsupported timeframe {timeframe_raw!r}.", needed_data=[f"{asset} {tf_raw} bars."])
    if asset in ("BTC", "BTC-USD", "BTCUSDT"):
        if tf not in ("5m", "15m", "1h", "4h", "1d"):
            raise SpecBlock(
                "data",
                f"Stored Binance BTC data does not support timeframe {timeframe_raw!r}.",
                needed_data=[f"BTC-USD {timeframe_raw} bars."],
            )
        path = root / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet"
        if not path.exists():
            raise SpecBlock("data", "Stored Binance BTC 5m data file is missing.", needed_data=["BTC-USD 5m bars."])
        return "BTC-USD", "binance_btc", tf, "2017-08-17T00:00:00Z"
    path = root / "data" / "daily" / f"ticker={asset}" / "part.parquet"
    if tf in ("1d", "weekly", "monthly") and path.exists():
        return asset, "yahoo", tf, "1900-01-01T00:00:00Z"
    direct_intraday = root / "data" / "intraday" / f"interval={tf}" / f"symbol={asset}" / "part.parquet"
    intraday_path = root / "data" / "intraday" / "interval=5m" / f"symbol={asset}" / "part.parquet"
    if tf in ("5m", "15m", "1h", "4h", "1d") and direct_intraday.exists():
        return asset, "nasdaq_intraday", tf, "1900-01-01T00:00:00Z"
    if tf in ("5m", "15m", "1h", "4h", "1d") and intraday_path.exists():
        return asset, "nasdaq_intraday", tf, "1900-01-01T00:00:00Z"
    if colliding_root and contract:
        root_label = str(asset_raw).strip().upper()
        raise SpecBlock(
            "data",
            f"{date.today().isoformat()}: Stored {root_label} series is the wrong asset (stock ticker); "
            f"{contract} contract series is not stored for {timeframe_raw}.",
            needed_data=[f"{contract} {tf} bars for the rule window."],
        )
    if tf not in ("1d", "weekly", "monthly"):
        raise SpecBlock(
            "data",
            f"No stored {timeframe_raw!r} data for {asset}; the engine has no intraday series for this asset.",
            needed_data=[f"{asset} {tf} bars for the rule window."],
        )
    raise SpecBlock(
        "data",
        f"No stored daily data file for ticker {asset}.",
        needed_data=[f"{asset} daily bars for the rule window."],
    )


def _entry_timing(claim: dict[str, Any]) -> str:
    text = " ".join(
        [
            str(claim.get("entry_rule") or ""),
            " ".join(str(b.get("text") or "") for b in (claim.get("rules_normalised") or {}).get("entry_blocks") or []),
        ]
    ).lower()
    if re.search(r"buy at the open|at the opening price|buy the open|buying at the open|opening price|开盘", text):
        return "next_open"
    if re.search(r"close of bar|at the close|buying the close|buy the close|on the close|收盘|收在", text):
        return "close_of_bar"
    return "next_open"


def _base_meta(claim: dict[str, Any]) -> dict[str, Any]:
    meta = {
        "claim_id": claim.get("claim_id"),
        "channel": claim.get("channel") or "",
        "title": claim.get("title") or "",
        "source_url": claim.get("source_url"),
    }
    if claim.get("source_type"):
        meta["source_type"] = claim.get("source_type")
    if claim.get("published_at"):
        meta["published_at"] = claim.get("published_at")
    return meta


def _blocked_spec(claim: dict[str, Any], rn: dict[str, Any], exc: SpecBlock) -> dict[str, Any]:
    spec = _base_meta(claim)
    direction, source = infer_direction(rn)
    spec.update(
        {
            "status": "blocked",
            "rule_source": "quoted",
            "asset": rn.get("asset"),
            "timeframe": TIMEFRAME_MAP.get(str(rn.get("timeframe") or "").lower(), rn.get("timeframe")),
            "blocker": exc.blocker,
            "blocked_reason": exc.reason,
        }
    )
    if direction is not None and source is not None:
        spec["direction_source"] = source
    if exc.blocker == "indicator":
        if exc.indicator:
            spec["indicator"] = exc.indicator
        else:
            names = _unsupported_indicator_names(rn)
            spec["indicator"] = ", ".join(names) if names else "unknown"
    if exc.needed_data:
        spec["needed_data"] = exc.needed_data
    spec["notes"] = [_one_line(claim.get("quoted_text"), 500)]
    return spec


def generate_spec(cluster: dict[str, Any], *, root: str | Path = ".") -> dict[str, Any]:
    """Return one validated spec dict (ready or blocked) for a cluster representative."""
    root = Path(root)
    rep = cluster.get("representative") or {}
    rn = rep.get("rules_normalised") or {}
    try:
        return _generate_ready_or_blocked(cluster, root=root)
    except SpecBlock as exc:
        spec = _blocked_spec(rep, rn, exc)
        return validate_spec(spec)


def _generate_ready_or_blocked(cluster: dict[str, Any], *, root: Path) -> dict[str, Any]:
    rep = cluster.get("representative") or {}
    rn = rep.get("rules_normalised") or {}
    is_blog = str(rep.get("source_type") or "") == "blog"
    if not rn.get("entry_blocks") or not rn.get("target_rule"):
        raise SpecBlock("rule", "Rule still has a null entry, stop, or target field.")
    if not rn.get("stop_rule") and not is_blog:
        raise SpecBlock("rule", "Rule still has a null entry, stop, or target field.")

    unsupported = _unsupported_indicator_names(rn)
    if unsupported:
        raise SpecBlock(
            "indicator",
            "Rule needs indicator(s) the existing backtest engine does not support: " + ", ".join(unsupported) + ".",
            indicator=", ".join(unsupported),
        )

    direction, direction_source = infer_direction(rn)
    if direction is None or direction_source is None:
        raise SpecBlock("rule", "Direction is missing and cannot be inferred from the entry rule.")
    side = direction
    raw_tf = rn.get("timeframe")
    chart_tf = TIMEFRAME_MAP.get(str(raw_tf or "").lower())

    asset_raw = _effective_asset(rep, rn)
    try:
        asset, venue, timeframe, data_start = _resolve_market(asset_raw, raw_tf, root)
    except SpecBlock as exc:
        spec = _blocked_spec(rep, rn, exc)
        if direction_source is not None:
            spec["direction_source"] = direction_source
        return validate_spec(spec)

    notes: list[str] = []
    if str(asset_raw or "").strip().upper() in ("GOLD", "XAU", "GC"):
        notes.append("Claim says GOLD; Yahoo GLD ETF daily bars are used as the stored gold daily series.")
    context = " ".join(
        str(rep.get(k) or "")
        for k in ("title", "quoted_text", "entry_rule", "exit_rule", "stop_rule", "target_rule")
    )
    entry_blocks, entry_notes = _map_entry_blocks(rn, chart_tf, side, context=context)
    notes.extend(entry_notes)
    stop_rule_norm = rn.get("stop_rule") or {}
    if not stop_rule_norm and is_blog:
        notes.append("Blog claim gives no explicit stop; plain default signal-bar extreme stop used in basis.")
        stop_rule_norm = {
            "block": "price_level",
            "indicator": None,
            "operator": None,
            "period": None,
            "value": None,
            "unit": "price",
            "text": "Plain default signal-bar extreme stop because the claim states no explicit stop.",
        }
    stop_block = _map_stop(stop_rule_norm, side, notes)
    target_block, exit_blocks = _map_target(rn.get("target_rule") or {}, side, notes, context=context)

    spec = _base_meta(rep)
    spec.update(
        {
            "status": "ready",
            "rule_source": "mixed",
            "direction_source": direction_source,
            "asset": asset,
            "venue": venue,
            "timeframe": timeframe,
            "data": {"start": data_start, "end": None},
            "side": side,
            "entry_timing": _entry_timing(rep),
            "entry": entry_blocks,
            "exit": exit_blocks,
            "stop": stop_block,
            "target": target_block,
            "sizing": {
                "mode": "fixed_risk",
                "risk_pct": 1.0,
                "initial_equity": 10000.0,
                "leverage_mode": "spot_1x" if venue == "binance_btc" else "no_leverage",
                "max_leverage": 1.0,
            },
            "costs": {"fee_rate": 0.0005, "slippage_ticks": 1, **default_costs_for_asset(asset)},
            "notes": [
                "Generated automatically from the top claim cluster representative.",
                f"Cluster repeat_count: {cluster.get('repeat_count')}.",
                f"Source videos: {cluster.get('source_video_count', len(cluster.get('source_videos') or []))}; latest claim date: {cluster.get('latest_date') or 'unknown'}.",
                *notes,
            ],
        }
    )
    return validate_spec(spec)


def generate_spec_for_cluster(cluster: dict[str, Any], *, root: str | Path = ".") -> dict[str, Any]:
    return generate_spec(cluster, root=root)


def _yaml_clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _yaml_clean(v) for k, v in value.items() if k not in ("start_ts", "end_ts")}
    if isinstance(value, list):
        return [_yaml_clean(v) for v in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def yaml_text(spec: dict[str, Any]) -> str:
    return yaml.safe_dump(_yaml_clean(spec), sort_keys=False, allow_unicode=True, width=120)


def make_specs(
    *,
    root: str | Path = ".",
    clusters_path: str | Path | None = None,
    specs_dir: str | Path | None = None,
    per_channel: int = 8,
    overall: int = 40,
    overwrite: bool = False,
    dry_run: bool = False,
    channel_filter: str | list[str] | None = None,
) -> dict[str, Any]:
    root = Path(root)
    clusters_file = Path(clusters_path) if clusters_path else root / "data" / "claims" / "clusters.json"
    out_dir = Path(specs_dir) if specs_dir else root / "specs"
    doc = json.loads(clusters_file.read_text(encoding="utf-8"))
    if channel_filter:
        tokens = [channel_filter] if isinstance(channel_filter, str) else list(channel_filter)
        allowed: set[str] = set()
        for token in tokens:
            for part in str(token).split(","):
                if part.strip():
                    allowed.add(part.strip().casefold())
        if allowed:
            doc = dict(doc)
            doc["clusters"] = [
                c for c in (doc.get("clusters") or [])
                if str(c.get("channel_slug") or "").casefold() in allowed
            ]
    priority_map: dict[str, int] | None = None
    excluded_ids: set[str] = set()
    queue_doc: dict[str, Any] | None = None
    if (root / "data" / "scorecards" / "index.json").is_file():
        queue_doc = build_queue(root, doc, specs_dir=out_dir)
        priority_map = dict(queue_doc.get("priority_by_cluster") or {})
        excluded_ids = set(queue_doc.get("excluded_cluster_ids") or [])
    uncapped_slugs = set((queue_doc or {}).get("credible_channel_slugs") or [])
    selected = select_top_clusters(
        doc,
        per_channel=per_channel,
        overall=overall,
        priority=priority_map,
        excluded=excluded_ids,
        uncapped_channels=uncapped_slugs,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[dict[str, Any]] = []
    existing: list[str] = []
    ready_count = 0
    blocked_count = 0
    indicators: dict[str, int] = {}
    blockers: dict[str, int] = {}
    for cluster in selected:
        rep_id = str(cluster.get("representative_claim_id") or "")
        spec_path = out_dir / f"{rep_id}.yaml"
        if spec_path.exists() and not overwrite:
            existing.append(rep_id)
            continue
        spec = generate_spec_for_cluster(cluster, root=root)
        if not dry_run:
            spec_path.write_text(yaml_text(spec), encoding="utf-8")
        created.append(
            {
                "claim_id": rep_id,
                "cluster_id": cluster.get("cluster_id"),
                "channel_slug": cluster.get("channel_slug"),
                "repeat_count": cluster.get("repeat_count"),
                "status": spec.get("status"),
                "blocker": spec.get("blocker"),
                "indicator": spec.get("indicator"),
                "direction_source": spec.get("direction_source"),
                "spec_path": str(spec_path.relative_to(root)) if spec_path.is_relative_to(root) else str(spec_path),
            }
        )
        if spec.get("status") == "ready":
            ready_count += 1
        else:
            blocked_count += 1
            blocker = str(spec.get("blocker") or "unknown")
            blockers[blocker] = blockers.get(blocker, 0) + 1
            if spec.get("indicator"):
                ind = str(spec.get("indicator"))
                indicators[ind] = indicators.get(ind, 0) + 1
    return {
        "selected": len(selected),
        "created": len(created),
        "existing_skipped": len(existing),
        "skipped_black_band_repeat": int((queue_doc or {}).get("skipped_black_band_repeat") or 0),
        "skipped_already_tested": int((queue_doc or {}).get("already_tested_clusters") or 0),
        "ready": ready_count,
        "blocked": blocked_count,
        "blockers": dict(sorted(blockers.items())),
        "indicators": dict(sorted(indicators.items())),
        "specs": created,
        "existing_claim_ids": existing,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate YAML specs from top claim clusters.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument("--clusters", default="", help="Path to clusters.json (default: data/claims/clusters.json)")
    parser.add_argument("--specs-dir", default="", help="Output specs dir (default: specs)")
    parser.add_argument("--per-channel", type=int, default=8)
    parser.add_argument("--overall", type=int, default=40)
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing spec files")
    parser.add_argument("--channel", default="", help="Only generate specs for these comma-separated channel slugs")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        summary = make_specs(
            root=root,
            clusters_path=args.clusters or None,
            specs_dir=args.specs_dir or None,
            per_channel=args.per_channel,
            overall=args.overall,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
            channel_filter=args.channel or None,
        )
    except (OSError, ValueError, SpecBlock) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
