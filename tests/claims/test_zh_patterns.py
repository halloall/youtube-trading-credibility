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
    assert claim["field_source"] is None
    assert claim["field_source_sentence"] is None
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
    assert claim["field_source"] is None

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
