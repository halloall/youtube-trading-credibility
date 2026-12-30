"""Offline tests for the free captions-through-proxy route.

Mocked client / list fetcher / alive probe only: no network in tests.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
import requests
from youtube_transcript_api import (
    FetchedTranscript,
    FetchedTranscriptSnippet,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
)

from youtube.captions_proxy import (
    ProxyCaptionsClient,
    _TimeoutSession,
    build_transcript_api,
    captions_pool_path,
    classify_captions_error,
    load_captions_pool,
    refresh_captions_pool,
    retest_captions_pool,
    save_captions_pool,
    transcript_from_fetched,
    usable_captions_proxies,
)
from youtube.catalog import catalog_path, load_catalog, save_catalog
from youtube.constants import CAPTIONS_PROXY_ROUTE
from youtube.report import read_whisper_status, write_whisper_queue
from youtube.storage import load_all_transcripts

NOW = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)
STAMP = "2026-12-30T12:00:00Z"
VID = "AAAAAAAAAAA"
VID2 = "BBBBBBBBBBB"
PROXIES = [f"http://10.0.0.{i}:8080" for i in range(1, 21)]


def _fetched(video_id=VID, *, text="hello world", lang="zh-Hans", generated=True, duration=2.5):
    snippets = [
        FetchedTranscriptSnippet(text=text, start=0.0, duration=duration),
        FetchedTranscriptSnippet(text="second line", start=duration, duration=1.5),
    ]
    return FetchedTranscript(
        snippets=snippets,
        video_id=video_id,
        language="Chinese (Simplified)",
        language_code=lang,
        is_generated=generated,
    )


class FakeClient:
    """Mocked transcript transport: handler(video_id, proxy, call_no) -> FetchedTranscript | Exception | dict."""

    def __init__(self, handler):
        self.handler = handler
        self.calls: list[dict] = []

    def fetch(self, video_id, proxy, *, languages=("en",), timeout=None):
        self.calls.append(
            {"video_id": video_id, "proxy": proxy, "languages": list(languages), "timeout": timeout}
        )
        result = self.handler(video_id, proxy, len(self.calls))
        if isinstance(result, Exception):
            raise result
        return result


def _row(video_id, *, duration=100, route="whisper"):
    return {
        "video_id": video_id,
        "channel_id": "UCtest000001",
        "channel_name": "Test Channel",
        "title": f"Video {video_id}",
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "published_at": "2026-12-20T00:00:00Z",
        "duration": duration,
        "transcript_status": "pending",
        "transcript_reason": "no_captions",
        "route": route,
    }


def _write_pool(tmp_path: Path, proxies, *, overrides=None) -> None:
    overrides = overrides or {}
    pool = {
        "proxies": {
            proxy: {
                "alive": True,
                "last_ok": STAMP,
                "last_checked": STAMP,
                "successes": 1,
                "failures": 0,
                "consecutive_failures": 0,
                **overrides.get(proxy, {}),
            }
            for proxy in proxies
        }
    }
    captions_pool_path(tmp_path).write_text(json.dumps(pool), encoding="utf-8")


def _make_data_dir(tmp_path: Path) -> Path:
    (tmp_path / "channels.yaml").write_text(
        "channels:\n"
        "  - id: UCtest000001\n"
        "    name: Test Channel\n"
        "    handle: '@test'\n"
        "    lang: zh-Hans\n",
        encoding="utf-8",
    )
    rows = [_row(VID, duration=100), _row(VID2, duration=200)]
    save_catalog(catalog_path(tmp_path), rows)
    existing_status = {
        "updated_at": "2026-12-30T04:37:29Z",
        "run_id": "",
        "status": "ok",
        "skip_reason": None,
        "queue_size": 2,
        "videos_done": 3,
        "audio_minutes": 17.2,
        "wall_minutes": 21.5,
        "realtime_factor": 1.25,
        "chars_written": 5046,
        "partial_transcripts": 0,
        "route_used": "proxy",
        "max_audio_minutes": 240.0,
        "remaining_effective_minutes": 5.0,
        "paid_captions": {"status": "disabled", "enabled": False},
        "estimated_cost_usd": 0.0,
    }
    (tmp_path / "whisper_status.json").write_text(json.dumps(existing_status), encoding="utf-8")
    write_whisper_queue(tmp_path, load_catalog(catalog_path(tmp_path)))
    _write_pool(tmp_path, PROXIES)
    return tmp_path


def _args(tmp_path: Path, *extra: str):
    from scripts.youtube.captions_proxy import build_parser

    return build_parser().parse_args(["--data-dir", str(tmp_path), *extra])


def test_success_stores_transcript_and_moves_one_row_out_of_queue(tmp_path):
    from scripts.youtube.captions_proxy import run

    _make_data_dir(tmp_path)
    client = FakeClient(lambda vid, proxy, n: _fetched(vid))
    rc = run(_args(tmp_path, "--limit", "1"), client=client, alive_fn=lambda proxy: True, log=lambda m: None)
    assert rc == 0
    assert len(client.calls) == 1
    assert client.calls[0]["video_id"] == VID
    assert client.calls[0]["timeout"] == 8.0
    assert "zh-Hans" in client.calls[0]["languages"]

    catalog = load_catalog(catalog_path(tmp_path))
    row = catalog[VID]
    assert row["transcript_status"] == "ok"
    assert row["transcript_source"] == "auto"  # auto-generated flag mapped to auto
    assert row["language"] == "zh-Hans"
    assert row["route"] == CAPTIONS_PROXY_ROUTE
    assert row["transcript_reason"] is None
    assert catalog[VID2]["transcript_status"] == "pending"
    assert catalog[VID2]["route"] == "whisper"

    transcripts = load_all_transcripts(tmp_path)
    assert len(transcripts) == 1
    assert transcripts[0]["video_id"] == VID
    assert transcripts[0]["transcript_source"] == "auto"
    assert transcripts[0]["language"] == "zh-Hans"
    assert transcripts[0]["transcript_reason"] is None
    assert transcripts[0]["text"] == "hello world second line"
    assert transcripts[0]["segments"] == [
        {"start": 0.0, "end": 2.5, "text": "hello world"},
        {"start": 2.5, "end": 4.0, "text": "second line"},
    ]

    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert [item["video_id"] for item in queue["items"]] == [VID2]

    status = read_whisper_status(tmp_path)
    # Existing whisper + paid fields stay beside the new counters.
    assert status["videos_done"] == 3 and status["audio_minutes"] == 17.2
    assert status["route_used"] == "proxy" and status["max_audio_minutes"] == 240.0
    assert status["paid_captions"] == {"status": "disabled", "enabled": False}
    assert status["estimated_cost_usd"] == 0.0
    assert status["rows_tried"] == 1
    assert status["captions_found"] == 1
    assert status["proxies_tested"] == len(PROXIES)
    assert status["proxies_alive"] == len(PROXIES)
    assert status["avg_seconds_per_row"] >= 0
    assert status["queue_size"] == 1
    assert status["proxy_captions"]["route"] == CAPTIONS_PROXY_ROUTE
    assert status["proxy_captions"]["captions_found"] == 1
    assert status["proxy_captions"]["no_transcript"] == 0
    assert status["proxy_captions"]["rows_blocked"] == 0


def test_stops_at_first_success_and_updates_proxy_health(tmp_path):
    from scripts.youtube.captions_proxy import run

    _make_data_dir(tmp_path)

    def handler(vid, proxy, n):
        if n == 1:
            return RequestBlocked(vid)
        if n == 2:
            return _fetched(vid, generated=False, lang="en")
        raise AssertionError("must stop at the first transcript")

    client = FakeClient(handler)
    rc = run(_args(tmp_path, "--limit", "1"), client=client, alive_fn=lambda proxy: True, log=lambda m: None)
    assert rc == 0
    assert len(client.calls) == 2
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog[VID]["transcript_source"] == "manual"
    assert catalog[VID]["language"] == "en"
    pool = load_captions_pool(tmp_path)
    first, second = client.calls[0]["proxy"], client.calls[1]["proxy"]
    assert pool["proxies"][first]["failures"] == 1
    assert pool["proxies"][first]["consecutive_failures"] == 1
    assert pool["proxies"][first]["caption_failures"] == 1
    assert pool["proxies"][second]["caption_successes"] == 1
    assert pool["proxies"][second]["consecutive_failures"] == 0


def test_no_transcript_found_marks_row_captionless_and_out_of_queue(tmp_path):
    from scripts.youtube.captions_proxy import run

    _make_data_dir(tmp_path)
    client = FakeClient(lambda vid, proxy, n: NoTranscriptFound(vid, ["zh-Hans", "en"], []))
    rc = run(_args(tmp_path, "--limit", "1"), client=client, alive_fn=lambda proxy: True, log=lambda m: None)
    assert rc == 0
    assert len(client.calls) == 1  # authoritative answer from the first working proxy
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog[VID]["transcript_status"] == "unavailable"
    assert catalog[VID]["transcript_reason"] == "no_transcript_found"
    assert catalog[VID]["route"] is None
    assert catalog[VID2]["transcript_status"] == "pending"
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert [item["video_id"] for item in queue["items"]] == [VID2]
    status = read_whisper_status(tmp_path)
    assert status["rows_tried"] == 1
    assert status["captions_found"] == 0
    assert status["queue_size"] == 1
    assert status["proxy_captions"]["no_transcript"] == 1


def test_all_proxies_blocked_leaves_row_pending_for_audio_route(tmp_path):
    from scripts.youtube.captions_proxy import run

    _make_data_dir(tmp_path)
    client = FakeClient(lambda vid, proxy, n: RequestBlocked(vid))
    rc = run(
        _args(tmp_path, "--limit", "1", "--max-proxies-per-video", "12"),
        client=client,
        alive_fn=lambda proxy: True,
        log=lambda m: None,
    )
    assert rc == 0
    # Hard cap: at most 8 live proxies per video, even when 12 are requested.
    assert len(client.calls) == 8
    assert len({call["proxy"] for call in client.calls}) == 8
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog[VID]["transcript_status"] == "pending"
    assert catalog[VID]["transcript_reason"] == "no_captions"
    assert catalog[VID]["route"] == "whisper"
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert [item["video_id"] for item in queue["items"]] == [VID, VID2]
    assert load_all_transcripts(tmp_path) == []
    status = read_whisper_status(tmp_path)
    assert status["rows_tried"] == 1
    assert status["captions_found"] == 0
    assert status["queue_size"] == 2
    assert status["proxy_captions"]["rows_blocked"] == 1
    assert status["proxy_captions"]["proxy_attempts"] == 8
    pool = load_captions_pool(tmp_path)
    failed = [call["proxy"] for call in client.calls]
    assert all(pool["proxies"][proxy]["failures"] == 1 for proxy in failed)
    assert all(pool["proxies"][proxy]["caption_failures"] == 1 for proxy in failed)


def test_pool_refresh_dedupes_and_drops_dead_proxies(tmp_path):
    save_captions_pool(
        tmp_path,
        {
            "proxies": {
                "http://dead:1": {
                    "alive": True,
                    "last_ok": STAMP,
                    "last_checked": STAMP,
                    "successes": 1,
                    "failures": 2,
                    "consecutive_failures": 2,
                },
                "http://good:1": {
                    "alive": True,
                    "last_ok": STAMP,
                    "last_checked": STAMP,
                    "successes": 1,
                    "failures": 0,
                    "consecutive_failures": 0,
                },
            }
        },
        now=NOW,
    )
    lists = {
        "https://a/http.txt": "1.2.3.4:8080\n5.6.7.8:8080\n10.0.0.1:3128\n",
        "https://b/http.txt": "http://1.2.3.4:8080\n9.9.9.9:80\n",  # 1.2.3.4 duplicate
        "https://c/http.txt": "8.8.8.8:8888\n",
    }
    alive = {"http://1.2.3.4:8080", "http://5.6.7.8:8080", "http://good:1"}
    stats = refresh_captions_pool(
        tmp_path,
        sources=(
            ("a-http", "https://a/http.txt", "http"),
            ("b-http", "https://b/http.txt", "http"),
            ("c-http", "https://c/http.txt", "http"),
        ),
        list_fetcher=lambda url: lists[url],
        alive_fn=lambda proxy: proxy in alive,
        now=lambda: NOW,
        workers=4,
    )
    assert stats["by_source"]["a-http"]["listed"] == 3
    assert stats["by_source"]["b-http"]["listed"] == 2
    assert stats["list_total"] == 5  # de-duplicated across the three lists
    assert stats["tested"] == 7  # 5 listed + 2 existing pool re-tests
    assert stats["alive"] == 3
    assert stats["dropped_dead"] == 1
    pool = load_captions_pool(tmp_path)
    # dead proxy failed a 3rd time -> never kept
    assert "http://dead:1" not in pool["proxies"]
    # brand-new proxies that failed the alive test are not stored
    assert "http://10.0.0.1:3128" not in pool["proxies"]
    assert "http://9.9.9.9:80" not in pool["proxies"]
    assert "http://8.8.8.8:8888" not in pool["proxies"]
    assert set(usable_captions_proxies(pool)) == {
        "http://1.2.3.4:8080",
        "http://5.6.7.8:8080",
        "http://good:1",
    }
    assert pool["proxies"]["http://1.2.3.4:8080"]["source"] == "a-http"
    assert pool["proxies"]["http://1.2.3.4:8080"]["alive"] is True
    assert stats["usable"] == 3 and stats["kept"] == 3


def test_retest_pool_before_batch_drops_dead_proxies(tmp_path):
    _write_pool(
        tmp_path,
        ["http://a:1", "http://b:1", "http://dead:1"],
        overrides={
            "http://dead:1": {"failures": 2, "consecutive_failures": 2},
        },
    )
    stats = retest_captions_pool(
        tmp_path,
        workers=2,
        alive_fn=lambda proxy: proxy != "http://dead:1",
        now=lambda: NOW,
    )
    assert stats["tested"] == 3
    assert stats["alive"] == 2
    assert stats["dropped_dead"] == 1
    pool = load_captions_pool(tmp_path)
    assert "http://dead:1" not in pool["proxies"]
    assert set(usable_captions_proxies(pool)) == {"http://a:1", "http://b:1"}


def test_save_pool_never_keeps_a_proxy_that_failed_three_times(tmp_path):
    save_captions_pool(
        tmp_path,
        {"proxies": {"http://three:1": {"alive": True, "failures": 3, "consecutive_failures": 1}}},
        now=NOW,
    )
    assert load_captions_pool(tmp_path)["proxies"] == {}


def test_build_transcript_api_uses_generic_proxy_config_and_short_timeout():
    api = build_transcript_api("http://1.2.3.4:8080", timeout=6.0)
    http_client = api._fetcher._http_client
    assert http_client.proxies == {"http": "http://1.2.3.4:8080", "https": "http://1.2.3.4:8080"}
    assert http_client._timeout == 6.0


def test_timeout_session_injects_short_timeout(monkeypatch):
    captured = {}

    def fake_request(self, method, url, **kwargs):
        captured.update({"method": method, "url": url, **kwargs})
        return "response"

    monkeypatch.setattr(requests.Session, "request", fake_request)
    session = _TimeoutSession(2.5)
    assert session.request("GET", "https://www.youtube.com/generate_204") == "response"
    assert captured["timeout"] == 2.5


def test_client_normalizes_transcript_and_falls_back_to_available_track():
    class FakeApi:
        def __init__(self, mode):
            self.mode = mode
            self.calls = []

        def fetch(self, video_id, languages=("en",)):
            self.calls.append((video_id, list(languages)))
            if self.mode == "ok":
                return _fetched(video_id, generated=True, lang="zh-Hans")
            if self.mode == "fallback":
                raise NoTranscriptFound(video_id, languages, [FakeTrack()])
            raise NoTranscriptFound(video_id, languages, [])

    class FakeTrack:
        def fetch(self):
            return _fetched(VID, text="fallback track", lang="ja", generated=False)

    captured = {}

    def factory(proxy, timeout):
        captured.update({"proxy": proxy, "timeout": timeout})
        return FakeApi("ok")

    client = ProxyCaptionsClient(timeout=7.0, api_factory=factory)
    result = client.fetch(VID, "http://1.2.3.4:8080", languages=["zh-Hans", "en"])
    assert captured == {"proxy": "http://1.2.3.4:8080", "timeout": 7.0}
    assert result["status"] == "ok"
    assert result["auto_generated"] is True
    assert result["language"] == "zh-Hans"
    assert result["text"] == "hello world second line"
    assert result["segments"] == [
        {"start": 0.0, "end": 2.5, "text": "hello world"},
        {"start": 2.5, "end": 4.0, "text": "second line"},
    ]

    fallback = ProxyCaptionsClient(api_factory=lambda proxy, timeout: FakeApi("fallback"))
    result2 = fallback.fetch(VID, "http://1.2.3.4:8080", languages=["zh-Hans"])
    assert result2["status"] == "ok" and result2["text"] == "fallback track second line"
    assert result2["auto_generated"] is False
    assert result2["language"] == "ja"

    none = ProxyCaptionsClient(api_factory=lambda proxy, timeout: FakeApi("none"))
    with pytest.raises(NoTranscriptFound):
        none.fetch(VID, "http://1.2.3.4:8080", languages=["zh-Hans"])


def test_transcript_from_fetched_empty_is_no_transcript():
    empty = FetchedTranscript(snippets=[], video_id=VID, language="English", language_code="en", is_generated=True)
    parsed = transcript_from_fetched(empty)
    assert parsed["status"] == "no_transcript" and parsed["text"] == "" and parsed["segments"] == []


def test_classify_captions_errors():
    assert classify_captions_error(RequestBlocked(VID)) == "blocked"
    assert classify_captions_error(NoTranscriptFound(VID, ["en"], [])) == "no_transcript"
    assert classify_captions_error(TranscriptsDisabled(VID)) == "no_transcript"
    assert classify_captions_error(requests.exceptions.ProxyError("x")) == "proxy_error"
    assert classify_captions_error(requests.exceptions.SSLError("x")) == "ssl_error"
    assert classify_captions_error(requests.exceptions.ConnectTimeout("x")) == "timeout"
    assert classify_captions_error(requests.exceptions.ConnectionError("x")) == "connection_error"
    assert classify_captions_error(ValueError("x")) == "error"
