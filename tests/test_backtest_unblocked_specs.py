"""Validity tests for specs unblocked in the 2026-12-30 blocked-pile passes."""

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


def _executable_signature(spec):
    return {
        "source_url": spec["source_url"],
        "asset": spec["asset"],
        "venue": spec.get("venue"),
        "timeframe": spec["timeframe"],
        "side": spec["side"],
        "entry_timing": spec.get("entry_timing"),
        "entry": spec.get("entry") or [],
        "exit": spec.get("exit") or [],
        "stop": spec.get("stop"),
        "target": spec.get("target"),
        "defaults": spec.get("defaults"),
    }


def _assert_rule_duplicate(spec_id, ready_id):
    spec = load_spec(ROOT / "specs" / f"{spec_id}.yaml")
    ready = load_spec(ROOT / "specs" / f"{ready_id}.yaml")
    assert spec["status"] == "ready"
    assert _executable_signature(spec) == _executable_signature(ready)
    return spec


def test_backtrader_sma_cross_duplicate_spec_validates():
    spec = _assert_rule_duplicate("da08cc56fd3b8ff1", "99f40652e5f09068")
    assert spec["interpretation"] == "default"
    assert spec["defaults"] == {
        "ma_periods": [50, 200],
        "default_stop": "signal_bar_extreme",
        "entry_timing": "next_open",
    }
    assert (spec["asset"], spec["timeframe"], spec["side"]) == ("AAPL", "1d", "long")
    entry = spec["entry"][0]
    assert entry["block"] == "ma_cross"
    assert (entry["ma_type"], entry["fast_period"], entry["slow_period"], entry["direction"]) == (
        "sma",
        50,
        200,
        "bullish",
    )
    exit_block = spec["exit"][0]
    assert exit_block["block"] == "ma_cross_exit"
    assert (exit_block["fast_period"], exit_block["slow_period"], exit_block["direction"]) == (
        50,
        200,
        "bearish",
    )
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert spec["target"]["block"] == "none"


def test_fund_flows_pair_flip_duplicate_spec_validates():
    spec = _assert_rule_duplicate("87b1d8fd9b58ec79", "60ed419f58f29bf4")
    assert (spec["asset"], spec["timeframe"], spec["side"]) == ("TLT/SPY", "1d", "both")
    assert spec["entry_timing"] == "close_of_bar"
    entry = spec["entry"][0]
    assert entry["block"] == "pair_flip"
    assert (
        entry["long_asset"],
        entry["short_asset"],
        entry["opening_leg"],
        entry["opening_day"],
        entry["opening_nth_last"],
        entry["flip_day"],
        entry["flat_between_legs"],
    ) == (
        "TLT",
        "SPY",
        "long_TLT_short_SPY",
        "nth_last_trading_day",
        7,
        "first_trading_day",
        True,
    )
    assert spec["exit"][0]["block"] == "pair_flip_exit"
    assert spec["stop"]["block"] == "pair_none"
    assert spec["target"]["block"] == "none"


def test_stocks_in_play_orb_duplicate_spec_validates():
    spec = _assert_rule_duplicate("58ab545adf0dfe81", "709048237771f867")
    assert spec["interpretation"] == "default"
    assert spec["defaults"] == {
        "atr_period": 14,
        "atr_mult": 1.0,
        "entry_timing": "next_open",
        "orb_bars": 1,
        "range_direction": "first 5-minute bar close vs open",
    }
    assert (spec["asset"], spec["venue"], spec["timeframe"], spec["side"]) == (
        "SPY",
        "nasdaq_intraday",
        "5m",
        "both",
    )
    entry = spec["entry"][0]
    assert (entry["block"], entry["bars"]) == ("opening_range_breakout", 1)
    assert spec["exit"][0]["block"] == "session_end_exit"
    assert spec["stop"]["block"] == "signal_bar_extreme_atr"
    assert (spec["stop"]["atr_period"], spec["stop"]["atr_mult"]) == (14, 1.0)
    assert spec["target"]["block"] == "none"


def test_bitlang_pullback_cluster_duplicate_spec_validates():
    spec = _assert_rule_duplicate("b6303b2784f99fa5", "934503589fb9492a")
    assert spec["interpretation"] == "default"
    assert spec["defaults"] == {
        "pullback_depth_pct": 3.0,
        "pullback_box_lookback": 288,
        "breakout_retest_window": 48,
        "stabilization_ma_period": 50,
        "default_target_r": 2.0,
    }
    assert (spec["asset"], spec["venue"], spec["timeframe"], spec["side"]) == (
        "BTC-USD",
        "binance_btc",
        "5m",
        "long",
    )
    entry = spec["entry"][0]
    assert entry["block"] == "pullback_depth"
    assert (entry["lookback"], entry["breakout_lookback"], entry["depth_pct"]) == (288, 48, 3.0)
    assert spec["entry"][1]["block"] == "pullback"
    assert (spec["entry"][1]["ma_type"], spec["entry"][1]["ma_period"]) == ("sma", 50)
    assert spec["exit"] == []
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert spec["target"]["block"] == "r_ladder"
    assert spec["target"]["legs"] == [{"r_multiple": 2.0, "fraction": 1.0}]


def test_brando_price_action_duplicate_spec_validates():
    spec = _assert_rule_duplicate("22b65b03c9dadd2f", "6d2989961b8af214")
    assert spec["interpretation"] == "default"
    assert spec["defaults"] == {
        "asset": "SPY",
        "swing_pivot_length": 3,
        "trendline_min_touches": 2,
        "trendline_slope_tolerance_pct": 2.0,
        "trendline_lookback": 20,
        "target_lookback": 20,
    }
    assert (spec["asset"], spec["timeframe"], spec["side"]) == ("SPY", "1d", "both")
    entry = spec["entry"][0]
    assert entry["block"] == "trendline"
    assert (
        entry["pivot_length"],
        entry["min_touches"],
        entry["slope_tolerance_pct"],
        entry["lookback"],
    ) == (3, 2, 2.0, 20)
    assert spec["stop"]["block"] == "signal_bar_extreme"
    target = spec["target"]
    assert target["block"] == "swing_level"
    assert (target["lookback"], target["pivot"]) == (20, 3)


def test_macd_triple_divergence_nq_daily_spec_keeps_stated_thresholds():
    spec = load_spec(ROOT / "specs" / "9de8c230f77bfd60.yaml")
    assert spec["status"] == "ready"
    assert spec["interpretation"] == "default"
    assert spec["defaults"] == {
        "macd_params": [12, 26, 9],
        "confirmation_bars": 2,
        "default_stop": "signal_bar_extreme",
        "default_target_r": 2.0,
    }
    assert (spec["asset"], spec["venue"], spec["timeframe"], spec["side"]) == (
        "NQ",
        "yahoo",
        "1d",
        "short",
    )
    entry = spec["entry"][0]
    assert entry["block"] == "macd_triple_divergence"
    assert (entry["fast"], entry["slow"], entry["signal"], entry["confirmation_bars"]) == (
        12,
        26,
        9,
        2,
    )
    assert spec["exit"] == []
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert spec["target"]["block"] == "r_ladder"
    assert spec["target"]["legs"] == [{"r_multiple": 2.0, "fraction": 1.0}]


def test_missing_free_series_spec_stays_blocked_with_dated_reason():
    spec = load_spec(ROOT / "specs" / "4207323825924254.yaml")
    assert spec["status"] == "blocked"
    assert spec["blocker"] == "both"
    assert spec["blocked_reason"].startswith("2027-01-01:")
    assert "\n" not in spec["blocked_reason"].strip()
    assert "free Yahoo 5m history is limited to 60 days" in spec["blocked_reason"]
    assert "TSLA 5m intraday OHLCV bars" in spec["needed_data"]
