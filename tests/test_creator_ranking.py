"""Offline tests for the Part 1 evidence-based creator ranking."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from scoring.creator_ranking import (
    BACKTEST_WEIGHTS,
    CLAIM_WEIGHTS,
    CSV_COLUMNS,
    MIN_MAIN_RULES,
    RANK_WEIGHTS,
    build_creator_ranking,
    label_agreement,
    write_creator_ranking_csv,
)


def _counted_claim(claim_id: str, pf5: float, pf2: float, trades: int = 100) -> dict:
    return {
        "claim_id": claim_id,
        "counted": True,
        "trades": trades,
        "profit_factor": pf5,
        "profit_factor_2bp": pf2,
    }


def _make_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for path in (
        root / "data" / "scorecards",
        root / "data" / "backtest",
        root / "data" / "claims",
        root / "data" / "forward",
        root / "data" / "youtube",
    ):
        path.mkdir(parents=True, exist_ok=True)

    alpha_claims = [
        _counted_claim("a1", 1.5, 1.4),
        _counted_claim("a2", 1.4, 1.3),
        _counted_claim("a3", 1.3, 1.2),
        _counted_claim("a4", 1.6, 1.5),
        _counted_claim("a5", 0.8, 0.9),
        _counted_claim("a6", 0.9, 1.0),
    ]
    index = {
        "channels": [
            {
                "name": "Alpha Channel",
                "channel_id": "UCalpha",
                "band": "black",
                "band_2bp": "black",
                "tested_claims": 6,
                "total_trades": 600,
                "claims": alpha_claims,
            },
            {
                "name": "Beta Channel",
                "channel_id": "UCbeta",
                "band": "gray",
                "band_2bp": "gray",
                "tested_claims": 1,
                "total_trades": 150,
                "claims": [_counted_claim("b1", 1.2, 1.3, trades=150)],
            },
            {
                "name": "Gamma Channel",
                "channel_id": "UCgamma",
                "band": "gray",
                "band_2bp": "gray",
                "tested_claims": 0,
                "total_trades": 0,
                "claims": [],
            },
        ]
    }
    (root / "data" / "scorecards" / "index.json").write_text(
        json.dumps(index), encoding="utf-8"
    )

    claims = []
    for i in range(1, 9):
        claims.append(
            {
                "claim_id": f"a_t{i}",
                "channel": "Alpha Channel",
                "channel_id": "UCalpha",
                "testability": "testable",
            }
        )
    for i in range(1, 5):
        claims.append(
            {
                "claim_id": f"a_n{i}",
                "channel": "Alpha Channel",
                "channel_id": "UCalpha",
                "testability": "not_testable",
            }
        )
    claims.extend(
        [
            {
                "claim_id": "b_t1",
                "channel": "Beta Channel",
                "channel_id": "UCbeta",
                "testability": "testable",
            },
            {
                "claim_id": "b_t2",
                "channel": "Beta Channel",
                "channel_id": "UCbeta",
                "testability": "testable",
            },
            {
                "claim_id": "d_t1",
                "channel": "Delta Extra",
                "channel_id": "UCdelta",
                "testability": "testable",
            },
            {
                "claim_id": "d_t2",
                "channel": "Delta Extra",
                "channel_id": "UCdelta",
                "testability": "partial",
            },
        ]
    )
    (root / "data" / "claims" / "index.jsonl").write_text(
        "\n".join(json.dumps(row) for row in claims) + "\n", encoding="utf-8"
    )

    summary_rows = [
        {"claim_id": "a_t1", "channel": "Alpha Channel", "status": "done"},
        {"claim_id": "a_t2", "channel": "Alpha Channel", "status": "done"},
        {"claim_id": "a_t3", "channel": "Alpha Channel", "status": "done"},
        {"claim_id": "a_t4", "channel": "Alpha Channel", "status": "no_signal"},
        {
            "claim_id": "a_t5",
            "channel": "Alpha Channel",
            "status": "blocked",
            "blocker": "data",
        },
        {
            "claim_id": "a_t6",
            "channel": "Alpha Channel",
            "status": "blocked",
            "blocker": "rule",
        },
        {
            "claim_id": "b_t1",
            "channel": "Beta Channel",
            "status": "blocked",
            "blocker": "indicator",
        },
    ]
    (root / "data" / "backtest" / "summary.json").write_text(
        json.dumps({"specs": summary_rows}), encoding="utf-8"
    )

    forward = {
        "channels": [
            {
                "name": "Alpha Channel",
                "channel_id": "UCalpha",
                "calls": 40,
                "horizons": {
                    "1w": {"n": 40, "hit_rate": 0.7},
                    "1m": {"n": 40, "hit_rate": 0.6},
                    "1q": {"n": 40, "hit_rate": 0.5},
                    "1y": {"n": 10, "hit_rate": 0.4},
                },
            },
            {
                "name": "Beta Channel",
                "channel_id": "UCbeta",
                "calls": 5,
                "horizons": {
                    "1w": {"n": 5, "hit_rate": 0.8},
                    "1m": {"n": 0, "hit_rate": None},
                    "1q": {"n": 0, "hit_rate": None},
                    "1y": {"n": 0, "hit_rate": None},
                },
            },
            {
                "name": "Delta Extra",
                "channel_id": "UCdelta",
                "calls": 35,
                "horizons": {
                    "1w": {"n": 35, "hit_rate": 0.6},
                    "1m": {"n": 0, "hit_rate": None},
                    "1q": {"n": 0, "hit_rate": None},
                    "1y": {"n": 0, "hit_rate": None},
                },
            },
        ]
    }
    (root / "data" / "forward" / "summary.json").write_text(
        json.dumps(forward), encoding="utf-8"
    )
    return root


def test_weights_are_fixed_skill_first_and_sum_to_one():
    assert abs(sum(RANK_WEIGHTS.values()) - 1.0) < 1e-12
    assert abs(sum(BACKTEST_WEIGHTS.values()) - 1.0) < 1e-12
    assert abs(sum(CLAIM_WEIGHTS.values()) - 1.0) < 1e-12
    assert RANK_WEIGHTS == {
        "backtest_quality": 0.60,
        "forward_record": 0.20,
        "claim_volume": 0.10,
        "data_coverage": 0.10,
    }
    assert BACKTEST_WEIGHTS == {
        "share_pf_above_1_both": 0.50,
        "median_pf_5bp": 0.30,
        "median_pf_2bp": 0.20,
    }
    assert RANK_WEIGHTS["claim_volume"] <= 0.10
    assert max(BACKTEST_WEIGHTS, key=BACKTEST_WEIGHTS.get) == "share_pf_above_1_both"


def test_creator_ranking_components_gate_shrinkage_and_order(tmp_path: Path):
    root = _make_root(tmp_path)
    rows = build_creator_ranking(root)
    by_name = {row["channel"]: row for row in rows}
    assert [row["channel"] for row in rows] == [
        "Alpha Channel",
        "Delta Extra",
        "Beta Channel",
        "Gamma Channel",
    ]
    assert [row["evidence_only_rank"] for row in rows] == [1, 2, 3, 4]
    assert [row["rank"] for row in rows] == [1, None, None, None]

    alpha = by_name["Alpha Channel"]
    assert alpha["evidence_gate"] == "main"
    assert alpha["rank"] == 1
    assert alpha["counted_rules"] == 6
    assert alpha["counted_trades"] == 600
    assert alpha["median_pf_5bp"] == 1.35
    assert alpha["median_pf_2bp"] == 1.25
    assert alpha["rules_pf_gt1_both"] == 4
    assert abs(alpha["share_pf_gt1_both"] - 4 / 6) < 1e-9
    assert abs(alpha["share_pf_gt1_5bp"] - 4 / 6) < 1e-9
    assert abs(alpha["share_pf_gt1_2bp"] - 4 / 6) < 1e-9
    assert alpha["backtest_shrink"] == 1.0
    assert alpha["forward_calls_total"] == 40
    assert alpha["forward_1w_n"] == 40
    assert alpha["forward_1y_n"] == 10
    assert abs(alpha["forward_hit_rate_avg"] - 0.55) < 1e-9
    assert alpha["forward_shrink"] == 1.0
    assert alpha["claims_extracted"] == 12
    assert alpha["claims_testable"] == 8
    assert alpha["claims_with_stored_data"] == 4
    assert alpha["claims_data_blocked"] == 1
    assert alpha["claims_rule_blocked"] == 1
    assert alpha["claims_no_spec"] == 2
    assert abs(alpha["share_tested"] - 6 / 8) < 1e-9
    assert abs(alpha["data_coverage_share"] - 4 / 8) < 1e-9
    assert alpha["claim_volume_allowed"] is True
    assert alpha["claim_volume_score"] > 0
    assert alpha["sample_flag"] == "ok"

    beta = by_name["Beta Channel"]
    assert beta["evidence_gate"] == "too_little"
    assert beta["rank"] is None
    assert abs(beta["backtest_shrink"] - 0.04) < 1e-9
    assert abs(beta["forward_shrink"] - 5 / 30) < 1e-9
    assert beta["claim_volume_allowed"] is False
    assert beta["claim_volume_score"] == 0.0
    assert beta["claim_volume_score_raw"] > 0
    assert beta["sample_flag"] == "few rules (1<5); few calls (5<30)"
    assert beta["claims_with_stored_data"] == 0

    delta = by_name["Delta Extra"]
    assert delta["current_band"] == "gray"
    assert delta["evidence_gate"] == "too_little"
    assert delta["rank"] is None
    assert delta["counted_rules"] == 0
    assert delta["forward_calls_total"] == 35
    assert abs(delta["forward_record_score"] - 20.0) < 1e-9
    assert delta["claim_volume_allowed"] is False
    assert delta["claim_volume_score"] == 0.0
    assert delta["sample_flag"] == "few rules (0<5)"

    gamma = by_name["Gamma Channel"]
    assert gamma["evidence_score"] == 0.0
    assert gamma["claims_extracted"] == 0
    assert gamma["sample_flag"] == "few rules (0<5); few calls (0<30)"

    # Recompute one score from the reported components and fixed weights.
    expected = (
        0.60 * alpha["backtest_quality_score"]
        + 0.20 * alpha["forward_record_score"]
        + 0.10 * alpha["claim_volume_score"]
        + 0.10 * alpha["data_coverage_score"]
    )
    assert abs(alpha["evidence_score"] - round(expected, 2)) < 1e-9


def test_three_rule_gate_shrink_and_mostly_failing_claim_gate(tmp_path: Path):
    root = _make_root(tmp_path)
    index_path = root / "data" / "scorecards" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index["channels"].extend(
        [
            {
                "name": "Three Pass Channel",
                "channel_id": "UCthree",
                "band": "gray",
                "band_2bp": "gray",
                "tested_claims": 3,
                "total_trades": 300,
                "claims": [
                    _counted_claim("c1", 1.2, 1.3),
                    _counted_claim("c2", 1.3, 1.4),
                    _counted_claim("c3", 1.4, 1.5),
                ],
            },
            {
                "name": "Mostly Fail Channel",
                "channel_id": "UCfail",
                "band": "black",
                "band_2bp": "black",
                "tested_claims": 4,
                "total_trades": 400,
                "claims": [
                    _counted_claim("f1", 1.2, 1.3),
                    _counted_claim("f2", 0.8, 0.9),
                    _counted_claim("f3", 0.7, 1.1),
                    _counted_claim("f4", 0.9, 0.8),
                ],
            },
        ]
    )
    index_path.write_text(json.dumps(index), encoding="utf-8")
    claims_path = root / "data" / "claims" / "index.jsonl"
    with claims_path.open("a", encoding="utf-8") as fh:
        for i in range(1, 101):
            fh.write(
                json.dumps(
                    {
                        "claim_id": f"fail_t{i}",
                        "channel": "Mostly Fail Channel",
                        "channel_id": "UCfail",
                        "testability": "testable",
                    }
                )
                + "\n"
            )

    rows = build_creator_ranking(root)
    by_name = {row["channel"]: row for row in rows}
    three = by_name["Three Pass Channel"]
    assert three["evidence_gate"] == "main"
    assert three["rank"] is not None
    assert abs(three["backtest_shrink"] - 0.36) < 1e-9
    assert three["claim_volume_allowed"] is True
    assert abs(three["share_pf_gt1_5bp"] - 1.0) < 1e-9
    assert abs(three["share_pf_gt1_both"] - 1.0) < 1e-9

    failing = by_name["Mostly Fail Channel"]
    assert failing["evidence_gate"] == "main"
    assert failing["rank"] is not None
    assert abs(failing["backtest_shrink"] - 0.64) < 1e-9
    assert abs(failing["share_pf_gt1_5bp"] - 0.25) < 1e-9
    assert failing["claim_volume_allowed"] is False
    assert failing["claim_volume_score"] == 0.0
    assert failing["claim_volume_score_raw"] > 0
    assert MIN_MAIN_RULES == 3


def test_creator_ranking_csv_and_label_agreement(tmp_path: Path):
    root = _make_root(tmp_path)
    rows = build_creator_ranking(root)
    output = write_creator_ranking_csv(rows, tmp_path / "creator_rank.csv")
    with output.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == CSV_COLUMNS
        csv_rows = list(reader)
    assert len(csv_rows) == 4
    assert [row["evidence_only_rank"] for row in csv_rows] == ["1", "2", "3", "4"]
    assert [row["rank"] for row in csv_rows] == ["1", "", "", ""]
    assert [row["evidence_gate"] for row in csv_rows] == [
        "main",
        "too_little",
        "too_little",
        "too_little",
    ]
    assert csv_rows[0]["channel"] == "Alpha Channel"
    assert csv_rows[0]["current_band"] == "black"
    assert csv_rows[1]["channel"] == "Delta Extra"
    assert csv_rows[2]["channel"] == "Beta Channel"
    assert csv_rows[0]["sample_flag"] == "ok"
    assert csv_rows[0]["claim_volume_score"] != ""
    assert csv_rows[3]["median_pf_5bp"] == ""

    agreement = label_agreement(rows)
    assert agreement["label_counts"] == {"red": 0, "gray": 3, "black": 1}
    assert agreement["main_count"] == 1
    assert agreement["too_little_count"] == 3
    assert agreement["main_label_counts"] == {"red": 0, "gray": 0, "black": 1}
    assert agreement["too_little_label_counts"] == {"red": 0, "gray": 3, "black": 0}
    assert agreement["top10_label_counts"] == {"red": 0, "gray": 3, "black": 1}
    assert agreement["counted_rule_channels"] == 2
    assert agreement["counted_rule_channels_in_main"] == 1
    assert agreement["too_little_rule_channels"] == 1
    assert agreement["gray_black_pairs"] == 3
    assert agreement["gray_above_black_pairs"] == 0


def test_committed_csv_matches_current_stored_data():
    repo = Path(__file__).resolve().parents[1]
    csv_path = repo / "data" / "scorecards" / "creator_rank.csv"
    assert csv_path.is_file()
    rows = build_creator_ranking(repo)
    assert len(rows) == 41
    assert [row["evidence_only_rank"] for row in rows] == list(range(1, 42))
    main_rows = [row for row in rows if row["evidence_gate"] == "main"]
    too_rows = [row for row in rows if row["evidence_gate"] == "too_little"]
    assert len(main_rows) == 8
    assert len(too_rows) == 33
    assert [row["rank"] for row in main_rows] == list(range(1, 9))
    assert all(row["rank"] is None for row in too_rows)
    assert all(row["counted_rules"] >= MIN_MAIN_RULES for row in main_rows)
    assert all(row["counted_rules"] < MIN_MAIN_RULES for row in too_rows)
    with csv_path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == CSV_COLUMNS
        csv_rows = list(reader)
    assert len(csv_rows) == len(rows)
    assert [row["channel"] for row in csv_rows] == [row["channel"] for row in rows]
    assert all(row["evidence_score"] != "" for row in csv_rows)
    assert all(row["sample_flag"] for row in csv_rows)
    assert all("evidence_only_rank" in row and "evidence_gate" in row for row in csv_rows)
    agreement = label_agreement(rows)
    assert agreement["label_counts"] == {"red": 0, "gray": 34, "black": 7}
    assert agreement["main_count"] == 8
    assert agreement["too_little_count"] == 33
    assert agreement["main_label_counts"] == {"red": 0, "gray": 1, "black": 7}
    assert agreement["too_little_label_counts"] == {"red": 0, "gray": 33, "black": 0}
    assert agreement["top10_label_counts"] == {"red": 0, "gray": 8, "black": 2}
    assert agreement["counted_rule_channels"] == 20
    assert agreement["counted_rule_channels_in_main"] == 8
    assert agreement["too_little_rule_channels"] == 12
    assert agreement["gray_black_pairs"] == 238
    assert agreement["gray_above_black_pairs"] == 52
    assert agreement["label_verdict_spearman"] < 0
