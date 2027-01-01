"""Tests for the futures-root / stock-ticker symbol-label audit.

Covers real contract metadata for stored continuous futures, the stop that
blocks a ready spec labelled with a plain stock ticker that collides with a
futures root (ES, CL, YM and friends), the repository audit script and the
spec generator's contract mapping.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from backtest.instruments import resolve_instrument
from backtest.spec import SpecError, validate_spec
from scripts.backtest import audit_symbol_labels, make_specs

ROOT = Path(__file__).resolve().parents[1]
BASIS = "synthetic symbol audit test basis"


def _ready_spec(asset: str) -> dict:
    return {
        "claim_id": "0123456789abcdef",
        "channel": "synthetic",
        "title": "synthetic symbol audit test",
        "status": "ready",
        "rule_source": "mixed",
        "asset": asset,
        "venue": "yahoo",
        "timeframe": "1d",
        "data": {"start": "2000-01-01T00:00:00Z", "end": None},
        "side": "long",
        "entry_timing": "next_open",
        "entry": [{"block": "always", "basis": BASIS}],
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
        "costs": {"fee_rate": 0.0, "slippage_ticks": 0, "tick_size": 0.01},
        "notes": [],
    }


def test_futures_contract_metadata_and_asset_classes():
    expected = {
        "CL=F": (0.01, 10.0, 1000.0),
        "YM=F": (1.0, 5.0, 5.0),
        "GC=F": (0.10, 10.0, 100.0),
        "SI=F": (0.005, 25.0, 5000.0),
        "HG=F": (0.0005, 12.5, 25000.0),
        "NG=F": (0.001, 10.0, 10000.0),
        "ZB=F": (0.03125, 31.25, 1000.0),
        "ZN=F": (0.015625, 15.625, 1000.0),
        "6E=F": (0.00005, 6.25, 125000.0),
        "6J=F": (0.0000005, 6.25, 12500000.0),
        "ES=F": (0.25, 12.5, 50.0),
        "NQ": (0.25, 5.0, 20.0),
    }
    for symbol, (tick_size, tick_value, point_value) in expected.items():
        inst = resolve_instrument(symbol)
        assert inst.asset_class == "future", symbol
        assert (inst.tick_size, inst.tick_value, inst.point_value) == pytest.approx(
            (tick_size, tick_value, point_value)
        )

    # Plain ES, CL, YM (and plain GC) are stock-ticker labels, not futures contracts.
    for symbol in ("ES", "CL", "YM", "GC", "SI", "HG", "NG", "ZB", "ZN", "6E", "6J"):
        assert resolve_instrument(symbol).asset_class == "equity", symbol
    assert resolve_instrument("FTSE").asset_class == "index"
    assert resolve_instrument("EURUSD").asset_class == "fx"
    assert resolve_instrument("EURAUD").asset_class == "fx"
    assert resolve_instrument("GLD").asset_class == "etf"
    assert resolve_instrument("GOLD").asset_class == "commodity"
    assert resolve_instrument("AAPL").asset_class == "equity"


@pytest.mark.parametrize(
    ("asset", "contract"),
    [("CL", "CL=F"), ("ES", "ES=F"), ("YM", "YM=F"), ("GC", "GC=F")],
)
def test_stock_labelled_futures_spec_is_blocked(asset: str, contract: str):
    with pytest.raises(SpecError, match=contract):
        validate_spec(_ready_spec(asset))


def test_audit_script_catches_futures_root_resolving_to_equity(tmp_path: Path):
    specs_dir = tmp_path / "specs"
    specs_dir.mkdir()
    spec = _ready_spec("CL")
    spec["claim_id"] = "aaaaaaaaaaaaaaaa"
    (specs_dir / "aaaaaaaaaaaaaaaa.yaml").write_text(
        yaml.safe_dump(spec, sort_keys=False), encoding="utf-8"
    )
    report = audit_symbol_labels.audit_specs(tmp_path)
    assert report["specs"] == 1
    assert len(report["issues"]) == 1
    issue = report["issues"][0]
    assert issue["claim_id"] == "aaaaaaaaaaaaaaaa"
    assert "CL" in issue["reason"]
    assert "CL=F" in issue["reason"]
    assert audit_symbol_labels.main(["--root", str(tmp_path)]) == 1


def test_audit_accepts_dated_wrong_asset_block(tmp_path: Path):
    specs_dir = tmp_path / "specs"
    specs_dir.mkdir()
    spec = {
        "claim_id": "bbbbbbbbbbbbbbbb",
        "channel": "synthetic",
        "title": "blocked wrong asset",
        "status": "blocked",
        "rule_source": "quoted",
        "asset": "CL",
        "timeframe": "4h",
        "blocker": "data",
        "blocked_reason": "2027-01-01: Stored plain CL series is the wrong asset (Colgate-Palmolive stock); CL=F 4h bars are not stored.",
        "needed_data": ["CL=F 4h bars."],
    }
    (specs_dir / "bbbbbbbbbbbbbbbb.yaml").write_text(
        yaml.safe_dump(spec, sort_keys=False), encoding="utf-8"
    )
    report = audit_symbol_labels.audit_specs(tmp_path)
    assert report["issues"] == []
    assert [row["claim_id"] for row in report["accepted_blocked"]] == ["bbbbbbbbbbbbbbbb"]
    assert audit_symbol_labels.main(["--root", str(tmp_path)]) == 0


def test_repo_specs_have_no_stock_labelled_futures_roots():
    report = audit_symbol_labels.audit_specs(ROOT)
    assert report["issues"] == []
    assert report["accepted_blocked"] == []
    assert audit_symbol_labels.main(["--root", str(ROOT)]) == 0


def test_make_specs_maps_plain_futures_root_to_stored_contract():
    assert make_specs._resolve_market("CL", "daily", ROOT)[:3] == ("CL=F", "yahoo", "1d")
    assert make_specs._resolve_market("ES", "daily", ROOT)[:3] == ("ES=F", "yahoo", "1d")
    assert make_specs._resolve_market("YM", "15m", ROOT)[:3] == ("YM=F", "nasdaq_intraday", "15m")
    assert make_specs._resolve_market("GC", "daily", ROOT)[:3] == ("GC=F", "yahoo", "1d")
    assert make_specs._resolve_market("GOLD", "daily", ROOT)[:3] == ("GLD", "yahoo", "1d")


def test_make_specs_blocks_missing_contract_for_stock_labelled_root(tmp_path: Path):
    daily = tmp_path / "data" / "daily" / "ticker=CL"
    daily.mkdir(parents=True)
    (daily / "part.parquet").write_bytes(b"placeholder")
    with pytest.raises(make_specs.SpecBlock) as exc_info:
        make_specs._resolve_market("CL", "daily", tmp_path)
    reason = exc_info.value.reason
    assert reason.startswith("2027-")
    assert "wrong asset" in reason.lower()
    assert "CL=F" in reason
    assert "\n" not in reason
