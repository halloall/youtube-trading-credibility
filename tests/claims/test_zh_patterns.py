"""Chinese and mixed-language rule patterns: parsed fields and negatives.

The fixture sentences are short real-style Chinese rule sentences built from
stored transcripts and blog posts (see docs/claims-zh.md). Each positive case
checks the fields the English extractor also produces; each negative case must
not become a claim.
"""

from __future__ import annotations

from claims.chinese import (
    normalize_zh,
    parse_zh_fraction,
    parse_zh_percent,
)
from claims.extractor import detect_assets, detect_timeframe, extract_claims

META_VIDEO = {
    "channel": "测试中文频道",
    "channel_id": "UC_TEST_ZH",
    "source_type": "video",
    "source_id": "ZH_FIXTURE_1",
    "source_url": "",
    "published_at": None,
    "title": "中文规则测试",
    "language": "zh-Hans",
}


def _meta(source_type: str = "video") -> dict:
    meta = dict(META_VIDEO)
    meta["source_type"] = source_type
    return meta


def _pick(claims: list[dict], needle: str, field: str = "entry_rule") -> dict:
    return next(c for c in claims if needle in (c.get(field) or ""))


def test_chinese_numbers_and_normalisation() -> None:
    assert parse_zh_percent("止损百分之五") == 5.0
    assert parse_zh_percent("三成") == 30.0
    assert parse_zh_percent("回撤5%") == 5.0
    assert parse_zh_fraction("三成仓") == 0.3
    assert parse_zh_fraction("半仓") == 0.5
    assert parse_zh_fraction("满仓") == 1.0
    assert normalize_zh("買入黃金，日線圖：２０日均線") == "买入黄金,日线图:20日均线"


def test_chinese_timeframe_and_asset_shapes() -> None:
    assert detect_timeframe("我们看5分钟图") == "5m"
    assert detect_timeframe("四小时图级别") == "4h"
    assert detect_timeframe("日线图级别") == "daily"
    assert detect_timeframe("周线图") == "weekly"
    # 5日线 is a moving average, not a daily timeframe.
    assert detect_timeframe("价格站上5日线") is None
    assert detect_timeframe("价格站上二十日线") is None
    # Unsupported timeframes are not guessed.
    assert detect_timeframe("30分钟图") is None

    assets, asset_class = detect_assets("买入比特币和英伟达，卖出黃金")
    assert assets == ["BTC", "NVDA", "GOLD"]
    assert asset_class == "crypto"
    assets, _ = detect_assets("买入QQQ和标普500")
    assert assets == ["QQQ", "SPY"]


def test_complete_chinese_rule_fields() -> None:
    text = (
        "我们只看比特币四小时图。"
        "当价格站稳20日均线并且RSI上穿50时买入。"
        "跌破20日均线就止损。"
        "收盘卖出，目标价看到前高。"
    )
    claims = extract_claims(text, _meta())
    claim = _pick(claims, "目标价", "target_rule")
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["BTC"]
    assert claim["timeframe"] == "4h"
    assert claim["rules_normalised"]["direction"] == "long"
    blocks = claim["rules_normalised"]["entry_blocks"]
    assert any(
        b["block"] == "indicator_condition"
        and b["indicator"] == "MA"
        and b["operator"] == "above"
        and b["period"] == 20.0
        for b in blocks
    )
    assert any(b["block"] == "crossover" and b["indicator"] == "RSI" for b in blocks)
    stop = claim["rules_normalised"]["stop_rule"]
    assert stop["block"] == "indicator"
    assert stop["indicator"] == "MA"
    assert stop["operator"] == "below"
    assert stop["period"] == 20.0
    assert claim["rules_normalised"]["target_rule"] is not None
    assert claim["target_rule"] and "目标价" in claim["target_rule"]
    assert {"rsi", "moving_average"} <= set(claim["filters"])
    assert claim["field_source"] == "context"
    assert claim["field_sources"]["target_rule"]["source"] == "context"
    assert claim["field_source_sentence"] and claim["field_source_sentence"] in claim["context"]
    assert claim["missing_field"] is None
    assert claim["short_reason"] is None


def test_no_space_mixed_rule_timeframe_entry_target() -> None:
    text = (
        "5分钟图上，标普500突破前高时做多，止损放在前低下方，"
        "止盈目标价20点，每次三成仓位。"
    )
    claims = extract_claims(text, _meta())
    claim = _pick(claims, "突破", "entry_rule")
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["SPY"]
    assert claim["timeframe"] == "5m"
    assert claim["rules_normalised"]["direction"] == "long"
    blocks = claim["rules_normalised"]["entry_blocks"]
    assert any(
        b["block"] == "breakout" and b["indicator"] == "high" and b["operator"] == "breaks_above"
        for b in blocks
    )
    stop = claim["rules_normalised"]["stop_rule"]
    assert stop["block"] == "price_level"
    assert stop["indicator"] == "low"
    assert stop["operator"] == "below"
    target = claim["rules_normalised"]["target_rule"]
    assert target["block"] == "price_level"
    assert target["value"] == 20.0
    assert target["unit"] == "points"
    assert any("三成仓位" in (c.get("risk_rule") or "") for c in claims)


def test_pullback_and_short_ma_shorthand() -> None:
    text = (
        "今天比特币四小时图，当价格回踩20日均线企稳后做多，"
        "跌破五日线就止损，收盘卖出。"
    )
    claims = extract_claims(text, _meta())
    claim = _pick(claims, "回踩", "entry_rule")
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["BTC"]
    assert claim["timeframe"] == "4h"
    assert claim["rules_normalised"]["direction"] == "long"
    blocks = claim["rules_normalised"]["entry_blocks"]
    assert any(
        b["block"] == "pullback" and b["indicator"] == "MA" and b["period"] == 20.0
        for b in blocks
    )
    stop = claim["rules_normalised"]["stop_rule"]
    assert stop["block"] == "indicator"
    assert stop["indicator"] == "MA"
    assert stop["period"] == 5.0
    target = claim["rules_normalised"]["target_rule"]
    assert target["block"] == "exit_condition"
    assert target["indicator"] == "close"


def test_traditional_chinese_and_exact_quote_kept() -> None:
    text = "當黃金日線圖價格回踩20日均線站穩後買入，跌破均線就止損，收盤賣出。"
    claims = extract_claims(text, _meta())
    claim = _pick(claims, "回踩", "entry_rule")
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["GOLD"]
    assert claim["timeframe"] == "daily"
    assert claim["rules_normalised"]["direction"] == "long"
    blocks = claim["rules_normalised"]["entry_blocks"]
    assert any(
        b["block"] == "pullback" and b["indicator"] == "MA" and b["period"] == 20.0
        for b in blocks
    )
    stop = claim["rules_normalised"]["stop_rule"]
    assert stop["block"] == "indicator"
    assert stop["indicator"] == "MA"
    assert stop["operator"] == "below"
    assert claim["rules_normalised"]["target_rule"]["block"] == "exit_condition"
    # Normalisation is for matching only; the quote keeps the creator's text.
    assert "當黃金" in claim["quoted_text"]


def test_chinese_numerals_for_periods_stop_and_target() -> None:
    text = (
        "日线图，比特币当五日均线上穿二十日均线形成金叉时买入，"
        "止损百分之五，止盈两倍止损幅度，三成仓位。"
    )
    claims = extract_claims(text, _meta())
    claim = _pick(claims, "五日", "entry_rule")
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["BTC"]
    assert claim["timeframe"] == "daily"
    assert claim["rules_normalised"]["direction"] == "long"
    blocks = claim["rules_normalised"]["entry_blocks"]
    periods = {
        b["period"] for b in blocks if b["block"] == "crossover" and b["indicator"] == "MA"
    }
    assert {5.0, 20.0} <= periods
    stop = claim["rules_normalised"]["stop_rule"]
    assert stop["block"] == "percentage"
    assert stop["value"] == 5.0
    target = claim["rules_normalised"]["target_rule"]
    assert target["block"] == "r_multiple"
    assert target["value"] == 2.0


def test_full_width_digits_and_percent_are_normalised() -> None:
    text = "日线图，比特币站稳２０日均线时买入，止损百分之五，止盈２倍止损幅度。"
    claims = extract_claims(text, _meta())
    claim = _pick(claims, "站稳", "entry_rule")
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["BTC"]
    assert claim["timeframe"] == "daily"
    blocks = claim["rules_normalised"]["entry_blocks"]
    assert any(
        b["block"] == "indicator_condition"
        and b["indicator"] == "MA"
        and b["operator"] == "above"
        and b["period"] == 20.0
        for b in blocks
    )
    assert claim["rules_normalised"]["stop_rule"]["value"] == 5.0
    assert claim["rules_normalised"]["target_rule"]["value"] == 2.0


def test_half_parsed_chinese_claim_keeps_short_reason() -> None:
    # Video rule names entry, stop, asset, but no target or exit.
    text = "当价格突破20日均线时买入比特币，跌破10日均线止损。"
    claims = extract_claims(text, _meta())
    claim = next(c for c in claims if "买入" in (c.get("entry_rule") or ""))
    assert claim["testability"] == "partly_testable"
    assert claim["timeframe"] is None
    assert claim["missing_field"] == "target/exit"
    assert claim["short_reason"] and "target/exit" in claim["short_reason"]
    assert claim["target_rule"] is None
    assert claim["rules_normalised"]["target_rule"] is None
    assert claim["field_source"] == "context"
    assert "stop" in claim["context_fill_parts"]
    assert claim["field_sources"]["stop_rule"]["source"] == "context"

    # Blog rule with asset, entry and stop but no timeframe: no guessed 日线.
    blog_text = "比特币当价格突破20日均线时买入，跌破10日均线止损。"
    blog_claims = extract_claims(blog_text, _meta("blog"))
    blog_claim = next(c for c in blog_claims if "买入" in (c.get("entry_rule") or ""))
    assert blog_claim["testability"] == "partly_testable"
    assert blog_claim["timeframe"] is None
    assert blog_claim["missing_field"] == "timeframe"
    assert blog_claim["short_reason"] and "timeframe" in blog_claim["short_reason"]
    assert blog_claim["rules_normalised"]["timeframe"] is None

    # A negated stop must not fill the stop field.
    negated = (
        "日线图，比特币当价格突破20日均线时买入，不设止损，收盘卖出。"
    )
    neg_claims = extract_claims(negated, _meta())
    assert neg_claims
    assert all(c["stop_rule"] is None for c in neg_claims)
    assert all(c["rules_normalised"]["stop_rule"] is None for c in neg_claims)


def test_negatives_do_not_become_claims() -> None:
    negatives = [
        # Market commentary.
        "今天比特币大跌，价格跌破支撑，市场情绪很差，大家注意风险。",
        # Disclaimer.
        "本视频不构成任何投资建议，投资有风险，入市需谨慎。",
        # Promotion.
        "记得点赞和订阅，课程链接在简介里。",
        # Reported speech / market talk, not the creator's rule.
        "牛市时大家都说“买入并永远持有”，现在算是到了真正考验信仰的时候。",
        # Descriptive zones in a strategy explainer, not an entry condition.
        "50%以上的区域是溢价区，提供卖出机会，50%以下是折扣区，提供买入机会。",
        # Talk about another trader who does not use a stop.
        "很多交易员从来不止损，他们常年买跌下来的好公司，拿很久才卖。",
    ]
    for text in negatives:
        assert extract_claims(text, _meta()) == [], text


def test_real_stored_commentary_and_news_are_rejected() -> None:
    # Real sentences from stored Chinese transcripts that used to become claims.
    # Each one contains a trading word but is news, analysis, reported speech or
    # company commentary, not a rule.
    false_positives = [
        # Investor-community commentary about other people buying.
        "过去三年 支撑大家在AI这轮牛市中一路买入的底气 究竟来自哪里 答案只有一个 英伟达的财报",
        "是否应该在财报之前买入英伟达呢",
        # Company revenue target and analyst target ("目标" is not a trade target).
        "AMD在年初为Instinct AI GPU设定了35亿美元的营收目标 并在年内多次上调至50亿美元",
        "我们的目标是四季度 可能给自己的一个目标",
        # Price move and market-size news.
        "AMD的股价直接突破了330美元 验证了这一判断",
        "到2030年 更有望突破3万亿美元",
        # Definition of liquidity / stop orders, not a stop rule.
        "很大一部分概念是 价格总是会奔着流动性去运动 流动性就是别人挂的止损单 前面的高点上面 堆着空头的止损",
        # Short-fund news.
        "他招惹的从来不是某一个政客 更不是某一家孤立的做空基金",
        # Historical trade anecdote.
        "他买进一万五千包 当天收盘以后 德国宣布无限制潜艇战",
        # Reported analyst warning and brokerage note.
        "他指出 标普500指数一旦突破6300点这个關鍵位置 就會觸發他的“卖出警報”",
        "美國銀行策略師哈特尼特 發出了明確警告： 美股漲勢已呈過度 其設定的“賣出信號”只差臨門一腳",
        # Operating leverage / margin news.
        "經營杠杆 雷射器行業 技術代差带來的利潤非常驚人 比如新一代的 200G 雷射器 售价可能是老款的两倍",
        # Insider buying ratio, options flow, user and ad metrics.
        "内部人士买入明显多于卖出 这一现象再次表明 该指标对普通投资者而言 具备极高的参考价值 往往能够提供非常重要的 阶段性“抄底信号”",
        "都是买入看涨期权(CALL) 資金金額分別达到 997万美元、327万美元和244万美元",
        "市場份額也快速增長 比如 2024年第四季度 HOOD的加密貨幣交易收入直接暴漲了700%",
        # Fund-manager biography and tech product commentary.
        "他以极其苛刻的风险控制闻名 在 2008 年金融危机中逆势保住本金 并精准预警清仓",
        "Google Search中的AI Overviews 功能目前每月已吸引15億用戶使用 同時精准提高廣告推薦與轉化效率",
        "中期看 CPO 这种集成派 突破物理功耗极限",
        # Mindset talk and discretionary advice.
        "心态就两条 一是别死抱着一个仓位不放 进场就当这个判断随时会错 二是 FOMO 也就是怕踏空",
        "跟我们俱乐部同步了一下 我说这个地方你空舱不宜在家了 如果你有日内做空的 这里不宜在进场了",
        "前一天晚上就研究完了 这件事会带动哪些股票 开盘怎么走才进场 最多做多少 走成什么样就算看错",
        "要不要投资这家公司 那么我在加仓1000股27左右的位置 我就告诉大家可以考虑",
    ]
    for text in false_positives:
        assert extract_claims(text, _meta()) == [], text


def test_real_stored_descriptive_pattern_is_rejected() -> None:
    text = (
        "这些股票往往会先上涨20%到50%以上 然后回调并横盘整理一段时间 "
        "接着才会突破启动新一轮上涨 这是大多数零涨股的典型表现"
    )
    assert extract_claims(text, _meta()) == []


def test_real_rule_with_commentary_words_still_parses() -> None:
    # "做多的机会" and the RSI/MACD wording are rule language, not commentary.
    text = (
        "小时图，比特币只找做多的机会，当价格站稳20日均线时买入，"
        "跌破20日均线止损，目标价前高。"
    )
    claims = extract_claims(text, _meta())
    claim = _pick(claims, "站稳", "entry_rule")
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["BTC"]
    assert claim["timeframe"] == "1h"
    assert claim["rules_normalised"]["stop_rule"]["block"] == "indicator"
    assert claim["rules_normalised"]["target_rule"] is not None
