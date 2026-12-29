"""Offline tests for forward bands (separate evidence from backtest bands)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src" / "site") not in sys.path:
    sys.path.insert(0, str(ROOT / "src" / "site"))

from scoring.forward_bands import (
    FORWARD_MIN_HIT_RATE,
    FORWARD_MIN_MEAN_EXCESS_RETURN,
    FORWARD_MIN_SCORED_CALLS,
    band_for_horizon,
    build_forward_bands,
    classify_forward_band,
    render_markdown,
)
from site_builder import (
    FORWARD_SEPARATE_NOTE,
    render_channel_page,
    render_forward_section,
)


def _horizon(n: int, hit: float | None, mean: float | None) -> dict:
    return {
        "n": n,
        "hit_rate": hit,
        "average_excess_return": mean,
    }


def _summary(channels: list[dict]) -> dict:
    return {
        "price_data_through": "2026-12-29",
        "minimum_calls_for_confidence": FORWARD_MIN_SCORED_CALLS,
        "horizons": [
            {"key": "1w", "label": "1 week", "trading_days": 5},
            {"key": "1m", "label": "1 month", "trading_days": 21},
            {"key": "1q", "label": "1 quarter", "trading_days": 63},
            {"key": "1y", "label": "1 year", "trading_days": 252},
        ],
        "channels": channels,
    }


def test_rules_are_named_constants():
    assert FORWARD_MIN_SCORED_CALLS == 30
    assert FORWARD_MIN_HIT_RATE == 0.50
    assert FORWARD_MIN_MEAN_EXCESS_RETURN == 0.0


def test_band_edge_29_vs_30_calls():
    assert classify_forward_band(29, 0.80, 0.05) == "gray"
    assert classify_forward_band(30, 0.80, 0.05) == "red"
    gray = band_for_horizon(_horizon(29, 0.80, 0.05))
    assert gray["band"] == "gray"
    assert "29" in gray["reason"] and "minimum 30" in gray["reason"]
    red = band_for_horizon(_horizon(30, 0.80, 0.05))
    assert red["band"] == "red"


def test_hit_rate_edge_at_exactly_50_percent():
    # Exactly 50% with a positive mean excess return is red.
    assert classify_forward_band(50, 0.50, 0.01) == "red"
    # Just under 50% is black.
    assert classify_forward_band(50, 0.4999, 0.01) == "black"
    # Exactly 50% but mean excess return is zero or negative is black.
    assert classify_forward_band(50, 0.50, 0.0) == "black"
    assert classify_forward_band(50, 0.50, -0.0001) == "black"
    # Positive mean excess but low hit rate is black.
    assert classify_forward_band(50, 0.0, 0.01) == "black"
    assert band_for_horizon(_horizon(30, 0.50, 0.0001))["band"] == "red"


def test_channel_red_at_1w_black_at_1y_and_missing_horizon(tmp_path: Path):
    summary = _summary(
        [
            {
                "name": "Split Channel",
                "channel_id": "UCsplit",
                "calls": 60,
                "horizons": {
                    "1w": _horizon(40, 0.60, 0.01),
                    "1m": _horizon(35, 0.40, 0.01),
                    "1q": _horizon(10, 0.70, 0.05),
                    # 1y is missing on purpose.
                },
            }
        ]
    )
    forward_dir = tmp_path / "data" / "forward"
    forward_dir.mkdir(parents=True)
    (forward_dir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")

    index = build_forward_bands(tmp_path)
    ch = index["channels"][0]
    assert ch["horizons"]["1w"]["band"] == "red"
    assert ch["horizons"]["1m"]["band"] == "black"
    assert ch["horizons"]["1q"]["band"] == "gray"
    assert ch["horizons"]["1q"]["n"] == 10
    assert ch["horizons"]["1y"]["band"] == "gray"
    assert ch["horizons"]["1y"]["n"] == 0
    assert "0 scored calls" in ch["horizons"]["1y"]["reason"]

    out_json = tmp_path / "data" / "scorecards" / "forward_bands.json"
    out_md = tmp_path / "data" / "scorecards" / "forward_bands.md"
    assert out_json.is_file() and out_md.is_file()
    written = json.loads(out_json.read_text(encoding="utf-8"))
    assert written["channels"][0]["horizons"]["1w"]["band"] == "red"
    md = render_markdown(index)
    assert "| Channel | Horizon | n | Hit rate | Mean excess | Band |" in md
    assert "| Split Channel | 1w | 40 | 60.0% | +1.00% | red |" in md
    assert "| Split Channel | 1m | 35 | 40.0% | +1.00% | black |" in md
    assert "| Split Channel | 1q | 10 | 70.0% | +5.00% | gray |" in md
    assert "| Split Channel | 1y | 0 | — | — | gray |" in md
    assert "not a recommendation" in md
    assert "30 scored calls is a low bar" in md


def test_site_shows_forward_band_beside_backtest_band():
    summary = _summary(
        [
            {
                "name": "Gray Backtest Channel",
                "channel_id": "UCgray",
                "calls": 40,
                "horizons": {
                    "1w": _horizon(31, 0.71, 0.00001),
                    "1m": _horizon(30, 0.50, -0.01),
                    "1q": _horizon(24, 0.70, 0.02),
                    "1y": _horizon(13, 0.84, 0.10),
                },
            }
        ]
    )
    index = {
        "channels": [
            {
                "name": "Gray Backtest Channel",
                "channel_id": "UCgray",
                "band": "gray",
                "tested_claims": 0,
                "total_trades": 0,
                "score": None,
                "winning_claims": 0,
                "reason": "Gray: too small a sample.",
                "claims": [],
            }
        ]
    }
    channel = index["channels"][0]

    section = render_forward_section(summary, index)
    assert "Forward band" in section and "Backtest band" in section
    assert FORWARD_SEPARATE_NOTE in section
    assert "badge-red" in section and "badge-gray" in section
    assert "badge-black" in section
    assert "n=24 &lt; 30" in section

    page = render_channel_page(channel, index, {}, {}, {}, summary)
    assert "Forward track record (separate evidence)" in page
    assert "Forward band" in page and "Backtest band" in page
    assert FORWARD_SEPARATE_NOTE in page
    assert "1 week (5 trading days)" in page
    assert "1 year (252 trading days)" in page
    assert "71.0%" in page and "+0.00%" in page
