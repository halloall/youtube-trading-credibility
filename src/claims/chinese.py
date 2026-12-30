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
        "師": "师",
        "營": "营",
        "潤": "润",
        "華": "华",
        "爾": "尔",
        "預": "预",
        "測": "测",
        "報": "报",
        "導": "导",
        "體": "体",
        "財": "财",
        "務": "务",
        "經": "经",
        "濟": "济",
        "資": "资",
        "產": "产",
        "負": "负",
        "債": "债",
        "競": "竞",
        "爭": "争",
        "優": "优",
        "潛": "潜",
        "評": "评",
        "級": "级",
        "調": "调",
        "強": "强",
        "彈": "弹",
        "壓": "压",
        "撐": "撑",
        "歷": "历",
        "錄": "录",
        "據": "据",
        "額": "额",
    }
)

# Small, explicit ASR homophone map. Each replacement has the same length as
# its key so positions stay aligned, and it is applied only to the detection
# copy, never to the stored creator quote.
ZH_SPELLING_NOISE: dict[str, str] = {
    "指营": "止盈",
    "直损": "止损",
    "止赢": "止盈",
    "做动": "做多",
}

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
FULLWIDTH_RE = re.compile(r"[\u3000-\u303f\uff00-\uffef]")


def contains_zh(text: str) -> bool:
    """True when the text has Chinese characters or full-width punctuation."""
    value = str(text or "")
    return bool(CJK_RE.search(value) or FULLWIDTH_RE.search(value))


def normalize_zh(text: str) -> str:
    """Normalise Chinese text for matching: NFKC, Traditional -> Simplified and
    the explicit spelling-noise map.

    The function is used for detection only. The exact creator quote in a claim
    stays as stored in the source text.
    """
    value = unicodedata.normalize("NFKC", str(text or "")).translate(_TRAD_TO_SIMP)
    for noisy, clean in ZH_SPELLING_NOISE.items():
        value = value.replace(noisy, clean)
    return value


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

# Bare 目标 also appears in company revenue goals, policy goals and analysis
# ("营收目标", "表面目标"). Only a trading target phrase is a rule keyword.
_ZH_TARGET_RAW = (
    r"止盈|止赚|止賺|目标位|目標位|目标价|目標價|"
    r"目标(?:定|看到|看向|先看|放在|设在|上调到|下调到|是前高|是前低|是新高|是新低|"
    r"看前高|看前低|看新高|看新低|(?:短期|长期)?先看|(?:短期|长期)?看到|价位|位置)|"
    r"(?:下一|第一|第二|第三|最终|向上|向下|短期|长期)目标"
)

ZH_CORE_ACTION = (
    r"买入|買入|买进|買進|卖出|賣出|卖空|賣空|进场|進場|入场|入場|出场|出場|"
    r"离场|離場|开仓|開倉|开多|開多|开空|開空|平仓|平倉|平掉|清仓|清倉|"
    r"减仓|減倉|做多|做空|止损|止損|止蚀|止蝕|"
    + _ZH_TARGET_RAW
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

ZH_TARGET_KEYWORD = _ZH_TARGET_RAW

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
    r"他在采访|采访中|留言区|评论区|没有用|没用|不靠谱|"
    r"(?:他|她|他们|她们|朋友|网友|粉丝|学员|观众|有人|某人|分析师|专家|"
    r"交易员|博主)(?:说|说过|表示|指出|提到|认为|建议|推荐|警告|提醒|"
    r"问|私信|留言)"
)
ZH_PLAN_TALK_RE = re.compile(
    r"(?:接下来|今天|明天|本周|盘中|目前)[^。！？]{0,12}(?:关注|观察|留意|看看|等待)|"
    r"(?:关注|观察|留意|盯紧|等待)[^。！？]{0,16}(?:位置|点位|走势|信号|反应|机会|能否|是否)|"
    r"(?:先看|再看|继续看|看看)[^。！？]{0,12}(?:位置|点位|走势|能否|会不会|是否|反应)|"
    r"边走边看|看情况(?:再|决定)|再观察看看"
)
# A plan fragment without a first-person position marker is trade-plan talk, not
# a stated own-position plan (which becomes a policy claim instead).
ZH_PLAN_ACTION_RE = re.compile(
    r"(?:准备|打算|计划|考虑|想要)[^。！？]{0,12}(?:买入|买进|卖出|卖空|做多|做空|"
    r"进场|建仓|加仓|减仓|平仓|止损|止盈)"
)
ZH_NEGATED_RISK_RE = re.compile(
    r"不止损|不设止损|不设置止损|无需止损|不用止损|不设止盈|不设目标|不设止损位"
)

# Market commentary, company news, analyst notes and trade anecdotes reuse
# trading words (买入, 做空, 目标, 突破, 止损) without stating a rule. These
# guards are applied to Chinese candidate sentences only.
ZH_COMMENTARY_RE = re.compile(
    r"是否(?:应该|应当|要|能|可以|适合|值得)?[^。！？]{0,16}(?:买入|买进|卖出|做多|做空|抄底|追高)|"
    r"(?:该不该|要不要|能不能|可不可以)[^。！？]{0,12}(?:买入|买进|卖出|做多|做空)|"
    r"(?:一路|持续|大举|大力|不断|疯狂|争相|纷纷|集体|大幅|逆势|逢低|逢高)(?:买入|买进|卖出|做多|做空|增持|减持)|"
    r"(?:买入|买进|卖出)(?:的)?(?:底气|理由|原因|逻辑|机会|时机|信心|兴趣)|"
    r"(?:做多|做空|持仓|持股)(?:的)?(?:底气|理由|原因|逻辑|时机|信心)|"
    r"(?:伯克希尔|巴菲特|机构|基金|投行|分析师|华尔街|散户|投资者|公司|市场)[^。！？]{0,12}(?:买入|买进|卖出|做多|做空|增持|减持)|"
    r"(?:他|她|他们|某人)[^。！？]{0,6}(?:买进|买入|卖出)(?:了)?[^。！？]{0,12}(?:包|股|万股|亿美元|万美元|美元|期权|合约)|"
    r"(?:营收|销售|业绩|盈利|财务|经营|政策|政治|表面|具体|公司|自己的|这个|一个)目标|"
    r"做空(?:基金|机构|报告|势力)|买入评级|卖出评级|(?:目标价|评级)[^。！？]{0,8}(?:上调|下调)|"
    r"(?:股价|币价|价格)\s*(?:直接|已经|刚|最近)?\s*(?:突破|上涨|下跌|大涨|大跌|涨|跌)(?:了)?[^。！？]{0,12}(?:美元|元|%|％|万亿|亿)|"
    r"突破性进展|突破进展|取得[^。！？]{0,8}突破|"
    r"(?:市值|规模|交易额|成交额|用户|出货量)[^。！？]{0,12}(?:突破|超过|达到|增长|暴涨|下跌)|"
    r"突破[^。！？]{0,12}(?:垄断|壁垒|记录|万亿|亿美元)|"
    r"(?:别人|大家|散户|多头|空头)(?:挂|放|堆)的?止损|止损单|止损盘|"
    r"(?:一夜|一天|一周|一个月)(?:损失|亏|赚|涨|跌)[^。！？]{0,10}(?:美元|万|亿|%|％)|"
    r"爆仓就当止损|爆仓算止损|"
    r"心态就|FOMO|怕踏空|死抱着|"
    r"(?:不宜|不建议|不适合)[^。！？]{0,8}(?:进场|入场|做多|做空|买入|卖出|持仓)|"
    r"怎么(?:走|看|判断|知道|样)[^。！？]{0,10}(?:进场|入场|买入|卖出|做多|做空)|"
    r"要不要(?:投资|买|买进|卖出|做多|做空)|该不该(?:投资|买|买进|卖出|做多|做空)|"
    r"站稳了?脚跟|(?:他|她|专家|分析师|策略师|基金经理)[^。！？]{0,4}(?:指出|表示|认为|警告|预计)[^。！？]{0,30}(?:卖出|买入|做多|做空|目标|突破|触发)|"
    r"突破[^。！？]{0,8}极限|期权异动|资金金额|机构资金|建仓行为|"
    r"(?:贴出|晒出|公布)[^。！？]{0,10}(?:止盈|止损|买入|卖出)[^。！？]{0,4}(?:订单|单子)|(?:止盈|止损)的?订单"
)
ZH_NEWS_RE = re.compile(
    r"现金流|利好|利空|基本面|抗跌|独立行情|市场情绪|投资者信心|增长潜力|竞争优势|"
    r"行业前景|估值|市值|营收|收入|净利|利润|毛利率|财报|业绩|市盈率|市场份额|"
    r"做空基金|做空机构|关税|制裁|出口管制|地缘|政治|大选|总统|白宫|国会|美联储|央行|"
    r"分析师|策略师|华尔街|投行|评级|研报|目标价上调|目标价下调|"
    r"基金经理|内部人士|内部交易|经营杠杆|风险控制|预警|闻名|用户|广告"
)
ZH_DESCRIPTIVE_RE = re.compile(
    r"典型表现|大多数[^。！？]{0,10}(?:股票|行情|走势|情况)|通常会|往往会|一般来说|通常来说|"
    r"这种(?:行情|情况|走势)多半"
)
_ZH_RULE_CUE_RE = re.compile(
    r"止损|止盈|目标位|目标价|仓位|均线|RSI|MACD|KDJ|布林|前高|前低|"
    r"站稳[^。！？]{0,8}(?:均线|线|前高|前低|支撑|阻力|位|\d)|"
    r"突破|跌破|金叉|死叉|回踩|支撑位|阻力位"
)
_ZH_ACTION_CUE_RE = re.compile(
    rf"(?:{ZH_ENTRY_ACTION})|(?:{ZH_EXIT_ACTION})|(?:{ZH_STOP_KEYWORD})|"
    r"仓位|账户|本金|风险|亏损"
)


def is_zh_commentary(sentence: str) -> bool:
    """True when a Chinese sentence is news, analysis or generic description.

    The guards reject candidate sentences only. Real rule sentences that use
    one news word (for example a rule around an earnings date) still pass when
    they carry a technical rule cue or an explicit trading action.
    """
    sentence = normalize_zh(sentence)
    if ZH_COMMENTARY_RE.search(sentence) or ZH_PLAN_TALK_RE.search(sentence):
        return True
    if ZH_PLAN_ACTION_RE.search(sentence) and "我" not in sentence:
        return True
    if ZH_NEWS_RE.search(sentence) and not _ZH_RULE_CUE_RE.search(sentence):
        return True
    if ZH_DESCRIPTIVE_RE.search(sentence) and not _ZH_ACTION_CUE_RE.search(sentence):
        return True
    return False
