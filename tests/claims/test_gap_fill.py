"""Offline tests for deterministic one-field gap fills."""

from __future__ import annotations

from claims.extractor import extract_claims
from claims.gap_fill import (
    GROUP_ASSETS,
    GROUP_EXIT_STOP,
    GROUP_TIMEFRAME,
    apply_gap_fills,
    evaluate_gap_fill,
    missing_field_group,
)
from claims.schema import load_schema, validate_claim


def _claim(**overrides):
    claim = {
        "channel": "Test",
        "channel_id": "test",
        "source_type": "blog",
        "source_id": "src1",
        "title": "Test",
        "language": "en",
        "quoted_text": "Buy QQQ when the RSI crosses above 30.",
        "context": "",
        "asset_class": None,
        "assets": ["QQQ"],
        "timeframe": "daily",
        "direction": "long",
        "entry_rule": "Buy QQQ when the RSI crosses above 30.",
        "exit_rule": "Sell when the RSI crosses below 70.",
        "stop_rule": None,
        "target_rule": None,
        "risk_rule": None,
        "field_sources": {},
        "rules_normalised": {
            "asset": "QQQ",
            "timeframe": "daily",
            "direction": "long",
            "entry_blocks": [{"block": "indicator_condition"}],
            "stop_rule": None,
            "target_rule": {"block": "exit_condition"},
        },
    }
    claim.update(overrides)
    return claim


def test_missing_field_group_uses_schema_field_names():
    assert missing_field_group(_claim()) is None
    assert (
        missing_field_group(_claim(timeframe=None)) == GROUP_TIMEFRAME == "timeframe"
    )
    assert missing_field_group(_claim(assets=[])) == GROUP_ASSETS == "assets"
    assert (
        missing_field_group(_claim(exit_rule=None, stop_rule=None, target_rule=None))
        == GROUP_EXIT_STOP
        == "exit_rule, stop_rule, target_rule"
    )


def test_timeframe_fill_from_description_keeps_quote_and_span():
    claim = _claim(
        timeframe=None,
        quoted_text="Buy QQQ when the RSI crosses above 30.",
        rules_normalised={"asset": "QQQ", "timeframe": None},
    )
    description = "We trade this setup on the 1-hour chart. Risk is fixed."
    meta = {"source_type": "blog", "title": "QQQ setup", "description": description}
    decision = evaluate_gap_fill(claim, meta, "", prose=True)
    assert decision["fills"]
    fill = decision["fills"][0]
    assert fill["field"] == "timeframe"
    assert fill["value"] == "1h"
    assert fill["quote"] == "We trade this setup on the 1-hour chart."
    start, end = fill["span"]
    assert description[start:end] == fill["quote"]
    assert fill["span_source"] == "description"

    applied = apply_gap_fills(claim, meta, "", prose=True)
    assert applied["fills"]
    assert claim["timeframe"] == "1h"
    assert claim["rules_normalised"]["timeframe"] == "1h"
    assert claim["field_source"] == "stored_text"
    assert claim["field_source_sentence"] == fill["quote"]
    source = claim["field_sources"]["timeframe"]
    assert source["source"] == "stored_text"
    assert source["quote"] == fill["quote"]
    assert source["span"] == [start, end]
    assert source["span_source"] == "description"


def test_timeframe_fill_requires_same_asset_in_source_sentence():
    claim = _claim(
        timeframe=None,
        assets=["NQ"],
        quoted_text="Buy NQ when the RSI crosses above 30.",
        rules_normalised={"asset": "NQ", "timeframe": None},
    )
    source = "Filler. ES is on the daily chart. Buy NQ when the RSI crosses above 30."
    meta = {"source_type": "video", "title": "NQ setup", "description": ""}
    # The daily sentence names a different asset (ES), so it cannot be tied to
    # this NQ claim.
    decision = evaluate_gap_fill(claim, meta, source, prose=False)
    assert decision["fills"] == []
    assert decision["reason"] == "no_timeframe_stated"

    source = "Filler. NQ is on the daily chart. Buy NQ when the RSI crosses above 30."
    decision = evaluate_gap_fill(claim, meta, source, prose=False)
    assert decision["fills"]
    fill = decision["fills"][0]
    assert fill["value"] == "daily"
    assert source[fill["span"][0]:fill["span"][1]] == fill["quote"]
    assert fill["span_source"] == "source_text"


def test_timeframe_fill_stays_empty_when_multiple_timeframes_are_named():
    claim = _claim(
        timeframe=None,
        quoted_text="Buy QQQ when the RSI crosses above 30.",
        rules_normalised={"asset": "QQQ", "timeframe": None},
    )
    meta = {
        "source_type": "blog",
        "title": "QQQ setup",
        "description": "Use QQQ on the 1-hour chart or QQQ on the daily chart.",
    }
    decision = evaluate_gap_fill(claim, meta, "", prose=True)
    assert decision["fills"] == []
    assert decision["reason"] == "ambiguous_timeframe"


def test_asset_fill_uses_nearest_labelled_pair_line_in_source():
    quoted = "Buy when the RSI crosses above 30 and sell when the RSI crosses below 70."
    source = (
        "Pair: EUR/USD\n"
        "First setup details.\n"
        + quoted
        + "\nSecond setup.\n"
        "Pair: GBP/USD\n"
    )
    claim = _claim(
        assets=[],
        quoted_text=quoted,
        rules_normalised={"asset": None, "timeframe": "daily"},
    )
    meta = {"source_type": "blog", "title": "Forex setups", "description": ""}
    decision = evaluate_gap_fill(claim, meta, source, prose=True)
    assert decision["fills"]
    fill = decision["fills"][0]
    assert fill["field"] == "assets"
    assert fill["value"] == ["EURUSD"]
    assert fill["quote"] == "Pair: EUR/USD"
    assert source[fill["span"][0]:fill["span"][1]] == "Pair: EUR/USD"
    assert fill["span_source"] == "source_text"

    applied = apply_gap_fills(claim, meta, source, prose=True)
    assert applied["fills"]
    assert claim["assets"] == ["EURUSD"]
    assert claim["asset_class"] == "fx"
    assert claim["rules_normalised"]["asset"] == "EURUSD"


def test_asset_fill_stays_empty_when_scope_names_multiple_assets():
    claim = _claim(
        assets=[],
        quoted_text="Buy QQQ or SPY when the RSI crosses above 30.",
        rules_normalised={"asset": None, "timeframe": "daily"},
    )
    meta = {"source_type": "blog", "title": "Index setup", "description": ""}
    decision = evaluate_gap_fill(claim, meta, claim["quoted_text"], prose=True)
    assert decision["fills"] == []
    assert decision["reason"] == "ambiguous_asset"


def test_exit_stop_fill_quotes_explicit_sentence_and_span():
    quoted = (
        "Buy QQQ when the RSI crosses above 30 on the daily chart. "
        "Place a stop loss at 2% below entry. "
        "Sell when the RSI crosses below 70."
    )
    claim = _claim(
        quoted_text=quoted,
        entry_rule=quoted.split(".")[0] + ".",
        exit_rule=None,
        stop_rule=None,
        target_rule=None,
        rules_normalised={"asset": "QQQ", "timeframe": "daily"},
    )
    meta = {"source_type": "blog", "title": "QQQ setup", "description": ""}
    decision = evaluate_gap_fill(claim, meta, quoted, prose=True)
    fields = {item["field"]: item for item in decision["fills"]}
    assert "stop_rule" in fields
    stop = fields["stop_rule"]
    assert stop["quote"] == "Place a stop loss at 2% below entry."
    assert quoted[stop["span"][0]:stop["span"][1]] == stop["quote"]
    assert isinstance(stop["value"], dict)
    assert stop["value"]["block"] == "percentage"

    applied = apply_gap_fills(claim, meta, quoted, prose=True)
    assert applied["fills"]
    assert claim["stop_rule"] == stop["quote"]
    assert claim["rules_normalised"]["stop_rule"] == stop["value"]
    assert claim["field_sources"]["stop_rule"]["quote"] == stop["quote"]


def test_exit_stop_fill_stays_empty_without_explicit_exit_or_stop():
    claim = _claim(
        exit_rule=None,
        stop_rule=None,
        target_rule=None,
        quoted_text="Buy QQQ when the RSI crosses above 30 on the daily chart.",
        rules_normalised={"asset": "QQQ", "timeframe": "daily"},
    )
    meta = {"source_type": "blog", "title": "QQQ setup", "description": ""}
    decision = evaluate_gap_fill(claim, meta, claim["quoted_text"], prose=True)
    assert decision["fills"] == []
    assert decision["reason"] == "no_exit_or_stop_stated"


def test_extractor_applies_timeframe_gap_fill_and_validates_schema():
    meta = {
        "channel": "Test",
        "channel_id": "test",
        "source_type": "blog",
        "source_id": "src1",
        "source_url": None,
        "published_at": None,
        "title": "QQQ setup",
        "description": "",
        "language": "en",
    }
    filler = " ".join(["Market background commentary without a rule."] * 120)
    text = (
        "Buy QQQ when the RSI crosses above 30. Sell when the RSI crosses below 70. "
        + filler
        + " QQQ is on the daily chart."
    )
    claims = extract_claims(text, meta)
    filled = next(
        c
        for c in claims
        if (c.get("field_sources") or {}).get("timeframe", {}).get("source")
        == "stored_text"
    )
    assert filled["timeframe"] == "daily"
    assert filled["testability"] == "testable"
    assert filled["field_source"] == "stored_text"
    assert filled["field_source_sentence"] == "QQQ is on the daily chart."
    source = filled["field_sources"]["timeframe"]
    assert source["quote"] == "QQQ is on the daily chart."
    assert text[source["span"][0]:source["span"][1]] == source["quote"]
    assert source["span_source"] == "source_text"
    assert validate_claim(filled, load_schema()) == []
