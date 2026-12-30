"""Offline tests for forward-return scoring."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from scripts.forward.fetch_video_dates import parse_publish_date
from scripts.forward.score_calls import main as forward_main
from scripts.site.build_site import render_forward_section
from forward.aliases import load_asset_aliases
from forward.scorer import (
    benchmark_for_ticker,
    check_forward_price_freshness,
    rebuild_summary_from_calls,
    run_forward_scoring,
    score_from_root,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

DATES = [
    date(2026, 1, 2),
    date(2026, 1, 5),
    date(2026, 1, 6),
    date(2026, 1, 7),
    date(2026, 1, 8),
    date(2026, 1, 9),
]


def _write_daily(root: Path, ticker: str, opens: list[float], closes: list[float]) -> None:
    path = root / "data" / "daily" / f"ticker={ticker}"
    path.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"date": DATES, "open": opens, "close": closes}).to_parquet(
        path / "part.parquet", index=False
    )


def _base_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for path in (
        root / "data" / "claims",
        root / "data" / "youtube",
        root / "data" / "blog",
    ):
        path.mkdir(parents=True, exist_ok=True)
    # AAA: entry Jan 5 open 100, Jan 9 close 110 -> +10%.
    _write_daily(root, "AAA", [90, 100, 101, 102, 103, 104], [91, 102, 104, 106, 108, 110])
    # SPY: entry Jan 5 open 200, Jan 9 close 210 -> +5%.
    _write_daily(root, "SPY", [400, 200, 201, 202, 203, 204], [401, 202, 204, 206, 208, 210])
    # BBB: entry Jan 5 open 100, Jan 9 close 90 -> -10%.
    _write_daily(root, "BBB", [10, 100, 100, 100, 100, 100], [10, 95, 90, 90, 90, 90])
    # BTC-USD: entry Jan 5 open 100, Jan 9 close 110 -> +10%.
    _write_daily(root, "BTC-USD", [90, 100, 101, 102, 103, 104], [91, 102, 104, 106, 108, 110])
    return root


def _claim(
    claim_id: str,
    channel: str,
    direction: str,
    assets: list[str],
    published_at: str | None,
    *,
    source_id: str | None = None,
    source_type: str = "video",
) -> dict:
    return {
        "claim_id": claim_id,
        "channel": channel,
        "channel_id": f"UC{channel.replace(' ', '')}",
        "source_type": source_type,
        "source_id": source_id or f"vid{claim_id}",
        "source_url": f"https://www.youtube.com/watch?v={source_id or claim_id}",
        "published_at": published_at,
        "title": f"claim {claim_id}",
        "assets": assets,
        "direction": direction,
        "asset_class": "crypto" if "BTC" in assets else "equity",
    }


def _write_inputs(
    root: Path,
    claims: list[dict],
    catalog: list[dict] | None = None,
    blog: list[dict] | None = None,
) -> None:
    with (root / "data" / "claims" / "index.jsonl").open("w", encoding="utf-8") as fh:
        for claim in claims:
            fh.write(json.dumps(claim, ensure_ascii=False) + "\n")
    with (root / "data" / "youtube" / "catalog.jsonl").open("w", encoding="utf-8") as fh:
        for row in catalog or []:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    with (root / "data" / "blog" / "index.jsonl").open("w", encoding="utf-8") as fh:
        for row in blog or []:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def test_known_answer_long_and_open_horizons(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = [
        _claim("long1", "Stock Channel", "long", ["AAA"], "2026-01-02T12:00:00Z"),
    ]
    _write_inputs(root, claims)

    calls, summary = score_from_root(root)
    assert len(calls) == 1
    call = calls[0]
    assert call["call_id"] == "long1:AAA"
    assert call["call_date"] == "2026-01-02"
    assert call["date_source"] == "claim"
    assert call["entry_date"] == "2026-01-05"
    assert call["entry_price"] == pytest.approx(100.0)
    assert call["benchmark"] == "SPY"
    assert call["status"] == "scored"

    one_week = call["horizons"]["1w"]
    assert one_week["status"] == "scored"
    assert one_week["exit_date"] == "2026-01-09"
    assert one_week["raw_return"] == pytest.approx(0.10)
    assert one_week["benchmark_return"] == pytest.approx(0.05)
    assert one_week["excess_return"] == pytest.approx(0.05)
    assert one_week["directional_return"] == pytest.approx(0.10)
    assert one_week["right"] is True

    for key in ("1m", "1q", "1y"):
        assert call["horizons"][key]["status"] == "open"
        assert "raw_return" not in call["horizons"][key]

    channel = next(c for c in summary["channels"] if c["name"] == "Stock Channel")
    assert channel["calls"] == 1
    h1w = channel["horizons"]["1w"]
    assert h1w["n"] == 1
    assert h1w["hit_rate"] == pytest.approx(1.0)
    assert h1w["average_excess_return"] == pytest.approx(0.05)
    assert h1w["median_excess_return"] == pytest.approx(0.05)
    assert h1w["small_sample"] is True
    assert "Too small to mean anything" in h1w["confidence_note"]
    assert "minimum 30" in h1w["confidence_note"]
    assert channel["horizons"]["1m"]["n"] == 0
    assert channel["horizons"]["1m"]["open_calls"] == 1
    assert summary["fees_applied"] is False
    assert "No fees or slippage" in summary["fees_note"]


def test_known_answer_short_and_benchmark_choice(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = [
        _claim("short1", "Short Channel", "short", ["BBB"], "2026-01-02T12:00:00Z"),
        _claim("crypto1", "Crypto Channel", "long", ["BTC"], "2026-01-02T12:00:00Z"),
    ]
    _write_inputs(root, claims)

    assert benchmark_for_ticker("AAA") == "SPY"
    assert benchmark_for_ticker("BTC-USD") == "BTC-USD"

    calls, summary = score_from_root(root)
    by_id = {call["call_id"]: call for call in calls}

    short_call = by_id["short1:BBB"]
    assert short_call["benchmark"] == "SPY"
    short_week = short_call["horizons"]["1w"]
    assert short_week["raw_return"] == pytest.approx(-0.10)
    assert short_week["benchmark_return"] == pytest.approx(0.05)
    assert short_week["directional_return"] == pytest.approx(0.10)
    assert short_week["excess_return"] == pytest.approx(-0.15)
    assert short_week["right"] is True

    crypto_call = by_id["crypto1:BTC-USD"]
    assert crypto_call["asset"] == "BTC-USD"
    assert crypto_call["benchmark"] == "BTC-USD"
    crypto_week = crypto_call["horizons"]["1w"]
    assert crypto_week["raw_return"] == pytest.approx(0.10)
    assert crypto_week["benchmark_return"] == pytest.approx(0.10)
    assert crypto_week["excess_return"] == pytest.approx(0.0)
    assert crypto_week["right"] is True

    short_channel = next(c for c in summary["channels"] if c["name"] == "Short Channel")
    assert short_channel["horizons"]["1w"]["hit_rate"] == pytest.approx(1.0)
    crypto_channel = next(c for c in summary["channels"] if c["name"] == "Crypto Channel")
    assert crypto_channel["horizons"]["1w"]["average_excess_return"] == pytest.approx(0.0)


def test_open_horizon_no_next_bar_and_catalog_date(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = [
        _claim("open1", "Open Channel", "long", ["AAA"], "2026-01-08T12:00:00Z"),
        _claim("nonext", "Open Channel", "long", ["AAA"], "2026-01-09T12:00:00Z"),
        _claim("catfallback", "Catalog Channel", "long", ["AAA"], None, source_id="vid-cat"),
    ]
    catalog = [{"video_id": "vid-cat", "published_at": "2026-01-02T15:00:00Z"}]
    _write_inputs(root, claims, catalog)

    calls, summary = score_from_root(root)
    by_id = {call["call_id"]: call for call in calls}
    open_call = by_id["open1:AAA"]
    assert open_call["entry_date"] == "2026-01-09"
    assert open_call["entry_price"] == pytest.approx(104.0)
    assert open_call["status"] == "open"
    assert open_call["horizons"]["1w"]["status"] == "open"
    assert all(open_call["horizons"][key]["status"] == "open" for key in ("1w", "1m", "1q", "1y"))

    nonext_call = by_id["nonext:AAA"]
    assert nonext_call["status"] == "no_next_bar"
    assert nonext_call["entry_date"] is None
    assert all(
        nonext_call["horizons"][key]["status"] == "no_next_bar"
        for key in ("1w", "1m", "1q", "1y")
    )

    catalog_call = by_id["catfallback:AAA"]
    assert catalog_call["date_source"] == "video"
    assert catalog_call["call_date"] == "2026-01-02"
    assert catalog_call["horizons"]["1w"]["raw_return"] == pytest.approx(0.10)

    open_channel = next(c for c in summary["channels"] if c["name"] == "Open Channel")
    assert open_channel["calls"] == 2
    h1w = open_channel["horizons"]["1w"]
    assert h1w["n"] == 0
    assert h1w["open_calls"] == 1
    assert h1w["no_next_bar_calls"] == 1
    assert h1w["hit_rate"] is None
    assert h1w["small_sample"] is True
    assert "0 scored calls" in h1w["confidence_note"]

    catalog_channel = next(c for c in summary["channels"] if c["name"] == "Catalog Channel")
    assert catalog_channel["horizons"]["1w"]["n"] == 1


def test_date_source_post_and_upload_date_field(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = [
        _claim(
            "post1",
            "Post Channel",
            "long",
            ["AAA"],
            None,
            source_id="post-1",
            source_type="telegram",
        ),
        _claim(
            "vidfield",
            "Video Field Channel",
            "long",
            ["AAA"],
            None,
            source_id="vid-upload",
        ),
    ]
    catalog = [{"video_id": "vid-upload", "upload_date": "20260102"}]
    blog = [{"item_id": "post-1", "published_at": "2026-01-02T15:00:00Z"}]
    _write_inputs(root, claims, catalog, blog)

    calls, summary = score_from_root(root)
    by_id = {call["call_id"]: call for call in calls}
    post_call = by_id["post1:AAA"]
    assert post_call["date_source"] == "post"
    assert post_call["call_date"] == "2026-01-02"
    assert post_call["horizons"]["1w"]["raw_return"] == pytest.approx(0.10)
    video_call = by_id["vidfield:AAA"]
    assert video_call["date_source"] == "video"
    assert video_call["call_date"] == "2026-01-02"
    assert summary["date_source_split"] == {"claim": 0, "video": 1, "post": 1, "none": 0}


def test_missing_source_date_is_excluded_and_counted(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = [
        _claim("undated", "Undated Channel", "long", ["AAA"], None, source_id="vid-missing"),
        _claim(
            "undatedpost",
            "Undated Channel",
            "long",
            ["AAA"],
            None,
            source_id="post-missing",
            source_type="telegram",
        ),
        _claim("nodata", "Undated Channel", "short", ["NQ"], "2026-01-02T12:00:00Z"),
    ]
    catalog = [{"video_id": "vid-missing", "published_at": None, "title": "no date field here"}]
    blog = [{"item_id": "post-missing", "published_at": None}]
    _write_inputs(root, claims, catalog, blog)

    calls, summary = score_from_root(root)
    assert calls == []
    assert summary["input_counts"]["directional_claims"] == 3
    assert summary["input_counts"]["directional_with_stored_asset"] == 2
    assert summary["input_counts"]["directional_without_stored_asset"] == 1
    assert summary["input_counts"]["directional_missing_source_date"] == 2
    assert summary["excluded"]["missing_source_date_by_channel"] == {"Undated Channel": 2}
    assert summary["date_source_split"] == {"claim": 0, "video": 0, "post": 0, "none": 2}
    assert summary["channels"] == []


def test_small_sample_threshold_and_large_sample_note(tmp_path: Path):
    root = _base_root(tmp_path)
    # 29 calls stay too small; 30 calls trigger the t-like note.
    for count, expected_small in ((29, True), (30, False)):
        claims = [
            _claim(f"c{i:02d}", "Many Channel", "long", ["AAA"], "2026-01-02T12:00:00Z")
            for i in range(count)
        ]
        _write_inputs(root, claims)
        _calls, summary = score_from_root(root)
        h1w = summary["channels"][0]["horizons"]["1w"]
        assert h1w["n"] == count
        assert h1w["small_sample"] is expected_small
        if expected_small:
            assert "Too small to mean anything" in h1w["confidence_note"]
            assert "minimum 30" in h1w["confidence_note"]
        else:
            assert "Too small" not in h1w["confidence_note"]
            assert "t-like" in h1w["confidence_note"]


def test_cli_writes_outputs_and_site_table_marks_small_samples(tmp_path: Path, capsys):
    root = _base_root(tmp_path)
    claims = [
        _claim("long1", "Stock Channel", "long", ["AAA"], "2026-01-02T12:00:00Z"),
    ]
    _write_inputs(root, claims)

    assert forward_main(["--root", str(root)]) == 0
    printed = capsys.readouterr().out
    assert "eligible_calls=1" in printed
    assert "scored_1w=1" in printed
    assert "scored_1m=0" in printed

    out = root / "data" / "forward"
    calls = json.loads((out / "calls.json").read_text(encoding="utf-8"))
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    md = (out / "summary.md").read_text(encoding="utf-8")
    assert calls[0]["call_id"] == "long1:AAA"
    assert summary["channels"][0]["horizons"]["1w"]["n"] == 1
    assert "No fees or slippage are applied" in md
    assert "TOO SMALL" in md
    assert "| 1 week (5 trading days) | 1 |" in md

    html = render_forward_section(summary)
    assert "Forward returns after calls" in html
    assert "No fees or slippage are applied" in html
    assert "Date source split: claim=1, video=0, post=0, none=0" in html
    assert "measured in 2023, not today" in html
    assert "100.0% (n=1)" in html
    assert "+5.00% (n=1)" in html
    assert "Too small to trust: n=1 &lt; 30." in html
    assert "Stock Channel" in html
    assert "A forward hit rate is a separate track record" in html
    assert "does not move a channel's red/black/gray band on its own" in html


def test_alias_map_common_names_indices_crypto_metals_and_chinese():
    aliases = load_asset_aliases()
    available = {
        "SPY",
        "QQQ",
        "DIA",
        "IWM",
        "GLD",
        "USO",
        "BTC-USD",
        "ETH-USD",
        "NVDA",
        "AAPL",
        "MSFT",
    }
    expected = {
        "GOLD": "GLD",
        "GLD": "GLD",
        "XAU": "GLD",
        "黄金": "GLD",
        "黃金": "GLD",
        "CL": "USO",
        "WTI": "USO",
        "USO": "USO",
        "原油": "USO",
        "crude": "USO",
        "S&P 500": "SPY",
        "标普500": "SPY",
        "標普": "SPY",
        "ES": "SPY",
        "Nasdaq 100": "QQQ",
        "纳指": "QQQ",
        "納指": "QQQ",
        "NQ": "QQQ",
        "Dow": "DIA",
        "道琼斯": "DIA",
        "道瓊斯": "DIA",
        "Russell 2000": "IWM",
        "罗素2000": "IWM",
        "羅素2000": "IWM",
        "Bitcoin": "BTC-USD",
        "BTC": "BTC-USD",
        "比特币": "BTC-USD",
        "比特幣": "BTC-USD",
        "Ethereum": "ETH-USD",
        "ETH": "ETH-USD",
        "以太坊": "ETH-USD",
        "以太幣": "ETH-USD",
        "Apple": "AAPL",
        "苹果": "AAPL",
        "蘋果": "AAPL",
        "$NVDA": "NVDA",
        "NVDA": "NVDA",
    }
    for asset, ticker in expected.items():
        result = aliases.resolve_asset(asset, available)
        assert result.ticker == ticker, (asset, result)
        assert result.reason == "mapped"

    assert aliases.scan_text("$NVDA is breaking out", available).ticker == "NVDA"
    assert aliases.scan_text("S&P 500 looks strong", available).ticker == "SPY"
    assert aliases.scan_text("黃金走勢", available).ticker == "GLD"
    assert aliases.scan_text("以太坊反彈", available).ticker == "ETH-USD"
    assert aliases.scan_text("WTI 原油", available).ticker == "USO"

    ambiguous = aliases.scan_text("美元走強", available)
    assert ambiguous.ticker is None
    assert ambiguous.reason == "no_asset"
    assert ambiguous.detail.startswith("ambiguous")
    assert "dollar" in ambiguous.detail

    multi = aliases.scan_text("Bitcoin and Gold both look good", available)
    assert multi.ticker is None
    assert multi.reason == "no_asset"
    assert "more than one asset" in multi.detail
    assert "BTC-USD" in multi.detail and "GLD" in multi.detail

    unknown = aliases.resolve_asset("DXY", available)
    assert unknown.ticker == "DXY"
    assert unknown.reason == "unknown_ticker"


def test_dedup_same_idea_per_video_keeps_repeat_count(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = []
    for index in range(3):
        claim = _claim(
            f"dup{index}",
            "Dedup Channel",
            "long",
            ["AAA"],
            "2026-01-02T12:00:00Z",
            source_id="vid-same",
        )
        claim["entry_rule"] = "Buy when price closes above the 20-day high."
        claim["stop_rule"] = "Stop below the prior low."
        claims.append(claim)
    other_video = _claim(
        "othervid",
        "Dedup Channel",
        "long",
        ["AAA"],
        "2026-01-02T12:00:00Z",
        source_id="vid-other",
    )
    other_video["entry_rule"] = "Buy when price closes above the 20-day high."
    other_video["stop_rule"] = "Stop below the prior low."
    claims.append(other_video)
    other_idea = _claim(
        "otheridea",
        "Dedup Channel",
        "long",
        ["AAA"],
        "2026-01-02T12:00:00Z",
        source_id="vid-same",
    )
    other_idea["entry_rule"] = "Buy the dip at the 50-day moving average."
    claims.append(other_idea)
    _write_inputs(root, claims)

    calls, summary = score_from_root(root)
    assert len(calls) == 3
    assert summary["input_counts"]["calls_before_dedup"] == 5
    assert summary["input_counts"]["eligible_calls"] == 3
    assert summary["dedup"]["removed"] == 2
    assert summary["dedup"]["remaining"] == 3
    assert summary["dedup"]["removed_by_channel"] == {"Dedup Channel": 2}
    assert summary["dedup"]["remaining_by_channel"] == {"Dedup Channel": 3}
    merged = [call for call in calls if call["repeat_count"] > 1]
    assert len(merged) == 1
    assert merged[0]["repeat_count"] == 3
    assert merged[0]["repeat_claim_ids"] == ["dup0", "dup1", "dup2"]
    channel = summary["channels"][0]
    assert channel["calls"] == 3
    assert channel["horizons"]["1w"]["n"] == 3


def test_scoring_edge_cases_missing_price_unknown_ticker_date_before_first_bar(
    tmp_path: Path,
):
    root = _base_root(tmp_path)
    _write_daily(root, "ZERO", [0, 0, 0, 0, 0, 0], [1, 1, 1, 1, 1, 1])
    claims = [
        _claim("before", "Edge Channel", "long", ["AAA"], "2025-12-01T12:00:00Z"),
        _claim("unknownticker", "Edge Channel", "long", ["ZZZZ"], "2026-01-02T12:00:00Z"),
        _claim("missingprice", "Edge Channel", "long", ["ZERO"], "2026-01-02T12:00:00Z"),
    ]
    _write_inputs(root, claims)

    calls, summary = score_from_root(root)
    by_id = {call["call_id"]: call for call in calls}
    before = by_id["before:AAA"]
    assert before["call_date"] == "2025-12-01"
    assert before["entry_date"] == "2026-01-02"
    assert before["entry_price"] == pytest.approx(90.0)
    assert before["horizons"]["1w"]["status"] == "scored"
    assert before["horizons"]["1w"]["exit_date"] == "2026-01-08"
    assert before["horizons"]["1w"]["raw_return"] == pytest.approx(108.0 / 90.0 - 1.0)

    missing = by_id["missingprice:ZERO"]
    assert missing["entry_date"] == "2026-01-05"
    assert missing["entry_price"] == pytest.approx(0.0)
    assert missing["status"] == "missing_price"
    assert missing["horizons"]["1w"]["status"] == "missing_price"
    assert "raw_return" not in missing["horizons"]["1w"]

    assert "unknownticker:ZZZZ" not in by_id
    assert summary["excluded"]["by_reason"]["unknown_ticker"] == 1
    assert any(
        row["claim_id"] == "unknownticker" and row["reason"] == "unknown_ticker"
        for row in summary["excluded"]["claims"]
    )
    outcomes = summary["horizon_outcomes"]["1w"]
    assert outcomes["scored"] == 1
    assert outcomes["out_by_reason"]["unknown_ticker"] == 1
    assert outcomes["out_by_reason"]["no_price_on_date"] == 1
    assert outcomes["out_by_reason"]["no_asset"] == 0
    assert outcomes["out_by_reason"]["no_date"] == 0


def test_video_dates_file_supplies_missing_catalog_upload_date(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = [
        _claim("watchdate", "Watch Date Channel", "long", ["AAA"], None, source_id="vid-watch"),
    ]
    catalog = [{"video_id": "vid-watch", "published_at": None, "title": "no catalog date"}]
    _write_inputs(root, claims, catalog)
    forward_dir = root / "data" / "forward"
    forward_dir.mkdir(parents=True, exist_ok=True)
    (forward_dir / "video_dates.json").write_text(
        json.dumps(
            {
                "vid-watch": {
                    "date": "2026-01-02",
                    "published_at": "2026-01-02T00:00:00Z",
                    "source": "YouTube watch page publishDate",
                }
            }
        ),
        encoding="utf-8",
    )

    calls, summary = score_from_root(root)
    assert len(calls) == 1
    call = calls[0]
    assert call["date_source"] == "video"
    assert call["call_date"] == "2026-01-02"
    assert call["horizons"]["1w"]["status"] == "scored"
    assert call["horizons"]["1w"]["raw_return"] == pytest.approx(0.10)
    assert summary["date_source_split"]["video"] == 1
    assert summary["date_source_split"]["none"] == 0


def test_parse_watch_page_publish_date():
    html = (
        '<script>var x={"publishDate":{"simpleText":"Jul 17, 2026"}};</script>'
    )
    assert parse_publish_date(html) == "2026-07-17"
    assert parse_publish_date('{"publishDate":"2025-03-07T12:00:00Z"}') == "2025-03-07"
    assert parse_publish_date("<html><body>no date here</body></html>") is None


def test_claim_ticker_gains_a_price_when_daily_series_is_added(tmp_path: Path):
    root = _base_root(tmp_path)
    claims = [
        _claim("doge1", "Crypto Caller", "long", ["DOGE"], "2026-01-02T12:00:00Z"),
    ]
    _write_inputs(root, claims)

    calls, summary = score_from_root(root)
    assert calls == []
    assert summary["excluded"]["by_reason"]["unknown_ticker"] == 1
    assert any(row["claim_id"] == "doge1" for row in summary["excluded"]["claims"])

    # Add the daily series the alias now points to (DOGE -> DOGE-USD).
    _write_daily(root, "DOGE-USD", [90, 100, 101, 102, 103, 104], [91, 102, 104, 106, 108, 110])
    calls, summary = score_from_root(root)
    assert len(calls) == 1
    call = calls[0]
    assert call["call_id"] == "doge1:DOGE-USD"
    assert call["asset"] == "DOGE-USD"
    assert call["benchmark"] == "BTC-USD"
    assert call["horizons"]["1w"]["status"] == "scored"
    assert call["horizons"]["1w"]["raw_return"] == pytest.approx(0.10)
    assert summary["excluded"]["by_reason"]["unknown_ticker"] == 0


def test_price_file_freshness_guard_and_rescore(tmp_path: Path, capsys):
    root = _base_root(tmp_path)
    _write_inputs(
        root,
        [_claim("long1", "Stock Channel", "long", ["AAA"], "2026-01-02T12:00:00Z")],
    )
    assert forward_main(["--root", str(root)]) == 0
    capsys.readouterr()

    summary_path = root / "data" / "forward" / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert set(summary["price_files"]) == {"AAA", "SPY"}
    assert summary["price_files"]["AAA"]["exists"] is True
    assert summary["price_files"]["AAA"]["rows"] == len(DATES)
    assert len(summary["price_files"]["AAA"]["sha256"]) == 64
    assert check_forward_price_freshness(root) == []
    assert forward_main(["--root", str(root), "--check-freshness"]) == 0

    # Change the exit close in AAA; hash and stored return become stale.
    _write_daily(root, "AAA", [90, 100, 101, 102, 103, 104], [91, 102, 104, 106, 108, 111])
    stale = check_forward_price_freshness(root)
    assert [row["ticker"] for row in stale] == ["AAA"]
    assert stale[0]["reason"] == "price_file_changed"
    assert stale[0]["stored_rows"] == len(DATES)
    assert stale[0]["current_rows"] == len(DATES)

    assert forward_main(["--root", str(root), "--check-freshness"]) == 1
    captured = capsys.readouterr()
    assert "FAIL: stale forward price inputs" in captured.err
    assert "AAA" in captured.err

    assert forward_main(["--root", str(root)]) == 0
    captured = capsys.readouterr()
    assert "Stale forward price inputs detected and rescored" in captured.out
    assert "AAA" in captured.out
    assert check_forward_price_freshness(root) == []
    assert forward_main(["--root", str(root), "--check-freshness"]) == 0
    calls = json.loads(
        (root / "data" / "forward" / "calls.json").read_text(encoding="utf-8")
    )
    assert calls[0]["horizons"]["1w"]["raw_return"] == pytest.approx(111.0 / 100.0 - 1.0)


def test_freshness_guard_rejects_summary_without_fingerprints(tmp_path: Path):
    root = _base_root(tmp_path)
    _write_inputs(
        root,
        [_claim("long1", "Stock Channel", "long", ["AAA"], "2026-01-02T12:00:00Z")],
    )
    assert forward_main(["--root", str(root)]) == 0
    summary_path = root / "data" / "forward" / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary.pop("price_files", None)
    summary_path.write_text(json.dumps(summary), encoding="utf-8")

    stale = check_forward_price_freshness(root)
    assert stale[0]["reason"] == "missing_price_file_fingerprints"
    assert forward_main(["--root", str(root), "--check-freshness"]) == 1


def test_rebuild_summary_from_stored_calls_after_prune(tmp_path: Path, capsys):
    root = _base_root(tmp_path)
    claims = [
        _claim("keep", "Stock Channel", "long", ["AAA"], "2026-01-02T12:00:00Z"),
        _claim("prune", "Stock Channel", "long", ["AAA"], "2026-01-02T12:00:00Z"),
    ]
    _write_inputs(root, claims)
    assert forward_main(["--root", str(root)]) == 0
    capsys.readouterr()

    calls_path = root / "data" / "forward" / "calls.json"
    stored = json.loads(calls_path.read_text(encoding="utf-8"))
    kept = [call for call in stored if call["claim_id"] == "keep"]
    assert len(kept) == 1
    calls_path.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    assert forward_main(["--root", str(root), "--rebuild-from-calls"]) == 0
    printed = capsys.readouterr().out
    assert "rebuilt forward summary from stored calls" in printed
    assert "eligible_calls=1" in printed

    summary = json.loads((root / "data" / "forward" / "summary.json").read_text(encoding="utf-8"))
    assert summary["input_counts"]["eligible_calls"] == 1
    assert summary["input_counts"]["eligible_claims"] == 1
    assert summary["input_counts"]["calls_before_dedup"] == 1
    assert summary["dedup"]["remaining"] == 1
    assert summary["dedup"]["removed"] == 0
    assert summary["dedup"]["remaining_by_channel"] == {"Stock Channel": 1}
    assert summary["date_source_split"]["claim"] == 1
    assert summary["horizon_outcomes"]["1w"]["scored"] == 1
    assert summary["channels"][0]["calls"] == 1
    assert summary["channels"][0]["horizons"]["1w"]["n"] == 1
    assert set(summary["price_files"]) == {"AAA", "SPY"}
    assert check_forward_price_freshness(root) == []
    assert forward_main(["--root", str(root), "--check-freshness"]) == 0
    md = (root / "data" / "forward" / "summary.md").read_text(encoding="utf-8")
    assert "`eligible_calls`: 1" in md
    assert "remaining: 1" in md


def test_forward_workflow_runs_price_freshness_guard():
    workflow = (REPO_ROOT / ".github" / "workflows" / "forward.yml").read_text(
        encoding="utf-8"
    )
    assert "score_calls.py --check-freshness" in workflow
