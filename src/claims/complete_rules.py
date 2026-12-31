"""Stricter complete-rule detection and rule normalisation (Phase 3 coverage pass).

A claim is testable only when the same window (or its widened context) has
explicit content for all four parts:

1. entry condition (action plus a concrete condition/level/indicator),
2. invalidation or stop (stop keyword plus a concrete level/comparison/indicator),
3. target or exit (target/exit keyword plus a concrete level/number/condition),
4. a timeframe or an asset.

All patterns cover English and Chinese numbers, comparisons and indicator names.
Missing parts stay None; nothing is guessed.
"""

from __future__ import annotations

import re
from typing import Any

from .chinese import (
    CN_NUM,
    ZH_COMPARISON_ABOVE,
    ZH_ENTRY_ACTION,
    ZH_EXIT_ACTION,
    ZH_MA_SHORTHAND,
    ZH_STOP_KEYWORD,
    ZH_TARGET_KEYWORD,
    normalize_for_detection,
)

_NUM = r"(?:\d+(?:\.\d+)?|[零〇一二三四五六七八九十百千万两]+)"
NUMBER_RE = re.compile(rf"(?<![A-Za-z0-9])(?:\d+(?:\.\d+)?|百分之\s*{_NUM}|{_NUM}\s*(?:倍|成|个点|点|美元|块|元))")

# ---------------------------------------------------------------------------
# Vocabulary (English + Chinese)
# ---------------------------------------------------------------------------

_EN = r"(?<![A-Za-z0-9])"
_EN_END = r"(?![A-Za-z0-9])"

INDICATOR_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("MACD", re.compile(rf"{_EN}MACD{_EN_END}", re.I)),
    ("STOCH_RSI", re.compile(rf"{_EN}Stoch(?:astic)?\s*RSI{_EN_END}|随机\s*RSI", re.I)),
    ("RSI", re.compile(rf"{_EN}RSI{_EN_END}", re.I)),
    ("WILLIAMS_R", re.compile(
        rf"{_EN}Williams\s*%?\s*R{_EN_END}|{_EN}Williams\s+Percent\s+Range{_EN_END}|"
        r"威廉姆斯?\s*%?\s*R|威廉指标",
        re.I,
    )),
    ("LINREG", re.compile(rf"{_EN}linear\s+regression\s+slope{_EN_END}|{_EN}linreg{_EN_END}|线性回归斜率", re.I)),
    ("ADX", re.compile(rf"{_EN}ADX{_EN_END}", re.I)),
    ("ATR", re.compile(rf"{_EN}ATR{_EN_END}", re.I)),
    ("EMA", re.compile(rf"{_EN}EMA{_EN_END}|exponential\s+moving\s+average(?:s)?|指数移动平均线", re.I)),
    ("SMA", re.compile(rf"{_EN}SMA{_EN_END}|simple\s+moving\s+average(?:s)?|简单移动平均线", re.I)),
    ("MA", re.compile(rf"{_EN}MA{_EN_END}|moving\s+average(?:s)?|均线|移动平均线|" + ZH_MA_SHORTHAND, re.I)),
    ("KDJ", re.compile(rf"{_EN}KDJ{_EN_END}", re.I)),
    ("VWAP", re.compile(rf"{_EN}VWAP{_EN_END}|成交量加权均价|均价线", re.I)),
    ("BOLLINGER", re.compile(rf"{_EN}bollinger(?:\s+bands?)?{_EN_END}|布林", re.I)),
    ("VOLUME", re.compile(rf"{_EN}volume{_EN_END}|成交量|放量|缩量|量能", re.I)),
    ("FIBONACCI", re.compile(rf"{_EN}fibonacci(?:\s+retracement)?{_EN_END}|{_EN}fib{_EN_END}|斐波那契", re.I)),
    ("OPENING_RANGE", re.compile(rf"{_EN}opening\s+range{_EN_END}|开盘区间|开盘后第一根", re.I)),
    ("DIVERGENCE", re.compile(rf"{_EN}divergence{_EN_END}|背离", re.I)),
    ("BREAKOUT", re.compile(
        rf"{_EN}(?:breakout|breakdown|breaks?\s+(?:above|below|out)|broken){_EN_END}|突破|跌破|站上|站下", re.I
    )),
    ("CROSS", re.compile(
        rf"{_EN}(?:golden\s+cross|death\s+cross|cross(?:es)?\s+(?:above|below|over|under)){_EN_END}|"
        r"金叉|死叉|上穿|下穿|交叉",
        re.I,
    )),
    ("SUPPORT_RESISTANCE", re.compile(
        rf"{_EN}(?:support|resistance|prior\s+high|prior\s+low|previous\s+high|previous\s+low|"
        rf"key\s+level|range\s+high|range\s+low){_EN_END}|支撑|阻力|前高|前低|关键位|区间上沿|区间下沿",
        re.I,
    )),
]

INDICATOR_RE = re.compile("|".join(f"(?:{p.pattern})" for _, p in INDICATOR_PATTERNS), re.I)

PRICE_TERM_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("low", re.compile(r"\b(?:low|day\s+low|session\s+low|bar\s+low|prior\s+low|previous\s+low)\b|最低点|最低价|低点|前低|下沿", re.I)),
    ("high", re.compile(r"\b(?:high|day\s+high|session\s+high|bar\s+high|prior\s+high|previous\s+high)\b|最高点|最高价|高点|前高|上沿", re.I)),
    ("close", re.compile(r"\bclose(?:s|d|ing)?\b|收盘|收在", re.I)),
    ("open", re.compile(r"\bopen(?:s|ing)?\b|开盘", re.I)),
    ("entry", re.compile(r"\bentry\b|买入价|进场价|开仓价", re.I)),
    ("range", re.compile(r"\brange\b|区间", re.I)),
    ("level", re.compile(r"\blevel\b|位置|价位", re.I)),
    ("value_area", re.compile(r"价值区|value\s+area|公允价|fair\s+value|POC", re.I)),
    ("order_block", re.compile(r"订单块|order\s*block|\bOB\b", re.I)),
    ("consequent_encroachment", re.compile(r"\bconsequent\s+encroachment\b", re.I)),
    ("fvg", re.compile(r"\b(?:fair\s+value\s+gap|fvg|fairway\s+gap)\b", re.I)),
    ("imbalance", re.compile(r"\b(?:volume\s+(?:imbalance|balance)|imbalance|inefficiency|buy[-\s]?side\s+(?:imbalance|liquidity)|sell[-\s]?side\s+(?:imbalance|liquidity)|siby|bizy)\b", re.I)),
    ("price", re.compile(r"\bprice\b|价格|股价|币价|价位", re.I)),
]

PRICE_TERM_RE = re.compile("|".join(f"(?:{p.pattern})" for _, p in PRICE_TERM_PATTERNS), re.I)

COMPARISON_ABOVE_RE = re.compile(
    r"\b(?:above|over|greater\s+than|higher\s+than|breaks?\s+above|closes?\s+above|"
    r"cross(?:es)?\s+(?:above|over)|>)\b|高于|超过|站上|上穿|上破|上方|上面|之上|突破|越过|"
    + ZH_COMPARISON_ABOVE,
    re.I,
)
COMPARISON_BELOW_RE = re.compile(
    r"\b(?:below|under|less\s+than|lower\s+than|breaks?\s+below|closes?\s+below|"
    r"cross(?:es)?\s+below|<)\b|低于|跌破|下穿|下破|下方|下面|之下|失守",
    re.I,
)
COMPARISON_RE = re.compile(f"(?:{COMPARISON_ABOVE_RE.pattern})|(?:{COMPARISON_BELOW_RE.pattern})", re.I)
TRIGGER_RE = re.compile(
    r"\b(?:when|if|before|after|once|whenever|on|upon|"
    r"confirm(?:s|ed|ation)?|pullback|pull\s+back|"
    r"retest|bounce|test(?:s|ed)?|touch(?:es|ed)?|reach(?:es|ed)?|approach(?:es|ed)?)\b|"
    r"当|如果|一旦|在|回踩|回抽|回调|反弹|确认|收在|收盘|形成|出现|接近|触及|达到|涨到|跌到|守住|失守|等到|站稳",
    re.I,
)

ENTRY_ACTION_RE = re.compile(
    r"(?<![\w-])(?:buy|buying|bought)(?![\w-])(?!\s+stops?\b)|"
    r"\b(?:enter|entering|go\s+long|go\s+short|sell\s+short|"
    r"open(?:s|ed)?\s+(?:a\s+)?(?:long|short|position)|"
    r"initiat(?:e|es|ed)\s+(?:a\s+)?(?:long|short)(?:\s+position)?|"
    r"(?:buy|sell)\s+(?:limit|stop)\s*(?:order)?|"
    r"long\s+entry|short\s+entry|buy\s+signal|sell\s+signal)\b|"
    r"(?<![\w-])(?:short|shorts|shorted)(?![\w-])(?!\s+term\b)|"
    + ZH_ENTRY_ACTION,
    re.I,
)
PROSE_ENTRY_ACTION_RE = re.compile(
    r"(?<![\w-])(?:buy|buys|buying|bought)(?![\w-])(?!\s+stops?\b)(?!\s*(?:and|or|/)\s*sell\b)|"
    r"(?<![\w-])(?:enter|enters|entering|go\s+long|go\s+short|goes\s+(?:long|short)|sell\s+short|"
    r"signals?\s+(?:a\s+)?purchase|"
    r"invest(?:s|ed|ing)?\s+at\s+(?:the\s+)?(?:close|open)|"
    r"entry\s+is\s+at\s+(?:the\s+)?close\s+when|"
    r"open(?:s|ed)?\s+(?:a\s+)?(?:long|short|position)|"
    r"initiat(?:e|es|ed)\s+(?:a\s+)?(?:long|short)(?:\s+position)?|"
    r"(?:buy|sell)\s+(?:limit|stop)\s*(?:order)?|"
    r"long\s+entry|short\s+entry|buy\s+signal|sell\s+signal)\b|"
    r"(?<![\w-])(?:short|shorts|shorted)(?![\w-])(?!\s+term\b)|"
    + ZH_ENTRY_ACTION,
    re.I,
)

STOP_KEYWORD_RE = re.compile(
    r"\b(?:stop[\s-]?loss|stop[\s-]?out|stop\s+(?:at|below|above|is|placed|goes)|initial\s+stop|"
    r"protective\s+stop|trailing\s+stop|invalidat(?:ed|ion|es)|invalid)\b|"
    + ZH_STOP_KEYWORD + r"|作废|失效",
    re.I,
)

TARGET_KEYWORD_RE = re.compile(
    r"\b(?:take[\s-]?profit|profit\s+target|price\s+target|target(?:s|ed)?)\b|"
    + ZH_TARGET_KEYWORD,
    re.I,
)

EXIT_ACTION_RE = re.compile(
    r"\b(?:exit|exiting|exited|close(?:s|d)?\s+(?:the\s+)?(?:position|trade)|"
    r"cover(?:s|ed|ing)?\s+(?:the\s+)?(?:short\s+)?(?:position|trade|shares)|"
    r"sell(?:ing)?\s+(?:half|all|part|some|the\s+(?:position|rest|long\s+position)|into|"
    r"at\s+(?:the\s+)?(?:close|open|target|resistance|support|high|low|price|\d)|\d+\s*%|"
    r"when|if|once|after)|hold(?:ing)?\s+(?:until|for|through)|"
    r"trail(?:ing)?\s+stop\s+(?:to|up|below|above)|move\s+(?:the\s+)?stop)\b|"
    + ZH_EXIT_ACTION + r"|就走|就卖|便走|就离场",
    re.I,
)
PROSE_EXIT_ACTION_RE = re.compile(
    r"(?<![\w-])(?:exit|exits|exiting|exited|sells|close(?:s|d)?\s+(?:the\s+)?(?:both\s+|all\s+)?(?:position|trade|trades|positions)|"
    r"close(?:s|d)?\s+(?:both|all)\s+(?:trades?|positions?)|"
    r"sell\s+signal|cover(?:s|ed|ing)?\s+(?:the\s+)?(?:short\s+)?(?:position|trade|shares)|"
    r"sell(?:s|ing)?\s+(?:half|all|part|some|them|it|the\s+(?:position|rest|long\s+position)|into|"
    r"at\s+(?:the\s+)?(?:close|open|target|resistance|support|high|low|price|\d)|\d+\s*%|"
    r"when|if|once|after)|hold(?:ing)?\s+(?:until|for|through)|"
    r"trail(?:ing)?\s+stop\s+(?:to|up|below|above)|move\s+(?:the\s+)?stop)\b|"
    + ZH_EXIT_ACTION + r"|就走|就卖|便走|就离场",
    re.I,
)
STOP_LEVEL_RE = re.compile(
    rf"(?:{NUMBER_RE.pattern})|(?:\d)|(?:%|％)|(?:\bATR\b)|(?:\bEMA\b)|(?:\bSMA\b)|(?:\bMA\b)|"
    r"均线|均价线|VWAP|前高|前低|高点|低点|最高|最低|收盘|开盘|\bclose\b|\bhigh\b|\blow\b|"
    r"support|resistance|支撑|阻力|斐波那契|fibonacci|开盘区间|opening\s+range|"
    r"价值区|公允价|订单块|order\s*block|entry|进场价|买入价|开仓价|入场价|"
    r"跌破|站上|收在|突破|回踩|打掉|扫掉|保本|"
    r"\b(?:consequent\s+encroachment|volume\s+(?:imbalance|balance)|"
    r"fair\s+value\s+gap|fvg|imbalance|inefficiency|liquidity(?:\s+pool)?|"
    r"daily\s+(?:high|low)|weekly\s+(?:high|low)|monthly\s+(?:high|low))\b",
    re.I,
)

PROSE_TARGET_LEVEL_RE = re.compile(
    rf"(?:{NUMBER_RE.pattern})|(?:\d)|(?:%|％)|(?:\bR\b)|(?:倍)|"
    r"\b(?:half|all|partial|trend|support|resistance|EMA|SMA|VWAP|close|"
    r"(?:at\s+the\s+close|on\s+the\s+close|closes?\s+(?:above|below))|"
    r"(?:prior|previous|swing|day|session|weekly|monthly|range)\s+(?:high|low))\b|"
    r"\b(?:sell\s+signal|exit\s+signal|cross(?:es)?\s+(?:above|below|over|under))\b|"
    r"\b(?:\d+|N)\s*(?:trading\s+)?(?:days?|weeks?|bars?|months?)\b|"
    r"\b(?:bounces?\s+back|rebounds?)\b|"
    r"\b(?:daily|weekly|monthly|nearest)\s+(?:high|low)\b|"
    r"\b(?:last\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|yesterday|today)['’]?s?\s+(?:high|low)\b|"
    r"一半|半|收盘|收在|前高|前低|新高|新低|最高|最低|高点|低点|均线|均价线|支撑|阻力|斐波那契|"
    r"开盘|趋势|跌破|站上|守住|失守",
    re.I,
)
TARGET_LEVEL_RE = re.compile(
    rf"(?:{NUMBER_RE.pattern})|(?:\d)|(?:%|％)|(?:\bR\b)|(?:倍)|"
    r"\b(?:half|all|partial|trend|support|resistance|EMA|SMA|VWAP|close|"
    r"(?:at\s+the\s+close|on\s+the\s+close|closes?\s+(?:above|below))|"
    r"(?:prior|previous|swing|day|session|weekly|monthly|range)\s+(?:high|low))\b|"
    r"\b(?:\d+|N)\s*(?:trading\s+)?(?:days?|weeks?|bars?|months?)\b|"
    r"\b(?:bounces?\s+back|rebounds?)\b|"
    r"\b(?:daily|weekly|monthly|nearest)\s+(?:high|low)\b|"
    r"\b(?:last\s+)?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|yesterday|today)['’]?s?\s+(?:high|low)\b|"
    r"一半|半|收盘|收在|前高|前低|新高|新低|最高|最低|高点|低点|均线|均价线|支撑|阻力|斐波那契|"
    r"开盘|趋势|跌破|站上|守住|失守",
    re.I,
)

CONDITION_CONTENT_RE = re.compile(
    rf"(?:{INDICATOR_RE.pattern})|(?:{PRICE_TERM_RE.pattern})|(?:{NUMBER_RE.pattern})|(?:\d)",
    re.I,
)

# ---------------------------------------------------------------------------
# Number and operator helpers
# ---------------------------------------------------------------------------


def _parse_num(token: str | None) -> float | None:
    if not token:
        return None
    from .extractor import parse_number_token

    value = parse_number_token(token)
    if value is None:
        return None
    return float(value)


def _nearby_operator(sentence: str, start: int, end: int) -> str | None:
    # Prefer an operator directly after the indicator (e.g. "ADX is above 50"),
    # otherwise take the nearest one before it (e.g. "breaks above the 200 EMA").
    suffix = sentence[end:min(len(sentence), end + 30)]
    suffix_checks: list[tuple[str, str]] = [
        (r"^\s*(?:is\s+|stays?\s+|remains?\s+)?(?:cross(?:es)?\s+(?:above|over)|上穿|金叉)", "cross_above"),
        (r"^\s*(?:is\s+|stays?\s+|remains?\s+)?(?:cross(?:es)?\s+below|下穿|死叉)", "cross_below"),
        (r"^\s*(?:is\s+|stays?\s+|remains?\s+)?(?:cross(?:es)?\s+(?:the\s+)?)", "cross_above"),
        (r"^\s*(?:is\s+|stays?\s+|remains?\s+)?(?:above|over|greater\s+than|higher\s+than)\b", "above"),
        (r"^\s*(?:is\s+|stays?\s+|remains?\s+)?(?:below|under|less\s+than|lower\s+than)\b", "below"),
        (r"^\s*(?:高于|超过|站上|站稳|上方|上穿|上破)", "above"),
        (r"^\s*(?:低于|跌破|下方|下穿|下破)", "below"),
    ]
    for pat, label in suffix_checks:
        if re.search(pat, suffix, re.I):
            return label
    prefix = sentence[max(0, start - 40):start]
    prefix_checks: list[tuple[str, str]] = [
        (r"\bcross(?:es)?\s+(?:above|over)\b|上穿|金叉", "cross_above"),
        (r"\bcross(?:es)?\s+below\b|下穿|死叉", "cross_below"),
        (r"\bbreaks?\s+above\b|突破", "breaks_above"),
        (r"\bbreaks?\s+below\b|跌破", "breaks_below"),
        (r"\b(?:above|over|greater\s+than|higher\s+than)\b|高于|超过|站上|站稳|上方", "above"),
        (r"\b(?:below|under|less\s+than|lower\s+than)\b|低于|下方", "below"),
    ]
    best: tuple[int, str] | None = None
    for pat, label in prefix_checks:
        for m in re.finditer(pat, prefix, re.I):
            if best is None or m.end() > best[0]:
                best = (m.end(), label)
    return best[1] if best else None


def _nearby_period(sentence: str, start: int, end: int, name: str) -> float | None:
    # Only accept a period attached to this indicator occurrence, not another
    # indicator in the same sentence (e.g. "200均线并且ADX" must not give ADX
    # period 200). Chinese shorthand "20日线" carries the period inside the
    # match; Arabic and Chinese numerals are both accepted.
    match_text = sentence[start:end]
    m_self = re.search(rf"({CN_NUM})\s*(?:日|天|周|周期)?\s*[线線]", match_text)
    if m_self:
        return _parse_num(m_self.group(1))
    prefix = sentence[max(0, start - 32):start]
    m = re.search(
        rf"(?:^|[^\d])({CN_NUM})\s*(?:(?:-|\s)*(?:period|day|bar|日|天|周期|根))?"
        r"(?:\s*[,and&]\s*\d+\s*)*(?:-|\s)*$",
        prefix,
        re.I,
    )
    if m:
        return _parse_num(m.group(1))
    # Lists such as "20, 50 and 100-period moving averages": use the nearest
    # (last) number in the prefix.
    nums = re.findall(rf"{CN_NUM}", prefix)
    if nums and re.search(r"[,and&\s-]+$", prefix, re.I):
        return _parse_num(nums[-1])
    suffix = sentence[end:min(len(sentence), end + 12)]
    m = re.search(rf"^\s*\(?\s*({CN_NUM})", suffix)
    if m:
        return _parse_num(m.group(1))
    return None


def _nearby_value(sentence: str, start: int, end: int) -> float | None:
    suffix = sentence[end:min(len(sentence), end + 32)]
    m = re.match(
        rf"\s*(?:(?:is|stays?|remains?|closes?|cross(?:es)?)\s+)?"
        rf"(?:above|over|greater\s+than|higher\s+than|below|under|less\s+than|lower\s+than|"
        rf">|<|高于|低于|超过|站上|跌破)\s*([-−]?{_NUM})",
        suffix,
        re.I,
    )
    if m:
        token = m.group(1)
        sign = -1.0 if token[0] in "-−" else 1.0
        raw = token[1:] if token[0] in "-−" else token
        value = _parse_num(raw)
        return sign * value if value is not None else None
    return None


def _nearest_indicator(sentence: str) -> tuple[str | None, float | None]:
    best: tuple[int, str] | None = None
    for name, pat in INDICATOR_PATTERNS:
        if name in ("DIVERGENCE", "BREAKOUT", "CROSS", "SUPPORT_RESISTANCE", "VOLUME", "OPENING_RANGE", "FIBONACCI"):
            continue
        m = pat.search(sentence)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), name)
    if not best:
        return None, None
    pos, name = best
    pat = next(p for n, p in INDICATOR_PATTERNS if n == name)
    match = pat.search(sentence, pos)
    period = _nearby_period(sentence, match.start(), match.end(), name) if match else None
    return name, period


def _nearest_price_term(sentence: str) -> str | None:
    best: tuple[int, str] | None = None
    for name, pat in PRICE_TERM_PATTERNS:
        m = pat.search(sentence)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), name)
    return best[1] if best else None


# ---------------------------------------------------------------------------
# Part detectors
# ---------------------------------------------------------------------------


def _entry_action_re(prose: bool) -> re.Pattern[str]:
    return PROSE_ENTRY_ACTION_RE if prose else ENTRY_ACTION_RE


def _exit_action_re(prose: bool) -> re.Pattern[str]:
    return PROSE_EXIT_ACTION_RE if prose else EXIT_ACTION_RE


def _target_level_re(prose: bool) -> re.Pattern[str]:
    return PROSE_TARGET_LEVEL_RE if prose else TARGET_LEVEL_RE


def _entry_action_present(sentence: str, prose: bool = False) -> bool:
    for match in _entry_action_re(prose).finditer(sentence):
        token = match.group(0).strip().lower()
        if token in ("short", "shorts", "shorted"):
            tail = sentence[match.start():]
            if re.match(
                r"short\s+(?:lookback|period|term|timeframe|time\s+frame|window|"
                r"moving|average|sma|ema|volatility|squeeze)\b",
                tail,
                re.I,
            ):
                continue
        return True
    return False


def _entry_eligible(sentence: str, prose: bool = False) -> bool:
    """A stop/target/exit sentence must not create entry-condition blocks."""
    if re.search(r"\bafter\s+entry\b|\bsell(?:s|ing)?\s+at\s+(?:the\s+)?next\s+open\b", sentence, re.I):
        return False
    if _entry_action_present(sentence, prose):
        return True
    if (
        STOP_KEYWORD_RE.search(sentence)
        or TARGET_KEYWORD_RE.search(sentence)
        or _exit_action_re(prose).search(sentence)
    ):
        return False
    return True


def _entry_clause(sentence: str, prose: bool = False) -> str:
    """Use only the entry part of a sentence that also states an exit."""
    if not prose:
        return sentence
    m = re.search(
        r"(?:,\s*|\s+)(?:and\s+)?(?:exits?|sell(?:s|ing)?|sell\s+signal|exit\s+signal|"
        r"close(?:s|d)?\s+(?:the\s+|both\s+|all\s+)?(?:position|trade|trades|positions))\b",
        sentence,
        re.I,
    )
    if m and sentence[:m.start()].strip():
        return sentence[:m.start()].strip()
    return sentence


def _exit_clause(sentence: str) -> str:
    """Use only the exit part when one sentence states entry and exit together."""
    if re.match(r"^\s*entry\b", sentence, re.I):
        m = re.search(r"(?:,\s*|\s+and\s+)(exit\b.*)$", sentence, re.I)
        if m:
            return sentence[m.start(1):].strip()
    m = re.search(r"\bentry\b.*?\b(?:and\s+)?(exit\b.*)$", sentence, re.I)
    if m:
        return sentence[m.start(1):].strip()
    m = re.search(
        r"\b(?:buy(?:s|ing)?|invest(?:s|ing|ed)?)\b.*?\b((?:and\s+)?sell(?:s|ing)?)\b",
        sentence,
        re.I,
    )
    if m:
        return sentence[m.start(1):].strip()
    return sentence

def _has_condition_content(sentence: str, prose: bool = False) -> bool:
    sentence = _entry_clause(sentence, prose)
    if re.match(r"^\s*(?:suppose|imagine|say)\b", sentence, re.I):
        return False
    if re.search(r"\b(?:a\s+)?reading\s+(?:below|above|under|over)\s+[-−]?\d", sentence, re.I) and not INDICATOR_RE.search(sentence):
        return False
    if INDICATOR_RE.search(sentence):
        if re.search(r"Williams\s*%?\s*R|Williams\s+Percent\s+Range", sentence, re.I) and not (
            COMPARISON_RE.search(sentence)
        ):
            pass
        else:
            return True
    if PRICE_TERM_RE.search(sentence) and re.search(
        r"\b(?:at|on)\s+(?:the\s+)?(?:(?:last|first|next|second|third|fourth|fifth|final)\s+)?"
        r"(?:close|open)\s+(?:on|of)\b",
        sentence,
        re.I,
    ) and re.search(
        r"\b(?:month|week|options|expiration|expiry|calendar\s+day|"
        r"january|february|march|april|may|june|july|august|september|october|november|december)\b",
        sentence,
        re.I,
    ):
        return True
    if prose and re.search(r"\b(?:short|long)[- ]term\s+average(?:s)?\b", sentence, re.I):
        return True
    if COMPARISON_RE.search(sentence) and (NUMBER_RE.search(sentence) or PRICE_TERM_RE.search(sentence)):
        return True
    if TRIGGER_RE.search(sentence) and PRICE_TERM_RE.search(sentence) and (
        NUMBER_RE.search(sentence) or COMPARISON_RE.search(sentence)
    ):
        return True
    # Written prose often states an event or a price term with when/after/once
    # without a numeric comparison ("buy when it is included", "buy at the
    # close after expiration").
    if TRIGGER_RE.search(sentence) and PRICE_TERM_RE.search(sentence):
        return True
    if TRIGGER_RE.search(sentence) and re.search(
        r"\b(?:included|inclusion|expiration|expiry|rebalance|opens?|closes?|bounces?|rebounds?|pulls?\s+back|drops?|declines?)\b|"
        r"纳入|调出|到期|交割|反弹|回落|回调",
        sentence,
        re.I,
    ):
        return True
    # Explicit signal orders state the entry price level directly.
    if re.search(
        r"\b(?:buy|sell)\s+(?:limit|stop)\s*(?:order)?\s*(?:@|at)?\s*\d",
        sentence,
        re.I,
    ):
        return True
    return False


def _entry_condition_sentences(sentences: list[str]) -> list[str]:
    return [s for s in sentences if _has_condition_content(s)]


_NEGATED_RISK_RE = re.compile(
    r"\b(?:no|without|not|never|none|zero)\b[^.!?]{0,40}"
    r"\b(?:stop[\s-]?loss(?:es)?|stop(?:s)?|trailing\s+stop|profit\s+target(?:s)?|target(?:s)?)\b|"
    r"(?:没有|无|不设|不设置|不用|不止)[^。！？]{0,20}(?:止损|止盈|目标)",
    re.I,
)


def _stop_sentences(sentences: list[str]) -> list[str]:
    out: list[str] = []
    for s in sentences:
        if _NEGATED_RISK_RE.search(s):
            continue
        if STOP_KEYWORD_RE.search(s) and STOP_LEVEL_RE.search(s):
            out.append(s)
    return out


def _target_sentences(sentences: list[str]) -> list[str]:
    out: list[str] = []
    for s in sentences:
        if _NEGATED_RISK_RE.search(s):
            continue
        if TARGET_KEYWORD_RE.search(s) and TARGET_LEVEL_RE.search(s):
            out.append(s)
    return out


def _exit_sentences(sentences: list[str], prose: bool = False) -> list[str]:
    out: list[str] = []
    for s in sentences:
        if _NEGATED_RISK_RE.search(s):
            continue
        cutler_next_open = bool(
            prose
            and re.search(r"\bsell(?:s|ing)?\s+at\s+(?:the\s+)?next\s+open\b", s, re.I)
            and re.search(
                r"\bclose\s+above\s+(?:the\s+)?(?:preceding|previous|prior)\s+close\b",
                s,
                re.I,
            )
        )
        if (
            _exit_action_re(prose).search(s)
            and _target_level_re(prose).search(s)
        ) or cutler_next_open:
            out.append(s)
    return out


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------


def _normalise_entry_blocks(sentences: list[str], has_entry: bool, prose: bool = False) -> list[dict[str, Any]] | None:
    if not has_entry:
        return None
    blocks: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()

    def add(block: dict[str, Any]) -> None:
        key = (block.get("block"), block.get("indicator"), block.get("operator"), block.get("period"), block.get("value"), block.get("text"))
        if key not in seen and len(blocks) < 8:
            seen.add(key)
            blocks.append(block)

    def base(block: str, indicator: Any = None, operator: Any = None, period: Any = None, value: Any = None, text: str = "") -> dict[str, Any]:
        return {
            "block": block,
            "indicator": indicator,
            "operator": operator,
            "period": period,
            "value": value,
            "text": " ".join(text.split())[:500],
        }

    def has_condition(index: int, sentence: str) -> bool:
        if _has_condition_content(sentence, prose):
            return True
        if index > 0 and re.search(
            r"\b(?:a\s+)?reading\s+(?:below|above|under|over)\s+[-−]?\d", sentence, re.I
        ):
            return bool(INDICATOR_RE.search(sentences[index - 1]))
        return False

    preferred = [
        s for s in sentences
        if has_condition(sentences.index(s), s)
        and _entry_eligible(s, prose)
        and _entry_action_present(s, prose)
    ]
    block_sentences = preferred or [
        s for s in sentences
        if _entry_eligible(s, prose) and has_condition(sentences.index(s), s)
    ]
    for sentence in block_sentences:
        s = " ".join(_entry_clause(sentence, prose).split())
        # A reading below/above N refers back to the indicator named in the
        # previous sentence (e.g. "calculate three-day Cutler RSI ... A reading
        # below 10 signals a purchase at the following open.").
        reading = re.search(
            r"\b(?:a\s+)?reading\s+(below|above|under|over)\s+([-−]?\d+(?:\.\d+)?)",
            s,
            re.I,
        )
        orig_idx = sentences.index(sentence) if sentence in sentences else -1
        prev_sentence = sentences[orig_idx - 1] if orig_idx > 0 else ""
        if reading and prev_sentence:
            prev_ctx = " ".join(_entry_clause(prev_sentence, prose).split())
            if INDICATOR_RE.search(prev_ctx):
                ind_name, period = _nearest_indicator(prev_ctx)
                if period is None:
                    pm = re.search(
                        r"\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)[- ]day\b",
                        prev_ctx,
                        re.I,
                    )
                    if pm:
                        words = {
                            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
                        }
                        token = pm.group(1).lower()
                        period = float(words[token]) if token in words else _parse_num(token)
                if ind_name:
                    op = "below" if reading.group(1).lower() in ("below", "under") else "above"
                    value = _parse_num(reading.group(2).replace("−", "-"))
                    add(base("indicator_condition", ind_name, op, period, value, s))
                    continue
        # Linear-regression slope hook.
        if re.search(r"linear\s+regression(?:\s+slope)?|linreg|线性回归", s, re.I):
            period_match = re.search(r"(\d+)\s*[- ]?(?:period|bar|day)?\s*linear\s+regression", s, re.I)
            period_val = _parse_num(period_match.group(1)) if period_match else None
            add(base("linreg_hook", "LINREG", None, period_val, None, s))
        # Divergence blocks (MACD/RSI + divergence).
        if re.search(r"背离|divergence", s, re.I):
            ind_name, period = _nearest_indicator(s)
            if ind_name is None and re.search(r"(?<![A-Za-z0-9])MACD(?![A-Za-z0-9])", s, re.I):
                ind_name = "MACD"
            add(base("divergence", ind_name, _nearby_operator(s, 0, len(s)), period, None, s))
        # Breakout / breakdown blocks. A "step-by-step breakdown" heading is
        # not a price breakdown.
        break_s = re.sub(r"step[- ]by[- ]step\s+breakdown", "", s, flags=re.I)
        if re.search(r"\b(?:breakout|breakdown|breaks?\s+(?:above|below|out))\b|突破|跌破|站上|站下", break_s, re.I):
            op = "breaks_below" if re.search(r"breakdown|breaks?\s+below|跌破|站下", break_s, re.I) else "breaks_above"
            ind_name, period = _nearest_indicator(break_s)
            if ind_name is None:
                ind_name = _nearest_price_term(break_s)
            add(base("breakout", ind_name, op, period, None, s))
        # Pullback / retest blocks.
        if re.search(r"\b(?:pullback|pull\s+back|retest|bounces?|dips?|down\s+days?|tests?|touches?|reaches?|approaches?)\b|回踩|回抽|回调|下跌|回调", s, re.I):
            ind_name, period = _nearest_indicator(s)
            op = _nearby_operator(s, 0, len(s))
            add(base("pullback", ind_name, op, period, None, s))
        # Indicator comparisons and crosses.
        for name, pat in INDICATOR_PATTERNS:
            if name in ("DIVERGENCE", "BREAKOUT", "CROSS", "VOLUME", "OPENING_RANGE", "FIBONACCI", "LINREG"):
                continue
            for m in pat.finditer(s):
                op = _nearby_operator(s, m.start(), m.end())
                if op is None and name in ("SUPPORT_RESISTANCE", "MA", "EMA", "SMA", "VWAP"):
                    op = _nearby_operator(s, max(0, m.start() - 20), m.end() + 20)
                if op is None and name not in ("MACD", "RSI", "ADX", "ATR"):
                    continue
                period = _nearby_period(s, m.start(), m.end(), name)
                value = _nearby_value(s, m.start(), m.end())
                if name == "CROSS" or op in ("cross_above", "cross_below"):
                    block = "crossover"
                else:
                    block = "indicator_condition"
                if name == "SUPPORT_RESISTANCE":
                    block = "price_action"
                add(base(block, name, op, period, value, s))
        # Cross pattern separate from indicator names (e.g. golden cross).
        if re.search(r"金叉|死叉|golden\s+cross|death\s+cross|cross(?:es)?\s+(?:above|below|over|under)", s, re.I):
            op = "cross_below" if re.search(r"死叉|death\s+cross|cross(?:es)?\s+below", s, re.I) else "cross_above"
            ind_name, period = _nearest_indicator(s)
            add(base("crossover", ind_name, op, period, None, s))
        # Price-action fallback for comparisons around levels.
        if not any(b["text"] == s for b in blocks) and COMPARISON_RE.search(s):
            op = "above" if COMPARISON_ABOVE_RE.search(s) else "below"
            term = _nearest_price_term(s)
            add(base("price_action", term, op, None, _nearby_value(s, 0, len(s)), s))

    if not blocks:
        # Explicit condition exists in the window; keep a generic block with the
        # condition sentence rather than guessing an indicator.
        cond_sentence = next(
            (
                s
                for s in sentences
                if _entry_action_present(s, prose) and _has_condition_content(s, prose)
            ),
            None,
        ) or next((s for s in sentences if _has_condition_content(s, prose)), sentences[0] if sentences else "")
        if cond_sentence:
            add(base("generic", None, None, None, None, " ".join(cond_sentence.split())))
    return blocks or None


def _normalise_stop(sentences: list[str], stop_sentences: list[str]) -> dict[str, Any] | None:
    if not stop_sentences:
        return None
    sentence = " ".join(stop_sentences[0].split())
    op = None
    if COMPARISON_BELOW_RE.search(sentence):
        op = "below"
    elif COMPARISON_ABOVE_RE.search(sentence):
        op = "above"
    # Percentage stop.
    m = re.search(rf"(\d+(?:\.\d+)?)\s*[%％]|百分之\s*({_NUM})", sentence)
    if m:
        val = _parse_num(m.group(1) or m.group(2))
        return {
            "block": "percentage",
            "indicator": None,
            "operator": op,
            "period": None,
            "value": val,
            "unit": "percent",
            "text": sentence[:500],
        }
    # ATR stop.
    if re.search(r"\bATR\b", sentence, re.I):
        mult = None
        mm = re.search(rf"(one|1|一个|两|2|{_NUM})\s*(?:x|倍|个)?\s*ATR|ATR\s*(?:x|倍|\*)?\s*({_NUM})", sentence, re.I)
        if mm:
            token = mm.group(1) or mm.group(2)
            if token and token.lower() == "one":
                mult = 1.0
            else:
                mult = _parse_num(token)
        period = None
        pm = re.search(r"ATR\s*\(?\s*(\d+)", sentence, re.I)
        if pm:
            period = _parse_num(pm.group(1))
        return {
            "block": "atr",
            "indicator": "ATR",
            "operator": op,
            "period": period,
            "value": mult,
            "unit": "atr",
            "text": sentence[:500],
        }
    # Named ICT price levels take precedence over the generic volume word.
    price_term = _nearest_price_term(sentence)
    if price_term in {"consequent_encroachment", "fvg", "imbalance"}:
        return {
            "block": "price_level",
            "indicator": price_term,
            "operator": op,
            "period": None,
            "value": None,
            "unit": "price",
            "text": sentence[:500],
        }
    # Indicator stop (moving average, VWAP, etc.).
    ind_name, period = _nearest_indicator(sentence)
    if ind_name is not None and ind_name not in ("MACD", "RSI", "ADX", "STOCH_RSI", "KDJ", "BOLLINGER"):
        return {
            "block": "indicator",
            "indicator": ind_name,
            "operator": op,
            "period": period,
            "value": None,
            "unit": "price",
            "text": sentence[:500],
        }
    # Points / dollars / price level.
    pm = re.search(rf"({_NUM})\s*(点|个点|美元|块钱|元|points?|usd|dollars?)", sentence, re.I)
    if pm:
        unit_raw = pm.group(2).lower()
        unit = "points" if ("点" in unit_raw or "point" in unit_raw) else "price"
        return {
            "block": "price_level",
            "indicator": _nearest_price_term(sentence),
            "operator": op,
            "period": None,
            "value": _parse_num(pm.group(1)),
            "unit": unit,
            "text": sentence[:500],
        }
    return {
        "block": "price_level",
        "indicator": _nearest_price_term(sentence),
        "operator": op,
        "period": None,
        "value": None,
        "unit": "price",
        "text": sentence[:500],
    }


def _normalise_target(
    target_sentences: list[str],
    exit_sentences: list[str],
) -> dict[str, Any] | None:
    if not target_sentences and not exit_sentences:
        return None
    is_exit_only = not target_sentences and bool(exit_sentences)
    sentence = " ".join((target_sentences or exit_sentences)[0].split())
    if is_exit_only:
        sentence = _exit_clause(sentence)
    op = None
    if COMPARISON_BELOW_RE.search(sentence):
        op = "below"
    elif COMPARISON_ABOVE_RE.search(sentence):
        op = "above"

    # Fractional exit (sell half / sell one third / all).
    fraction: float | None = None
    if re.search(r"\bhalf\b|一半|半仓|卖一半|出一半|减半", sentence, re.I):
        fraction = 0.5
    elif re.search(r"\ball\b|全部|全平|清仓|全卖", sentence, re.I):
        fraction = 1.0

    # R multiple: 2R, 1.5R, 1:2, 1比2, 1.1倍止损.
    m = re.search(rf"({_NUM})\s*R\b", sentence, re.I)
    if m:
        val = _parse_num(m.group(1))
        return {
            "block": "r_multiple",
            "indicator": None,
            "operator": op,
            "period": None,
            "value": val,
            "unit": "r",
            "fraction": fraction,
            "text": sentence[:500],
        }
    m = re.search(rf"1\s*[:：比]\s*({_NUM})", sentence)
    if m:
        val = _parse_num(m.group(1))
        return {
            "block": "r_multiple",
            "indicator": None,
            "operator": op,
            "period": None,
            "value": val,
            "unit": "r",
            "fraction": fraction,
            "text": sentence[:500],
        }
    m = re.search(rf"({_NUM})\s*倍\s*(?:止损|风险|幅度)", sentence)
    if m:
        val = _parse_num(m.group(1))
        return {
            "block": "r_multiple",
            "indicator": None,
            "operator": op,
            "period": None,
            "value": val,
            "unit": "r",
            "fraction": fraction,
            "text": sentence[:500],
        }
    # Percentage target.
    m = re.search(rf"(\d+(?:\.\d+)?)\s*[%％]|百分之\s*({_NUM})", sentence)
    if m:
        val = _parse_num(m.group(1) or m.group(2))
        return {
            "block": "percentage",
            "indicator": None,
            "operator": op,
            "period": None,
            "value": val,
            "unit": "percent",
            "fraction": fraction,
            "text": sentence[:500],
        }
    # Explicit price / dollar target, e.g. "target 20 dollars" or "目标价20元".
    pm = re.search(rf"({_NUM})\s*(点|个点|美元|块钱|元|points?|usd|dollars?)", sentence, re.I)
    if pm:
        unit_raw = pm.group(2).lower()
        unit = "points" if ("点" in unit_raw or "point" in unit_raw) else "price"
        return {
            "block": "price_level",
            "indicator": _nearest_price_term(sentence),
            "operator": op,
            "period": None,
            "value": _parse_num(pm.group(1)),
            "unit": unit,
            "fraction": fraction,
            "text": sentence[:500],
        }
    # Price level / indicator target.
    ind_name, period = _nearest_indicator(sentence)
    term = _nearest_price_term(sentence)
    if term in (None, "price", "level"):
        hl = re.search(r"\b(?:daily\s+)?(high|low)\b", sentence, re.I)
        if hl:
            term = hl.group(1).lower()
    if re.search(
        r"\bclose\s+above\s+(?:the\s+)?(?:preceding|previous|prior)\s+close\b",
        sentence,
        re.I,
    ):
        ind_name = "close"
        term = "close"
        op = "above"
    if is_exit_only:
        exit_value: float | None = None
        if ind_name is not None:
            ind_pat = next((pat for name, pat in INDICATOR_PATTERNS if name == ind_name), None)
            match = ind_pat.search(sentence) if ind_pat is not None else None
            if match is not None:
                exit_value = _nearby_value(sentence, match.start(), match.end())
        return {
            "block": "exit_condition",
            "indicator": ind_name or term,
            "operator": op,
            "period": period,
            "value": exit_value,
            "unit": "price" if (ind_name or term) else None,
            "fraction": fraction,
            "text": sentence[:500],
        }
    if ind_name is not None:
        return {
            "block": "indicator",
            "indicator": ind_name,
            "operator": op,
            "period": period,
            "value": None,
            "unit": "price",
            "fraction": fraction,
            "text": sentence[:500],
        }
    return {
        "block": "price_level",
        "indicator": term,
        "operator": op,
        "period": None,
        "value": None,
        "unit": "price",
        "fraction": fraction,
        "text": sentence[:500],
    }


def analyze_rule_sentences(sentences: list[str], prose: bool = False) -> dict[str, Any]:
    """Detect the three rule parts and normalise them; no guessing."""
    sentences = [normalize_for_detection(s) for s in sentences]
    entry_sentences = [s for s in sentences if _entry_action_present(s, prose)]
    def condition_at(index: int, sentence: str) -> bool:
        if _has_condition_content(sentence, prose):
            return True
        return bool(
            index > 0
            and re.search(r"\b(?:a\s+)?reading\s+(?:below|above|under|over)\s+[-−]?\d", sentence, re.I)
            and INDICATOR_RE.search(sentences[index - 1])
        )

    condition_present = any(
        condition_at(i, s) for i, s in enumerate(sentences) if _entry_eligible(s, prose)
    )
    has_entry = bool(entry_sentences) and condition_present
    entry_rule = " ".join(" ".join(s.split()) for s in entry_sentences[:2]) if entry_sentences else None
    st_sentences = _stop_sentences(sentences)
    tg_sentences = _target_sentences(sentences)
    ex_sentences = _exit_sentences(sentences, prose)
    stop_rule = " ".join(" ".join(s.split()) for s in st_sentences[:2]) if st_sentences else None
    target_rule = " ".join(" ".join(s.split()) for s in tg_sentences[:2]) if tg_sentences else None
    exit_rule = " ".join(" ".join(s.split()) for s in ex_sentences[:2]) if ex_sentences else None
    condition_blocks = _normalise_entry_blocks(sentences, condition_present, prose)
    return {
        "has_entry": has_entry,
        "has_entry_action": bool(entry_sentences),
        "has_condition": condition_present,
        "has_stop": bool(st_sentences),
        "has_target": bool(tg_sentences),
        "has_exit": bool(ex_sentences),
        "has_target_or_exit": bool(tg_sentences or ex_sentences),
        "entry_rule": entry_rule,
        "stop_rule": stop_rule,
        "target_rule": target_rule,
        "exit_rule": exit_rule,
        "condition_blocks": condition_blocks,
        "entry_blocks": condition_blocks if has_entry else None,
        "stop_normalised": _normalise_stop(sentences, st_sentences),
        "target_normalised": _normalise_target(tg_sentences, ex_sentences),
    }
