"""Checks for the reviewed one-field fills of the five promoted channels."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from claims.schema import load_schema, validate_claim

ROOT = Path(__file__).resolve().parents[2]


def _load_script():
    spec = importlib.util.spec_from_file_location(
        "apply_promoted_five_gap_fills",
        ROOT / "scripts" / "claims" / "apply_promoted_five_gap_fills.py",
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _review():
    return json.loads(
        (ROOT / "data" / "claims" / "promoted_five_gap_review.json").read_text(
            encoding="utf-8"
        )
    )


def _report():
    return json.loads(
        (ROOT / "data" / "claims" / "promoted_five_gap_report.json").read_text(
            encoding="utf-8"
        )
    )


def test_promoted_review_covers_all_191_claims():
    review = _review()
    report = _report()
    assert report["scope"]["claims_looked_at"] == 191
    assert len(review["claims"]) == 191
    assert len({item["claim_id"] for item in review["claims"]}) == 191
    assert report["before"]["scope"] == {
        "claims": 191,
        "testable": 0,
        "partly_testable": 80,
        "not_testable": 111,
    }
    assert report["after"]["scope"] == report["before"]["scope"]
    counts = {entry["channel_slug"]: entry for entry in report["per_channel"]}
    assert counts["yitalks"]["claims_looked_at"] == 89
    assert counts["financial-wisdom"]["claims_looked_at"] == 72
    assert counts["laofeng-trading"]["claims_looked_at"] == 30
    for entry in report["per_channel"]:
        assert (
            entry["stay_partly"]
            + entry["hopeless_opinions"]
            + entry["became_testable"]
            == entry["claims_looked_at"]
        )
    assert report["after"]["fields_filled"] == 2
    assert report["after"]["became_testable"] == 0
    assert report["after"]["specs_created"] == 0


def test_promoted_fills_have_exact_stored_quote_and_span():
    report = _report()
    assert len(report["fills"]) == 2
    transcripts = {}
    for path in (ROOT / "data" / "youtube" / "transcripts").glob("*/*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            transcripts[row["video_id"]] = (row.get("text") or "", path, row)
    for fill in report["fills"]:
        assert fill["field"] == "assets"
        assert fill["value"] == ["DAX"]
        assert fill["after_testability"] == "partly_testable"
        claim = json.loads(
            (
                ROOT / "data" / "claims" / fill["channel_slug"] / f"{fill['claim_id']}.json"
            ).read_text(encoding="utf-8")
        )
        source = claim["field_sources"]["assets"]
        assert source["source"] == "stored_text"
        assert source["span_source"] == "source_text"
        assert source["quote"] == fill["quote"]
        assert source["span"] == fill["span"]
        text, _path, _row = transcripts[fill["source_id"]]
        start, end = source["span"]
        assert start == fill["offset"]
        assert text[start:end] == source["quote"]
        assert claim["assets"] == ["DAX"]
        assert claim["rules_normalised"]["asset"] == "DAX"
        assert claim["field_source"] == "stored_text"
        assert claim["field_source_sentence"] == source["quote"]
        assert validate_claim(claim, load_schema()) == []


def test_promoted_review_rejects_quote_not_at_stored_offset():
    module = _load_script()
    review = _review()
    fill_item = next(item for item in review["claims"] if item["classification"] == "fill")
    claim = json.loads(
        (
            ROOT
            / "data"
            / "claims"
            / fill_item["channel_slug"]
            / f"{fill_item['claim_id']}.json"
        ).read_text(encoding="utf-8")
    )
    store = module.TranscriptStore(ROOT)
    bad = dict(fill_item)
    bad["offset"] = int(fill_item["offset"]) + 1
    with pytest.raises(ValueError, match="does not match stored text at offset"):
        module._validate_fill(bad, claim, store)


def test_promoted_review_markdown_exists():
    path = ROOT / "data" / "claims" / "promoted_five_gap_review.md"
    text = path.read_text(encoding="utf-8")
    assert "| Financial Wisdom | 72 | 2 | 0 | 24 | 48 |" in text
    assert "Spiro tested a simple momentum system on DAX futures from 1991 to 2021." in text
    assert "Quote offset: `10456`" in text
    assert len(_report()["claims"]) == 191
