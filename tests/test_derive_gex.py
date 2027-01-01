"""Offline hand-built chain tests for CBOE-derived GEX metrics."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from options_archive.archive import (
    CHAINS_SCHEMA,
    GEX_COLUMNS,
    GEX_SCHEMA,
    ArchiveSizeError,
    run_archive,
    update_gex_with_derived,
)
from options_archive.derive_gex import (
    compute_gex_metrics,
    derive_gex_for_day,
    derive_gex_from_rows,
)

NOW = datetime(2027, 1, 1, 22, 30, 0, tzinfo=timezone.utc)

OLD_GEX_SCHEMA = pa.schema(
    [
        pa.field("symbol", pa.string()),
        pa.field("snapshot_date", pa.string()),
        pa.field("snapshot_timestamp", pa.string()),
        pa.field("total_gex", pa.float64()),
        pa.field("call_gex", pa.float64()),
        pa.field("put_gex", pa.float64()),
        pa.field("gamma_flip_strike", pa.float64()),
        pa.field("total_open_interest", pa.int64()),
    ]
)


def _chain_row(
    *,
    symbol: str = "SPY",
    option_root: str | None = None,
    expiry: date = date(2026, 12, 31),
    strike: float,
    option_type: str,
    gamma: float | None,
    open_interest: int | None,
    underlying_price: float | None = 100.0,
    source_timestamp: str = "2026-12-31 21:00:00",
) -> dict:
    return {
        "symbol": symbol,
        "option_root": option_root if option_root is not None else symbol,
        "source_timestamp": source_timestamp,
        "expiry": expiry,
        "strike": float(strike),
        "option_type": option_type,
        "bid": None,
        "ask": None,
        "last": None,
        "volume": None,
        "open_interest": open_interest,
        "implied_volatility": None,
        "delta": None,
        "gamma": gamma,
        "theta": None,
        "vega": None,
        "underlying_price": underlying_price,
    }


def _known_flip_rows() -> list[dict]:
    # Put weight at 90: -0.02*100 = -2. Call weight at 110: +0.04*100 = +4.
    # Cumulative is -$20,000 at 90 and +$20,000 at 110, crossing at 100.
    return [
        _chain_row(strike=90.0, option_type="put", gamma=0.02, open_interest=100),
        _chain_row(strike=110.0, option_type="call", gamma=0.04, open_interest=100),
    ]


def _write_chains(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows, schema=CHAINS_SCHEMA)
    pq.write_table(table, str(path), compression="zstd", compression_level=17)


def _write_old_gex(path: Path, rows: list[dict]) -> None:
    table = pa.Table.from_pylist(rows, schema=OLD_GEX_SCHEMA)
    pq.write_table(table, str(path), compression="zstd", compression_level=17)


def _old_gex_row(
    symbol: str,
    total_gex: float,
    snapshot_date: str = "2026-12-31",
    snapshot_timestamp: str = "2026-12-31T15:59:34",
) -> dict:
    return {
        "symbol": symbol,
        "snapshot_date": snapshot_date,
        "snapshot_timestamp": snapshot_timestamp,
        "total_gex": total_gex,
        "call_gex": None,
        "put_gex": None,
        "gamma_flip_strike": None,
        "total_open_interest": None,
    }


def _make_day_with_short_chain(data_dir: Path) -> Path:
    day_dir = data_dir / "2027-01-01"
    day_dir.mkdir(parents=True)
    _write_chains(day_dir / "chains.parquet", _known_flip_rows())
    _write_old_gex(
        day_dir / "gex.parquet",
        [
            _old_gex_row("SPY", -12345.5),
            _old_gex_row("QQQ", 999.25, snapshot_timestamp="2026-12-31T15:59:35"),
        ],
    )
    raw_dir = day_dir / "raw"
    raw_dir.mkdir()
    (raw_dir / "cboe_SPY.json.gz").write_bytes(b"stub")
    index = {
        "schema": 1,
        "date": "2027-01-01",
        "generated_at": "2027-01-01T06:31:00Z",
        "symbols": ["SPY", "QQQ"],
        "http_calls": 2,
        "rows": [
            {
                "source": "cboe",
                "feed": "option_chain",
                "symbol": "SPY",
                "status": "stored",
                "raw_stored": True,
                "file": "raw/cboe_SPY.json.gz",
            }
        ],
        "uncompressed_bytes": 1234,
        "stored_bytes": 1,
        "size_limit_bytes": 15_000_000,
        "size_limit_ok": True,
        "file_count": 1,
        "summary": {
            "total": 1,
            "stored": 1,
            "failed": 0,
            "status": "ok",
            "uncompressed_bytes": 1234,
            "stored_bytes": 1,
            "size_limit_bytes": 15_000_000,
            "size_limit_ok": True,
            "file_count": 1,
        },
    }
    (day_dir / "index.json").write_text(
        json.dumps(index, indent=2) + "\n", encoding="utf-8"
    )
    return day_dir


def _cboe_payload(symbol: str) -> bytes:
    root = symbol
    return json.dumps(
        {
            "timestamp": "2026-12-31 21:00:00",
            "data": {
                "symbol": symbol,
                "current_price": 100.0,
                "options": [
                    {
                        "option": f"{root}270115P00090000",
                        "gamma": 0.02,
                        "open_interest": 100,
                    },
                    {
                        "option": f"{root}270115C00110000",
                        "gamma": 0.04,
                        "open_interest": 100,
                    },
                ],
            },
        }
    ).encode("utf-8")


def _gex_payload(ticker: str) -> bytes:
    return json.dumps(
        {
            "response_type": "eod_snapshot_summary",
            "ticker": ticker,
            "snapshot_date": "2026-12-31",
            "snapshot_timestamp": "2026-12-31T15:59:34",
            "total_net_gex": -12345.5,
        }
    ).encode("utf-8")


def _flow_payload(ticker: str) -> bytes:
    return json.dumps(
        {
            "response_type": "options_flow_closing_summary",
            "ticker": ticker,
            "snapshot_date": "2026-12-31",
            "trade_count": 1,
            "total_premium": 10,
        }
    ).encode("utf-8")


def test_known_flip_strike_signs_and_range():
    metrics = compute_gex_metrics(_known_flip_rows())
    assert metrics["call_gex"] == pytest.approx(40_000.0)
    assert metrics["put_gex"] == pytest.approx(-20_000.0)
    assert metrics["net_gex"] == pytest.approx(20_000.0)
    assert metrics["total_open_interest"] == 200
    assert metrics["gamma_flip_strike"] == pytest.approx(100.0)
    # 1% of each strike's 100 OI = 1 contract reclassified between sides.
    # Puts -> calls: put strike weight -2 + 2*1*0.02 = -1.96 -> flip 99.8.
    # Calls -> puts: call strike weight 4 - 2*1*0.04 = 3.92 -> flip 100.20408...
    assert metrics["gamma_flip_strike_low"] == pytest.approx(99.8)
    assert metrics["gamma_flip_strike_high"] == pytest.approx(
        90.0 + 20.0 * (2.0 / 3.92)
    )
    assert (
        metrics["gamma_flip_strike_low"]
        < metrics["gamma_flip_strike"]
        < metrics["gamma_flip_strike_high"]
    )
    assert metrics["source"] == "cboe_derived"

    call_only = compute_gex_metrics(
        [
            _chain_row(
                strike=100.0,
                option_type="call",
                gamma=0.1,
                open_interest=10,
            )
        ]
    )
    assert call_only["call_gex"] == pytest.approx(10_000.0)
    assert call_only["put_gex"] == 0.0
    assert call_only["net_gex"] == pytest.approx(10_000.0)
    assert call_only["gamma_flip_strike"] is None
    assert call_only["gamma_flip_strike_low"] is None
    assert call_only["gamma_flip_strike_high"] is None

    put_only = compute_gex_metrics(
        [
            _chain_row(
                strike=100.0,
                option_type="put",
                gamma=0.1,
                open_interest=10,
            )
        ]
    )
    assert put_only["call_gex"] == 0.0
    assert put_only["put_gex"] == pytest.approx(-10_000.0)
    assert put_only["net_gex"] == pytest.approx(-10_000.0)
    assert put_only["gamma_flip_strike"] is None


def test_per_expiry_zero_day_and_total_metrics(tmp_path):
    zero_day = date(2026, 12, 31)
    later = date(2027, 1, 15)
    rows = [
        *_known_flip_rows(),
        _chain_row(
            expiry=later,
            strike=100.0,
            option_type="call",
            gamma=0.01,
            open_interest=50,
        ),
    ]
    derived = derive_gex_from_rows(rows)
    assert derived["symbols"] == ["SPY"]
    assert len(derived["per_expiry"]) == 2
    zero = next(row for row in derived["per_expiry"] if row["expiry"] == "2026-12-31")
    later_row = next(
        row for row in derived["per_expiry"] if row["expiry"] == "2027-01-15"
    )
    assert zero["call_gex"] == pytest.approx(40_000.0)
    assert zero["put_gex"] == pytest.approx(-20_000.0)
    assert zero["net_gex"] == pytest.approx(20_000.0)
    assert zero["total_open_interest"] == 200
    assert zero["gamma_flip_strike"] == pytest.approx(100.0)
    assert later_row["call_gex"] == pytest.approx(5_000.0)
    assert later_row["put_gex"] == 0.0
    assert later_row["net_gex"] == pytest.approx(5_000.0)
    assert later_row["total_open_interest"] == 50
    assert later_row["gamma_flip_strike"] is None

    symbol = derived["per_symbol"][0]
    assert symbol["call_gex"] == pytest.approx(45_000.0)
    assert symbol["put_gex"] == pytest.approx(-20_000.0)
    assert symbol["net_gex"] == pytest.approx(25_000.0)
    assert symbol["total_open_interest"] == 250
    assert symbol["gamma_flip_strike"] == pytest.approx(103.75)
    assert derived["total"]["symbol"] == "ALL"
    for field in (
        "call_gex",
        "put_gex",
        "net_gex",
        "total_open_interest",
        "gamma_flip_strike",
    ):
        assert derived["total"][field] == symbol[field]

    # The same zero-day chain also loads through derive_gex_for_day.
    day_dir = tmp_path / "2027-01-01"
    _write_chains(day_dir / "chains.parquet", rows)
    loaded = derive_gex_for_day(day_dir)
    assert loaded["symbols"] == ["SPY"]
    assert loaded["chains_path"].endswith("chains.parquet")
    assert loaded["per_expiry"][0]["expiry"] == "2026-12-31"
    assert loaded["per_symbol"][0]["net_gex"] == pytest.approx(25_000.0)

    multi = derive_gex_from_rows(
        [
            *_known_flip_rows(),
            _chain_row(
                symbol="QQQ",
                expiry=zero_day,
                strike=100.0,
                option_type="call",
                gamma=0.01,
                open_interest=10,
            ),
        ]
    )
    assert multi["symbols"] == ["QQQ", "SPY"]
    assert multi["total"]["call_gex"] == pytest.approx(41_000.0)
    assert multi["total"]["put_gex"] == pytest.approx(-20_000.0)
    assert multi["total"]["net_gex"] == pytest.approx(21_000.0)
    assert multi["total"]["total_open_interest"] == 210
    assert multi["total"]["gamma_flip_strike"] is None
    assert multi["total"]["gamma_flip_strike_low"] is None
    assert multi["total"]["gamma_flip_strike_high"] is None
    assert multi["total"]["gamma_flip_note"] == "multi_symbol"


def test_two_roots_split_into_root_rows_and_one_combined_row():
    rows = [
        _chain_row(
            symbol="TEST",
            option_root="TEST",
            strike=90.0,
            option_type="put",
            gamma=0.02,
            open_interest=100,
        ),
        _chain_row(
            symbol="TEST",
            option_root="TEST",
            strike=110.0,
            option_type="call",
            gamma=0.04,
            open_interest=100,
        ),
        _chain_row(
            symbol="TEST",
            option_root="TESTP",
            strike=100.0,
            option_type="call",
            gamma=0.01,
            open_interest=50,
        ),
        _chain_row(
            symbol="ONLY",
            option_root="ONLY",
            strike=100.0,
            option_type="put",
            gamma=0.01,
            open_interest=10,
        ),
    ]
    derived = derive_gex_from_rows(rows)
    test_rows = [row for row in derived["per_symbol"] if row["symbol"] == "TEST"]
    assert [(row["option_root"], row["scope"]) for row in test_rows] == [
        ("TEST", "root"),
        ("TESTP", "root"),
        ("both_roots", "both_roots"),
    ]
    by_root = {row["option_root"]: row for row in test_rows}
    assert by_root["TEST"]["net_gex"] == pytest.approx(20_000.0)
    assert by_root["TEST"]["total_open_interest"] == 200
    assert by_root["TESTP"]["net_gex"] == pytest.approx(5_000.0)
    assert by_root["TESTP"]["total_open_interest"] == 50
    assert by_root["both_roots"]["net_gex"] == pytest.approx(25_000.0)
    assert by_root["both_roots"]["total_open_interest"] == 250

    only_rows = [row for row in derived["per_symbol"] if row["symbol"] == "ONLY"]
    assert [(row["option_root"], row["scope"]) for row in only_rows] == [
        ("ONLY", "root")
    ]
    assert only_rows[0]["net_gex"] == pytest.approx(-1_000.0)
    assert not any(row["scope"] == "both_roots" for row in only_rows)
    # The grand total uses root rows once, not root rows plus combined rows.
    assert derived["total"]["net_gex"] == pytest.approx(24_000.0)
    assert derived["total"]["total_open_interest"] == 260


def test_update_gex_splits_two_roots_and_keeps_bullflow_on_main_root(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = data_dir / "2027-01-01"
    day_dir.mkdir(parents=True)
    _write_chains(
        day_dir / "chains.parquet",
        [
            _chain_row(
                symbol="TEST",
                option_root="TEST",
                strike=90.0,
                option_type="put",
                gamma=0.02,
                open_interest=100,
            ),
            _chain_row(
                symbol="TEST",
                option_root="TEST",
                strike=110.0,
                option_type="call",
                gamma=0.04,
                open_interest=100,
            ),
            _chain_row(
                symbol="TEST",
                option_root="TESTP",
                strike=100.0,
                option_type="call",
                gamma=0.01,
                open_interest=50,
            ),
            _chain_row(
                symbol="ONLY",
                option_root="ONLY",
                strike=100.0,
                option_type="put",
                gamma=0.01,
                open_interest=10,
            ),
        ],
    )
    _write_old_gex(
        day_dir / "gex.parquet",
        [
            _old_gex_row("TEST", 1234.5),
            _old_gex_row("ONLY", -777.0),
        ],
    )

    update_gex_with_derived(data_dir, "2027-01-01")
    table = pq.read_table(day_dir / "gex.parquet")
    assert list(table.column_names) == list(GEX_COLUMNS)
    rows = table.to_pylist()
    test_rows = [row for row in rows if row["symbol"] == "TEST"]
    assert [(row["option_root"], row["scope"]) for row in test_rows] == [
        ("TEST", "root"),
        ("TESTP", "root"),
        ("both_roots", "both_roots"),
    ]
    by_root = {row["option_root"]: row for row in test_rows}
    assert by_root["TEST"]["total_gex"] == 1234.5
    assert by_root["TEST"]["snapshot_date"] == "2026-12-31"
    assert by_root["TEST"]["net_gex"] == pytest.approx(20_000.0)
    assert by_root["TESTP"]["total_gex"] is None
    assert by_root["TESTP"]["snapshot_date"] is None
    assert by_root["TESTP"]["net_gex"] == pytest.approx(5_000.0)
    assert by_root["both_roots"]["total_gex"] is None
    assert by_root["both_roots"]["net_gex"] == pytest.approx(25_000.0)
    assert by_root["both_roots"]["total_open_interest"] == 250

    only_rows = [row for row in rows if row["symbol"] == "ONLY"]
    assert len(only_rows) == 1
    assert (only_rows[0]["option_root"], only_rows[0]["scope"]) == (
        "ONLY",
        "root",
    )
    assert only_rows[0]["total_gex"] == -777.0
    assert only_rows[0]["net_gex"] == pytest.approx(-1_000.0)

    # Running the offline rewrite again keeps all split rows and Bullflow values.
    update_gex_with_derived(data_dir, "2027-01-01")
    again = pq.read_table(day_dir / "gex.parquet").to_pylist()
    assert len(again) == len(rows)
    again_test = {row["option_root"]: row for row in again if row["symbol"] == "TEST"}
    assert again_test["TEST"]["total_gex"] == 1234.5
    assert again_test["TESTP"]["total_gex"] is None
    assert again_test["both_roots"]["total_gex"] is None


def test_zero_gamma_and_missing_values_do_not_break_flip():
    rows = [
        *_known_flip_rows(),
        # Zero gamma still has reported OI, but contributes no GEX or crossing.
        _chain_row(strike=95.0, option_type="call", gamma=0.0, open_interest=1000),
        # Missing gamma: no GEX contribution, reported OI still counts.
        _chain_row(strike=97.0, option_type="put", gamma=None, open_interest=500),
        # Missing OI: no GEX contribution and no OI count.
        _chain_row(strike=105.0, option_type="call", gamma=0.05, open_interest=None),
    ]
    metrics = compute_gex_metrics(rows)
    assert metrics["call_gex"] == pytest.approx(40_000.0)
    assert metrics["put_gex"] == pytest.approx(-20_000.0)
    assert metrics["net_gex"] == pytest.approx(20_000.0)
    assert metrics["total_open_interest"] == 1700
    assert metrics["gamma_flip_strike"] == pytest.approx(100.0)
    assert metrics["gamma_flip_strike_low"] == pytest.approx(99.8)
    assert metrics["gamma_flip_strike_high"] == pytest.approx(
        90.0 + 20.0 * (2.0 / 3.92)
    )

    no_spot = compute_gex_metrics(
        [
            _chain_row(
                strike=100.0,
                option_type="call",
                gamma=0.1,
                open_interest=10,
                underlying_price=None,
            )
        ]
    )
    assert no_spot["call_gex"] is None
    assert no_spot["put_gex"] is None
    assert no_spot["net_gex"] is None
    assert no_spot["gamma_flip_strike"] is None
    assert no_spot["total_open_interest"] == 10
    assert no_spot["underlying_price"] is None
    assert compute_gex_metrics([])["total_open_interest"] == 0


def test_update_gex_with_short_chain_preserves_bullflow_and_index(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = _make_day_with_short_chain(data_dir)
    original_index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))

    result = update_gex_with_derived(data_dir, "2027-01-01")
    assert result["status"] == "derived"
    assert result["http_calls"] == 0
    assert result["total"] == 0
    assert result["uncompressed_bytes"] == 1234
    assert result["size_limit_ok"] is True
    assert result["file_count"] == 3

    table = pq.read_table(day_dir / "gex.parquet")
    assert list(table.column_names) == list(GEX_COLUMNS)
    assert str(table.schema.field("total_open_interest").type) == "int64"
    rows = table.to_pylist()
    assert [row["symbol"] for row in rows] == ["SPY", "QQQ"]
    spy = rows[0]
    qqq = rows[1]
    assert spy["total_gex"] == -12345.5
    assert spy["snapshot_date"] == "2026-12-31"
    assert spy["snapshot_timestamp"] == "2026-12-31T15:59:34"
    assert spy["call_gex"] == pytest.approx(40_000.0)
    assert spy["put_gex"] == pytest.approx(-20_000.0)
    assert spy["net_gex"] == pytest.approx(20_000.0)
    assert spy["total_open_interest"] == 200
    assert spy["gamma_flip_strike"] == pytest.approx(100.0)
    assert spy["gamma_flip_strike_low"] == pytest.approx(99.8)
    assert spy["gamma_flip_strike_high"] == pytest.approx(
        90.0 + 20.0 * (2.0 / 3.92)
    )

    # QQQ is short in the chain file: Bullflow total stays, derived stays null.
    assert qqq["total_gex"] == 999.25
    assert qqq["snapshot_date"] == "2026-12-31"
    assert qqq["snapshot_timestamp"] == "2026-12-31T15:59:35"
    for field in (
        "net_gex",
        "call_gex",
        "put_gex",
        "gamma_flip_strike",
        "gamma_flip_strike_low",
        "gamma_flip_strike_high",
        "total_open_interest",
    ):
        assert qqq[field] is None
        assert qqq[f"{field}_source"] == "cboe_derived"
    assert spy["total_gex_source"] == "bullflow"
    assert qqq["total_gex_source"] == "bullflow"

    index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))
    assert index["rows"] == original_index["rows"]
    assert index["generated_at"] == original_index["generated_at"]
    assert index["http_calls"] == original_index["http_calls"]
    expected_stored = (
        sum(p.stat().st_size for p in (day_dir / "raw").rglob("*.json.gz"))
        + (day_dir / "chains.parquet").stat().st_size
        + (day_dir / "gex.parquet").stat().st_size
    )
    assert result["stored_bytes"] == expected_stored
    for container in (index, index["summary"]):
        assert container["stored_bytes"] == expected_stored
        assert container["size_limit_bytes"] == 15_000_000
        assert container["size_limit_ok"] is True
        assert container["file_count"] == 3

    # Running it again is idempotent and keeps the Bullflow numbers intact.
    again = update_gex_with_derived(data_dir, "2027-01-01")
    assert again["stored_bytes"] == expected_stored
    reread = pq.read_table(day_dir / "gex.parquet").to_pylist()
    assert [row["total_gex"] for row in reread] == [-12345.5, 999.25]

    derived = derive_gex_for_day(day_dir)
    assert derived["symbols"] == ["SPY"]
    assert [row["symbol"] for row in derived["per_symbol"]] == ["SPY"]

    with pytest.raises(ArchiveSizeError):
        update_gex_with_derived(data_dir, "2027-01-01", max_day_bytes=1)
    oversized_index = json.loads(
        (day_dir / "index.json").read_text(encoding="utf-8")
    )
    assert oversized_index["size_limit_ok"] is False
    assert oversized_index["stored_bytes"] > 1


def test_run_archive_keeps_bullflow_total_and_appends_chain_only_symbol(tmp_path):
    data_dir = tmp_path / "data" / "options"

    def handler(call):
        url = call["url"]
        if "cdn.cboe.com" in url:
            symbol = url.rsplit("/", 1)[-1].removesuffix(".json")
            return 200, {}, _cboe_payload(symbol)
        if "gexClosingSnapshotSummary" in url:
            ticker = url.split("ticker=", 1)[1]
            if ticker == "QQQ":
                return 500, {}, b"server error"
            return 200, {}, _gex_payload(ticker)
        if "optionsFlowClosingSnapshotSummary" in url:
            ticker = url.split("ticker=", 1)[1]
            return 200, {}, _flow_payload(ticker)
        raise AssertionError(f"unexpected URL {url}")

    def transport(method, url, headers, timeout):
        return handler({"method": method, "url": url, "headers": headers, "timeout": timeout})

    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY", "QQQ"],
        transport=transport,
        now_fn=lambda: NOW,
    )
    assert result["status"] == "partial"
    assert result["stored"] == 5
    assert result["failed"] == 1
    day_dir = data_dir / "2027-01-01"
    gex_table = pq.read_table(day_dir / "gex.parquet")
    assert list(gex_table.column_names) == list(GEX_COLUMNS)
    rows = {row["symbol"]: row for row in gex_table.to_pylist()}
    assert set(rows) == {"SPY", "QQQ"}
    spy = rows["SPY"]
    assert spy["total_gex"] == -12345.5
    assert spy["total_gex_source"] == "bullflow"
    assert spy["call_gex"] == pytest.approx(40_000.0)
    assert spy["put_gex"] == pytest.approx(-20_000.0)
    assert spy["net_gex"] == pytest.approx(20_000.0)
    assert spy["gamma_flip_strike"] == pytest.approx(100.0)
    assert spy["gamma_flip_strike_source"] == "cboe_derived"
    assert spy["total_open_interest"] == 200
    qqq = rows["QQQ"]
    assert qqq["total_gex"] is None
    assert qqq["total_gex_source"] == "bullflow"
    assert qqq["snapshot_date"] is None
    assert qqq["snapshot_timestamp"] is None
    assert qqq["call_gex"] == pytest.approx(40_000.0)
    assert qqq["put_gex"] == pytest.approx(-20_000.0)
    assert qqq["net_gex"] == pytest.approx(20_000.0)
    assert qqq["gamma_flip_strike"] == pytest.approx(100.0)
    assert qqq["total_open_interest"] == 200


def test_cli_derive_gex_offline(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = _make_day_with_short_chain(data_dir)
    repo = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/data/options_archive.py",
            "--derive-gex",
            "--date",
            "2027-01-01",
            "--data-dir",
            str(data_dir),
            "--json",
        ],
        cwd=str(repo),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "derived"
    assert payload["http_calls"] == 0
    assert payload["size_limit_ok"] is True
    rows = {row["symbol"]: row for row in pq.read_table(day_dir / "gex.parquet").to_pylist()}
    assert rows["SPY"]["total_gex"] == -12345.5
    assert rows["SPY"]["net_gex"] == pytest.approx(20_000.0)
    assert rows["QQQ"]["total_gex"] == 999.25
    assert rows["QQQ"]["net_gex"] is None
