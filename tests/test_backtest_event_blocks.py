"""Hand-made-series tests for calendar, time, event and percent-target blocks."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest.engine import run_analysis
from backtest.spec import SpecError, validate_spec

ROOT = Path(__file__).resolve().parents[1]


def _load_make_specs():
    path = ROOT / "scripts" / "backtest" / "make_specs.py"
    spec = importlib.util.spec_from_file_location("make_specs_event_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


make_specs = _load_make_specs()


def _rising_daily(start="2020-12-01", end="2021-02-01"):
    idx = pd.date_range(start, end, freq="B", tz="UTC")
    close = np.arange(100.0, 100.0 + len(idx), dtype=float)
    return pd.DataFrame(
        {
            "open": close - 0.2,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "volume": np.full(len(idx), 100.0),
        },
        index=idx,
    )


def _base_spec(**overrides):
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic event block test",
        "status": "ready",
        "asset": "SPY",
        "venue": "yahoo",
        "timeframe": "1d",
        "rule_source": "mixed",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "close_of_bar",
        "entry": [{"block": "always", "basis": "synthetic always entry"}],
        "exit": [{"block": "time_exit", "bars": 1, "basis": "synthetic time exit"}],
        "stop": {"block": "signal_bar_extreme", "basis": "synthetic stop"},
        "target": {"block": "none", "basis": "synthetic no target"},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 1000.0,
            "leverage_mode": "no_leverage",
            "max_leverage": 1.0,
        },
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
        "notes": [],
    }
    for key, value in overrides.items():
        spec[key] = value
    return spec


def test_time_exit_closes_after_one_trading_bar():
    spec = _base_spec()
    res = run_analysis(_rising_daily(), spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] > 1
    first = res["trades"][0]
    assert first["exit_reason"] == "time_exit"
    assert first["bars_held"] == 1
    assert pd.Timestamp(first["exit_ts"]).date() == pd.Timestamp(first["signal_ts"]).date() + pd.Timedelta(days=1)


def test_calendar_entry_and_exit_match_nth_weekday():
    spec = _base_spec(
        entry=[{"block": "calendar_entry", "rule": "nth_weekday", "month": 12, "nth": 1, "weekday": 0, "basis": "first Monday of December"}],
        exit=[{"block": "calendar_exit", "rule": "nth_weekday", "month": 12, "nth": 3, "weekday": 4, "basis": "third Friday of December"}],
    )
    res = run_analysis(_rising_daily(), spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] == 1
    trade = res["trades"][0]
    assert trade["signal_ts"].startswith("2020-12-07")
    assert trade["exit_ts"].startswith("2020-12-18")
    assert trade["exit_reason"] == "calendar_exit"


def test_calendar_first_trading_day_after_day_and_nth_trading_day():
    spec = _base_spec(
        entry=[{"block": "calendar_entry", "rule": "first_trading_day_after", "month": 12, "day": 15, "basis": "first trading day after calendar day 15 in December"}],
        exit=[{"block": "calendar_exit", "rule": "nth_trading_day", "month": 1, "nth": 3, "basis": "third trading day of January"}],
    )
    res = run_analysis(_rising_daily(), spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] == 1
    trade = res["trades"][0]
    assert trade["signal_ts"].startswith("2020-12-16")
    assert trade["exit_ts"].startswith("2021-01-05")


def test_futures_expiration_entry_and_exit_match_cme_wti_dates():
    spec = _base_spec(
        entry=[{"block": "futures_expiration_entry", "exchange": "WTI", "offset": 1, "basis": "first trading day after WTI expiration"}],
        exit=[{"block": "futures_expiration_exit", "exchange": "WTI", "offset": 0, "basis": "close on WTI expiration day"}],
    )
    res = run_analysis(_rising_daily(), spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] >= 1
    first = res["trades"][0]
    assert first["signal_ts"].startswith("2020-12-22")  # after 2020-12-21 WTI expiration
    assert first["exit_ts"].startswith("2021-01-20")
    assert first["exit_reason"] == "futures_expiration_exit"


def test_percent_target_exits_at_entry_referenced_price():
    close = np.arange(100.0, 130.0, dtype=float)
    idx = pd.date_range("2021-03-01", periods=len(close), freq="B", tz="UTC")
    df = pd.DataFrame(
        {"open": close - 0.2, "high": close + 1.0, "low": close - 1.0, "close": close, "volume": 100.0},
        index=idx,
    )
    spec = _base_spec(
        entry_timing="next_open",
        entry=[{"block": "always", "basis": "synthetic always entry"}],
        exit=[],
        target={"block": "percent_target", "pct": 10.0, "basis": "10 percent target"},
    )
    res = run_analysis(df, spec, random_runs=3, seed=1)
    assert res["metrics"]["trades"] >= 1
    first = res["trades"][0]
    assert first["exit_reason"] == "target_1"
    assert first["exit_raw"] == pytest.approx(first["entry_ref"] * 1.10, rel=1e-9)


def test_validator_rejects_bad_event_block_params():
    with pytest.raises(SpecError, match="bars"):
        validate_spec(_base_spec(exit=[{"block": "time_exit", "bars": 0, "basis": "bad"}]))
    with pytest.raises(SpecError, match="offset"):
        validate_spec(_base_spec(entry=[{"block": "futures_expiration_entry", "exchange": "WTI", "offset": 99, "basis": "bad"}]))
    with pytest.raises(SpecError, match="weekday"):
        validate_spec(
            _base_spec(
                entry=[{"block": "calendar_entry", "rule": "nth_weekday", "month": 12, "nth": 3, "weekday": 9, "basis": "bad"}]
            )
        )
    with pytest.raises(SpecError, match="pct"):
        validate_spec(_base_spec(target={"block": "percent_target", "pct": 0, "basis": "bad"}))


def test_make_specs_parses_prose_calendar_and_expiration_rules():
    assert make_specs._parse_calendar_rule("Buy at the close on the third Friday of December.") == {
        "rule": "nth_weekday",
        "month": 12,
        "nth": 3,
        "weekday": 4,
    }
    assert make_specs._parse_calendar_rule("Sell at the close on the first trading day in January after calendar day 15.") == {
        "rule": "first_trading_day_after",
        "month": 1,
        "day": 15,
    }
    assert make_specs._parse_futures_expiration("We buy USO at the close of the first trading day after WTI crude oil futures expiration.") == 1
    assert make_specs._parse_futures_expiration("Short USO at the close before futures expiration.") == -1
    assert make_specs._parse_futures_expiration("selling at the close on expiration day", "exit") == 0


def test_resolver_prefers_daily_file_and_maps_gold_to_gld():
    assert make_specs._resolve_market("SPY", "daily", ROOT)[:3] == ("SPY", "yahoo", "1d")
    assert make_specs._resolve_market("GOLD", "daily", ROOT)[:3] == ("GLD", "yahoo", "1d")
    assert make_specs._resolve_market("USO", "daily", ROOT)[:3] == ("USO", "yahoo", "1d")


def test_calendar_parser_handles_month_end_and_month_any():
    assert make_specs._parse_calendar_rule(
        "If we invest at the close on the second last trading of the month and sell at the close of the last trading day.",
        mode="entry",
    ) == {"rule": "nth_last_trading_day", "month": "any", "nth": 2}
    assert make_specs._parse_calendar_rule(
        "and sell at the close of the last trading day of the month.",
        mode="exit",
    ) == {"rule": "nth_last_trading_day", "month": "any", "nth": 1}
