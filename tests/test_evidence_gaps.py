from __future__ import annotations

import json
from pathlib import Path

from scoring.evidence_gaps import (
    EVIDENCE_GAPS_TITLE,
    REASON_GROUPS,
    TARGET_COUNTED_RULES,
    build_evidence_gaps,
    build_evidence_gaps_markdown,
    classify_blocked_reason,
)

ROOT = Path(__file__).resolve().parents[1]


def test_classifier_uses_existing_reason_groups():
    cases = [
        (
            {"blocker": "data", "blocked_reason": "No stored daily bars for GOLD; only GLD is stored."},
            "No stored price data",
        ),
        (
            {"blocker": "data", "blocked_reason": "No stored order-flow or options GEX data."},
            "Needs paid data",
        ),
        (
            {"blocker": "data", "blocked_reason": "No stored Norgate Nasdaq-100 additions calendar."},
            "Needs paid data",
        ),
        (
            {"blocker": "both", "blocked_reason": "No stored ES 1h bars and no RSI block."},
            "Stored data plus engine/rule value both missing",
        ),
        (
            {"blocker": "indicator", "blocked_reason": "No engine block for pitchfork entry."},
            "Missing engine block or indicator definition",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The chart timeframe is not stated in the quote."},
            "Ambiguous timeframe",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The quote gives no entry condition for QQQ."},
            "No executable entry action",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The quote gives a 2% stop and a close exit, but no executable entry."},
            "No executable entry action",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The quote states no stop or target level."},
            "Missing executable exit or target definition",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The quote is a worked example with fixed prices."},
            "Discretionary commentary, narrative, summary or portfolio example",
        ),
        (
            {"blocker": "rule", "blocked_reason": "No stated threshold or lookback; no period default."},
            "Mechanical rule missing a numeric threshold, period, stop or target",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The quote names no asset and no ticker."},
            "Missing asset or direction",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The rule names a watchlist but omits max_holdings and rebalance schedule."},
            "Missing scan-universe policy fields",
        ),
        (
            {"blocker": "rule", "blocked_reason": "The buy-and-hold example has no exit or stop."},
            "Buy-and-hold exit convention",
        ),
    ]
    for row, expected in cases:
        assert classify_blocked_reason(row) == expected
        assert expected in REASON_GROUPS


def test_report_counts_match_files_and_rank():
    report = build_evidence_gaps(ROOT)
    summary = report["summary"]
    channels = report["channels"]

    assert summary["tracked_channels"] == 41
    assert summary["main_channels"] == 8
    assert summary["too_little_channels"] == 33
    assert summary["main_black_channels"] == 7
    assert len(channels) == 41
    claims_path = ROOT / "data" / "claims" / "index.jsonl"
    live_claims = [
        json.loads(line)
        for line in claims_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert summary["extracted_claims"] == len(live_claims)
    live_testable = sum(1 for row in live_claims if row.get("testability") == "testable")
    assert summary["testable_claims"] == live_testable
    assert summary["rule_cards"] == 447
    assert summary["counted_rules"] == 140
    assert summary["counted_cards"] == 140
    assert summary["blocked_rule_cards"] == 244
    assert summary["blocked_specs"] == 245
    assert summary["specs_total"] == 448
    assert summary["done_specs"] == 201
    assert summary["no_signal_specs"] == 2
    assert summary["blocked_specs_without_card"] == 1
    assert summary["source_tracked_channels"] == 30
    assert summary["source_or_rank_name_labels"] == 43

    # Eight channels have 2 counted rules; four channels have 1 counted rule.
    one_short = summary["one_rule_short_channels"]
    assert len(one_short) == 8
    assert set(one_short) == {
        "Financial Wisdom",
        "Rayner Teo",
        "LiberatedStockTrader",
        "Project Trade",
        "Algorithmic Trading With Jeff Swanson",
        "Critical Trading",
        "Pursuit of Edge",
        "Jonee de Leon",
    }
    two_short = summary["two_rules_short_channels"]
    assert len(two_short) == 4
    assert set(two_short) == {
        "The Algorithmic Advantage",
        "Whitman Trading",
        "Trading to Freedom",
        "Darthh/NasdaqBacktests",
    }
    assert len(summary["three_rules_short_channels"]) == 21

    # Every per-channel count is the sum of its card/spec/claim status.
    for row in channels:
        assert row["distance"] == max(0, TARGET_COUNTED_RULES - row["counted_rules"])
        assert row["claims_with_card"] == row["cards_done"] + row["cards_blocked"] + row["cards_no_signal"]
        assert row["testable_claims"] + row["partly_testable_claims"] + row["not_testable_claims"] <= row["extracted_claims"]
        if row["gate"] == "too_little":
            assert row["cheapest_step"] == "Creator statement missing"
            assert row["distance"] > 0
            assert row["counted_rules"] < TARGET_COUNTED_RULES
        else:
            assert row["counted_rules"] >= TARGET_COUNTED_RULES

    totals = {
        key: sum(int(row[key]) for row in channels)
        for key in (
            "extracted_claims",
            "testable_claims",
            "claims_with_card",
            "counted_rules",
            "cards_blocked",
            "blocked_specs",
        )
    }
    assert totals["extracted_claims"] == summary["extracted_claims"]
    assert totals["testable_claims"] == summary["testable_claims"]
    assert totals["claims_with_card"] == summary["rule_cards"]
    assert totals["counted_rules"] == summary["counted_rules"]
    assert totals["cards_blocked"] == summary["blocked_rule_cards"]
    assert totals["blocked_specs"] == summary["blocked_specs"]


def test_blocked_reason_groups_cover_all_blocked_specs():
    report = build_evidence_gaps(ROOT)
    groups = report["blocked_reasons"]
    assert groups
    assert sum(group["specs"] for group in groups) == 245
    assert sum(group["cards"] for group in groups) == 244
    for group in groups:
        assert group["reason"] in REASON_GROUPS
        assert group["specs"] > 0
        assert group["cards"] <= group["specs"]
        assert group["channels"]
        assert len(group["channels"]) == len(group["channel_counts"])

    biggest = max(groups, key=lambda group: group["specs"])
    assert biggest["reason"] == "Missing engine block or indicator definition"
    assert biggest["specs"] == 52
    assert biggest["cards"] == 52


def test_too_little_rows_show_cheapest_step_owner_decisions_and_enablers():
    report = build_evidence_gaps(ROOT)
    too = [row for row in report["channels"] if row["gate"] == "too_little"]
    assert len(too) == 33
    assert all(row["cheapest_step"] == "Creator statement missing" for row in too)
    assert all(row["step_detail"] for row in too)

    owner = [row["channel"] for row in too if row["owner_decision"]]
    assert len(owner) == 5
    assert set(owner) == {
        "Money or Life 美股频道",
        "美投讲美股",
        "StockTalkwithJay美股",
        "XTrader猫姐美股",
        "牛顿师兄",
    }
    assert [item["channel"] for item in report["owner_decisions"]] == owner

    by_name = {row["channel"]: row for row in too}
    fw = by_name["Financial Wisdom"]
    assert fw["blocked_specs"] == 2
    assert "close_vs_ma_exit" in fw["step_detail"]
    assert "percent_from_entry" in fw["step_detail"]
    assert "5m MRVL not stored" in fw["step_detail"]
    ict = by_name["The Inner Circle Trader"]
    assert ict["blocked_specs"] == 3
    assert "NQ stored: 1d, 15m, 1h, 1m, 5m" in ict["step_detail"]
    assert "NQ 15m not stored" in ict["step_detail"]
    twp = by_name["Trade with Pat"]
    assert twp["blocked_specs"] == 1
    assert "EURAUD stored: 1d" in twp["step_detail"]
    all_by_name = {row["channel"]: row for row in report["channels"]}
    yitai = all_by_name["已泰"]
    assert yitai["gate"] == "main"
    assert yitai["counted_rules"] == 3
    assert yitai["distance"] == 0
    assert yitai["owner_decision"] is False
    assert yitai["blocked_specs"] == 5


def test_ranked_work_list_has_ten_ranked_steps_with_channels_and_files():
    report = build_evidence_gaps(ROOT)
    work = report["work_list"]
    assert len(work) == 10
    assert [item["rank"] for item in work] == list(range(1, 11))
    assert [item["channel_count"] for item in work] == [16, 10, 8, 5, 5, 3, 1, 1, 1, 1]
    names = {row["channel"] for row in report["channels"]}
    for item in work:
        assert item["channels"]
        assert item["channel_count"] == len(item["channels"])
        assert set(item["channels"]) <= names
        assert item["files_data"]
        assert item["detail"]

    assert "one missing field" in work[0]["step"]
    assert work[0]["channel_count"] == 16
    assert "scan:false" in work[2]["step"]
    assert work[3]["owner_decision"] is True
    assert work[3]["channel_count"] == 5
    assert "blocked specs" in work[4]["step"]
    assert work[4]["channel_count"] == 5
    blocked_files = " ".join(work[4]["files_data"])
    for spec_id in (
        "aaa1f0e18e509eea",
        "fb8c15a17904ee0f",
        "580589a7dfcb1b44",
        "73e9d41f62ddd389",
        "775eef2485eeb021",
        "c1b5c8050ffccf71",
    ):
        assert f"specs/{spec_id}.yaml" in blocked_files
    # 已泰 moved to the main list, so its blocked spec is no longer in the Too-little step.
    assert "specs/1685cf36fe43c450.yaml" not in blocked_files


def test_markdown_report_and_page_renderer_are_complete():
    report = build_evidence_gaps(ROOT)
    markdown = build_evidence_gaps_markdown(report)
    stored = (ROOT / "docs" / "evidence-gaps.md").read_text(encoding="utf-8")
    assert stored == markdown
    assert markdown.startswith("# What would change the list")
    assert "## Claim-pool pass (2026-12-31)" in markdown
    assert "| 投机实验室 | 434 |" in markdown
    assert "| Already represented by an existing same-source tested rule | 226 |" in markdown
    assert "| Not a complete executable rule on second read | 210 |" in markdown
    assert "| Stated asset or timeframe price series is not stored | 40 |" in markdown
    assert "| Profit factor | 0.7474 | 0.7790 |" in markdown
    assert "## One-field gap fill pass (2026-12-31)" in markdown
    assert "**Testable claims (all tracked channels): 876 -> 876**" in markdown
    assert "| timeframe | 62 | 52 | 10 | 3 |" in markdown
    assert "| assets | 28 | 7 | 21 | 0 |" in markdown
    assert "| exit_rule, stop_rule, target_rule | 145 | 3 | 0 | 142 |" in markdown
    assert "| **Total** | **627** | **37** | **0** | **590** |" in markdown
    assert "## Counts for every tracked channel" in markdown
    assert "## Blocked rule cards by reason" in markdown
    assert "## Too little evidence: distance to 3 counted rules and cheapest step" in markdown
    assert "## Ranked work list: 10 steps" in markdown
    assert "## What is needed from Just" in markdown
    assert "**8 channels are 1 counted rule from 3**" in markdown
    assert "The Algorithmic Advantage" in markdown and "已泰" in markdown
    assert "Missing engine block or indicator definition | 52 | 52 |" in markdown
    assert "## Missing engine-block pass (2026-12-31)" in markdown
    assert "Quantified Strategies (44 -> 50 counted rules, +6)" in markdown
    assert "**44** specs in **26** groups remain blocked" in markdown
    assert len([line for line in markdown.splitlines() if line.startswith("| ") and "|" in line]) > 60
    for row in report["channels"]:
        assert row["channel"].replace("|", "\\|") in markdown
    for item in report["work_list"]:
        assert item["step"] in markdown

    # The page renderer uses the same report and no charts or scripts.
    from site_builder import render_evidence_gaps_page

    page = render_evidence_gaps_page(report)
    assert "<h1>What would change the list</h1>" in page
    assert "Claim-pool pass (2026-12-31)" in page
    assert "Already represented by an existing same-source tested rule" in page
    assert "One-field gap fill pass (2026-12-31)" in page
    assert "Testable claims (all tracked channels): 876 -&gt; 876" in page
    assert "Every tracked channel" in page
    assert "Blocked rule cards by reason" in page
    assert "Ranked work list" in page
    assert "Missing engine block or indicator definition" in page
    assert "Missing engine-block pass (2026-12-31)" in page
    assert "Quantified Strategies (44 -&gt; 50 counted rules, +6)" in page
    assert "<table" in page
    assert "<script" not in page.lower()
    assert "<svg" not in page.lower() and "<canvas" not in page.lower()
    for item in report["work_list"]:
        assert item["rank"] <= 10
    assert EVIDENCE_GAPS_TITLE == "What would change the list"


def test_claims_daily_workflow_rebuilds_evidence_gaps_before_commit():
    workflow = (ROOT / ".github" / "workflows" / "claims-daily.yml").read_text(
        encoding="utf-8"
    )
    extract_at = workflow.index("name: Extract claims")
    rebuild_at = workflow.index("name: Rebuild evidence-gaps report")
    commit_at = workflow.index("name: Commit data changes")
    assert extract_at < rebuild_at < commit_at
    assert "scripts/scoring/build_evidence_gaps.py" in workflow
    assert "git add data/claims docs/evidence-gaps.md" in workflow


def test_empty_root_does_not_crash(tmp_path: Path):
    report = build_evidence_gaps(tmp_path)
    assert report["summary"]["tracked_channels"] == 0
    assert report["channels"] == []
    assert report["blocked_reasons"] == []
    assert report["work_list"] == []
    markdown = build_evidence_gaps_markdown(report)
    assert "# What would change the list" in markdown
    assert "No tracked channel" not in markdown
    from site_builder import render_evidence_gaps_page

    page = render_evidence_gaps_page(report)
    assert "What would change the list" in page
    assert "No tracked channel ranking data found." in page
