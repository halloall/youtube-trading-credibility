"""Unit tests for the MACD triple-divergence detector and trade simulator (offline)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import backtest.macd_triple_divergence as mtd
from backtest.macd_triple_divergence import (
    CostParams,
    StrategyParams,
    TradeParams,
    compute_atr,
    detect_signals,
    ema_sma_seeded,
    macd_histogram,
    resample_5m,
    simulate_run,
)

UTC = "UTC"


def make_bars(
    n: int,
    *,
    opens: list[float] | None = None,
    highs: list[float] | None = None,
    lows: list[float] | None = None,
    closes: list[float] | None = None,
    start: str = "2024-01-01",
    freq: str = "4h",
) -> pd.DataFrame:
    idx = pd.date_range(start, periods=n, freq=freq, tz=UTC)
    close = np.array(closes if closes is not None else [100.0] * n, dtype=float)
    open_ = np.array(opens if opens is not None else close, dtype=float)
    high = np.array(highs if highs is not None else close + 1.0, dtype=float)
    low = np.array(lows if lows is not None else close - 1.0, dtype=float)
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": 1.0}, index=idx
    )


def manual_signal(
    *,
    side: str = "long",
    kind: str = "double",
    confirm_bar: int,
    entry_bar: int,
    chain_len: int = 2,
    trough_bar: int | None = None,
    prev_bar: int | None = None,
) -> dict:
    trough_bar = trough_bar if trough_bar is not None else max(0, confirm_bar - 2)
    prev_bar = prev_bar if prev_bar is not None else max(0, trough_bar - 1)
    return {
        "kind": kind,
        "side": side,
        "chain_len": chain_len,
        "trough_bar": trough_bar,
        "prev_bar": prev_bar,
        "trough_hist": -5.0 if side == "long" else 5.0,
        "prev_hist": -10.0 if side == "long" else 10.0,
        "trough_price": 95.0,
        "prev_price": 100.0,
        "confirm_bar": confirm_bar,
        "entry_bar": entry_bar,
    }


# ---------------------------------------------------------------------------
# Indicators and resampling
# ---------------------------------------------------------------------------


def test_ema_sma_seeded_known_values():
    out = ema_sma_seeded(np.array([1.0, 2.0, 3.0, 4.0]), 3)
    assert np.isnan(out[0]) and np.isnan(out[1])
    assert out[2] == pytest.approx(2.0)
    # alpha = 0.5: 0.5*4 + 0.5*2 = 3
    assert out[3] == pytest.approx(3.0)


def test_macd_histogram_warmup_and_formula():
    close = 100.0 * np.exp(np.linspace(0.0, 1.0, 120))
    hist = macd_histogram(close)
    # first valid histogram bar is slow + signal - 2 = 33
    assert np.isnan(hist[:33]).all()
    assert np.isfinite(hist[33:]).all()
    # accelerating series: MACD line above its signal early on
    assert hist[33] > 0

    macd = ema_sma_seeded(close, 12) - ema_sma_seeded(close, 26)
    sig = ema_sma_seeded(macd[25:], 9)
    assert hist[33:].tolist() == pytest.approx((macd[25:] - sig)[8:].tolist())


def test_compute_atr_simple_average():
    n = 20
    high = np.full(n, 102.0)
    low = np.full(n, 100.0)
    close = np.full(n, 101.0)
    atr = compute_atr(high, low, close, 14)
    assert np.isnan(atr[:13]).all()
    assert atr[13] == pytest.approx(2.0)
    assert atr[19] == pytest.approx(2.0)

    # gap up: bar 1 high 110, low 104, previous close 101 -> TR = 9
    high2 = high.copy()
    low2 = low.copy()
    high2[1], low2[1] = 110.0, 104.0
    atr2 = compute_atr(high2, low2, close, 2)
    assert atr2[1] == pytest.approx((2.0 + 9.0) / 2.0)
    assert atr2[2] == pytest.approx((9.0 + 2.0) / 2.0)


def test_resample_5m_utc_aligned_aggregation_and_no_fill():
    # 00:00..03:55 = 48 complete 5m bars -> one 4h bar at 00:00; then 4 bars at 04:00..04:15 -> partial 04:00 bar
    idx = pd.date_range("2024-01-01 00:00", periods=52, freq="5min", tz=UTC)
    base = np.arange(52, dtype=float) + 100.0
    df5 = pd.DataFrame(
        {
            "open": base,
            "high": base + 2.0,
            "low": base - 1.0,
            "close": base + 1.0,
            "volume": np.ones(52),
        },
        index=idx,
    )
    out, info = resample_5m(df5, "4h")
    assert len(out) == 2
    assert list(out.index) == [
        pd.Timestamp("2024-01-01 00:00", tz=UTC),
        pd.Timestamp("2024-01-01 04:00", tz=UTC),
    ]
    first = out.iloc[0]
    assert first["open"] == pytest.approx(100.0)
    assert first["high"] == pytest.approx(100.0 + 47 + 2.0)
    assert first["low"] == pytest.approx(100.0 - 1.0)
    assert first["close"] == pytest.approx(100.0 + 47 + 1.0)
    assert first["volume"] == pytest.approx(48.0)
    assert out.iloc[1]["open"] == pytest.approx(148.0)
    assert out.iloc[1]["volume"] == pytest.approx(4.0)
    assert info["bars"] == 2
    assert info["partial_buckets"] == 1

    # 15m: 3 bars per bucket, values aggregated
    out15, info15 = resample_5m(df5.iloc[:7], "15m")
    assert len(out15) == 3  # 00:00, 00:15, 00:30 (1 bar partial)
    assert out15.iloc[0]["open"] == pytest.approx(100.0)
    assert out15.iloc[0]["close"] == pytest.approx(102.0 + 1.0)
    assert out15.iloc[0]["volume"] == pytest.approx(3.0)
    assert info15["partial_buckets"] == 1

    # a bucket with no bars is not fabricated
    gap_idx = pd.DatetimeIndex(
        ["2024-01-01 00:05", "2024-01-01 04:05"], tz=UTC
    )
    gap = pd.DataFrame(
        {"open": [1.0, 2.0], "high": [2.0, 3.0], "low": [0.5, 1.5], "close": [1.5, 2.5], "volume": [1.0, 1.0]},
        index=gap_idx,
    )
    out_gap, info_gap = resample_5m(gap, "4h")
    assert list(out_gap.index) == [
        pd.Timestamp("2024-01-01 00:00", tz=UTC),
        pd.Timestamp("2024-01-01 04:00", tz=UTC),
    ]
    assert info_gap["partial_buckets"] == 2


def test_resample_5m_requires_known_timeframe():
    df5 = pd.DataFrame(
        {"open": [1.0], "high": [1.0], "low": [1.0], "close": [1.0], "volume": [1.0]},
        index=pd.DatetimeIndex(["2024-01-01 00:00"], tz=UTC),
    )
    with pytest.raises(ValueError):
        resample_5m(df5, "1h")


# ---------------------------------------------------------------------------
# Divergence detector (histogram injected for exact shape tests)
# ---------------------------------------------------------------------------


def _inject_hist(monkeypatch, hist: list[float]) -> None:
    monkeypatch.setattr(mtd, "macd_histogram", lambda *a, **k: np.array(hist, dtype=float))


def test_double_divergence_long_exact_timing(monkeypatch):
    hist = [-1, -3, -6, -9, -8, -6, -2, -4, -3, -2, -5, -4]
    lows = [99, 99, 99, 100, 98, 97, 96, 95, 97, 98, 96, 96]
    df = make_bars(
        len(hist),
        lows=lows,
        highs=[v + 2 for v in lows],
        closes=[v + 1 for v in lows],
    )
    _inject_hist(monkeypatch, hist)
    sigs = detect_signals(df)
    assert len(sigs) == 1
    s = sigs[0]
    assert s["side"] == "long" and s["kind"] == "double" and s["chain_len"] == 2
    assert s["prev_bar"] == 3 and s["trough_bar"] == 7
    assert s["prev_hist"] == pytest.approx(-9.0)
    assert s["trough_hist"] == pytest.approx(-4.0)
    assert s["prev_price"] == pytest.approx(100.0)
    assert s["trough_price"] == pytest.approx(95.0)  # swing low min(low[4..7])
    # first shortening bar after the trough is bar 8; confirmation is bar 9; entry bar 10
    assert s["confirm_bar"] == 9
    assert s["entry_bar"] == 10
    assert s["confirm_ts"] == df.index[9]
    assert s["entry_ts"] == df.index[10]


def test_triple_ignores_shallower_higher_low_trough(monkeypatch):
    # troughs: bar 3 (-12) -> bar 7 (-9, qualifies for double) -> bar 11 (-3, shallower
    # but higher price low: ignored) -> bar 13 (-5, qualifies vs bar 7 for triple)
    hist = [
        -2, -6, -9, -12, -10, -8, -7, -9, -7, -5, -2, -3, -1, -5, -3, -1, -4,
    ]
    lows = [99, 99, 99, 100, 98, 97, 96, 95, 100, 101, 102, 103, 95, 90, 96, 96, 96]
    df = make_bars(
        len(hist),
        lows=lows,
        highs=[v + 2 for v in lows],
        closes=[v + 1 for v in lows],
    )
    _inject_hist(monkeypatch, hist)
    sigs = detect_signals(df, StrategyParams())
    doubles = [s for s in sigs if s["kind"] == "double"]
    triples = [s for s in sigs if s["kind"] == "triple"]
    assert len(doubles) == 1
    assert doubles[0]["prev_bar"] == 3 and doubles[0]["trough_bar"] == 7
    assert doubles[0]["confirm_bar"] == 9 and doubles[0]["entry_bar"] == 10
    assert len(triples) == 1
    t = triples[0]
    assert t["chain_len"] == 3
    assert t["prev_bar"] == 7 and t["trough_bar"] == 13
    assert t["prev_hist"] == pytest.approx(-9.0)
    assert t["trough_hist"] == pytest.approx(-5.0)
    assert t["prev_price"] == pytest.approx(95.0)
    assert t["trough_price"] == pytest.approx(90.0)
    assert t["confirm_bar"] == 15 and t["entry_bar"] == 16

    # with the reset policy the ignored trough at bar 11 restarts the chain,
    # the deeper bar 13 trough then restarts it again, so no triple forms
    sigs_reset = detect_signals(df, StrategyParams(chain_policy="reset"))
    assert [s for s in sigs_reset if s["kind"] == "triple"] == []


def test_flat_shortening_bar_cancels_confirmation(monkeypatch):
    flat_hist = [-2, -5, -8, -10, -8, -7, -3, -4, -3, -3, -2, -1]
    lows = [99, 99, 99, 100, 98, 97, 96, 95, 97, 96, 95, 95]
    df = make_bars(len(flat_hist), lows=lows, highs=[v + 2 for v in lows], closes=[v + 1 for v in lows])
    _inject_hist(monkeypatch, flat_hist)
    # trough at 7 gives a double candidate; bar 9 is flat, so bar 10 is only the
    # first shortening bar again and no signal is confirmed
    assert detect_signals(df) == []

    conf_hist = [-2, -5, -8, -10, -8, -7, -3, -4, -3, -2, -1, -5]
    df2 = make_bars(len(conf_hist), lows=lows, highs=[v + 2 for v in lows], closes=[v + 1 for v in lows])
    _inject_hist(monkeypatch, conf_hist)
    sigs = detect_signals(df2)
    assert len(sigs) == 1
    s = sigs[0]
    assert s["kind"] == "double" and s["confirm_bar"] == 9 and s["entry_bar"] == 10


def test_zero_axis_crossing_resets_chain(monkeypatch):
    hist = [-2, -5, -8, -10, -8, -6, 1, 2, -1, -3, -5, -3, -1, -4]
    lows = [99, 99, 99, 100, 106, 105, 104, 103, 97, 96, 90, 95, 95, 95]
    df = make_bars(len(hist), lows=lows, highs=[v + 2 for v in lows], closes=[v + 1 for v in lows])
    _inject_hist(monkeypatch, hist)
    assert detect_signals(df, StrategyParams(zero_reset=True)) == []
    sigs = detect_signals(df, StrategyParams(zero_reset=False))
    assert len(sigs) == 1
    s = sigs[0]
    assert s["kind"] == "double" and s["confirm_bar"] == 12 and s["entry_bar"] == 13


def test_price_margin_and_depth_threshold_are_enforced(monkeypatch):
    hist = [-1, -3, -6, -9, -8, -6, -2, -4, -3, -2, -5, -4]
    # trough 2 price low 95 vs 100 is 5% lower; test a tighter margin that rejects it
    lows = [99, 99, 99, 100, 98, 97, 96, 95, 97, 98, 96, 96]
    df = make_bars(len(hist), lows=lows, highs=[v + 2 for v in lows], closes=[v + 1 for v in lows])
    _inject_hist(monkeypatch, hist)
    assert len(detect_signals(df, StrategyParams(price_eps=0.06))) == 0
    assert len(detect_signals(df, StrategyParams(depth_eps=0.60))) == 0  # 4 vs 9 is 55.6% shallower
    assert len(detect_signals(df, StrategyParams(depth_eps=0.50))) == 1


def test_short_peak_mirror(monkeypatch):
    # mirror of the long double test: peaks above zero, higher high, shallower peak
    hist = [1, 3, 6, 9, 8, 6, 2, 4, 3, 2, 5, 4]
    highs = [101, 101, 101, 100, 102, 103, 104, 105, 103, 102, 104, 104]
    lows = [v - 2 for v in highs]
    df = make_bars(len(hist), lows=lows, highs=highs, closes=[v - 1 for v in highs])
    _inject_hist(monkeypatch, hist)
    sigs = detect_signals(df)
    assert len(sigs) == 1
    s = sigs[0]
    assert s["side"] == "short" and s["kind"] == "double"
    assert s["prev_bar"] == 3 and s["trough_bar"] == 7
    assert s["prev_price"] == pytest.approx(100.0)
    assert s["trough_price"] == pytest.approx(105.0)  # swing high max(high[4..7])
    assert s["confirm_bar"] == 9 and s["entry_bar"] == 10


def test_triple_each_toggle(monkeypatch):
    # five linked troughs at bars 3 (-12), 7 (-9), 11 (-6), 15 (-4), 19 (-3);
    # default emits a triple on troughs 3, 4 and 5; toggle only on trough 3
    hist = [
        -2, -6, -9, -12, -10, -8, -7, -9, -7, -5,
        -2, -6, -4, -2, -1, -4, -2, -1, -0.2, -3,
        -2, -1, -4, -3,
    ]
    lows = [
        99, 99, 99, 100, 98, 97, 96, 95, 98, 97,
        96, 90, 97, 96, 95, 85, 96, 95, 94, 80,
        95, 95, 95, 95,
    ]
    df = make_bars(len(hist), lows=lows, highs=[v + 2 for v in lows], closes=[v + 1 for v in lows])
    _inject_hist(monkeypatch, hist)
    triples_default = [s for s in detect_signals(df) if s["kind"] == "triple"]
    triples_once = [
        s for s in detect_signals(df, StrategyParams(triple_each=False)) if s["kind"] == "triple"
    ]
    assert [s["trough_bar"] for s in triples_default] == [11, 15, 19]
    assert [s["confirm_bar"] for s in triples_default] == [13, 17, 21]
    assert [s["trough_bar"] for s in triples_once] == [11]


def test_confirmation_bar_new_price_low_keeps_signal_and_widens_stop(monkeypatch):
    hist = [-1, -3, -6, -9, -8, -6, -2, -4, -3, -2, -5, -4]
    # confirmation bar (bar 9) makes a new low (80) below the trough-bar low (95)
    lows = [99, 99, 99, 100, 98, 97, 96, 95, 97, 80, 96, 96]
    df = make_bars(len(hist), lows=lows, highs=[v + 25 for v in lows], closes=[v + 15 for v in lows])
    _inject_hist(monkeypatch, hist)
    sigs = detect_signals(df)
    assert len(sigs) == 1
    s = sigs[0]
    assert s["trough_price"] == pytest.approx(95.0)  # not changed by the confirmation bar
    assert s["confirm_bar"] == 9 and s["entry_bar"] == 10

    res = simulate_run(
        df,
        sigs,
        df.index[0],
        "4h",
        "conf_low",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    trade = res["trades"][0]
    assert trade["stop"] == pytest.approx(80.0)  # low of confirmation bar
    assert trade["entry_ref"] == pytest.approx(df["open"].iloc[10])
    assert abs(trade["entry_ref"] - trade["stop"]) > 10.0


def test_no_lookahead_prefix_invariance():
    moves = [(-0.12, 40), (0.05, 25), (-0.09, 40), (0.04, 25), (-0.06, 40), (0.12, 30)]
    vals: list[float] = []
    cur = 1000.0
    for ret, n_bars in moves:
        for i in range(1, n_bars + 1):
            vals.append(cur * (1.0 + ret) ** (i / n_bars))
        cur = vals[-1]
    close = np.array(vals)
    df = make_bars(
        len(close), closes=close, opens=close, highs=close * 1.002, lows=close * 0.998
    )
    params = StrategyParams(zero_reset=False)
    full = detect_signals(df, params)
    assert len(full) >= 1
    cut = 130  # after the first entry (bar 120) and before the second (bar 148)
    prefix = detect_signals(df.iloc[:cut], params)
    full_prefix = [s for s in full if s["entry_bar"] is not None and s["entry_bar"] < cut]
    assert len(prefix) == len(full_prefix) and len(prefix) >= 1
    for a, b in zip(prefix, full_prefix):
        assert a["kind"] == b["kind"] and a["side"] == b["side"]
        assert a["trough_bar"] == b["trough_bar"] and a["prev_bar"] == b["prev_bar"]
        assert a["confirm_bar"] == b["confirm_bar"] and a["entry_bar"] == b["entry_bar"]
        assert a["trough_hist"] == pytest.approx(b["trough_hist"])
        assert a["trough_price"] == pytest.approx(b["trough_price"])
    assert len(full) > len(full_prefix)


# ---------------------------------------------------------------------------
# Trade simulation and metrics
# ---------------------------------------------------------------------------


def long_win_frame() -> pd.DataFrame:
    # bars 0-1 flat; bar 2 = confirmation (low 90 = stop); bar 3 = entry open 100;
    # bar 4 hits the 1.1R target 111
    opens = [100, 100, 100, 100, 101, 112, 112, 112, 112, 112]
    highs = [101, 101, 101, 102, 115, 113, 113, 113, 113, 113]
    lows = [99, 99, 90, 99, 100, 111, 111, 111, 111, 111]
    closes = [100, 100, 100, 101, 112, 112, 112, 112, 112, 112]
    return make_bars(10, opens=opens, highs=highs, lows=lows, closes=closes)


def test_fixed_notional_long_target_no_costs():
    df = long_win_frame()
    sig = manual_signal(confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "long_win_nocost",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    m = res["metrics"]
    trade = res["trades"][0]
    assert trade["entry_ref"] == pytest.approx(100.0)
    assert trade["entry"] == pytest.approx(100.0)
    assert trade["stop"] == pytest.approx(90.0)
    assert trade["target"] == pytest.approx(111.0)
    assert trade["exit"] == pytest.approx(111.0)
    assert trade["exit_reason"] == "take_profit"
    assert trade["exit_ts"] == df.index[4].isoformat()
    assert trade["pnl"] == pytest.approx(0.11)
    assert trade["r_multiple"] == pytest.approx(1.1)
    assert trade["won"] is True
    assert m["signals_total"] == 1 and m["signals_double"] == 1 and m["signals_triple"] == 0
    assert m["trades_total"] == 1
    assert m["win_rate"] == pytest.approx(1.0)
    assert m["profit_factor"] is None and m["wins"] == 1  # infinite (no losers)
    assert m["total_return"] == pytest.approx(0.11)
    assert m["max_drawdown"] == pytest.approx(0.0)
    assert m["exposure"] == pytest.approx(2 / 10)
    assert m["avg_win_account_pct"] == pytest.approx(11.0)
    assert m["avg_win_R"] == pytest.approx(1.1)


def test_costs_fee_and_slippage_long_target():
    df = long_win_frame()
    sig = manual_signal(confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "long_win_costs",
        costs=CostParams(enabled=True, fee_rate=0.0005, tick_size=0.01, slippage_ticks=1),
        trade=TradeParams(sizing="fixed_notional"),
    )
    trade = res["trades"][0]
    size = 1.0 / 100.01
    entry_fill = 100.01
    exit_fill = 111.0 - 0.01
    fees = 0.0005 * size * entry_fill + 0.0005 * size * exit_fill
    expected_pnl = size * (exit_fill - entry_fill) - fees
    assert trade["entry"] == pytest.approx(entry_fill)
    assert trade["exit"] == pytest.approx(exit_fill)
    assert trade["fees"] == pytest.approx(fees)
    assert trade["pnl"] == pytest.approx(expected_pnl)
    assert trade["won"] is True
    assert res["metrics"]["total_return"] == pytest.approx(expected_pnl)


def test_short_stop_loss_mirror():
    # short: confirmation bar high 110 = stop; entry open 100; bar 4 runs to 112
    opens = [100, 100, 100, 100, 101, 101, 101, 101, 101, 101]
    highs = [101, 101, 110, 101, 112, 101, 101, 101, 101, 101]
    lows = [99, 99, 99, 99, 98, 99, 99, 99, 99, 99]
    closes = [100, 100, 100, 100, 100, 100, 100, 100, 100, 100]
    df = make_bars(10, opens=opens, highs=highs, lows=lows, closes=closes)
    sig = manual_signal(side="short", confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "short_loss",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    trade = res["trades"][0]
    assert trade["stop"] == pytest.approx(110.0)
    assert trade["target"] == pytest.approx(89.0)
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit"] == pytest.approx(110.0)
    assert trade["won"] is False
    assert trade["pnl"] == pytest.approx(-0.10)
    assert res["metrics"]["profit_factor"] == pytest.approx(0.0)
    assert res["metrics"]["avg_loss_account_pct"] == pytest.approx(-10.0)


def test_stop_first_when_both_stop_and_target_in_same_bar():
    opens = [100, 100, 100, 100, 100, 100, 100, 100, 100, 100]
    highs = [101, 101, 101, 102, 120, 101, 101, 101, 101, 101]
    lows = [99, 99, 90, 99, 85, 99, 99, 99, 99, 99]
    closes = [100, 100, 100, 101, 115, 100, 100, 100, 100, 100]
    df = make_bars(10, opens=opens, highs=highs, lows=lows, closes=closes)
    sig = manual_signal(confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "both_hit",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    trade = res["trades"][0]
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit"] == pytest.approx(90.0)
    assert trade["won"] is False


def test_gap_through_stop_fills_at_open():
    opens = [100, 100, 100, 100, 85, 100, 100, 100, 100, 100]
    highs = [101, 101, 101, 102, 90, 101, 101, 101, 101, 101]
    lows = [99, 99, 90, 99, 84, 99, 99, 99, 99, 99]
    closes = [100, 100, 100, 101, 88, 100, 100, 100, 100, 100]
    df = make_bars(10, opens=opens, highs=highs, lows=lows, closes=closes)
    sig = manual_signal(confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "gap_stop",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    trade = res["trades"][0]
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit"] == pytest.approx(85.0)  # open, not the 90 stop


def test_end_of_data_close_and_exposure():
    # flat market: neither 90 stop nor 111 target is hit; close at last bar close 105
    n = 8
    df = make_bars(
        n,
        opens=[100] * n,
        highs=[106] * n,
        lows=[99] * n,
        closes=[100, 100, 100, 101, 103, 104, 105, 105],
    )
    df.iloc[2, df.columns.get_loc("low")] = 90.0
    sig = manual_signal(confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "eod",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    trade = res["trades"][0]
    assert trade["exit_reason"] == "end_of_data"
    assert trade["exit"] == pytest.approx(105.0)
    assert trade["exit_ts"] == df.index[-1].isoformat()
    assert trade["bars_held"] == n - 3
    assert res["metrics"]["exposure"] == pytest.approx((n - 3) / n)


def test_risk_sizing_one_percent_and_leverage_cap():
    # stop 2% below entry: 1% risk gives 50% notional (no cap)
    opens = [100, 100, 100, 100, 101, 106, 106, 106, 106, 106]
    highs = [101, 101, 101, 102, 105, 107, 107, 107, 107, 107]
    lows = [99, 99, 98, 99, 100, 105, 105, 105, 105, 105]
    closes = [100, 100, 100, 101, 104, 106, 106, 106, 106, 106]
    df = make_bars(10, opens=opens, highs=highs, lows=lows, closes=closes)
    sig = manual_signal(confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "risk_2pct_stop",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="risk_1pct", risk_pct=0.01, max_leverage=1.0),
    )
    trade = res["trades"][0]
    assert trade["stop"] == pytest.approx(98.0)
    assert trade["size"] == pytest.approx(0.005)
    assert trade["notional_entry"] == pytest.approx(0.5)
    assert trade["risk_dollars"] == pytest.approx(0.01)
    assert trade["target"] == pytest.approx(102.2)
    assert trade["pnl"] == pytest.approx(0.011)
    assert trade["r_multiple"] == pytest.approx(1.1)

    # stop only 0.5% below entry: 1% risk would need 2x notional -> capped at 1x
    opens2 = [100, 100, 100, 100, 100.2, 106, 106, 106, 106, 106]
    highs2 = [101, 101, 101, 102, 102, 107, 107, 107, 107, 107]
    lows2 = [99, 99, 99.5, 99.8, 100, 105, 105, 105, 105, 105]
    df2 = make_bars(10, opens=opens2, highs=highs2, lows=lows2, closes=[100, 100, 100, 101, 101.5, 106, 106, 106, 106, 106])
    res2 = simulate_run(
        df2,
        [sig],
        df2.index[0],
        "4h",
        "risk_cap",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="risk_1pct", risk_pct=0.01, max_leverage=1.0),
    )
    trade2 = res2["trades"][0]
    assert trade2["stop"] == pytest.approx(99.5)
    assert trade2["notional_entry"] == pytest.approx(1.0)
    assert trade2["size"] == pytest.approx(0.01)
    assert trade2["target"] == pytest.approx(100.55)
    assert trade2["pnl"] == pytest.approx(0.0055)
    assert trade2["r_multiple"] == pytest.approx(1.1)


def test_one_position_at_a_time_and_invalid_stop_skip():
    # sig1 enters at bar 3 and exits at bar 4 (target); sig2 enters at bar 4 -> skipped;
    # sig3 enters at bar 7 after the first trade is closed -> traded
    opens = [100] * 10
    highs = [101, 101, 101, 102, 115, 101, 101, 102, 115, 101]
    lows = [99, 99, 90, 99, 100, 99, 99, 90, 100, 99]
    closes = [100, 100, 100, 101, 112, 100, 100, 101, 112, 100]
    df = make_bars(10, opens=opens, highs=highs, lows=lows, closes=closes)
    # confirm bar 2, entry 3; confirm bar 3, entry 4 (overlaps exit bar 4);
    # confirm bar 6, entry 7 (free at bar 7 open)
    sigs = [
        manual_signal(confirm_bar=2, entry_bar=3),
        manual_signal(confirm_bar=3, entry_bar=4),
        manual_signal(confirm_bar=6, entry_bar=7),
    ]
    res = simulate_run(
        df,
        sigs,
        df.index[0],
        "4h",
        "one_pos",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    m = res["metrics"]
    assert m["signals_total"] == 3
    assert m["trades_total"] == 2
    assert m["skipped_position_open"] == 1
    assert [t["signal_entry_ts"] for t in res["trades"]] == [
        df.index[3].isoformat(),
        df.index[7].isoformat(),
    ]

    # invalid stop: entry bar opens below the confirmation-bar low
    opens_bad = [100] * 10
    opens_bad[3] = 85.0
    df_bad = make_bars(10, opens=opens_bad, highs=[101] * 10, lows=[99, 99, 90, 84, 99, 99, 99, 99, 99, 99], closes=[100] * 10)
    res_bad = simulate_run(
        df_bad,
        [manual_signal(confirm_bar=2, entry_bar=3)],
        df_bad.index[0],
        "4h",
        "bad_stop",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    mb = res_bad["metrics"]
    assert mb["signals_total"] == 1 and mb["trades_total"] == 0
    assert mb["skipped_invalid_stop"] == 1


def test_atr_stop_variant():
    n = 22
    opens = [100.0] * n
    highs = [101.0] * n
    lows = [99.0] * n
    closes = [100.0] * n
    # confirmation bar 16 has low 90; ATR(14) = 2.0 everywhere from bar 13
    lows[16] = 90.0
    highs[17] = 102.0
    highs[18] = 130.0
    df = make_bars(n, opens=opens, highs=highs, lows=lows, closes=closes)
    sig = manual_signal(confirm_bar=16, entry_bar=17, trough_bar=15, prev_bar=14)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "atr_stop",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional", stop_atr_mult=1.0, atr_period=14),
    )
    trade = res["trades"][0]
    # ATR at bar 16 includes the confirmation bar itself: 13 bars of TR=2 and TR=11
    expected_atr = (13 * 2.0 + 11.0) / 14.0
    assert trade["stop"] == pytest.approx(90.0 - expected_atr)
    assert trade["target"] == pytest.approx(100.0 + 1.1 * (100.0 - trade["stop"]))
    assert trade["exit_reason"] == "take_profit"


def test_trailing_stop_variant():
    # long: stop 90, entry 100, R=10. Bar 3 high 112, bar 4 high 120 -> trail for bar 5 = 110.
    # Bar 5 low 105 hits the trailing stop at 110 (initial stop was 90).
    opens = [100, 100, 100, 100, 101, 111, 112, 100, 100, 100]
    highs = [101, 101, 101, 102, 112, 120, 115, 101, 101, 101]
    lows = [99, 99, 90, 99, 100, 105, 105, 99, 99, 99]
    closes = [100, 100, 100, 101, 111, 115, 108, 100, 100, 100]
    df = make_bars(10, opens=opens, highs=highs, lows=lows, closes=closes)
    sig = manual_signal(confirm_bar=2, entry_bar=3)
    res = simulate_run(
        df,
        [sig],
        df.index[0],
        "4h",
        "trailing",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional", exit_mode="trailing", trailing_r=1.0),
    )
    trade = res["trades"][0]
    assert trade["target"] is None
    assert trade["exit_reason"] == "trailing_stop"
    # bar 4 high 112 -> stop 102 for bar 5; bar 5 high 120 -> stop 110 for bar 6;
    # bar 6 low 105 hits that 110 stop
    assert trade["exit"] == pytest.approx(110.0)
    assert trade["exit_ts"] == df.index[6].isoformat()
    assert trade["won"] is True


def test_signal_without_next_bar_and_window_filter():
    df = long_win_frame()
    sig_last = manual_signal(confirm_bar=9, entry_bar=10)
    res = simulate_run(
        df,
        [sig_last],
        df.index[0],
        "4h",
        "no_next",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    m = res["metrics"]
    assert m["signals_total"] == 0 and m["signals_no_next_bar"] == 1 and m["trades_total"] == 0
    assert m["total_return"] == pytest.approx(0.0)

    # entry before window start is excluded; entry at/after start is included
    sig_early = manual_signal(confirm_bar=2, entry_bar=3)
    res2 = simulate_run(
        df,
        [sig_early],
        df.index[5],
        "4h",
        "window",
        costs=CostParams(enabled=False),
        trade=TradeParams(sizing="fixed_notional"),
    )
    assert res2["metrics"]["signals_total"] == 0 and res2["metrics"]["trades_total"] == 0
