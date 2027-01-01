"""Offline tests for the claim-card writer."""

from __future__ import annotations

import json
from pathlib import Path

from claims.card_writer import write_claim_cards


def _complete_claim(claim_id: str = "abcdef0123456789") -> dict:
    return {
        "claim_id": claim_id,
        "channel": "Test Channel",
        "channel_id": "UCtest",
        "channel_slug": "test-channel",
        "source_type": "video",
        "source_id": "vid-1",
        "source_url": "https://www.youtube.com/watch?v=vid-1",
        "published_at": "2026-12-01T00:00:00Z",
        "title": "A complete test rule",
        "quoted_text": "Buy SPY daily when RSI(2) is below 10 and exit above 70; stop at 2 ATR.",
        "assets": ["SPY"],
        "asset_class": "etf",
        "timeframe": "daily",
        "direction": "long",
        "entry_rule": "Buy when the 2-period RSI is below 10.",
        "exit_rule": "Sell when the 2-period RSI is above 70.",
        "stop_rule": "Stop at 2 ATR below entry.",
        "target_rule": "No fixed target.",
        "risk_rule": "Risk 1% of equity per trade.",
        "filters": ["rsi"],
        "costs_mentioned": True,
        "testability": "testable",
        "testability_reason": "Names an explicit entry condition, exit, stop, asset and timeframe.",
        "missing_field": None,
        "rules_normalised": {
            "asset": "SPY",
            "timeframe": "daily",
            "direction": "long",
            "entry_blocks": None,
            "stop_rule": None,
            "target_rule": None,
        },
    }


def _make_root(tmp_path: Path, claims: list[dict]) -> Path:
    root = tmp_path / "repo"
    for rel in ("data/claims/test-channel", "data/backtest", "specs", "docs/strategies"):
        (root / rel).mkdir(parents=True, exist_ok=True)
    with (root / "data/claims/index.jsonl").open("w", encoding="utf-8") as handle:
        for claim in claims:
            row = {key: value for key, value in claim.items() if key != "quoted_text"}
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            path = root / "data/claims/test-channel" / f"{claim['claim_id']}.json"
            path.write_text(json.dumps(claim, ensure_ascii=False), encoding="utf-8")
    return root


def test_complete_claim_makes_a_full_card_with_both_cost_levels_not_yet_run(tmp_path: Path):
    claim = _complete_claim()
    root = _make_root(tmp_path, [claim])

    stats = write_claim_cards(root)

    assert stats["claims_read"] == 1
    assert stats["cards_written"] == 1
    assert stats["cards_complete"] == 1
    assert stats["cards_missing_field"] == 0
    card_path = root / "docs/strategies" / f"{claim['claim_id']}.md"
    text = card_path.read_text(encoding="utf-8")
    for expected in (
        f"# Rule card: {claim['claim_id']} — A complete test rule",
        "- **Asset:** SPY",
        "- **Timeframe:** daily",
        "- **Side:** long",
        "- **Entry:** Buy when the 2-period RSI is below 10.",
        "- **Exit:** Sell when the 2-period RSI is above 70.",
        "- **Stop:** Stop at 2 ATR below entry.",
        "- **Size:** Risk 1% of equity per trade.",
        "- **Costs:** mentioned in the claim text",
        "5 bp per side (headline):** not yet run",
        "2 bp per side (optimistic):** not yet run",
        "https://www.youtube.com/watch?v=vid-1",
        "A complete test rule",
        "Test Channel",
        "Buy SPY daily when RSI(2) is below 10",
        "- **Status:** complete — not yet run",
    ):
        assert expected in text, expected
    assert "- **Blocked:**" not in text
    for field in ("Asset", "Timeframe", "Side", "Entry", "Exit", "Stop", "Target", "Size", "Costs"):
        assert f"- **{field}:** missing" not in text, field
    index = (root / "docs/strategies/index.md").read_text(encoding="utf-8")
    assert f"]({claim['claim_id']}.md)" in index


def test_missing_exit_card_says_exit_is_missing_and_is_not_counted(tmp_path: Path):
    claim = _complete_claim("1111111111111111")
    claim["exit_rule"] = None
    claim["testability"] = "partly_testable"
    claim["testability_reason"] = "Missing: exit."
    claim["missing_field"] = "exit or stop"
    root = _make_root(tmp_path, [claim])

    stats = write_claim_cards(root)

    assert stats["cards_complete"] == 0
    assert stats["cards_missing_field"] == 1
    assert stats["missing_core_by_field"]["exit"] == 1
    text = (root / "docs/strategies" / f"{claim['claim_id']}.md").read_text(encoding="utf-8")
    assert "- **Exit:** missing — creator did not state an exit rule." in text
    assert "- **Card fields:** missing a field (exit)." in text
    assert "- **Blocked:** Card incomplete: missing exit" in text
    assert "not yet run" in text
    assert not (root / "specs" / f"{claim['claim_id']}.yaml").exists()
    assert not (root / "data/backtest" / f"{claim['claim_id']}.json").exists()
    index = (root / "docs/strategies/index.md").read_text(encoding="utf-8")
    line = next(line for line in index.splitlines() if claim["claim_id"] in line)
    assert "card only (no spec yet)" in line
    assert "blocked" not in line


def test_rerun_does_not_make_a_second_card_and_keeps_hand_written_notes(tmp_path: Path):
    claim = _complete_claim("2222222222222222")
    root = _make_root(tmp_path, [claim])
    write_claim_cards(root)
    card_path = root / "docs/strategies" / f"{claim['claim_id']}.md"
    original = card_path.read_text(encoding="utf-8")
    card_path.write_text(original + "\n## Notes\n\nKeep this hand-written note.\n", encoding="utf-8")

    second = write_claim_cards(root)
    assert second["cards_written"] == 0
    assert second["cards_updated"] == 1
    cards = sorted(p.name for p in (root / "docs/strategies").glob("*.md") if p.name != "index.md")
    assert cards == [f"{claim['claim_id']}.md"]
    text = card_path.read_text(encoding="utf-8")
    assert "Keep this hand-written note." in text
    assert text.count("Keep this hand-written note.") == 1
    third = write_claim_cards(root)
    assert third["cards_written"] == 0
    assert third["cards_updated"] == 0
    assert third["cards_unchanged"] == 1


def test_check_catches_an_edited_card_and_accepts_clean_cards(tmp_path: Path):
    claim = _complete_claim("3333333333333333")
    root = _make_root(tmp_path, [claim])
    write_claim_cards(root)
    clean = write_claim_cards(root, check=True)
    assert clean["problems"] == []

    card_path = root / "docs/strategies" / f"{claim['claim_id']}.md"
    edited = card_path.read_text(encoding="utf-8").replace("- **Asset:** SPY", "- **Asset:** QQQ", 1)
    card_path.write_text(edited, encoding="utf-8")
    failed = write_claim_cards(root, check=True)
    assert failed["problems"]
    assert any(claim["claim_id"] in problem for problem in failed["problems"])
    # --check must not repair the card.
    assert "- **Asset:** QQQ" in card_path.read_text(encoding="utf-8")
