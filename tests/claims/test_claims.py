"""Offline tests for the rule-based claim extractor (Phase 3)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from claims.exporter import export_claims_parquet
from claims.extractor import (
    claim_window,
    extract_claims,
    extract_claimed_numbers,
    parse_chinese_number,
    split_sentences,
)
from claims.runner import build_report, format_report, run_extract
from claims.schema import load_schema, validate_claim
from claims.storage import load_index

FIXTURES = Path(__file__).parent / "fixtures"
POSITIVE_FIXTURES = [
    "zh_macd_transcript.json",
    "zh_ma_transcript.json",
    "en_video.json",
    "telegram_luoni.json",
    "article_blog.json",
]
NEGATIVE_FIXTURE = "negative_news.json"


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def fixture_meta(data: dict) -> dict:
    keys = (
        "channel",
        "channel_id",
        "source_type",
        "source_id",
        "source_url",
        "published_at",
        "title",
        "language",
    )
    return {k: data.get(k) for k in keys}


def extract_fixture(name: str) -> list[dict]:
    data = load_fixture(name)
    return extract_claims(data["text"], fixture_meta(data))


def test_six_fixtures_exist_and_negative_yields_nothing():
    names = {p.name for p in FIXTURES.glob("*.json")}
    assert names == set(POSITIVE_FIXTURES + [NEGATIVE_FIXTURE])
    for name in POSITIVE_FIXTURES:
        assert len(extract_fixture(name)) >= 1, name
    assert extract_fixture(NEGATIVE_FIXTURE) == []


def test_claims_validate_against_json_schema():
    schema = load_schema()
    assert schema["$schema"].startswith("https://json-schema.org/")
    for name in POSITIVE_FIXTURES:
        for claim in extract_fixture(name):
            assert validate_claim(claim, schema) == [], name

    claim = extract_fixture("en_video.json")[0]
    bad = dict(claim)
    bad["confidence"] = 1.5
    assert validate_claim(bad, schema)
    bad = dict(claim)
    bad["source_type"] = "unknown"
    assert validate_claim(bad, schema)
    bad = dict(claim)
    bad.pop("claim_id")
    assert validate_claim(bad, schema)
    bad = dict(claim)
    bad["extra"] = 1
    assert validate_claim(bad, schema)


def test_claimed_numbers_chinese_forms():
    assert parse_chinese_number("一万") == 10000
    assert parse_chinese_number("1万") == 10000
    assert parse_chinese_number("10万") == 100000
    assert parse_chinese_number("十万") == 100000
    assert parse_chinese_number("两千二百二十二") == 2222
    assert parse_chinese_number("2.5万") == 25000
    assert parse_chinese_number("四") == 4
    assert parse_chinese_number("二十二") == 22

    numbers = extract_claimed_numbers("胜率百分之七十五，一共出了四次，收益翻倍，从2022年7月测到现在。")
    assert numbers["win_rate_pct"] == 75.0
    assert numbers["trade_count"] == 4
    assert numbers["multiple"] == 2.0
    assert numbers["period"] and "2022年7月" in numbers["period"]
    assert numbers["raw"]


def test_claim_window_cut_is_two_before_and_two_after():
    text = (
        "First sentence here. Second sentence here. Third sentence here. "
        "Buy SPY on 15m breakout when price breaks the high with a stop loss below the low and take profit at 2R. "
        "Fifth sentence here. Sixth sentence here. Seventh sentence here."
    )
    sentences = split_sentences(text)
    assert len(sentences) == 7
    rule_index = next(i for i, s in enumerate(sentences) if s.startswith("Buy SPY"))
    claims = extract_claims(
        text,
        {
            "channel": "Test",
            "channel_id": "UC_TEST",
            "source_type": "video",
            "source_id": "WINDOW",
            "source_url": "",
            "published_at": None,
            "title": "Window",
            "language": "en",
        },
    )
    assert len(claims) == 1
    expected = claim_window(sentences, rule_index)
    assert claims[0]["quoted_text"] == expected
    quote = claims[0]["quoted_text"]
    assert "Second sentence here" in quote
    assert "Third sentence here" in quote
    assert "Fifth sentence here" in quote
    assert "Sixth sentence here" in quote
    assert "First sentence here" not in quote
    assert "Seventh sentence here" not in quote


def test_claim_window_at_start_drops_missing_before_sentences():
    text = (
        "Buy QQQ on the daily chart when price breaks the high with a stop loss below the low and target 2R. "
        "Second sentence here. Third sentence here. Fourth sentence here."
    )
    sentences = split_sentences(text)
    claims = extract_claims(
        text,
        {
            "channel": "Test",
            "channel_id": "UC_TEST",
            "source_type": "video",
            "source_id": "WINDOW_START",
            "source_url": "",
            "published_at": None,
            "title": "Window start",
            "language": "en",
        },
    )
    assert len(claims) == 1
    assert claims[0]["quoted_text"] == claim_window(sentences, 0)
    assert "Second sentence here" in claims[0]["quoted_text"]
    assert "Third sentence here" in claims[0]["quoted_text"]
    assert "Fourth sentence here" not in claims[0]["quoted_text"]


def test_chinese_unpunctuated_transcript_splits_into_units():
    text = "大家好 今天聊一个简单的策略 " + " ".join(["我们看比特币四小时图"] * 20)
    sentences = split_sentences(text)
    assert len(sentences) > 1
    assert all(len(s) <= 70 for s in sentences)


def test_chinese_long_text_cuts_at_commas_and_keeps_rule_whole():
    text = (
        "今天讲一个很长的策略说明，当价格突破前高并且成交量放大时买入，"
        "跌破二十日均线就止损，目标看到前高上方两个点，仓位控制在一成以内，"
        "这段文字足够长所以需要在逗号处切开，方便把引文控制在合理长度以内。"
    )
    sentences = split_sentences(text)
    assert len(sentences) > 1
    assert any(s == "当价格突破前高并且成交量放大时买入" for s in sentences)
    claims = extract_claims(
        text,
        {
            "channel": "Test",
            "channel_id": "UC_TEST",
            "source_type": "video",
            "source_id": "COMMA_CUT",
            "source_url": "",
            "published_at": None,
            "title": "Comma cut",
            "language": "zh-Hans",
        },
    )
    assert claims
    for claim in claims:
        if "买入" in claim["quoted_text"]:
            assert "当价格突破前高并且成交量放大时买入" in claim["quoted_text"]


def test_quote_cap_is_about_400_chars_and_keeps_rule_whole():
    filler = (
        "This is a long context sentence used to test the quote length cap "
        "because five such sentences together would be far longer than four hundred characters."
    )
    rule = (
        "Buy SPY on the 15m chart when price breaks the high with a stop loss below the low "
        "and take profit at 2R."
    )
    text = " ".join([filler, filler, rule, filler, filler])
    sentences = split_sentences(text)
    rule_index = next(i for i, s in enumerate(sentences) if s.startswith("Buy SPY"))
    claims = extract_claims(
        text,
        {
            "channel": "Test",
            "channel_id": "UC_TEST",
            "source_type": "video",
            "source_id": "QUOTE_CAP",
            "source_url": "",
            "published_at": None,
            "title": "Quote cap",
            "language": "en",
        },
    )
    assert len(claims) == 1
    quote = claims[0]["quoted_text"]
    assert len(quote) <= 400
    assert rule in quote
    assert quote == claim_window(sentences, rule_index)
    assert quote.endswith(rule) or quote.startswith(rule)


def test_scan_config_excludes_recap_and_prunes(tmp_path: Path):
    _video_path, _item_path = _write_runner_fixtures(tmp_path)
    data_dir = tmp_path / "data"
    sources_file = data_dir / "youtube" / "sources.yaml"
    config_file = tmp_path / "claims_sources.yaml"
    config_file.write_text(
        "version: 1\n"
        "default_scan: true\n"
        "channels:\n"
        "  - name: Brooks Trading Course\n"
        "    slug: brooks-trading-course\n"
        "    channel_id: UC2-JF8X_LDFEtSa3Ohfwvpg\n"
        "    scan: false\n"
        "    source_types:\n"
        "      blog: false\n"
        "  - name: The Rumers\n"
        "    slug: the-rumers\n"
        "    channel_id: UCehQbRD_hqaurXYn0rFyNYA\n"
        "    scan: true\n",
        encoding="utf-8",
    )

    first = run_extract(
        source="all",
        data_dir=data_dir,
        sources_file=sources_file,
        config_path=None,
        now="2026-12-29T00:00:00Z",
    )
    assert first["counters"]["sources_processed"] == 2
    rows = load_index(data_dir)
    brooks_rows = [r for r in rows if r["channel_slug"] == "brooks-trading-course"]
    assert brooks_rows
    brooks_count = len(brooks_rows)

    second = run_extract(
        source="all",
        data_dir=data_dir,
        sources_file=sources_file,
        config_path=config_file,
        now="2026-12-29T00:10:00Z",
    )
    assert second["counters"]["sources_excluded"] == 1
    assert second["counters"]["claims_pruned_excluded"] == brooks_count
    rows_after = load_index(data_dir)
    assert rows_after
    assert all(r["channel_slug"] == "the-rumers" for r in rows_after)
    assert not list((data_dir / "claims" / "brooks-trading-course").glob("*.json"))
    processed = json.loads((data_dir / "claims" / "processed.json").read_text(encoding="utf-8"))
    assert not any(k.startswith("blog:") for k in processed["sources"])

    report = build_report(data_dir, view="testable")
    assert set(report["by_channel"]) == {"the-rumers"}


def test_review_markdown_lists_needs_human_with_decision_line(tmp_path: Path):
    data = tmp_path / "data"
    channel_dir = data / "youtube" / "transcripts" / "UC_TEST"
    channel_dir.mkdir(parents=True)
    row = {
        "video_id": "NEEDS_HUMAN",
        "channel_id": "UC_TEST",
        "channel_name": "Test Channel",
        "title": "No asset rule",
        "published_at": "2026-12-29T00:00:00Z",
        "url": "https://example.com/v",
        "language": "en",
        "text": "When the MACD shows divergence, buy and place a stop loss below the low.",
    }
    (channel_dir / "2026-12.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    sources_file = data / "youtube" / "sources.yaml"
    sources_file.write_text("channels: []\n", encoding="utf-8")

    summary = run_extract(
        source="youtube",
        data_dir=data,
        sources_file=sources_file,
        config_path=None,
        now="2026-12-29T00:00:00Z",
    )
    assert summary["counters"]["claims_created"] == 1
    review_file = data / "claims" / "review" / "needs-human.md"
    text = review_file.read_text(encoding="utf-8")
    assert "Test Channel" in text
    assert "confidence:" in text
    assert "quote:" in text
    assert "decision:" in text
    assert "MACD" in text
    manifest = json.loads((data / "claims" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["review_markdown"]["count"] == 1

    report_default = build_report(data)
    assert report_default["view"] == "testable"
    assert report_default["view_claims"] == 0
    assert report_default["hidden_not_testable"] == 1
    assert "hidden not_testable=1" in format_report(report_default)
    report_all = build_report(data, view="all")
    assert report_all["view_claims"] == 1

    parquet = export_claims_parquet(data, compression_level=3)
    table = pytest.importorskip("pyarrow.parquet").read_table(parquet["path"])
    assert table.column("testability_rank").to_pylist() == [2]


def test_zh_macd_fixture_fields():
    claims = extract_fixture("zh_macd_transcript.json")
    assert len(claims) == 1
    claim = claims[0]
    assert claim["source_type"] == "video"
    assert claim["asset_class"] == "crypto"
    assert "BTC" in claim["assets"]
    assert claim["timeframe"] == "4h"
    assert claim["direction"] == "long"
    assert "divergence" in claim["filters"]
    assert claim["entry_rule"] and "买入" in claim["entry_rule"]
    assert claim["stop_rule"] and "止损" in claim["stop_rule"]
    assert claim["target_rule"] and "目标" in claim["target_rule"]
    assert claim["risk_rule"] and "仓位" in claim["risk_rule"]
    assert claim["costs_mentioned"] is True
    assert claim["claimed_numbers"]["trade_count"] == 4
    assert claim["claimed_numbers"]["win_rate_pct"] == 75.0
    assert "2022年7月" in claim["claimed_numbers"]["period"]
    assert claim["testability"] == "testable"
    assert claim["confidence"] >= 0.8
    assert claim["review"] == "pending"
    assert claim["extractor"] == "rule_based"
    assert len(claim["claim_id"]) == 16


def test_en_video_fixture_fields():
    claims = extract_fixture("en_video.json")
    assert claims
    assert all(c["source_type"] == "video" for c in claims)
    with_asset = [c for c in claims if "SPY" in c["assets"]]
    assert with_asset and all(c["asset_class"] == "etf" for c in with_asset)
    assert any(c["timeframe"] == "15m" for c in claims)
    assert any("breakout" in c["filters"] for c in claims)
    assert any(c["claimed_numbers"]["win_rate_pct"] == 61.0 for c in claims)
    assert any(c["claimed_numbers"]["return_pct"] == 18.0 for c in claims)
    assert any(c["claimed_numbers"]["trade_count"] == 140 for c in claims)
    assert any(c["claimed_numbers"]["period"] == "from 2021-01 to 2025-12" for c in claims)
    assert any(c["costs_mentioned"] for c in claims)
    assert any(c["testability"] == "testable" for c in claims)


def test_telegram_and_article_fixtures():
    telegram_claims = extract_fixture("telegram_luoni.json")
    assert telegram_claims
    assert all(c["source_type"] == "telegram" for c in telegram_claims)
    with_gold = [c for c in telegram_claims if "GOLD" in c["assets"]]
    assert with_gold and all(c["asset_class"] == "futures" for c in with_gold)
    assert any(c["timeframe"] == "1h" for c in telegram_claims)
    assert any(c["claimed_numbers"]["trade_count"] == 3 for c in telegram_claims)
    assert any(c["testability"] == "testable" for c in telegram_claims)

    article_claims = extract_fixture("article_blog.json")
    assert article_claims
    assert all(c["source_type"] == "blog" for c in article_claims)
    with_qqq = [c for c in article_claims if "QQQ" in c["assets"]]
    assert with_qqq and all(c["asset_class"] == "etf" for c in with_qqq)
    assert any(c["timeframe"] == "daily" for c in article_claims)
    assert any(c["claimed_numbers"]["win_rate_pct"] == 55.0 for c in article_claims)
    assert any(c["claimed_numbers"]["trade_count"] == 85 for c in article_claims)
    assert any("atr" in c["filters"] for c in article_claims)
    assert any("ema" in c["filters"] for c in article_claims)
    assert any(c["testability"] == "testable" for c in article_claims)


def test_claim_without_asset_and_timeframe_is_not_testable():
    text = "When the MACD shows divergence, buy and place a stop loss below the low."
    claims = extract_claims(
        text,
        {
            "channel": "Test",
            "channel_id": "UC_TEST",
            "source_type": "video",
            "source_id": "NO_ASSET",
            "source_url": "",
            "published_at": None,
            "title": "No asset",
            "language": "en",
        },
    )
    assert len(claims) == 1
    claim = claims[0]
    assert claim["assets"] == []
    assert claim["timeframe"] is None
    assert claim["testability"] == "not_testable"
    assert claim["confidence"] <= 0.2
    assert claim["review"] == "needs_human"


def _write_runner_fixtures(root: Path) -> tuple[Path, Path]:
    data = root / "data"
    (data / "youtube" / "transcripts" / "UCehQbRD_hqaurXYn0rFyNYA").mkdir(parents=True)
    (data / "youtube" / "sources.yaml").write_text(
        "channels:\n"
        "  - name: The Rumers\n"
        "    channel_id: UCehQbRD_hqaurXYn0rFyNYA\n"
        "    slug: the-rumers\n"
        "  - name: Brooks Trading Course\n"
        "    channel_id: UC2-JF8X_LDFEtSa3Ohfwvpg\n"
        "    slug: brooks-trading-course\n",
        encoding="utf-8",
    )
    video = load_fixture("en_video.json")
    video_row = {
        "video_id": video["source_id"],
        "channel_id": video["channel_id"],
        "channel_name": video["channel"],
        "title": video["title"],
        "published_at": video["published_at"],
        "duration": 120,
        "url": video["source_url"],
        "description": "",
        "language": video["language"],
        "transcript_source": "manual",
        "fetched_at": "2026-12-29T00:00:00Z",
        "text": video["text"],
        "segments": [],
    }
    video_path = data / "youtube" / "transcripts" / video["channel_id"] / "2026-12.jsonl"
    video_path.write_text(json.dumps(video_row, ensure_ascii=False) + "\n", encoding="utf-8")

    article = load_fixture("article_blog.json")
    slug = "brooks-trading-course"
    item_id = article["source_id"]
    blog_dir = data / "blog" / slug
    blog_dir.mkdir(parents=True)
    blog_item = {
        "item_id": item_id,
        "channel_id": article["channel_id"],
        "channel_name": article["channel"],
        "channel_slug": slug,
        "title": article["title"],
        "published_at": article["published_at"],
        "url": article["source_url"],
        "source_type": "rss",
        "source_url": "https://www.brookstradingcourse.com/feed/",
        "language": article["language"],
        "match": "different_content",
        "fetched_at": "2026-12-29T00:00:00Z",
        "char_count": len(article["text"]),
        "text": article["text"],
    }
    item_path = blog_dir / f"{item_id}.json"
    item_path.write_text(json.dumps(blog_item, ensure_ascii=False), encoding="utf-8")
    index_row = {k: v for k, v in blog_item.items() if k != "text"}
    (data / "blog" / "index.jsonl").write_text(
        json.dumps(index_row, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return video_path, item_path


def test_runner_incremental_idempotent_and_force(tmp_path: Path):
    video_path, item_path = _write_runner_fixtures(tmp_path)
    video_hash = hashlib.sha256(video_path.read_bytes()).hexdigest()
    item_hash = hashlib.sha256(item_path.read_bytes()).hexdigest()
    data_dir = tmp_path / "data"
    sources_file = data_dir / "youtube" / "sources.yaml"

    dry = run_extract(
        source="all",
        data_dir=data_dir,
        sources_file=sources_file,
        config_path=None,
        dry_run=True,
        now="2026-12-29T00:00:00Z",
    )
    assert dry["counters"]["sources_processed"] == 2
    dry_claims = dry["counters"]["claims_created"]
    assert dry_claims > 0
    assert not (data_dir / "claims").exists()

    first = run_extract(
        source="all",
        data_dir=data_dir,
        sources_file=sources_file,
        config_path=None,
        now="2026-12-29T00:00:00Z",
    )
    total = first["counters"]["claims_created"]
    assert first["counters"]["sources_processed"] == 2
    assert total == dry_claims
    assert first["totals_after"]["claims"] == total
    assert first["totals_after"]["sources_processed"] == 2
    index_file = data_dir / "claims" / "index.jsonl"
    manifest_file = data_dir / "claims" / "manifest.json"
    assert index_file.exists() and manifest_file.exists()
    rows_after_first = [json.loads(l) for l in index_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows_after_first) == total
    claim_files_first = sorted((data_dir / "claims").glob("*/*.json"))
    assert len(claim_files_first) == total
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert manifest["totals"]["claims"] == total
    assert manifest["by_testability"]["testable"] > 0
    assert manifest["by_channel"]["the-rumers"]["total"] > 0
    assert manifest["by_channel"]["brooks-trading-course"]["total"] > 0

    # Second run: both sources are skipped, nothing changes.
    second = run_extract(
        source="all",
        data_dir=data_dir,
        sources_file=sources_file,
        config_path=None,
        now="2026-12-29T00:10:00Z",
    )
    assert second["counters"]["sources_processed"] == 0
    assert second["counters"]["sources_skipped"] == 2
    assert second["counters"]["claims_created"] == 0
    rows_after_second = [json.loads(l) for l in index_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert rows_after_second == rows_after_first
    assert len(list((data_dir / "claims").glob("*/*.json"))) == total

    # Force run: old claims for the source are replaced, no duplicates remain.
    forced = run_extract(
        source="all",
        data_dir=data_dir,
        sources_file=sources_file,
        config_path=None,
        force=True,
        now="2026-12-29T00:20:00Z",
    )
    assert forced["counters"]["claims_removed"] == total
    assert forced["counters"]["claims_created"] == total
    assert forced["counters"]["claims_duplicates"] == 0
    rows_after_force = [json.loads(l) for l in index_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(rows_after_force) == total
    assert {r["claim_id"] for r in rows_after_force} == {r["claim_id"] for r in rows_after_first}
    assert len(list((data_dir / "claims").glob("*/*.json"))) == total

    # Inputs were never modified.
    assert hashlib.sha256(video_path.read_bytes()).hexdigest() == video_hash
    assert hashlib.sha256(item_path.read_bytes()).hexdigest() == item_hash

    report = build_report(data_dir, view="testable")
    assert report["total_claims"] == total
    assert report["view"] == "testable"
    assert report["by_testability"]["testable"] > 0
    assert set(report["by_channel"]) == {"the-rumers", "brooks-trading-course"}
    text_report = format_report(report)
    assert "By channel and testability" in text_report
    assert "By testability" in text_report
    assert "view=testable" in text_report
    assert report["top_claims"] and report["top_claims"][0]["quoted_text"]
    report_all = build_report(data_dir, view="all")
    assert report_all["view_claims"] == total
    assert build_report(data_dir)["view"] == "testable"

    review_file = data_dir / "claims" / "review" / "needs-human.md"
    assert review_file.exists()
    assert "# Claims that need human review" in review_file.read_text(encoding="utf-8")

    parquet = export_claims_parquet(data_dir, compression_level=3)
    assert parquet["rows"] == total
    pyarrow = pytest.importorskip("pyarrow")
    pq = pytest.importorskip("pyarrow.parquet")
    table = pq.read_table(parquet["path"])
    assert table.num_rows == total
    for column in (
        "claim_id",
        "assets",
        "timeframe",
        "quoted_text",
        "testability",
        "testability_rank",
        "confidence",
    ):
        assert column in table.column_names


def test_negative_source_is_processed_with_zero_claims(tmp_path: Path):
    data = tmp_path / "data"
    channel_dir = data / "youtube" / "transcripts" / "UCK-zlnUfoDHzUwXcbddtnkg"
    channel_dir.mkdir(parents=True)
    negative = load_fixture(NEGATIVE_FIXTURE)
    row = {
        "video_id": negative["source_id"],
        "channel_id": negative["channel_id"],
        "channel_name": negative["channel"],
        "title": negative["title"],
        "published_at": negative["published_at"],
        "url": negative["source_url"],
        "language": negative["language"],
        "text": negative["text"],
    }
    (channel_dir / "2026-12.jsonl").write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    sources_file = data / "youtube" / "sources.yaml"
    sources_file.parent.mkdir(parents=True, exist_ok=True)
    sources_file.write_text("channels: []\n", encoding="utf-8")

    summary = run_extract(
        source="youtube",
        data_dir=data,
        sources_file=sources_file,
        config_path=None,
        now="2026-12-29T00:00:00Z",
    )
    assert summary["counters"]["claims_created"] == 0
    assert summary["counters"]["sources_processed"] == 1
    processed = json.loads((data / "claims" / "processed.json").read_text(encoding="utf-8"))
    assert processed["sources"]["video:FIXTURE_NEGATIVE"]["claims"] == 0
    assert json.loads((data / "claims" / "manifest.json").read_text(encoding="utf-8"))["totals"]["claims"] == 0

    again = run_extract(
        source="youtube",
        data_dir=data,
        sources_file=sources_file,
        config_path=None,
        now="2026-12-29T00:10:00Z",
    )
    assert again["counters"]["sources_processed"] == 0
    assert again["counters"]["sources_skipped"] == 1
