"""Offline tests for reviewed one-field-short context fills."""

from __future__ import annotations

import json
from pathlib import Path

from claims.context_fill import (
    FILLS_PATH,
    claim_key,
    get_reviewed_fill,
    one_field_missing,
    reviewed_exit_normalised,
)
from claims.extractor import extract_claims
from claims.schema import load_schema, validate_claim

META = {
    "channel": "Quantified Strategies",
    "channel_id": "web-quantifiedstrategies",
    "source_type": "blog",
    "source_id": "test-source",
    "source_url": "https://example.test/post",
    "published_at": "2026-01-01T00:00:00Z",
    "title": "Test post",
    "language": "en",
}


def test_registry_has_unique_keys_and_allowed_fields():
    doc = json.loads(FILLS_PATH.read_text(encoding="utf-8"))
    fills = doc["fills"]
    assert fills
    keys = [entry["key"] for entry in fills]
    assert len(keys) == len(set(keys))
    for entry in fills:
        assert entry["field"] in {"entry", "exit", "target", "stop", "timeframe", "asset"}
        assert entry["sentence"].strip()
        assert entry["key"] == claim_key(entry["channel"], entry["source_id"], entry["key"].split("|")[2]) or entry["key"].startswith(
            f"{entry['channel']}|{entry['source_id']}|"
        )


def test_one_field_missing_only_returns_single_field():
    assert one_field_missing("Missing: exit or stop.") == "exit or stop"
    assert one_field_missing("Missing: asset, entry condition.") is None
    assert one_field_missing("Names an explicit rule.") is None


def test_unfilled_one_field_claim_keeps_reason_and_missing_field(monkeypatch):
    text = "Buy SPY at the close when the 20-day moving average crosses above the 50-day moving average."
    monkeypatch.setattr("claims.extractor.get_reviewed_fill", lambda *_: None)
    claims = extract_claims(text, META)
    claim = next(c for c in claims if c["assets"] == ["SPY"])
    assert claim["testability"] == "partly_testable"
    assert claim["field_source"] is None
    assert claim["missing_field"] == "exit or stop"
    assert "left short" in claim["short_reason"]
    assert claim["rules_normalised"]["target_rule"] is None


def test_reviewed_explicit_exit_fills_claim_and_validates(monkeypatch):
    text = (
        "Buy SPY at the close when the 20-day moving average crosses above the 50-day moving average. "
        "Price below: Get out (sell)."
    )
    monkeypatch.setattr("claims.extractor.get_reviewed_fill", lambda *_: None)
    baseline = extract_claims(text, META)
    base = next(c for c in baseline if c["assets"] == ["SPY"])
    assert base["testability"] == "partly_testable"
    assert base["missing_field"] == "exit or stop"

    entry = {
        "key": claim_key(META["channel"], META["source_id"], base["quoted_text"]),
        "channel": META["channel"],
        "source_id": META["source_id"],
        "field": "exit",
        "sentence": "Price below: Get out (sell).",
        "value": None,
    }
    monkeypatch.setattr("claims.extractor.get_reviewed_fill", lambda *_: entry)
    claims = extract_claims(text, META)
    filled = next(c for c in claims if c["field_source_sentence"] == entry["sentence"])
    assert filled["testability"] == "testable"
    assert filled["field_source"] == "quote"
    assert filled["field_source_sentence"] == entry["sentence"]
    assert filled["missing_field"] is None
    assert filled["rules_normalised"]["target_rule"]["block"] == "exit_condition"
    assert filled["rules_normalised"]["target_rule"]["operator"] == "below"
    assert validate_claim(filled, load_schema()) == []


def test_reviewed_exit_normaliser_needs_an_explicit_sentence():
    explicit = reviewed_exit_normalised("When the RSI reaches 50, sell.", prose=True)
    assert explicit["has_target_or_exit"] is True
    assert explicit["target_normalised"]["indicator"] == "rsi"
    assert explicit["target_normalised"]["value"] == 50.0

    # A sentence that names no exit action must not become a rule.
    vague = reviewed_exit_normalised("The market looks strong today.", prose=True)
    assert vague["has_target_or_exit"] is False


def test_context_fill_lookup_does_not_guess_missing_keys():
    assert get_reviewed_fill("Quantified Strategies", "unknown-source", "unknown quote") is None
