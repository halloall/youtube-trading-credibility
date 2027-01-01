"""Tests for the general rearm block (source noise-band rule)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from backtest import engine
from backtest.spec import SpecError, validate_spec

BASIS = "synthetic rearm test basis"


def _spec(rearm=None, entry=None):
    spec = {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic rearm test",
        "status": "ready",
        "rule_source": "mixed",
        "asset": "NQ",
        "venue": "nasdaq_intraday",
        "timeframe": "5m",
        "data": {"start": "2024-02-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": entry
        or [
            {"block": "noise_band", "sessions": 14, "relation": "above_upper", "basis": BASIS},
        ],
        "exit": [{"block": "time_exit", "bars": 1, "execution": "close", "basis": BASIS}],
        "stop": {"block": "none", "basis": BASIS},
        "target": {"block": "none", "basis": BASIS},
        "sizing": {
            "mode": "fixed_risk",
            "risk_pct": 1.0,
            "initial_equity": 1000.0,
            "leverage_mode": "no_leverage",
            "max_leverage": 1.0,
        },
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.25, "tick_value": 5.0},
        "notes": [],
    }
    if rearm is not None:
        spec["rearm"] = rearm
    return spec


def _full_day(close=101.0, open_first=100.0, n=78):
    bars = []
    for i in range(n):
        op = open_first if i == 0 else close
        cl = close
        hi = max(op, cl) + 0.1
        lo = min(op, cl) - 0.1
        bars.append((op, hi, lo, cl, 100.0))
    return bars


def _daily_intraday_frame(today_closes):
    dates = list(pd.bdate_range("2024-02-01", periods=16))
    rows = []
    for date in dates[:15]:
        day = pd.Timestamp(date, tz="UTC")
        for i, (o, h, l, c, v) in enumerate(_full_day()):
            ts = day + pd.Timedelta(hours=14, minutes=30) + pd.Timedelta(minutes=5 * i)
            rows.append((ts, o, h, l, c, v))
    last = pd.Timestamp(dates[15], tz="UTC")
    closes = list(today_closes) + [100.0] * (78 - len(today_closes))
    prev = 100.0
    for i, cl in enumerate(closes):
        op = 100.0 if i == 0 else prev
        hi = max(op, cl) + 0.1
        lo = min(op, cl) - 0.1
        ts = last + pd.Timedelta(hours=14, minutes=30) + pd.Timedelta(minutes=5 * i)
        rows.append((ts, op, hi, lo, cl, 100.0))
        prev = cl
    df = pd.DataFrame(rows, columns=["timestamp", "open", "high", "low", "close", "volume"])
    return df.set_index(pd.DatetimeIndex(df["timestamp"]))


def test_rearm_validation_requires_noise_band_and_boolean_reset():
    valid = validate_spec(_spec(rearm={"trigger": "noise_band_inside", "reset_on_new_session": True}))
    assert valid["rearm"]["trigger"] == "noise_band_inside"
    with pytest.raises(SpecError, match="rearm.trigger"):
        validate_spec(_spec(rearm={"trigger": "always"}))
    with pytest.raises(SpecError, match="reset_on_new_session"):
        validate_spec(_spec(rearm={"trigger": "noise_band_inside", "reset_on_new_session": "yes"}))
    with pytest.raises(SpecError, match="noise_band"):
        validate_spec(
            _spec(
                rearm={"trigger": "noise_band_inside"},
                entry=[{"block": "always", "basis": BASIS}],
            )
        )


def test_rearm_blocks_reentry_until_inside_close_then_rearms():
    # Today: signal bar 1 -> entry bar 2 -> time exit bar 3 (outside band).
    # Old engine re-enters on the bar-3 close signal at bar 4 open.
    # New rule blocks that re-entry until the bar-4 close inside the band rearms.
    # Signal on bar 5 is allowed again and enters at bar 6 open.
    closes = [100.0, 103.0, 103.0, 103.0, 100.0, 103.0, 103.0, 100.0]
    df = _daily_intraday_frame(closes)
    base = _spec()
    old = engine.simulate_context(engine.prepare_context(df, base), 0, len(df))
    new_spec = _spec(rearm={"trigger": "noise_band_inside", "reset_on_new_session": True})
    ctx = engine.prepare_context(df, new_spec)
    new = engine.simulate_context(ctx, 0, len(df))
    assert len(old["trades"]) == 3
    assert len(new["trades"]) == 2
    assert new["trades"][0]["entry_ts"] == old["trades"][0]["entry_ts"]
    assert new["trades"][1]["entry_ts"] == old["trades"][2]["entry_ts"]
    assert new["metrics"]["skipped_rearm"] == 1
    assert ctx["rearm_new_session"].sum() == 16
    assert not ctx["rearm_inside"].all()


def test_rearm_optional_keeps_old_behavior():
    closes = [100.0, 103.0, 103.0, 103.0, 100.0, 103.0, 103.0, 100.0]
    df = _daily_intraday_frame(closes)
    spec = _spec()
    ctx = engine.prepare_context(df, spec)
    assert ctx.get("rearm_inside") is None
    out = engine.simulate_context(ctx, 0, len(df))
    assert len(out["trades"]) == 3
