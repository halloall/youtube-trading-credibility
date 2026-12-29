"""Offline tests for the shortlist specs, summary schema and sorting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from backtest.runner import SUMMARY_COLUMNS, update_summary
from backtest.spec import load_spec

ROOT = Path(__file__).resolve().parents[1]
SHORTLIST_IDS = {
    "0ea51420353dde27",
    "a5db66a995619ea6",
    "2aa9e63198d017e3",
    "46fa43b22ad6b20d",
    "609b561528766b13",
    "242f92a1d357b3f2",
    "447493867ff60685",
    "93f4fb89a10d5b58",
    "df5415f05762e4e7",
    "6d2989961b8af214",
    "095734a56b55dcf5",
    "c81acb0abd8f34c9",
    "1476abb0f1665be8",
    "7c516c7303459e38",
    "38c841fa9b3a680e",
}


def test_every_shortlist_claim_has_a_valid_spec():
    paths = sorted((ROOT / "specs").glob("*.yaml"))
    specs = [load_spec(p) for p in paths]
    ids = {s["claim_id"] for s in specs}
    assert SHORTLIST_IDS <= ids
    ready = [s for s in specs if s["status"] == "ready"]
    blocked = [s for s in specs if s["status"] == "blocked"]
    old_ready = {
        "0ea51420353dde27",
        "a5db66a995619ea6",
        "2aa9e63198d017e3",
        "93f4fb89a10d5b58",
        "df5415f05762e4e7",
        "242f92a1d357b3f2",
        "447493867ff60685",
    }
    assert old_ready <= {s["claim_id"] for s in ready}
    shortlist_blocked = [s for s in blocked if s["claim_id"] in SHORTLIST_IDS]
    assert len(shortlist_blocked) == 3
    for s in specs:
        assert s["rule_source"] in ("quoted", "inferred", "mixed")
    for s in ready:
        # A ready rule is our reading (mixed) unless every block is quoted verbatim
        # from the source rule, as in the stated pair-flip calendar spec.
        assert s["rule_source"] in ("mixed", "quoted")
        if s["rule_source"] == "quoted":
            assert "defaults" not in s
        for block in s["entry"] + s["exit"] + [s["stop"], s["target"]]:
            assert isinstance(block["basis"], str) and block["basis"].strip()
            assert "\n" not in block["basis"]
    for s in blocked:
        assert s["blocked_reason"].strip()
        assert "\n" not in s["blocked_reason"]
        assert s["blocker"] in ("rule", "data", "both", "indicator")
        if s["claim_id"] in SHORTLIST_IDS:
            assert s.get("asset") and s.get("timeframe")
        if s["blocker"] == "indicator":
            assert isinstance(s.get("indicator"), str) and s.get("indicator").strip()
        if s["blocker"] in ("data", "both"):
            assert s.get("needed_data")
    macd = next(s for s in ready if s["claim_id"] == "a5db66a995619ea6")
    assert macd["entry"][0]["block"] == "macd_triple_divergence"
    assert macd["costs"]["fee_rate"] == 0.0005
    assert macd["sizing"]["risk_pct"] == 1.0


def test_summary_columns_and_random_percentile_sort(tmp_path: Path):
    specs_dir = tmp_path / "specs"
    out_dir = tmp_path / "data" / "backtest"
    specs_dir.mkdir(parents=True)
    out_dir.mkdir(parents=True)

    def write_spec(cid: str, status: str = "ready", **extra):
        data = {
            "claim_id": cid,
            "channel": "test-channel",
            "asset": "BTC-USD",
            "timeframe": "4h",
            "rule_source": "mixed",
            "status": status,
        }
        data.update(extra)
        (specs_dir / f"{cid}.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")

    def write_result(cid: str, percentile: float, total_return: float):
        result = {
            "meta": {"generated_at": "2026-12-29T00:00:00+00:00"},
            "metrics": {
                "trades": 10,
                "wins": 6,
                "win_rate": 0.6,
                "profit_factor": 1.5,
                "total_return": total_return,
                "max_drawdown": 0.1,
                "expectancy_R": 0.1,
                "avg_hold_bars": 2.0,
                "exposure": 0.1,
                "signals_total": 7,
                "skipped_invalid_stop": 1,
                "skipped_invalid_target": 0,
                "skipped_stop_too_wide": 2,
            },
            "benchmark": {"total_return": 1.0, "max_drawdown": 0.5},
            "random_control": {"runs": 200, "total_return": {"percentile": percentile, "median": 0.0}},
            "walk_forward": {
                "in_sample": {"metrics": {"total_return": 0.2, "trades": 7}},
                "out_of_sample": {"metrics": {"total_return": -0.05, "trades": 3}},
            },
        }
        (out_dir / f"{cid}.json").write_text(json.dumps(result), encoding="utf-8")

    write_spec("aaaaaaaaaaaaaaaa", asset="BTC-USD", timeframe="4h")
    write_spec("bbbbbbbbbbbbbbbb", asset="BTC-USD", timeframe="1d")
    write_spec(
        "cccccccccccccccc",
        status="blocked",
        asset="QQQ",
        timeframe="1m",
        rule_source="quoted",
        blocker="data",
        blocked_reason="missing NQ data",
        needed_data=["CME NQ 1m 2026-01-01..2026-12-28"],
    )
    write_result("aaaaaaaaaaaaaaaa", 0.41, 0.10)
    write_result("bbbbbbbbbbbbbbbb", 0.96, 0.20)

    summary = update_summary(tmp_path)
    assert summary["columns"] == SUMMARY_COLUMNS
    assert summary["done_count"] == 2 and summary["blocked_count"] == 1
    rows = summary["specs"]
    assert [r["claim_id"] for r in rows] == ["bbbbbbbbbbbbbbbb", "aaaaaaaaaaaaaaaa", "cccccccccccccccc"]
    for row in rows:
        for col in SUMMARY_COLUMNS:
            assert col in row
        assert "signal_count" in row and "signals_rejected" in row
    assert rows[0]["signal_count"] == 7
    assert rows[0]["signals_rejected"] == 3
    assert rows[0]["random_control_percentile"] == 0.96
    assert rows[0]["in_sample_return"] == 0.2
    assert rows[0]["out_of_sample_return"] == -0.05
    assert rows[2]["status"] == "blocked"
    assert rows[2]["blocked_reason"] == "missing NQ data"
    assert rows[2]["blocker"] == "data"
    assert rows[2]["needed_data"] == ["CME NQ 1m 2026-01-01..2026-12-28"]
    assert rows[0]["rule_source"] == "mixed"
    assert "rule_source" in SUMMARY_COLUMNS
    md = (out_dir / "summary.md").read_text(encoding="utf-8")
    assert "random-control percentile" in md
    assert "| claim_id | channel | asset | timeframe | rule_source |" in md
    assert "| bbbbbbbbbbbbbbbb |" in md
    assert "needed: CME NQ 1m 2026-01-01..2026-12-28" in md
