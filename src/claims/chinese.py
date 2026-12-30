"""Chinese and mixed-language rule patterns for the claim extractor.

Deterministic and rule based. It owns the Chinese vocabulary shared by
``extractor.py`` and ``complete_rules.py`` and handles:

- Chinese text without spaces between words,
- full-width punctuation, digits and percent signs (NFKC),
- common Traditional Chinese trading characters,
- Chinese numerals (百分之五, 三成仓, 二十日) through the shared number parser.

Only explicit rule wording is turned into fields. Descriptive market talk,
promotions and disclaimers are rejected by the existing candidate and noise
guards; a half-parsed rule keeps its missing fields empty instead of guessing.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

# Common Traditional characters used in trading rules. One-to-one mapping so
# text positions stay aligned for detection and merging.
_TRAD_TO_SIMP = str.maketrans(
    {
        "買": "买",
        "賣": "卖",
        "進": "进",
        "場": "场",
        "開": "开",
        "倉": "仓",
        "損": "损",
        "蝕": "蚀",
        "價": "价",
        "標": "标",
        "納": "纳",
        "線": "线",
        "週": "周",
        "時": "时",
        "鐘": "钟",
        "個": "个",
        "點": "点",
        "數": "数",
        "盤": "盘",
        "離": "离",
        "減": "减",
        "獲": "获",
        "結": "结",
        "漲": "涨",
        "帶": "带",
        "勢": "势",
        "動": "动",
        "圖": "图",
        "長": "长",
        "槓": "杠",
        "桿": "杆",
        "險": "险",
        "風": "风",
        "賺": "赚",
        "錢": "钱",
        "臺": "台",
        "積": "积",
        "電": "电",
        "軟": "软",
        "亞": "亚",
        "馬": "马",
        "遜": "逊",
        "飛": "飞",
        "債": "债",
        "歐": "欧",
        "兌": "兑",
        "羅": "罗",
        "瓊": "琼",
        "蘋": "苹",
        "輝": "辉",
        "達": "达",
        "偉": "伟",
        "區": "区",
        "單": "单",
        "邊": "边",
        "盪": "荡",
        "橫": "横",
        "萬": "万",
        "億": "亿",
        "兩": "两",
        "塊": "块",
        "虧": "亏",
        "贏": "赢",
        "勝": "胜",
        "率": "率",
        "當": "当",
        "穩": "稳",
        "後": "后",
        "與": "与",
        "這": "这",
        "們": "们",
        "為": "为",
        "設": "设",
        "係": "系",
        "將": "将",
        "黃": "黄",
        "時": "时",
    }
)

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
FULLWIDTH_RE = re.compile(r"[\u3000-\u303f\uff00-\uffef]")


def contains_zh(text: str) -> bool:
    """True when the text has Chinese characters or full-width punctuation."""
    value = str(text or "")
    return bool(CJK_RE.search(value) or FULLWIDTH_RE.search(value))


def normalize_zh(text: str) -> str:
    """Normalise Chinese text for matching: NFKC plus Traditional -> Simplified.

    The function is used for detection only. The exact creator quote in a claim
    stays as stored in the source text.
    """
    return unicodedata.normalize("NFKC", str(text or "")).translate(_TRAD_TO_SIMP)


def normalize_for_detection(text: str) -> str:
    """Normalise only Chinese/full-width text; leave plain English untouched."""
    value = str(text or "")
    return normalize_zh(value) if contains_zh(value) else value


# ---------------------------------------------------------------------------
# Chinese numbers: 百分之五, 三成仓, 二十日
# ---------------------------------------------------------------------------

CN_NUM = r"(?:\d+(?:\.\d+)?|[零〇一二三四五六七八九十百千万两]+)"
ZH_NUMBER_RE = re.compile(
    rf"百分之\s*({CN_NUM})|({CN_NUM})\s*[%％]|({CN_NUM})\s*(?:成|个点|点|美元|块|元)"
)
ZH_PERCENT_RE = re.compile(rf"百分之\s*({CN_NUM})|({CN_NUM})\s*[%％]|({CN_NUM})\s*成")
ZH_FRACTION_RE = re.compile(
    rf"(半仓|一半|半成|({CN_NUM})\s*成(?:仓|位)?|满仓|全仓)"
)
ZH_PERIOD_RE = re.compile(
    r"(?:[0-9０-９]+|[零〇一二三四五六七八九十百两]+)\s*(?:日|天|周|周期|分钟|小时)"
)


def _number(token: str | None) -> float | None:
    if not token:
        return None
    from .extractor import parse_number_token

    value = parse_number_token(token)
    if value is None:
        return None
    return float(value)


def parse_zh_percent(text: str) -> float | None:
    """Parse a Chinese percent phrase into a percentage number.

    ``百分之五`` and ``5%`` -> 5.0; ``三成`` -> 30.0 (three tenths).
    """
    match = ZH_PERCENT_RE.search(normalize_zh(text))
    if not match:
        return None
    if match.group(1):
        return _number(match.group(1))
    if match.group(2):
        return _number(match.group(2))
    if match.group(3):
        value = _number(match.group(3))
        return value * 10.0 if value is not None else None
    return None


def parse_zh_fraction(text: str) -> float | None:
    """Parse a Chinese position fraction into 0..1.

    ``三成仓`` -> 0.3; ``半仓`` / ``一半`` -> 0.5; ``满仓`` / ``全仓`` -> 1.0.
    """
    match = ZH_FRACTION_RE.search(normalize_zh(text))
    if not match:
        return None
    raw = match.group(1)
    if raw in ("半仓", "一半", "半成"):
        return 0.5
    if raw in ("满仓", "全仓"):
        return 1.0
    if match.group(2):
        value = _number(match.group(2))
        return value / 10.0 if value is not None else None
    return None


# ---------------------------------------------------------------------------
# Timeframes
# ---------------------------------------------------------------------------

_ZH_TF_GUARD = r"(?<![\dA-Za-z零〇一二三四五六七八九十百两])"

# (timeframe, pattern). First match position wins, same as the English table.
ZH_TIMEFRAME_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("1m", re.compile(rf"{_ZH_TF_GUARD}(?:1|一)\s*分[钟鐘]")),
    ("5m", re.compile(rf"{_ZH_TF_GUARD}(?:5|五)\s*分[钟鐘]")),
    ("15m", re.compile(rf"{_ZH_TF_GUARD}(?:15|十五)\s*分[钟鐘]")),
    ("1h", re.compile(rf"{_ZH_TF_GUARD}(?:1|一)\s*小[时時]|小[时時][图圖]")),
    ("4h", re.compile(rf"{_ZH_TF_GUARD}(?:4|四)\s*小[时時]")),
    (
        "daily",
        re.compile(
            rf"{_ZH_TF_GUARD}(?:日[线線]|日[图圖]|日[kK]|日k[线線])|"
            r"每天|每个交易日|每一根日[线線]"
        ),
    ),
    (
        "weekly",
        re.compile(
            rf"{_ZH_TF_GUARD}(?:周[线線]|周[图圖]|周[kK])|每[周週]"
        ),
    ),
]

# ---------------------------------------------------------------------------
# Assets
# ---------------------------------------------------------------------------

_B = r"(?<![A-Za-z0-9])"
_E = r"(?![A-Za-z0-9])"

ZH_ASSET_ALIASES: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"比特[币幣]|大[饼餅]"), "BTC", "crypto"),
    (re.compile(r"(?<![A-Za-z0-9])BTC(?:-USD)?(?![A-Za-z0-9])", re.I), "BTC", "crypto"),
    (re.compile(r"以太[坊币幣]"), "ETH", "crypto"),
    (re.compile(r"(?<![A-Za-z0-9])ETH(?:-USD)?(?![A-Za-z0-9])", re.I), "ETH", "crypto"),
    (re.compile(r"索拉[纳納]"), "SOL", "crypto"),
    (re.compile(r"(?<![A-Za-z0-9])SOL(?:-USD)?(?![A-Za-z0-9])", re.I), "SOL", "crypto"),
    (re.compile(r"狗狗[币幣]"), "DOGE", "crypto"),
    (re.compile(r"(?<![A-Za-z0-9])DOGE(?:-USD)?(?![A-Za-z0-9])", re.I), "DOGE", "crypto"),
    (re.compile(r"[币幣]安[币幣]"), "BNB", "crypto"),
    (re.compile(r"(?<![A-Za-z0-9])BNB(?![A-Za-z0-9])", re.I), "BNB", "crypto"),
    (re.compile(r"瑞波[币幣]"), "XRP", "crypto"),
    (re.compile(r"(?<![A-Za-z0-9])XRP(?![A-Za-z0-9])", re.I), "XRP", "crypto"),
    (re.compile(r"[纳納]指期[货貨]|[纳納]斯[达達]克期[货貨]"), "NQ", "futures"),
    (re.compile(rf"{_B}NQ(?:=F)?{_E}", re.I), "NQ", "futures"),
    (re.compile(r"[标標]普期[货貨]|[标標]普500期[货貨]"), "ES", "futures"),
    (re.compile(rf"{_B}ES(?:=F)?{_E}", re.I), "ES", "futures"),
    (re.compile(r"[黄黃]金期[货貨]"), "GC", "futures"),
    (re.compile(rf"{_B}GC(?:=F)?{_E}", re.I), "GC", "futures"),
    (re.compile(r"原油"), "CL", "futures"),
    (re.compile(rf"{_B}CL(?:=F)?{_E}", re.I), "CL", "futures"),
    (re.compile(r"[黄黃]金|金[价價]"), "GOLD", "futures"),
    (re.compile(rf"{_B}XAU(?:USD)?{_E}", re.I), "GOLD", "futures"),
    (re.compile(r"[纳納]指|[纳納]斯[达達]克(?:100)?"), "QQQ", "etf"),
    (re.compile(rf"{_B}(?:QQQ|NDX){_E}", re.I), "QQQ", "etf"),
    (re.compile(r"[标標]普(?:500)?"), "SPY", "etf"),
    (re.compile(rf"{_B}(?:SPY|SPX){_E}", re.I), "SPY", "etf"),
    (re.compile(r"道指|道[琼瓊]斯"), "DIA", "etf"),
    (re.compile(rf"{_B}DIA{_E}", re.I), "DIA", "etf"),
    (re.compile(r"[罗羅]素(?:2000)?"), "IWM", "etf"),
    (re.compile(rf"{_B}IWM{_E}", re.I), "IWM", "etf"),
    (re.compile(r"美元指[数數]"), "DXY", "fx"),
    (re.compile(r"[欧歐]元[兑兌]美元"), "EURUSD", "fx"),
    (re.compile(r"美元[兑兌]日元"), "USDJPY", "fx"),
    (re.compile(r"美光"), "MU", "equity"),
    (re.compile(rf"{_B}MU{_E}", re.I), "MU", "equity"),
    (re.compile(r"英[伟偉][达達]|[辉輝][达達]"), "NVDA", "equity"),
    (re.compile(rf"{_B}NVDA{_E}", re.I), "NVDA", "equity"),
    (re.compile(r"特斯拉"), "TSLA", "equity"),
    (re.compile(rf"{_B}TSLA{_E}", re.I), "TSLA", "equity"),
    (re.compile(r"[苹蘋]果(?:公司)?(?![酒醋])"), "AAPL", "equity"),
    (re.compile(rf"{_B}AAPL{_E}", re.I), "AAPL", "equity"),
    (re.compile(r"微[软軟]"), "MSFT", "equity"),
    (re.compile(rf"{_B}MSFT{_E}", re.I), "MSFT", "equity"),
    (re.compile(r"谷歌"), "GOOGL", "equity"),
    (re.compile(rf"{_B}GOOGL{_E}", re.I), "GOOGL", "equity"),
    (re.compile(r"[亚亞]马[逊遜]"), "AMZN", "equity"),
    (re.compile(rf"{_B}AMZN{_E}", re.I), "AMZN", "equity"),
    (re.compile(r"台[积積][电電]"), "TSM", "equity"),
    (re.compile(rf"{_B}TSM{_E}", re.I), "TSM", "equity"),
    (re.compile(r"奈[飞飛]"), "NFLX", "equity"),
    (re.compile(rf"{_B}NFLX{_E}", re.I), "NFLX", "equity"),
    (re.compile(r"超微"), "AMD", "equity"),
    (re.compile(rf"{_B}AMD{_E}", re.I), "AMD", "equity"),
    (re.compile(r"博通"), "AVGO", "equity"),
    (re.compile(rf"{_B}AVGO{_E}", re.I), "AVGO", "equity"),
    (re.compile(r"美[债債]"), "TLT", "etf"),
    (re.compile(rf"{_B}TLT{_E}", re.I), "TLT", "etf"),
]

# ---------------------------------------------------------------------------
# Indicators / filters
# ---------------------------------------------------------------------------

# Shorthand Chinese moving averages: 5日线, 20日线, 五日均线 (均线 itself is
# handled by the existing MA pattern).
ZH_MA_SHORTHAND = r"(?:[0-9０-９]+|[零〇一二三四五六七八九十百两]+)\s*(?:日|天|周|周期)\s*线"

ZH_FILTER_FRAGMENTS: dict[str, str] = {
    "macd": r"(?<![A-Za-z0-9])MACD(?![A-Za-z0-9])",
    "rsi": r"(?<![A-Za-z0-9])RSI(?![A-Za-z0-9])",
    "atr": r"(?<![A-Za-z0-9])ATR(?![A-Za-z0-9])",
    "kdj": r"(?<![A-Za-z0-9])KDJ(?![A-Za-z0-9])",
    "ema": r"(?<![A-Za-z0-9])EMA(?![A-Za-z0-9])",
    "sma": r"(?<![A-Za-z0-9])SMA(?![A-Za-z0-9])",
    "vwap": r"(?<![A-Za-z0-9])VWAP(?![A-Za-z0-9])",
    "moving_average": rf"均[线線]|移动平均[线線]|移動平均線|{ZH_MA_SHORTHAND}",
    "divergence": r"背离|背離",
    "breakout": r"突破",
    "pullback": r"回调|回調|回踩",
    "golden_cross": r"金叉",
    "death_cross": r"死叉",
    "bollinger": r"布林[带帶]?",
    "gap_fill": r"缺口回补|缺口回補",
    "gap": r"缺口",
    "volume": r"成交量|量能|(?<![A-Za-z0-9])volume(?![A-Za-z0-9])",
    "support": r"支撑|支撐",
    "resistance": r"阻力",
    "fibonacci": r"斐波那契",
    "trend": r"趋势|趨勢",
    "order_flow": r"订单流|訂單流",
}

# ---------------------------------------------------------------------------
# Rule-part patterns
# ---------------------------------------------------------------------------

ZH_INDICATOR = (
    r"均[线線]|移动平均[线線]|" + ZH_MA_SHORTHAND + r"|背离|背離|突破|回调|回調|回踩|"
    r"金叉|死叉|布林[带帶]?|缺口回补|缺口|斐波那契|订单流|訂單流|量能|成交量|"
    r"站稳|站穩|(?<![A-Za-z0-9])(?:MACD|RSI|ATR|KDJ|EMA|SMA|VWAP)(?![A-Za-z0-9])"
)

ZH_TRIGGER = (
    r"当|當|如果|一旦|在|回踩|回抽|回调|回調|反弹|反彈|确认|確認|收在|收盘|收盤|"
    r"形成|出现|出現|接近|触及|觸及|达到|達到|涨到|漲到|跌到|守住|失守|等到|"
    r"站稳|站穩|突破|跌破|站上|站下|上穿|下穿|高于|高於|低于|低於|超过|超過|"
    r"放量|缩量|縮量|金叉|死叉|背离|背離|顶背离|底背离"
)

ZH_CORE_ACTION = (
    r"买入|買入|买进|買進|卖出|賣出|卖空|賣空|进场|進場|入场|入場|出场|出場|"
    r"离场|離場|开仓|開倉|开多|開多|开空|開空|平仓|平倉|平掉|清仓|清倉|"
    r"减仓|減倉|做多|做空|止损|止損|止蚀|止蝕|止盈|止赚|止賺|"
    r"目标位|目標位|目标价|目標價|目标|目標"
)

ZH_ENTRY_ACTION = (
    r"买入|買入|买进|買進|进场|進場|入场|入場|开仓|開倉|开多|開多|开空|開空|"
    r"做多|做空|建仓|建倉|加仓|加倉|买入点|買入點|买点|買點|进场做多|进场做空|"
    r"做多头|做空头|卖空|賣空|买入信号|買入信號|买进信号"
)

ZH_EXIT_ACTION = (
    r"卖出|賣出|出场|出場|离场|離場|平仓|平倉|清仓|清倉|减仓|減倉|"
    r"获利了结|獲利了結|平掉|了结|了結|卖掉|賣掉|先卖|先賣|减掉|減掉|出掉|"
    r"收盘卖出|收盤賣出|收盘平仓|收盤平倉|止盈|止赚|止賺|卖出信号|賣出信號"
)

ZH_STOP_KEYWORD = (
    r"止损|止損|止损位|止損位|止损点|止損點|止损价|止損價|止损线|止損線|"
    r"保护止损|保護止損|移动止损|移動止損|保本|止蚀|止蝕|破位止损"
)

ZH_TARGET_KEYWORD = r"止盈|止赚|止賺|目标位|目標位|目标价|目標價|目标|目標"

ZH_RISK = (
    r"仓位|倉位|手数|手數|加仓|加倉|减仓|減倉|建仓|建倉|杠杆|槓桿|"
    r"风险控制|風險控制|控制.{0,4}风险|每笔.{0,8}(?:风险|亏)|单笔.{0,8}风险|"
    r"三成仓|三成倉|半仓|半倉|满仓|滿倉|"
    r"\d+\s*%\s*(?:的)?(?:账户|账户|本金|仓位|风险)|"
    r"百分之\s*" + CN_NUM + r"\s*(?:的)?(?:账户|本金|仓位|风险)"
)

ZH_LONG = r"做多|买入|买进|看涨|看多|低吸|抄底|底背离|多头|多单|金叉"
ZH_SHORT = r"做空|卖出|卖空|看跌|看空|顶背离|空头|空单|死叉"
ZH_REGIME = r"震荡|横盘|趋势|牛市|熊市|区间|单边"
ZH_COMPARISON_ABOVE = r"站稳|站穩"

# Non-rule talk: disclaimers, promotions and reported speech in commentary. A
# candidate sentence that only repeats someone else's words or a disclaimer is
# not a rule stated by the creator.
ZH_DISCLAIMER_RE = re.compile(
    r"不构成.{0,12}(?:投资)?建议|投资有风险|入市需谨慎|仅供参考|风险自担|纯属.{0,6}分享|"
    r"不作为.{0,8}(?:投资)?依据|免责声明"
)
ZH_TALK_RE = re.compile(
    r"大家都说|有人说|很多人说|别人说|俗话说|常言道|所谓|听说|据说|传言|"
    r"他在采访|采访中|留言区|评论区|没有用|没用|不靠谱"
)
ZH_NEGATED_RISK_RE = re.compile(
    r"不止损|不设止损|不设置止损|无需止损|不用止损|不设止盈|不设目标|不设止损位"
)
