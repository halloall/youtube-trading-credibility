"""webdl (loader.to / p.savenow.to audio download) tests. No network: HTTP and whisper are mocked."""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from youtube import runner as runner_mod
from youtube.apify import ApifyBudget, ApifyClient
from youtube.catalog import load_catalog
from youtube.channels import Channel
from youtube.storage import load_all_transcripts
from youtube.supadata import SupadataBudget, SupadataClient
from youtube.webdl import (
    DownloadClient,
    WebdlBudget,
    WebdlError,
    load_usage,
    month_key,
    usage_path,
)
from youtube.ytdlp import YtdlpError

API_KEY = "test-webdl-key"
VIDEO_ID = "946sFU0XHCc"
NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
CHANNEL = Channel(id="UCtest", name="Test Channel", handle="@test", lang="zh-Hans")


def _json_response(status, payload):
    return status, {}, json.dumps(payload, ensure_ascii=False).encode("utf-8")


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"method": method, "url": url, "headers": headers, "body": body})
        item = self.responses.pop(0) if self.responses else (500, {}, b'{"message":"no scripted response"}')
        if isinstance(item, Exception):
            raise item
        return item


class FakeClock:
    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


class FakeApifyTransport:
    def __init__(self, handler):
        self.handler = handler
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        payload = json.loads(body.decode("utf-8")) if body else None
        self.calls.append({"method": method, "url": url, "body": payload})
        return self.handler(payload)


class FakeYtdlp:
    def __init__(self):
        self.calls = []

    def sleep_between_videos(self):
        pass

    def sleep_short(self):
        pass

    def fetch_metadata(self, video_id):
        self.calls.append(("metadata", video_id))
        raise YtdlpError("blocked", "Sign in to confirm you're not a bot")

    def download_audio(self, video_id, workdir):
        self.calls.append(("audio", video_id))
        raise AssertionError("webdl path must not call yt-dlp audio")


def _disabled_item(video_id):
    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "success": False,
        "error": True,
        "error_type": "TranscriptsDisabled",
        "error_message": "Subtitles are disabled for this video",
        "is_permanent_error": True,
    }


def _catalog_row(video_id, *, status="pending", reason="no_captions", published="2026-12-20T00:00:00Z", duration=300):
    row = {
        "video_id": video_id,
        "channel_id": CHANNEL.id,
        "channel_name": CHANNEL.name,
        "title": f"Catalog {video_id}",
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "published_at": published,
        "duration": duration,
        "transcript_status": status,
    }
    if reason:
        row["transcript_reason"] = reason
    return row


# --------------------------------------------------------------------------- client


def test_fetch_audio_immediate_download_url():
    start = {
        "success": True,
        "id": "v2_stream_1cbb01bcdbd06e5ff026",
        "progress_url": "https://p.savenow.to/api/progress?id=v2_stream_1cbb01bcdbd06e5ff026",
        "title": "Test title",
        "info": {"image": "https://i.ytimg.com/vi/946sFU0XHCc/hqdefault.jpg"},
        "download_url": "https://cdn.example/audio.mp3",
    }
    transport = FakeTransport([_json_response(200, start)])
    client = DownloadClient(API_KEY, transport=transport, sleep=lambda s: None)
    result = client.fetch_audio(VIDEO_ID)
    assert result == {
        "download_url": "https://cdn.example/audio.mp3",
        "title": "Test title",
        "duration_unknown_ok": True,
    }
    assert len(transport.calls) == 1
    url = transport.calls[0]["url"]
    assert url.startswith("https://p.savenow.to/api/v2/download?format=mp3&url=")
    assert "www.youtube.com%2Fwatch%3Fv%3D946sFU0XHCc" in url
    assert url.endswith(f"&apikey={API_KEY}")
    assert transport.calls[0]["method"] == "GET"


def test_fetch_audio_polls_progress_until_ready():
    start = {"success": True, "id": "job1", "progress_url": "https://p.savenow.to/api/progress?id=job1", "title": "T"}
    progress_1 = {"success": True, "progress": 400, "text": "converting"}
    progress_2 = {
        "success": True,
        "progress": 1000,
        "text": "Finished",
        "download_url": "https://cdn.example/final.mp3",
    }
    transport = FakeTransport(
        [_json_response(200, start), _json_response(200, progress_1), _json_response(200, progress_2)]
    )
    clock = FakeClock()
    client = DownloadClient(API_KEY, transport=transport, clock=clock.clock, sleep=clock.sleep, poll_interval=2.0)
    result = client.fetch_audio(VIDEO_ID)
    assert result["download_url"] == "https://cdn.example/final.mp3"
    assert result["duration_unknown_ok"] is True
    assert [call["url"] for call in transport.calls[1:]] == ["https://p.savenow.to/api/progress?id=job1"] * 2
    assert clock.sleeps == [2.0, 2.0]


def test_fetch_audio_progress_timeout_is_bounded():
    start = {"success": True, "id": "job1", "progress_url": "/api/progress?id=job1", "title": "T"}
    transport = FakeTransport(
        [_json_response(200, start)]
        + [_json_response(200, {"success": True, "progress": 100, "text": "converting"}) for _ in range(10)]
    )
    clock = FakeClock()
    client = DownloadClient(
        API_KEY,
        transport=transport,
        clock=clock.clock,
        sleep=clock.sleep,
        poll_interval=2.0,
        poll_timeout=6.0,
    )
    with pytest.raises(WebdlError) as excinfo:
        client.fetch_audio(VIDEO_ID)
    assert excinfo.value.kind == "timeout"
    assert "6s" in excinfo.value.message
    assert len(transport.calls) == 1 + 3  # start + 6s / 2s polls
    assert clock.sleeps == [2.0, 2.0, 2.0]


@pytest.mark.parametrize(
    ("status", "kind"),
    [(401, "auth"), (402, "credits"), (403, "forbidden"), (429, "limit"), (500, "server")],
)
def test_fetch_audio_clean_http_errors(status, kind):
    transport = FakeTransport([(status, {}, b'{"message":"nope"}')])
    client = DownloadClient(API_KEY, transport=transport, sleep=lambda s: None)
    with pytest.raises(WebdlError) as excinfo:
        client.fetch_audio(VIDEO_ID)
    assert excinfo.value.kind == kind
    assert excinfo.value.status == status
    assert "nope" in excinfo.value.message


def test_fetch_audio_success_false_is_failed():
    transport = FakeTransport([_json_response(200, {"success": False, "message": "video unavailable"})])
    client = DownloadClient(API_KEY, transport=transport, sleep=lambda s: None)
    with pytest.raises(WebdlError) as excinfo:
        client.fetch_audio(VIDEO_ID)
    assert excinfo.value.kind == "failed"
    assert "video unavailable" in excinfo.value.message


def test_fetch_audio_missing_key_is_auth_error_and_no_http_call():
    transport = FakeTransport([])
    client = DownloadClient("", transport=transport)
    with pytest.raises(WebdlError) as excinfo:
        client.fetch_audio(VIDEO_ID)
    assert excinfo.value.kind == "auth"
    assert transport.calls == []


def test_fetch_audio_file_writes_temp_mp3_in_dest(tmp_path):
    start = {"success": True, "title": "T", "download_url": "https://cdn.example/a.mp3"}
    transport = FakeTransport([_json_response(200, start), (200, {"content-type": "audio/mpeg"}, b"ID3fakeaudio")])
    client = DownloadClient(API_KEY, transport=transport, sleep=lambda s: None)
    path = client.fetch_audio_file(VIDEO_ID, tmp_path)
    assert path.exists() and path.parent == tmp_path
    assert path.suffix == ".mp3" and path.name.startswith(f"{VIDEO_ID}-")
    assert path.read_bytes() == b"ID3fakeaudio"
    assert transport.calls[1]["url"] == "https://cdn.example/a.mp3"


# --------------------------------------------------------------------------- budget + ledger


def test_budget_records_calls_and_stops_at_run_cap(tmp_path):
    budget = WebdlBudget(tmp_path, max_requests=1, monthly_cap=25, now=NOW)
    assert budget.check() is None and budget.can_request() is True
    budget.record_call(VIDEO_ID, "mp3", "Test title", True, timestamp="2026-12-29T12:00:01Z")
    assert budget.check() == "run_cap"
    assert budget.run_requests == 1 and budget.month_spent == 1 and budget.month_remaining == 24
    budget.record_transcript()
    usage = load_usage(tmp_path)
    month = usage["months"][month_key(NOW)]
    assert month["requests"] == 1 and month["successes"] == 1 and month["transcripts"] == 1
    call = month["calls"][0]
    assert call == {
        "timestamp": "2026-12-29T12:00:01Z",
        "video_id": VIDEO_ID,
        "format": "mp3",
        "title": "Test title",
        "success": True,
    }
    assert usage_path(tmp_path).exists()
    # A second run in the same month reads the ledger and keeps the monthly count.
    budget2 = WebdlBudget(tmp_path, max_requests=5, monthly_cap=25, now=NOW)
    assert budget2.month_spent == 1 and budget2.month_remaining == 24
    # Failure calls are recorded too.
    budget2.record_call("vid2", "mp3", "Other", False, error="HTTP 402")
    usage = load_usage(tmp_path)
    calls = usage["months"][month_key(NOW)]["calls"]
    assert len(calls) == 2 and calls[1]["success"] is False and calls[1]["error"] == "HTTP 402"
    assert usage["months"][month_key(NOW)]["errors"] == 1


def test_budget_monthly_cap_stops_and_rolls_over(tmp_path):
    budget = WebdlBudget(tmp_path, max_requests=10, monthly_cap=2, now=NOW)
    for i in range(2):
        budget.record_call(f"vid{i}", "mp3", f"T{i}", True, timestamp=f"2026-12-29T12:00:0{i}Z")
    assert budget.month_spent == 2 and budget.month_remaining == 0
    assert budget.check() == "monthly_cap"
    # Next month has a fresh bucket.
    next_month = datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc)
    january = WebdlBudget(tmp_path, max_requests=5, monthly_cap=25, now=next_month)
    assert january.month_spent == 0 and january.month_remaining == 25 and january.check() is None
    assert january.month == "2027-01"


def test_budget_finish_updates_totals_and_last_run(tmp_path):
    budget = WebdlBudget(tmp_path, max_requests=3, monthly_cap=25, now=NOW)
    budget.record_call(VIDEO_ID, "mp3", "Test title", True)
    summary = budget.finish()
    assert summary["requests"] == 1 and summary["max_requests"] == 3
    assert summary["monthly_cap"] == 25 and summary["monthly_remaining"] == 24
    usage = load_usage(tmp_path)
    assert usage["totals"]["requests"] == 1 and usage["totals"]["successes"] == 1
    assert usage["last_run"]["requests"] == 1
    assert usage["months"][month_key(NOW)]["invocations"] == 1


# --------------------------------------------------------------------------- runner handoff


def _apify_disabled_transport(video_ids):
    def handler(payload):
        items = []
        for url in payload["youtube_url"]:
            vid = url.rsplit("=", 1)[1]
            if vid in video_ids:
                items.append(_disabled_item(vid))
        return _json_response(201, items)

    return FakeApifyTransport(handler)


def _webdl_transport(download_url="https://cdn.example/audio.mp3", title="Audio Title"):
    start = {"success": True, "id": "job1", "progress_url": "https://p.savenow.to/api/progress?id=job1", "title": title, "download_url": download_url}
    return FakeTransport([_json_response(200, start), (200, {"content-type": "audio/mpeg"}, b"ID3fakeaudio")])


def _whisper_result(*args, **kwargs):
    return {
        "text": "大家好 今天聊聊美股",
        "segments": [{"start": 0.0, "end": 2.0, "text": "大家好 今天聊聊美股"}],
        "language": "zh-Hans",
    }


def _make_fetcher(tmp_path, *, catalog, webdl_max=1, whisper_max=5, download_url="https://cdn.example/audio.mp3", title="Audio Title"):
    stats: dict = {}
    apify_transport = _apify_disabled_transport(set(catalog))
    apify_client = ApifyClient("apify-key", transport=apify_transport, sleep=lambda s: None)
    apify_budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_client = SupadataClient("sd-key", transport=FakeTransport([]), sleep=lambda s: None)
    # 5-credit run cap with 300s videos (estimate 10 credits) => Supadata is out of budget.
    sd_budget = SupadataBudget(tmp_path, max_credits=5, monthly_cap=100, now=NOW)
    webdl_transport = _webdl_transport(download_url=download_url, title=title)
    webdl_client = DownloadClient(API_KEY, transport=webdl_transport, sleep=lambda s: None)
    webdl_budget = WebdlBudget(tmp_path, max_requests=webdl_max, monthly_cap=25, now=NOW)
    logs: list[str] = []
    fetcher = runner_mod.Fetcher(
        tmp_path,
        FakeYtdlp(),
        catalog,
        {},
        stats,
        source="apify",
        whisper=whisper_max > 0,
        whisper_max=whisper_max,
        apify=apify_client,
        apify_budget=apify_budget,
        supadata=sd_client,
        supadata_budget=sd_budget,
        webdl=webdl_client,
        webdl_budget=webdl_budget,
        log=logs.append,
    )
    return fetcher, webdl_transport, apify_transport, webdl_budget, logs, stats


def test_whisper_handoff_after_supadata_out_of_budget_produces_transcript_row(tmp_path, monkeypatch):
    catalog = {VIDEO_ID: _catalog_row(VIDEO_ID, status="unavailable", reason="no_captions", duration=300)}
    fetcher, webdl_transport, _apify_transport, webdl_budget, logs, stats = _make_fetcher(tmp_path, catalog=catalog)
    whisper_calls = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        whisper_calls.append((Path(audio_path), kwargs))
        assert Path(audio_path).exists() and Path(audio_path).read_bytes() == b"ID3fakeaudio"
        return _whisper_result()

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    assert fetcher.process_apify_batch([(VIDEO_ID, CHANNEL)]) == [(VIDEO_ID, "transcript")]

    row = fetcher.catalog[VIDEO_ID]
    assert row["transcript_status"] == "ok"
    assert row["transcript_source"] == "whisper"
    assert row["transcript_reason"] == "generated_from_audio"
    assert row["language"] == "zh-Hans"

    rows = load_all_transcripts(tmp_path)
    assert len(rows) == 1
    trow = rows[0]
    assert trow["video_id"] == VIDEO_ID
    assert trow["transcript_source"] == "whisper"
    assert trow["transcript_reason"] == "generated_from_audio"
    assert trow["text"] == "大家好 今天聊聊美股"
    assert trow["segments"] == [{"start": 0.0, "end": 2.0, "text": "大家好 今天聊聊美股"}]
    assert trow["language"] == "zh-Hans"

    assert len(whisper_calls) == 1
    assert len(webdl_transport.calls) == 2  # download API start + mp3 file
    assert webdl_budget.run_requests == 1 and webdl_budget.month_spent == 1
    assert stats[CHANNEL.id]["whisper"] == 1 and stats[CHANNEL.id]["webdl_transcripts"] == 1
    usage = load_usage(tmp_path)
    month = usage["months"][month_key(NOW)]
    assert month["requests"] == 1 and month["successes"] == 1 and month["transcripts"] == 1
    assert month["calls"][0]["video_id"] == VIDEO_ID
    assert month["calls"][0]["format"] == "mp3"
    assert month["calls"][0]["title"] == "Audio Title"
    assert month["calls"][0]["success"] is True
    assert any("whisper:webdl" in line for line in logs)


def test_whisper_handoff_budget_stop_after_first_request(tmp_path, monkeypatch):
    vids = ["vidNoCap001", "vidNoCap002"]
    catalog = {vid: _catalog_row(vid, status="pending", reason="no_captions", duration=300) for vid in vids}
    fetcher, webdl_transport, _apify_transport, webdl_budget, logs, stats = _make_fetcher(
        tmp_path, catalog=catalog, webdl_max=1
    )
    whisper_calls = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        whisper_calls.append(Path(audio_path).name)
        return _whisper_result()

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    results = fetcher.process_apify_batch([(vids[0], CHANNEL), (vids[1], CHANNEL)])
    assert results == [(vids[0], "transcript"), (vids[1], "unavailable")]

    assert fetcher.catalog[vids[0]]["transcript_status"] == "ok"
    assert fetcher.catalog[vids[0]]["transcript_source"] == "whisper"
    assert fetcher.catalog[vids[0]]["transcript_reason"] == "generated_from_audio"
    # Second video stays queued: Supadata capped and the webdl run cap is spent.
    assert fetcher.catalog[vids[1]]["transcript_status"] == "pending"
    assert fetcher.catalog[vids[1]]["transcript_reason"] == "no_captions"
    # Planned budget stop: source stops the run but exits 0.
    assert fetcher.stopped is True
    assert fetcher.stop_kind == "webdl_requests"
    assert runner_mod._fetcher_exit_code(fetcher) == 0
    assert len(whisper_calls) == 1
    assert len(webdl_transport.calls) == 2  # only one video requested; the second never called the API
    assert webdl_budget.run_requests == 1
    assert len(load_all_transcripts(tmp_path)) == 1
    usage = load_usage(tmp_path)
    assert len(usage["months"][month_key(NOW)]["calls"]) == 1
    assert any("stopped for this run" in line for line in logs)


def test_webdl_402_stops_and_leaves_row_pending(tmp_path, monkeypatch):
    catalog = {VIDEO_ID: _catalog_row(VIDEO_ID, status="pending", reason="no_captions", duration=300)}
    stats: dict = {}
    apify_client = ApifyClient("apify-key", transport=_apify_disabled_transport({VIDEO_ID}), sleep=lambda s: None)
    apify_budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_client = SupadataClient("sd-key", transport=FakeTransport([]), sleep=lambda s: None)
    sd_budget = SupadataBudget(tmp_path, max_credits=5, monthly_cap=100, now=NOW)
    webdl_transport = FakeTransport([(402, {}, b'{"message":"payment required"}')])
    webdl_client = DownloadClient(API_KEY, transport=webdl_transport, sleep=lambda s: None)
    webdl_budget = WebdlBudget(tmp_path, max_requests=3, monthly_cap=25, now=NOW)
    logs: list[str] = []
    fetcher = runner_mod.Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, stats,
        source="apify", whisper=True, whisper_max=5,
        apify=apify_client, apify_budget=apify_budget,
        supadata=sd_client, supadata_budget=sd_budget,
        webdl=webdl_client, webdl_budget=webdl_budget, log=logs.append,
    )
    monkeypatch.setattr(runner_mod, "transcribe_audio", lambda *a, **k: pytest.fail("no audio, no whisper"))
    assert fetcher.process_apify_batch([(VIDEO_ID, CHANNEL)]) == [(VIDEO_ID, "unavailable")]
    row = fetcher.catalog[VIDEO_ID]
    assert row["transcript_status"] == "pending" and row["transcript_reason"] == "no_captions"
    assert fetcher.stopped is True and fetcher.stop_kind == "webdl_requests"
    assert fetcher.webdl_stopped is True and fetcher.webdl_stop_kind == "credits"
    assert runner_mod._fetcher_exit_code(fetcher) == 0
    assert webdl_budget.run_requests == 1 and webdl_budget.month_spent == 1
    usage = load_usage(tmp_path)
    call = usage["months"][month_key(NOW)]["calls"][0]
    assert call["success"] is False and "payment required" in call["error"]
    assert usage["months"][month_key(NOW)]["errors"] == 1
    assert any("[webdl:credits]" in line for line in logs)


def test_setup_webdl_off_default_missing_key_and_enabled(tmp_path, monkeypatch):
    monkeypatch.delenv("VIDEODOWNLOADAPI_KEY", raising=False)
    client, budget, info = runner_mod._setup_webdl(
        tmp_path, source="auto", max_requests=0, monthly_cap=25, api_key=None, log=lambda m: None
    )
    assert client is None and budget is None and info["enabled"] is False
    client, budget, info = runner_mod._setup_webdl(
        tmp_path, source="auto", max_requests=1, monthly_cap=25, api_key=None, log=lambda m: None
    )
    assert client is None and budget is None and info["enabled"] is False
    assert "VIDEODOWNLOADAPI_KEY is not set" in info["disabled_reason"]
    client, budget, info = runner_mod._setup_webdl(
        tmp_path, source="auto", max_requests=1, monthly_cap=25, api_key="k", log=lambda m: None
    )
    assert client is not None and budget is not None and info["enabled"] is True
    assert info["max_requests"] == 1 and info["monthly_cap"] == 25
