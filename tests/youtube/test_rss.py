import urllib.error
from pathlib import Path

import pytest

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


class _FeedResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b"<feed/>"


def _fake_rss_open(monkeypatch, outcomes):
    """Patch _rss_urlopen; outcomes maps route label to bytes or an exception."""
    calls = []

    def fake_open(req, *, timeout, proxy=rss_mod._PROXY_UNSET, use_proxy=True):
        if not use_proxy:
            label = "direct"
        else:
            resolved = proxy if proxy is not rss_mod._PROXY_UNSET else (rss_mod._rss_proxy_urls() or [None])[0]
            label = f"proxy:{resolved}"
        calls.append(label)
        outcome = outcomes.get(label, outcomes.get("*"))
        if isinstance(outcome, Exception):
            raise outcome
        class _Resp(_FeedResponse):
            def read(self):
                return outcome
        return _Resp()

    monkeypatch.setattr(rss_mod, "_rss_urlopen", fake_open)
    return calls


def test_rss_fetch_rotates_to_next_proxy(monkeypatch):
    monkeypatch.setenv("YOUTUBE_MIHOMO_PROXY", "http://p1:1,http://p2:2")
    err = urllib.error.HTTPError(rss_mod.YOUTUBE_RSS_URL.format(channel_id="UCx"), 503, "Service Unavailable", {}, None)
    calls = _fake_rss_open(monkeypatch, {"proxy:http://p1:1": err, "proxy:http://p2:2": b"<feed>second</feed>"})
    assert rss_mod.fetch_rss_xml("UCx", retries=2, backoff=0) == "<feed>second</feed>"
    assert calls == ["proxy:http://p1:1", "proxy:http://p2:2"]


def test_rss_fetch_falls_back_to_direct(monkeypatch):
    monkeypatch.setenv("YOUTUBE_MIHOMO_PROXY", "http://p1:1,http://p2:2")
    err1 = urllib.error.HTTPError(rss_mod.YOUTUBE_RSS_URL.format(channel_id="UCx"), 503, "Service Unavailable", {}, None)
    err2 = urllib.error.HTTPError(rss_mod.YOUTUBE_RSS_URL.format(channel_id="UCx"), 503, "Service Unavailable", {}, None)
    calls = _fake_rss_open(
        monkeypatch,
        {"proxy:http://p1:1": err1, "proxy:http://p2:2": err2, "direct": b"<feed>direct</feed>"},
    )
    assert rss_mod.fetch_rss_xml("UCx", retries=1, backoff=0) == "<feed>direct</feed>"
    assert calls == ["proxy:http://p1:1", "proxy:http://p2:2", "direct"]


def test_rss_fetch_all_routes_fail_records_routes_and_backoff(monkeypatch):
    monkeypatch.setenv("YOUTUBE_MIHOMO_PROXY", "http://p1:1,http://p2:2")
    err = urllib.error.HTTPError(rss_mod.YOUTUBE_RSS_URL.format(channel_id="UCx"), 503, "Service Unavailable", {}, None)
    calls = _fake_rss_open(monkeypatch, {"*": err})
    sleeps = []
    monkeypatch.setattr(rss_mod.time, "sleep", sleeps.append)
    with pytest.raises(RuntimeError) as exc_info:
        rss_mod.fetch_rss_xml("UCx", retries=2, backoff=3)
    message = str(exc_info.value)
    assert "UCx" in message
    assert "proxy:http://p1:1" in message and "proxy:http://p2:2" in message and "direct" in message
    assert "503" in message or "Service Unavailable" in message
    assert sleeps == [3, 6]
    assert calls == ["proxy:http://p1:1", "proxy:http://p2:2", "direct"] * 3


def test_rss_urlopen_direct_explicit(monkeypatch):
    monkeypatch.setenv("YOUTUBE_MIHOMO_PROXY", "http://p1:1")
    captured = {}

    def fake_urlopen(req, timeout):
        captured["timeout"] = timeout
        return _FeedResponse()

    monkeypatch.setattr(rss_mod.urllib.request, "urlopen", fake_urlopen)
    req = rss_mod.urllib.request.Request("https://example.test/feed")
    with rss_mod._rss_urlopen(req, timeout=5, use_proxy=False) as resp:
        assert resp.read() == b"<feed/>"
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


def test_seed_rss_logs_route_health_when_feed_fails(monkeypatch):
    from types import SimpleNamespace
    from youtube import runner as runner_mod

    def fail(channel_id):
        raise RuntimeError("RSS fetch failed for UCx after routes [proxy:http://127.0.0.1:7890, direct]: HTTP Error 503")

    monkeypatch.setattr(runner_mod, "fetch_channel_rss", fail)
    logs = []
    stats = {}
    catalog, new_rows = runner_mod._seed_rss(
        [SimpleNamespace(id="UCx", name="Chan X")], {}, stats, [], logs.append
    )
    assert catalog == {} and new_rows == []
    assert stats["UCx"]["rss_error"].startswith("RSS fetch failed")
    assert any("[route-health] rss: unhealthy 1/1 channels failed" in line for line in logs)
