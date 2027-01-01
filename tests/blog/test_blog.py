"""Offline tests for the blog fetcher (saved HTML/XML fixtures, no network)."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import pytest

from blog.extract import (
    extract_article,
    is_paywalled,
    parse_feed,
    parse_html_index,
    parse_sitemap,
    parse_telegram_preview,
)
from blog.http import FetchError, PoliteFetcher, RobotsDisallowed
from blog.runner import run_fetch
from blog.sources import load_extra_sources, load_sources
from blog.storage import load_all_items, load_index

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_ark_feed():
    items = parse_feed(fixture("ark_feed.xml"), "https://ark-invest.com/feed")
    assert len(items) >= 10
    urls = {i["url"] for i in items}
    assert any("ark-invest.com" in u for u in urls)
    dated = [i for i in items if i["published_at"]]
    assert len(dated) >= 10
    assert all(i["published_at"].endswith("Z") for i in dated)
    assert all(i["title"] for i in items[:10])


def test_parse_brooks_feed():
    items = parse_feed(fixture("brooks_feed.xml"), "https://www.brookstradingcourse.com/feed/")
    assert len(items) == 3
    assert "E-mini Bulls Want Test of 8,000 Round Number" == items[0]["title"]
    assert items[0]["url"] == "https://www.brookstradingcourse.com/analysis/e-mini-bulls-want-test-of-8000-round-number/"
    assert items[0]["published_at"] == "2026-12-28T16:00:00Z"


def test_extract_tradingview_idea_uses_ssr_idea_data():
    page = (
        '<html><head><title>Fallback title</title></head><body>'
        '<main>Get started noise and disclaimer</main>'
        '<script type="application/prs.init-data+json">'
        '{"abc":{"ssrIdeaData":{"name":"[Ronnie Analyze]-2021.01.26-BCHUSD Short",'
        '"description":"In H4 cycle, bitcoin is running in the triangle range.\\n'
        'Short-term traders can consider high selling and low sucking.",'
        '"created_at":"2021-01-26T08:31:25.350477+00:00"}}}'
        '</script></body></html>'
    )
    art = extract_article(
        page,
        "https://www.tradingview.com/chart/BCHUSD/smMGYY0c-Ronnie-Analyze-2021-01-26-BCHUSD-Short/",
    )
    assert art["title"] == "[Ronnie Analyze]-2021.01.26-BCHUSD Short"
    assert art["text"] == (
        "In H4 cycle, bitcoin is running in the triangle range.\n"
        "Short-term traders can consider high selling and low sucking."
    )
    assert art["published_at"] == "2021-01-26T08:31:25Z"
    assert art["char_count"] == len(art["text"])
    assert "disclaimer noise" not in art["text"]


def test_extract_brooks_article():
    art = extract_article(fixture("brooks_article.html"), "https://www.brookstradingcourse.com/analysis/x/")
    assert "E-mini" in art["title"]
    assert "E-mini" in art["text"]
    assert len(art["text"]) > 500
    assert "\n\n" in art["text"]
    assert "function " not in art["text"]
    assert "Subscribe" not in art["text"][:200]
    assert art["char_count"] == len(art["text"])


def test_extract_jdb_tofu_transcript():
    art = extract_article(fixture("jdb_tofu_article.html"), "https://www.jdbinvesting.com/tofu/example-TOFU")
    assert art["title"] == "测试视频文字稿"
    assert art["published_at"] == "2026-11-02T22:45:27Z"
    assert "第一段文字稿" in art["text"]
    assert "第二段文字稿" in art["text"]
    assert "不应该进入正文" not in art["text"]
    assert "开通服务" not in art["text"]
    assert art["char_count"] == len(art["text"])


def test_extract_tradesmax_article():
    art = extract_article(fixture("tradesmax_article.html"), "https://www.tradesmax.com/x")
    assert "华尔街神秘资金" in art["title"]
    assert "华尔街" in art["text"]
    assert len(art["text"]) > 300
    assert "modulecontent" not in art["text"]
    assert "itemFullText" not in art["text"]
    assert "<div" not in art["text"]


def test_extract_raghee_article():
    art = extract_article(fixture("raghee_article.html"), "https://www.ragheehorner.com/blog/x")
    assert "Thinking Backwards" in art["title"]
    assert len(art["text"]) > 500
    assert "Charlie Munger" in art["text"]


def test_parse_telegram_luoni():
    items = parse_telegram_preview(fixture("telegram_luoni.html"), "LNJYZN")
    assert len(items) >= 3
    first = items[0]
    assert first["url"].startswith("https://t.me/LNJYZN/")
    assert first["item_id"].startswith("LNJYZN_")
    assert first["published_at"] and first["published_at"].endswith("Z")
    assert len(first["text"]) >= 15
    assert any("\n" in i["text"] or len(i["text"]) > 100 for i in items)
    assert all(i["title"] for i in items)


def test_parse_html_index_tradesmax():
    items = parse_html_index(
        fixture("tradesmax_home.html"),
        "https://www.tradesmax.com/",
        r"/component/k2/item/\d+",
    )
    assert len(items) >= 5
    assert all("/component/k2/item/" in i["url"] for i in items)
    assert all(i["url"].startswith("https://www.tradesmax.com/") for i in items)
    assert any("/32167-" in i["url"] for i in items)


def test_parse_html_index_raghee():
    items = parse_html_index(
        fixture("raghee_blog.html"),
        "https://www.ragheehorner.com/blog",
        r"/blog/[a-z0-9-]+/?$",
    )
    assert len(items) >= 1
    assert any("thinking-backwards" in i["url"] for i in items)
    assert all(i["url"].rstrip("/") != "https://www.ragheehorner.com/blog" for i in items)


def test_parse_substack_feed():
    items = parse_feed(fixture("substack_feed.xml"), "https://quantifiedstrategies.substack.com/feed")
    assert len(items) == 2
    assert items[0]["url"].startswith("https://quantifiedstrategies.substack.com/p/")
    assert items[0]["published_at"] == "2026-12-28T10:16:22Z"
    assert all(i["title"] and i["url"] for i in items)


def test_parse_pyquant_sitemap_filter():
    items = parse_sitemap(
        fixture("pyquant_sitemap.xml"),
        "https://www.pyquantnews.com/sitemap.xml",
        r"/the-pyquant-newsletter/[^/]+$",
    )
    assert len(items) == 2
    assert all("/the-pyquant-newsletter/" in i["url"] for i in items)
    assert all(i["published_at"] for i in items)
    all_items = parse_sitemap(fixture("pyquant_sitemap.xml"), "https://www.pyquantnews.com/sitemap.xml")
    assert len(all_items) == 3


def test_substack_paywall_detection_and_article_extraction():
    free = fixture("substack_free_article.html")
    paid = fixture("substack_paid_article.html")
    assert is_paywalled(free) is False
    assert is_paywalled(paid) is True
    art = extract_article(free, "https://quantifiedstrategies.substack.com/p/example")
    assert art["published_at"] == "2026-12-02T09:21:34Z"
    assert "200-day moving average" in art["text"]


def test_run_fetch_rss_skips_paid_posts_offline(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: Quantified Strategies
    channel_id: web-quantifiedstrategies
    slug: quantified-strategies
    lang: en
    tracked: true
    written_only: true
    sources:
      - type: rss
        base_url: https://quantifiedstrategies.substack.com/feed
        free: free
        match: different_content
        fetchable: true
""",
        encoding="utf-8",
    )
    feed_xml = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Free post</title><link>https://quantifiedstrategies.substack.com/p/free</link><pubDate>Mon, 28 Dec 2026 10:16:22 GMT</pubDate></item>
<item><title>Paid post</title><link>https://quantifiedstrategies.substack.com/p/paid</link><pubDate>Sun, 27 Dec 2026 10:16:22 GMT</pubDate></item>
</channel></rss>"""
    fake = FakeFetcher(
        {
            "https://quantifiedstrategies.substack.com/feed": feed_xml,
            "https://quantifiedstrategies.substack.com/p/free": fixture("substack_free_article.html"),
            "https://quantifiedstrategies.substack.com/p/paid": fixture("substack_paid_article.html"),
        }
    )
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file=sources,
        data_dir=data_dir,
        channel_spec="all",
        max_items=2,
        fetcher=fake,
        now="2026-12-29T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 1
    assert summary["totals"]["skipped_paid"] == 1
    row = summary["channels"]["quantified-strategies"]["sources"][0]
    assert row["skipped_paid"] == 1
    items = load_all_items(data_dir)
    assert len(items) == 1
    assert items[0]["url"] == "https://quantifiedstrategies.substack.com/p/free"
    assert items[0]["source_type"] == "rss"
    assert items[0]["language"] == "en"
    assert items[0]["published_at"] == "2026-12-02T09:21:34Z"


def test_run_fetch_substack_archive_skips_paid_without_fetching(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: Quantified Strategies
    channel_id: web-quantifiedstrategies
    slug: quantified-strategies
    lang: en
    tracked: true
    written_only: true
    sources:
      - type: rss
        base_url: https://quantifiedstrategies.substack.com/feed
        free: free
        match: different_content
        fetchable: true
""",
        encoding="utf-8",
    )
    archive = (
        '{"posts":['
        '{"title":"Free post","canonical_url":"https://quantifiedstrategies.substack.com/p/free",'
        '"post_date":"2026-12-28T10:16:22Z","audience":"everyone"},'
        '{"title":"Paid post","canonical_url":"https://quantifiedstrategies.substack.com/p/paid",'
        '"post_date":"2026-12-27T10:16:22Z","audience":"only_paid"}'
        '],"nextCursor":null}'
    )

    class ArchiveFetcher(FakeFetcher):
        def allowed(self, _url):
            return True

    fake = ArchiveFetcher(
        {
            "https://quantifiedstrategies.substack.com/api/v1/archive?sort=new&limit=25": archive,
            "https://quantifiedstrategies.substack.com/p/free": fixture("substack_free_article.html"),
        }
    )
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file=sources,
        data_dir=data_dir,
        channel_spec="all",
        max_items=10,
        fetcher=fake,
        now="2026-12-29T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 1
    assert summary["totals"]["skipped_paid"] == 1
    row = summary["channels"]["quantified-strategies"]["sources"][0]
    assert row["listing_sources"] == ["substack_archive"]
    assert row["skipped_paid"] == 1
    assert "https://quantifiedstrategies.substack.com/p/paid" not in fake.calls
    items = load_all_items(data_dir)
    assert [i["url"] for i in items] == ["https://quantifiedstrategies.substack.com/p/free"]


def test_parse_sitemap():
    items = parse_sitemap(fixture("tradesmax_sitemap.xml"), "https://www.tradesmax.com/sitemap.xml")
    assert len(items) == 20
    leading = parse_sitemap("\n  " + fixture("tradesmax_sitemap.xml"), "https://www.tradesmax.com/sitemap.xml")
    assert len(leading) == 20
    filtered = parse_sitemap(
        fixture("tradesmax_sitemap.xml"),
        "https://www.tradesmax.com/sitemap.xml",
        r"/component/k2/item/",
    )
    assert 0 < len(filtered) < len(items)
    assert all("/component/k2/item/" in i["url"] for i in filtered)


def test_sources_yaml_is_valid():
    channels = load_sources("data/youtube/sources.yaml")
    assert len(channels) == 44
    tracked = [c for c in channels if c.tracked]
    assert len(tracked) == 30
    assert len(channels) - len(tracked) == 14
    written = {c.name: c for c in channels if c.channel_id.startswith("web-") and c.tracked}
    assert set(written) == {
        "Quantified Strategies",
        "PyQuant News",
        "Algomatic Trading Database",
        "The Algorithmic Advantage",
        "HangukQuant Research",
    }
    assert all(c.lang == "en" and c.tracked for c in written.values())
    whitman = [c for c in channels if c.slug == "whitmantrading"]
    assert len(whitman) == 1 and whitman[0].tracked is False
    assert whitman[0].sources[0].type == "sitemap"
    allowed_types = {"rss", "sitemap", "html_index", "x", "telegram", "patreon", "none"}
    allowed_match = {"same_content", "different_content", "none"}
    for ch in channels:
        assert ch.slug and ch.channel_id
        assert ch.sources
        for src in ch.sources:
            assert src.type in allowed_types
            assert src.match in allowed_match
            assert src.free in {"free", "paid", "login", "none"}
            if src.fetchable:
                assert src.free == "free" and src.type in {"rss", "sitemap", "html_index", "telegram"}
                assert src.base_url


def test_config_blog_sources_merges_round2_sources():
    channels = load_extra_sources(load_sources("data/youtube/sources.yaml"))
    by_name = {c.name: c for c in channels}
    stac = by_name["Swing Trading and Coffee"].sources
    assert any(s.type == "rss" and s.base_url == "https://swingtradingandcoffee.substack.com/feed" and s.fetchable for s in stac)
    assert any(s.type == "sitemap" and s.base_url == "https://swingtradingandcoffee.com/sitemap.xml" and s.link_pattern == "/blog/[^/]+$" and s.fetchable for s in stac)
    simple = by_name["Simple Swing Trading"].sources
    assert any(s.type == "rss" and s.base_url == "https://simpleswingtrading.substack.com/feed" and s.fetchable for s in simple)
    charts = by_name["罗尼的图表"].sources
    assert any(s.type == "telegram" and s.base_url == "https://t.me/s/Ronnie_Moments" and s.fetchable for s in charts)
    meitou = by_name["美投讲美股"].sources
    assert any(s.type == "sitemap" and s.base_url == "https://www.jdbinvesting.com/sitemap.xml" and s.link_pattern == "/tofu/[^/]+$" and s.fetchable for s in meitou)
    yitai = by_name["已泰"].sources
    chartmini = [s for s in yitai if s.type == "sitemap" and s.base_url == "https://chartmini.com/sitemap.xml"]
    assert chartmini and chartmini[0].fetchable and chartmini[0].link_pattern == "/blog/[^/]+$"
    assert chartmini[0].language == "en"
    expected_round2 = [
        "https://swingtradingandcoffee.substack.com/feed",
        "https://swingtradingandcoffee.com/sitemap.xml",
        "https://simpleswingtrading.substack.com/feed",
        "https://t.me/s/Ronnie_Moments",
        "https://www.jdbinvesting.com/sitemap.xml",
        "https://chartmini.com/sitemap.xml",
    ]
    round2_channels = ("Swing Trading and Coffee", "Simple Swing Trading", "罗尼的图表", "美投讲美股", "已泰")
    round2_sources = [s for name in round2_channels for s in by_name[name].sources]
    for base_url in expected_round2:
        matches = [s for s in round2_sources if s.base_url == base_url]
        assert matches and matches[0].fetchable
        assert matches[0].free == "free" and matches[0].match in {"same_content", "different_content"}


def test_config_blog_sources_adds_followup_routes():
    channels = load_extra_sources(load_sources("data/youtube/sources.yaml"))
    by_name = {c.name: c for c in channels}
    meitou = by_name["美投讲美股"].sources
    assert any(s.base_url == "https://www.jdbinvesting.com/sitemap.xml" and s.max_items == 0 for s in meitou)
    yitai = by_name["已泰"].sources
    assert any(s.base_url == "https://chartmini.com/sitemap.xml" and s.max_items == 0 for s in yitai)
    speculation = by_name["投机实验室 (Speculation Lab)"].sources
    haowenji = [
        s for s in speculation
        if s.base_url == "https://haowenji.com/authors/labspeculation" and s.fetchable
    ]
    assert haowenji and haowenji[0].type == "html_index"
    assert haowenji[0].link_pattern == "/articles/x-[^/]+$"
    assert "author-best-list" in haowenji[0].link_xpath and "author-similar" not in haowenji[0].link_xpath
    assert haowenji[0].max_items == 0
    ark = by_name["ARK Invest"].sources
    ark_route = [
        s for s in ark
        if s.base_url == "https://ark-invest.com/feed" and s.fetchable
    ]
    assert ark_route and ark_route[0].type == "rss"
    assert ark_route[0].reader == "wayback" and ark_route[0].link_pattern == "/articles/.+$"
    assert ark_route[0].max_items == 0
    luoni = by_name["罗尼的图表"].sources
    tradingview = [s for s in luoni if s.base_url == "https://www.tradingview.com/u/Ronnie_Dong/"]
    assert tradingview and tradingview[0].fetchable and tradingview[0].type == "html_index"
    assert tradingview[0].listing_url.startswith("https://web.archive.org/web/")
    assert tradingview[0].link_pattern == "/chart/[^/]+/[^/]+/$" and tradingview[0].max_items == 0


def test_source_language_overrides_channel_lang_offline(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: English Source Channel
    channel_id: web-lang
    slug: lang-test
    lang: zh-Hant
    tracked: true
    sources:
      - type: rss
        base_url: https://example.com/feed
        free: free
        match: different_content
        fetchable: true
        language: en
""",
        encoding="utf-8",
    )
    feed_xml = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>English post</title><link>https://example.com/p/en</link><pubDate>Mon, 28 Dec 2026 10:16:22 GMT</pubDate></item>
</channel></rss>"""
    article_html = (
        "<html><body><article><h1>English post</h1>"
        "<p>This is a long enough English article body about trading rules and tests so the extractor stores it.</p>"
        "</article></body></html>"
    )
    fake = FakeFetcher(
        {
            "https://example.com/feed": feed_xml,
            "https://example.com/p/en": article_html,
        }
    )
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file=sources,
        data_dir=data_dir,
        channel_spec="all",
        max_items=5,
        fetcher=fake,
        now="2026-12-30T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 1
    items = load_all_items(data_dir)
    assert items[0]["language"] == "en"


def test_config_blog_sources_merges_new_sources():
    channels = load_extra_sources(load_sources("data/youtube/sources.yaml"))
    by_name = {c.name: c for c in channels}
    fw = by_name["Financial Wisdom"]
    assert any(s.type == "sitemap" and "blog-posts-sitemap.xml" in s.base_url for s in fw.sources)
    laofeng = by_name["Laofeng Trading"]
    assert any(s.type == "sitemap" and "post-sitemap.xml" in s.base_url for s in laofeng.sources)
    geek = by_name["Day Trading Geek"]
    assert any(s.type == "telegram" and s.base_url == "https://t.me/s/GeekTradeSignals" for s in geek.sources)
    trader = by_name["Data Trader"]
    assert any(s.type == "telegram" and s.base_url == "https://t.me/s/datatraderyoutube" for s in trader.sources)
    stockwe = by_name["美股大数据"]
    assert any(s.type == "sitemap" and s.base_url == "https://www.stockwe.com/sitemap.xml" for s in stockwe.sources)
    # All config sources are free and fetchable; the registry is untouched.
    config_sources = [s for name in ("Financial Wisdom", "Laofeng Trading", "Day Trading Geek", "Data Trader", "美股大数据") for s in by_name[name].sources]
    fetchable = [s for s in config_sources if s.fetchable]
    assert len(fetchable) >= 5
    assert all(s.free == "free" and s.match in {"same_content", "different_content"} for s in fetchable)


def test_run_fetch_months_filter_offline(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: Feed Date Channel
    channel_id: web-months
    slug: months-test
    lang: en
    tracked: true
    sources:
      - type: rss
        base_url: https://example.com/feed
        free: free
        match: different_content
        fetchable: true
""",
        encoding="utf-8",
    )
    feed_xml = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>New post</title><link>https://example.com/p/new</link><pubDate>Mon, 01 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Old post</title><link>https://example.com/p/old</link><pubDate>Wed, 01 Jan 2025 10:00:00 GMT</pubDate></item>
</channel></rss>"""
    article_html = (
        "<html><body><article><h1>New post</h1>"
        "<p>This is a long enough article body about trading rules and tests so the extractor stores it.</p>"
        "</article></body></html>"
    )
    fake = FakeFetcher(
        {
            "https://example.com/feed": feed_xml,
            "https://example.com/p/new": article_html,
        }
    )
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file=sources,
        data_dir=data_dir,
        channel_spec="all",
        max_items=5,
        fetcher=fake,
        now="2026-12-30T07:00:00Z",
        months=12,
    )
    assert summary["totals"]["stored"] == 1
    assert summary["totals"]["skipped_old"] == 1
    items = load_all_items(data_dir)
    assert [i["url"] for i in items] == ["https://example.com/p/new"]


def test_source_max_items_zero_overrides_global_cap_offline(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: Full Public Feed
    channel_id: web-full-feed
    slug: full-feed
    lang: en
    tracked: true
    sources:
      - type: rss
        base_url: https://example.com/feed
        free: free
        match: different_content
        fetchable: true
        max_items: 0
""",
        encoding="utf-8",
    )
    feed_xml = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Post one</title><link>https://example.com/p/one</link><pubDate>Mon, 28 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Post two</title><link>https://example.com/p/two</link><pubDate>Sun, 27 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Post three</title><link>https://example.com/p/three</link><pubDate>Sat, 26 Dec 2026 10:00:00 GMT</pubDate></item>
</channel></rss>"""

    class ArticleFetcher(FakeFetcher):
        def fetch(self, url, **kwargs):
            self.calls.append(url)
            if url == "https://example.com/feed":
                return feed_xml
            title = url.rsplit("/", 1)[-1]
            return (
                f"<html><body><article><h1>Post {title}</h1>"
                "<p>This is a long enough public article body about trading rules and tests so the extractor stores it.</p>"
                "</article></body></html>"
            )

    fake = ArticleFetcher({})
    summary = run_fetch(
        sources_file=sources,
        data_dir=tmp_path / "data",
        channel_spec="all",
        max_items=1,
        fetcher=fake,
        now="2026-12-29T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 3
    assert len(load_all_items(tmp_path / "data")) == 3


def test_parse_html_index_link_xpath_excludes_similar_authors():
    html = (
        '<html><body>'
        '<ol class="author-best-list"><li><a href="/articles/x-one">One</a></li></ol>'
        '<div class="article-grid"><a href="/articles/x-two">Two</a></div>'
        '<div class="author-similar"><a href="/articles/x-three">Three</a></div>'
        '</body></html>'
    )
    xpath = (
        '//ol[contains(@class, "author-best-list")]//a[@href]'
        ' | //div[contains(@class, "article-grid")]//a[@href]'
    )
    filtered = parse_html_index(
        html,
        "https://haowenji.com/authors/labspeculation",
        r"/articles/x-[^/]+$",
        xpath,
    )
    assert [i["url"] for i in filtered] == [
        "https://haowenji.com/articles/x-one",
        "https://haowenji.com/articles/x-two",
    ]
    assert [i["title"] for i in filtered] == ["One", "Two"]
    unfiltered = parse_html_index(html, "https://haowenji.com/authors/labspeculation", r"/articles/x-[^/]+$")
    assert len(unfiltered) == 3


def test_run_fetch_rss_link_pattern_and_wayback_reader_offline(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: ARK Invest
    channel_id: web-ark-test
    slug: ark-invest
    lang: en
    tracked: true
    sources:
      - type: rss
        base_url: https://example.com/feed
        free: free
        match: different_content
        fetchable: true
        link_pattern: '/articles/.+$'
        reader: wayback
        max_items: 0
""",
        encoding="utf-8",
    )
    feed_xml = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Podcast</title><link>https://example.com/podcast/ep1</link><pubDate>Mon, 28 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>New article</title><link>https://example.com/articles/research/new</link><pubDate>Sun, 27 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>Old article</title><link>https://example.com/articles/research/old</link><pubDate>Sat, 26 Dec 2026 10:00:00 GMT</pubDate></item>
</channel></rss>"""
    new_url = "https://example.com/articles/research/new"
    old_url = "https://example.com/articles/research/old"
    availability_new = (
        '{"archived_snapshots":{"closest":{"timestamp":"20261201000000",'
        '"url":"http://web.archive.org/web/20261201000000/https://example.com/articles/new"}}}'
    )
    snapshot_new = (
        '<html><head><meta property="article:published_time" content="2026-11-20T12:00:00Z">'
        '<title>Archived ARK article</title></head><body><article>'
        '<h1>Archived ARK article</h1>'
        '<p>This archived public research article has enough clean text for the blog extractor to store it.</p>'
        '</article></body></html>'
    )
    fake = FakeFetcher(
        {
            "https://example.com/feed": feed_xml,
            "https://archive.org/wayback/available?url=" + quote(new_url, safe=""): availability_new,
            "https://archive.org/wayback/available?url=" + quote(old_url, safe=""): '{"archived_snapshots":{}}',
            "https://web.archive.org/web/20261201000000id_/" + new_url: snapshot_new,
        }
    )
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file=sources,
        data_dir=data_dir,
        channel_spec="all",
        max_items=10,
        fetcher=fake,
        now="2026-12-29T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 1
    assert summary["totals"]["errors"] == 1
    row = summary["channels"]["ark-invest"]["sources"][0]
    assert row["listing_sources"] == ["rss_feed"]
    assert row["errors"] == 1
    assert any("no Wayback snapshot" in detail for detail in row["error_details"])
    items = load_all_items(data_dir)
    assert [i["url"] for i in items] == [new_url]
    assert items[0]["title"] == "Archived ARK article"
    assert items[0]["published_at"] == "2026-11-20T12:00:00Z"
    assert items[0]["source_type"] == "rss"
    assert "https://example.com/podcast/ep1" not in fake.calls
    assert new_url not in fake.calls
    assert old_url not in fake.calls


def test_fetcher_uses_cache_without_network(tmp_path):
    fetcher = PoliteFetcher(tmp_path / "cache", cache_ttl_seconds=3600)
    url = "https://t.me/s/LNJYZN"
    fetcher.seed_cache(url, fixture("telegram_luoni.html"))

    def boom(_url):
        raise AssertionError("network must not be called on a fresh cache hit")

    fetcher._http_get = boom  # type: ignore[method-assign]
    text = fetcher.fetch(url)
    assert "罗尼交易指南" in text
    assert fetcher.cache_hits == 1
    assert fetcher.network_requests == 0


def test_fetcher_respects_robots_and_rate_limit(tmp_path):
    clock = {"t": 0.0}
    slept: list[float] = []

    def fake_clock():
        return clock["t"]

    def fake_sleep(seconds):
        slept.append(seconds)
        clock["t"] += seconds

    fetcher = PoliteFetcher(tmp_path / "cache", min_interval=1.0, clock=fake_clock, sleeper=fake_sleep)
    calls: list[str] = []
    responses = {}

    def fake_get(url):
        calls.append(url)
        if url.endswith("/robots.txt"):
            return responses["robots"]
        return responses["page"]

    fetcher._http_get = fake_get  # type: ignore[method-assign]
    fetcher._robots.clear()
    fetcher._last_request.clear()

    url = "https://example.com/blog/post-1"
    responses["robots"] = (200, {"content-type": "text/plain"}, b"User-agent: *\nDisallow: /blog/\n")
    with pytest.raises(RobotsDisallowed):
        fetcher.fetch(url)
    assert calls == ["https://example.com/robots.txt"]

    # Reset for an allowed page on a new host (plus rate limiting on second request).
    fetcher._robots.clear()
    fetcher._last_request.clear()
    calls.clear()
    slept.clear()
    clock["t"] = 0.0
    responses["robots"] = (404, {}, b"")
    responses["page"] = (200, {"content-type": "text/html; charset=utf-8"}, b"<html><body><p>hello</p></body></html>")
    assert "hello" in fetcher.fetch("https://example.org/a")
    assert "hello" in fetcher.fetch("https://example.org/b", use_cache=False)
    # robots (1) + page a (1) + page b (1); second page request waits 1 second.
    assert len(calls) == 3
    assert any(round(s, 6) == 1.0 for s in slept)


def test_run_fetch_telegram_offline(tmp_path):
    fetcher = PoliteFetcher(tmp_path / "cache", cache_ttl_seconds=999999)
    fetcher.seed_cache("https://t.me/s/LNJYZN", fixture("telegram_luoni.html"))
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file="data/youtube/sources.yaml",
        data_dir=data_dir,
        channel_spec="罗尼交易指南",
        max_items=3,
        fetcher=fetcher,
        now="2026-12-29T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 3
    assert summary["totals"]["sources_fetched"] == 1
    index = load_index(data_dir)
    assert len(index) == 3
    assert all("text" not in row for row in index)
    assert all(row["channel_slug"] == "luoni-trading-guide" for row in index)
    assert all(row["match"] == "same_content" for row in index)
    files = sorted((data_dir / "blog" / "luoni-trading-guide").glob("*.json"))
    assert len(files) == 3
    items = load_all_items(data_dir)
    assert all(len(r["text"]) > 15 for r in items)
    assert all(r["source_type"] == "telegram" for r in items)
    assert all(r["fetched_at"] == "2026-12-29T07:00:00Z" for r in items)
    # Skipped sources are recorded (the X profile for this channel).
    skipped = (data_dir / "blog" / "skipped.json").read_text(encoding="utf-8")
    assert "login wall" in skipped
    assert summary["totals"]["sources_skipped"] >= 1

    # Repeat run: listing comes from cache and items already exist, so nothing new is stored.
    fetcher.network_requests = 0
    again = run_fetch(
        sources_file="data/youtube/sources.yaml",
        data_dir=data_dir,
        channel_spec="罗尼交易指南",
        max_items=3,
        fetcher=fetcher,
        now="2026-12-29T08:00:00Z",
    )
    assert again["totals"]["stored"] == 0
    assert again["totals"]["existing"] == 3
    assert fetcher.network_requests == 0
    assert len(load_index(data_dir)) == 3


class FakeFetcher:
    def __init__(self, mapping):
        self.mapping = mapping
        self.calls = []

    def fetch(self, url, **_kwargs):
        self.calls.append(url)
        if url not in self.mapping:
            raise FetchError(f"HTTP 429 for {url}")
        return self.mapping[url]


def test_run_fetch_rss_offline(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: Brooks Trading Course
    channel_id: UC2-JF8X_LDFEtSa3Ohfwvpg
    slug: brooks-trading-course
    lang: en
    tracked: true
    sources:
      - type: rss
        base_url: https://www.brookstradingcourse.com/feed/
        free: free
        match: different_content
        fetchable: true
      - type: patreon
        base_url: https://example.com/paid
        free: paid
        match: none
        fetchable: false
""",
        encoding="utf-8",
    )
    fake = FakeFetcher(
        {
            "https://www.brookstradingcourse.com/feed/": fixture("brooks_feed.xml"),
        }
    )
    # Article pages all return the saved article fixture.
    original_fetch = fake.fetch

    def fetch(url, **kwargs):
        if url in fake.mapping:
            return original_fetch(url, **kwargs)
        if url.startswith("https://www.brookstradingcourse.com/analysis/"):
            fake.calls.append(url)
            return fixture("brooks_article.html")
        raise FetchError(f"unexpected {url}")

    fake.fetch = fetch  # type: ignore[method-assign]
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file=sources,
        data_dir=data_dir,
        channel_spec="all",
        max_items=2,
        fetcher=fake,
        now="2026-12-29T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 2
    items = load_all_items(data_dir)
    assert len(items) == 2
    assert all("E-mini" in r["title"] for r in items)
    assert all(r["match"] == "different_content" for r in items)
    assert all(r["source_type"] == "rss" for r in items)
    assert all(len(r["text"]) > 500 for r in items)
    # Only the 2 newest items were fetched, plus the feed.
    assert len(fake.calls) == 3
    assert summary["totals"]["sources_skipped"] == 1
    assert summary["skipped"][0]["type"] == "patreon"
    assert summary["skipped"][0]["reason"] == "paid / members only"


def test_feed_pubdate_is_stored_when_article_page_has_no_date(tmp_path):
    sources = tmp_path / "sources.yaml"
    sources.write_text(
        """
channels:
  - name: Feed Date Channel
    channel_id: web-feeddate
    slug: feed-date
    lang: en
    tracked: true
    sources:
      - type: rss
        base_url: https://example.com/feed
        free: free
        match: different_content
        fetchable: true
""",
        encoding="utf-8",
    )
    feed_xml = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Dated by feed</title><link>https://example.com/p/dated-by-feed</link><pubDate>Mon, 28 Dec 2026 10:16:22 GMT</pubDate></item>
</channel></rss>"""
    article_html = (
        "<html><body><article><h1>Dated by feed</h1>"
        "<p>Buy SPY when the 20-day moving average crosses above the 50-day moving average "
        "and sell after ten trading days with a stop below the prior low. "
        "This paragraph is long enough to pass the article text check.</p>"
        "</article></body></html>"
    )
    fake = FakeFetcher(
        {
            "https://example.com/feed": feed_xml,
            "https://example.com/p/dated-by-feed": article_html,
        }
    )
    data_dir = tmp_path / "data"
    summary = run_fetch(
        sources_file=sources,
        data_dir=data_dir,
        channel_spec="all",
        max_items=5,
        fetcher=fake,
        now="2026-12-29T07:00:00Z",
    )
    assert summary["totals"]["stored"] == 1
    items = load_all_items(data_dir)
    assert len(items) == 1
    assert items[0]["published_at"] == "2026-12-28T10:16:22Z"
    assert items[0]["url"] == "https://example.com/p/dated-by-feed"
