"""Deterministic rule-based trading claim extractor (no API key, no network).

Scans a transcript or written post, finds sentences that carry a trading rule,
cuts a window of the rule sentence plus two sentences before and after, and
fills a claim record that validates against schemas/claim.schema.json.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from .chinese import (
    ZH_ASSET_ALIASES,
    ZH_CORE_ACTION,
    ZH_DISCLAIMER_RE,
    ZH_ENTRY_ACTION,
    ZH_EXIT_ACTION,
    ZH_FILTER_FRAGMENTS,
    ZH_INDICATOR,
    ZH_LONG,
    ZH_NEGATED_RISK_RE,
    ZH_REGIME,
    ZH_RISK,
    ZH_SHORT,
    ZH_STOP_KEYWORD,
    ZH_TALK_RE,
    ZH_TARGET_KEYWORD,
    ZH_TIMEFRAME_PATTERNS,
    ZH_TRIGGER,
    contains_zh,
    is_zh_commentary,
    normalize_for_detection,
)
from .complete_rules import analyze_rule_sentences
from .context_fill import CREDIBLE_CHANNELS, get_reviewed_fill, one_field_missing, reviewed_exit_normalised
from .merge import merge_overlapping_claims
from .policy import apply_policy
from .schema import validate_claim

EXTRACTOR = "rule_based"
EXTRACTOR_VERSION = "rules-v2"
MAX_QUOTE_CHARS = 400

# ---------------------------------------------------------------------------
# Vocabulary (English + Chinese)
# ---------------------------------------------------------------------------

CORE_ACTION_RE = re.compile(
    r"\b(?:buy|buying|bought|sell|selling|sold|enter|entering|entry|exit|exiting|"
    r"initiat(?:e|es|ed)|cover(?:s|ed|ing)?|"
    r"go long|go short|stop[\s-]?loss|stop out|take[\s-]?profit|target)\b|"
    r"(?<![\w-])(?:short|shorts|shorted)(?![\w-])(?!\s+term\b)|"
    + ZH_CORE_ACTION,
    re.IGNORECASE,
)
PROSE_CORE_ACTION_RE = re.compile(
    r"\b(?:buy|buys|buying|bought|sell|sells|selling|sold|enter|enters|entering|entry|"
    r"exit|exits|exiting|"
    r"initiat(?:e|es|ed)|cover(?:s|ed|ing)?|"
    r"go long|go short|stop[\s-]?loss|stop out|take[\s-]?profit|target)\b|"
    r"(?<![\w-])(?:short|shorts|shorted)(?![\w-])(?!\s+term\b)|"
    + ZH_CORE_ACTION,
    re.IGNORECASE,
)

POSITION_RISK_RE = re.compile(
    r"\b(?:position\s*siz\w*|lot\s*size|risk\s+per\s+trade|position|leverage)\b|"
    + ZH_RISK +
    r"|\d+\s*%\s*(?:of\s+(?:the\s+)?)?(?:account|equity|capital)",
    re.IGNORECASE,
)

INDICATOR_RE = re.compile(
    r"\b(?:MACD|RSI|ATR|KDJ|EMA|SMA|VWAP|bollinger(?:\s+bands?)?|moving\s+average|"
    r"divergence|breakout|breakdown|pullback|golden\s+cross|death\s+cross|gap\s*fill|gap|fibonacci)\b|"
    + ZH_INDICATOR,
    re.IGNORECASE,
)

# Support/resistance/volume/trend are filters, not enough alone for a candidate.
COMMENTARY_INDICATOR_RE = re.compile(
    r"\b(?:support|resistance|volume|trend(?:ing)?)\b|支撑|阻力|成交量|趋势|指标",
    re.IGNORECASE,
)

TRIGGER_RE = re.compile(
    r"\b(?:when|if|after|before|once|above|below|cross|crosses|break|breaks|"
    r"form|forms|confirm|close|closes|test|tests|bounce|retest|dip|pullback|"
    r"divergence|breakout|trend)\b|"
    + ZH_TRIGGER,
    re.IGNORECASE,
)

ENTRY_RE = re.compile(
    r"\b(?:buy|buying|enter|entering|entry|go long|go short|open(?:s|ed)? (?:a )?(?:long|short|position)|"
    r"long entry|short entry|buy signal|sell signal)\b|"
    + ZH_ENTRY_ACTION,
    re.IGNORECASE,
)
PROSE_ENTRY_RE = re.compile(
    r"\b(?:buy|buys|buying|enter|enters|entering|entry|go long|go short|goes long|goes short|"
    r"signals? (?:a )?purchase|"
    r"open(?:s|ed)? (?:a )?(?:long|short|position)|"
    r"long entry|short entry|buy signal|sell signal)\b|"
    + ZH_ENTRY_ACTION,
    re.IGNORECASE,
)

EXIT_RE = re.compile(
    r"\b(?:sell|selling|exit|exiting|close(?:s|d)? (?:the )?(?:position|trade)|take[\s-]?profit|"
    r"profit target|target|trail(?:ing)? stop)\b|"
    + ZH_EXIT_ACTION + r"|" + ZH_TARGET_KEYWORD,
    re.IGNORECASE,
)
PROSE_EXIT_RE = re.compile(
    r"\b(?:sell|sells|selling|exit|exits|exiting|close(?:s|d)? (?:the )?(?:both |all )?(?:position|trade|trades|positions)|"
    r"sell signal|take[\s-]?profit|"
    r"profit target|target|trail(?:ing)? stop)\b|"
    + ZH_EXIT_ACTION + r"|" + ZH_TARGET_KEYWORD,
    re.IGNORECASE,
)

STOP_RE = re.compile(
    r"\b(?:stop[\s-]?loss|stop[\s-]?out|stop\s+at|initial stop|stops?\s+(?:at|below|above))\b|"
    + ZH_STOP_KEYWORD,
    re.IGNORECASE,
)

TARGET_RE = re.compile(
    r"\b(?:take[\s-]?profit|profit\s+target|target|targets|price target)\b|"
    + ZH_TARGET_KEYWORD,
    re.IGNORECASE,
)

RISK_RE = re.compile(
    r"\b(?:risk(?:ing)?|position\s*siz\w*|lot\s*size|risk\s+per\s+trade|"
    r"percent of (?:the )?account|% of (?:the )?account)\b|"
    + ZH_RISK + r"|风险|亏账户|亏损上限|每笔.{0,6}%|百分之一|1%|\d+\s*%\s*(?:的)?(?:账户|本金|仓位|风险)",
    re.IGNORECASE,
)

COSTS_RE = re.compile(
    r"手续费|滑点|佣金|点差|交易成本|\bfees?\b|\bslippage\b|\bcommission\b|\bspread\b|taker",
    re.IGNORECASE,
)

NOISE_RE = re.compile(
    r"subscribe|like and share|notification bell|buy the .{0,30}course|affiliate|course link|"
    r"patreon|membership|课程|订阅|点赞|打赏|会员|小铃铛|转发|免责声明|disclaimer|not financial advice|"
    r"点击链接|扫码|加微信|qq群|discord",
    re.IGNORECASE,
)

BIO_NEWS_RE = re.compile(
    r"\b(?:my name is|joined .{0,20} in|born in|biography|interview|podcast|earnings|revenue|"
    r"acquisition|acquired|ipo|rate hike|rate cut|inflation|cpi|gdp|nonfarm|president|trump|"
    r"election|championship|welcome back)\b|"
    r"大家好|欢迎来到|本期视频|财报|营收|任命|宣布|收购|上市|加息|降息|通胀|非农|特朗普|选举|"
    r"采访|播客|传记|比赛|冠军|点赞|订阅",
    re.IGNORECASE,
)

PROMO_RE = re.compile(
    r"\b(?:subscribe|like and subscribe|course link|affiliate|membership|patreon|sponsor)\b|"
    r"课程|订阅|会员|打赏|小铃铛|点赞收藏",
    re.IGNORECASE,
)

REPORTED_SPEECH_RE = re.compile(
    r"\b(?:he|she|they|someone|somebody|a viewer|a subscriber|a commenter|a friend|"
    r"an? (?:analyst|expert|trader|guru|strategist|portfolio manager|fund manager))\s+"
    r"(?:said|says|told|writes|wrote|claims|claimed|thinks|believes|expects|"
    r"warns|warned|recommends|recommended|suggests|suggested)\b|"
    r"\b(?:according to (?:him|her|them|an? analyst|an? expert|a trader|a friend)|"
    r"someone asked|a viewer asked|in the comments?|reported(?:ly)?|rumou?r(?:s|ed)?)\b",
    re.IGNORECASE,
)

TRADE_PLAN_TALK_RE = re.compile(
    r"\b(?:just\s+watching|only\s+watching|still\s+watching|watch(?:ing)?\s+"
    r"(?:this|that|the|these|those)\s+(?:level|levels|zone|zones|area|areas|"
    r"price|prices|chart|charts|support|resistance)\b|(?:on|to)\s+(?:my\s+|our\s+)?watchlist\b|"
    r"wait(?:ing)?\s+(?:and\s+see|to\s+see|for\s+(?:a\s+|the\s+)?"
    r"(?:signal|reaction|confirmation|pullback))\b|no\s+trade\s+(?:yet|today|for now)\b|"
    r"(?:market|daily)\s+(?:update|recap|wrap)\b|stay\s+tuned\b|next\s+video\b)",
    re.IGNORECASE,
)

# Explicit paid/premium markers in a free excerpt: the rule details are behind
# a subscription, so that window must not become a testable free claim.
PAID_WINDOW_RE = re.compile(
    r"access\s+via\s+premium\s+subscription|"
    r"premium\s+members\s+get\s+full\s+access\s+to\s+the\s+exact\s+rules|"
    r"premium\s+members\s+will\s+receive|"
    r"upgrade\s+to\s+premium\s+to\s+unlock|"
    r"all\s+rules\s+and\s+code\s+in\s+welcome\s+mail\s+when\s+you\s+subscribe",
    re.IGNORECASE,
)

LONG_RE = re.compile(
    ZH_LONG + r"|\bbuy\b|\blong\b|go long|bullish|golden\s+cross",
    re.IGNORECASE,
)
SHORT_RE = re.compile(
    ZH_SHORT + r"|\bsell\b|\bshort\b|go short|bearish|death\s+cross",
    re.IGNORECASE,
)

REGIME_RE = re.compile(
    ZH_REGIME + r"|range|sideways|trending|bull market|bear market|chop",
    re.IGNORECASE,
)

# (timeframe, regex). First match position wins. Chinese forms live in
# chinese.py so Traditional text, Chinese numerals and no-space text share one table.
TIMEFRAME_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("1m", re.compile(r"(?<![\dA-Za-z])1\s*(?:m(?![A-Za-z])|min(?:ute)?s?)", re.I)),
    ("5m", re.compile(r"(?<![\dA-Za-z])5\s*(?:m(?![A-Za-z])|min(?:ute)?s?)", re.I)),
    ("15m", re.compile(r"(?<![\dA-Za-z])15\s*(?:m(?![A-Za-z])|min(?:ute)?s?)", re.I)),
    ("1h", re.compile(
        r"(?<![\dA-Za-z])1\s*(?:h(?![A-Za-z])|hours?)|hourly",
        re.I,
    )),
    ("4h", re.compile(
        r"(?<![\dA-Za-z])4\s*(?:h(?![A-Za-z])|hours?)",
        re.I,
    )),
    ("daily", re.compile(
        r"daily(?:\s+chart)?|day\s+chart|"
        r"trading\s+days?|today'?s\s+close|yesterday'?s\s+close|day'?s\s+range|"
        r"\b(?:\d+|N)[- ](?:trading\s+)?days?\b|\b\d+[- ]day\b",
        re.I,
    )),
    ("weekly", re.compile(r"weekly", re.I)),
] + ZH_TIMEFRAME_PATTERNS

# Ordered alias patterns. Longer/more specific patterns come first.
ASSET_ALIASES: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"比特币|大饼|\bbitcoin\b|\bBTC(?:-USD)?\b", re.I), "BTC", "crypto"),
    (re.compile(r"以太坊|以太币|\bethereum\b|\bETH(?:-USD)?\b", re.I), "ETH", "crypto"),
    (re.compile(r"索拉纳|\bsolana\b|\bSOL(?:-USD)?\b", re.I), "SOL", "crypto"),
    (re.compile(r"狗狗币|\bdogecoin\b|\bDOGE(?:-USD)?\b", re.I), "DOGE", "crypto"),
    (re.compile(r"币安币|\bBNB\b", re.I), "BNB", "crypto"),
    (re.compile(r"瑞波币|\bXRP\b", re.I), "XRP", "crypto"),
    (re.compile(r"纳指期货|纳斯达克期货|nasdaq\s*futures|\bNQ(?:=F)?\b", re.I), "NQ", "futures"),
    (re.compile(r"标普期货|标普500期货|e-?mini|s&p\s*500\s*e-?mini|\bES(?:=F)?\b", re.I), "ES", "futures"),
    (re.compile(r"黄金期货|\bGC(?:=F)?\b", re.I), "GC", "futures"),
    (re.compile(r"原油|\bcrude\s*oil\b|\bCL(?:=F)?\b|\bwti\b", re.I), "CL", "futures"),
    (re.compile(r"黄金|金价|\bgold\b(?!\s+(?:standard|medal|rush|mine|record))|\bXAU(?:USD)?\b", re.I), "GOLD", "futures"),
    (re.compile(r"纳指|纳斯达克(?:100)?|nasdaq|\bQQQ\b", re.I), "QQQ", "etf"),
    (re.compile(r"标普(?:500)?|s&p\s*500|\bSPX\b|\bSPY\b", re.I), "SPY", "etf"),
    (re.compile(r"\bGLD\b", re.I), "GLD", "etf"),
    (re.compile(r"\bUSO\b", re.I), "USO", "etf"),
    (re.compile(r"道指|道琼斯|dow\s*jones|\bDIA\b", re.I), "DIA", "etf"),
    (re.compile(r"罗素(?:2000)?|russell\s*2000|\bIWM\b", re.I), "IWM", "etf"),
    (re.compile(r"美元指数|dxy|dollar\s*index", re.I), "DXY", "fx"),
    (re.compile(r"eur\s*/?\s*usd|欧元(?:兑美元)?", re.I), "EURUSD", "fx"),
    (re.compile(r"usd\s*/?\s*jpy|美元兑日元", re.I), "USDJPY", "fx"),
    (re.compile(r"美光|micron|\bMU\b", re.I), "MU", "equity"),
    (re.compile(r"英伟达|nvidia|\bNVDA\b", re.I), "NVDA", "equity"),
    (re.compile(r"特斯拉|tesla|\bTSLA\b", re.I), "TSLA", "equity"),
    (re.compile(r"苹果公司|apple\s+inc\.?|(?<![A-Za-z])苹果(?![酒醋])|\bAAPL\b", re.I), "AAPL", "equity"),
    (re.compile(r"微软|microsoft|\bMSFT\b", re.I), "MSFT", "equity"),
    (re.compile(r"谷歌|google|alphabet|\bGOOGL\b", re.I), "GOOGL", "equity"),
    (re.compile(r"亚马逊|amazon|\bAMZN\b", re.I), "AMZN", "equity"),
    (re.compile(r"台积电|tsmc|\bTSM\b", re.I), "TSM", "equity"),
    (re.compile(r"奈飞|netflix|\bNFLX\b", re.I), "NFLX", "equity"),
    (re.compile(r"超微|(?<![A-Za-z])AMD(?![A-Za-z])", re.I), "AMD", "equity"),
    (re.compile(r"博通|broadcom|\bAVGO\b", re.I), "AVGO", "equity"),
    (re.compile(r"美债|treasury|\bTLT\b", re.I), "TLT", "etf"),
    (re.compile(r"coinbase|\bCOIN\b", re.I), "COIN", "equity"),
    (re.compile(r"shopify|\bSHOP\b", re.I), "SHOP", "equity"),
    (re.compile(r"(?<![A-Za-z])meta(?![A-Za-z])", re.I), "META", "equity"),
    (re.compile(r"ralph|rocket\s*lab|\bRKLB\b", re.I), "RKLB", "equity"),
] + ZH_ASSET_ALIASES

TICKER_RE = re.compile(r"(?<![A-Za-z0-9])([A-Z]{2,5}(?:-[A-Z]{1,3})?)(?![A-Za-z0-9])")

TICKER_STOPWORDS = {
    "MACD", "RSI", "ATR", "KDJ", "EMA", "SMA", "VWAP", "ETF", "ETFS", "IPO", "CEO", "CFO",
    "CTO", "COO", "CPI", "GDP", "PPI", "NFP", "PCE", "FED", "FOMC", "USD", "US", "USA", "AI", "PE", "PB",
    "EPS", "ROE", "ROA", "ROIC", "EBITDA", "ROI", "FCF", "CAGR", "YOY", "QOQ", "MOM", "MA", "ICT",
    "BUY", "SELL", "STOP", "LONG", "SHORT", "ENTRY", "EXIT", "TARGET", "RR", "PNL", "TP", "SL",
    "K", "D", "VS", "OK", "PDF", "URL", "API", "TV", "CN", "UK", "EU", "GDPR", "FAQ", "ATM", "OTC",
    "NAV", "AUM", "APR", "APY", "YTD", "MTD", "QTD", "EOD", "EOW", "EOM", "EOY", "OHLC", "SPX",
    "NDX", "SOX", "XAUUSD", "EURUSD", "USDJPY", "BTCUSD", "ETHUSD", "USDT", "USDC", "MEME",
    "NFT", "DEFI", "CEX", "DEX", "SEC", "IRS", "IMF", "WHO", "OPEC", "EIA", "ECB", "BOJ", "PBOC",
    "ES", "NQ", "GC", "CL", "DXY", "QQQ", "SPY", "DIA", "IWM", "TLT", "ADR", "POC", "OTE",
    "RTH", "PDA", "GPU", "CPU", "RAM", "ARC", "ARK", "ORB", "FVG", "BOS", "MSS", "SMT", "DCA",
    "ATH", "ATL", "BE", "OB", "OS", "UI", "UX", "IP", "IT", "HR", "PR", "IR", "ESG", "NY",
    "Q1", "Q2", "Q3", "Q4", "H1", "H2", "M1", "M2", "D1", "W1", "R", "SR", "SAR", "ADX", "OBV",
    "MFI", "CCI", "DMI", "BOLL", "ICH", "YT", "IG", "FB", "INS", "JSON", "CSV", "SQL", "ML",
    "LLM", "GPT", "SPAC", "VC", "PS", "CNY", "RMB", "HKD", "JPY", "EUR", "GBP", "AUD", "CAD",
    "CHF", "NZD", "XAG", "BRENT", "VIX", "DJI", "RUT", "YM", "SIBY",
}


def _load_universe_tickers() -> set[str] | None:
    path = Path(__file__).resolve().parents[2] / "data" / "universe.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    symbols: set[str] = set()
    for key in ("sp500", "nasdaq100", "extra"):
        for symbol in data.get(key) or []:
            symbols.add(str(symbol).upper())
    return symbols or None


UNIVERSE_TICKERS = _load_universe_tickers()

FILTER_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("macd", re.compile(r"\bMACD\b|" + ZH_FILTER_FRAGMENTS["macd"], re.I)),
    ("rsi", re.compile(r"\bRSI\b|" + ZH_FILTER_FRAGMENTS["rsi"], re.I)),
    ("atr", re.compile(r"\bATR\b|" + ZH_FILTER_FRAGMENTS["atr"], re.I)),
    ("kdj", re.compile(r"\bKDJ\b|" + ZH_FILTER_FRAGMENTS["kdj"], re.I)),
    ("ema", re.compile(r"\bEMA\b|" + ZH_FILTER_FRAGMENTS["ema"], re.I)),
    ("sma", re.compile(r"\bSMA\b|" + ZH_FILTER_FRAGMENTS["sma"], re.I)),
    ("vwap", re.compile(r"\bVWAP\b|" + ZH_FILTER_FRAGMENTS["vwap"], re.I)),
    ("moving_average", re.compile(r"moving\s+average|" + ZH_FILTER_FRAGMENTS["moving_average"], re.I)),
    ("divergence", re.compile(r"divergence|" + ZH_FILTER_FRAGMENTS["divergence"], re.I)),
    ("breakout", re.compile(r"breakout|" + ZH_FILTER_FRAGMENTS["breakout"], re.I)),
    ("pullback", re.compile(r"pullback|" + ZH_FILTER_FRAGMENTS["pullback"], re.I)),
    ("golden_cross", re.compile(r"golden\s+cross|" + ZH_FILTER_FRAGMENTS["golden_cross"], re.I)),
    ("death_cross", re.compile(r"death\s+cross|" + ZH_FILTER_FRAGMENTS["death_cross"], re.I)),
    ("bollinger", re.compile(r"bollinger|" + ZH_FILTER_FRAGMENTS["bollinger"], re.I)),
    ("gap_fill", re.compile(r"gap\s*fill|" + ZH_FILTER_FRAGMENTS["gap_fill"], re.I)),
    ("gap", re.compile(r"\bgap\b|" + ZH_FILTER_FRAGMENTS["gap"], re.I)),
    ("volume", re.compile(r"\bvolume\b|" + ZH_FILTER_FRAGMENTS["volume"], re.I)),
    ("support", re.compile(r"\bsupport\b|" + ZH_FILTER_FRAGMENTS["support"], re.I)),
    ("resistance", re.compile(r"\bresistance\b|" + ZH_FILTER_FRAGMENTS["resistance"], re.I)),
    ("fibonacci", re.compile(r"fibonacci|" + ZH_FILTER_FRAGMENTS["fibonacci"], re.I)),
    ("trend", re.compile(r"\btrend(?:ing)?\b|" + ZH_FILTER_FRAGMENTS["trend"], re.I)),
    ("order_flow", re.compile(r"order\s*flow|" + ZH_FILTER_FRAGMENTS["order_flow"], re.I)),
]

WIN_RATE_RE = re.compile(
    r"(?:胜率|win\s*rate|winning\s*rate|success\s*rate)\s*"
    r"(?:是|为|大约|大概|约|接近|达到|高达|有|about|around|of|:|：)?\s*"
    r"(?:百分之\s*)?([零〇一二三四五六七八九十百千万两\d.]+)\s*[%％]?",
    re.I,
)
WIN_RATE_CONTEXT_RE = re.compile(r"胜率|win\s*rate|winning\s*rate|success\s*rate", re.I)
PERCENT_RE = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*[%％]|百分之\s*([零〇一二三四五六七八九十百千万两\d.]+)"
)
RETURN_CONTEXT_RE = re.compile(
    r"收益|回报|年化|利润|盈利|赚|涨|跌|亏|return|profit|gain|loss|drawdown|pips?",
    re.I,
)
RISK_CONTEXT_RE = re.compile(r"账户|本金|仓位|风险|止损|risk|account|position|stop", re.I)
MULTIPLE_RE = re.compile(
    r"翻了?\s*([零〇一二三四五六七八九十百千万两\d.]+)\s*倍|"
    r"([零〇一二三四五六七八九十百千万两\d.]+)\s*倍|"
    r"翻倍|翻了一番|(?<![A-Za-z0-9])[xX×]\s*(\d+(?:\.\d+)?)"
)
TRADE_COUNT_RE = re.compile(
    r"(?:出了?|出过|一共|共|做了|交易了?|信号|出现|发生|只出过|总共|只有|约有|大约)\s*"
    r"([零〇一二三四五六七八九十百千万两\d.]+)\s*次|"
    r"([零〇一二三四五六七八九十百千万两\d.]+)\s*次(?:机会|交易|信号|背离)?|"
    r"(\d+)\s+(?:trades?|signals?|entries|exits)"
)
PERIOD_RE = re.compile(
    r"从\s*(?:19|20)\d{2}\s*年(?:\s*\d{1,2}\s*月)?(?:[^\s，。,;；]{0,10})?|"
    r"(?:19|20)\d{2}\s*年\s*\d{1,2}\s*月(?:[^\s，。,;；]{0,10})?|"
    r"(?:19|20)\d{2}\s*年(?:\s*(?:到|至|以来|至今)[^\s，。,;；]{0,8})?|"
    r"\bfrom\s+(?:19|20)\d{2}[-/]\d{1,2}[A-Za-z0-9\-/ ]{0,12}|"
    r"\b(?:19|20)\d{2}[-/]\d{1,2}\b"
    , re.I,
)
RESULT_KEYWORDS_RE = re.compile(
    r"胜率|收益|回报|翻倍|倍|出了|次|回测|结果|赚|亏|盈|年化|win\s*rate|return|profit|"
    r"drawdown|winners?|losing|trades?|backtest",
    re.I,
)

CN_DIGITS = {
    "零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}
CN_UNITS = {"十": 10, "百": 100, "千": 1000, "万": 10000, "亿": 100000000}
ARABIC_UNIT = {"十": 10, "百": 100, "千": 1000, "万": 10000, "亿": 100000000}


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

def cjk_ratio(text: str) -> float:
    chars = [c for c in text if not c.isspace()]
    if not chars:
        return 0.0
    cjk = sum(1 for c in chars if "\u4e00" <= c <= "\u9fff")
    return cjk / len(chars)


def split_sentences(text: str) -> list[str]:
    """Split text into sentence-like units.

    Punctuation and newlines end a sentence. Long Chinese clauses without
    sentence punctuation are cut at Chinese commas. Unpunctuated Chinese
    transcripts (spaces between phrases) are grouped into ~45-character units
    so that a window carries enough context to test.
    """
    text = str(text or "").replace("\r\n", "\n").replace("\r", "\n")
    raw_parts = re.split(r"(?<=[.!?])\s+|[。！？；;…]+\s*|\n+", text)
    sentences: list[str] = []

    def append_unit(part: str) -> None:
        part = " ".join(part.split())
        if not part:
            return
        if cjk_ratio(part) > 0.15 and len(part) > 60:
            if " " in part:
                words: list[str] = []
                for word in part.split(" "):
                    if cjk_ratio(word) > 0.15 and len(word) > 60:
                        words.extend(word[i:i + 50] for i in range(0, len(word), 50))
                    else:
                        words.append(word)
                buf: list[str] = []
                for word in words:
                    buf.append(word)
                    if len(" ".join(buf)) >= 45:
                        sentences.append(" ".join(buf))
                        buf = []
                if buf:
                    sentences.append(" ".join(buf))
            else:
                # Cleaned Chinese transcripts can have no spaces or punctuation.
                for start in range(0, len(part), 50):
                    sentences.append(part[start:start + 50])
        elif len(part) > 300 and " " in part:
            words = part.split(" ")
            buf = []
            for word in words:
                buf.append(word)
                if len(" ".join(buf)) >= 120:
                    sentences.append(" ".join(buf))
                    buf = []
            if buf:
                sentences.append(" ".join(buf))
        else:
            sentences.append(part)

    for part in raw_parts:
        part = " ".join(part.split())
        if not part:
            continue
        # Chinese clauses often separate entry, stop and exit with a full-width
        # comma; split them so each rule part stays a separate sentence. Short
        # action-only pieces stay available through the quote window. English
        # commas are not split.
        if cjk_ratio(part) > 0.15 and ("，" in part or "," in part):
            for sub in re.split(r"[，,]", part):
                append_unit(sub)
        else:
            append_unit(part)
    return sentences


def window_sentences(
    sentences: list[str],
    index: int,
    before: int = 2,
    after: int = 2,
    max_chars: int = MAX_QUOTE_CHARS,
) -> list[str]:
    """Return the rule sentence plus context, trimmed to max_chars at sentence breaks.

    The rule sentence itself is always kept whole. Context sentences are
    dropped from the far ends first when the quote would exceed max_chars.
    """
    before_list = [s.strip() for s in sentences[max(0, index - before):index] if s.strip()]
    rule = sentences[index].strip() if 0 <= index < len(sentences) else ""
    after_list = [
        s.strip() for s in sentences[index + 1:index + after + 1] if s.strip()
    ]

    def joined() -> str:
        parts = before_list + ([rule] if rule else []) + after_list
        return " ".join(parts)

    while len(joined()) > max_chars and (before_list or after_list):
        if after_list and (len(after_list) >= len(before_list) or not before_list):
            after_list.pop()
        else:
            before_list.pop(0)
    return before_list + ([rule] if rule else []) + after_list


def claim_window(
    sentences: list[str],
    index: int,
    before: int = 2,
    after: int = 2,
    max_chars: int = MAX_QUOTE_CHARS,
) -> str:
    return " ".join(window_sentences(sentences, index, before, after, max_chars))


def parse_number_token(token: str) -> float | int | None:
    """Parse an Arabic or Chinese number string into a number.

    Supports digit forms (``4``, ``2,222``, ``2.5``), Chinese forms
    (``一万``, ``十万``, ``两千二百二十二``), and mixed forms (``1万``, ``10万``).
    """
    if token is None:
        return None
    raw = unicodedata.normalize("NFKC", str(token)).strip().replace(",", "").replace("，", "")
    if not raw:
        return None
    raw = raw.replace(" ", "")
    # Arabic digits with an optional Chinese magnitude suffix, e.g. 1万 / 2.5万.
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(万|亿|千|百|十)?", raw)
    if m:
        value = float(m.group(1))
        if m.group(2):
            value *= ARABIC_UNIT[m.group(2)]
        if value.is_integer():
            return int(value)
        return value
    if all(ch in CN_DIGITS for ch in raw):
        if len(raw) == 1:
            return CN_DIGITS[raw]
        if "零" in raw or "〇" in raw:
            return int("".join(str(CN_DIGITS[ch]) for ch in raw))
        # Two or more bare digits without a unit are usually a range/list
        # ("四五次") or a year; do not guess a single number.
        return None
    total = 0
    section = 0
    number = 0
    saw_any = False
    for ch in raw:
        if ch in CN_DIGITS:
            number = CN_DIGITS[ch]
            saw_any = True
        elif ch in ("十", "百", "千"):
            unit = CN_UNITS[ch]
            if number == 0:
                number = 1
            section += number * unit
            number = 0
            saw_any = True
        elif ch == "万":
            section += number
            total += (section or 1) * 10000
            section = 0
            number = 0
            saw_any = True
        elif ch == "亿":
            section += number
            total = (total + section or 1) * 100000000
            section = 0
            number = 0
            saw_any = True
        else:
            return None
    if not saw_any:
        return None
    value = total + section + number
    return int(value) if float(value).is_integer() else float(value)


def parse_chinese_number(token: str) -> float | int | None:
    """Public alias used by tests and docs."""
    return parse_number_token(token)


# ---------------------------------------------------------------------------
# Field detection
# ---------------------------------------------------------------------------

def detect_timeframe(text: str) -> str | None:
    text = normalize_for_detection(text)
    hits: list[tuple[int, str]] = []
    for tf, pattern in TIMEFRAME_PATTERNS:
        m = pattern.search(text)
        if m:
            hits.append((m.start(), tf))
    if not hits:
        return None
    hits.sort(key=lambda pair: pair[0])
    return hits[0][1]


def detect_assets(text: str) -> tuple[list[str], str | None]:
    """Return (canonical assets in text order, asset_class)."""
    text = normalize_for_detection(text)
    found: list[tuple[int, str, str]] = []
    occupied: list[tuple[int, int]] = []

    def overlaps(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e in occupied)

    for pattern, canonical, asset_class in ASSET_ALIASES:
        for m in pattern.finditer(text):
            if overlaps(m.start(), m.end()):
                continue
            # Ticker-like aliases such as "Meta" must not match inside words.
            found.append((m.start(), canonical, asset_class))
            occupied.append((m.start(), m.end()))

    for m in TICKER_RE.finditer(text):
        ticker = m.group(1)
        if ticker in TICKER_STOPWORDS:
            continue
        if UNIVERSE_TICKERS is not None and ticker not in UNIVERSE_TICKERS:
            continue
        if overlaps(m.start(), m.end()):
            continue
        found.append((m.start(), ticker, "equity"))
        occupied.append((m.start(), m.end()))

    found.sort(key=lambda item: item[0])
    assets: list[str] = []
    asset_class: str | None = None
    for _, canonical, klass in found:
        if canonical not in assets:
            assets.append(canonical)
        if asset_class is None:
            asset_class = klass

    if asset_class is None:
        lower = text.lower()
        if re.search(r"加密货币|crypto|bitcoin|币", lower):
            asset_class = "crypto"
        elif re.search(r"外汇|forex|\bfx\b", lower):
            asset_class = "fx"
        elif re.search(r"期货|futures", lower):
            asset_class = "futures"
        elif re.search(r"\betf\b", lower):
            asset_class = "etf"
    return assets, asset_class


def detect_direction(text: str) -> str | None:
    text = normalize_for_detection(text)
    long_hit = bool(LONG_RE.search(text))
    short_hit = bool(SHORT_RE.search(text))
    if long_hit and short_hit:
        return "both"
    if long_hit:
        return "long"
    if short_hit:
        return "short"
    if re.search(r"震荡|横盘|观望|中性|range|sideways|neutral", text, re.I):
        return "neutral"
    return None


def detect_regime(text: str) -> str | None:
    text = normalize_for_detection(text)
    m = REGIME_RE.search(text)
    return m.group(0) if m else None


def detect_filters(text: str) -> list[str]:
    text = normalize_for_detection(text)
    return [name for name, pattern in FILTER_PATTERNS if pattern.search(text)]


def extract_claimed_numbers(text: str) -> dict[str, Any]:
    text = normalize_for_detection(text)
    numbers: dict[str, Any] = {
        "win_rate_pct": None,
        "return_pct": None,
        "multiple": None,
        "trade_count": None,
        "period": None,
        "raw": [],
    }

    def add_raw(value: str) -> None:
        value = value.strip()
        if value and value not in numbers["raw"]:
            numbers["raw"].append(value)

    # Win rate (explicit keyword).
    for m in WIN_RATE_RE.finditer(text):
        value = parse_number_token(m.group(1))
        if value is not None:
            numbers["win_rate_pct"] = float(value)
            add_raw(m.group(0).strip())
            break

    # Percentages (Arabic or 百分之). Classify return vs risk using context.
    for m in PERCENT_RE.finditer(text):
        token = m.group(1) or m.group(2)
        value = parse_number_token(token)
        add_raw(m.group(0))
        if value is None:
            continue
        start, end = m.start(), m.end()
        context = text[max(0, start - 16): min(len(text), end + 12)]
        if WIN_RATE_CONTEXT_RE.search(context) and numbers["win_rate_pct"] is None:
            numbers["win_rate_pct"] = float(value)
            continue
        if (
            numbers["return_pct"] is None
            and RETURN_CONTEXT_RE.search(context)
            and not RISK_CONTEXT_RE.search(context)
        ):
            numbers["return_pct"] = float(value)
        elif numbers["return_pct"] is None and re.search(
            r"收益率|回报率|年化", text, re.I
        ) and RETURN_CONTEXT_RE.search(context):
            numbers["return_pct"] = float(value)

    # Multiples: 翻倍, 10倍, x3.
    for m in MULTIPLE_RE.finditer(text):
        raw_multiple = m.group(0)
        add_raw(raw_multiple)
        if numbers["multiple"] is not None:
            continue
        if raw_multiple in ("翻倍", "翻了一番"):
            numbers["multiple"] = 2.0
            continue
        token = m.group(1) or m.group(2) or m.group(3)
        value = parse_number_token(token)
        if value is None:
            continue
        context = text[max(0, m.start() - 10): min(len(text), m.end() + 12)]
        # "1.1倍止损幅度" is a target multiplier, not a claimed result.
        if (
            not m.group(1)
            and re.search(r"止损|幅度|目标|target|risk", context, re.I)
            and not re.search(r"翻|涨|赚|收益|回报|账户", context)
        ):
            continue
        numbers["multiple"] = float(value)

    # Trade counts: 出了4次, 四次, 4次.
    for m in TRADE_COUNT_RE.finditer(text):
        token = m.group(1) or m.group(2) or m.group(3)
        value = parse_number_token(token)
        if value is not None:
            add_raw(m.group(0))
            if numbers["trade_count"] is None:
                numbers["trade_count"] = int(value)
            break

    # Periods: 从2022年7月, 2022年7月.
    for m in PERIOD_RE.finditer(text):
        raw = m.group(0).strip()
        if raw:
            add_raw(raw)
            if numbers["period"] is None:
                numbers["period"] = raw
            break

    return numbers


def claimed_numbers_present(numbers: dict[str, Any]) -> bool:
    return any(
        numbers.get(key) is not None
        for key in ("win_rate_pct", "return_pct", "multiple", "trade_count", "period")
    )


def _first_matching(sentences: list[str], pattern: re.Pattern[str]) -> str | None:
    hits = [s for s in sentences if pattern.search(s) and not NOISE_RE.search(s)]
    return " ".join(hits[:2]) if hits else None


def _is_candidate_sentence(sentence: str, prose: bool = False) -> bool:
    sentence = normalize_for_detection(sentence)
    if len(sentence.strip()) < 8:
        return False
    if NOISE_RE.search(sentence) or PROMO_RE.search(sentence):
        return False
    if ZH_DISCLAIMER_RE.search(sentence) or ZH_TALK_RE.search(sentence):
        return False
    if REPORTED_SPEECH_RE.search(sentence) or TRADE_PLAN_TALK_RE.search(sentence):
        return False
    if contains_zh(sentence) and is_zh_commentary(sentence):
        return False
    if ZH_NEGATED_RISK_RE.search(sentence) and not re.search(
        rf"(?:{ZH_ENTRY_ACTION})|(?:{ZH_EXIT_ACTION})", sentence, re.I
    ):
        return False
    if BIO_NEWS_RE.search(sentence):
        has_hard_rule = bool(
            CORE_ACTION_RE.search(sentence)
            or STOP_RE.search(sentence)
            or TARGET_RE.search(sentence)
            or re.search(r"买入|卖出|进场|出场|止损|止盈", sentence)
        )
        if not has_hard_rule:
            return False
    core_re = PROSE_CORE_ACTION_RE if prose else CORE_ACTION_RE
    if core_re.search(sentence):
        return True
    if INDICATOR_RE.search(sentence) and TRIGGER_RE.search(sentence):
        return True
    if POSITION_RISK_RE.search(sentence) and re.search(
        r"\d|%|％|百分|账户|每笔|单笔|本金", sentence
    ):
        return True
    return False


_NEGATED_RISK_SENTENCE_RE = re.compile(
    r"\b(?:no|without|not|never|none|zero)\b[^.!?]{0,40}"
    r"\b(?:stop[\s-]?loss(?:es)?|stop(?:s)?|trailing\s+stop|profit\s+target(?:s)?|target(?:s)?)\b|"
    r"(?:没有|无|不设|不设置|不用|不止)[^。！？]{0,20}(?:止损|止盈|目标)",
    re.I,
)


def _clear_negated(sentence: str | None) -> str | None:
    if sentence and _NEGATED_RISK_SENTENCE_RE.search(sentence):
        return None
    return sentence


def _classify_rule_fields(
    sentences: list[str],
    analysis: dict[str, Any] | None = None,
    prose: bool = False,
) -> dict[str, Any]:
    # Keep the original loose rule fields so candidate identity and counts stay
    # stable; the stricter complete-rule detector drives testability and
    # rules_normalised.
    sentences = [normalize_for_detection(s) for s in sentences]
    entry = _first_matching(sentences, PROSE_ENTRY_RE if prose else ENTRY_RE)
    stop = _clear_negated(_first_matching(sentences, STOP_RE))
    target = _clear_negated(_first_matching(sentences, TARGET_RE))
    exit_rule = _clear_negated(_first_matching(sentences, PROSE_EXIT_RE if prose else EXIT_RE))
    risk = _first_matching(sentences, RISK_RE)
    fields = {
        "entry_rule": entry,
        "exit_rule": exit_rule,
        "stop_rule": stop,
        "target_rule": target,
        "risk_rule": risk,
    }
    if analysis:
        # Only overwrite parts that came from the widened context (or that the
        # strict detector found explicitly while the loose field was empty).
        if not fields["stop_rule"] and analysis.get("has_stop"):
            fields["stop_rule"] = analysis.get("stop_rule")
        if not fields["target_rule"] and analysis.get("has_target"):
            fields["target_rule"] = analysis.get("target_rule")
        if not fields["exit_rule"] and analysis.get("has_exit"):
            fields["exit_rule"] = analysis.get("exit_rule")
        if not fields["entry_rule"] and analysis.get("has_entry"):
            fields["entry_rule"] = analysis.get("entry_rule")
    return fields


def _normalise_signature_text(value: str | None) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower()
    text = re.sub(r"[\s\W_]+", "", text, flags=re.UNICODE)
    return text


def claim_signature(claim: dict[str, Any]) -> str:
    parts = [
        str(claim.get("direction") or ""),
        str(claim.get("regime") or ""),
        str(claim.get("timeframe") or ""),
        ",".join(sorted(claim.get("assets") or [])),
        ",".join(sorted(claim.get("filters") or [])),
        _normalise_signature_text(claim.get("entry_rule")),
        _normalise_signature_text(claim.get("exit_rule")),
        _normalise_signature_text(claim.get("stop_rule")),
        _normalise_signature_text(claim.get("target_rule")),
        _normalise_signature_text(claim.get("risk_rule")),
    ]
    return "|".join(parts)


def make_claim_id(channel_key: str, claim: dict[str, Any]) -> str:
    payload = f"{channel_key}|{claim_signature(claim)}".encode("utf-8")
    return hashlib.sha1(payload).hexdigest()[:16]


def _score_claim(claim: dict[str, Any]) -> tuple[float, str, str]:
    has_asset = bool(claim.get("assets"))
    has_tf = bool(claim.get("timeframe"))
    normalised = claim.get("rules_normalised") or {}
    has_entry = bool(normalised.get("entry_blocks"))
    if has_entry:
        entry_blocks = list(normalised.get("entry_blocks") or [])
        if (
            entry_blocks
            and all(b.get("block") == "linreg_hook" for b in entry_blocks)
            and re.search(r"\bboth conditions\b", str(claim.get("quoted_text") or ""), re.I)
        ):
            quote = str(claim.get("quoted_text") or "") + " " + str(claim.get("field_source_sentence") or "")
            complete_linreg = bool(
                re.search(
                    r"linear\s+regression\s+slope[^.]*\b(?:higher|lower|above|below)\b|"
                    r"\b(?:close|price)\b[^.]*\b(?:lower|below)\s+than\s+(?:the\s+)?open\b|"
                    r"\bred\s+candle\b|\bdown\s+day\b",
                    quote,
                    re.I,
                )
            )
            if not complete_linreg:
                has_entry = False
    has_stop = bool(normalised.get("stop_rule"))
    has_target_or_exit = bool(normalised.get("target_rule"))
    has_risk = bool(claim.get("risk_rule"))
    has_filters = bool(claim.get("filters"))
    has_numbers = claimed_numbers_present(claim.get("claimed_numbers") or {})
    has_direction = claim.get("direction") in ("long", "short", "both")

    score = 0.10
    score += 0.15 if has_asset else 0.0
    score += 0.15 if has_tf else 0.0
    score += 0.15 if has_entry else 0.0
    score += 0.15 if has_stop else 0.0
    score += 0.15 if has_target_or_exit else 0.0
    score += 0.05 if has_risk else 0.0
    score += 0.05 if has_filters else 0.0
    score += 0.05 if has_numbers else 0.0
    # Keep confidence in familiar range; direction is reflected in rules.
    if has_direction:
        score += 0.0

    missing: list[str] = []
    if claim.get("source_type") == "blog":
        # Written prose states the entry and the exit/stop in separate
        # sentences ("buy when X crosses Y ... sell after N days"). A blog
        # rule is testable with entry + exit or stop, plus an asset and a
        # timeframe; it does not need both a stop and a target.
        has_exit_or_stop = has_stop or has_target_or_exit
        if not has_asset and not has_tf:
            score = min(score, 0.20)
            testability = "not_testable"
            reason = "No asset and no timeframe named; cannot map the rule to market data."
            confidence = round(max(0.0, min(1.0, score)), 2)
            return confidence, testability, reason
        quote = str(claim.get("quoted_text") or "")
        performance_summary = bool(
            re.search(r"\brecorded\s+\d[\d,]*\s+trades?\b|\bprofit\s+factor\b", quote, re.I)
        )
        explicit_threshold = bool(
            re.search(
                r"\b(?:below|above|under|over|crosses?|greater|less|at\s+least|at\s+most)\s+(?:than\s+)?-?\d",
                quote,
                re.I,
            )
        )
        actionable = bool(
            re.search(
                r"\b(?:enter|enters|buy|buys|sell|sells|short|shorts|long|longs|exit|exits|cover|covers|purchase|purchases)\s+"
                r"(?:at|when|after)\b|\bcloses?\s+(?:below|above|under|over)\b|\bcrosses?\s+(?:above|below)\b",
                quote,
                re.I,
            )
        )
        if performance_summary and not explicit_threshold and not has_stop and not actionable:
            testability = "not_testable"
            reason = "Reports backtest performance only; it states no executable rule."
        elif has_entry and has_exit_or_stop and has_asset and has_tf:
            testability = "testable"
            reason = "Names an explicit entry condition, exit or stop, asset and timeframe."
        else:
            if not has_asset:
                missing.append("asset")
            if not has_tf:
                missing.append("timeframe")
            if not has_entry:
                missing.append("entry condition")
            if not has_exit_or_stop:
                missing.append("exit or stop")
            testability = "partly_testable"
            reason = "Missing: " + ", ".join(missing) + "."
            if not has_asset or not has_tf:
                score = min(score, 0.55)
        confidence = round(max(0.0, min(1.0, score)), 2)
        return confidence, testability, reason

    has_asset_or_tf = has_asset or has_tf
    if not has_asset and not has_tf:
        score = min(score, 0.20)
        testability = "not_testable"
        reason = "No asset and no timeframe named; cannot map the rule to market data."
    elif has_entry and has_stop and has_target_or_exit and has_asset_or_tf:
        testability = "testable"
        reason = "Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset."
    else:
        if not has_entry:
            missing.append("entry condition")
        if not has_stop:
            missing.append("stop/invalidation")
        if not has_target_or_exit:
            missing.append("target/exit")
        if not has_asset_or_tf:
            missing.append("timeframe or asset")
        testability = "partly_testable"
        reason = "Missing: " + ", ".join(missing) + "."

    confidence = round(max(0.0, min(1.0, score)), 2)
    return confidence, testability, reason


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def _direction_from_entry(entry_rule: str | None, fallback: str | None) -> str | None:
    text = entry_rule or ""
    long_hit = bool(
        re.search(
            r"(?<![\w-])(?:buy|buys|purchase|purchases|purchased|invest|invests|invested)|"
            r"go(?:es)?\s+long|买入|买进|做多|多头|long\s+entry|initiate\s+a\s+long|"
            r"\bwhen\s+we\s+sell\b",
            text,
            re.I,
        )
    )
    short_hit = bool(
        re.search(
            r"go(?:es)?\s+short|sell\s+short|short\s+(?:entry|position|stock|the)|"
            r"(?<![\w-])(?:short|shorts|shorted)(?![\w-])(?!\s+term\b)|"
            r"initiate\s+a\s+short|做空|卖空|开空|空头|做空头",
            text,
            re.I,
        )
    )
    if long_hit and short_hit:
        return "both"
    if long_hit:
        return "long"
    if short_hit:
        return "short"
    return fallback if fallback in ("long", "short", "both") else None


def _find_quote_span(source_text: str, quoted_text: str) -> tuple[int, int] | None:
    """Locate the exact quote in the source text (exact then normalised fallback)."""
    idx = source_text.find(quoted_text)
    if idx != -1:
        return idx, idx + len(quoted_text)

    def stream(value: str) -> tuple[str, list[int]]:
        chars: list[str] = []
        positions: list[int] = []
        for i, ch in enumerate(value):
            if ch.isalnum() or "\u4e00" <= ch <= "\u9fff":
                chars.append(ch.lower())
                positions.append(i)
        return "".join(chars), positions

    q_stream, _ = stream(quoted_text)
    if not q_stream:
        return None
    s_stream, positions = stream(source_text)
    pos = s_stream.find(q_stream)
    if pos == -1:
        return None
    return positions[pos], positions[pos + len(q_stream) - 1] + 1


def _timeframe_token(value: str) -> str | None:
    """Read a canonical timeframe from a short labelled value or title."""
    text = str(value or "")
    checks: list[tuple[str, str]] = [
        ("15m", r"\b15\s*[- ]?(?:min(?:ute)?s?|m)\b"),
        ("5m", r"\b5\s*[- ]?(?:min(?:ute)?s?|m)\b"),
        ("1m", r"\b1\s*[- ]?(?:min(?:ute)?s?|m)\b"),
        ("4h", r"\b4\s*[- ]?(?:h(?:our)?s?|hours?)\b"),
        ("1h", r"\b1\s*[- ]?(?:h(?:our)?s?|hours?)\b"),
        ("daily", r"\b(?:daily|day\s+chart|daily\s+bars?)\b"),
        ("weekly", r"\bweekly\b"),
    ]
    for tf, pattern in checks:
        if re.search(pattern, text, re.I):
            return tf
    return None


def detect_post_header_fields(
    title: str | None,
    source_text: str | None,
    quoted_text: str,
) -> tuple[list[str], str | None, str | None]:
    """Read asset/timeframe only from a post title or labelled section."""
    text = str(source_text or "")
    quote_span = _find_quote_span(text, quoted_text) if text else None

    def distance(pos: int) -> int:
        if quote_span is None:
            return pos
        start, end = quote_span
        if start <= pos <= end:
            return 0
        return start - pos if pos < start else pos - end

    labelled_tf: list[tuple[int, str]] = []
    labelled_assets: list[tuple[int, list[str], str | None]] = []
    for match in re.finditer(
        r"(?im)(?:^|\n)\s*(?:time\s*frame|timeframe)\s*[:\-]\s*([^\n]{1,80})",
        text,
    ):
        tf = _timeframe_token(match.group(1))
        if tf:
            labelled_tf.append((match.start(), tf))
    for match in re.finditer(
        r"(?im)(?:^|\n)\s*(?:market|instrument|asset|symbol)\s*[:\-]\s*([^\n]{1,120})",
        text,
    ):
        assets, asset_class = detect_assets(match.group(1))
        if not assets and re.search(r"\bFTSE\s*(?:100)?\b", match.group(1), re.I):
            assets, asset_class = ["FTSE"], "equity"
        if assets:
            labelled_assets.append((match.start(), assets, asset_class))

    timeframe = min(labelled_tf, key=lambda item: distance(item[0]))[1] if labelled_tf else None
    assets: list[str] = []
    asset_class: str | None = None
    if labelled_assets:
        _, assets, asset_class = min(labelled_assets, key=lambda item: distance(item[0]))
    if not timeframe and not assets and title:
        title_assets, title_class = detect_assets(title)
        if title_assets:
            assets, asset_class = title_assets, title_class
        # A title that talks about comparing timeframes ("Best Timeframe ...") is
        # not itself a statement of one timeframe.
        if not re.search(r"\btimeframes?\b", title, re.I):
            timeframe = _timeframe_token(title)
    return assets, asset_class, timeframe


def _merge_from_context(
    context_text: str,
    analysis: dict[str, Any],
    assets: list[str],
    asset_class: str | None,
    timeframe: str | None,
    prose: bool = False,
) -> tuple[list[str], str | None, str | None, list[str]]:
    """Fill only missing parts from a widened context slice; never overwrite."""
    filled: list[str] = []
    if not context_text.strip():
        return assets, asset_class, timeframe, filled
    context_sentences = split_sentences(context_text)
    ctx = analyze_rule_sentences(context_sentences, prose=prose)
    if not analysis.get("has_entry") and ctx.get("has_entry"):
        analysis["has_entry"] = True
        analysis["has_condition"] = True
        analysis["entry_blocks"] = ctx.get("entry_blocks")
        if not analysis.get("entry_rule"):
            analysis["entry_rule"] = ctx.get("entry_rule")
        filled.append("entry_condition")
    elif (
        not analysis.get("has_entry")
        and analysis.get("has_entry_action")
        and ctx.get("has_condition")
        and ctx.get("condition_blocks")
    ):
        analysis["has_entry"] = True
        analysis["has_condition"] = True
        analysis["entry_blocks"] = ctx.get("condition_blocks")
        filled.append("entry_condition")
    if not analysis.get("has_stop") and ctx.get("has_stop"):
        analysis["has_stop"] = True
        analysis["stop_rule"] = ctx.get("stop_rule")
        analysis["stop_normalised"] = ctx.get("stop_normalised")
        filled.append("stop")
    if not analysis.get("has_target_or_exit") and ctx.get("has_target_or_exit"):
        if ctx.get("has_target"):
            analysis["has_target"] = True
            analysis["target_rule"] = ctx.get("target_rule")
            filled.append("target")
        if ctx.get("has_exit"):
            analysis["has_exit"] = True
            analysis["exit_rule"] = ctx.get("exit_rule")
            filled.append("exit")
        if not analysis.get("has_target_or_exit"):
            filled.append("target_or_exit")
        analysis["has_target_or_exit"] = True
        analysis["target_normalised"] = ctx.get("target_normalised")
    ctx_assets, ctx_class = detect_assets(context_text)
    if not assets and ctx_assets:
        assets = ctx_assets
        asset_class = asset_class or ctx_class
        filled.append("asset")
    if timeframe is None:
        ctx_tf = detect_timeframe(context_text)
        if ctx_tf:
            timeframe = ctx_tf
            filled.append("timeframe")
    return assets, asset_class, timeframe, filled


def _claim_from_window(
    *,
    meta: dict[str, Any],
    quoted_text: str,
    window_sentences: list[str],
    source_text: str | None = None,
) -> dict[str, Any]:
    assets, asset_class = detect_assets(quoted_text)
    timeframe = detect_timeframe(quoted_text)
    direction = detect_direction(quoted_text)
    regime = detect_regime(quoted_text)
    filters = detect_filters(quoted_text)
    prose = meta.get("source_type") == "blog"
    analysis = analyze_rule_sentences(window_sentences, prose=prose)
    numbers = extract_claimed_numbers(quoted_text)

    filled_from_context = False
    context_fill_range: list[int] | None = None
    filled_parts: list[str] = []

    def missing_parts() -> bool:
        return (
            not analysis.get("has_entry")
            or not analysis.get("has_stop")
            or not analysis.get("has_target_or_exit")
            or not assets
            or timeframe is None
        )

    if source_text is not None and analysis.get("has_entry") and missing_parts():
        span = _find_quote_span(source_text, quoted_text)
        if span is not None:
            quote_start, quote_end = span
            after_start, after_end = quote_end, min(len(source_text), quote_end + 1000)
            before_start, before_end = max(0, quote_start - 1000), quote_start
            after_used = False
            before_used = False
            if after_end > after_start:
                after_used = True
                assets, asset_class, timeframe, added = _merge_from_context(
                    source_text[after_start:after_end], analysis, assets, asset_class, timeframe, prose=prose
                )
                filled_parts.extend(p for p in added if p not in filled_parts)
            if missing_parts() and before_end > before_start:
                before_used = True
                assets, asset_class, timeframe, added = _merge_from_context(
                    source_text[before_start:before_end], analysis, assets, asset_class, timeframe, prose=prose
                )
                filled_parts.extend(p for p in added if p not in filled_parts)
            if filled_parts:
                filled_from_context = True
                context_fill_range = [
                    before_start if before_used else quote_start,
                    after_end if after_used else quote_end,
                ]

    field_source: str | None = None
    field_source_sentence: str | None = None
    header_assets, header_class, header_tf = detect_post_header_fields(
        meta.get("title"), source_text, quoted_text
    )
    if not assets and header_assets:
        assets = header_assets
        asset_class = asset_class or header_class
        field_source = "post_header"
    if timeframe is None and header_tf:
        timeframe = header_tf
        field_source = "post_header"
    if field_source is None and header_tf and timeframe == header_tf:
        field_source = "post_header"

    reviewed = get_reviewed_fill(
        str(meta.get("channel") or ""), str(meta.get("source_id") or ""), quoted_text
    )
    reviewed_field = str(reviewed.get("field")) if reviewed else None
    reviewed_sentence = str(reviewed.get("sentence")) if reviewed else None
    fill_applied = False
    if reviewed is not None and reviewed_sentence:
        if reviewed_field == "timeframe" and not timeframe and reviewed.get("value"):
            timeframe = reviewed.get("value")
            fill_applied = True
        elif reviewed_field == "asset" and not assets and reviewed.get("assets"):
            assets = list(reviewed.get("assets") or [])
            asset_class = asset_class or reviewed.get("asset_class")
            fill_applied = True
        elif reviewed_field == "entry":
            fill_sentences = split_sentences(reviewed_sentence) or [reviewed_sentence]
            ran = analyze_rule_sentences(fill_sentences, prose=prose)
            if not ran.get("has_entry"):
                ran = analyze_rule_sentences([reviewed_sentence], prose=prose)
            blocks = ran.get("entry_blocks") or ran.get("condition_blocks")
            if ran.get("has_entry") and blocks:
                analysis["has_entry"] = True
                analysis["has_condition"] = True
                analysis["entry_blocks"] = blocks
                analysis["entry_rule"] = reviewed_sentence
                fill_applied = True
        elif reviewed_field in ("exit", "target") and not analysis.get("has_target_or_exit"):
            ran = reviewed_exit_normalised(reviewed_sentence, prose)
            if ran.get("has_target_or_exit"):
                analysis["has_target_or_exit"] = True
                analysis["has_target"] = bool(ran.get("has_target"))
                analysis["has_exit"] = bool(ran.get("has_exit"))
                analysis["target_rule"] = reviewed_sentence
                if ran.get("has_exit"):
                    analysis["exit_rule"] = reviewed_sentence
                analysis["target_normalised"] = ran.get("target_normalised")
                fill_applied = True
        elif reviewed_field == "stop" and not analysis.get("has_stop"):
            fill_sentences = split_sentences(reviewed_sentence) or [reviewed_sentence]
            ran = analyze_rule_sentences(fill_sentences, prose=prose)
            if not ran.get("has_stop"):
                ran = analyze_rule_sentences([reviewed_sentence], prose=prose)
            if ran.get("has_stop"):
                analysis["has_stop"] = True
                analysis["stop_rule"] = reviewed_sentence
                analysis["stop_normalised"] = ran.get("stop_normalised")
                fill_applied = True
        if fill_applied:
            field_source = "quote"
            field_source_sentence = reviewed_sentence

    fields = _classify_rule_fields(window_sentences, analysis, prose=prose)
    for part in filled_parts:
        if part == "stop" and analysis.get("stop_rule"):
            fields["stop_rule"] = analysis.get("stop_rule")
        elif part == "target" and analysis.get("target_rule"):
            fields["target_rule"] = analysis.get("target_rule")
        elif part == "exit" and analysis.get("exit_rule"):
            fields["exit_rule"] = analysis.get("exit_rule")
        elif part == "entry_condition" and analysis.get("entry_rule"):
            fields["entry_rule"] = analysis.get("entry_rule")
    if fill_applied:
        if reviewed_field == "entry":
            fields["entry_rule"] = reviewed_sentence
        elif reviewed_field == "exit":
            fields["exit_rule"] = reviewed_sentence
        elif reviewed_field == "target":
            fields["target_rule"] = reviewed_sentence
        elif reviewed_field == "stop":
            fields["stop_rule"] = reviewed_sentence
    rule_direction = _direction_from_entry(analysis.get("entry_rule"), direction)
    rules_normalised: dict[str, Any] = {
        "asset": assets[0] if assets else None,
        "timeframe": timeframe,
        "direction": rule_direction,
        "entry_blocks": analysis.get("entry_blocks") if analysis.get("has_entry") else None,
        "stop_rule": analysis.get("stop_normalised") if analysis.get("has_stop") else None,
        "target_rule": analysis.get("target_normalised") if analysis.get("has_target_or_exit") else None,
    }

    claimed_result: str | None = None
    if claimed_numbers_present(numbers) or (numbers.get("raw") and RESULT_KEYWORDS_RE.search(quoted_text)):
        result_sentences = [
            s for s in window_sentences
            if any(raw and raw in s for raw in numbers.get("raw", []))
            or RESULT_KEYWORDS_RE.search(s)
        ]
        if result_sentences:
            claimed_result = " ".join(result_sentences[:2]).strip()

    claim: dict[str, Any] = {
        "claim_id": "",
        "channel": meta.get("channel") or "",
        "channel_id": meta.get("channel_id") or "",
        "source_type": meta.get("source_type") or "video",
        "source_id": meta.get("source_id") or "",
        "source_url": meta.get("source_url"),
        "published_at": meta.get("published_at"),
        "title": meta.get("title") or "",
        "language": meta.get("language") or "unknown",
        "quoted_text": quoted_text,
        "asset_class": asset_class,
        "assets": assets,
        "timeframe": timeframe,
        "direction": direction,
        "regime": regime,
        "entry_rule": fields["entry_rule"],
        "exit_rule": fields["exit_rule"],
        "stop_rule": fields["stop_rule"],
        "target_rule": fields["target_rule"],
        "risk_rule": fields["risk_rule"],
        "filters": filters,
        "costs_mentioned": bool(COSTS_RE.search(quoted_text)),
        "claimed_result": claimed_result,
        "claimed_numbers": numbers,
        "filled_from_context": filled_from_context,
        "context_fill_range": context_fill_range,
        "context_fill_parts": filled_parts,
        "field_source": field_source,
        "field_source_sentence": field_source_sentence,
        "rules_normalised": rules_normalised,
        "testability": "partly_testable",
        "testability_reason": "",
        "missing_field": None,
        "short_reason": None,
        "policy_reason": None,
        "merged_count": 1,
        "confidence": 0.0,
        "extractor": EXTRACTOR,
        "extractor_version": EXTRACTOR_VERSION,
        "review": "needs_human",
    }
    confidence, testability, reason = _score_claim(claim)
    claim["confidence"] = confidence
    claim["testability"] = testability
    claim["testability_reason"] = reason
    apply_policy(claim)
    if testability == "partly_testable" and not claim.get("policy_reason") and (
        claim["channel"] in CREDIBLE_CHANNELS
        or contains_zh(str(claim.get("quoted_text") or ""))
        or str(claim.get("language") or "").lower().startswith("zh")
    ):
        missing = one_field_missing(reason)
        if missing:
            claim["missing_field"] = missing
            if fill_applied:
                claim["short_reason"] = (
                    f"Reviewed context check (+/-4000 chars) filled {reviewed_field}; "
                    f"{missing} is still not stated for this rule."
                )
            else:
                claim["short_reason"] = (
                    f"No explicit {missing} statement in the quote or checked context; "
                    f"left short, nothing inferred."
                )
    claim["review"] = "pending" if testability == "testable" and confidence >= 0.5 else "needs_human"
    channel_key = str(claim["channel_id"] or claim["channel"])
    claim["claim_id"] = make_claim_id(channel_key, claim)
    return claim


def extract_claims(
    text: str,
    meta: dict[str, Any],
    *,
    min_confidence: float = 0.0,
) -> list[dict[str, Any]]:
    """Extract candidate claims from one transcript or post.

    ``meta`` must provide channel, channel_id, source_type, source_id,
    source_url, published_at, title and language.
    """
    sentences = split_sentences(text)
    claims: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, sentence in enumerate(sentences):
        if not _is_candidate_sentence(sentence, prose=meta.get("source_type") == "blog"):
            continue
        if meta.get("source_type") == "blog":
            selected_sentences = window_sentences(sentences, index, before=3, after=3)
            if any(PAID_WINDOW_RE.search(s) for s in selected_sentences):
                continue
        else:
            selected_sentences = window_sentences(sentences, index)
        quoted_text = " ".join(selected_sentences)
        if not quoted_text:
            continue
        claim = _claim_from_window(
            meta=meta,
            quoted_text=quoted_text,
            window_sentences=selected_sentences,
            source_text=text,
        )
        if claim["confidence"] < float(min_confidence):
            continue
        if claim["claim_id"] in seen_ids:
            continue
        errors = validate_claim(claim)
        if errors:
            raise ValueError(f"extracted claim failed schema validation: {errors[:3]}")
        seen_ids.add(claim["claim_id"])
        claims.append(claim)
    merged = merge_overlapping_claims(claims)
    for claim in merged:
        errors = validate_claim(claim)
        if errors:
            raise ValueError(f"merged claim failed schema validation: {errors[:3]}")
    return merged
