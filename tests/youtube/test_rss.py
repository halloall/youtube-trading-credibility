from pathlib import Path

from youtube import rss as rss_mod
from youtube.rss import parse_rss

FIXTURES = Path(__file__).parent / "fixtures"
FEED_ID = "UCK-zlnUfoDHzUwXcbddtnkg"


def _load():
    return parse_rss((FIXTURES / "rss_sample.xml").read_bytes())


def test_parse_rss_fields_and_order():
    rows = _load()
    assert [r["video_id"] for r in rows] == ["DqFKZ-RNics", "JU3QGvDjq2k", "NoChannelId1"]
    first = rows[0]
    assert first["channel_id"] == FEED_ID  # entry-level id, not the truncated feed-level id
    assert first["channel_name"] == "ARK Invest"
    assert first["title"] == "SpaceX (SPCX): ARK's Stock Stories"
    assert first["published_at"] == "2026-12-28T21:41:17Z"
    assert first["url"] == "https://www.youtube.com/watch?v=DqFKZ-RNics"
    assert first["views"] == 651
    assert first["description"] == "ARK's Stock Stories breaks down SpaceX & its plan. Second line with extra spaces."


def test_parse_rss_long_description_is_truncated():
    rows = _load()
    second = rows[1]
    assert second["title"] == "Three AI Predictions For 2027 | The Brainstorm 163"
    assert second["published_at"] == "2026-12-27T14:00:00Z"
    assert second["views"] == 18000
    assert len(second["description"]) <= 500
    assert second["description"].endswith("…")
    assert "  " not in second["description"]


def test_parse_rss_fallback_channel_and_timezone_conversion():
    rows = _load()
    third = rows[2]
    # No entry-level yt:channelId: use the full id from the feed's alternate link,
    # never the feed-level yt:channelId (which drops the leading "C").
    assert third["channel_id"] == FEED_ID
    assert third["channel_name"] == "ARK Invest"
    assert third["published_at"] == "2026-12-26T15:00:00Z"  # -05:00 -> UTC
    assert third["url"] == "https://www.youtube.com/watch?v=NoChannelId1"
    assert third["views"] is None
    assert third["description"] == ""


def test_parse_rss_uses_explicit_fallback_channel_id():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
      <yt:channelId>K-zlnUfoDHzUwXcbddtnkg</yt:channelId>
      <title>Some Channel</title>
      <entry>
        <yt:videoId>vid12345678</yt:videoId>
        <title>Only a title</title>
        <published>2026-12-01T00:00:00+00:00</published>
      </entry>
    </feed>"""
    rows = parse_rss(xml, fallback_channel_id="UCfallback0000000000000")
    assert len(rows) == 1
    row = rows[0]
    assert row["channel_id"] == "UCfallback0000000000000"
    assert row["channel_name"] == "Some Channel"
    assert row["url"] == "https://www.youtube.com/watch?v=vid12345678"
    assert row["description"] == ""


def test_rss_urlopen_uses_mihomo_proxy(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"<feed/>"

    class FakeOpener:
        def open(self, req, timeout):
            captured["req"] = req
            captured["timeout"] = timeout
            return FakeResponse()

    def fake_build_opener(handler):
        captured["handler"] = handler
        return FakeOpener()

    monkeypatch.setenv(
        "YOUTUBE_MIHOMO_PROXY",
        "http://127.0.0.1:7890,http://127.0.0.1:17891,http://127.0.0.1:17892",
    )
    monkeypatch.setattr(rss_mod.urllib.request, "build_opener", fake_build_opener)
    req = rss_mod.urllib.request.Request("https://example.test/feed")
    with rss_mod._rss_urlopen(req, timeout=5) as resp:
        assert resp.read() == b"<feed/>"
    assert captured["handler"].proxies == {
        "http": "http://127.0.0.1:7890",
        "https": "http://127.0.0.1:7890",
    }
    assert captured["timeout"] == 5


def test_parse_rss_empty_and_duplicate_video_ids():
    assert parse_rss("") == []
    xml = """<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns="http://www.w3.org/2005/Atom">
      <title>T</title>
      <entry><yt:videoId>dup00000001</yt:videoId><title>First</title></entry>
      <entry><yt:videoId>dup00000001</yt:videoId><title>Duplicate</title></entry>
      <entry><title>No video id</title></entry>
      <entry><yt:videoId>keep0000002</yt:videoId><title>Second</title></entry>
    </feed>"""
    rows = parse_rss(xml, fallback_channel_id="UCx")
    assert [r["video_id"] for r in rows] == ["dup00000001", "keep0000002"]
    assert rows[0]["title"] == "First"
    assert rows[1]["channel_name"] == "T"
    assert rows[0]["published_at"] is None
