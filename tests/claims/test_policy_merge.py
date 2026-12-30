"""Owner policy, same-source overlap merge, spelling noise and new guards."""

from __future__ import annotations

from claims.chinese import normalize_zh
from claims.extractor import extract_claims
from claims.merge import merge_overlapping_claims
from claims.schema import load_schema, validate_claim


def _meta(source_type: str = "video", source_id: str = "POLICY_MERGE_1") -> dict:
    return {
        "channel": "Test Channel",
        "channel_id": "UC_POLICY_MERGE",
        "source_type": source_type,
        "source_id": source_id,
        "source_url": "",
        "published_at": None,
        "title": "Policy and merge test",
        "language": "en",
    }


def _claim(**overrides) -> dict:
    claim = {
        "claim_id": "0123456789abcdef",
        "channel": "Test Channel",
        "channel_id": "UC_POLICY_MERGE",
        "source_type": "video",
        "source_id": "VIDEO_1",
        "source_url": "",
        "published_at": None,
        "title": "Test",
        "language": "en",
        "quoted_text": "Buy SPY on the daily chart...",
        "asset_class": "etf",
        "assets": ["SPY"],
        "timeframe": "daily",
        "direction": "long",
        "regime": None,
        "entry_rule": "Buy SPY when the close breaks above the 20-day high.",
        "exit_rule": None,
        "stop_rule": "Place a stop loss below the low.",
        "target_rule": "Target 2R.",
        "risk_rule": None,
        "filters": [],
        "costs_mentioned": False,
        "claimed_result": None,
        "claimed_numbers": {
            "win_rate_pct": None,
            "return_pct": None,
            "multiple": None,
            "trade_count": None,
            "period": None,
            "raw": [],
        },
        "filled_from_context": False,
        "context_fill_range": None,
        "context_fill_parts": [],
        "field_source": None,
        "field_source_sentence": None,
        "rules_normalised": {
            "asset": "SPY",
            "timeframe": "daily",
            "direction": "long",
            "entry_blocks": [{"block": "breakout", "indicator": "high", "operator": "breaks_above", "period": None, "value": 20.0, "unit": "price", "fraction": None, "text": "breaks above 20-day high"}],
            "stop_rule": {"block": "price_level", "indicator": "low", "operator": "below", "period": None, "value": None, "unit": "price", "fraction": None, "text": "below the low"},
            "target_rule": {"block": "r_multiple", "indicator": None, "operator": None, "period": None, "value": 2.0, "unit": "r", "fraction": None, "text": "2R"},
        },
        "testability": "testable",
        "testability_reason": "Names an explicit rule.",
        "missing_field": None,
        "short_reason": None,
        "policy_reason": None,
        "merged_count": 1,
        "confidence": 0.9,
        "extractor": "rule_based",
        "extractor_version": "rules-v2",
        "review": "pending",
    }
    claim.update(overrides)
    return claim


def test_policy_marks_case_studies_and_own_positions_not_testable() -> None:
    cases = [
        (
            "Back in 2024, I bought SPY on the 15m chart after a breakout, "
            "with a stop loss below the low and a target at 2R.",
            "trade_case_study",
            "en",
        ),
        (
            "I am long SPY on the 15m chart, with my stop loss below the low "
            "and my target at 2R.",
            "own_position",
            "en",
        ),
        (
            "这是一个历史交易案例：当时我在比特币四小时图买入，止损放在前低下方，目标价2R。",
            "trade_case_study",
            "zh-Hans",
        ),
        (
            "我目前持有比特币四小时多单，止损放在前低下方，目标价2R。",
            "own_position",
            "zh-Hans",
        ),
        (
            "我计划在比特币日线图突破前高后买入，止损放在前低下方，目标价2R。",
            "own_position",
            "zh-Hans",
        ),
    ]
    schema = load_schema()
    for text, reason, language in cases:
        meta = {**_meta(), "language": language}
        claims = extract_claims(text, meta)
        policy_claims = [c for c in claims if c.get("policy_reason") == reason]
        assert policy_claims, (text, reason, claims)
        for claim in policy_claims:
            assert claim["testability"] == "partly_testable"
            assert claim["testability"] != "testable"
            assert claim["policy_reason"] == reason
            assert reason in claim["testability_reason"]
            assert claim["missing_field"] is None
            assert claim["short_reason"] is None
            assert validate_claim(claim, schema) == []
        assert not any(c["testability"] == "testable" for c in claims), text


def test_merge_collapses_same_source_asset_timeframe_direction_action() -> None:
    # Same key: same source, asset, timeframe, direction and entry action.
    same_a = _claim(
        claim_id="1111111111111111",
        quoted_text="Buy SPY when the close breaks above the 20-day high.",
    )
    same_b = _claim(
        claim_id="2222222222222222",
        quoted_text="Buy SPY on the daily chart when the 10-day high breaks.",
        entry_rule="Buy SPY on the daily chart when the 10-day high breaks.",
        confidence=0.7,
        testability="partly_testable",
    )
    merged = merge_overlapping_claims([same_a, same_b])
    assert len(merged) == 1
    assert merged[0]["merged_count"] == 2
    assert merged[0]["claim_id"] == "1111111111111111"
    assert merged[0]["quoted_text"] == same_a["quoted_text"]
    assert merged[0]["entry_rule"] == same_a["entry_rule"]
    assert merged[0]["testability"] == "testable"

    # Different asset, timeframe, direction, action or source must not merge.
    variants = [
        _claim(claim_id="aaaaaaaaaaaaaaaa", assets=["QQQ"], source_id="VIDEO_1"),
        _claim(claim_id="bbbbbbbbbbbbbbbb", timeframe="1h", source_id="VIDEO_1"),
        _claim(claim_id="cccccccccccccccc", direction="short", entry_rule="Sell SPY short on the daily chart.", source_id="VIDEO_1"),
        _claim(claim_id="dddddddddddddddd", entry_rule=None, target_rule=None, stop_rule="Place a stop loss below the low.", source_id="VIDEO_1"),
        _claim(claim_id="eeeeeeeeeeeeeeee", source_id="VIDEO_2"),
    ]
    kept = merge_overlapping_claims([same_a, *variants])
    assert len(kept) == 1 + len(variants)
    assert all(c["merged_count"] == 1 for c in kept[1:])

    policy_a = _claim(claim_id="ffffffffffffffff", policy_reason="own_position", testability="partly_testable")
    policy_b = _claim(claim_id="9999999999999999", policy_reason="own_position", testability="partly_testable")
    rule = _claim(claim_id="abcdefabcdefabcd")
    separated = merge_overlapping_claims([rule, policy_a, policy_b])
    assert len(separated) == 2
    assert {c["policy_reason"] for c in separated} == {None, "own_position"}
    policy_group = next(c for c in separated if c["policy_reason"] == "own_position")
    assert policy_group["merged_count"] == 2
    assert policy_group["testability"] == "partly_testable"


def test_extraction_merges_overlapping_chinese_candidates() -> None:
    text = (
        "日线图，比特币当价格站上20日均线时买入，止损放在前低下方，目标价2R。"
        "这是第一句背景说明。"
        "这是第二句背景说明。"
        "这是第三句背景说明。"
        "日线图，比特币当价格突破前高时买入，止损放在前低下方，目标价2R。"
    )
    claims = extract_claims(text, {**_meta(), "language": "zh-Hans"})
    matched = [
        c for c in claims
        if c["assets"] == ["BTC"] and c["timeframe"] == "daily" and c["direction"] == "long"
    ]
    assert len(matched) == 1
    assert matched[0]["merged_count"] >= 2
    assert matched[0]["testability"] == "testable"


def test_spelling_noise_map_is_explicit_and_used_before_matching() -> None:
    assert normalize_zh("指营直损") == "止盈止损"
    assert normalize_zh("止赢做动") == "止盈做多"

    text = "日线图，比特币当价格站上20日均线时买入，跌破均线直损，指营2R。"
    claims = extract_claims(text, {**_meta(), "language": "zh-Hans"})
    claim = next(c for c in claims if c["assets"] == ["BTC"])
    assert claim["rules_normalised"]["stop_rule"] is not None
    assert claim["rules_normalised"]["target_rule"] is not None
    # The stored creator quote keeps the original ASR spelling.
    assert "直损" in claim["quoted_text"]
    assert "指营" in claim["quoted_text"]


def test_reported_speech_and_trade_plan_talk_guards() -> None:
    rejected = [
        "He said to buy SPY on the 15m chart with a stop loss below the low and a 2R target.",
        "According to an analyst, buy QQQ on the daily chart with a stop below the low and a 2R target.",
        "他说比特币日线图价格站稳20日均线就买入，跌破均线止损，目标价2R。",
        "Watching SPY on the 15m chart for a breakout, no trade yet.",
        "接下来关注比特币日线图这个位置，如果突破就准备买入。",
        "目前我们观察标普500日线走势，等待信号出现。",
    ]
    for text in rejected:
        language = "zh-Hans" if any("\u4e00" <= ch <= "\u9fff" for ch in text) else "en"
        assert extract_claims(text, {**_meta(), "language": language}) == [], text
