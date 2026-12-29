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


def _meta_for(channel: str, channel_id: str) -> dict:
    meta = _meta()
    meta["channel"] = channel
    meta["channel_id"] = channel_id
    meta["title"] = f"{channel} fixture"
    return meta


def test_written_third_person_close_both_and_signal_shapes() -> None:
    # Multi-trade close in words and the "go long/short ... close both trades" shape.
    close_both = (
        "The strategy trades TLT and SPY on the daily chart. "
        "At the close of the second-to-last trading day each month, go long TLT and short SPY in equal dollar amounts. "
        "At the close on the first trading day of the new month, close both trades and flip—now go long SPY, short TLT."
    )
    claims = extract_claims(close_both, _meta_for("PyQuant News", "web-pyquantnews"))
    testable = [c for c in claims if c["testability"] == "testable"]
    assert testable
    assert set(testable[0]["assets"]) >= {"TLT", "SPY"}
    assert testable[0]["timeframe"] == "daily"
    assert "close both trades" in (testable[0]["exit_rule"] or "")

    # Third-person "buys when ... exits when ..." with a real condition in each clause.
    third_person = (
        "Strategy #5 trades QQQ on daily bars. "
        "It buys when 10-day momentum crosses above zero and exits when the close rises above the high of five days earlier. "
        "ATR-based position sizing is used."
    )
    claims = extract_claims(third_person, _meta_for("Algomatic Trading Database", "web-algomatictrading"))
    testable = [c for c in claims if c["testability"] == "testable"]
    assert testable
    assert testable[0]["assets"] == ["QQQ"]
    assert testable[0]["timeframe"] == "daily"
    blocks = testable[0]["rules_normalised"]["entry_blocks"]
    assert blocks and any(b.get("block") == "crossover" for b in blocks)
    assert not any(b.get("indicator") == "ATR" for b in blocks)

    # Buy/sell signal nouns and the "reverse counts as a sell signal" shape.
    signals = (
        "On the daily chart, the strategy buys when the short-term average crosses above the long-term average "
        "and the reverse counts as a sell signal. Trade SPY."
    )
    claims = extract_claims(signals, _meta_for("PyQuant News", "web-pyquantnews"))
    assert any(c["testability"] == "testable" for c in claims)

    # A premium teaser snippet must stay out of the free testable set.
    paid = (
        "On the daily chart, the strategy buys when 10-day momentum crosses above zero and exits when the close "
        "rises above the high of five days earlier. Trade QQQ. Access via Premium subscription."
    )
    claims = extract_claims(paid, _meta_for("Algomatic Trading Database", "web-algomatictrading"))
    assert not any(c["testability"] == "testable" for c in claims)


def test_four_writer_fixture_posts_one_testable_one_not() -> None:
    fixtures = {
        "PyQuant News": (
            "web-pyquantnews",
            "On the daily chart, the strategy buys when the 14-day moving average crosses over a 50-day moving average "
            "and sells when the 14-day moving average crosses under the 50-day moving average. Trade SPY.",
            "This note covers Python setup and pandas data loading only. It is a library review.",
        ),
        "Algomatic Trading Database": (
            "web-algomatictrading",
            "Strategy #1 automates a Gold MACD strategy. The strategy buys when the MACD line is above 0 and the MACD histogram makes a hook. "
            "Sell after 10 trading days. Trade GOLD on the daily chart.",
            "Portfolio #9: Three Markets, Four Behaviors. Premium members get full access to the exact rules, parameters and implementation logic. "
            "Free readers get ideas only.",
        ),
        "The Algorithmic Advantage": (
            "web-algoadvantage",
            "On the daily chart, if SPY is above its 200-day moving average, the strategy goes long; if below, it goes short. "
            "Exit when the close crosses below the 200-day moving average.",
            "In this episode we discuss trend following research, drawdowns and portfolio construction. "
            "The guest shares lessons from a long career. Nothing here is an executable rule.",
        ),
        "HangukQuant Research": (
            "web-hangukquant",
            "On the daily bars, BTC goes long when its 20-day moving average crosses above the 50-day moving average "
            "and exits when it crosses below. Slippage is modeled separately.",
            "We model queue mechanics and order book fill probabilities for market making. Calibration uses exchange event logs. "
            "Execution infrastructure matters more than the alpha model.",
        ),
    }
    for channel, (channel_id, positive, negative) in fixtures.items():
        meta = _meta_for(channel, channel_id)
        pos_claims = extract_claims(positive, meta)
        assert any(c["testability"] == "testable" for c in pos_claims), channel
        neg_claims = extract_claims(negative, meta)
        assert not any(c["testability"] == "testable" for c in neg_claims), channel


def test_williams_r_rule_sentence_and_post_header_timeframe() -> None:
    text = (
        "Timeframe: Daily\n"
        "First background sentence. Second background sentence. Third background sentence. "
        "We backtest the Williams %R trading strategy on the S&P 500 (SPY) and we make "
        "the following trading rules: Entry is at the close when the Williams %R is below "
        "-90 and exit, when we sell, is when today's close is higher than yesterday's high "
        "or when the Williams %R closes above -30."
    )
    claims = extract_claims(text, _meta())
    testable = [c for c in claims if c["testability"] == "testable"]
    assert testable
    claim = testable[0]
    assert claim["assets"] == ["SPY"]
    assert claim["timeframe"] == "daily"
    assert claim["field_source"] == "post_header"
    rn = claim["rules_normalised"]
    assert rn["direction"] == "long"
    block = rn["entry_blocks"][0]
    assert block["indicator"] == "WILLIAMS_R"
    assert block["operator"] == "below"
    assert block["value"] == -90.0
    assert rn["target_rule"]["indicator"] == "WILLIAMS_R"
    assert rn["target_rule"]["value"] == -30.0


def test_cutler_rsi_purchase_and_preceding_close_exit() -> None:
    text = (
        "For the Cutler reversal, calculate three-day Cutler RSI from QQQ daily closes. "
        "A reading below 10 signals a purchase at the following open. After entry, wait "
        "for a daily close above the preceding close and sell at the next open."
    )
    claims = extract_claims(text, _meta())
    testable = [c for c in claims if c["testability"] == "testable"]
    assert testable
    claim = testable[0]
    rn = claim["rules_normalised"]
    assert rn["direction"] == "long"
    assert rn["entry_blocks"][0]["indicator"] == "RSI"
    assert rn["entry_blocks"][0]["period"] == 3.0
    assert rn["entry_blocks"][0]["operator"] == "below"
    assert rn["entry_blocks"][0]["value"] == 10.0
    assert rn["target_rule"]["indicator"] == "close"
    assert rn["target_rule"]["operator"] == "above"
    assert "preceding close" in rn["target_rule"]["text"]


def test_last_trading_day_invest_sentence_and_calendar_keys() -> None:
    text = (
        "If we invest at the close on the second last trading of the month and sell at "
        "the close of the last trading day (sell at the close of the month), we get the "
        "compounded return in the S&P 500 as shown in the image below."
    )
    claims = extract_claims(text, _meta())
    testable = [c for c in claims if c["testability"] == "testable"]
    assert testable
    claim = testable[0]
    assert claim["assets"] == ["SPY"]
    assert claim["timeframe"] == "daily"
    assert claim["rules_normalised"]["direction"] == "long"
    assert claim["rules_normalised"]["entry_blocks"][0]["block"] == "generic"


def test_labelled_market_and_timeframe_fill_header_fields() -> None:
    text = (
        "Market: FTSE100 (FTSE)\n"
        "Timeframe: Daily\n"
        "Entry: Buy when RSI crosses above 30. Exit: Sell when RSI crosses below 70."
    )
    claims = extract_claims(text, {**_meta(), "title": "Strategy example"})
    assert claims
    claim = next(c for c in claims if c["testability"] == "testable")
    assert claim["assets"] == ["FTSE"]
    assert claim["timeframe"] == "daily"
    assert claim["field_source"] == "post_header"


def test_williams_mention_without_threshold_stays_partly_testable() -> None:
    text = (
        "On the daily chart we studied SPY and Williams %R research. "
        "For this test, we used the short two-day lookback that had performed strongly."
    )
    claims = extract_claims(text, _meta())
    assert claims
    assert all(c["testability"] != "testable" for c in claims)
