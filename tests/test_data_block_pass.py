"""Consistency tests for the data-block pass report (2026-12-31)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "data" / "backtest" / "data_block_pass.json"
BUILD_KEYS = (
    "NQ_daily",
    "BTC-USD_15m",
    "BTC-USD_1h",
    "ETH-USD_5m",
    "ETH-USD_15m",
    "NQ_5m",
    "NQ_1h",
    "GLD_15m",
    "GLD_1m",
    "IWM_5m",
    "IWM_1m",
    "TSLA_1m",
    "NVDA_1m",
    "CL_1m",
    "EURUSD_15m",
    "EURUSD_1h",
    "EURUSD_4h",
)


def _report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def _manifest() -> dict:
    return json.loads((ROOT / "data" / "manifest.json").read_text(encoding="utf-8"))


def test_report_has_40_claims_and_none_runnable():
    report = _report()
    assert report["claims_total"] == 40
    assert len(report["claims"]) == 40
    assert len({c["claim_id"] for c in report["claims"]}) == 40
    assert report["claims_runnable_now"] == 0
    assert report["new_counted_rules"] == 0
    assert report["specs_rerun"] == []
    for claim in report["claims"]:
        assert claim["runnable"] is False
        assert claim["reason"].strip()
        cid = claim["claim_id"]
        spec_path = ROOT / "specs" / f"{cid}.yaml"
        result_path = ROOT / "data" / "backtest" / f"{cid}.json"
        if spec_path.exists():
            # A later queue pass can expose a testable claim as a blocked or ready spec
            # and run it; the historical report stays 0 of 40 at the data-block pass.
            spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
            assert spec.get("status") in {"blocked", "ready", "done"}, cid
            if spec.get("status") == "blocked":
                assert not result_path.exists()
        else:
            assert not result_path.exists()


def test_report_counts_sum_to_40():
    report = _report()
    groups = report["counts_by_claim_asset_timeframe"]
    assert sum(item["claims"] for item in groups) == 40
    counts = {item["label"]: item["claims"] for item in groups}
    assert counts["BTC 15m"] == 9
    assert counts["BTC 1h"] == 4
    assert counts["ES/SPY 5m"] == 4
    assert counts["NQ daily"] == 2
    assert counts["GOLD daily"] == 1
    assert counts["EURUSD 15m"] == 1
    asset_counts = report["counts_by_asset_timeframe"]
    assert sum(item["claims"] for item in asset_counts) >= 40
    assert any(item["asset"] == "ES" and item["timeframe"] == "5m" for item in asset_counts)


def test_cap_is_recorded_with_exact_value_and_no_blocked_series():
    cap = _report()["cap"]
    assert cap["name"] == "TOTAL_CAP_NEW_SYMBOLS"
    assert cap["file"] == "src/marketdb/fetch_equity_1h.py"
    assert cap["cap"] == 40
    assert cap["used"] == 40
    assert cap["remaining"] == 0
    assert cap["scope"] == "new 1-hour equity/ETF symbols"
    assert cap["blocked_series"] == []
    assert "raise" in cap["raise_cost"].lower()


def test_new_series_files_match_report_rows_bytes_and_sha256():
    report = _report()
    manifest = _manifest()
    block = manifest["data_block_2026_12_31"]
    new_items = [s for s in report["series"] if s["status"] == "new"]
    assert {s["stored_as"] for s in new_items} == set(BUILD_KEYS)
    for item in new_items:
        key = item["stored_as"]
        entry = block[key]
        path = ROOT / item["path"]
        assert path.exists(), item["path"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if key == "NQ_5m":
            # The historical data-block snapshot stays 11,013 Yahoo bars; a later
            # 2027-01-01 pass rebuilt this path from 1m data and updated the
            # current dataset entry.  Check both records against the shared path.
            assert item["sha256"] == entry["sha256"]
            assert item["rows"] == entry["rows"] == 11_013
            assert item["first"] == entry["first"]
            assert item["last"] == entry["last"]
            assert entry["validation"]["problems"] == []
            current = manifest["datasets"]["intraday_5m_NQ"]
            assert digest == current["sha256"]
            assert path.stat().st_size == current["size_bytes"]
            assert current["rows"] == 841_056
            assert current["date_range"] == [
                "2015-01-01T23:00:00+00:00",
                "2026-12-31T04:55:00+00:00",
            ]
            assert current["validation"]["problems"] == []
            assert manifest["data_block_2026_12_31"]["fetch_date"] == "2026-12-31"
            continue
        assert digest == item["sha256"] == entry["sha256"]
        assert path.stat().st_size == item["size_bytes"] == entry["size_bytes"]
        assert item["rows"] == entry["rows"]
        assert item["first"] == entry["first"]
        assert item["last"] == entry["last"]
        assert entry["validation"]["problems"] == []
        assert entry["sha256"]
        dataset_key = (
            "daily_us_stocks"
            if item["interval"] == "1d"
            else f"intraday_{item['interval']}_{item['symbol']}"
        )
        assert dataset_key in manifest["datasets"]
        assert manifest["data_block_2026_12_31"]["fetch_date"] == "2026-12-31"


def test_manifest_marks_pass_free_and_cap_unchanged():
    manifest = _manifest()
    block = manifest["data_block_2026_12_31"]
    assert block["pass"] == "data_block_2026_12_31"
    assert block["free_only"] is True
    assert block["paid_spend_usd"] == 0
    assert block["login_required"] is False
    assert "TOTAL_CAP_NEW_SYMBOLS = 40" in block["cap_note"]
    for key in BUILD_KEYS:
        assert key in block
        assert block[key]["path"].startswith("data/")
        assert block[key]["sources"]
    assert manifest["venues"]["daily.NQ"]
    for interval, symbol in (
        ("15m", "BTC-USD"),
        ("1h", "BTC-USD"),
        ("5m", "ETH-USD"),
        ("15m", "ETH-USD"),
        ("5m", "NQ"),
        ("1h", "NQ"),
        ("15m", "GLD"),
        ("1m", "GLD"),
        ("5m", "IWM"),
        ("1m", "IWM"),
        ("1m", "TSLA"),
        ("1m", "NVDA"),
        ("1m", "CL"),
        ("15m", "EURUSD"),
        ("1h", "EURUSD"),
        ("4h", "EURUSD"),
    ):
        assert f"intraday.{interval}.{symbol}" in manifest["venues"]


def test_es_futures_series_is_not_stored_under_the_es_stock_symbol():
    report = _report()
    es = [s for s in report["series"] if s["series"].startswith("ES 5m")]
    assert len(es) == 1 and es[0]["status"] == "not_added_no_conflict"
    assert not (ROOT / "data" / "intraday" / "interval=5m" / "symbol=ES").exists()
    assert (ROOT / "data" / "intraday" / "interval=5m" / "symbol=SPY" / "part.parquet").exists()
