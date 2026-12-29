"""Offline tests for the creator discovery parsers (saved HTML/RSS fixtures, no network)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from youtube.discovery import (
    analyze_feed,
    candidate_yaml_entry,
    detect_language,
    discover_written_sources,
    extract_links,
    find_rule_signal,
    merge_candidate_rows,
    parse_channel_page,
    parse_channel_rss,
    parse_channel_search,
    parse_rough_count,
    parse_video_search,
    parse_watch_captions,
    rank_candidates,
    score_candidate,
    written_source_candidates,
    x_accounts_from_links,
)

FIXTURES = Path(__file__).parent / "fixtures" / "discovery"


def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_channel_search_fixture_en_and_zh():
    rows = parse_channel_search(_fixture("channel_search.html"))
    assert len(rows) == 2
    first = rows[0]
    assert first["channel_id"] == "UCaaTradingLab00000000001"
    assert first["name"] == "Trading Strategy Lab"
    assert first["handle"] == "@TradingStrategyLab"
    assert first["link"] == "https://www.youtube.com/channel/UCaaTradingLab00000000001"
    assert first["upload_count"] == 120
    assert first["subscribers"] == 45000
    assert "Backtests" in first["description"]
    second = rows[1]
    assert second["name"] == "美股交易策略笔记"
    assert second["handle"] == "@ustrategynotes"
    assert second["upload_count"] is None  # this field showed subscribers in the live page
    assert second["subscribers"] == 8200
    assert second["description"] == "美股 交易策略 回测 与 均线 教学"


def test_parse_video_search_fixture_extracts_channels_and_titles():
    rows = parse_video_search(_fixture("video_search.html"))
    assert [r["video_id"] for r in rows] == ["vid00000001", "vid00000002"]
    first = rows[0]
    assert first["title"] == "Buy when RSI crosses 30: backtest results"
    assert first["channel_id"] == "UCccAlgoDesk000000000003"
    assert first["channel_name"] == "Algo Desk"
    assert first["channel_handle"] == "@algodesk"
    assert first["channel_link"] == "https://www.youtube.com/channel/UCccAlgoDesk000000000003"
    assert first["published_text"] == "2 days ago"
    assert first["length_text"] == "18:04"
    assert "stop loss 2%" in first["description"]
    second = rows[1]
    assert second["channel_name"] == "量化小站"
    assert second["channel_id"] == "UCddQuantCN00000000000004"


def test_parse_channel_page_fixture_counts_related_and_bio_links():
    parsed = parse_channel_page(_fixture("channel_page.html"))
    assert parsed["name"] == "Trading Notes"
    assert parsed["channel_id"] == "UCeeTradingNotes0000000005"
    assert parsed["handle"] == "@tradingnotes"
    assert parsed["upload_count"] == 396
    assert parsed["subscribers"] == 12400
    assert [rel["channel_id"] for rel in parsed["related"]] == ["UCffRelatedChan000000000006"]
    assert parsed["related"][0]["name"] == "Price Action Room"
    assert parsed["related"][0]["upload_count"] == 210
    assert "https://notes.example.com/feed" in parsed["links"]
    assert "https://x.com/tradingnotes" in parsed["links"]
    assert extract_links("") == []


def test_parse_watch_captions_fixture_and_login_blocked_page():
    assert parse_watch_captions(_fixture("watch_captions.html")) is True
    assert parse_watch_captions(_fixture("watch_login.html")) is None
    assert parse_watch_captions("<html>no data</html>") is None


def test_parse_rough_count_variants():
    assert parse_rough_count("396") == 396
    assert parse_rough_count("1.2K") == 1200
    assert parse_rough_count("1,2 k") == 1200
    assert parse_rough_count("1 234") == 1234
    assert parse_rough_count("1.2万") == 12000
    assert parse_rough_count("") is None


def test_analyze_youtube_rss_fixture_last_upload_language_and_rule_signal():
    rows = parse_channel_rss(_fixture("feed.xml"), channel_id="UCeeTradingNotes0000000005")
    assert rows[0]["title"] == "买入信号：均线突破策略回测"
    info = analyze_feed(rows, channel_name="Trading Notes")
    assert info["last_upload"] == "2026-12-28"
    assert info["language"] == "zh-Hans"
    assert info["rule_signal"] is True
    assert info["rule_phrase"] in ("买入", "突破", "均线", "回测", "入场", "止损")
    assert info["rule_signal_title"] == rows[0]["title"]


def test_rule_signal_absent_and_english_entry_phrase():
    no_rules = [{"title": "Weekly market news", "description": "Stocks went up and down."}]
    assert find_rule_signal(no_rules) == {"exists": False, "phrase": None, "title": None}
    rows = [{"title": "My swing setup", "description": "Buy when the price closes above the 20 EMA."}]
    found = find_rule_signal(rows)
    assert found["exists"] is True
    assert found["phrase"] == "buy when"
    assert found["title"] == "My swing setup"


def test_detect_language():
    assert detect_language("Buy when RSI is low") == "en"
    assert detect_language("当价格突破均线时买入") == "zh-Hans"
    assert detect_language("財富鏈投資網與這個均線進場") == "zh-Hant"
    assert detect_language("") == "other"


def test_written_source_candidates_prefers_substack_and_skips_social():
    urls = written_source_candidates(
        ["https://x.com/someone", "https://www.youtube.com/@x", "https://notes.substack.com/", "https://blog.example.com/"],
        handle="@tradingnotes",
    )
    assert urls[0] == "https://notes.substack.com/feed"
    assert "https://blog.example.com/feed" in urls
    assert "https://blog.example.com/rss" in urls
    assert "https://tradingnotes.substack.com/feed" in urls
    assert not any("x.com" in u or "youtube.com" in u for u in urls)


class _FakeBlogFetcher:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.calls: list[str] = []

    def fetch(self, url):
        self.calls.append(url)
        if url not in self.pages:
            raise RuntimeError("404")
        return self.pages[url]


def test_discover_written_sources_reads_saved_substack_feed():
    from blog.extract import parse_feed

    feed_url = "https://notes.substack.com/feed"
    fetcher = _FakeBlogFetcher({feed_url: _fixture("blog_feed.xml")})
    result = discover_written_sources(
        ["https://notes.substack.com/"],
        fetcher=fetcher,
        parse_feed_fn=parse_feed,
        max_probes=3,
    )
    assert result["probes"] >= 1
    assert len(result["sources"]) == 1
    source = result["sources"][0]
    assert source["type"] == "rss"
    assert source["free"] == "free"
    assert source["fetchable"] is True
    assert source["base_url"] == feed_url
    assert source["posts_seen"] == 2
    assert source["latest_post_at"] == "2026-12-28T12:00:00Z"
    assert source["latest_post_title"] == "Three swing setups for next week"


def test_x_accounts_from_links_lists_without_fetching():
    accounts = x_accounts_from_links(
        "Trading Notes",
        ["https://www.youtube.com/@x", "https://x.com/tradingnotes", "https://twitter.com/tradingnotes/", "https://x.com/other"],
        source="channel_bio",
    )
    assert [a["handle"] for a in accounts] == ["@tradingnotes", "@other"]
    assert accounts[0]["link"] == "https://x.com/tradingnotes"
    assert accounts[0]["creator"] == "Trading Notes"
    assert accounts[0]["source"] == "channel_bio"
    assert "owner's browser" in accounts[0]["note"]


def test_rank_candidates_ranks_rule_signal_and_recent_uploads_first():
    today = date(2026, 12, 29)
    strong = {
        "name": "Strong Channel",
        "source": "related:投机实验室",
        "rule_signal": True,
        "last_upload": "2026-12-27",
        "upload_count": 250,
        "captions": True,
        "lang": "en",
        "written_sources": [{"type": "rss"}],
        "x_accounts": [{"link": "https://x.com/a"}],
    }
    weak = {
        "name": "Old Channel",
        "source": "youtube_video_search:test",
        "rule_signal": False,
        "last_upload": "2024-01-01",
        "upload_count": 2,
        "captions": False,
        "lang": "other",
    }
    ranked = rank_candidates([weak, strong], today=today)
    assert ranked[0]["name"] == "Strong Channel"
    assert ranked[0]["rank"] == 1
    assert ranked[0]["score"] > ranked[1]["score"]
    assert score_candidate(strong, today=today) >= 90
    assert score_candidate(weak, today=today) < 10


def test_candidate_yaml_entry_has_source_and_required_fields():
    candidate = {
        "name": "Price Action Room",
        "channel_id": "UCffRelatedChan000000000006",
        "handle": "@priceactionroom",
        "link": "https://www.youtube.com/channel/UCffRelatedChan000000000006",
        "lang": "en",
        "kind": "price action",
        "upload_count": 210,
        "last_upload": "2026-12-25",
        "captions": None,
        "rule_signal": True,
        "rule_phrase": "breakout",
        "score": 78,
        "source": "related:Trading Notes",
        "related_to": "Trading Notes",
        "written_sources": [{"type": "rss", "base_url": "https://example.com/feed", "free": "free", "posts_seen": 4}],
        "x_accounts": [{"link": "https://x.com/priceactionroom"}],
        "search_terms": ["price action trading"],
    }
    entry = candidate_yaml_entry(candidate, discovered_at="2026-12-29")
    assert entry["source"] == "related:Trading Notes"
    assert entry["link"].startswith("https://www.youtube.com/channel/")
    assert entry["upload_count"] == 210
    assert entry["last_upload"] == "2026-12-25"
    assert entry["captions"] is None
    assert entry["rule_signal"] is True
    assert entry["written_sources"][0]["url"] == "https://example.com/feed"
    assert entry["x_accounts"] == ["https://x.com/priceactionroom"]


def test_merge_candidate_rows_preserves_existing_and_skips_known_ids_and_names():
    existing = [{"name": "Algovibes", "id": "UC87aeHqMrlR6ED0w2SVi5nw", "lang": "en"}]
    new = [
        {"name": "Algovibes", "id": "UC87aeHqMrlR6ED0w2SVi5nw", "source": "search"},
        {"name": "Tracked Channel", "id": "UCtracked", "source": "search"},
        {"name": "New Channel", "id": "UCnew", "source": "related:Trading Notes", "score": 70},
    ]
    rows, added = merge_candidate_rows(
        existing,
        new,
        known_ids=["UCtracked"],
        known_names=["Tracked Channel"],
    )
    assert [row["name"] for row in rows] == ["Algovibes", "New Channel"]
    assert added == [rows[1]]
    assert rows[1]["source"] == "related:Trading Notes"
