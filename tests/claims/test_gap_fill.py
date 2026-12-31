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
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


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


def test_timeframe_fill_accepts_word_number_in_quote_and_rejects_transition():
    claim = _claim(
        timeframe=None,
        quoted_text=(
            "I want you to go into your one minute chart and flush it out. "
            "Buy QQQ when the RSI crosses above 30."
        ),
        rules_normalised={"asset": "QQQ", "timeframe": None},
    )
    decision = evaluate_gap_fill(
        claim,
        {"source_type": "video", "title": "QQQ setup", "description": ""},
        claim["quoted_text"],
        prose=False,
    )
    assert decision["fills"]
    assert decision["fills"][0]["value"] == "1m"
    assert "one minute chart" in decision["fills"][0]["quote"]

    claim = _claim(
        timeframe=None,
        quoted_text="Buy QQQ when the RSI crosses above 30.",
        rules_normalised={"asset": "QQQ", "timeframe": None},
    )
    source = (
        "We're going to go right on into the 1-minute time frame. "
        "Buy QQQ when the RSI crosses above 30."
    )
    decision = evaluate_gap_fill(
        claim,
        {"source_type": "video", "title": "QQQ setup", "description": ""},
        source,
        prose=False,
    )
    assert decision["fills"] == []


def test_timeframe_fill_rejects_distant_source_and_other_paragraph():
    claim = _claim(
        timeframe=None,
        quoted_text="Buy QQQ when the RSI crosses above 30.",
        rules_normalised={"asset": "QQQ", "timeframe": None},
    )
    source = "Filler commentary. " * 120 + "QQQ is on the daily chart."
    meta = {"source_type": "video", "title": "QQQ setup", "description": ""}
    decision = evaluate_gap_fill(claim, meta, source, prose=False)
    assert decision["fills"] == []

    prose_source = (
        "Buy QQQ when the RSI crosses above 30.\n\n"
        "Background paragraph.\n\n"
        "QQQ is on the daily chart."
    )
    meta = {"source_type": "blog", "title": "QQQ setup", "description": ""}
    decision = evaluate_gap_fill(
        _claim(
            timeframe=None,
            quoted_text="Buy QQQ when the RSI crosses above 30.",
            rules_normalised={"asset": "QQQ", "timeframe": None},
        ),
        meta,
        prose_source,
        prose=True,
    )
    assert decision["fills"] == []


def test_stop_and_target_named_level_normalisation():
    quoted = (
        "Buy QQQ when the RSI crosses above 30. "
        "Place the stop loss just above the volume imbalance. "
        "Initial target is the daily high."
    )
    claim = _claim(
        quoted_text=quoted,
        entry_rule="Buy QQQ when the RSI crosses above 30.",
        exit_rule=None,
        stop_rule=None,
        target_rule=None,
        rules_normalised={"asset": "QQQ", "timeframe": "daily"},
    )
    meta = {"source_type": "blog", "title": "QQQ setup", "description": ""}
    decision = evaluate_gap_fill(claim, meta, quoted, prose=True)
    fields = {item["field"]: item for item in decision["fills"]}
    assert fields["stop_rule"]["value"]["block"] == "price_level"
    assert fields["stop_rule"]["value"]["indicator"] == "imbalance"
    assert fields["stop_rule"]["value"]["operator"] == "above"
    assert fields["target_rule"]["value"]["indicator"] == "high"


def test_source_cache_records_file_line_for_video_and_blog(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "apply_gap_fills", ROOT / "scripts" / "claims" / "apply_gap_fills.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    transcript = tmp_path / "data" / "youtube" / "transcripts" / "UC1" / "2026-01.jsonl"
    transcript.parent.mkdir(parents=True)
    transcript.write_text(
        json.dumps({"video_id": "other", "text": "x", "title": "x", "description": ""})
        + "\n"
        + json.dumps(
            {
                "video_id": "vid1",
                "text": "We exit when price closes below the slow EMA.",
                "title": "Strategy",
                "description": "",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    blog = tmp_path / "data" / "blog" / "chan" / "post1.json"
    blog.parent.mkdir(parents=True)
    blog.write_text(
        "{\n  \"title\": \"Post\",\n  \"description\": \"Desc\",\n  \"text\": \"Body quote.\"\n}\n",
        encoding="utf-8",
    )
    cache = module.SourceTextCache(tmp_path / "data", tmp_path)
    video_prov = cache.provenance(
        {"source_type": "video", "source_id": "vid1"},
        "chan",
        "We exit when price closes below the slow EMA.",
        "source_text",
        "source_text",
    )
    assert video_prov == {
        "source_file": "data/youtube/transcripts/UC1/2026-01.jsonl",
        "source_line": 2,
        "source_field": "text",
    }
    blog_prov = cache.provenance(
        {"source_type": "blog", "source_id": "post1"}, "chan", "Body quote.", "source_text", "source_text"
    )
    assert blog_prov == {
        "source_file": "data/blog/chan/post1.json",
        "source_line": 4,
        "source_field": "text",
    }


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
