"""Tests for monthly/weekly resampling, pair flip, VIX term and FOMC blocks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest import defaults, engine
from backtest.spec import SpecError, validate_spec

ROOT = Path(__file__).resolve().parents[1]


def _daily_frame(start: str, end: str, closes: np.ndarray | None = None) -> pd.DataFrame:
    idx = pd.date_range(start, end, freq="B", tz="UTC")
    close = np.asarray(closes if closes is not None else np.arange(100.0, 100.0 + len(idx)), dtype=float)
    assert len(close) == len(idx)
    return pd.DataFrame(
        {
            "open": close - 0.2,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "volume": np.arange(1, len(idx) + 1, dtype=float) * 10.0,
        },
        index=idx,
    )


def _base_spec(**overrides):
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic",
        "status": "ready",
        "rule_source": "mixed",
        "asset": "SPY",
        "venue": "yahoo",
        "timeframe": "1d",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "close_of_bar",
        "entry": [{"block": "always", "basis": "test"}],
        "exit": [],
        "stop": {"block": "signal_bar_extreme", "basis": "test"},
        "target": {"block": "none", "basis": "test"},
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
    spec.update(overrides)
    return spec


def test_monthly_resampling_ohlcv_and_partial_bucket():
    # Jan 2024 ends on Jan 31 (Wed); Feb 2024 is a leap month ending Feb 29.
    df = _daily_frame("2024-01-29", "2024-03-05")
    monthly, info = engine._resample_daily(df, "monthly")
    assert list(monthly.index.strftime("%Y-%m-%d")) == ["2024-01-31", "2024-02-29", "2024-03-05"]
    jan = df[df.index.strftime("%Y-%m") == "2024-01"]
    assert monthly.loc["2024-01-31", "open"] == pytest.approx(jan["open"].iloc[0])
    assert monthly.loc["2024-01-31", "high"] == pytest.approx(jan["high"].max())
    assert monthly.loc["2024-01-31", "low"] == pytest.approx(jan["low"].min())
    assert monthly.loc["2024-01-31", "close"] == pytest.approx(jan["close"].iloc[-1])
    assert monthly.loc["2024-01-31", "volume"] == pytest.approx(jan["volume"].sum())
    assert info["bars"] == 3
    # March is unfinished in this sample and is kept as a partial bucket.
    assert info["partial_buckets"] == 1


def test_weekly_resampling_groups_by_calendar_week():
    df = _daily_frame("2024-01-01", "2024-01-19")  # Mon Jan 1 .. Fri Jan 19
    weekly, info = engine._resample_daily(df, "weekly")
    # First week ends Fri Jan 5; final sample week ends Fri Jan 19 (complete Friday).
    assert list(weekly.index.strftime("%Y-%m-%d")) == ["2024-01-05", "2024-01-12", "2024-01-19"]
    week1 = df[(df.index >= "2024-01-01") & (df.index <= "2024-01-05")]
    assert weekly.iloc[0]["open"] == pytest.approx(week1["open"].iloc[0])
    assert weekly.iloc[0]["high"] == pytest.approx(week1["high"].max())
    assert weekly.iloc[0]["low"] == pytest.approx(week1["low"].min())
    assert weekly.iloc[0]["close"] == pytest.approx(week1["close"].iloc[-1])
    assert weekly.iloc[0]["volume"] == pytest.approx(week1["volume"].sum())
    assert info["bars"] == 3


def test_monthly_10ma_entry_and_exit_masks_on_resampled_bars():
    # Build 20 monthly bars: falling then rising through the 10-month SMA, then falling.
    closes = np.array([100, 99, 98, 97, 96, 95, 94, 93, 92, 91, 90, 92, 96, 101, 108, 114, 110, 102, 94, 90], dtype=float)
    idx = pd.date_range("2020-01-31", periods=len(closes), freq="ME", tz="UTC")
    monthly = pd.DataFrame(
        {"open": closes, "high": closes + 1, "low": closes - 1, "close": closes, "volume": 100.0},
        index=idx,
    )
    spec = validate_spec(
        _base_spec(
            timeframe="monthly",
            entry=[{"block": "price_vs_ma", "ma_type": "sma", "period": 10, "relation": "cross_above", "basis": "test"}],
            exit=[{"block": "ema_exit", "ma_type": "sma", "period": 10, "relation": "below", "basis": "test"}],
            stop={"block": "signal_bar_extreme", "basis": "test"},
        )
    )
    ctx = engine.prepare_context(monthly, spec)
    signals = ctx["entry_signals"]["long"]
    assert signals.sum() == 1
    # The cross above happens once the rising series clears its 10-month SMA.
    assert idx[int(np.flatnonzero(signals)[0])] == idx[12]
    # The final monthly close is below the 10-month SMA, so the exit condition holds.
    assert ctx["exit_ema_ma"] is not None
    assert (ctx["close"] < ctx["exit_ema_ma"])[-1]


def test_weekly_rsi_cross_entry_and_exit_masks():
    # Falling closes push RSI(2) below 10, then a rebound pushes it above 80.
    closes = np.r_[np.linspace(100, 110, 5), np.linspace(108, 80, 8), np.linspace(84, 130, 10)]
    idx = pd.date_range("2024-01-05", periods=len(closes), freq="W-FRI", tz="UTC")
    weekly = pd.DataFrame(
        {"open": closes, "high": closes + 1, "low": closes - 1, "close": closes, "volume": 100.0},
        index=idx,
    )
    spec = validate_spec(
        _base_spec(
            timeframe="weekly",
            entry=[{"block": "rsi_cross", "period": 2, "level": 10.0, "direction": "bearish", "basis": "test"}],
            exit=[{"block": "rsi_exit", "period": 2, "op": ">", "value": 80.0, "basis": "test"}],
        )
    )
    ctx = engine.prepare_context(weekly, spec)
    assert ctx["entry_signals"]["long"].any()
    assert dict(ctx["exit_event_masks"])["rsi_exit"].any()


def test_pair_event_schedule_and_two_position_flip():
    df = _daily_frame("2024-01-02", "2024-02-29")
    # TLT rises slowly; SPY falls slowly. Leg A (long TLT/short SPY) should gain.
    n = len(df)
    df["pair_long_close"] = np.linspace(100.0, 110.0, n)   # TLT
    df["pair_short_close"] = np.linspace(100.0, 90.0, n)   # SPY
    spec = validate_spec(
        _base_spec(
            asset="SPY/TLT",
            side="both",
            entry=[{
                "block": "pair_flip",
                "basis": "test",
                "long_asset": "TLT",
                "short_asset": "SPY",
                "opening_leg": "long_TLT_short_SPY",
                "opening_day": "second_to_last_trading_day",
                "flip_day": "first_trading_day",
            }],
            exit=[{"block": "pair_flip_exit", "basis": "test"}],
            stop={"block": "pair_none", "basis": "test"},
        )
    )
    events = engine._pair_event_arrays({"index": df.index, "n": n})
    stl_dates = [d.strftime("%Y-%m-%d") for d in df.index[events["second_to_last_trading_day"]]]
    ftd_dates = [d.strftime("%Y-%m-%d") for d in df.index[events["first_trading_day"]]]
    assert stl_dates == ["2024-01-30", "2024-02-28"]
    assert ftd_dates == ["2024-01-02", "2024-02-01"]
    # The first bar is a first-trading-day, so the prior flip leg B is held first;
    # the stated opening leg A is entered at the second-to-last trading day (Jan 30).
    assert events["state_after"][0] == 1
    res = engine.run_analysis(df, spec, random_runs=3, seed=1)
    trades = res["trades"]
    assert len(trades) == 4
    assert trades[0]["side"] == "long SPY/short TLT"
    assert trades[0]["entry_ts"].startswith("2024-01-02")
    assert trades[0]["exit_ts"].startswith("2024-01-30")
    assert trades[0]["pair_leg"] == "B"
    assert trades[1]["side"] == "long TLT/short SPY"
    assert trades[1]["entry_ts"].startswith("2024-01-30")
    assert trades[1]["exit_ts"].startswith("2024-02-01")
    assert trades[1]["pair_leg"] == "A"
    assert trades[2]["side"] == "long SPY/short TLT"
    assert trades[2]["entry_ts"].startswith("2024-02-01")
    assert trades[2]["exit_ts"].startswith("2024-02-28")
    assert trades[3]["entry_ts"].startswith("2024-02-28")
    assert trades[3]["pair_leg"] == "A"
    # Leg A gains because TLT rises and SPY falls; leg B loses.
    assert trades[1]["pnl"] > 0 and trades[2]["pnl"] < 0
    assert res["metrics"]["trades"] == 4
    assert res["random_control"]["trade_count"] == 4


def test_pair_validation_requires_stated_opening_leg_and_schedules():
    base = _base_spec(
        asset="SPY/TLT",
        side="both",
        entry=[{
            "block": "pair_flip",
            "basis": "test",
            "long_asset": "TLT",
            "short_asset": "SPY",
            "opening_leg": "long_TLT_short_SPY",
        }],
        exit=[{"block": "pair_flip_exit", "basis": "test"}],
        stop={"block": "pair_none", "basis": "test"},
    )
    assert validate_spec(base)["status"] == "ready"
    bad = dict(base)
    bad["entry"] = [dict(base["entry"][0])]
    bad["entry"][0].pop("opening_leg")
    with pytest.raises(SpecError, match="opening_leg"):
        validate_spec(bad)
    bad2 = dict(base)
    bad2["entry"] = [dict(base["entry"][0], opening_day="last_trading_day")]
    with pytest.raises(SpecError, match="opening_day"):
        validate_spec(bad2)


def test_pair_flat_between_legs_uses_nth_last_trading_day_and_cash():
    df = _daily_frame("2024-01-02", "2024-04-30")
    n = len(df)
    df["pair_long_close"] = np.linspace(100.0, 105.0, n)
    df["pair_short_close"] = np.linspace(100.0, 98.0, n)
    spec = validate_spec(
        _base_spec(
            asset="SPY/TLT",
            side="both",
            entry=[{
                "block": "pair_flip",
                "basis": "test",
                "long_asset": "TLT",
                "short_asset": "SPY",
                "opening_leg": "long_TLT_short_SPY",
                "opening_day": "nth_last_trading_day",
                "opening_nth_last": 7,
                "flip_day": "first_trading_day",
                "flat_between_legs": True,
            }],
            exit=[{"block": "pair_flip_exit", "basis": "test"}],
            stop={"block": "pair_none", "basis": "test"},
        )
    )
    ctx = engine.prepare_context(df, spec)
    events = ctx["pair"]["events"]
    open_dates = [d.strftime("%Y-%m-%d") for d in df.index[events["open_mask"]]]
    close_dates = [d.strftime("%Y-%m-%d") for d in df.index[events["close_mask"]]]
    assert open_dates == ["2024-01-23", "2024-02-21", "2024-03-21", "2024-04-22"]
    assert close_dates == ["2024-01-02", "2024-02-01", "2024-03-01", "2024-04-01"]
    # Flat after the first-trading-day close and before the next opening close.
    assert int(events["state_after"][list(df.index.strftime("%Y-%m-%d")).index("2024-02-05")]) == -1
    assert int(events["state_after"][list(df.index.strftime("%Y-%m-%d")).index("2024-01-23")]) == 0
    res = engine.run_analysis(df, spec, random_runs=3, seed=1)
    trades = res["trades"]
    assert len(trades) == 4
    assert all(t["pair_leg"] == "A" for t in trades)
    assert trades[0]["entry_ts"].startswith("2024-01-23")
    assert trades[0]["exit_ts"].startswith("2024-02-01")
    assert trades[0]["exit_reason"] == "pair_flat_exit"
    assert trades[1]["entry_ts"].startswith("2024-02-21")
    assert trades[1]["exit_ts"].startswith("2024-03-01")
    assert res["metrics"]["exposure"] < 1.0
    assert res["random_control"]["trade_count"] == 4


def test_pair_flat_validation_requires_valid_opening_nth_last():
    base = _base_spec(
        asset="SPY/TLT",
        side="both",
        entry=[{
            "block": "pair_flip",
            "basis": "test",
            "long_asset": "TLT",
            "short_asset": "SPY",
            "opening_leg": "long_TLT_short_SPY",
            "opening_day": "nth_last_trading_day",
            "opening_nth_last": 7,
            "flat_between_legs": True,
        }],
        exit=[{"block": "pair_flip_exit", "basis": "test"}],
        stop={"block": "pair_none", "basis": "test"},
    )
    assert validate_spec(base)["status"] == "ready"
    bad = dict(base)
    bad["entry"] = [dict(base["entry"][0], opening_nth_last=None)]
    with pytest.raises(SpecError, match="opening_nth_last"):
        validate_spec(bad)
    bad_flat = dict(base)
    bad_flat["entry"] = [dict(base["entry"][0], flat_between_legs="yes")]
    with pytest.raises(SpecError, match="flat_between_legs"):
        validate_spec(bad_flat)


def test_vix_term_entry_and_exit_masks_use_aux_series():
    n = 20
    idx = pd.date_range("2024-01-02", periods=n, freq="B", tz="UTC")
    spy = np.r_[np.full(5, 100.0), np.linspace(99, 85, 6), np.linspace(86, 120, n - 11)]
    vixy = np.full(n, 20.0)
    vix = np.r_[np.full(10, 18.0), np.full(n - 10, 25.0)]
    vix3m = np.r_[np.full(10, 20.0), np.full(n - 10, 22.0)]
    df = pd.DataFrame(
        {
            "open": vixy,
            "high": vixy + 0.5,
            "low": vixy - 0.5,
            "close": vixy,
            "volume": 100.0,
            "aux_SPY_close": spy,
            "aux_VIX_close": vix,
            "aux_VIX3M_close": vix3m,
        },
        index=idx,
    )
    spec = validate_spec(
        _base_spec(
            asset="VIXY",
            side="short",
            entry=[{
                "block": "vix_term_entry",
                "basis": "test",
                "rsi_asset": "SPY",
                "rsi_period": 3,
                "rsi_below": 20.0,
                "vix_asset": "VIX",
                "vix3m_asset": "VIX3M",
            }],
            exit=[{
                "block": "vix_term_exit",
                "basis": "test",
                "rsi_asset": "SPY",
                "rsi_period": 3,
                "rsi_above": 50.0,
                "vix_asset": "VIX",
                "vix3m_asset": "VIX3M",
            }],
            stop={"block": "signal_bar_extreme", "basis": "test"},
        )
    )
    ctx = engine.prepare_context(df, spec)
    assert ctx["entry_signals"]["short"].any()
    assert dict(ctx["exit_event_masks"])["vix_term_exit"].any()
    # With VIX above VIX3M (backwardation) on the last bars, entry must not fire there.
    assert not ctx["entry_signals"]["short"][-5:].any()


def test_fomc_entry_and_time_of_day_exit_on_next_day():
    # Sessions around the real 2024-01-31 FOMC decision date.
    sessions = pd.bdate_range("2024-01-02", "2024-01-31", tz="UTC")
    rows = []
    close = 100.0
    for d in sessions:
        # Drift down into the pre-FOMC session so it is a 5-day closing low.
        if d <= pd.Timestamp("2024-01-30", tz="UTC"):
            close -= 0.4
        else:
            close += 1.0
        for minute in range(0, 390, 5):
            ts = d + pd.Timedelta(hours=14, minutes=30 + minute)
            o = close - 0.1
            h = max(o, close) + 0.2
            l = min(o, close) - 0.2
            rows.append((ts, o, h, l, close, 100.0))
    df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"]).set_index("timestamp")
    df.index = pd.DatetimeIndex(df.index)
    spec = validate_spec(
        _base_spec(
            asset="SPY",
            venue="nasdaq_intraday",
            timeframe="5m",
            entry=[{
                "block": "fomc_entry",
                "basis": "test",
                "offset": -1,
                "low_lookback": 5,
                "avoid_high_lookbacks": [10, 20],
                "calendar_file": "config/fomc_decision_dates.json",
            }],
            exit=[{"block": "time_of_day_exit", "basis": "test", "time_et": "13:00"}],
            stop={"block": "signal_bar_extreme", "basis": "test"},
        )
    )
    res = engine.run_analysis(df, spec, random_runs=3, seed=1)
    assert len(res["trades"]) == 1
    trade = res["trades"][0]
    assert trade["signal_ts"].startswith("2024-01-30T20:55:00")
    assert trade["entry_ts"].startswith("2024-01-30T20:55:00")
    # Next day 13:00 New York (EST, UTC-5) is 18:00 UTC.
    assert trade["exit_ts"].startswith("2024-01-31T18:00:00")
    assert trade["exit_reason"] == "time_of_day_exit"


def test_linreg_hook_mask_fires_on_slope_hook_and_red_candle():
    # Typical price falls, then hooks up on a red candle (close < open).
    closes = np.array([100, 99, 98, 97, 96, 95, 94.0, 93.0, 91.0, 90.5, 91.0], dtype=float)
    n = len(closes)
    idx = pd.date_range("2024-01-02", periods=n, freq="B", tz="UTC")
    opens = closes + 0.4  # red candles (close < open)
    highs = opens + 0.5
    lows = closes - 0.5
    df = pd.DataFrame({"open": opens, "high": highs, "low": lows, "close": closes, "volume": 100.0}, index=idx)
    spec = validate_spec(
        _base_spec(
            entry=[{"block": "linreg_hook", "basis": "test", "period": 3, "require_red": True}],
            exit=[{"block": "ema_exit", "basis": "test", "ma_type": "sma", "period": 5, "relation": "above"}],
        )
    )
    ctx = engine.prepare_context(df, spec)
    assert ctx["entry_signals"]["long"].any()
    assert not ctx["entry_signals"]["long"][:3].any()
    with pytest.raises(SpecError, match="period"):
        validate_spec(_base_spec(entry=[{"block": "linreg_hook", "basis": "bad", "period": 1}]))


def test_event_defaults_and_validator_rejections():
    assert defaults.MULTI_DAY_LOW_LOOKBACK == 5
    assert defaults.FOMC_EXIT_TIME_ET == "13:00"
    with pytest.raises(SpecError, match="time_et"):
        validate_spec(_base_spec(exit=[{"block": "time_of_day_exit", "basis": "bad", "time_et": "25:99"}]))
    with pytest.raises(SpecError, match="rsi_below"):
        validate_spec(
            _base_spec(
                asset="VIXY",
                side="short",
                entry=[{"block": "vix_term_entry", "basis": "bad", "rsi_below": 120, "rsi_asset": "SPY", "vix_asset": "VIX", "vix3m_asset": "VIX3M"}],
            )
        )
    with pytest.raises(SpecError, match="lookbacks"):
        validate_spec(
            _base_spec(entry=[{"block": "fomc_entry", "basis": "bad", "avoid_high_lookbacks": [1]}])
        )
