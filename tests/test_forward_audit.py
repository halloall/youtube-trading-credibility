"""Offline tests for the call-by-call forward audit."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from forward.audit import (
    AUDIT_COLUMNS,
    audit_calls,
    build_forward_audit,
    claim_target_or_text,
    summarize_audit,
    write_call_audit,
    write_call_audit_csv,
)
from scripts.forward.audit_calls import main as audit_main
from scripts.site.build_site import render_forward_audit_page

REPO_ROOT = Path(__file__).resolve().parents[1]
DATES = [day.date() for day in pd.bdate_range("2025-01-02", periods=300)]


def _write_daily(root: Path, ticker: str, opens: list[float], closes: list[float]) -> None:
    path = root / "data" / "daily" / f"ticker={ticker}"
    path.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            "date": [date.fromisoformat(d.isoformat()) for d in DATES],
            "open": opens,
            "close": closes,
        }
    ).to_parquet(path / "part.parquet", index=False)


def _write_claim_file(root: Path, slug: str, claim_id: str, payload: dict) -> None:
    path = root / "data" / "claims" / slug / f"{claim_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _make_audit_root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    for path in (
        root / "data" / "claims",
        root / "data" / "forward",
        root / "data" / "daily",
    ):
        path.mkdir(parents=True, exist_ok=True)

    _write_daily(root, "SPY", [300.0] * 300, [303.0] * 300)
    _write_daily(root, "MIX", [100.0] * 300, [100.0] * 300)
    mix_path = root / "data" / "daily" / "ticker=MIX" / "part.parquet"
    mix = pd.read_parquet(mix_path)
    closes = [100.0] * 300
    closes[5] = 110.0       # 1 week: +10% (entry is bar 1 open 100)
    closes[21] = 105.0      # 1 month: +5%
    closes[63] = 108.0      # 1 quarter: +8%
    closes[252] = 50.0      # 1 year: -50%
    mix["close"] = closes
    mix.to_parquet(mix_path, index=False)
    _write_daily(root, "DOWN", [100.0] * 300, [90.0] * 300)
    _write_daily(root, "AAA", [100.0] * 300, [110.0] * 300)

    first_day = DATES[0].isoformat()
    calls = [
        {
            "call_id": "mix1:MIX",
            "claim_id": "mix1",
            "channel": "Beat Channel",
            "channel_id": "UCbeat",
            "title": "Mix target video",
            "source_type": "video",
            "source_id": "vidmix1",
            "source_url": "https://www.youtube.com/watch?v=vidmix1",
            "direction": "long",
            "asset": "MIX",
            "benchmark": "SPY",
            "call_date": first_day,
            "date_source": "claim",
            "repeat_count": 1,
            # Deliberately wrong stored values: the audit must recompute them.
            "horizons": {"1w": {"status": "no_next_bar"}},
        },
        {
            "call_id": "mix2:MIX",
            "claim_id": "mix2",
            "channel": "Beat Channel",
            "channel_id": "UCbeat",
            "title": "Mix repeat video",
            "source_type": "video",
            "source_id": "vidmix2",
            "source_url": "https://www.youtube.com/watch?v=vidmix2",
            "direction": "long",
            "asset": "MIX",
            "benchmark": "SPY",
            "call_date": first_day,
            "date_source": "claim",
            "repeat_count": 1,
            "horizons": {},
        },
        {
            "call_id": "down1:DOWN",
            "claim_id": "down1",
            "channel": "Miss Channel",
            "channel_id": "UCmiss",
            "title": "DOWN blog post",
            "source_type": "blog",
            "source_id": "postdown1",
            "source_url": "https://example.test/down",
            "direction": "long",
            "asset": "DOWN",
            "benchmark": "SPY",
            "call_date": first_day,
            "date_source": "claim",
            "repeat_count": 2,
            "horizons": {},
        },
        {
            "call_id": "open1:AAA",
            "claim_id": "open1",
            "channel": "Open Channel",
            "channel_id": "UCopen",
            "title": "AAA open horizon call",
            "source_type": "video",
            "source_id": "vidopen1",
            "source_url": "https://www.youtube.com/watch?v=vidopen1",
            "direction": "long",
            "asset": "AAA",
            "benchmark": "SPY",
            "call_date": DATES[280].isoformat(),
            "date_source": "video",
            "repeat_count": 1,
            "horizons": {},
        },
        {
            "call_id": "nodata1:AAA",
            "claim_id": "nodata1",
            "channel": "No Data Channel",
            "channel_id": "UCnodata",
            "title": "Latest bar call",
            "source_type": "video",
            "source_id": "vidnodata",
            "source_url": "https://www.youtube.com/watch?v=vidnodata",
            "direction": "long",
            "asset": "AAA",
            "benchmark": "SPY",
            "call_date": DATES[-1].isoformat(),
            "date_source": "claim",
            "repeat_count": 1,
            "horizons": {},
        },
    ]
    (root / "data" / "forward" / "calls.json").write_text(
        json.dumps(calls, ensure_ascii=False), encoding="utf-8"
    )
    claims = [
        {
            "claim_id": "mix1",
            "channel": "Beat Channel",
            "channel_id": "UCbeat",
            "channel_slug": "beat-channel",
            "source_type": "video",
            "source_id": "vidmix1",
            "title": "Mix target video",
            "direction": "long",
            "assets": ["MIX"],
            "published_at": f"{first_day}T00:00:00Z",
            "target_rule": "Target $150",
        },
        {
            "claim_id": "mix2",
            "channel": "Beat Channel",
            "channel_id": "UCbeat",
            "channel_slug": "beat-channel",
            "source_type": "video",
            "source_id": "vidmix2",
            "title": "Mix repeat video",
            "direction": "long",
            "assets": ["MIX"],
            "published_at": f"{first_day}T00:00:00Z",
            "entry_rule": "Buy MIX breakout",
        },
        {
            "claim_id": "down1",
            "channel": "Miss Channel",
            "channel_id": "UCmiss",
            "channel_slug": "miss-channel",
            "source_type": "blog",
            "source_id": "postdown1",
            "title": "DOWN blog post",
            "direction": "long",
            "assets": ["DOWN"],
            "published_at": f"{first_day}T00:00:00Z",
        },
        {
            "claim_id": "open1",
            "channel": "Open Channel",
            "channel_id": "UCopen",
            "channel_slug": "open-channel",
            "source_type": "video",
            "source_id": "vidopen1",
            "title": "AAA open horizon call",
            "direction": "long",
            "assets": ["AAA"],
            "published_at": f"{DATES[280].isoformat()}T00:00:00Z",
            "entry_rule": "Buy AAA breakout",
        },
    ]
    with (root / "data" / "claims" / "index.jsonl").open("w", encoding="utf-8") as handle:
        for claim in claims:
            handle.write(json.dumps(claim, ensure_ascii=False) + "\n")
    _write_claim_file(
        root,
        "miss-channel",
        "down1",
        {"claim_id": "down1", "quoted_text": "DOWN will fall."},
    )
    return root


def test_audit_recomputes_every_horizon_from_daily_bars(tmp_path: Path):
    root = _make_audit_root(tmp_path)
    rows, through = audit_calls(root)
    assert through == DATES[-1].isoformat()
    assert len(rows) == 5
    by_id = {row["call_id"]: row for row in rows}

    mix = by_id["mix1:MIX"]
    assert mix["entry_date"] == DATES[1].isoformat()
    assert mix["entry_price"] == pytest.approx(100.0)
    assert mix["status_1w"] == "scored"
    assert mix["data_available_1w"] == "yes"
    assert mix["realised_return_1w"] == pytest.approx(0.10)
    assert mix["directional_return_1w"] == pytest.approx(0.10)
    assert mix["hit_1w"] == "hit"
    assert mix["realised_return_1m"] == pytest.approx(0.05)
    assert mix["hit_1m"] == "hit"
    assert mix["realised_return_1q"] == pytest.approx(0.08)
    assert mix["hit_1q"] == "hit"
    assert mix["realised_return_1y"] == pytest.approx(-0.50)
    assert mix["hit_1y"] == "miss"
    # Benchmark SPY is +1% at every horizon; excess = raw - benchmark.
    assert mix["excess_return_1w"] == pytest.approx(0.09)

    down = by_id["down1:DOWN"]
    assert down["realised_return_1w"] == pytest.approx(-0.10)
    assert down["directional_return_1w"] == pytest.approx(-0.10)
    assert down["hit_1w"] == "miss"
    assert down["hit_1y"] == "miss"
    assert down["video"] == "postdown1"
    assert down["source_type"] == "blog"

    opened = by_id["open1:AAA"]
    assert opened["status_1w"] == "scored"
    assert opened["hit_1w"] == "hit"
    for key in ("1m", "1q", "1y"):
        assert opened[f"status_{key}"] == "open"
        assert opened[f"data_available_{key}"] == "no"
        assert opened[f"hit_{key}"] == ""
        assert opened[f"realised_return_{key}"] is None

    no_data = by_id["nodata1:AAA"]
    for key in ("1w", "1m", "1q", "1y"):
        assert no_data[f"status_{key}"] == "no_next_bar"
        assert no_data[f"data_available_{key}"] == "no"
        assert no_data[f"hit_{key}"] == ""


def test_target_or_claim_text_priority(tmp_path: Path):
    root = _make_audit_root(tmp_path)
    rows, _ = audit_calls(root)
    by_id = {row["call_id"]: row for row in rows}
    assert by_id["mix1:MIX"]["target_or_claim_text"] == "Target $150"
    assert by_id["mix2:MIX"]["target_or_claim_text"] == "Buy MIX breakout"
    assert by_id["down1:DOWN"]["target_or_claim_text"] == "DOWN will fall."
    assert by_id["open1:AAA"]["target_or_claim_text"] == "Buy AAA breakout"
    assert by_id["nodata1:AAA"]["target_or_claim_text"] == "Latest bar call"

    direct = claim_target_or_text(
        root,
        {"target_rule": "  First target  ", "quoted_text": "quote"},
        {"title": "title"},
    )
    assert direct == "First target"


def test_csv_contains_required_fields_and_availability(tmp_path: Path, capsys):
    root = _make_audit_root(tmp_path)
    path, summary = write_call_audit(root)
    assert path == root / "data" / "forward" / "call_audit.csv"
    assert summary["calls_audited"] == 5
    for required in (
        "channel",
        "video",
        "call_date",
        "ticker",
        "direction",
        "target_or_claim_text",
        "data_available_1w",
        "hit_1w",
        "realised_return_1w",
        "data_available_1y",
        "hit_1y",
        "realised_return_1y",
    ):
        assert required in AUDIT_COLUMNS
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 5
    by_id = {row["call_id"]: row for row in rows}
    mix = by_id["mix1:MIX"]
    assert mix["target_or_claim_text"] == "Target $150"
    assert mix["video"] == "vidmix1"
    assert mix["hit_1w"] == "hit"
    assert mix["data_available_1w"] == "yes"
    assert float(mix["realised_return_1w"]) == pytest.approx(0.10)
    assert mix["hit_1y"] == "miss"
    assert mix["data_available_1y"] == "yes"
    assert float(mix["realised_return_1y"]) == pytest.approx(-0.50)
    opened = by_id["open1:AAA"]
    assert opened["status_1m"] == "open"
    assert opened["data_available_1m"] == "no"
    assert opened["hit_1m"] == ""
    assert opened["realised_return_1m"] == ""
    nodata = by_id["nodata1:AAA"]
    assert nodata["data_available_1w"] == "no"
    assert nodata["status_1w"] == "no_next_bar"

    assert audit_main(["--root", str(root)]) == 0
    printed = capsys.readouterr().out
    assert "for 5 calls" in printed
    assert "calls with no stored data at any horizon: 1" in printed


def test_summary_per_channel_findings_and_examples(tmp_path: Path):
    root = _make_audit_root(tmp_path)
    dataset = build_forward_audit(root)
    summary = dataset["summary"]
    assert summary["calls_audited"] == 5
    assert summary["calls_with_no_stored_data"] == 1
    assert summary["price_data_through"] == DATES[-1].isoformat()

    channels = {row["channel"]: row for row in summary["channels"]}
    assert set(channels) == {
        "Beat Channel",
        "Miss Channel",
        "Open Channel",
        "No Data Channel",
    }
    beat = channels["Beat Channel"]
    assert beat["calls"] == 2
    assert beat["horizons"]["1w"]["n"] == 2
    assert beat["horizons"]["1w"]["hit_rate"] == pytest.approx(1.0)
    assert beat["horizons"]["1w"]["median_realised_return"] == pytest.approx(0.10)
    assert beat["horizons"]["1y"]["n"] == 2
    assert beat["horizons"]["1y"]["hit_rate"] == pytest.approx(0.0)
    assert beat["calls_with_no_stored_data"] == 0
    assert channels["No Data Channel"]["calls_with_no_stored_data"] == 1
    assert channels["No Data Channel"]["no_stored_data_share"] == pytest.approx(1.0)
    assert channels["Open Channel"]["horizons"]["1m"]["no_data"] == 1
    assert channels["Open Channel"]["horizons"]["1m"]["no_data_share"] == pytest.approx(1.0)

    assert summary["totals"]["calls"] == 5
    assert summary["totals"]["calls_with_no_stored_data"] == 1
    assert summary["totals"]["horizons"]["1w"]["n"] == 4
    assert summary["totals"]["horizons"]["1w"]["hit_rate"] == pytest.approx(0.75)
    assert summary["totals"]["horizons"]["1y"]["n"] == 3
    assert summary["totals"]["horizons"]["1y"]["no_data"] == 2

    findings = summary["findings"]
    assert [c["channel"] for c in findings["coin_flip_beat"]] == [
        "Beat Channel",
        "Open Channel",
    ]
    assert [c["channel"] for c in findings["coin_flip_not_beat"]] == ["Miss Channel"]
    assert [c["channel"] for c in findings["no_1w_data"]] == ["No Data Channel"]
    assert len(findings["contradictions"]) == 1
    contradiction = findings["contradictions"][0]
    assert contradiction["channel"] == "Beat Channel"
    assert contradiction["week"]["n"] == 2
    assert contradiction["year"]["n"] == 2

    examples = summary["examples"]
    assert len(examples) == 4
    assert [row["call_id"] for row in examples] == [
        "mix1:MIX",
        "mix2:MIX",
        "open1:AAA",
        "down1:DOWN",
    ]
    assert [row["example_group"] for row in examples] == [
        "biggest right",
        "biggest right",
        "biggest right",
        "biggest wrong",
    ]
    assert [row["example_rank"] for row in examples] == [1, 2, 3, 1]
    assert examples[-1]["directional_return_1w"] == pytest.approx(-0.10)
    assert summary["fees_applied"] is False
    assert "5 bp" in summary["fees_note"] and "2 bp" in summary["fees_note"]


def test_audit_page_has_tables_links_and_findings(tmp_path: Path):
    root = _make_audit_root(tmp_path)
    dataset = build_forward_audit(root)
    html = render_forward_audit_page(dataset)
    assert "<h1>Forward calls: did they come true</h1>" in html
    assert "<h2>Per-channel audit</h2>" in html
    assert "Calls with no stored data" in html
    assert "100.0% (1/1)" in html  # No Data Channel calls without any horizon
    assert "Beat Channel" in html
    assert "../channels/UCbeat.html" in html
    assert "../channels/UCmiss.html" in html
    assert "<h2>20 example calls checked</h2>" in html
    assert "Biggest right #1" in html
    assert "Biggest wrong #1" in html
    assert "Target $150" in html
    assert "DOWN will fall." in html
    assert "Video / source" in html
    assert "Data available" in html
    assert "<h2>Findings</h2>" in html
    assert "Beat a coin flip at 1 week" in html
    assert "100.0% (n=2; 2 hits)" in html
    assert "1 year against 1 week" in html
    assert "1 week 100.0% (n=2; 2 hits) vs 1 year 0.0% (n=2; 0 hits)." in html
    assert "thin sample" in html
    assert "5 bp" in html and "2 bp" in html
    assert "No fees or slippage are applied" in html


def test_committed_call_audit_csv_matches_stored_calls():
    calls = json.loads(
        (REPO_ROOT / "data" / "forward" / "calls.json").read_text(encoding="utf-8")
    )
    csv_path = REPO_ROOT / "data" / "forward" / "call_audit.csv"
    assert csv_path.is_file()
    with csv_path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == len(calls)
    assert len(rows) > 0
    for column in (
        "channel",
        "video",
        "call_date",
        "ticker",
        "direction",
        "target_or_claim_text",
        "data_available_1w",
        "realised_return_1w",
        "hit_1w",
        "data_available_1m",
        "realised_return_1m",
        "hit_1m",
        "data_available_1q",
        "realised_return_1q",
        "hit_1q",
        "data_available_1y",
        "realised_return_1y",
        "hit_1y",
    ):
        assert column in rows[0]
    for row in rows:
        assert row["channel"]
        if row["source_type"] == "video":
            assert row["video"]
        else:
            assert row["video"] or row["source_url"]
        assert row["call_date"]
        assert row["ticker"]
        assert row["direction"] in ("long", "short")
        assert row["target_or_claim_text"]
        for key in ("1w", "1m", "1q", "1y"):
            assert row[f"data_available_{key}"] in ("yes", "no")
            if row[f"data_available_{key}"] == "yes":
                assert row[f"hit_{key}"] in ("hit", "miss")
                assert row[f"realised_return_{key}"] != ""
            else:
                assert row[f"hit_{key}"] == ""
                assert row[f"realised_return_{key}"] == ""
    summary = summarize_audit(rows, "2026-12-29")
    assert summary["calls_audited"] == len(rows)
    if len(rows) >= 20:
        assert len(summary["examples"]) == 20
        assert [row["example_group"] for row in summary["examples"]] == [
            "biggest right"
        ] * 10 + ["biggest wrong"] * 10
    html = render_forward_audit_page({"summary": summary})
    assert "<h1>Forward calls: did they come true</h1>" in html
    assert "20 example calls checked" in html
    assert "Per-channel audit" in html
    assert "Findings" in html
