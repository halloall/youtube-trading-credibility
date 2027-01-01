"""Consistency tests for the data-block rerun and blocked-card scan (2026-12-31)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "data" / "backtest" / "data_block_rerun.json"
OLD_REPORT = ROOT / "data" / "backtest" / "data_block_pass.json"
SUMMARY = ROOT / "data" / "backtest" / "summary.json"
SCORECARDS = ROOT / "data" / "scorecards" / "index.json"

MISSING_SERIES_CARDS = {
    "2898e44b7bd296ec",
    "2e5bbcce52833469",
    "73e9d41f62ddd389",
    "838a3f34c4da7379",
    "860d1638fc9dc24e",
    "923ce8301b7b791b",
    "9ff1a89390a267ad",
    "ae4dc0b24e53887c",
    "b971e4fa09ce47ef",
    "f355067c5b299187",
}
NO_SIGNAL_CARDS = {"458bc40e7e2b9c42", "ce4a8e2b24fb74be"}


def _report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_data_block_rerun_is_side_by_side_with_old_0_of_40():
    report = _report()
    builder = report["builder_rerun"]
    assert builder["script"] == "scripts/data/build_data_block_series.py"
    assert builder["files_built"] == builder["files_byte_identical_to_stored"] == 17
    assert builder["files_same_sha256"] == 17
    assert builder["files_same_size_bytes"] == 17
    assert builder["files_same_rows"] == 17
    assert builder["mismatches"] == []
    old = json.loads(OLD_REPORT.read_text(encoding="utf-8"))
    rerun = report["data_block_pass"]
    assert rerun["old"]["claims_total"] == 40
    assert rerun["old"]["claims_runnable_now"] == 0
    assert rerun["new"]["claims_total"] == 40
    assert rerun["new"]["claims_runnable_now"] == 0
    assert rerun["new"]["new_counted_rules"] == 0
    assert rerun["new"]["cards_created"] == 0
    assert rerun["new"]["results_created"] == 0
    assert rerun["new"]["specs_rerun"] == []
    assert rerun["side_by_side"] == {
        "old_claims_runnable": 0,
        "new_claims_runnable": 0,
        "old_new_counted_rules": 0,
        "new_new_counted_rules": 0,
        "changed": False,
    }
    assert len(rerun["claims"]) == 40
    assert {c["claim_id"] for c in rerun["claims"]} == {
        c["claim_id"] for c in old["claims"]
    }
    assert rerun["same_inputs"]["claim_ids_sha256"]
    for claim in rerun["claims"]:
        assert claim["runnable"] is False
        assert claim["reason"].strip()
        assert not claim["has_card"]
        assert not claim["has_result"]
    assert rerun["new"]["claims_with_any_named_series_stored"] == 40
    assert rerun["new"]["claims_with_all_named_series_stored"] == 36
    assert rerun["new"]["claims_with_no_named_series_stored"] == 0


def test_blocked_card_scan_covers_all_blocked_and_no_signal_cards():
    report = _report()
    scan = report["blocked_card_scan"]
    assert scan["cards_checked"] == 100
    assert scan["blocked_cards"] == 98
    assert scan["no_signal_cards"] == 2
    assert scan["missing_price_series_cards"] == 10
    assert {c["claim_id"] for c in scan["cards"]} == MISSING_SERIES_CARDS
    assert {c["claim_id"] for c in scan["no_signal_cards_checked"]} == NO_SIGNAL_CARDS
    assert all(
        c["missing_price_series_blocker"] is False
        for c in scan["no_signal_cards_checked"]
    )
    assert scan["now_runnable"] == []
    assert set(scan["still_blocked"]) == MISSING_SERIES_CARDS
    assert scan["changed_state"] == []
    assert scan["count_changed_state"] == 0
    assert scan["new_counted_rules"] == 0
    assert scan["new_results"] == []
    assert scan["passes_5bp_new"] == 0
    assert scan["passes_2bp_new"] == 0
    assert scan["n_before"] == scan["n_after"] == 188
    assert scan["counted_rules_before"] == scan["counted_rules_after"] == 127
    for card in scan["cards"]:
        assert card["state"] == "blocked"
        assert card["still_blocked"] is True
        assert card["now_runnable"] is False
        assert card["changed_state"] is False
        assert card["categories"]
        assert card["detail"].strip()
        assert card["missing_rule_fields"]


def test_no_result_files_or_state_changes_for_missing_series_cards():
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    by_id = {row["claim_id"]: row for row in summary["specs"]}
    scorecards = json.loads(SCORECARDS.read_text(encoding="utf-8"))
    for cid in MISSING_SERIES_CARDS:
        assert by_id[cid]["status"] == "blocked"
        assert not (ROOT / "data" / "backtest" / f"{cid}.json").exists()
    for cid in NO_SIGNAL_CARDS:
        assert by_id[cid]["status"] == "no_signal"
    assert summary["count"] == 429
    assert summary["done_count"] == 195
    assert summary["no_signal_count"] == 2
    assert summary["blocked_count"] == 232
    assert scorecards["multiple_testing_attempts"] == 195
    index = (ROOT / "docs" / "strategies" / "index.md").read_text(encoding="utf-8")
    assert (
        "Total cards: 16839 (195 done, 0 ready/pending backtest, 231 blocked, "
        "2 no signal, 16411 card only)." in index
    )
