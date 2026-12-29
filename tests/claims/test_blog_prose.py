"""Written blog prose shapes become testable claims only when fields exist."""

from __future__ import annotations

from blog.runner import _listing
from blog.sources import BlogChannel, BlogSource
from claims.extractor import detect_assets, detect_timeframe, extract_claims


def _meta() -> dict:
    return {
        "channel": "Quantified Strategies",
        "channel_id": "web-quantifiedstrategies",
        "source_type": "blog",
        "source_id": "post-1",
        "source_url": "https://example.substack.com/p/post-1",
        "published_at": "2026-12-29T00:00:00Z",
        "title": "Prose rules",
        "language": "en",
    }


def test_blog_ticker_and_timeframe_shapes() -> None:
    assets, asset_class = detect_assets("On the daily chart buy $SPY, QQQ, SPX and BTC.")
    assert assets == ["SPY", "QQQ", "BTC"]
    assert asset_class == "etf"
    assert detect_timeframe("On the daily chart, buy $SPY.") == "daily"


def test_moving_average_cross_and_sell_after_n_days_is_testable() -> None:
    text = (
        "On the daily chart, buy $SPY when the 20-period moving average "
        "crosses above the 50-period moving average. Sell after 5 days."
    )
    claims = extract_claims(text, _meta())
    assert len(claims) == 1
    claim = claims[0]
    assert claim["source_type"] == "blog"
    assert claim["testability"] == "testable"
    assert claim["assets"] == ["SPY"]
    assert claim["timeframe"] == "daily"
    assert claim["rules_normalised"]["direction"] == "long"
    blocks = claim["rules_normalised"]["entry_blocks"]
    assert blocks and blocks[0]["block"] == "crossover"
    assert blocks[0]["indicator"] == "MA"
    assert claim["rules_normalised"]["target_rule"]["block"] == "exit_condition"


def test_short_cover_and_hold_until_shapes() -> None:
    text = (
        "Short SPX when price closes below the 200-day moving average. "
        "Cover the short position at the close of the following trading day."
    )
    claims = extract_claims(text, _meta())
    assert claims and any(c["testability"] == "testable" for c in claims)
    claim = next(c for c in claims if c["testability"] == "testable")
    assert claim["assets"] == ["SPY"]
    assert claim["timeframe"] == "daily"
    assert claim["direction"] == "short"
    assert claim["rules_normalised"]["entry_blocks"][0]["indicator"] == "MA"

    hold_text = "Buy QQQ on the daily chart when RSI crosses above 30. Hold until the close."
    hold_claims = extract_claims(hold_text, _meta())
    assert hold_claims and hold_claims[0]["testability"] == "testable"
    assert hold_claims[0]["rules_normalised"]["target_rule"]["block"] == "exit_condition"


def test_blog_rule_joins_several_sentences() -> None:
    text = (
        "The strategy trades the S&P 500 and Nasdaq 100 on the daily chart. "
        "Entry: buy when the 20-period moving average crosses above the "
        "50-period moving average. "
        "The trend filter is simple. "
        "Exit: sell after 5 days."
    )
    claims = extract_claims(text, _meta())
    testable = [c for c in claims if c["testability"] == "testable"]
    assert testable
    claim = testable[0]
    assert claim["timeframe"] == "daily"
    assert "S&P 500" in claim["entry_rule"] or "S&P 500" in claim["quoted_text"]
    assert claim["rules_normalised"]["entry_blocks"][0]["block"] == "crossover"


def test_missing_fields_stay_untestable() -> None:
    # No timeframe: names asset, entry and exit, but cannot map bars.
    no_tf = extract_claims(
        "Buy QQQ when RSI crosses above 30. Hold until the close.", _meta()
    )
    claim = no_tf[0]
    assert claim["testability"] == "partly_testable"
    assert "timeframe" in claim["testability_reason"]

    # No exit or stop: entry alone is not a complete rule.
    no_exit = extract_claims(
        "Buy $SPY on the daily chart when the 20-period moving average crosses above the 50-period moving average.",
        _meta(),
    )
    assert no_exit[0]["testability"] == "partly_testable"
    assert "exit or stop" in no_exit[0]["testability_reason"]

    # A negated stop ("no stop-loss") must not fill the stop field.
    negated = extract_claims(
        "SPY must close below its 200-day moving average before we initiate a short position. "
        "We have no stop-loss, profit target, commissions, or additional entry conditions. "
        "Cover the short position at the close of the following trading day.",
        _meta(),
    )
    testable = [c for c in negated if c["testability"] == "testable"]
    assert testable
    assert all(c["stop_rule"] is None for c in testable)
    assert all(c["rules_normalised"]["stop_rule"] is None for c in testable)


def test_substack_rss_falls_back_to_allowed_sitemap_once() -> None:
    class FakeFetcher:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def allowed(self, url: str) -> bool:
            return url.endswith("/sitemap.xml")

        def fetch(self, url: str) -> str:
            self.calls.append(url)
            if url.endswith("/feed"):
                from blog.http import RobotsDisallowed

                raise RobotsDisallowed("robots.txt disallows /feed")
            return (
                "<urlset xmlns='http://www.sitemaps.org/schemas/sitemap/0.9'>"
                "<url><loc>https://example.substack.com/p/one</loc></url>"
                "<url><loc>https://example.substack.com/about</loc></url>"
                "</urlset>"
            )

    channel = BlogChannel(
        name="Example",
        channel_id="web-example",
        slug="example",
        lang="en",
        sources=[],
    )
    source = BlogSource(
        type="rss",
        base_url="https://example.substack.com/feed",
        free="free",
        match="different_content",
        fetchable=True,
    )
    fetcher = FakeFetcher()
    items, listing_sources = _listing(source, fetcher, channel)
    assert [i["url"] for i in items] == ["https://example.substack.com/p/one"]
    assert listing_sources == ["sitemap"]
    assert fetcher.calls == [
        "https://example.substack.com/feed",
        "https://example.substack.com/sitemap.xml",
    ]
