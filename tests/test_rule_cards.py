"""Coverage tests for docs/strategies rule cards."""

from __future__ import annotations

import math
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CARDS_DIR = ROOT / "docs" / "strategies"
RESULTS_INDEX = ROOT / "data" / "backtest" / "results_index.parquet"

TRADE_COUNT_RE = re.compile(r"\*\*Trade count:\*\*\s*(\d+)\s+trades")
PF_RE = re.compile(r"profit factor\s+([0-9.]+|inf|n/a)\s+at 5 bp per side")
PRIMARY_TRADES_RE = re.compile(r"\*\*Primary run \(5 bp per side\):\*\*\s*(\d+)\s+trades")
PRIMARY_PF_RE = re.compile(r"\*\*Primary run \(5 bp per side\):\*\*[^\n]*?profit factor\s+([0-9.]+|inf|n/a)")


def _row_cells(text: str, label: str) -> list[str]:
    labels = [label]
    if label == "5 bp (headline)":
        labels.append("5 bp + 1 tick (headline)")
    elif label == "2 bp (optimistic)":
        labels.append("2 bp + 1 tick (optimistic)")
    for wanted in labels:
        for line in text.splitlines():
            if line.startswith(f"| {wanted}"):
                return [cell.strip() for cell in line.strip().strip("|").split("|")]
    raise AssertionError(f"missing cost row: {label}")


def _match_pf(card_value: str, index_value: float) -> bool:
    if index_value is None or (isinstance(index_value, float) and math.isnan(index_value)):
        return card_value in {"inf", "n/a"}
    return abs(float(card_value) - float(index_value)) < 0.0051


def test_every_done_spec_has_rule_card_and_matching_metrics():
    frame = pd.read_parquet(RESULTS_INDEX)
    done = frame[frame["run_status"] == "done"]
    assert len(done) > 0
    missing = [cid for cid in done["claim_id"].astype(str) if not (CARDS_DIR / f"{cid}.md").is_file()]
    assert not missing, f"missing rule cards: {missing}"

    index_text = (CARDS_DIR / "index.md").read_text(encoding="utf-8")
    for _, row in done.iterrows():
        claim_id = str(row["claim_id"])
        text = (CARDS_DIR / f"{claim_id}.md").read_text(encoding="utf-8")
        assert "## Ambiguity" in text, claim_id
        assert f"({claim_id}.md)" in index_text, claim_id

        row_5bp = _row_cells(text, "5 bp (headline)")
        row_2bp = _row_cells(text, "2 bp (optimistic)")
        assert int(row_5bp[1]) == int(row["trades"]), claim_id
        assert int(row_2bp[1]) == int(row["trades"]), claim_id
        assert _match_pf(row_5bp[2], row["profit_factor_5bp"]), claim_id
        assert _match_pf(row_2bp[2], row["profit_factor_2bp"]), claim_id

        trade_match = TRADE_COUNT_RE.search(text) or PRIMARY_TRADES_RE.search(text)
        pf_match = PF_RE.search(text) or PRIMARY_PF_RE.search(text)
        assert trade_match and int(trade_match.group(1)) == int(row["trades"]), claim_id
        assert pf_match and _match_pf(pf_match.group(1), row["profit_factor_5bp"]), claim_id
