"""Validity tests for the three specs unblocked in the 2026-12-30 blocked-pile pass."""

from __future__ import annotations

from pathlib import Path

from backtest.spec import load_spec

ROOT = Path(__file__).resolve().parents[1]


def test_outside_bar_both_sides_btc_spec_validates():
    spec = load_spec(ROOT / "specs" / "5cf193d69d7f4b2e.yaml")
    assert spec["status"] == "ready"
    assert (spec["asset"], spec["venue"], spec["timeframe"], spec["side"]) == (
        "BTC-USD",
        "binance_btc",
        "1d",
        "both",
    )
    assert [b["block"] for b in spec["entry"]] == [
        "outside_bar",
        "body_multiple",
        "close_beyond_prev_extreme",
    ]
    assert spec["entry"][1]["multiple"] == 2.0
    assert spec["exit"][0]["block"] == "fpo_exit"
    assert spec["stop"]["block"] == "prev_bar_extreme_atr"
    assert (spec["stop"]["atr_period"], spec["stop"]["atr_mult"]) == (14, 0.2)
    assert spec["target"]["block"] == "none"


def test_outside_bar_short_btc_spec_validates():
    spec = load_spec(ROOT / "specs" / "5b8a2bbde9a8f985.yaml")
    assert spec["status"] == "ready"
    assert (spec["asset"], spec["venue"], spec["timeframe"], spec["side"]) == (
        "BTC-USD",
        "binance_btc",
        "1d",
        "short",
    )
    assert [b["block"] for b in spec["entry"]] == [
        "outside_bar",
        "body_multiple",
        "close_beyond_prev_extreme",
    ]
    assert spec["entry"][1]["multiple"] == 2.0
    assert spec["exit"][0]["block"] == "close_in_profit"
    assert spec["stop"]["block"] == "signal_bar_extreme_atr"
    assert (spec["stop"]["atr_period"], spec["stop"]["atr_mult"]) == (14, 1.0)
    assert spec["target"]["block"] == "none"


def test_spy_range_band_ibs_duplicate_spec_validates():
    spec = load_spec(ROOT / "specs" / "2b23a9779cc6bb15.yaml")
    assert spec["status"] == "ready"
    assert spec["interpretation"] == "default"
    assert spec["defaults"]["default_stop"] == "signal_bar_extreme"
    assert (spec["asset"], spec["timeframe"], spec["side"]) == ("SPY", "1d", "long")
    entry = spec["entry"][0]
    assert entry["block"] == "range_band_ibs"
    assert (entry["high_lookback"], entry["range_lookback"], entry["range_mult"], entry["ibs_max"]) == (
        10,
        25,
        2.5,
        0.3,
    )
    assert spec["exit"][0]["block"] == "prev_high_exit"
    assert spec["exit"][0]["lookback"] == 1
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert spec["target"]["block"] == "none"
