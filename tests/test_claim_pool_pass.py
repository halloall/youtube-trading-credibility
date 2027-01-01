"""Validity tests for the claim-pool pass on 2026-12-31."""

from __future__ import annotations

import json
from pathlib import Path

from backtest.spec import load_spec
from incremental.cards import build_spec_from_card, load_rule_card

ROOT = Path(__file__).resolve().parents[1]
CLAIM_ID = "e5a30d4755130bf1"


def _claim() -> dict:
    for line in (ROOT / "data" / "claims" / "index.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("claim_id") == CLAIM_ID:
            return row
    raise AssertionError(f"missing claim {CLAIM_ID}")


def test_claim_pool_card_builds_the_ready_spec():
    card = load_rule_card(ROOT / "docs" / "strategies" / f"{CLAIM_ID}.md")
    spec, reason = build_spec_from_card(card, _claim(), root=ROOT)
    assert reason is None
    assert spec["status"] == "ready"
    assert (spec["asset"], spec["venue"], spec["timeframe"], spec["side"]) == (
        "BTC-USD",
        "binance_btc",
        "1d",
        "short",
    )
    assert [block["block"] for block in spec["entry"]] == ["prev_close_break"]
    assert spec["exit"][0]["block"] == "prev_close_exit"
    assert spec["exit"][0]["lookback"] == 1
    assert spec["stop"]["block"] == "none"
    assert spec["target"]["block"] == "none"
    assert spec.get("defaults", {}) == {}
    disk_spec = load_spec(ROOT / "specs" / f"{CLAIM_ID}.yaml")
    assert disk_spec["status"] == "ready"
    assert disk_spec["entry"] == spec["entry"]
    assert disk_spec["exit"] == spec["exit"]


def test_claim_pool_result_has_both_costs_and_counts():
    result = json.loads(
        (ROOT / "data" / "backtest" / f"{CLAIM_ID}.json").read_text(encoding="utf-8")
    )
    assert result["meta"]["claim_id"] == CLAIM_ID
    for key in ("5", "2"):
        scenario = result["cost_scenarios"][key]
        assert scenario["metrics"]["trades"] == 412
    assert result["cost_scenarios"]["5"]["metrics"]["profit_factor"] == (
        result["metrics"]["profit_factor"]
    )
    assert result["cost_scenarios"]["2"]["metrics"]["profit_factor"] < 1.0

    index = json.loads(
        (ROOT / "data" / "scorecards" / "index.json").read_text(encoding="utf-8")
    )
    rows = [
        row
        for channel in index["channels"]
        for row in channel.get("claims") or []
        if row.get("claim_id") == CLAIM_ID
    ]
    assert len(rows) == 1
    assert rows[0]["counted"] is True
    assert rows[0]["duplicate_of"] is None
    assert index["multiple_testing_attempts"] == 191


def test_claim_pool_pass_report_matches_files():
    report = json.loads(
        (ROOT / "data" / "backtest" / "claim_pool_pass.json").read_text(encoding="utf-8")
    )
    assert report["no_card_or_spec_before"] == 477
    assert report["complete_runnable_claims"] == 1
    assert report["specs_built"] == 1
    assert report["left_out_total"] == 476
    assert sum(item["claims"] for item in report["left_out_reasons"]) == 476
    assert report["new_results"]["5bp"]["trades"] == 412
    assert report["new_results"]["2bp"]["trades"] == 412
    assert report["channels_gained_counted_rules"][0]["channel"] == "投机实验室"
    assert report["channels_gained_counted_rules"][0]["counted_after"] == 29
    assert report["channels_reached_three_counted_rules"] == []
    assert len(report["one_rule_short_channels"]) == 8
    assert len(report["two_rules_short_channels"]) == 3
