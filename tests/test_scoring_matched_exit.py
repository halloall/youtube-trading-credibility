"""TDD tests for scoring on the matched-exit random-entry percentile."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from scoring.scorecard import (
    build_scorecards,
    claim_components,
    claim_score,
    classify_band,
    render_markdown,
)


def _spec(
    claim_id: str = "aaaaaaaaaaaaaaaa",
    channel: str = "Golden Channel",
    channel_id: str = "UCgolden",
) -> dict:
    return {
        "claim_id": claim_id,
        "channel": channel,
        "channel_id": channel_id,
        "title": f"claim {claim_id}",
        "source_url": f"https://example.com/{claim_id}",
        "status": "ready",
        "rule_source": "mixed",
        "asset": "BTC-USD",
        "venue": "binance_btc",
        "timeframe": "1d",
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "body_multiple", "multiple": 2.0, "basis": "test"}],
        "exit": [],
        "stop": {"block": "signal_bar_extreme", "basis": "test"},
        "target": {"block": "none", "basis": "test"},
    }


def _row(
    claim_id: str = "aaaaaaaaaaaaaaaa",
    *,
    channel: str = "Golden Channel",
    legacy: float = 0.2,
    matched: float = 1.0,
    low_legacy: float = 0.2,
    low_matched: float = 1.0,
) -> dict:
    base = {
        "claim_id": claim_id,
        "channel": channel,
        "asset": "BTC-USD",
        "timeframe": "1d",
        "rule_source": "mixed",
        "status": "done",
        "trades": 100,
        "wins": 50,
        "win_rate": 0.5,
        "profit_factor": 1.0,
        "total_return": 0.0,
        "max_drawdown": 0.25,
        "random_control_percentile": legacy,
        "matched_exit_random_control_percentile": matched,
        "in_sample_return": 0.0,
        "out_of_sample_return": 0.0,
        "title": f"claim {claim_id}",
        "spec_path": f"specs/{claim_id}.yaml",
        "blocked_reason": None,
        "low_cost_trades": 100,
        "low_cost_profit_factor": 1.0,
        "low_cost_total_return": 0.0,
        "low_cost_max_drawdown": 0.25,
        "low_cost_random_control_percentile": low_legacy,
        "low_cost_matched_exit_random_control_percentile": low_matched,
        "low_cost_in_sample_return": 0.0,
        "low_cost_out_of_sample_return": 0.0,
    }
    return base


def _make_root(tmp_path: Path, specs: list[dict], rows: list[dict]) -> Path:
    specs_dir = tmp_path / "specs"
    out_dir = tmp_path / "data" / "backtest"
    claims_dir = tmp_path / "data" / "claims"
    specs_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)
    claims_dir.mkdir(parents=True)
    for spec in specs:
        (specs_dir / f"{spec['claim_id']}.yaml").write_text(
            yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8"
        )
    summary = {
        "generated_at": "2027-01-01T00:00:00+00:00",
        "columns": [],
        "count": len(rows),
        "done_count": sum(1 for r in rows if r["status"] == "done"),
        "blocked_count": 0,
        "not_run_count": 0,
        "specs": rows,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    return tmp_path


def test_score_uses_matched_exit_percentile_at_both_costs(tmp_path: Path):
    row = _row(legacy=0.2, matched=1.0, low_legacy=0.2, low_matched=1.0)
    # Base score with all four non-percentile components at 50 is 37.5.
    # Matched p=1.0 gives 37.5 + 25 = 62.5; legacy p=0.2 would give 42.5.
    score, _, comps = claim_score(row, 1)
    assert score == pytest.approx(62.5)
    assert comps["random_control_percentile"] == pytest.approx(100.0)

    swapped = dict(row)
    swapped["matched_exit_random_control_percentile"] = 0.2
    legacy_score, _, _ = claim_score(swapped, 1)
    assert legacy_score == pytest.approx(42.5)

    root = _make_root(tmp_path, [_spec()], [row])
    index = build_scorecards(root, dry_run=True)
    claim = index["channels"][0]["claims"][0]
    assert claim["score"] == pytest.approx(62.5)
    assert claim["score_2bp"] == pytest.approx(62.5)


def test_legacy_percentile_stays_in_scorecard_output_and_markdown(tmp_path: Path):
    root = _make_root(tmp_path, [_spec()], [_row(legacy=0.2, matched=1.0, low_legacy=0.2, low_matched=1.0)])
    index = build_scorecards(root, dry_run=True)
    claim = index["channels"][0]["claims"][0]
    assert claim["random_control_percentile"] == pytest.approx(0.2)
    assert claim["random_control_percentile_2bp"] == pytest.approx(0.2)
    assert claim["matched_exit_random_control_percentile"] == pytest.approx(1.0)
    assert claim["matched_exit_random_control_percentile_2bp"] == pytest.approx(1.0)
    assert index["percentile_input"] == "matched_exit_random_control_percentile"
    assert index["legacy_percentile_input"] == "random_control_percentile"
    assert index["percentile_label"] == "percentile vs random entries with the same exits"
    md = render_markdown(index)
    assert "percentile vs random entries with the same exits" in md
    assert "legacy" in md.lower()


def test_one_spec_score_band_moves_with_matched_exit_percentile(tmp_path: Path):
    row = _row(legacy=0.0, matched=1.0, low_legacy=0.0, low_matched=1.0)
    legacy_row = dict(row)
    legacy_row["matched_exit_random_control_percentile"] = 0.0
    legacy_score, _, _ = claim_score(legacy_row, 1)
    assert legacy_score == pytest.approx(37.5)
    assert classify_band(legacy_score, 1, 100, 0, 1) == "black"

    root = _make_root(tmp_path, [_spec()], [row])
    index = build_scorecards(root, min_claims=1, dry_run=True)
    channel = index["channels"][0]
    assert channel["score"] == pytest.approx(62.5)
    assert channel["band"] == "gray"
