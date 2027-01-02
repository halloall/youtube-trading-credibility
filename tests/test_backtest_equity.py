"""Offline tests for the stock/ETF equity backtest path (daily and 1-hour)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from backtest.equity import (
    DEFAULT_SHORT_BORROW_RATE_ANNUAL,
    EquityBacktestError,
    MissingEquityBarsError,
    equity_1h_coverage,
    equity_symbols,
    load_equity_bars,
    run_equity_analysis,
    run_equity_backtest,
    summarize_equity_result,
)
from backtest.spec import SpecError, validate_spec

ROOT = Path(__file__).resolve().parents[1]
DONE_SPEC = ROOT / "specs" / "d214beb0af74c2c3.yaml"
PASS1_NEW_SYMBOLS = ["AAPL", "ES", "GLD", "MLM", "TLT", "TSLA", "USO", "VIXY"]
PASS2_NEW_SYMBOLS = [
    "ALL", "AMD", "AMZN", "ANET", "ARM", "BALL", "CB", "CBOE", "CME",
    "COIN", "DIA", "ETR", "GOOGL", "GS", "IBKR", "IEX", "LH", "MAR",
    "META", "MRVL", "MSFT", "MU", "NFLX", "NVDA", "PLTR", "PM", "RKLB",
    "RL", "SHOP", "SPCX", "TSM", "XYZ",
]


def _df(bars: list[tuple[float, float, float, float]], freq: str = "D") -> pd.DataFrame:
    idx = pd.date_range("2024-01-01", periods=len(bars), freq=freq, tz="UTC")
    return pd.DataFrame(
        {
            "open": [b[0] for b in bars],
            "high": [b[1] for b in bars],
            "low": [b[2] for b in bars],
            "close": [b[3] for b in bars],
            "volume": [100.0] * len(bars),
        },
        index=idx,
    )


def _spec(**overrides) -> dict:
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic equity test",
        "status": "ready",
        "asset": "TEST",
        "venue": "yahoo",
        "timeframe": "1d",
        "rule_source": "mixed",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "always"}],
        "exit": [],
        "stop": {"block": "signal_bar_extreme"},
        "target": {"block": "none"},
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
        if isinstance(value, dict) and isinstance(spec.get(key), dict):
            spec[key] = {**spec[key], **value}
        else:
            spec[key] = value
    for field in ("stop", "target"):
        if "basis" not in spec[field]:
            spec[field] = {**spec[field], "basis": "synthetic test basis"}
    for field in ("entry", "exit"):
        spec[field] = [
            {**b, "basis": b.get("basis", "synthetic test basis")}
            for b in spec[field]
        ]
    return spec


def test_equity_long_daily_known_answer_and_cost_views():
    bars = [
        (100.0, 101.0, 99.0, 100.0),    # signal bar; long stop = 99
        (100.0, 102.0, 99.5, 101.5),    # entry 100; 1R target 101 hit, high 102
    ]
    spec = _spec(
        side="long",
        target={
            "block": "r_ladder",
            "breakeven_after_first": False,
            "legs": [{"r_multiple": 1.0, "fraction": 1.0}],
        },
    )
    result = run_equity_analysis(_df(bars), spec, random_runs=5, seed=1)
    assert result["symbol"] == "TEST" and result["side"] == "long"
    assert result["short_borrow_rate_annual"] == pytest.approx(DEFAULT_SHORT_BORROW_RATE_ANNUAL)
    assert result["cash_yield_annual"] == 0.0
    assert result["low_cost_bps_side"] == 2.0

    # 10 shares (1% of 1000 = $10 risk, $1 stop distance); entry 100, exit 101.
    # 5 bp per side: fees 0.5 + 0.505 = 1.005 -> pnl 8.995.
    hi = result["scenarios"]["5"]
    lo = result["scenarios"]["2"]
    assert hi["metrics"]["trades"] == 1
    assert lo["metrics"]["trades"] == 1
    th = hi["trades"][0]
    tl = lo["trades"][0]
    assert th["side"] == "long"
    assert th["entry"] == pytest.approx(100.0)
    assert th["exit"] == pytest.approx(101.0)
    assert th["exit_reason"] == "target_1"
    assert th["borrow_cost"] == pytest.approx(0.0)
    assert th["fees"] == pytest.approx(1.005)
    assert th["pnl"] == pytest.approx(8.995)
    assert tl["borrow_cost"] == pytest.approx(0.0)
    assert tl["fees"] == pytest.approx(0.402)
    assert tl["pnl"] == pytest.approx(9.598)
    assert tl["pnl"] > th["pnl"]
    # One winning trade and no losers: profit factor is infinite (None).
    assert hi["metrics"]["profit_factor"] is None
    assert hi["metrics"]["expectancy_account_pct"] == pytest.approx(0.8995)
    # Buy-and-hold: buy 100 at first open, mark 101.5 at last close, same fee model.
    assert hi["benchmark"]["total_return"] == pytest.approx(0.01342, abs=0.001)
    assert hi["random_control"]["runs"] == 5
    rows = summarize_equity_result(result)
    assert [r["cost_bps_side"] for r in rows] == [5.0, 2.0]
    assert rows[0]["trades"] == 1 and rows[0]["avg_trade_return_pct"] == pytest.approx(0.8995)


def test_equity_short_pays_borrow_cost_by_rate():
    # Rising market with highs below the short stop (101) so the short holds
    # exactly to the time exit at the close of bar 6.
    bars = [
        (100.0, 101.0, 99.0, 100.0),    # signal bar; short stop = 101
        (100.0, 100.4, 99.0, 99.2),     # entry short at open 100
        (99.2, 100.3, 98.8, 99.0),
        (99.0, 100.2, 98.6, 99.5),
        (99.5, 100.5, 99.0, 100.0),
        (100.0, 100.7, 99.4, 100.2),
        (100.2, 100.9, 99.8, 100.5),    # time_exit at this close (bars=5)
    ]
    spec = _spec(
        side="short",
        exit=[{"block": "time_exit", "bars": 5}],
    )
    df = _df(bars)
    no_borrow = run_equity_analysis(
        df, spec, short_borrow_rate_annual=0.0, random_runs=5, seed=1
    )
    with_borrow = run_equity_analysis(
        df, spec, short_borrow_rate_annual=0.10, random_runs=5, seed=1
    )
    default_borrow = run_equity_analysis(
        df, spec, random_runs=5, seed=1
    )
    assert default_borrow["short_borrow_rate_annual"] == pytest.approx(
        DEFAULT_SHORT_BORROW_RATE_ANNUAL
    )
    for result in (no_borrow, with_borrow, default_borrow):
        assert result["scenarios"]["5"]["metrics"]["trades"] == 1
        assert result["scenarios"]["5"]["trades"][0]["side"] == "short"
    th0 = no_borrow["scenarios"]["5"]["trades"][0]
    th1 = with_borrow["scenarios"]["5"]["trades"][0]
    thd = default_borrow["scenarios"]["5"]["trades"][0]
    assert th0["borrow_cost"] == pytest.approx(0.0)
    assert th1["exit_reason"] == "time_exit"
    assert th1["borrow_cost"] > 0.0
    assert thd["borrow_cost"] > 0.0
    assert th1["borrow_cost"] > thd["borrow_cost"] > 0.0
    expected = 0.10 * th1["notional_entry"] * th1["bars_held"] / 365.25
    expected_default = (
        DEFAULT_SHORT_BORROW_RATE_ANNUAL * thd["notional_entry"] * thd["bars_held"] / 365.25
    )
    assert th1["borrow_cost"] == pytest.approx(expected)
    assert thd["borrow_cost"] == pytest.approx(expected_default)
    assert th0["pnl"] - th1["pnl"] == pytest.approx(th1["borrow_cost"])
    assert th0["pnl"] - thd["pnl"] == pytest.approx(thd["borrow_cost"])
    assert no_borrow["scenarios"]["5"]["total_borrow_cost"] == pytest.approx(0.0)
    assert with_borrow["scenarios"]["5"]["total_borrow_cost"] == pytest.approx(th1["borrow_cost"])
    # 2 bp view uses the same borrow cost; only commission changes.
    th1_low = with_borrow["scenarios"]["2"]["trades"][0]
    assert th1_low["borrow_cost"] == pytest.approx(th1["borrow_cost"])
    assert th1_low["pnl"] > th1["pnl"]
    # A long trade on the same bars never pays borrow.
    long_spec = _spec(side="long", exit=[{"block": "time_exit", "bars": 5}])
    long_res = run_equity_analysis(df, long_spec, short_borrow_rate_annual=0.10, random_runs=5, seed=1)
    long_t = long_res["scenarios"]["5"]["trades"][0]
    assert long_t["side"] == "long"
    assert long_t["borrow_cost"] == pytest.approx(0.0)


def test_equity_borrow_rate_configurable_in_spec_and_validated():
    spec = _spec(
        side="short",
        exit=[{"block": "time_exit", "bars": 1}],
        costs={"short_borrow_rate_annual": 0.25},
    )
    validated = validate_spec(spec)
    assert validated["costs"]["short_borrow_rate_annual"] == pytest.approx(0.25)
    bad = _spec(costs={"short_borrow_rate_annual": -0.01})
    with pytest.raises(SpecError, match="short_borrow_rate_annual"):
        validate_spec(bad)
    bars = [(100.0, 101.0, 99.0, 100.0), (100.0, 100.5, 99.5, 100.2), (100.2, 100.6, 99.8, 100.1)]
    res = run_equity_analysis(_df(bars), spec, random_runs=3, seed=1)
    assert res["short_borrow_rate_annual"] == pytest.approx(0.25)
    with pytest.raises(EquityBacktestError, match="non-negative"):
        run_equity_analysis(_df(bars), spec, short_borrow_rate_annual=-0.1, random_runs=1)


def test_equity_one_hour_real_data_and_missing_symbols():
    coverage = equity_1h_coverage(ROOT)
    new_symbols = PASS1_NEW_SYMBOLS + PASS2_NEW_SYMBOLS
    assert len(new_symbols) == 40
    assert "CL" in coverage["excluded_non_equity"]
    assert "NQ" in coverage["excluded_non_equity"]
    for symbol in ["IWM", "QQQ", "SPY"] + new_symbols:
        assert symbol in coverage["available"]
        assert symbol not in coverage["missing"]
    assert "JPM" not in coverage["missing"] and "KO" not in coverage["missing"]
    assert "AAPL" not in coverage["missing"] and "AMZN" not in coverage["missing"]
    # 18 symbols fail strict 1h validation (split mismatch or source gaps), CL
    # 1h is WTI futures, not Colgate-Palmolive stock, the 2027-01-01 data pass
    # added 18 daily symbols without 1h equity files (11 sector ETFs and DJI, ES=F,
    # FTSE, NDX, RUT, SPX, TNX), and the 2027-01-02 order-block daily pass added
    # NET, SAP, SNOW, TEAM and ZS without 1h equity files; all other daily equity
    # symbols load.
    assert coverage["missing_count"] == 42
    assert coverage["missing_count"] == coverage["daily_equity_count"] - len(coverage["available"])
    assert set(coverage["missing"]) == {
        "ANT", "BF-B", "BNY", "BRK-B", "CCEP", "CL", "CMCSA", "FERG", "IP",
        "MDLN", "MDT", "NBIS", "NET", "PDD", "RJF", "ROIV", "SAP", "SNOW", "SNDK",
        "SPGI", "SW", "TEAM", "TT", "ZS",
        "DJI", "ES=F", "FTSE", "NDX", "RUT", "SPX", "TNX",
        "XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY",
    }

    # QQQ and SPY 1-hour files were built from stored 5m/1m files by
    # marketdb.resample_intraday; they load with the same schema as IWM.
    for sym, n_bars in (("QQQ", 1746), ("SPY", 16498)):
        built_bars, built_meta = load_equity_bars(sym, "1h", ROOT)
        assert len(built_bars) == n_bars
        assert str(built_bars.index.tz) == "UTC"
        assert list(built_bars.columns) == ["open", "high", "low", "close", "volume"]
        assert built_meta["source_path"] == f"data/intraday/interval=1h/symbol={sym}/part.parquet"

    bars, meta = load_equity_bars("IWM", "1h", ROOT)
    assert len(bars) == 5084
    assert str(bars.index.tz) == "UTC"
    assert bars.index[0].isoformat() == "2024-02-01T14:30:00+00:00"
    assert list(bars.columns) == ["open", "high", "low", "close", "volume"]
    assert meta["timeframe"] == "1h"
    assert meta["source_path"] == "data/intraday/interval=1h/symbol=IWM/part.parquet"
    assert "stored 1-hour" in meta["resampling"]

    # Newly fetched 1-hour equity/ETF files share the same loader schema.
    new_bars, new_meta = load_equity_bars("AAPL", "1h", ROOT)
    assert len(new_bars) == 3492
    assert str(new_bars.index.tz) == "UTC"
    assert new_bars.index[0].isoformat() == "2024-12-31T14:30:00+00:00"
    assert new_meta["source_path"] == "data/intraday/interval=1h/symbol=AAPL/part.parquet"
    short_history = {
        "XYZ": ("2025-01-21T14:30:00+00:00", 3400, 3420),
        "SPCX": ("2026-06-15T13:30:00+00:00", 950, 970),
    }
    for symbol in new_symbols:
        bars_sym, meta_sym = load_equity_bars(symbol, "1h", ROOT)
        if symbol in short_history:
            expected_first, low, high = short_history[symbol]
            assert bars_sym.index[0].isoformat() == expected_first
            assert low <= len(bars_sym) <= high
        elif symbol in PASS1_NEW_SYMBOLS:
            assert len(bars_sym) == 3492
            assert bars_sym.index[0].isoformat() == "2024-12-31T14:30:00+00:00"
        else:
            assert bars_sym.index[0].isoformat() == "2024-12-31T14:30:00+00:00"
            assert 3400 <= len(bars_sym) <= 3492
        assert meta_sym["timeframe"] == "1h"

    jpm_bars, _ = load_equity_bars("JPM", "1h", ROOT)
    assert len(jpm_bars) > 3000
    with pytest.raises(MissingEquityBarsError, match="no stored 1-hour bars"):
        load_equity_bars("SNDK", "1h", ROOT)
    with pytest.raises(MissingEquityBarsError, match="not a stock"):
        load_equity_bars("CL", "1h", ROOT)
    daily = equity_symbols(ROOT, "1d")
    assert "AAPL" in daily and "IWM" in daily and "BTC-USD" not in daily and "VIX" not in daily

    # Run a real 1-hour case with the default 3% borrow rate on IWM bars.
    sample = bars.iloc[:300]
    spec = _spec(
        asset="IWM",
        venue="nasdaq_intraday",
        timeframe="1h",
        side="short",
        exit=[{"block": "time_exit", "bars": 2}],
    )
    res = run_equity_analysis(sample, spec, meta, random_runs=5, seed=1)
    assert res["timeframe"] == "1h" and res["short_borrow_rate_annual"] == pytest.approx(0.03)
    sc = res["scenarios"]["5"]
    assert sc["metrics"]["trades"] > 0
    assert sc["total_borrow_cost"] > 0.0
    t = sc["trades"][0]
    assert t["side"] == "short"
    expected = 0.03 * t["notional_entry"] * t["bars_held"] / (24.0 * 365.25)
    assert t["borrow_cost"] == pytest.approx(expected)
    assert t["hold_hours"] == pytest.approx(float(t["bars_held"]))
    assert sc["metrics"]["avg_hold_bars"] == pytest.approx(2.0, abs=0.2)


def test_equity_done_spec_end_to_end_on_one_hour_bars():
    result = run_equity_backtest(DONE_SPEC, ROOT, random_runs=5, seed=1)
    assert result["claim_id"] == "d214beb0af74c2c3"
    assert result["symbol"] == "IWM" and result["timeframe"] == "1h" and result["side"] == "short"
    assert result["short_borrow_rate_annual"] == pytest.approx(0.03)
    assert result["data"]["source_path"] == "data/intraday/interval=1h/symbol=IWM/part.parquet"
    hi = result["scenarios"]["5"]
    lo = result["scenarios"]["2"]
    assert hi["metrics"]["trades"] == 470 and lo["metrics"]["trades"] == 470
    assert hi["total_borrow_cost"] > 0.0 and lo["total_borrow_cost"] > 0.0
    # Slightly higher fees at 5 bp leave slightly smaller later positions.
    assert 0.5 * lo["total_borrow_cost"] < hi["total_borrow_cost"] < 1.2 * lo["total_borrow_cost"]
    assert lo["metrics"]["profit_factor"] > hi["metrics"]["profit_factor"]
    assert "total_return" in hi["benchmark"]
    assert hi["random_control"]["runs"] == 5
    assert hi["random_control"]["total_return"]["percentile"] is not None
    rows = summarize_equity_result(result)
    assert len(rows) == 2
    assert rows[0]["cost_bps_side"] == 5.0 and rows[1]["cost_bps_side"] == 2.0
    assert rows[0]["benchmark_total_return"] == pytest.approx(hi["benchmark"]["total_return"])
