"""Free watch-page date parsing tests (offline)."""

from youtube.history_backfill import parse_publish_date


def test_parse_publish_date_handles_regular_and_premiere_labels():
    assert parse_publish_date('"publishDate":{"simpleText":"Dec 23, 2026"}') == "2026-12-23"
    assert parse_publish_date('"publishDate":{"simpleText":"Premiered Oct 7, 2026"}') == "2026-10-07"
    assert parse_publish_date('<meta itemprop="datePublished" content="2026-01-02">') == "2026-01-02"
    assert parse_publish_date("no date here") is None
