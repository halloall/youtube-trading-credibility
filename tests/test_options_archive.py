"""Fake-HTTP tests for the daily compact options and GEX archive."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from options_archive.archive import (
    BULLFLOW_FLOW_URL_TEMPLATE,
    BULLFLOW_GEX_URL_TEMPLATE,
    BULLFLOW_HEADERS,
    CBOE_HEADERS,
    CBOE_URL_TEMPLATE,
    DEFAULT_SYMBOLS,
    RAW_SYMBOLS,
    SIZE_LIMIT_BYTES,
    ArchiveSizeError,
    already_stored,
    cboe_symbol,
    migrate_legacy_day,
    parse_bullflow_flow,
    parse_bullflow_gex,
    parse_cboe_chain,
    parse_occ_symbol,
    parse_option_root,
    run_archive,
)

NOW = datetime(2027, 1, 1, 22, 30, 0, tzinfo=timezone.utc)

CHAINS_COLUMNS = [
    "symbol",
    "option_root",
    "source_timestamp",
    "expiry",
    "strike",
    "option_type",
    "bid",
    "ask",
    "last",
    "volume",
    "open_interest",
    "implied_volatility",
    "delta",
    "gamma",
    "theta",
    "vega",
    "underlying_price",
]

GEX_COLUMNS = [
    "symbol",
    "option_root",
    "scope",
    "snapshot_date",
    "snapshot_timestamp",
    "total_gex",
    "total_gex_source",
    "net_gex",
    "net_gex_source",
    "call_gex",
    "call_gex_source",
    "put_gex",
    "put_gex_source",
    "gamma_flip_strike",
    "gamma_flip_strike_source",
    "gamma_flip_strike_low",
    "gamma_flip_strike_low_source",
    "gamma_flip_strike_high",
    "gamma_flip_strike_high_source",
    "total_open_interest",
    "total_open_interest_source",
]


def _cboe_body(symbol: str = "SPY") -> bytes:
    root = symbol.replace("_", "")
    payload = {
        "timestamp": "2026-12-31 21:00:00",
        "data": {
            "symbol": symbol,
            "current_price": 722.76,
            "options": [
                {
                    "option": f"{root}270115C00750000",
                    "bid": 1.0,
                    "ask": 1.1,
                    "last_trade_price": 1.05,
                    "volume": 10,
                    "gamma": 0.0123,
                    "open_interest": 100,
                    "iv": 0.25,
                    "delta": 0.45,
                    "theta": -0.02,
                    "vega": 0.1,
                },
                {
                    "option": f"{root}270115P00700000",
                    "bid": 0.5,
                    "ask": 0.6,
                    "last_trade_price": 0.55,
                    "volume": 5,
                    "gamma": 0.0,
                    "open_interest": 50,
                    "iv": 0.3,
                    "delta": -0.4,
                    "theta": -0.015,
                    "vega": 0.08,
                },
            ],
        },
    }
    # Non-canonical whitespace proves the gzip round trip keeps exact bytes.
    return json.dumps(payload, indent=1).encode("utf-8")


def _gex_body(
    ticker: str = "SPY",
    snapshot_date: str = "2026-12-31",
    *,
    optional: dict | None = None,
) -> bytes:
    payload = {
        "response_type": "eod_snapshot_summary",
        "ticker": ticker,
        "snapshot_date": snapshot_date,
        "snapshot_timestamp": f"{snapshot_date}T15:59:34",
        "spot_price": 722.76,
        "total_net_gex": -13391557368.07,
        "top_strikes": [{"strike": 750, "net_gex": 709079438.58}],
    }
    if optional:
        payload.update(optional)
    return json.dumps(payload).encode("utf-8")


def _flow_body(ticker: str = "SPY", snapshot_date: str = "2026-12-31") -> bytes:
    return json.dumps(
        {
            "response_type": "options_flow_closing_summary",
            "ticker": ticker,
            "snapshot_date": snapshot_date,
            "trade_count": 1373,
            "total_premium": 325844343,
            "call_count": 629,
            "put_count": 744,
        }
    ).encode("utf-8")


class FakeTransport:
    def __init__(self, handler):
        self.handler = handler
        self.calls: list[dict] = []

    def __call__(self, method, url, headers, timeout):
        call = {
            "method": method,
            "url": url,
            "headers": dict(headers or {}),
            "timeout": timeout,
        }
        self.calls.append(call)
        return self.handler(call)


def _ok_handler(call):
    url = call["url"]
    if "cdn.cboe.com" in url:
        symbol = url.rsplit("/", 1)[-1].removesuffix(".json")
        return 200, {"content-type": "application/json"}, _cboe_body(symbol)
    if "gexClosingSnapshotSummary" in url:
        ticker = url.split("ticker=", 1)[1]
        return 200, {"content-type": "application/json"}, _gex_body(ticker)
    if "optionsFlowClosingSnapshotSummary" in url:
        ticker = url.split("ticker=", 1)[1]
        return 200, {"content-type": "application/json"}, _flow_body(ticker)
    raise AssertionError(f"unexpected URL {url}")


def _rows_by_key(result):
    return {(row["source"], row["feed"], row["symbol"]): row for row in result["rows"]}


def _read_chains(day_dir: Path):
    return pq.read_table(day_dir / "chains.parquet").to_pylist()


def _read_gex(day_dir: Path):
    return pq.read_table(day_dir / "gex.parquet").to_pylist()


def test_parse_cboe_chain_extracts_counts_and_timestamp():
    parsed = parse_cboe_chain(_cboe_body("SPY"), "SPY")
    assert parsed == {
        "source": "cboe",
        "feed": "option_chain",
        "symbol": "SPY",
        "snapshot_timestamp": "2026-12-31 21:00:00",
        "option_count": 2,
        "contracts_with_gamma": 2,
        "contracts_with_open_interest": 2,
    }
    assert parse_cboe_chain(_cboe_body("SPY").decode("utf-8"), "SPY")["option_count"] == 2


@pytest.mark.parametrize(
    "body",
    [
        b"not json",
        b"{}",
        json.dumps({"timestamp": "", "data": {"options": [{}]}}).encode(),
        json.dumps({"timestamp": "2026-12-31 21:00:00", "data": {}}).encode(),
        json.dumps({"timestamp": "2026-12-31 21:00:00", "data": {"options": []}}).encode(),
        json.dumps({"timestamp": "x", "data": {"options": [{}]}}).encode(),
        json.dumps(
            {
                "timestamp": "x",
                "data": {
                    "options": [
                        {"gamma": 0.1, "open_interest": 1},
                        {"gamma": 0.2},
                    ]
                },
            }
        ).encode(),
    ],
)
def test_parse_cboe_chain_rejects_invalid_json_or_shape(body):
    with pytest.raises(ValueError):
        parse_cboe_chain(body, "SPY")


def test_parse_bullflow_gex_and_flow():
    assert parse_bullflow_gex(_gex_body("SPY"), "SPY") == {
        "source": "bullflow",
        "feed": "gex",
        "symbol": "SPY",
        "snapshot_date": "2026-12-31",
        "snapshot_timestamp": "2026-12-31T15:59:34",
        "spot_price": 722.76,
        "total_net_gex": -13391557368.07,
        "call_gex": None,
        "put_gex": None,
        "gamma_flip_strike": None,
        "total_open_interest": None,
    }
    optional = parse_bullflow_gex(
        _gex_body(
            "SPY",
            optional={
                "call_gex": 120.5,
                "put_net_gex": -80.25,
                "gamma_flip": 710,
                "total_open_interest": 12345,
            },
        ),
        "SPY",
    )
    assert optional["call_gex"] == 120.5
    assert optional["put_gex"] == -80.25
    assert optional["gamma_flip_strike"] == 710.0
    assert optional["total_open_interest"] == 12345
    assert parse_bullflow_flow(_flow_body("QQQ"), "QQQ") == {
        "source": "bullflow",
        "feed": "options_flow",
        "symbol": "QQQ",
        "snapshot_date": "2026-12-31",
        "trade_count": 1373,
        "total_premium": 325844343,
    }


@pytest.mark.parametrize(
    ("parser", "body", "ticker"),
    [
        (parse_bullflow_gex, b"not json", "SPY"),
        (parse_bullflow_gex, b"{}", "SPY"),
        (parse_bullflow_gex, _flow_body("SPY"), "SPY"),
        (parse_bullflow_gex, _gex_body("SPY"), "QQQ"),
        (parse_bullflow_gex, _gex_body("SPY", "31-12-2026"), "SPY"),
        (parse_bullflow_flow, b"not json", "SPY"),
        (parse_bullflow_flow, b"{}", "SPY"),
        (parse_bullflow_flow, _gex_body("SPY"), "SPY"),
        (parse_bullflow_flow, _flow_body("SPY"), "QQQ"),
        (parse_bullflow_flow, _flow_body("SPY", "bad-date"), "SPY"),
    ],
)
def test_parse_bullflow_rejects_bad_response_type_ticker_or_date(parser, body, ticker):
    with pytest.raises(ValueError):
        parser(body, ticker)


def test_parse_option_root_keeps_raw_root():
    assert parse_option_root("SPY260922C00550000") == "SPY"
    assert parse_option_root("B1SPY270115P00700000") == "B1SPY"
    assert parse_option_root("NDXP270115C27000000") == "NDXP"
    with pytest.raises(ValueError):
        parse_option_root("not-an-occ-symbol")


def test_parse_occ_symbol_expiry_strike_type():
    parsed = parse_occ_symbol("SPY260922C00550000")
    assert parsed == {
        "expiry": date(2026, 9, 22),
        "strike": 550.0,
        "option_type": "call",
    }
    assert parse_occ_symbol("B1SPY270115P00700000") == {
        "expiry": date(2027, 1, 15),
        "strike": 700.0,
        "option_type": "put",
    }
    with pytest.raises(ValueError):
        parse_occ_symbol("not-an-occ-symbol")
    with pytest.raises(ValueError):
        parse_occ_symbol("SPY261332C00550000")


def test_constants_and_ndx_symbol_mapping():
    assert DEFAULT_SYMBOLS == (
        "SPY",
        "QQQ",
        "IWM",
        "NDX",
        "AAPL",
        "GLD",
        "TSLA",
        "AMD",
        "META",
        "NVDA",
    )
    assert RAW_SYMBOLS == ("SPY", "QQQ", "IWM", "NDX")
    assert SIZE_LIMIT_BYTES == 15_000_000
    assert cboe_symbol("NDX") == "_NDX"
    assert cboe_symbol("spy") == "SPY"
    assert CBOE_HEADERS["Referer"] == "https://www.cboe.com/"
    assert "Mozilla" in CBOE_HEADERS["User-Agent"]
    assert "Accept" in CBOE_HEADERS
    assert "api-key" not in {k.lower() for k in BULLFLOW_HEADERS}
    assert CBOE_URL_TEMPLATE == "https://cdn.cboe.com/api/global/delayed_quotes/options/{symbol}.json"
    assert BULLFLOW_GEX_URL_TEMPLATE == "https://api.bullflow.io/v1/gexClosingSnapshotSummary?ticker={ticker}"
    assert BULLFLOW_FLOW_URL_TEMPLATE == "https://api.bullflow.io/v1/optionsFlowClosingSnapshotSummary?ticker={ticker}"


def test_run_archive_two_layer_layout_raw_gzip_only_for_raw_symbols_and_parquet_all(tmp_path):
    data_dir = tmp_path / "data" / "options"
    transport = FakeTransport(_ok_handler)
    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY", "NDX", "AAPL"],
        transport=transport,
        timeout=17.0,
        now_fn=lambda: NOW,
    )

    assert result["status"] == "ok"
    assert result["date"] == "2027-01-01"
    assert result["stored"] == 9
    assert result["failed"] == 0
    assert result["total"] == 9
    assert result["http_calls"] == 9
    assert len(result["rows"]) == 9
    assert len(transport.calls) == 9
    assert all(call["method"] == "GET" for call in transport.calls)
    assert all(call["timeout"] == 17.0 for call in transport.calls)

    urls = [call["url"] for call in transport.calls]
    assert urls[0] == CBOE_URL_TEMPLATE.format(symbol="SPY")
    assert urls[1] == BULLFLOW_GEX_URL_TEMPLATE.format(ticker="SPY")
    assert urls[2] == BULLFLOW_FLOW_URL_TEMPLATE.format(ticker="SPY")
    assert urls[3] == CBOE_URL_TEMPLATE.format(symbol="_NDX")
    assert transport.calls[0]["headers"]["Referer"] == "https://www.cboe.com/"
    assert "Mozilla" in transport.calls[0]["headers"]["User-Agent"]

    day_dir = data_dir / "2027-01-01"
    raw_dir = day_dir / "raw"
    raw_files = sorted(p.name for p in raw_dir.iterdir())
    assert raw_files == [
        "bullflow_flow_NDX.json.gz",
        "bullflow_flow_SPY.json.gz",
        "bullflow_gex_NDX.json.gz",
        "bullflow_gex_SPY.json.gz",
        "cboe_NDX.json.gz",
        "cboe_SPY.json.gz",
    ]
    assert not any("AAPL" in name for name in raw_files)
    assert sorted(p.name for p in day_dir.iterdir()) == ["chains.parquet", "gex.parquet", "index.json", "raw"]

    raw_bodies = {
        "cboe_SPY.json.gz": _cboe_body("SPY"),
        "bullflow_gex_SPY.json.gz": _gex_body("SPY"),
        "bullflow_flow_SPY.json.gz": _flow_body("SPY"),
        "cboe_NDX.json.gz": _cboe_body("_NDX"),
        "bullflow_gex_NDX.json.gz": _gex_body("NDX"),
        "bullflow_flow_NDX.json.gz": _flow_body("NDX"),
    }
    rows = _rows_by_key(result)
    for filename, raw in raw_bodies.items():
        gz = (raw_dir / filename).read_bytes()
        assert gzip.decompress(gz) == raw
        row = rows[("cboe" if filename.startswith("cboe") else "bullflow", "option_chain" if filename.startswith("cboe") else "gex" if "_gex_" in filename else "options_flow", "SPY" if "SPY" in filename else "NDX")]
        assert row["status"] == "stored"
        assert row["raw_stored"] is True
        assert row["storage"] == "raw_gzip"
        assert row["file"] == f"raw/{filename}"
        assert Path(row["path"]).as_posix().endswith(f"2027-01-01/raw/{filename}")
        assert row["original_bytes"] == len(raw)
        assert row["bytes"] == len(raw)
        assert row["stored_bytes"] == len(gz)
        assert row["sha256"] == hashlib.sha256(raw).hexdigest()
        assert row["http_status"] == 200
        assert row["error"] is None

    for feed, storage in [
        ("option_chain", "chains_parquet"),
        ("gex", "gex_parquet"),
        ("options_flow", "not_retained"),
    ]:
        row = rows[(("bullflow" if feed != "option_chain" else "cboe"), feed, "AAPL")]
        assert row["status"] == "stored"
        assert row["raw_stored"] is False
        assert row["storage"] == storage
        assert row["file"] is None
        assert row["path"] is None
        assert row["stored_bytes"] == 0
        raw = _cboe_body("AAPL") if feed == "option_chain" else _gex_body("AAPL") if feed == "gex" else _flow_body("AAPL")
        assert row["original_bytes"] == len(raw)
        assert row["bytes"] == len(raw)
        assert row["sha256"] == hashlib.sha256(raw).hexdigest()

    assert rows[("cboe", "option_chain", "NDX")]["snapshot_timestamp"] == "2026-12-31 21:00:00"
    assert rows[("cboe", "option_chain", "NDX")]["option_count"] == 2
    assert rows[("bullflow", "gex", "SPY")]["snapshot_date"] == "2026-12-31"
    assert rows[("bullflow", "gex", "SPY")]["total_net_gex"] == -13391557368.07
    assert rows[("bullflow", "options_flow", "SPY")]["trade_count"] == 1373

    # Daily totals are exact and copied to both top-level and summary.
    raw_total = sum((raw_dir / name).stat().st_size for name in raw_files)
    parquet_total = (day_dir / "chains.parquet").stat().st_size + (day_dir / "gex.parquet").stat().st_size
    expected_stored = raw_total + parquet_total
    expected_uncompressed = sum(row["original_bytes"] for row in result["rows"])
    assert result["uncompressed_bytes"] == expected_uncompressed
    assert result["stored_bytes"] == expected_stored
    assert result["size_limit_bytes"] == SIZE_LIMIT_BYTES
    assert result["size_limit_ok"] is True
    assert result["file_count"] == 8  # 6 raw gz + 2 parquet
    assert result["uncompressed_bytes"] == expected_uncompressed

    index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))
    assert index["schema"] == 1
    assert index["date"] == "2027-01-01"
    assert index["generated_at"] == "2027-01-01T22:30:00Z"
    assert index["symbols"] == ["SPY", "NDX", "AAPL"]
    assert index["http_calls"] == 9
    assert index["sources"] == {
        "cboe": {"option_chain_url_template": CBOE_URL_TEMPLATE},
        "bullflow": {
            "gex_url_template": BULLFLOW_GEX_URL_TEMPLATE,
            "flow_url_template": BULLFLOW_FLOW_URL_TEMPLATE,
        },
    }
    for key, value in {
        "uncompressed_bytes": expected_uncompressed,
        "stored_bytes": expected_stored,
        "size_limit_bytes": SIZE_LIMIT_BYTES,
        "size_limit_ok": True,
        "file_count": 8,
    }.items():
        assert index[key] == value
        assert index["summary"][key] == value
    assert index["summary"]["total"] == 9
    assert index["summary"]["stored"] == 9
    assert index["summary"]["failed"] == 0
    assert index["summary"]["status"] == "ok"
    assert index["rows"] == result["rows"]

    # Compact tidy Parquet schema and values.
    chains_table = pq.read_table(day_dir / "chains.parquet")
    assert chains_table.column_names == CHAINS_COLUMNS
    assert str(chains_table.schema.field("expiry").type) == "date32[day]"
    chains = chains_table.to_pylist()
    assert len(chains) == 6  # 3 symbols x 2 contracts
    assert {row["symbol"] for row in chains} == {"SPY", "NDX", "AAPL"}
    first = next(row for row in chains if row["symbol"] == "SPY" and row["option_type"] == "call")
    assert first == {
        "symbol": "SPY",
        "option_root": "SPY",
        "source_timestamp": "2026-12-31 21:00:00",
        "expiry": date(2027, 1, 15),
        "strike": 750.0,
        "option_type": "call",
        "bid": 1.0,
        "ask": 1.1,
        "last": 1.05,
        "volume": 10,
        "open_interest": 100,
        "implied_volatility": 0.25,
        "delta": 0.45,
        "gamma": 0.0123,
        "theta": -0.02,
        "vega": 0.1,
        "underlying_price": 722.76,
    }
    gex_table = pq.read_table(day_dir / "gex.parquet")
    assert gex_table.column_names == GEX_COLUMNS
    gex = gex_table.to_pylist()
    assert len(gex) == 3
    spy_gex = next(row for row in gex if row["symbol"] == "SPY")
    expected_call = 0.0123 * 100 * 722.76**2
    assert spy_gex == {
        "symbol": "SPY",
        "option_root": "SPY",
        "scope": "root",
        "snapshot_date": "2026-12-31",
        "snapshot_timestamp": "2026-12-31T15:59:34",
        "total_gex": -13391557368.07,
        "total_gex_source": "bullflow",
        "net_gex": pytest.approx(expected_call),
        "net_gex_source": "cboe_derived",
        "call_gex": pytest.approx(expected_call),
        "call_gex_source": "cboe_derived",
        "put_gex": 0.0,
        "put_gex_source": "cboe_derived",
        "gamma_flip_strike": None,
        "gamma_flip_strike_source": "cboe_derived",
        "gamma_flip_strike_low": None,
        "gamma_flip_strike_low_source": "cboe_derived",
        "gamma_flip_strike_high": None,
        "gamma_flip_strike_high_source": "cboe_derived",
        "total_open_interest": 150,
        "total_open_interest_source": "cboe_derived",
    }

    for name in ("chains.parquet", "gex.parquet"):
        metadata = pq.ParquetFile(day_dir / name).metadata
        assert metadata.row_group(0).column(0).compression == "ZSTD"


def test_chains_parquet_keeps_nulls_and_derived_gex_keeps_bullflow_total(tmp_path):
    data_dir = tmp_path / "data" / "options"

    def handler(call):
        url = call["url"]
        if "cdn.cboe.com" in url:
            payload = json.loads(_cboe_body("SPY"))
            payload["data"]["options"][0]["delta"] = None
            payload["data"]["options"][0]["volume"] = None
            payload["data"]["options"][0]["last_trade_price"] = None
            return 200, {}, json.dumps(payload).encode("utf-8")
        if "gexClosingSnapshotSummary" in url:
            return 200, {}, _gex_body(
                "SPY",
                optional={
                    "call_gex": 123.5,
                    "put_gex": -45.25,
                    "gamma_flip_strike": 710.0,
                    "total_open_interest": 98765,
                },
            )
        return 200, {}, _flow_body("SPY")

    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY"],
        transport=FakeTransport(handler),
        now_fn=lambda: NOW,
    )
    assert result["status"] == "ok"
    chains = _read_chains(data_dir / "2027-01-01")
    call_row = next(row for row in chains if row["option_type"] == "call")
    assert call_row["last"] is None
    assert call_row["volume"] is None
    assert call_row["delta"] is None
    assert call_row["gamma"] == 0.0123
    assert call_row["open_interest"] == 100
    gex = _read_gex(data_dir / "2027-01-01")[0]
    expected_call = 0.0123 * 100 * 722.76**2
    assert gex["total_gex"] == -13391557368.07
    assert gex["total_gex_source"] == "bullflow"
    assert gex["call_gex"] == pytest.approx(expected_call)
    assert gex["call_gex"] != 123.5
    assert gex["put_gex"] == 0.0
    assert gex["put_gex"] != -45.25
    assert gex["net_gex"] == pytest.approx(expected_call)
    assert gex["gamma_flip_strike"] is None
    assert gex["gamma_flip_strike"] != 710.0
    assert gex["total_open_interest"] == 150
    assert gex["total_open_interest"] != 98765
    for field in (
        "net_gex",
        "call_gex",
        "put_gex",
        "gamma_flip_strike",
        "gamma_flip_strike_low",
        "gamma_flip_strike_high",
        "total_open_interest",
    ):
        assert gex[f"{field}_source"] == "cboe_derived"


def test_mixed_http_failures_do_not_stop_other_symbols_and_write_status_rows(tmp_path):
    data_dir = tmp_path / "data" / "options"

    def handler(call):
        url = call["url"]
        if "cdn.cboe.com" in url and "SPY" in url:
            return 503, {"content-type": "text/plain"}, b"service unavailable"
        if "optionsFlowClosingSnapshotSummary?ticker=SPY" in url:
            return 403, {"content-type": "text/plain"}, b"forbidden"
        if "optionsFlowClosingSnapshotSummary?ticker=QQQ" in url:
            return 500, {"content-type": "text/plain"}, b"server error"
        return 200, {"content-type": "application/json"}, (
            _cboe_body("QQQ") if "cdn.cboe.com" in url else
            _gex_body("SPY") if "ticker=SPY" in url else
            _gex_body("QQQ")
        )

    transport = FakeTransport(handler)
    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY", "QQQ"],
        transport=transport,
        now_fn=lambda: NOW,
    )
    assert result["status"] == "partial"
    assert result["stored"] == 3
    assert result["failed"] == 3
    assert result["total"] == 6
    assert result["http_calls"] == 6
    assert len(transport.calls) == 6
    assert result["size_limit_ok"] is True

    rows = _rows_by_key(result)
    failed_cboe = rows[("cboe", "option_chain", "SPY")]
    assert failed_cboe["status"] == "failed"
    assert failed_cboe["http_status"] == 503
    assert failed_cboe["error"] == "HTTP 503"
    assert failed_cboe["file"] is None
    assert failed_cboe["path"] is None
    assert failed_cboe["raw_stored"] is False
    assert failed_cboe["original_bytes"] == 0
    assert failed_cboe["bytes"] == 0
    assert failed_cboe["stored_bytes"] == 0
    assert failed_cboe["sha256"] is None
    assert not (data_dir / "2027-01-01" / "raw" / "cboe_SPY.json.gz").exists()

    failed_flow = rows[("bullflow", "options_flow", "SPY")]
    assert failed_flow["http_status"] == 403
    assert failed_flow["status"] == "failed"
    assert failed_flow["error"] == "HTTP 403"
    failed_qqq_flow = rows[("bullflow", "options_flow", "QQQ")]
    assert failed_qqq_flow["http_status"] == 500
    assert failed_qqq_flow["error"] == "HTTP 500"

    assert rows[("bullflow", "gex", "SPY")]["status"] == "stored"
    assert rows[("cboe", "option_chain", "QQQ")]["status"] == "stored"
    assert rows[("bullflow", "gex", "QQQ")]["status"] == "stored"
    day_dir = data_dir / "2027-01-01"
    assert (day_dir / "raw" / "bullflow_gex_SPY.json.gz").exists()
    assert (day_dir / "raw" / "cboe_QQQ.json.gz").exists()
    assert (day_dir / "raw" / "bullflow_gex_QQQ.json.gz").exists()
    assert not (day_dir / "raw" / "bullflow_flow_SPY.json.gz").exists()
    assert not (day_dir / "raw" / "bullflow_flow_QQQ.json.gz").exists()
    assert (day_dir / "gex.parquet").exists()
    assert (day_dir / "chains.parquet").exists()
    chains = _read_chains(day_dir)
    assert [row["symbol"] for row in chains] == ["QQQ", "QQQ"]
    index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))
    assert index["summary"]["total"] == 6
    assert index["summary"]["stored"] == 3
    assert index["summary"]["failed"] == 3
    assert index["summary"]["status"] == "partial"
    assert len(index["rows"]) == 6


def test_malformed_200_json_is_failed_and_not_stored(tmp_path):
    data_dir = tmp_path / "data" / "options"

    def handler(call):
        url = call["url"]
        if "cdn.cboe.com" in url:
            return 200, {}, b"not json"
        if "gexClosingSnapshotSummary" in url:
            return 200, {}, _flow_body("SPY")
        return 200, {}, b"not json"

    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY"],
        transport=FakeTransport(handler),
        now_fn=lambda: NOW,
    )
    assert result["status"] == "failed"
    assert result["stored"] == 0
    assert result["failed"] == 3
    assert result["total"] == 3
    assert result["stored_bytes"] == 0
    assert result["uncompressed_bytes"] == 0
    assert result["file_count"] == 0
    day_dir = data_dir / "2027-01-01"
    assert sorted(p.name for p in day_dir.iterdir()) == ["index.json"]
    assert all(row["status"] == "failed" for row in result["rows"])
    assert all(row["http_status"] == 200 for row in result["rows"])
    assert all(row["error"].startswith("parse failed:") for row in result["rows"])
    assert all(
        row["file"] is None
        and row["sha256"] is None
        and row["original_bytes"] == 0
        and row["stored_bytes"] == 0
        for row in result["rows"]
    )
    index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))
    assert index["size_limit_ok"] is True
    assert index["summary"]["status"] == "failed"


def test_network_exception_is_failed_row_and_does_not_abort_run(tmp_path):
    data_dir = tmp_path / "data" / "options"

    def handler(call):
        if "cdn.cboe.com" in call["url"]:
            raise ConnectionError("connection reset")
        return _ok_handler(call)

    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY"],
        transport=FakeTransport(handler),
        now_fn=lambda: NOW,
    )
    assert result["status"] == "partial"
    assert result["stored"] == 2
    assert result["failed"] == 1
    row = result["rows"][0]
    assert row["status"] == "failed"
    assert row["http_status"] is None
    assert "connection reset" in row["error"]
    assert row["file"] is None
    day_dir = data_dir / "2027-01-01"
    assert (day_dir / "raw" / "bullflow_gex_SPY.json.gz").exists()
    assert (day_dir / "raw" / "bullflow_flow_SPY.json.gz").exists()
    assert not (day_dir / "chains.parquet").exists()
    assert (day_dir / "gex.parquet").exists()


def test_size_guard_raises_after_writing_index_totals(tmp_path):
    data_dir = tmp_path / "data" / "options"
    with pytest.raises(ArchiveSizeError) as excinfo:
        run_archive(
            data_dir,
            date_str="2027-01-01",
            symbols=["SPY"],
            transport=FakeTransport(_ok_handler),
            now_fn=lambda: NOW,
            max_day_bytes=10,
        )
    exc = excinfo.value
    day_dir = data_dir / "2027-01-01"
    index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))
    assert exc.date == "2027-01-01"
    assert exc.limit_bytes == 10
    assert exc.stored_bytes > 10
    assert exc.index_path.endswith("index.json")
    assert exc.result["size_limit_ok"] is False
    assert index["size_limit_bytes"] == 10
    assert index["size_limit_ok"] is False
    assert index["summary"]["size_limit_ok"] is False
    assert index["stored_bytes"] == exc.stored_bytes
    assert index["uncompressed_bytes"] == sum(row["original_bytes"] for row in index["rows"])
    assert index["file_count"] == 5  # 3 raw gz + 2 parquet
    assert (day_dir / "raw" / "cboe_SPY.json.gz").exists()
    assert (day_dir / "chains.parquet").exists()
    assert (day_dir / "gex.parquet").exists()


def test_skip_guard_skips_when_todays_snapshot_already_stored(tmp_path):
    data_dir = tmp_path / "data" / "options"
    first = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY"],
        transport=FakeTransport(_ok_handler),
        now_fn=lambda: NOW,
    )
    day_dir = data_dir / "2027-01-01"
    before = {str(p.relative_to(day_dir)): p.read_bytes() for p in day_dir.rglob("*") if p.is_file()}
    assert already_stored(data_dir, "2027-01-01") is True

    def fail_if_called(call):
        raise AssertionError(f"no HTTP call expected when snapshot is stored: {call}")

    transport = FakeTransport(fail_if_called)
    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY"],
        transport=transport,
        now_fn=lambda: NOW,
    )
    assert result["status"] == "skipped"
    assert result["reason"] == "already_stored"
    assert result["date"] == "2027-01-01"
    assert result["http_calls"] == 0
    assert result["stored"] == 0
    assert result["failed"] == 0
    assert result["total"] == 0
    assert result["rows"] == []
    assert result["stored_bytes"] == 0
    assert result["uncompressed_bytes"] == 0
    assert transport.calls == []
    after = {str(p.relative_to(day_dir)): p.read_bytes() for p in day_dir.rglob("*") if p.is_file()}
    assert after == before
    assert first["stored_bytes"] > 0


def test_failed_only_index_is_not_skipped_and_run_retries(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = data_dir / "2027-01-01"
    day_dir.mkdir(parents=True)
    (day_dir / "index.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "date": "2027-01-01",
                "rows": [
                    {
                        "source": "cboe",
                        "feed": "option_chain",
                        "symbol": "SPY",
                        "status": "failed",
                        "http_status": 503,
                        "file": None,
                    }
                ],
                "summary": {"total": 1, "stored": 0, "failed": 1, "status": "failed"},
            }
        ),
        encoding="utf-8",
    )
    assert already_stored(data_dir, "2027-01-01") is False
    transport = FakeTransport(_ok_handler)
    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY"],
        transport=transport,
        now_fn=lambda: NOW,
    )
    assert result["status"] == "ok"
    assert result["stored"] == 3
    assert result["failed"] == 0
    assert len(transport.calls) == 3
    assert (day_dir / "raw" / "cboe_SPY.json.gz").exists()
    assert (day_dir / "raw" / "bullflow_gex_SPY.json.gz").exists()
    assert (day_dir / "raw" / "bullflow_flow_SPY.json.gz").exists()
    assert (day_dir / "chains.parquet").exists()
    assert (day_dir / "gex.parquet").exists()
    assert json.loads((day_dir / "index.json").read_text(encoding="utf-8"))["summary"]["status"] == "ok"


def test_already_stored_is_false_for_missing_artifacts_or_invalid_index(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = data_dir / "2027-01-01"
    day_dir.mkdir(parents=True)
    assert already_stored(data_dir, "2027-01-01") is False
    (day_dir / "index.json").write_text("not json", encoding="utf-8")
    assert already_stored(data_dir, "2027-01-01") is False
    (day_dir / "index.json").write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "status": "stored",
                        "file": "raw/cboe_SPY.json.gz",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    # The named file is missing and there is no parquet artifact.
    assert already_stored(data_dir, "2027-01-01") is False
    (day_dir / "raw").mkdir()
    (day_dir / "raw" / "cboe_SPY.json.gz").write_bytes(b"{}")
    assert already_stored(data_dir, "2027-01-01") is True
    (day_dir / "raw" / "cboe_SPY.json.gz").unlink()
    (day_dir / "chains.parquet").write_bytes(b"stub")
    assert already_stored(data_dir, "2027-01-01") is True


def test_migrate_legacy_day_converts_flat_raw_to_compact_layout(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = data_dir / "2027-01-01"
    day_dir.mkdir(parents=True)
    bodies = {
        "cboe_SPY.json": _cboe_body("SPY"),
        "bullflow_gex_SPY.json": _gex_body("SPY"),
        "bullflow_flow_SPY.json": _flow_body("SPY"),
        "cboe_AAPL.json": _cboe_body("AAPL"),
        "bullflow_gex_AAPL.json": _gex_body("AAPL"),
        "bullflow_flow_AAPL.json": _flow_body("AAPL"),
    }
    old_rows = []
    for filename, body in bodies.items():
        (day_dir / filename).write_bytes(body)
        if filename.startswith("cboe_"):
            source, feed = "cboe", "option_chain"
            url = CBOE_URL_TEMPLATE.format(symbol="SPY" if "SPY" in filename else "AAPL")
        elif "_gex_" in filename:
            source, feed = "bullflow", "gex"
            url = BULLFLOW_GEX_URL_TEMPLATE.format(ticker="SPY" if "SPY" in filename else "AAPL")
        else:
            source, feed = "bullflow", "options_flow"
            url = BULLFLOW_FLOW_URL_TEMPLATE.format(ticker="SPY" if "SPY" in filename else "AAPL")
        old_rows.append(
            {
                "source": source,
                "feed": feed,
                "symbol": "SPY" if "SPY" in filename else "AAPL",
                "url": url,
                "http_status": 200,
                "status": "stored",
                "file": filename,
                "path": f"data/options/2027-01-01/{filename}",
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "error": None,
            }
        )
    old_index = {
        "schema": 1,
        "date": "2027-01-01",
        "generated_at": "2027-01-01T06:31:00Z",
        "sources": {
            "cboe": {"option_chain_url_template": CBOE_URL_TEMPLATE},
            "bullflow": {
                "gex_url_template": BULLFLOW_GEX_URL_TEMPLATE,
                "flow_url_template": BULLFLOW_FLOW_URL_TEMPLATE,
            },
        },
        "symbols": ["SPY", "AAPL"],
        "http_calls": 6,
        "rows": old_rows,
        "summary": {"total": 6, "stored": 6, "failed": 0, "status": "ok"},
    }
    (day_dir / "index.json").write_text(json.dumps(old_index, indent=2) + "\n", encoding="utf-8")

    result = migrate_legacy_day(data_dir, "2027-01-01", now_fn=lambda: NOW)
    assert result["status"] == "ok"
    assert result["stored"] == 6
    assert result["failed"] == 0
    assert result["total"] == 6
    assert result["http_calls"] == 6
    assert result["uncompressed_bytes"] == sum(len(body) for body in bodies.values())
    assert result["size_limit_ok"] is True
    assert sorted(p.name for p in day_dir.iterdir()) == ["chains.parquet", "gex.parquet", "index.json", "raw"]
    assert not any(day_dir.glob("*.json")) or sorted(p.name for p in day_dir.glob("*.json")) == ["index.json"]
    assert sorted(p.name for p in (day_dir / "raw").iterdir()) == [
        "bullflow_flow_SPY.json.gz",
        "bullflow_gex_SPY.json.gz",
        "cboe_SPY.json.gz",
    ]
    assert gzip.decompress((day_dir / "raw" / "cboe_SPY.json.gz").read_bytes()) == bodies["cboe_SPY.json"]
    assert gzip.decompress((day_dir / "raw" / "bullflow_flow_SPY.json.gz").read_bytes()) == bodies["bullflow_flow_SPY.json"]
    rows = _rows_by_key(result)
    assert rows[("cboe", "option_chain", "SPY")]["raw_stored"] is True
    assert rows[("cboe", "option_chain", "SPY")]["file"] == "raw/cboe_SPY.json.gz"
    assert rows[("cboe", "option_chain", "SPY")]["url"] == CBOE_URL_TEMPLATE.format(symbol="SPY")
    assert rows[("cboe", "option_chain", "AAPL")]["raw_stored"] is False
    assert rows[("cboe", "option_chain", "AAPL")]["storage"] == "chains_parquet"
    assert rows[("bullflow", "options_flow", "AAPL")]["storage"] == "not_retained"
    assert len(_read_chains(day_dir)) == 4
    assert len(_read_gex(day_dir)) == 2
    assert rows[("cboe", "option_chain", "AAPL")]["sha256"] == hashlib.sha256(bodies["cboe_AAPL.json"]).hexdigest()
    assert result["stored_bytes"] == (
        sum((day_dir / "raw" / p.name).stat().st_size for p in (day_dir / "raw").iterdir())
        + (day_dir / "chains.parquet").stat().st_size
        + (day_dir / "gex.parquet").stat().st_size
    )
    index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))
    assert index["generated_at"] == "2027-01-01T06:31:00Z"
    assert index["summary"]["stored_bytes"] == result["stored_bytes"]
    assert index["summary"]["uncompressed_bytes"] == result["uncompressed_bytes"]
    assert already_stored(data_dir, "2027-01-01") is True


def test_migrate_legacy_day_size_guard_keeps_old_files(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = data_dir / "2027-01-01"
    day_dir.mkdir(parents=True)
    body = _cboe_body("SPY")
    (day_dir / "cboe_SPY.json").write_bytes(body)
    old_row = {
        "source": "cboe",
        "feed": "option_chain",
        "symbol": "SPY",
        "url": CBOE_URL_TEMPLATE.format(symbol="SPY"),
        "http_status": 200,
        "status": "stored",
        "file": "cboe_SPY.json",
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "error": None,
    }
    (day_dir / "index.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "date": "2027-01-01",
                "generated_at": "2027-01-01T06:31:00Z",
                "symbols": ["SPY"],
                "http_calls": 1,
                "rows": [old_row],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ArchiveSizeError):
        migrate_legacy_day(data_dir, "2027-01-01", max_day_bytes=1, now_fn=lambda: NOW)
    assert (day_dir / "cboe_SPY.json").exists()
    assert json.loads((day_dir / "index.json").read_text(encoding="utf-8"))["size_limit_ok"] is False


def test_run_archive_validates_date_and_symbols(tmp_path):
    data_dir = tmp_path / "data" / "options"
    transport = FakeTransport(_ok_handler)
    with pytest.raises(ValueError):
        run_archive(data_dir, date_str="2027/01/01", symbols=["SPY"], transport=transport)
    with pytest.raises(ValueError):
        run_archive(data_dir, date_str="2027-01-01", symbols=["SPY", "bad-symbol"], transport=transport)
    with pytest.raises(ValueError):
        run_archive(data_dir, date_str="2027-01-01", symbols=[], transport=transport)
    assert transport.calls == []
    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["spy", "SPY", "QQQ"],
        transport=FakeTransport(_ok_handler),
        now_fn=lambda: NOW,
    )
    assert [row["symbol"] for row in result["rows"]] == [
        "SPY",
        "SPY",
        "SPY",
        "QQQ",
        "QQQ",
        "QQQ",
    ]


def test_default_date_uses_utc_now_fn(tmp_path):
    data_dir = tmp_path / "data" / "options"
    result = run_archive(
        data_dir,
        symbols=["SPY"],
        transport=FakeTransport(_ok_handler),
        now_fn=lambda: NOW,
    )
    assert result["date"] == "2027-01-01"
    assert (data_dir / "2027-01-01" / "index.json").exists()
    assert (data_dir / "2027-01-01" / "chains.parquet").exists()
    assert (data_dir / "2027-01-01" / "gex.parquet").exists()


def test_cli_help_works_with_pythonpath_src():
    repo = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    proc = subprocess.run(
        [sys.executable, "scripts/data/options_archive.py", "--help"],
        cwd=str(repo),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "--date" in proc.stdout
    assert "--data-dir" in proc.stdout
    assert "--max-day-bytes" in proc.stdout
    assert "--migrate-legacy" in proc.stdout


def test_archive_splits_two_roots_and_keeps_single_root_without_combined(tmp_path):
    data_dir = tmp_path / "data" / "options"

    def cboe_two_roots():
        payload = {
            "timestamp": "2026-12-31 21:00:00",
            "data": {
                "symbol": "_SPY",
                "current_price": 100.0,
                "options": [
                    {
                        "option": "SPY270115P00090000",
                        "gamma": 0.02,
                        "open_interest": 100,
                    },
                    {
                        "option": "SPY270115C00110000",
                        "gamma": 0.04,
                        "open_interest": 100,
                    },
                    {
                        "option": "B1SPY270115C00100000",
                        "gamma": 0.01,
                        "open_interest": 50,
                    },
                ],
            },
        }
        return json.dumps(payload).encode("utf-8")

    def single_root_aapl():
        payload = {
            "timestamp": "2026-12-31 21:00:00",
            "data": {
                "symbol": "AAPL",
                "current_price": 100.0,
                "options": [
                    {
                        "option": "AAPL270115C00100000",
                        "gamma": 0.01,
                        "open_interest": 10,
                    }
                ],
            },
        }
        return json.dumps(payload).encode("utf-8")

    def handler(call):
        url = call["url"]
        if "cdn.cboe.com" in url and "SPY" in url:
            return 200, {}, cboe_two_roots()
        if "cdn.cboe.com" in url and "AAPL" in url:
            return 200, {}, single_root_aapl()
        if "gexClosingSnapshotSummary" in url:
            ticker = url.split("ticker=", 1)[1]
            return 200, {}, _gex_body(ticker)
        if "optionsFlowClosingSnapshotSummary" in url:
            ticker = url.split("ticker=", 1)[1]
            return 200, {}, _flow_body(ticker)
        raise AssertionError(f"unexpected URL {url}")

    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY", "AAPL"],
        transport=FakeTransport(handler),
        now_fn=lambda: NOW,
    )
    assert result["status"] == "ok"
    assert result["stored"] == 6
    day_dir = data_dir / "2027-01-01"
    chains = _read_chains(day_dir)
    assert list(pq.read_table(day_dir / "chains.parquet").column_names) == CHAINS_COLUMNS
    assert sorted(row["option_root"] for row in chains if row["symbol"] == "SPY") == [
        "B1SPY",
        "SPY",
        "SPY",
    ]
    assert [row["option_root"] for row in chains if row["symbol"] == "AAPL"] == [
        "AAPL"
    ]

    table = pq.read_table(day_dir / "gex.parquet")
    assert list(table.column_names) == GEX_COLUMNS
    gex = table.to_pylist()
    spy_rows = [row for row in gex if row["symbol"] == "SPY"]
    assert [(row["option_root"], row["scope"]) for row in spy_rows] == [
        ("B1SPY", "root"),
        ("SPY", "root"),
        ("both_roots", "both_roots"),
    ]
    by_root = {row["option_root"]: row for row in spy_rows}
    assert by_root["B1SPY"]["call_gex"] == pytest.approx(5_000.0)
    assert by_root["B1SPY"]["total_gex"] is None
    assert by_root["SPY"]["call_gex"] == pytest.approx(40_000.0)
    assert by_root["SPY"]["put_gex"] == pytest.approx(-20_000.0)
    assert by_root["SPY"]["net_gex"] == pytest.approx(20_000.0)
    assert by_root["SPY"]["total_gex"] == -13391557368.07
    assert by_root["SPY"]["snapshot_date"] == "2026-12-31"
    assert by_root["both_roots"]["net_gex"] == pytest.approx(25_000.0)
    assert by_root["both_roots"]["total_open_interest"] == 250
    assert by_root["both_roots"]["total_gex"] is None
    assert by_root["both_roots"]["snapshot_date"] is None

    aapl_rows = [row for row in gex if row["symbol"] == "AAPL"]
    assert [(row["option_root"], row["scope"]) for row in aapl_rows] == [
        ("AAPL", "root")
    ]
    assert not any(row["scope"] == "both_roots" for row in aapl_rows)
    assert aapl_rows[0]["total_gex"] == -13391557368.07
    assert aapl_rows[0]["net_gex"] == pytest.approx(1_000.0)


def test_cli_migrate_legacy_and_size_guard_exit_codes(tmp_path):
    def make_legacy_day(data_dir: Path) -> Path:
        day_dir = data_dir / "2027-01-01"
        day_dir.mkdir(parents=True)
        body = _cboe_body("SPY")
        (day_dir / "cboe_SPY.json").write_bytes(body)
        (day_dir / "index.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "date": "2027-01-01",
                    "symbols": ["SPY"],
                    "http_calls": 1,
                    "rows": [
                        {
                            "source": "cboe",
                            "feed": "option_chain",
                            "symbol": "SPY",
                            "url": CBOE_URL_TEMPLATE.format(symbol="SPY"),
                            "http_status": 200,
                            "status": "stored",
                            "file": "cboe_SPY.json",
                            "bytes": len(body),
                            "sha256": hashlib.sha256(body).hexdigest(),
                            "error": None,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        return day_dir

    repo = Path(__file__).resolve().parents[1]
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    fail_data = tmp_path / "fail" / "data" / "options"
    fail_day = make_legacy_day(fail_data)
    failed = subprocess.run(
        [
            sys.executable,
            "scripts/data/options_archive.py",
            "--migrate-legacy",
            "--date",
            "2027-01-01",
            "--data-dir",
            str(fail_data),
            "--max-day-bytes",
            "1",
        ],
        cwd=str(repo),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert failed.returncode == 2
    assert "size limit" in failed.stderr.lower()
    assert (fail_day / "cboe_SPY.json").exists()

    ok_data = tmp_path / "ok" / "data" / "options"
    ok_day = make_legacy_day(ok_data)
    ok = subprocess.run(
        [
            sys.executable,
            "scripts/data/options_archive.py",
            "--migrate-legacy",
            "--date",
            "2027-01-01",
            "--data-dir",
            str(ok_data),
        ],
        cwd=str(repo),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert ok.returncode == 0, ok.stderr
    assert "stored_bytes=" in ok.stdout
    assert "size_limit_ok=True" in ok.stdout
    assert (ok_day / "chains.parquet").exists()
    assert not (ok_day / "cboe_SPY.json").exists()
