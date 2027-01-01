"""Offline tests for the what-survives generator script."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_what_survives.py"

EXPECTED_COLUMNS = [
    "claim_id",
    "channel",
    "rule_name",
    "asset",
    "asset_class",
    "timeframe",
    "timeframe_group",
    "direction",
    "trades",
    "profit_factor_5bp",
    "total_return_5bp_pct",
    "profit_factor_2bp",
    "total_return_2bp_pct",
    "median_holding_bars",
    "stop_type",
    "passes_5bp",
    "passes_2bp",
    "passes_both_costs",
]

# (claim_id, asset, timeframe, side, stop block, trades, pf5, ret5, pf2, ret2, bars, hours)
RULES = [
    ("w111111111111111", "SPY", "1d", "long", "none", 50, 2.0, 0.50, 2.2, 0.60, 5, 120),
    ("w222222222222222", "SPY", "1d", "short", "signal_bar_extreme", 150, 0.8, -0.20, 0.9, -0.10, 1, 2),
    ("w333333333333333", "QQQ", "1d", "long", "none", 30, 1.2, 0.10, 1.1, 0.05, 10, 48),
    ("w444444444444444", "BTC-USD", "1d", "long", "signal_bar_extreme", 200, 1.5, 0.20, 0.95, -0.02, 3, 30),
    ("w555555555555555", "QQQ", "1d", "both", "signal_bar_extreme_atr", 500, 0.9, -0.10, 1.3, 0.10, 7, 60),
    ("w666666666666666", "BTC-USD", "1d", "long", "swing_trail", 100, 1.01, 0.01, 1.05, 0.02, 25, 200),
]


def _write_fixture(root: Path) -> None:
    for sub in ("data/scorecards", "data/backtest", "specs"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    claims = []
    for claim_id, asset, timeframe, side, stop, trades, pf5, ret5, pf2, ret2, bars, hours in RULES:
        claims.append(
            {
                "claim_id": claim_id,
                "title": f"Rule {claim_id[-3:]}",
                "asset": asset,
                "timeframe": timeframe,
                "rule_source": "quoted" if claim_id.endswith("1") else "mixed",
                "interpretation": "literal",
                "trades": trades,
                "profit_factor": pf5,
                "total_return": ret5,
                "profit_factor_2bp": pf2,
                "total_return_2bp": ret2,
                "random_control_percentile": 1.0 if claim_id.endswith("1") else 0.5,
                "matched_exit_random_control_percentile": 1.0 if claim_id.endswith("1") else 0.5,
                "adjusted_percentile": 1.0 if claim_id.endswith("1") else 0.0,
                "out_of_sample_return": 0.1 if claim_id.endswith("1") else 0.0,
                "counted": True,
            }
        )
        (root / "specs" / f"{claim_id}.yaml").write_text(
            yaml.safe_dump(
                {
                    "claim_id": claim_id,
                    "channel": "Tiny Channel",
                    "asset": asset,
                    "timeframe": timeframe,
                    "side": side,
                    "status": "done",
                    "stop": {"block": stop},
                }
            ),
            encoding="utf-8",
        )
        (root / "data" / "backtest" / f"{claim_id}.json").write_text(
            json.dumps(
                {
                    "claim_id": claim_id,
                    "trades": [
                        {"bars_held": bars, "hold_hours": hours},
                        {"bars_held": bars, "hold_hours": hours},
                        {"bars_held": bars, "hold_hours": hours},
                    ],
                }
            ),
            encoding="utf-8",
        )
    # A non-counted claim must be left out of the CSV and the page.
    claims.append(
        {
            "claim_id": "w999999999999999",
            "title": "Duplicate rule",
            "asset": "SPY",
            "timeframe": "1d",
            "rule_source": "mixed",
            "interpretation": "literal",
            "trades": 60,
            "profit_factor": 3.0,
            "total_return": 0.9,
            "profit_factor_2bp": 3.1,
            "total_return_2bp": 0.95,
            "random_control_percentile": 1.0,
            "matched_exit_random_control_percentile": 1.0,
            "adjusted_percentile": 1.0,
            "out_of_sample_return": 0.1,
            "counted": False,
        }
    )
    index = {
        "computed_on": "2026-12-31",
        "multiple_testing_attempts": 4,
        "channels": [
            {
                "name": "Tiny Channel",
                "channel_id": "UCtiny",
                "tested_claims": len(RULES),
                "claims": claims,
            }
        ],
    }
    (root / "data" / "scorecards" / "index.json").write_text(
        json.dumps(index), encoding="utf-8"
    )


def _run(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *extra],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


def test_generator_writes_columns_and_pass_counts_on_tiny_fixture(tmp_path: Path):
    root = tmp_path / "repo"
    _write_fixture(root)
    result = _run(root)
    assert result.returncode == 0, result.stderr
    assert "6 rules" in result.stdout

    csv_path = root / "data" / "backtest" / "what_survives.csv"
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == EXPECTED_COLUMNS
        rows = list(reader)

    assert len(rows) == 6
    assert "w999999999999999" not in {row["claim_id"] for row in rows}
    order_keys = [(row["channel"], -float(row["profit_factor_5bp"])) for row in rows]
    assert order_keys == sorted(order_keys)
    assert sum(1 for row in rows if row["passes_5bp"] == "true") == 4
    assert sum(1 for row in rows if row["passes_2bp"] == "true") == 4
    assert sum(1 for row in rows if row["passes_both_costs"] == "true") == 3
    by_id = {row["claim_id"]: row for row in rows}
    # 5 bp only: w4 passes at 5 bp but not at 2 bp. 2 bp only: w5 is the reverse.
    assert by_id["w444444444444444"]["passes_5bp"] == "true"
    assert by_id["w444444444444444"]["passes_2bp"] == "false"
    assert by_id["w444444444444444"]["passes_both_costs"] == "false"
    assert by_id["w555555555555555"]["passes_5bp"] == "false"
    assert by_id["w555555555555555"]["passes_2bp"] == "true"
    assert by_id["w555555555555555"]["passes_both_costs"] == "false"
    assert by_id["w111111111111111"]["asset_class"] == "index ETF"
    assert by_id["w111111111111111"]["timeframe_group"] == "daily"
    assert by_id["w111111111111111"]["median_holding_bars"] == "5.00"
    assert by_id["w222222222222222"]["stop_type"] == "signal_bar_extreme"

    page_path = root / "site" / "strategies" / "what-survives.html"
    page = page_path.read_text(encoding="utf-8")
    assert "What survives at both cost levels" in page
    assert "Rules that pass at both cost levels (3)" in page
    assert "A pass is a factual test of a public claim" in page
    assert "5 bp and 2 bp per side" in page

    check = _run(root, "--check")
    assert check.returncode == 0, check.stderr
    assert "what-survives OK" in check.stdout

    # A changed CSV makes --check fail.
    csv_path.write_text(csv_path.read_text(encoding="utf-8").replace("false", "true", 1), encoding="utf-8")
    stale = _run(root, "--check")
    assert stale.returncode == 1
    assert "stale" in stale.stderr
