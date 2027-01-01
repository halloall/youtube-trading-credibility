"""Offline tests for the Phase 5 scoring rules and scorecard builder."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from scoring.scorecard import (
    adjusted_percentile,
    build_scorecards,
    classify_band,
    claim_components,
    claim_score,
    render_markdown,
)
from scripts.scoring.build_scorecards import main as build_main


def _spec(
    claim_id: str,
    channel: str = "Golden Channel",
    source_url: str = "https://www.youtube.com/watch?v=golden",
    asset: str = "BTC-USD",
    timeframe: str = "1d",
    rule_value: float = 2.0,
    channel_id: str = "UCgolden",
) -> dict:
    return {
        "claim_id": claim_id,
        "channel": channel,
        "channel_id": channel_id,
        "title": f"claim {claim_id}",
        "source_url": source_url,
        "status": "ready",
        "rule_source": "mixed",
        "asset": asset,
        "venue": "binance_btc",
        "timeframe": timeframe,
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "body_multiple", "multiple": rule_value, "basis": "test basis"}],
        "exit": [],
        "stop": {"block": "signal_bar_extreme", "basis": "test basis"},
        "target": {"block": "none", "basis": "test basis"},
        "sizing": {"mode": "fixed_risk", "risk_pct": 1.0, "initial_equity": 10000.0, "leverage_mode": "spot_1x", "max_leverage": 1.0},
        "costs": {"fee_rate": 0.0005, "slippage_ticks": 1, "tick_size": 0.01},
        "notes": [],
    }


def _row(
    claim_id: str,
    channel: str = "Golden Channel",
    trades: int = 100,
    profit_factor: float | None = 1.0,
    total_return: float = 0.0,
    max_drawdown: float = 0.25,
    percentile: float | None = 0.5,
    matched_percentile: float | None = None,
    oos_return: float = 0.0,
    status: str = "done",
) -> dict:
    if matched_percentile is None:
        matched_percentile = percentile
    return {
        "claim_id": claim_id,
        "channel": channel,
        "asset": "BTC-USD",
        "timeframe": "1d",
        "rule_source": "mixed",
        "status": status,
        "trades": trades if status == "done" else None,
        "wins": (trades // 2) if status == "done" else None,
        "win_rate": 0.5 if status == "done" else None,
        "profit_factor": profit_factor if status == "done" else None,
        "total_return": total_return if status == "done" else None,
        "max_drawdown": max_drawdown if status == "done" else None,
        "random_control_percentile": percentile if status == "done" else None,
        "matched_exit_random_control_percentile": matched_percentile if status == "done" else None,
        "in_sample_return": 0.0 if status == "done" else None,
        "out_of_sample_return": oos_return if status == "done" else None,
        "title": f"claim {claim_id}",
        "spec_path": f"specs/{claim_id}.yaml",
        "blocked_reason": "blocked for test" if status == "blocked" else None,
    }


def _make_root(tmp_path: Path, specs: list[dict], rows: list[dict], channel_ids: dict[str, str] | None = None) -> Path:
    specs_dir = tmp_path / "specs"
    out_dir = tmp_path / "data" / "backtest"
    claims_dir = tmp_path / "data" / "claims"
    specs_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)
    claims_dir.mkdir(parents=True)
    for spec in specs:
        (specs_dir / f"{spec['claim_id']}.yaml").write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")
    summary = {
        "generated_at": "2026-12-29T00:00:00+00:00",
        "columns": [],
        "count": len(rows),
        "done_count": sum(1 for r in rows if r["status"] == "done"),
        "blocked_count": sum(1 for r in rows if r["status"] == "blocked"),
        "not_run_count": 0,
        "specs": rows,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    if channel_ids:
        with (claims_dir / "index.jsonl").open("w", encoding="utf-8") as fh:
            for cid, ch_id in channel_ids.items():
                fh.write(json.dumps({"claim_id": cid, "channel_id": ch_id}) + "\n")
    return tmp_path


# ---------------------------------------------------------------------------
# Band thresholds and gray defaults
# ---------------------------------------------------------------------------

def test_band_thresholds_and_one_winner_rule():
    assert classify_band(65.0, 3, 100, 2, 3) == "red"
    assert classify_band(64.99, 3, 100, 2, 3) == "gray"
    assert classify_band(65.0, 3, 100, 1, 3) == "gray"  # one winning claim never makes red
    assert classify_band(39.99, 3, 100, 2, 3) == "black"
    assert classify_band(40.0, 3, 100, 2, 3) == "gray"
    assert classify_band(None, 0, 0, 0, 3) == "gray"
    assert classify_band(100.0, 3, 100, 2, 2) == "red"  # --min-claims override


def test_gray_default_on_small_sample_claims_or_trades():
    assert classify_band(100.0, 2, 1000, 2, 3) == "gray"  # fewer than 3 claims
    assert classify_band(100.0, 3, 99, 3, 3) == "gray"  # fewer than 100 trades
    assert classify_band(100.0, 3, 100, 3, 3) == "red"


def test_full_build_gray_override_and_dry_run(tmp_path: Path):
    specs = [
        _spec("a111111111111111", source_url="https://example.com/a", rule_value=1.1, channel_id="UCg"),
        _spec("a222222222222222", source_url="https://example.com/b", rule_value=1.2, channel_id="UCg"),
    ]
    rows = [
        _row("a111111111111111", trades=60, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
        _row("a222222222222222", trades=60, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
    ]
    root = _make_root(tmp_path, specs, rows, {"a111111111111111": "UCg", "a222222222222222": "UCg"})
    default = build_scorecards(root, dry_run=True)
    ch = default["channels"][0]
    assert ch["tested_claims"] == 2 and ch["total_trades"] == 120 and ch["score"] == 100.0
    assert ch["band"] == "gray"
    assert not (root / "data" / "scorecards").exists()

    overridden = build_scorecards(root, min_claims=2, dry_run=True)
    assert overridden["channels"][0]["band"] == "red"


# ---------------------------------------------------------------------------
# Duplicate penalty and multiple-testing correction
# ---------------------------------------------------------------------------

def test_duplicate_rule_penalty(tmp_path: Path):
    specs = [
        _spec("d111111111111111", source_url="https://example.com/dup", rule_value=1.5),
        _spec("d222222222222222", source_url="https://example.com/dup", rule_value=1.5),
    ]
    rows = [
        _row("d111111111111111", trades=100, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
        _row("d222222222222222", trades=100, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
    ]
    root = _make_root(tmp_path, specs, rows)
    index = build_scorecards(root, min_claims=1, dry_run=True)
    ch = index["channels"][0]
    assert ch["tested_claims"] == 1
    assert ch["total_trades"] == 100
    assert ch["duplicate_penalty"] == 5.0
    assert ch["score"] == 95.0
    by_id = {c["claim_id"]: c for c in ch["claims"]}
    assert by_id["d111111111111111"]["counted"] is True
    assert by_id["d222222222222222"]["counted"] is False
    assert by_id["d222222222222222"]["duplicate_of"] == "d111111111111111"
    assert by_id["d222222222222222"]["excluded_reason"] == "duplicate"


def test_multiple_testing_correction_applied():
    assert adjusted_percentile(0.96, 1) == pytest.approx(0.96)
    assert adjusted_percentile(0.96, 7) == pytest.approx(0.72)
    assert adjusted_percentile(0.5, 3) == pytest.approx(0.0)
    assert adjusted_percentile(None, 3) is None

    row = _row("m111111111111111", trades=100, profit_factor=1.0, total_return=0.0, max_drawdown=0.25, percentile=0.96, oos_return=0.0)
    comps_one = claim_components(row, 1)
    comps_seven = claim_components(row, 7)
    assert comps_one["random_control_percentile"] == pytest.approx(96.0)
    assert comps_seven["random_control_percentile"] == pytest.approx(72.0)
    score_one, adj_one, _ = claim_score(row, 1)
    score_seven, adj_seven, _ = claim_score(row, 7)
    assert adj_seven == pytest.approx(0.72)
    assert score_seven < score_one


# ---------------------------------------------------------------------------
# Golden small input with known output
# ---------------------------------------------------------------------------

def test_no_signal_spec_is_excluded_from_scorecard(tmp_path: Path):
    specs = [
        _spec("a111111111111111", source_url="https://example.com/a", rule_value=1.1, channel_id="UCg"),
        _spec("a222222222222222", source_url="https://example.com/b", rule_value=1.2, channel_id="UCg"),
    ]
    no_signal_spec = _spec("a333333333333333", source_url="https://example.com/c", rule_value=1.3, channel_id="UCg")
    no_signal_spec["status"] = "no_signal"
    no_signal_spec["signal_count"] = 0
    specs.append(no_signal_spec)
    rows = [
        _row("a111111111111111", trades=100, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
        _row("a222222222222222", trades=100, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
        _row("a333333333333333", status="no_signal"),
    ]
    root = _make_root(tmp_path, specs, rows, {"a111111111111111": "UCg", "a222222222222222": "UCg", "a333333333333333": "UCg"})
    index = build_scorecards(root, min_claims=2, dry_run=True)
    ch = index["channels"][0]
    assert ch["tested_claims"] == 2
    assert ch["total_trades"] == 200
    assert ch["score"] == 100.0
    assert ch["band"] == "red"
    assert index["multiple_testing_attempts"] == 2
    assert "a333333333333333" not in {c["claim_id"] for c in ch["claims"]}
    assert ch["no_signal_claims"] == ["a333333333333333"]


def test_golden_small_input_known_output(tmp_path: Path):
    specs = [
        _spec("aaaaaaaaaaaaaaaa", source_url="https://example.com/a", rule_value=1.1, channel_id="UCgolden"),
        _spec("bbbbbbbbbbbbbbbb", source_url="https://example.com/b", rule_value=1.2, channel_id="UCgolden"),
        _spec("cccccccccccccccc", source_url="https://example.com/c", rule_value=1.3, channel_id="UCgolden"),
    ]
    rows = [
        # N = 3. A: adjusted 1.0 -> all components 100 -> score 100.
        _row("aaaaaaaaaaaaaaaa", trades=100, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
        # B: percentile .5 -> adjusted 0; PF 1 ->50, return 0 ->50, DD .25 ->50, OOS 0 ->50 -> 37.5.
        _row("bbbbbbbbbbbbbbbb", trades=100, profit_factor=1.0, total_return=0.0, max_drawdown=0.25, percentile=0.5, oos_return=0.0),
        # C: percentile .9 -> adjusted .7; PF 1.5 ->75, return -.25 ->25, DD .4 ->20, OOS -.25 ->25 -> 48.
        _row("cccccccccccccccc", trades=100, profit_factor=1.5, total_return=-0.25, max_drawdown=0.4, percentile=0.9, oos_return=-0.25),
    ]
    # Blocked-only extra channel should still appear as gray with 0 tests.
    specs.append(_spec("ffffffffffffffff", channel="Empty Channel", source_url="https://example.com/f", channel_id="UCempty"))
    rows.append(_row("ffffffffffffffff", channel="Empty Channel", status="blocked"))
    root = _make_root(tmp_path, specs, rows, {"aaaaaaaaaaaaaaaa": "UCgolden", "ffffffffffffffff": "UCempty"})
    index = build_scorecards(root, dry_run=True)
    assert index["multiple_testing_attempts"] == 3
    golden = next(c for c in index["channels"] if c["name"] == "Golden Channel")
    assert golden["channel_id"] == "UCgolden"
    assert golden["tested_claims"] == 3
    assert golden["total_trades"] == 300
    assert golden["winning_claims"] == 1
    assert golden["score"] == 61.83
    assert golden["band"] == "gray"
    assert golden["duplicate_penalty"] == 0.0
    by_id = {c["claim_id"]: c for c in golden["claims"]}
    assert by_id["aaaaaaaaaaaaaaaa"]["score"] == 100.0
    assert by_id["bbbbbbbbbbbbbbbb"]["score"] == 37.5
    assert by_id["cccccccccccccccc"]["score"] == 48.0
    assert by_id["cccccccccccccccc"]["adjusted_percentile"] == pytest.approx(0.7)
    assert "between the 40 black threshold and the 65 red threshold" in golden["reason"]

    empty = next(c for c in index["channels"] if c["name"] == "Empty Channel")
    assert empty["tested_claims"] == 0 and empty["total_trades"] == 0
    assert empty["score"] is None
    assert empty["band"] == "gray"
    assert "too small a sample" in empty["reason"]
    assert empty["blocked_claims"] == ["ffffffffffffffff"]

    md = render_markdown(index)
    assert "| Channel | Channel ID | Tested claims | Total trades | Score | Band | Reason |" in md
    assert "| Golden Channel | UCgolden | 3 | 300 | 61.83 | gray |" in md
    assert "| Empty Channel | UCempty | 0 | 0 | — | gray |" in md


def test_written_only_channel_without_specs_is_gray(tmp_path: Path):
    specs = [
        _spec("a111111111111111", source_url="https://example.com/a", rule_value=1.1, channel_id="UCg"),
    ]
    rows = [
        _row("a111111111111111", trades=100, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
    ]
    root = _make_root(tmp_path, specs, rows, {"a111111111111111": "UCg"})
    youtube_dir = root / "data" / "youtube"
    youtube_dir.mkdir(parents=True)
    (youtube_dir / "sources.yaml").write_text(
        "channels:\n"
        "  - name: Quantified Strategies\n"
        "    channel_id: web-quantifiedstrategies\n"
        "    slug: quantified-strategies\n"
        "    lang: en\n"
        "    tracked: true\n"
        "    written_only: true\n",
        encoding="utf-8",
    )
    index = build_scorecards(root, dry_run=True)
    ch = next(c for c in index["channels"] if c["name"] == "Quantified Strategies")
    assert ch["channel_id"] == "web-quantifiedstrategies"
    assert ch["tested_claims"] == 0
    assert ch["total_trades"] == 0
    assert ch["score"] is None
    assert ch["band"] == "gray"
    assert "too small a sample" in ch["reason"]


def test_cli_dry_run_and_min_claims(tmp_path: Path, capsys):
    specs = [
        _spec("e111111111111111", source_url="https://example.com/e1", rule_value=1.1, channel_id="UCe"),
        _spec("e222222222222222", source_url="https://example.com/e2", rule_value=1.2, channel_id="UCe"),
    ]
    rows = [
        _row("e111111111111111", trades=60, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
        _row("e222222222222222", trades=60, profit_factor=2.0, total_return=0.5, max_drawdown=0.0, percentile=1.0, oos_return=0.5),
    ]
    root = _make_root(tmp_path, specs, rows)
    assert build_main(["--root", str(root), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "Channel scorecards" in out and "| Golden Channel |" in out
    assert not (root / "data" / "scorecards").exists()

    assert build_main(["--root", str(root), "--dry-run", "--min-claims", "2"]) == 0
    assert "| red |" in capsys.readouterr().out

    assert build_main(["--root", str(root)]) == 0
    assert (root / "data" / "scorecards" / "index.json").exists()
    written = json.loads((root / "data" / "scorecards" / "index.json").read_text(encoding="utf-8"))
    assert written["channels"][0]["band"] == "gray"
    assert (root / "data" / "scorecards" / "index.md").exists()
