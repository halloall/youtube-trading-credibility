"""Fake-HTTP tests for the daily options and GEX archive."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from options_archive.archive import (
    BULLFLOW_FLOW_URL_TEMPLATE,
    BULLFLOW_GEX_URL_TEMPLATE,
    BULLFLOW_HEADERS,
    CBOE_HEADERS,
    CBOE_URL_TEMPLATE,
    DEFAULT_SYMBOLS,
    already_stored,
    cboe_symbol,
    parse_bullflow_flow,
    parse_bullflow_gex,
    parse_cboe_chain,
    run_archive,
)

NOW = datetime(2027, 1, 1, 22, 30, 0, tzinfo=timezone.utc)


def _cboe_body(symbol: str = "SPY") -> bytes:
    payload = {
        "timestamp": "2026-12-31 21:00:00",
        "data": {
            "symbol": symbol,
            "current_price": 722.76,
            "options": [
                {
                    "option": f"{symbol}270115C00750000",
                    "bid": 1.0,
                    "ask": 1.1,
                    "last_trade_price": 1.05,
                    "volume": 10,
                    "gamma": 0.0123,
                    "open_interest": 100,
                },
                {
                    "option": f"{symbol}270115P00700000",
                    "bid": 0.5,
                    "ask": 0.6,
                    "last_trade_price": 0.55,
                    "volume": 5,
                    "gamma": 0.0,
                    "open_interest": 50,
                },
            ],
        },
    }
    # Keep non-canonical whitespace to prove that stored bytes stay unchanged.
    return json.dumps(payload, indent=1).encode("utf-8")


def _gex_body(ticker: str = "SPY", snapshot_date: str = "2026-12-31") -> bytes:
    return json.dumps(
        {
            "response_type": "eod_snapshot_summary",
            "ticker": ticker,
            "snapshot_date": snapshot_date,
            "snapshot_timestamp": f"{snapshot_date}T15:59:34",
            "spot_price": 722.76,
            "total_net_gex": -13391557368.07,
            "top_strikes": [{"strike": 750, "net_gex": 709079438.58}],
        }
    ).encode("utf-8")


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
    # str input works too and does not mutate raw JSON.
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
    }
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


def test_constants_and_ndx_symbol_mapping():
    assert DEFAULT_SYMBOLS == ("SPY", "QQQ", "IWM", "NDX", "AAPL", "GLD", "TSLA", "AMD", "META", "NVDA")
    assert cboe_symbol("NDX") == "_NDX"
    assert cboe_symbol("spy") == "SPY"
    assert CBOE_HEADERS["Referer"] == "https://www.cboe.com/"
    assert "Mozilla" in CBOE_HEADERS["User-Agent"]
    assert "Accept" in CBOE_HEADERS
    assert "api-key" not in {k.lower() for k in BULLFLOW_HEADERS}
    assert CBOE_URL_TEMPLATE == "https://cdn.cboe.com/api/global/delayed_quotes/options/{symbol}.json"
    assert BULLFLOW_GEX_URL_TEMPLATE == "https://api.bullflow.io/v1/gexClosingSnapshotSummary?ticker={ticker}"
    assert BULLFLOW_FLOW_URL_TEMPLATE == "https://api.bullflow.io/v1/optionsFlowClosingSnapshotSummary?ticker={ticker}"


def test_run_archive_stores_raw_bytes_unchanged_and_writes_index_metadata(tmp_path):
    data_dir = tmp_path / "data" / "options"
    transport = FakeTransport(_ok_handler)
    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["SPY", "NDX"],
        transport=transport,
        timeout=17.0,
        now_fn=lambda: NOW,
    )

    assert result["status"] == "ok"
    assert result["date"] == "2027-01-01"
    assert result["stored"] == 6
    assert result["failed"] == 0
    assert result["total"] == 6
    assert result["http_calls"] == 6
    assert len(result["rows"]) == 6
    assert len(transport.calls) == 6
    assert all(call["method"] == "GET" for call in transport.calls)
    assert all(call["timeout"] == 17.0 for call in transport.calls)

    urls = [call["url"] for call in transport.calls]
    assert urls[0] == CBOE_URL_TEMPLATE.format(symbol="SPY")
    assert urls[1] == BULLFLOW_GEX_URL_TEMPLATE.format(ticker="SPY")
    assert urls[2] == BULLFLOW_FLOW_URL_TEMPLATE.format(ticker="SPY")
    assert urls[3] == CBOE_URL_TEMPLATE.format(symbol="_NDX")
    assert urls[4] == BULLFLOW_GEX_URL_TEMPLATE.format(ticker="NDX")
    assert urls[5] == BULLFLOW_FLOW_URL_TEMPLATE.format(ticker="NDX")
    assert transport.calls[0]["headers"]["Referer"] == "https://www.cboe.com/"
    assert "Mozilla" in transport.calls[0]["headers"]["User-Agent"]
    assert transport.calls[3]["headers"]["Referer"] == "https://www.cboe.com/"

    day_dir = data_dir / "2027-01-01"
    expected_files = {
        "cboe_SPY.json": _cboe_body("SPY"),
        "bullflow_gex_SPY.json": _gex_body("SPY"),
        "bullflow_flow_SPY.json": _flow_body("SPY"),
        "cboe_NDX.json": _cboe_body("_NDX"),
        "bullflow_gex_NDX.json": _gex_body("NDX"),
        "bullflow_flow_NDX.json": _flow_body("NDX"),
    }
    rows_by_file = {row["file"]: row for row in result["rows"]}
    for filename, raw in expected_files.items():
        stored = (day_dir / filename).read_bytes()
        assert stored == raw
        row = rows_by_file[filename]
        assert row["status"] == "stored"
        assert row["bytes"] == len(raw)
        assert row["sha256"] == hashlib.sha256(raw).hexdigest()
        assert row["http_status"] == 200
        assert row["error"] is None
        assert row["source"] in {"cboe", "bullflow"}
        assert row["feed"] in {"option_chain", "gex", "options_flow"}
        assert row["symbol"] in {"SPY", "NDX"}
        assert row["url"].startswith("https://")
        assert Path(row["path"]).as_posix().endswith(f"2027-01-01/{filename}")
        assert row["path"].startswith(data_dir.as_posix())

    assert rows_by_file["cboe_NDX.json"]["url"] == CBOE_URL_TEMPLATE.format(symbol="_NDX")
    assert rows_by_file["cboe_SPY.json"]["snapshot_timestamp"] == "2026-12-31 21:00:00"
    assert rows_by_file["cboe_SPY.json"]["option_count"] == 2
    assert rows_by_file["bullflow_gex_SPY.json"]["snapshot_date"] == "2026-12-31"
    assert rows_by_file["bullflow_gex_SPY.json"]["total_net_gex"] == -13391557368.07
    assert rows_by_file["bullflow_flow_SPY.json"]["snapshot_date"] == "2026-12-31"
    assert rows_by_file["bullflow_flow_SPY.json"]["trade_count"] == 1373

    index = json.loads((day_dir / "index.json").read_text(encoding="utf-8"))
    assert index["schema"] == 1
    assert index["date"] == "2027-01-01"
    assert index["generated_at"] == "2027-01-01T22:30:00Z"
    assert index["symbols"] == ["SPY", "NDX"]
    assert index["http_calls"] == 6
    assert index["sources"] == {
        "cboe": {"option_chain_url_template": CBOE_URL_TEMPLATE},
        "bullflow": {
            "gex_url_template": BULLFLOW_GEX_URL_TEMPLATE,
            "flow_url_template": BULLFLOW_FLOW_URL_TEMPLATE,
        },
    }
    assert index["summary"] == {"total": 6, "stored": 6, "failed": 0, "status": "ok"}
    assert len(index["rows"]) == 6
    assert index["rows"] == result["rows"]
    # Data file directory contains only source JSON files plus the index.
    assert sorted(p.name for p in day_dir.iterdir()) == sorted(list(expected_files) + ["index.json"])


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

    rows = {(row["symbol"], row["feed"]): row for row in result["rows"]}
    failed_cboe = rows[("SPY", "option_chain")]
    assert failed_cboe["status"] == "failed"
    assert failed_cboe["http_status"] == 503
    assert failed_cboe["error"] == "HTTP 503"
    assert failed_cboe["file"] is None
    assert failed_cboe["path"] is None
    assert failed_cboe["bytes"] == 0
    assert failed_cboe["sha256"] is None
    assert not (data_dir / "2027-01-01" / "cboe_SPY.json").exists()

    failed_flow = rows[("SPY", "options_flow")]
    assert failed_flow["http_status"] == 403
    assert failed_flow["status"] == "failed"
    assert failed_flow["error"] == "HTTP 403"
    failed_qqq_flow = rows[("QQQ", "options_flow")]
    assert failed_qqq_flow["http_status"] == 500
    assert failed_qqq_flow["error"] == "HTTP 500"

    assert rows[("SPY", "gex")]["status"] == "stored"
    assert rows[("QQQ", "option_chain")]["status"] == "stored"
    assert rows[("QQQ", "gex")]["status"] == "stored"
    assert (data_dir / "2027-01-01" / "bullflow_gex_SPY.json").exists()
    assert (data_dir / "2027-01-01" / "cboe_QQQ.json").exists()
    index = json.loads((data_dir / "2027-01-01" / "index.json").read_text(encoding="utf-8"))
    assert index["summary"] == {"total": 6, "stored": 3, "failed": 3, "status": "partial"}
    assert len(index["rows"]) == 6


def test_malformed_200_json_is_failed_and_not_stored(tmp_path):
    data_dir = tmp_path / "data" / "options"

    def handler(call):
        url = call["url"]
        if "cdn.cboe.com" in url:
            return 200, {}, b"not json"
        if "gexClosingSnapshotSummary" in url:
            return 200, {}, _flow_body("SPY")  # wrong response_type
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
    day_dir = data_dir / "2027-01-01"
    assert sorted(p.name for p in day_dir.iterdir()) == ["index.json"]
    assert all(row["status"] == "failed" for row in result["rows"])
    assert all(row["http_status"] == 200 for row in result["rows"])
    assert all(row["error"].startswith("parse failed:") for row in result["rows"])
    assert all(row["file"] is None and row["sha256"] is None and row["bytes"] == 0 for row in result["rows"])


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
    assert (data_dir / "2027-01-01" / "bullflow_gex_SPY.json").exists()
    assert (data_dir / "2027-01-01" / "bullflow_flow_SPY.json").exists()


def test_skip_guard_skips_when_todays_snapshot_already_stored(tmp_path):
    data_dir = tmp_path / "data" / "options"
    day_dir = data_dir / "2027-01-01"
    day_dir.mkdir(parents=True)
    raw = _cboe_body("SPY")
    (day_dir / "cboe_SPY.json").write_bytes(raw)
    index = {
        "schema": 1,
        "date": "2027-01-01",
        "rows": [
            {
                "source": "cboe",
                "feed": "option_chain",
                "symbol": "SPY",
                "status": "stored",
                "file": "cboe_SPY.json",
                "path": (day_dir / "cboe_SPY.json").as_posix(),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "http_status": 200,
                "url": CBOE_URL_TEMPLATE.format(symbol="SPY"),
            }
        ],
        "summary": {"total": 1, "stored": 1, "failed": 0, "status": "ok"},
    }
    index_text = json.dumps(index, indent=2) + "\n"
    (day_dir / "index.json").write_text(index_text, encoding="utf-8")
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
    assert result == {
        "status": "skipped",
        "reason": "already_stored",
        "date": "2027-01-01",
        "http_calls": 0,
        "stored": 0,
        "failed": 0,
        "total": 0,
        "rows": [],
    }
    assert transport.calls == []
    assert (day_dir / "index.json").read_text(encoding="utf-8") == index_text
    assert (day_dir / "cboe_SPY.json").read_bytes() == raw
    assert sorted(p.name for p in day_dir.iterdir()) == ["cboe_SPY.json", "index.json"]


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
    assert (day_dir / "cboe_SPY.json").exists()
    assert (day_dir / "bullflow_gex_SPY.json").exists()
    assert (day_dir / "bullflow_flow_SPY.json").exists()
    assert json.loads((day_dir / "index.json").read_text(encoding="utf-8"))["summary"]["status"] == "ok"


def test_already_stored_is_false_for_missing_file_or_invalid_index(tmp_path):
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
                        "file": "cboe_SPY.json",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    # The file named in the index is missing.
    assert already_stored(data_dir, "2027-01-01") is False
    (day_dir / "cboe_SPY.json").write_bytes(b"{}")
    assert already_stored(data_dir, "2027-01-01") is True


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
    # Duplicate and lowercase symbols are normalized, preserving order.
    result = run_archive(
        data_dir,
        date_str="2027-01-01",
        symbols=["spy", "SPY", "QQQ"],
        transport=FakeTransport(_ok_handler),
        now_fn=lambda: NOW,
    )
    assert [row["symbol"] for row in result["rows"]] == ["SPY", "SPY", "SPY", "QQQ", "QQQ", "QQQ"]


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
