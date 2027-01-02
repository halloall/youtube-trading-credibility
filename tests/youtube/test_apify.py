"""Apify johnvc/YoutubeTranscripts tests. No network: the HTTP layer is mocked."""

import json
from datetime import datetime, timezone

import pytest
import yaml

from youtube import runner as runner_mod
from youtube.apify import (
    ApifyBudget,
    ApifyClient,
    ApifyError,
    cache_path,
    fetch_batch,
    load_cache,
    load_usage,
    month_key,
    parse_dataset_items,
    parse_item,
    prune_cache,
    save_cache,
)
from youtube.catalog import catalog_path, load_catalog, save_catalog
from youtube.channels import Channel
from youtube.manifest import save_uploads_cache
from youtube.runner import (
    Fetcher,
    _fetcher_exit_code,
    _next_candidate,
    _process_candidates,
    _setup_apify,
    run_backfill,
)
from youtube.storage import load_all_transcripts
from youtube.supadata import SupadataBudget, SupadataClient
from youtube.ytdlp import YtdlpError

API_KEY = "test-apify-token"
VIDEO_ID = "XGprSA41GNA"
NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
CUTOFF = datetime(2025, 12, 29, tzinfo=timezone.utc)


def _json_response(status, payload, headers=None):
    return status, headers or {}, json.dumps(payload, ensure_ascii=False).encode("utf-8")


class FakeApifyTransport:
    """Scripted HTTP transport: (method, url, headers, body, timeout) -> (status, headers, bytes)."""

    def __init__(self, responses=None, handler=None):
        self.responses = list(responses or [])
        self.handler = handler
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        payload = json.loads(body.decode("utf-8")) if body else None
        self.calls.append({"method": method, "url": url, "headers": headers, "body": payload, "timeout": timeout})
        if self.handler is not None:
            return self.handler(payload)
        item = self.responses.pop(0) if self.responses else (500, {}, b'{"error":{"message":"no scripted response"}}')
        if isinstance(item, Exception):
            raise item
        return item


def _ids_from_body(payload):
    return [url.rsplit("=", 1)[1] for url in payload["youtube_url"]]


def _transcript_handler(vids):
    def handler(payload):
        items = [
            _item(vid, title=f"Title {vid}")
            for vid in _ids_from_body(payload)
            if vid in vids
        ]
        return _json_response(201, items)

    return handler


class FakeYtdlp:
    """yt-dlp stand-in: metadata raises a bot-block error like the cloud IP block."""

    def __init__(self, *, blocked=True):
        self.calls = []
        self.blocked = blocked

    def sleep_between_videos(self):
        pass

    def sleep_short(self):
        pass

    def fetch_metadata(self, video_id):
        self.calls.append(("metadata", video_id))
        if self.blocked:
            raise YtdlpError("blocked", "Sign in to confirm you're not a bot")
        return {
            "video_id": video_id,
            "published_at": "2026-12-20T00:00:00Z",
            "duration": 60,
            "title": "Title",
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "description": "",
            "subtitles": [],
            "automatic_captions": [],
        }

    def download_subtitle(self, *args, **kwargs):  # pragma: no cover - must not be called
        raise AssertionError("unexpected yt-dlp subtitle call")

    def download_audio(self, *args, **kwargs):  # pragma: no cover - must not be called
        raise AssertionError("unexpected yt-dlp audio call")


def _item(video_id=VIDEO_ID, **overrides):
    base = {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "success": True,
        "error": False,
        "title": "  Test  Video  title ",
        "description": "A description",
        "channel_id": "UCtest",
        "channel_name": "Test Channel",
        "video_duration_seconds": 780,
        "total_seconds": 780,
        "view_count": 12345,
        "tags": ["stocks", "trading"],
        "was_live": False,
        "upload_date": "2026-12-20",
        "language": "Chinese (Simplified)",
        "language_code": "zh-Hans",
        "is_generated": False,
        "non_timestamped": "大家好 今天聊聊美股",
        "timestamped": [
            {"text": "大家好", "start": 0.5, "duration": 2.0},
            {"text": "今天聊聊美股", "start": 2.5, "duration": 2.7},
        ],
    }
    base.update(overrides)
    return base


def _disabled_item(video_id="nocap123456"):
    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "success": False,
        "error": True,
        "error_type": "TranscriptsDisabled",
        "error_message": "Subtitles are disabled for this video",
        "is_permanent_error": True,
    }


def _not_found_item(video_id="notfound123"):
    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "success": False,
        "error": True,
        "error_type": "NoTranscriptFound",
        "error_message": "No transcript found",
        "is_permanent_error": True,
    }


def _catalog_row(video_id, *, channel_id="UCtest", status="pending", published="2026-12-01T00:00:00Z", duration=300):
    return {
        "video_id": video_id,
        "channel_id": channel_id,
        "channel_name": "Test Channel",
        "title": f"Catalog {video_id}",
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "published_at": published,
        "duration": duration,
        "transcript_status": status,
    }


CHANNEL = Channel(id="UCtest", name="Test Channel", handle="@test", lang="zh-Hans")


# --------------------------------------------------------------------------- payload mapping


def test_parse_item_transcript_with_metadata():
    res = parse_item(_item())
    assert res["result"] == "transcript"
    assert res["video_id"] == VIDEO_ID
    assert res["text"] == "大家好 今天聊聊美股"
    assert res["language"] == "zh-Hans"
    assert res["source"] == "manual" and res["is_auto_generated"] is False
    assert res["segments"] == [
        {"start": 0.5, "end": 2.5, "text": "大家好"},
        {"start": 2.5, "end": 5.2, "text": "今天聊聊美股"},
    ]
    meta = res["meta"]
    assert meta["title"] == "Test Video title"
    assert meta["description"] == "A description"
    assert meta["channel_id"] == "UCtest"
    assert meta["channel_name"] == "Test Channel"
    assert meta["duration"] == 780
    assert meta["view_count"] == 12345
    assert meta["tags"] == ["stocks", "trading"]
    assert meta["was_live"] is False
    assert meta["published_at"] == "2026-12-20T00:00:00Z"


def test_parse_item_auto_captions_plain_text_only():
    res = parse_item(
        {
            "url": f"https://www.youtube.com/watch?v={VIDEO_ID}",
            "success": True,
            "is_generated": True,
            "language": "English",
            "total_seconds": 120,
            "non_timestamped": "hello  world\n again",
            "timestamped": [],
        }
    )
    assert res["result"] == "transcript"
    assert res["video_id"] == VIDEO_ID  # taken from the url
    assert res["source"] == "auto"
    assert res["text"] == "hello world again"
    assert res["segments"] == [{"start": 0.0, "end": 120.0, "text": "hello world again"}]
    assert res["language"] == "en" or res["language"] is None


def test_parse_item_transcripts_disabled_is_no_captions():
    res = parse_item(_disabled_item())
    assert res["result"] == "no_captions"
    assert res["reason"] == "no_captions"
    assert res["error_type"] == "TranscriptsDisabled"
    assert res["video_id"] == "nocap123456"


def test_parse_item_other_permanent_error_is_not_supadata_candidate():
    res = parse_item(_not_found_item())
    assert res["result"] == "no_captions"
    assert res["reason"] == "no_transcript_found"
    assert res["reason"] != "no_captions"


def test_parse_item_transient_error_is_retryable():
    res = parse_item(
        {
            "video_id": VIDEO_ID,
            "success": False,
            "error": True,
            "error_type": "IpBlocked",
            "error_message": "IP blocked",
            "is_permanent_error": True,
        }
    )
    assert res["result"] == "error"
    assert res["kind"] == "item"


def test_parse_dataset_items_maps_by_video_id_and_flags_missing():
    parsed = parse_dataset_items([_item("vid1"), _disabled_item("vid2")], ["vid1", "vid2", "vid3"])
    assert parsed["vid1"]["result"] == "transcript"
    assert parsed["vid2"]["result"] == "no_captions"
    assert parsed["vid3"]["result"] == "error" and parsed["vid3"]["kind"] == "missing"


# --------------------------------------------------------------------------- client + batching


def test_client_request_shape_and_auth_header():
    transport = FakeApifyTransport([_json_response(201, [_item()])])
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    items = client.fetch_items([VIDEO_ID])

    assert isinstance(items, list) and items[0]["video_id"] == VIDEO_ID
    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["method"] == "POST"
    assert call["url"] == (
        f"https://api.apify.com/v2/acts/johnvc~YoutubeTranscripts/run-sync-get-dataset-items?token={API_KEY}"
    )
    assert call["headers"]["Authorization"] == f"Bearer {API_KEY}"
    assert call["body"] == {
        "youtube_url": [f"https://www.youtube.com/watch?v={VIDEO_ID}"],
        "languages": ["zh-Hans", "zh-Hant", "zh", "en"],
        "transcript_type": "any",
    }


def test_client_free_tier_notice_raises_credits_stop():
    notice = [
        {
            "free_tier_notice": True,
            "notice": "free_tier_limit_reached",
            "message": "Free monthly allowance reached for this Actor.",
            "free_allowance_usd": 2,
            "used_this_month_usd": 2.002,
        }
    ]
    transport = FakeApifyTransport(handler=lambda payload: _json_response(201, notice))
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    with pytest.raises(ApifyError) as excinfo:
        client.fetch_items([VIDEO_ID])
    assert excinfo.value.kind == "credits"
    assert "allowance" in excinfo.value.message.lower()


def test_fetch_batch_splits_more_than_100_ids():
    ids = [f"vid{i:08d}" for i in range(150)]
    calls = []

    def handler(payload):
        chunk = _ids_from_body(payload)
        calls.append({"ids": chunk, "languages": payload["languages"]})
        items = [
            {"video_id": vid, "success": True, "non_timestamped": f"text {vid}", "total_seconds": 60}
            for vid in chunk
        ]
        return _json_response(201, items)

    transport = FakeApifyTransport(handler=handler)
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    results = fetch_batch(client, ids)

    assert [len(c["ids"]) for c in calls] == [100, 50]
    assert calls[0]["ids"] == ids[:100] and calls[1]["ids"] == ids[100:]
    assert calls[0]["languages"] == ["zh-Hans", "zh-Hant", "zh", "en"]
    assert len(results) == 150
    assert results[ids[149]]["result"] == "transcript"
    assert results[ids[149]]["text"] == f"text {ids[149]}"


def test_client_retries_5xx_then_succeeds_and_does_not_retry_401():
    sleeps = []
    transport = FakeApifyTransport(
        [
            (502, {}, b'{"error":{"message":"bad gateway"}}'),
            _json_response(201, [_item()]),
        ]
    )
    client = ApifyClient(API_KEY, transport=transport, sleep=sleeps.append)
    items = client.fetch_items([VIDEO_ID])
    assert items[0]["video_id"] == VIDEO_ID
    assert sleeps == [10.0]
    assert len(transport.calls) == 2

    sleeps2 = []
    transport2 = FakeApifyTransport([(401, {}, b'{"error":{"message":"Invalid token"}}')])
    client2 = ApifyClient(API_KEY, transport=transport2, sleep=sleeps2.append)
    with pytest.raises(ApifyError) as excinfo:
        client2.fetch_items([VIDEO_ID])
    assert excinfo.value.kind == "auth"
    assert sleeps2 == [] and len(transport2.calls) == 1


# --------------------------------------------------------------------------- budget + ledger


def test_budget_run_cap_monthly_cap_and_cost(tmp_path):
    data_dir = tmp_path
    budget = ApifyBudget(data_dir, max_runs=2, monthly_cap=3, now=NOW)
    assert budget.check() is None
    budget.note_batch(2)
    budget.record_no_captions()
    budget.record_error()
    assert budget.run_runs == 0 and budget.month_spent == 0
    budget.record_transcript()
    assert budget.run_runs == 1 and budget.month_spent == 1
    assert budget.check() is None
    budget.record_transcript()
    assert budget.check() == "run_cap"
    assert budget.run_remaining == 0
    info = budget.finish()
    assert info["runs_spent"] == 2
    assert info["runs_spent_this_month"] == 2
    assert info["monthly_remaining"] == 1
    assert info["batch_calls"] == 1 and info["requests"] == 2
    assert info["no_captions"] == 1 and info["errors"] == 1
    assert info["estimated_cost_usd"] == pytest.approx(0.0055)

    ledger = load_usage(data_dir)
    bucket = ledger["months"][month_key(NOW)]
    assert bucket["runs"] == 2 and bucket["transcripts"] == 2
    assert bucket["no_captions"] == 1 and bucket["errors"] == 1
    assert ledger["totals"]["runs"] == 2

    # Monthly cap persists across runs in the same month.
    budget2 = ApifyBudget(data_dir, max_runs=5, monthly_cap=3, now=NOW)
    assert budget2.month_spent == 2 and budget2.month_remaining == 1
    budget2.record_transcript()
    assert budget2.check() == "monthly_cap"
    budget2.finish()
    assert load_usage(data_dir)["totals"]["runs"] == 3


def test_budget_zero_max_runs(tmp_path):
    budget = ApifyBudget(tmp_path, max_runs=0, monthly_cap=10, now=NOW)
    assert budget.check() == "max_runs_zero"
    assert budget.run_remaining == 0


# --------------------------------------------------------------------------- setup


def test_setup_apify_disabled_missing_key_and_enabled(tmp_path, monkeypatch):
    logs = []
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    client, budget, info = _setup_apify(tmp_path, source="auto", max_runs=0, monthly_cap=1800, api_key=None, log=logs.append)
    assert client is None and budget is None and info["enabled"] is False
    assert "max-runs is 0" in info["disabled_reason"]
    assert logs == []

    client, budget, info = _setup_apify(tmp_path, source="apify", max_runs=0, monthly_cap=1800, api_key=None, log=logs.append)
    assert client is None and "WARNING" in logs[0]

    logs.clear()
    client, budget, info = _setup_apify(tmp_path, source="auto", max_runs=10, monthly_cap=1800, api_key="", log=logs.append)
    assert client is None and budget is None and info["enabled"] is False
    assert info["disabled_reason"] == "APIFY_TOKEN is not set; Apify skipped"
    assert logs == ["[apify] WARNING: APIFY_TOKEN is not set; Apify skipped"]

    client, budget, info = _setup_apify(tmp_path, source="ytdlp", max_runs=10, monthly_cap=1800, api_key="k", log=logs.append)
    assert client is None and info["enabled"] is False and "does not use Apify" in info["disabled_reason"]

    client, budget, info = _setup_apify(tmp_path, source="auto", max_runs=10, monthly_cap=1800, api_key="k", log=logs.append)
    assert client is not None and budget is not None and info["enabled"] is True
    assert info["max_runs"] == 10 and info["monthly_cap"] == 1800


# --------------------------------------------------------------------------- Fetcher batch + cache


def test_process_apify_batch_maps_results_caches_and_does_not_pay_twice(tmp_path):
    stats = {}
    catalog = {
        "vid1": _catalog_row("vid1"),
        "vid2": _catalog_row("vid2"),
        "vid3": _catalog_row("vid3"),
    }
    items = [_item("vid1"), _disabled_item("vid2"), _not_found_item("vid3")]
    transport = FakeApifyTransport(handler=lambda payload: _json_response(201, items))
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="apify", apify=client, apify_budget=budget, log=lambda m: None,
    )
    outcomes = fetcher.process_apify_batch([("vid1", CHANNEL), ("vid2", CHANNEL), ("vid3", CHANNEL)])
    assert outcomes == [("vid1", "transcript"), ("vid2", "unavailable"), ("vid3", "unavailable")]
    assert budget.run_runs == 1 and budget.run_batch_calls == 1 and budget.run_requests == 3
    assert budget.month_counts["runs"] == 1

    row = fetcher.catalog["vid1"]
    assert row["transcript_status"] == "ok"
    assert row["transcript_source"] == "manual"
    assert row["language"] == "zh-Hans"
    assert row["title"] == "Test Video title"
    assert row["description"] == "A description"
    assert row["duration"] == 780
    assert row["view_count"] == 12345
    assert row["tags"] == ["stocks", "trading"]
    assert row["was_live"] is False
    assert row["published_at"] == "2026-12-20T00:00:00Z"
    transcripts = load_all_transcripts(tmp_path)
    assert len(transcripts) == 1
    assert transcripts[0]["video_id"] == "vid1"
    assert transcripts[0]["text"] == "大家好 今天聊聊美股"
    assert transcripts[0]["segments"][0]["text"] == "大家好"

    assert fetcher.catalog["vid2"]["transcript_status"] == "pending"
    assert fetcher.catalog["vid2"]["transcript_reason"] == "no_captions"
    assert fetcher.catalog["vid2"]["route"] == "whisper"
    assert fetcher.catalog["vid3"]["transcript_status"] == "unavailable"
    assert fetcher.catalog["vid3"]["transcript_reason"] == "no_transcript_found"

    cache = load_cache(tmp_path)
    # Transcripts and no_captions rows (including permanent no_transcript_found) are cached.
    assert set(cache) == {"vid1", "vid2", "vid3"}
    assert cache["vid2"]["reason"] == "no_captions" and cache["vid3"]["result"] == "no_captions"
    assert cache_path(tmp_path).exists()

    # Repeat run: cached transcript costs nothing even if the catalog row was not saved.
    fetcher.catalog["vid1"]["transcript_status"] = "pending"
    budget2 = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    fetcher2 = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), fetcher.catalog, {}, {},
        source="apify", apify=client, apify_budget=budget2, log=lambda m: None,
    )
    outcomes2 = fetcher2.process_apify_batch([("vid1", CHANNEL), ("vid2", CHANNEL)])
    assert outcomes2 == [("vid1", "transcript"), ("vid2", "unavailable")]
    assert len(transport.calls) == 1  # no new actor run
    assert budget2.run_batch_calls == 0 and budget2.run_runs == 0
    assert fetcher2.catalog["vid1"]["transcript_status"] == "ok"
    assert fetcher2.stats_for(CHANNEL.id)["skipped_cached"] >= 0

    # prune_cache drops transcript entries already stored in transcripts/; no_captions stay.
    removed = prune_cache(tmp_path, fetcher2.catalog)
    assert removed == 1
    assert set(load_cache(tmp_path)) == {"vid2", "vid3"}


def test_process_apify_batch_missing_dataset_row_is_unavailable_without_failure_streak(tmp_path):
    stats = {}
    catalog = {"vid1": _catalog_row("vid1")}
    transport = FakeApifyTransport(handler=lambda payload: _json_response(201, []))
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="apify", apify=client, apify_budget=budget, log=lambda m: None,
    )
    assert fetcher.process_apify_batch([("vid1", CHANNEL)]) == [("vid1", "unavailable")]
    row = fetcher.catalog["vid1"]
    assert row["transcript_status"] == "unavailable" and row["transcript_reason"] == "no_transcript_found"
    assert fetcher.stats_for(CHANNEL.id)["apify_errors"] == 1
    assert fetcher.stats_for(CHANNEL.id)["failed"] == 0
    assert fetcher.consecutive_failures == 0


def test_process_apify_batch_stops_at_run_budget(tmp_path):
    stats = {}
    catalog = {vid: _catalog_row(vid) for vid in ("vid1", "vid2", "vid3")}
    transport = FakeApifyTransport(handler=_transcript_handler({"vid1", "vid2", "vid3"}))
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=1, monthly_cap=1800, now=NOW)
    logs = []
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="apify", apify=client, apify_budget=budget, log=logs.append,
    )
    outcomes = fetcher.process_apify_batch([("vid1", CHANNEL), ("vid2", CHANNEL), ("vid3", CHANNEL)])
    assert outcomes == [("vid1", "transcript"), ("vid2", "credits"), ("vid3", "credits")]
    assert len(transport.calls) == 1 and _ids_from_body(transport.calls[0]["body"]) == ["vid1"]
    assert budget.run_runs == 1 and budget.run_batch_calls == 1
    assert fetcher.stopped is True and fetcher.stop_kind == "apify_credits"
    assert "Apify run budget reached" in fetcher.stop_reason
    assert _fetcher_exit_code(fetcher) == 0
    assert fetcher.catalog["vid2"]["transcript_status"] == "pending"
    assert fetcher.catalog["vid3"]["transcript_status"] == "pending"


def test_process_apify_batch_records_transient_batch_error_without_charge(tmp_path):
    stats = {}
    catalog = {"vid1": _catalog_row("vid1")}
    transport = FakeApifyTransport([(402, {}, b'{"error":{"message":"Not enough monthly usage"}}')])
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="apify", apify=client, apify_budget=budget, log=lambda m: None,
    )
    outcomes = fetcher.process_apify_batch([("vid1", CHANNEL)])
    assert outcomes == [("vid1", "batch_error")]
    assert budget.run_runs == 0 and budget.run_errors == 1
    assert fetcher.apify_stopped is True and fetcher.apify_stop_kind == "credits"
    assert "Not enough monthly usage" in fetcher.apify_budget.stop_reason
    assert fetcher.catalog["vid1"]["transcript_status"] == "pending"
    assert fetcher.apify_capacity() == 0
    assert _fetcher_exit_code(fetcher) == 0


def test_transcripts_disabled_goes_to_supadata_only(tmp_path):
    stats = {}
    catalog = {vid: _catalog_row(vid, duration=300) for vid in ("vid1", "vid2", "vid3")}
    items = [_item("vid1"), _disabled_item("vid2"), _not_found_item("vid3")]
    apify_transport = FakeApifyTransport(handler=lambda payload: _json_response(201, items))
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):
        sd_calls.append({"method": method, "url": url, "headers": headers})
        return _json_response(
            200,
            {"content": "大家好 我 是 M AC D 指标", "lang": "zh"},
            {"x-billable-requests": "4"},
        )

    apify_client = ApifyClient(API_KEY, transport=apify_transport, sleep=lambda s: None)
    sd_client = SupadataClient("sd-key", transport=sd_transport, sleep=lambda s: None)
    apify_budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="auto",
        apify=apify_client,
        apify_budget=apify_budget,
        supadata=sd_client,
        supadata_budget=sd_budget,
        log=lambda m: None,
    )
    outcomes = fetcher.process_apify_batch([("vid1", CHANNEL), ("vid2", CHANNEL), ("vid3", CHANNEL)])
    assert outcomes == [("vid1", "transcript"), ("vid2", "transcript"), ("vid3", "unavailable")]
    assert len(sd_calls) == 1
    assert "946sFU0XHCc" not in sd_calls[0]["url"]
    assert "v%3Dvid2" in sd_calls[0]["url"] and "mode=generate" in sd_calls[0]["url"] and "text=true" in sd_calls[0]["url"]
    assert sd_calls[0]["headers"]["x-api-key"] == "sd-key"
    assert sd_budget.run_credits == 4 and sd_budget.run_transcripts == 1
    assert apify_budget.run_runs == 1  # only vid1 cost an Apify run
    row2 = fetcher.catalog["vid2"]
    assert row2["transcript_status"] == "ok" and row2["transcript_source"] == "auto"
    transcript = [t for t in load_all_transcripts(tmp_path) if t["video_id"] == "vid2"][0]
    assert transcript["text"] == "大家好我是 MACD 指标"
    assert "M AC D" not in transcript["text"]
    # NoTranscriptFound is not a Supadata candidate.
    assert fetcher.catalog["vid3"]["transcript_status"] == "unavailable"
    assert fetcher.catalog["vid3"]["transcript_reason"] == "no_transcript_found"
    assert fetcher.stats_for(CHANNEL.id)["supadata_transcripts"] == 1
    assert fetcher.stats_for(CHANNEL.id)["apify_transcripts"] == 1


def test_supadata_budget_exhaustion_keeps_rows_pending_and_apify_running(tmp_path):
    stats = {}
    catalog = {"vid2": _catalog_row("vid2", duration=780), "vid3": _catalog_row("vid3", duration=780)}
    apify_transport = FakeApifyTransport(
        handler=lambda payload: _json_response(201, [_disabled_item(vid) for vid in _ids_from_body(payload)])
    )
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):  # pragma: no cover - must not be called
        sd_calls.append(url)
        return _json_response(200, {"content": "x", "lang": "en"})

    apify_client = ApifyClient(API_KEY, transport=apify_transport, sleep=lambda s: None)
    sd_client = SupadataClient("sd-key", transport=sd_transport, sleep=lambda s: None)
    apify_budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_budget = SupadataBudget(tmp_path, max_credits=5, monthly_cap=100, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="auto",
        apify=apify_client,
        apify_budget=apify_budget,
        supadata=sd_client,
        supadata_budget=sd_budget,
        log=lambda m: None,
    )
    outcomes = fetcher.process_apify_batch([("vid2", CHANNEL), ("vid3", CHANNEL)])
    assert outcomes == [("vid2", "unavailable"), ("vid3", "unavailable")]
    assert sd_calls == []  # estimate 26 credits > remaining 5
    assert sd_budget.run_credits == 0 and sd_budget.run_requests == 0
    # Supadata stops for this run, but the Apify run and the fetcher keep going.
    assert fetcher.supadata_stopped is True and fetcher.supadata_stop_kind == "credits"
    assert fetcher.stopped is False and _fetcher_exit_code(fetcher) == 0
    for vid in ("vid2", "vid3"):
        assert fetcher.catalog[vid]["transcript_status"] == "pending"
        assert fetcher.catalog[vid]["transcript_reason"] == "no_captions"
        assert vid in load_cache(tmp_path)  # cached Apify result, free to replay next run
    assert apify_budget.run_batch_calls == 1 and apify_budget.run_runs == 0


def test_no_captions_row_retried_via_supadata_from_cache(tmp_path):
    stats = {}
    catalog = {"vid2": _catalog_row("vid2", duration=300)}
    apify_transport = FakeApifyTransport(handler=lambda payload: _json_response(201, [_disabled_item("vid2")]))
    sd_calls = []
    sd_responses = [
        (429, {}, b'{"error":"limit-exceeded","message":"Limit Exceeded"}'),
        _json_response(200, {"content": "你 好 世 界", "lang": "zh"}, {"x-billable-requests": "2"}),
    ]

    def sd_transport(method, url, headers, body, timeout):
        sd_calls.append(url)
        return sd_responses.pop(0)

    apify_client = ApifyClient(API_KEY, transport=apify_transport, sleep=lambda s: None)
    sd_client = SupadataClient("sd-key", transport=sd_transport, sleep=lambda s: None)
    apify_budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="auto", apify=apify_client, apify_budget=apify_budget,
        supadata=sd_client, supadata_budget=sd_budget, log=lambda m: None,
    )
    assert fetcher.process_apify_batch([("vid2", CHANNEL)]) == [("vid2", "unavailable")]
    assert len(sd_calls) == 1 and len(apify_transport.calls) == 1
    assert fetcher.supadata_stopped is True and fetcher.supadata_stop_kind == "limit"
    assert fetcher.catalog["vid2"]["transcript_status"] == "pending"
    assert fetcher.catalog["vid2"]["transcript_reason"] == "no_captions"

    # Next run: the row is still a candidate, Apify is answered from the cache (no actor call),
    # and Supadata gets its second chance.
    assert _next_candidate([{"video_id": "vid2"}], 0, fetcher.catalog, None, False, True)[1] == {"video_id": "vid2"}
    # An unavailable row with reason no_captions is a candidate only while Supadata is enabled.
    unavailable_no_captions = {"vid2": {**fetcher.catalog["vid2"], "transcript_status": "unavailable"}}
    assert _next_candidate([{"video_id": "vid2"}], 0, unavailable_no_captions, None, False, True)[1] == {"video_id": "vid2"}
    assert _next_candidate([{"video_id": "vid2"}], 0, unavailable_no_captions, None, False, False)[1] is None
    apify_budget2 = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_budget2 = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    fetcher2 = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), fetcher.catalog, {}, stats,
        source="auto", apify=apify_client, apify_budget=apify_budget2,
        supadata=sd_client, supadata_budget=sd_budget2, log=lambda m: None,
    )
    assert fetcher2.process_apify_batch([("vid2", CHANNEL)]) == [("vid2", "transcript")]
    assert len(apify_transport.calls) == 1  # cache hit, no new Apify call
    assert apify_budget2.run_batch_calls == 0 and apify_budget2.run_runs == 0
    assert len(sd_calls) == 2 and sd_budget2.run_credits == 2
    row = fetcher2.catalog["vid2"]
    assert row["transcript_status"] == "ok" and row["transcript_source"] == "auto"
    transcript = [t for t in load_all_transcripts(tmp_path) if t["video_id"] == "vid2"][0]
    assert transcript["text"] == "你好世界"


def test_next_candidate_skips_pending_no_captions_when_supadata_not_allowed():
    catalog = {
        "vid1": {**_catalog_row("vid1"), "transcript_status": "pending", "transcript_reason": "no_captions"},
        "vid2": _catalog_row("vid2"),
    }
    uploads = [{"video_id": "vid1"}, {"video_id": "vid2"}]
    # Supadata stopped/capped: the queued captions-off row is skipped, the pending row is taken.
    cursor, entry, done = _next_candidate(uploads, 0, catalog, None, False, False)
    assert entry == {"video_id": "vid2"} and cursor == 2 and done is False
    # Supadata allowed again: the queued captions-off row comes first.
    cursor, entry, done = _next_candidate(uploads, 0, catalog, None, False, True)
    assert entry == {"video_id": "vid1"} and cursor == 1 and done is False
    # Only queued captions-off rows left and Supadata not allowed: scan ends, rows stay pending.
    cursor, entry, done = _next_candidate([{"video_id": "vid1"}], 0, catalog, None, False, False)
    assert entry is None and done is True
    # Whisper allowed still takes them.
    cursor, entry, done = _next_candidate([{"video_id": "vid1"}], 0, catalog, None, True, False)
    assert entry == {"video_id": "vid1"} and done is False
    # Supadata allowed but the remaining credits cannot cover the video estimate: skipped.
    big = {"vid3": {**_catalog_row("vid3", duration=3600), "transcript_status": "pending", "transcript_reason": "no_captions"}}
    assert _next_candidate([{"video_id": "vid3"}], 0, big, None, False, True, 38)[1] is None
    # Affordable estimate (300 s -> 10 credits <= 38): candidate again.
    small = {"vid4": {**_catalog_row("vid4", duration=300), "transcript_status": "pending", "transcript_reason": "no_captions"}}
    assert _next_candidate([{"video_id": "vid4"}], 0, small, None, False, True, 38)[1] == {"video_id": "vid4"}


def test_run_backfill_skips_queued_captions_off_rows_when_supadata_is_stopped(tmp_path, monkeypatch):
    """When Supadata stops, pending/no_captions rows are not replayed: the 150-attempt budget
    goes to fetchable pending rows and the captions-off rows stay queued."""
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump(
            {
                "channels": [
                    {"name": "Chan One", "id": "UCchan1", "handle": "@one", "lang": "en"},
                    {"name": "Chan Two", "id": "UCchan2", "handle": "@two", "lang": "en"},
                ]
            }
        ),
        encoding="utf-8",
    )
    ids = {"UCchan1": ["vidA1000001", "vidA2000001", "vidA3000001"], "UCchan2": ["vidB1000001", "vidB2000001", "vidB3000001"]}
    for cid, vids in ids.items():
        save_uploads_cache(tmp_path, cid, f"Chan {cid}", [{"video_id": v} for v in vids], limit=500)
    queued = {**_catalog_row("vidA1000001", channel_id="UCchan1", duration=3600), "transcript_status": "pending", "transcript_reason": "no_captions"}
    queued_b = {**_catalog_row("vidB2000001", channel_id="UCchan2", duration=3600), "transcript_status": "pending", "transcript_reason": "no_captions"}
    rows = [
        queued,
        _catalog_row("vidA2000001", channel_id="UCchan1"),
        _catalog_row("vidA3000001", channel_id="UCchan1"),
        _catalog_row("vidB1000001", channel_id="UCchan2"),
        queued_b,
        _catalog_row("vidB3000001", channel_id="UCchan2"),
    ]
    save_catalog(catalog_path(tmp_path), rows)
    cache_row = {
        "result": "no_captions",
        "reason": "no_captions",
        "error_type": "TranscriptsDisabled",
        "meta": {"title": "Captions off", "duration": 3600},
        "cached_at": "2026-12-29T01:00:00Z",
    }
    save_cache(
        tmp_path,
        {
            "vidA1000001": {**cache_row, "video_id": "vidA1000001"},
            "vidB2000001": {**cache_row, "video_id": "vidB2000001"},
        },
    )

    apify_transport = FakeApifyTransport(handler=lambda payload: _json_response(201, [_item(vid, upload_date="2026-12-21") for vid in _ids_from_body(payload)]))
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):  # pragma: no cover - never reached
        sd_calls.append(url)
        return _json_response(200, {"content": "x", "lang": "en"})

    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeYtdlp(blocked=True))
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(runner_mod, "ApifyClient", lambda token=None, log=None: ApifyClient(token, transport=apify_transport, sleep=lambda s: None, log=log))
    monkeypatch.setattr(runner_mod, "SupadataClient", lambda api_key=None, log=None: SupadataClient(api_key, transport=sd_transport, sleep=lambda s: None, log=log))

    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="auto",
        apify_max_runs=3,
        apify_api_key="apify-key",
        supadata_max_credits=10,
        supadata_api_key="sd-key",
        log=lambda m: None,
    )
    assert exit_code == 0
    # Both queued captions-off rows need ~120 credits, more than the 10-credit run cap, so they
    # are skipped as candidates from the start: the 3-run Apify budget goes to the pending rows.
    bodies = [_ids_from_body(call["body"]) for call in apify_transport.calls]
    assert bodies == [["vidA2000001", "vidB1000001", "vidA3000001"]], bodies
    assert sd_calls == []  # never sent to Supadata: estimate 120 credits > run cap 10
    assert summary["apify"]["runs_spent"] == 3 and summary["apify"]["requests"] == 3
    assert summary["supadata"]["requests"] == 0 and summary["supadata"]["credits_spent"] == 0
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog["vidA1000001"]["transcript_status"] == "pending"
    assert catalog["vidA1000001"]["transcript_reason"] == "no_captions"
    assert catalog["vidB2000001"]["transcript_status"] == "pending"
    assert catalog["vidB2000001"]["transcript_reason"] == "no_captions"
    assert catalog["vidA2000001"]["transcript_status"] == "ok"
    assert catalog["vidB1000001"]["transcript_status"] == "ok"
    assert catalog["vidA3000001"]["transcript_status"] == "ok"
    assert catalog["vidB3000001"]["transcript_status"] == "pending"  # not reached: Apify run cap
    assert summary["channels"]["UCchan1"]["attempts"] == 2  # A2 + A3 (A1 skipped)
    assert summary["channels"]["UCchan2"]["attempts"] == 1  # B1 (B2 skipped, B3 not reached)
    assert summary["channels"]["UCchan1"]["skipped_cached"] == 0
    assert summary["channels"]["UCchan2"]["skipped_cached"] == 0


def test_run_backfill_limits_captions_off_candidates_to_affordable_credits(tmp_path, monkeypatch):
    """Queued captions-off rows enter a batch only while their summed estimates fit the credits
    left this run; extra ones are skipped for later and attempts go to fetchable videos."""
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump({"channels": [{"name": "Chan One", "id": "UCchan1", "handle": "@one", "lang": "zh-Hans"}]}),
        encoding="utf-8",
    )
    vids = ["vidC1000001", "vidC2000001", "vidC3000001", "vidC4000001"]
    save_uploads_cache(tmp_path, "UCchan1", "Chan One", [{"video_id": v} for v in vids], limit=500)

    def queued(vid):
        return {**_catalog_row(vid, channel_id="UCchan1", duration=300), "transcript_status": "pending", "transcript_reason": "no_captions"}

    save_catalog(
        catalog_path(tmp_path),
        [queued("vidC1000001"), queued("vidC2000001"), _catalog_row("vidC3000001", channel_id="UCchan1"), _catalog_row("vidC4000001", channel_id="UCchan1")],
    )
    cache_row = {"result": "no_captions", "reason": "no_captions", "error_type": "TranscriptsDisabled", "meta": {"title": "Captions off", "duration": 300}, "cached_at": "2026-12-29T01:00:00Z"}
    save_cache(tmp_path, {"vidC1000001": {**cache_row, "video_id": "vidC1000001"}, "vidC2000001": {**cache_row, "video_id": "vidC2000001"}})

    apify_transport = FakeApifyTransport(handler=lambda payload: _json_response(201, [_item(vid, upload_date="2026-12-21") for vid in _ids_from_body(payload)]))
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):
        sd_calls.append(url)
        return _json_response(200, {"content": "短 视频 转 写", "lang": "zh"}, {"x-billable-requests": "10"})

    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeYtdlp(blocked=True))
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(runner_mod, "ApifyClient", lambda token=None, log=None: ApifyClient(token, transport=apify_transport, sleep=lambda s: None, log=log))
    monkeypatch.setattr(runner_mod, "SupadataClient", lambda api_key=None, log=None: SupadataClient(api_key, transport=sd_transport, sleep=lambda s: None, log=log))

    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="auto",
        apify_max_runs=10,
        apify_api_key="apify-key",
        supadata_max_credits=10,
        supadata_api_key="sd-key",
        log=lambda m: None,
    )
    assert exit_code == 0
    # Probe picks C3 (first pending video); blocked -> batch has room for C1 (est 10 <= 10 left),
    # C2 (est 10 > 0 left) is skipped; C3 and C4 are fetched from Apify.
    bodies = [_ids_from_body(call["body"]) for call in apify_transport.calls]
    assert bodies == [["vidC3000001", "vidC4000001"]]
    assert len(sd_calls) == 1 and "v%3DvidC1000001" in sd_calls[0]
    assert summary["apify"]["runs_spent"] == 2 and summary["supadata"]["credits_spent"] == 10
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog["vidC1000001"]["transcript_status"] == "ok"
    assert catalog["vidC2000001"]["transcript_status"] == "pending" and catalog["vidC2000001"]["transcript_reason"] == "no_captions"
    assert catalog["vidC3000001"]["transcript_status"] == "ok" and catalog["vidC4000001"]["transcript_status"] == "ok"
    assert summary["channels"]["UCchan1"]["attempts"] == 3  # C1 replay + C3 + C4
    transcripts = {t["video_id"]: t for t in load_all_transcripts(tmp_path)}
    assert transcripts["vidC1000001"]["text"] == "短视频转写"


def test_supadata_206_is_terminal_not_retried(tmp_path):
    stats = {}
    catalog = {"vid2": _catalog_row("vid2", duration=300)}
    apify_transport = FakeApifyTransport(handler=lambda payload: _json_response(201, [_disabled_item("vid2")]))

    def sd_transport(method, url, headers, body, timeout):
        return 206, {"x-billable-requests": "1"}, b""

    apify_client = ApifyClient(API_KEY, transport=apify_transport, sleep=lambda s: None)
    sd_client = SupadataClient("sd-key", transport=sd_transport, sleep=lambda s: None)
    apify_budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="auto", apify=apify_client, apify_budget=apify_budget,
        supadata=sd_client, supadata_budget=sd_budget, log=lambda m: None,
    )
    assert fetcher.process_apify_batch([("vid2", CHANNEL)]) == [("vid2", "unavailable")]
    row = fetcher.catalog["vid2"]
    assert row["transcript_status"] == "unavailable"
    assert row["transcript_reason"] == "transcript_unavailable"
    assert sd_budget.run_no_captions == 1 and sd_budget.run_credits == 1
    # Terminal: not a candidate again even with Supadata enabled.
    assert _next_candidate([{"video_id": "vid2"}], 0, fetcher.catalog, None, False, True)[1] is None


# --------------------------------------------------------------------------- auto switch


def test_process_candidates_auto_switches_to_apify_when_ytdlp_blocked(tmp_path):
    stats = {}
    catalog = {"vid1": _catalog_row("vid1"), "vid2": _catalog_row("vid2")}
    transport = FakeApifyTransport(handler=_transcript_handler({"vid1", "vid2"}))
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    ytdlp = FakeYtdlp(blocked=True)
    logs = []
    fetcher = Fetcher(
        tmp_path, ytdlp, catalog, {}, stats,
        source="auto", apify=client, apify_budget=budget, log=logs.append,
    )
    candidates = [("vid1", CHANNEL), ("vid2", CHANNEL)]
    _process_candidates(fetcher, candidates, source="auto", max_attempts=10, stats=stats, log=logs.append)

    assert ytdlp.calls == [("metadata", "vid1")]  # one probe only
    assert len(transport.calls) == 1
    assert _ids_from_body(transport.calls[0]["body"]) == ["vid1", "vid2"]  # probe is retried in the batch
    assert budget.run_runs == 2 and budget.run_batch_calls == 1
    assert fetcher.catalog["vid1"]["transcript_status"] == "ok"
    assert fetcher.catalog["vid2"]["transcript_status"] == "ok"
    assert stats[CHANNEL.id]["attempts"] == 2
    assert fetcher.stopped is False
    assert fetcher.whisper_active is False
    assert any("switching to Apify batch mode" in line for line in logs)


def test_process_candidates_auto_keeps_ytdlp_when_not_blocked(tmp_path):
    stats = {}
    catalog = {"vid1": _catalog_row("vid1"), "vid2": _catalog_row("vid2")}
    transport = FakeApifyTransport(handler=_transcript_handler({"vid1", "vid2"}))
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    ytdlp = FakeYtdlp(blocked=False)
    fetcher = Fetcher(
        tmp_path, ytdlp, catalog, {}, stats,
        source="auto", apify=client, apify_budget=budget, log=lambda m: None,
    )
    _process_candidates(
        fetcher, [("vid1", CHANNEL), ("vid2", CHANNEL)], source="auto", max_attempts=10, stats=stats, log=lambda m: None
    )
    assert transport.calls == []  # no Apify spend
    assert budget.run_batch_calls == 0 and budget.run_runs == 0
    assert ("metadata", "vid1") in ytdlp.calls and ("metadata", "vid2") in ytdlp.calls
    assert fetcher.catalog["vid1"]["transcript_status"] == "unavailable"
    assert stats[CHANNEL.id]["attempts"] == 2


def test_run_backfill_auto_blocked_uses_apify_batches_and_supadata(tmp_path, monkeypatch):
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump(
            {
                "channels": [
                    {"name": "Chan One", "id": "UCchan1", "handle": "@one", "lang": "en"},
                    {"name": "Chan Two", "id": "UCchan2", "handle": "@two", "lang": "zh-Hans"},
                ]
            }
        ),
        encoding="utf-8",
    )
    ids = {"UCchan1": ["vidA1000001", "vidA2000001", "vidA3000001"], "UCchan2": ["vidB1000001", "vidB2000001"]}
    for cid, vids in ids.items():
        save_uploads_cache(tmp_path, cid, f"Chan {cid}", [{"video_id": v} for v in vids], limit=500)
    rows = [
        _catalog_row(vid, channel_id=cid, published="2026-12-01T00:00:00Z", duration=300)
        for cid, vids in ids.items()
        for vid in vids
    ]
    save_catalog(catalog_path(tmp_path), rows)

    apify_items = [
        _item("vidA1000001", title="A1", upload_date="2026-12-20"),
        _disabled_item("vidB1000001"),
        _item("vidA2000001", title="A2", upload_date="2026-12-21"),
        _not_found_item("vidB2000001"),
        _item("vidA3000001", title="A3", upload_date="2026-12-22"),
    ]
    apify_transport = FakeApifyTransport(
        handler=lambda payload: _json_response(201, [it for it in apify_items if it["video_id"] in _ids_from_body(payload)])
    )
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):
        sd_calls.append(url)
        return _json_response(
            200,
            {"content": "第一 条 视频 M AC D 指标", "lang": "zh"},
            {"x-billable-requests": "8"},
        )

    ytdlp = FakeYtdlp(blocked=True)
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: ytdlp)
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod,
        "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=apify_transport, sleep=lambda s: None, log=log),
    )
    monkeypatch.setattr(
        runner_mod,
        "SupadataClient",
        lambda api_key=None, log=None: SupadataClient(api_key, transport=sd_transport, sleep=lambda s: None, log=log),
    )

    logs = []
    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="auto",
        apify_max_runs=10,
        apify_api_key="apify-key",
        supadata_max_credits=10,
        supadata_api_key="sd-key",
        log=logs.append,
    )
    assert exit_code == 0
    assert len(apify_transport.calls) == 1
    # Round-robin across channels, not channel-by-channel; the blocked probe restarts UCchan1 from the top.
    assert _ids_from_body(apify_transport.calls[0]["body"]) == [
        "vidA1000001", "vidB1000001", "vidA2000001", "vidB2000001", "vidA3000001"
    ]
    assert len(sd_calls) == 1 and "v%3DvidB1000001" in sd_calls[0]

    transcripts = load_all_transcripts(tmp_path)
    assert sorted(t["video_id"] for t in transcripts) == ["vidA1000001", "vidA2000001", "vidA3000001", "vidB1000001"]
    by_vid = {t["video_id"]: t for t in transcripts}
    assert by_vid["vidA1000001"]["transcript_source"] == "manual"
    assert by_vid["vidB1000001"]["transcript_source"] == "auto"
    assert by_vid["vidB1000001"]["text"] == "第一条视频 MACD 指标"

    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog["vidA1000001"]["transcript_status"] == "ok"
    assert catalog["vidA1000001"]["title"] == "A1"
    assert catalog["vidA1000001"]["view_count"] == 12345
    assert catalog["vidA1000001"]["tags"] == ["stocks", "trading"]
    assert catalog["vidA1000001"]["published_at"] == "2026-12-20T00:00:00Z"
    assert catalog["vidB2000001"]["transcript_status"] == "unavailable"
    assert catalog["vidB2000001"]["transcript_reason"] == "no_transcript_found"

    assert summary["apify"]["enabled"] is True
    assert summary["apify"]["runs_spent"] == 3
    assert summary["apify"]["batch_calls"] == 1
    assert summary["apify"]["requests"] == 5
    assert summary["apify"]["estimated_cost_usd"] == pytest.approx(0.0083)
    assert summary["supadata"]["credits_spent"] == 8
    assert summary["supadata"]["transcripts"] == 1
    assert summary["channels"]["UCchan1"]["apify_transcripts"] == 3
    assert summary["channels"]["UCchan1"]["attempts"] == 3
    assert summary["channels"]["UCchan2"]["supadata_transcripts"] == 1
    assert summary["channels"]["UCchan2"]["no_captions"] == 1
    assert summary["channels"]["UCchan2"]["attempts"] == 2
    assert summary["tubealfred"]["enabled"] is False

    apify_ledger = load_usage(tmp_path)
    assert apify_ledger["totals"]["runs"] == 3 and apify_ledger["totals"]["batch_calls"] == 1
    assert apify_ledger["last_run"]["runs_spent"] == 3
    from youtube.supadata import load_usage as load_sd_usage

    sd_ledger = load_sd_usage(tmp_path)
    assert sd_ledger["totals"]["credits_spent"] == 8 and sd_ledger["totals"]["transcripts"] == 1
    assert (tmp_path / "manifest.json").exists()


def test_run_backfill_auto_probe_ignores_cached_no_captions_rows(tmp_path, monkeypatch):
    """Regression: a cached unavailable/no_captions row at the head of channel 1 must not be the
    yt-dlp probe (process_video treats it as cached); the probe must use the pending upload,
    see the block and switch to Apify batches, which replay the cached row for free via Supadata."""
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump(
            {
                "channels": [
                    {"name": "Chan One", "id": "UCchan1", "handle": "@one", "lang": "zh-Hans"},
                    {"name": "Chan Two", "id": "UCchan2", "handle": "@two", "lang": "en"},
                ]
            }
        ),
        encoding="utf-8",
    )
    ids = {"UCchan1": ["vidA1000001", "vidA2000001"], "UCchan2": ["vidB1000001"]}
    for cid, vids in ids.items():
        save_uploads_cache(tmp_path, cid, f"Chan {cid}", [{"video_id": v} for v in vids], limit=500)
    old_row = _catalog_row("vidA1000001", channel_id="UCchan1", published="2026-12-01T00:00:00Z", duration=780, status="unavailable")
    old_row["transcript_reason"] = "no_captions"
    save_catalog(
        catalog_path(tmp_path),
        [
            old_row,
            _catalog_row("vidA2000001", channel_id="UCchan1", published="2026-12-02T00:00:00Z", duration=300),
            _catalog_row("vidB1000001", channel_id="UCchan2", published="2026-12-03T00:00:00Z", duration=300),
        ],
    )
    save_cache(
        tmp_path,
        {
            "vidA1000001": {
                "video_id": "vidA1000001",
                "result": "no_captions",
                "reason": "no_captions",
                "error_type": "TranscriptsDisabled",
                "message": "Subtitles are disabled for this video",
                "meta": {"title": "Old captions-off", "duration": 780, "published_at": "2026-12-01T00:00:00Z"},
                "cached_at": "2026-12-29T01:00:00Z",
            }
        },
    )

    apify_items = [
        _item("vidA2000001", title="A2", upload_date="2026-12-21"),
        _item("vidB1000001", title="B1", upload_date="2026-12-22"),
    ]
    apify_transport = FakeApifyTransport(
        handler=lambda payload: _json_response(201, [it for it in apify_items if it["video_id"] in _ids_from_body(payload)])
    )
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):
        sd_calls.append(url)
        return _json_response(200, {"content": "旧 视频 转 写", "lang": "zh"}, {"x-billable-requests": "2"})

    ytdlp = FakeYtdlp(blocked=True)
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: ytdlp)
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod,
        "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=apify_transport, sleep=lambda s: None, log=log),
    )
    monkeypatch.setattr(
        runner_mod,
        "SupadataClient",
        lambda api_key=None, log=None: SupadataClient(api_key, transport=sd_transport, sleep=lambda s: None, log=log),
    )

    logs = []
    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="auto",
        apify_max_runs=10,
        apify_api_key="apify-key",
        supadata_max_credits=40,
        supadata_api_key="sd-key",
        log=logs.append,
    )
    assert exit_code == 0
    assert ytdlp.calls == [("metadata", "vidA2000001")]  # the pending upload, not the cached row
    assert len(apify_transport.calls) == 1
    assert _ids_from_body(apify_transport.calls[0]["body"]) == ["vidB1000001", "vidA2000001"]  # cached row not sent
    assert len(sd_calls) == 1 and "v%3DvidA1000001" in sd_calls[0]
    assert summary["apify"]["runs_spent"] == 2 and summary["apify"]["requests"] == 2
    assert summary["apify"]["estimated_cost_usd"] == pytest.approx(0.0055)
    assert summary["supadata"]["credits_spent"] == 2 and summary["supadata"]["transcripts"] == 1
    assert summary["stop_kind"] == ""
    assert any("switching to Apify batch mode" in line for line in logs)

    transcripts = {t["video_id"]: t for t in load_all_transcripts(tmp_path)}
    assert sorted(transcripts) == ["vidA1000001", "vidA2000001", "vidB1000001"]
    assert transcripts["vidA1000001"]["text"] == "旧视频转写"
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog["vidA1000001"]["transcript_status"] == "ok"
    assert catalog["vidA1000001"]["transcript_reason"] is None


# --------------------------------------------------------------------------- route field + direct by-id pass


def test_captions_off_route_is_whisper_when_monthly_credits_are_short(tmp_path):
    stats = {}
    catalog = {"vid2": _catalog_row("vid2", duration=300)}
    apify_transport = FakeApifyTransport(handler=lambda payload: _json_response(201, [_disabled_item("vid2")]))
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):  # pragma: no cover - must not be called
        sd_calls.append(url)
        return _json_response(200, {"content": "x", "lang": "en"})

    apify_client = ApifyClient(API_KEY, transport=apify_transport, sleep=lambda s: None)
    sd_client = SupadataClient("sd-key", transport=sd_transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW)
    sd_budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    sd_budget.month_counts["credits_spent"] = 98  # 2 credits left, video needs 10
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="auto", apify=apify_client, apify_budget=budget,
        supadata=sd_client, supadata_budget=sd_budget, log=lambda m: None,
    )
    assert fetcher.process_apify_batch([("vid2", CHANNEL)]) == [("vid2", "unavailable")]
    assert sd_calls == []  # Supadata stops at once (monthly_cap), no request
    assert fetcher.supadata_stopped is True and fetcher.supadata_stop_kind == "credits"
    row = fetcher.catalog["vid2"]
    assert row["transcript_status"] == "pending"
    assert row["transcript_reason"] == "no_captions"
    assert row["route"] == "whisper"

    # Fresh month: the month can cover the estimate, but the run cap cannot -> queued for Supadata.
    other = tmp_path / "fresh"
    other.mkdir()
    fetcher2 = Fetcher(
        other, FakeYtdlp(blocked=True), {"vid3": _catalog_row("vid3", duration=300)}, {}, {},
        source="auto",
        apify=ApifyClient(API_KEY, transport=FakeApifyTransport(handler=lambda payload: _json_response(201, [_disabled_item("vid3")])), sleep=lambda s: None),
        apify_budget=ApifyBudget(other, max_runs=10, monthly_cap=1800, now=NOW),
        supadata=sd_client,
        supadata_budget=SupadataBudget(other, max_credits=5, monthly_cap=100, now=NOW),
        log=lambda m: None,
    )
    assert fetcher2.process_apify_batch([("vid3", CHANNEL)]) == [("vid3", "unavailable")]
    assert fetcher2.catalog["vid3"]["route"] == "supadata"


def test_whisper_routed_captions_off_row_is_not_sent_to_supadata(tmp_path):
    stats = {}
    row = {
        **_catalog_row("vid2", duration=300),
        "transcript_status": "pending",
        "transcript_reason": "no_captions",
        "route": "whisper",
    }
    save_cache(
        tmp_path,
        {"vid2": {"video_id": "vid2", "result": "no_captions", "reason": "no_captions", "error_type": "TranscriptsDisabled", "meta": {"title": "x", "duration": 300}, "cached_at": "2026-12-29T01:00:00Z"}},
    )
    sd_calls = []

    def sd_transport(method, url, headers, body, timeout):  # pragma: no cover - must not be called
        sd_calls.append(url)
        return _json_response(200, {"content": "x", "lang": "en"})

    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), {"vid2": row}, {}, stats,
        source="auto",
        apify=ApifyClient(API_KEY, transport=FakeApifyTransport(handler=lambda p: _json_response(201, [])), sleep=lambda s: None),
        apify_budget=ApifyBudget(tmp_path, max_runs=10, monthly_cap=1800, now=NOW),
        apify_cache=load_cache(tmp_path),
        supadata=SupadataClient("sd-key", transport=sd_transport, sleep=lambda s: None),
        supadata_budget=SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW),
        log=lambda m: None,
    )
    assert fetcher.process_apify_batch([("vid2", CHANNEL)]) == [("vid2", "unavailable")]
    assert sd_calls == []  # whisper route never spends Supadata credits
    out = fetcher.catalog["vid2"]
    assert out["transcript_status"] == "pending" and out["transcript_reason"] == "no_captions"
    assert out["route"] == "whisper"


def test_next_candidate_skips_whisper_routed_captions_off_rows_for_supadata():
    row = {
        **_catalog_row("vid1"),
        "transcript_status": "pending",
        "transcript_reason": "no_captions",
        "route": "whisper",
    }
    catalog = {"vid1": row, "vid2": _catalog_row("vid2")}
    uploads = [{"video_id": "vid1"}, {"video_id": "vid2"}]
    cursor, entry, done = _next_candidate(uploads, 0, catalog, None, False, True)
    assert entry == {"video_id": "vid2"} and done is False
    # Only whisper-routed rows left and Supadata allowed: scan ends, the row stays queued.
    assert _next_candidate([{"video_id": "vid1"}], 0, catalog, None, False, True)[1] is None
    # Local whisper still takes it when enabled.
    assert _next_candidate(uploads, 0, catalog, None, True, True)[1] == {"video_id": "vid1"}


def test_run_backfill_direct_pass_fetches_unlisted_pending_rows_by_id(tmp_path, monkeypatch):
    """Catalog pending rows missing from the flat uploads listing (RSS-only ids) are fetched by
    video id through the same Apify batch call, before the listing scan."""
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump({"channels": [{"name": "Chan One", "id": "UCchan1", "handle": "@one", "lang": "zh-Hans"}]}),
        encoding="utf-8",
    )
    save_uploads_cache(tmp_path, "UCchan1", "Chan One", [{"video_id": "vidA1000001"}, {"video_id": "vidA2000001"}], limit=500)
    rows = [
        _catalog_row("vidA1000001", channel_id="UCchan1", duration=300),
        _catalog_row("vidA2000001", channel_id="UCchan1", duration=300),
        _catalog_row("vidRSS000001", channel_id="UCchan1", published="2026-12-10T00:00:00Z", duration=300),
        # Out of range / whisper-routed / already ok rows are not part of the direct pass.
        _catalog_row("vidRSSOLD001", channel_id="UCchan1", published="2024-01-01T00:00:00Z", duration=300),
        {**_catalog_row("vidRSSWH001", channel_id="UCchan1", duration=300), "transcript_status": "pending", "transcript_reason": "no_captions", "route": "whisper"},
        {**_catalog_row("vidRSSOK001", channel_id="UCchan1", duration=300), "transcript_status": "ok", "transcript_source": "auto", "language": "zh-Hans"},
    ]
    save_catalog(catalog_path(tmp_path), rows)
    apify_transport = FakeApifyTransport(
        handler=lambda payload: _json_response(201, [_item(vid, upload_date="2026-12-21") for vid in _ids_from_body(payload)])
    )
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeYtdlp(blocked=True))
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod, "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=apify_transport, sleep=lambda s: None, log=log),
    )
    logs = []
    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="auto",
        apify_max_runs=10,
        apify_api_key="apify-key",
        log=logs.append,
    )
    assert exit_code == 0
    bodies = [_ids_from_body(call["body"]) for call in apify_transport.calls]
    # Direct pass first: only the unlisted pending row, sent by video id; then the listing batch.
    assert bodies == [["vidRSS000001"], ["vidA1000001", "vidA2000001"]], bodies
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog["vidRSS000001"]["transcript_status"] == "ok"
    assert catalog["vidRSS000001"]["route"] is None
    assert catalog["vidRSS000001"]["title"] == "Test Video title"
    assert catalog["vidRSSWH001"]["transcript_status"] == "pending" and catalog["vidRSSWH001"]["route"] == "whisper"
    assert catalog["vidRSSOLD001"]["transcript_status"] == "pending"
    assert summary["channels"]["UCchan1"]["attempts"] == 3
    assert summary["apify"]["requests"] == 3 and summary["apify"]["runs_spent"] == 3
    assert any("direct: 1 catalog rows not in the uploads listing" in line for line in logs)


def _error_item(video_id, message="IP blocked", error_type="IpBlocked"):
    return {
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "success": False,
        "error": True,
        "error_type": error_type,
        "error_message": message,
        "is_permanent_error": False,
    }


def _members_only_item(video_id="joinmember1"):
    return _error_item(
        video_id,
        message=(
            "Could not retrieve a transcript for the video "
            "https://www.youtube.com/watch?v=XGprSA41GNA! The video is unplayable for the "
            "following reason: Join this channel to get access to members-only content"
        ),
        error_type="VideoUnavailable",
    )


def test_members_only_error_is_terminal_unavailable_not_failed(tmp_path):
    stats = {}
    vids = [f"join{index:02d}" for index in range(12)]
    catalog = {vid: _catalog_row(vid, status="failed") for vid in vids}
    transport = FakeApifyTransport(
        handler=lambda payload: _json_response(201, [_members_only_item(vid) for vid in _ids_from_body(payload)])
    )
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=20, monthly_cap=1800, now=NOW)
    logs = []
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="apify", apify=client, apify_budget=budget, log=logs.append,
    )
    outcomes = fetcher.process_apify_batch([(vid, CHANNEL) for vid in vids])
    assert outcomes == [(vid, "unavailable") for vid in vids]
    for vid in vids:
        row = fetcher.catalog[vid]
        assert row["transcript_status"] == "unavailable"
        assert row["transcript_reason"] == "members_only"
        assert row["route"] is None
    s = fetcher.stats_for(CHANNEL.id)
    assert s["failed"] == 0 and s["unavailable_videos"] == 12 and s["apify_errors"] == 12
    assert fetcher.consecutive_failures == 0
    assert fetcher.stopped is False and fetcher.stop_kind == ""
    assert _fetcher_exit_code(fetcher) == 0
    assert load_cache(tmp_path) == {}  # terminal in the catalog, not a replayable cache row
    assert any("[members-only]" in line for line in logs)


def test_failure_streak_on_last_batch_does_not_stop_run(tmp_path):
    stats = {}
    vids = [f"fail{index:02d}" for index in range(12)]
    catalog = {vid: _catalog_row(vid) for vid in vids}
    transport = FakeApifyTransport(
        handler=lambda payload: _json_response(201, [_error_item(vid) for vid in _ids_from_body(payload)])
    )
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=12, monthly_cap=1800, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="apify", apify=client, apify_budget=budget, log=lambda m: None,
    )
    _process_candidates(
        fetcher, [(vid, CHANNEL) for vid in vids], source="apify", max_attempts=100, stats=fetcher.stats, log=lambda m: None
    )
    assert len(transport.calls) == 1
    assert _ids_from_body(transport.calls[0]["body"]) == vids
    assert fetcher.stats_for(CHANNEL.id)["failed"] == 12
    # The streak ended the candidate list: no early stop, run stays exit 0.
    assert fetcher.stopped is False and fetcher.stop_kind == ""
    assert _fetcher_exit_code(fetcher) == 0


def test_failure_streak_with_ids_left_stops_early_with_exit_three(tmp_path):
    stats = {}
    vids = [f"fail{index:02d}" for index in range(13)]
    catalog = {vid: _catalog_row(vid) for vid in vids}
    transport = FakeApifyTransport(
        handler=lambda payload: _json_response(201, [_error_item(vid) for vid in _ids_from_body(payload)])
    )
    client = ApifyClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = ApifyBudget(tmp_path, max_runs=12, monthly_cap=1800, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats,
        source="apify", apify=client, apify_budget=budget, log=lambda m: None,
    )
    _process_candidates(
        fetcher, [(vid, CHANNEL) for vid in vids], source="apify", max_attempts=100, stats=fetcher.stats, log=lambda m: None
    )
    # The 13th id is never sent to Apify: the failure streak stops before the next batch.
    assert len(transport.calls) == 1
    assert _ids_from_body(transport.calls[0]["body"]) == vids[:12]
    assert fetcher.stopped is True and fetcher.stop_kind == "failures"
    assert "Stopped after 12 consecutive failures" in fetcher.stop_reason
    assert _fetcher_exit_code(fetcher) == 3
    assert fetcher.catalog[vids[12]]["transcript_status"] == "pending"


def test_apify_request_body_declares_native_captions_only():
    client = ApifyClient(API_KEY)
    body = client.request_body([VIDEO_ID])
    assert body["youtube_url"] == [f"https://www.youtube.com/watch?v={VIDEO_ID}"]
    assert body["transcript_type"] == "any"
    assert body["languages"] == ["zh-Hans", "zh-Hant", "zh", "en"]
    assert "whisper" not in body and "transcribe" not in body


def test_backfill_promoted_only_apify_finishes_from_listings_when_rss_fails(tmp_path, monkeypatch):
    from youtube.constants import PROMOTED_CHANNEL_IDS

    promoted_id = PROMOTED_CHANNEL_IDS[0]
    other_id = "UCother0000000000000000"
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump(
            {
                "channels": [
                    {"name": "Promoted Chan", "id": promoted_id, "handle": "@promoted", "lang": "en"},
                    {"name": "Other Chan", "id": other_id, "handle": "@other", "lang": "en"},
                ]
            }
        ),
        encoding="utf-8",
    )
    promoted_vid = "vidP1000001"
    other_vid = "vidO1000001"
    save_uploads_cache(tmp_path, promoted_id, "Promoted Chan", [{"video_id": promoted_vid}], limit=500)
    save_uploads_cache(tmp_path, other_id, "Other Chan", [{"video_id": other_vid}], limit=500)
    save_catalog(
        catalog_path(tmp_path),
        [
            _catalog_row(promoted_vid, channel_id=promoted_id, published="2026-12-20T00:00:00Z"),
            _catalog_row(other_vid, channel_id=other_id, published="2026-12-20T00:00:00Z"),
        ],
    )
    transport = FakeApifyTransport(handler=_transcript_handler({promoted_vid, other_vid}))
    logs = []

    def rss_fail(channel_id):
        raise RuntimeError(f"RSS fetch failed for {channel_id}: HTTP Error 503")

    monkeypatch.setattr(runner_mod, "fetch_channel_rss", rss_fail)
    monkeypatch.setattr(
        runner_mod,
        "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=transport, sleep=lambda s: None, log=log),
    )

    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="apify",
        apify_max_runs=10,
        apify_api_key="apify-key",
        apify_promoted_only=True,
        log=logs.append,
    )
    assert exit_code == 0
    assert [_ids_from_body(call["body"]) for call in transport.calls] == [[promoted_vid]]
    assert summary["apify"]["runs_spent"] == 1
    assert summary["rss_route_health"]["status"] == "unhealthy"
    assert summary["rss_route_health"]["failed"] == 2
    assert any("[route-health] rss: unhealthy 2/2 channels failed" in line for line in logs)
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog[promoted_vid]["transcript_status"] == "ok"
    assert catalog[other_vid]["transcript_status"] == "pending"


def test_backfill_promoted_only_auto_fallback_scopes_apify_batches(tmp_path, monkeypatch):
    from youtube.constants import PROMOTED_CHANNEL_IDS

    promoted_id = PROMOTED_CHANNEL_IDS[0]
    other_id = "UCother0000000000000001"
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump(
            {
                "channels": [
                    {"name": "Promoted Chan", "id": promoted_id, "handle": "@promoted", "lang": "en"},
                    {"name": "Other Chan", "id": other_id, "handle": "@other", "lang": "en"},
                ]
            }
        ),
        encoding="utf-8",
    )
    promoted_vid = "vidPA100001"
    other_vid = "vidOA100001"
    save_uploads_cache(tmp_path, promoted_id, "Promoted Chan", [{"video_id": promoted_vid}], limit=500)
    save_uploads_cache(tmp_path, other_id, "Other Chan", [{"video_id": other_vid}], limit=500)
    save_catalog(
        catalog_path(tmp_path),
        [
            _catalog_row(promoted_vid, channel_id=promoted_id, published="2026-12-20T00:00:00Z"),
            _catalog_row(other_vid, channel_id=other_id, published="2026-12-20T00:00:00Z"),
        ],
    )
    transport = FakeApifyTransport(handler=_transcript_handler({promoted_vid, other_vid}))
    logs = []
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeYtdlp(blocked=True))
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod,
        "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=transport, sleep=lambda s: None, log=log),
    )
    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="auto",
        apify_max_runs=10,
        apify_api_key="apify-key",
        apify_promoted_only=True,
        log=logs.append,
    )
    assert exit_code == 0
    assert [_ids_from_body(call["body"]) for call in transport.calls] == [[promoted_vid]]
    assert any("promoted-only: 1/2 channels selected" in line for line in logs)
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog[promoted_vid]["transcript_status"] == "ok"
    assert catalog[other_vid]["transcript_status"] == "pending"


def test_backfill_apify_stop_counts_unlisted_direct_rows_in_remaining(tmp_path, monkeypatch):
    from youtube.constants import PROMOTED_CHANNEL_IDS

    channel_id = PROMOTED_CHANNEL_IDS[0]
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump({"channels": [{"name": "Promoted Chan", "id": channel_id, "handle": "@promoted", "lang": "en"}]}),
        encoding="utf-8",
    )
    listed = ["vidL1000001", "vidL2000001"]
    unlisted = "vidU1000001"
    save_uploads_cache(tmp_path, channel_id, "Promoted Chan", [{"video_id": vid} for vid in listed], limit=500)
    rows = [
        {**_catalog_row(vid, channel_id=channel_id, published="2026-12-20T00:00:00Z"), "route": "whisper"}
        for vid in listed
    ] + [{**_catalog_row(unlisted, channel_id=channel_id, published="2026-12-20T00:00:00Z"), "route": "captions"}]
    save_catalog(catalog_path(tmp_path), rows)
    notice = "Free monthly allowance reached for this Actor. The allowance resets on 2027-02-01 (UTC)."
    transport = FakeApifyTransport(
        handler=lambda payload: _json_response(
            201,
            [{"free_tier_notice": True, "notice": "free_tier_limit_reached", "message": notice}],
        )
    )
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeYtdlp(blocked=True))
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod,
        "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=transport, sleep=lambda s: None, log=log),
    )
    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="apify",
        apify_max_runs=10,
        apify_api_key="apify-key",
        apify_promoted_only=True,
        log=lambda m: None,
    )
    assert exit_code == 0
    assert [_ids_from_body(call["body"]) for call in transport.calls] == [[unlisted]]
    assert summary["stop_kind"] == "apify_credits"
    progress = summary["apify_progress"]
    assert progress["remaining_backlog"] == 3
    assert progress["remaining_by_channel"] == {"Promoted Chan": 3}
    assert notice in progress["remaining_reason"]
    assert "remaining rows stay queued" in progress["remaining_reason"]
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert {item["video_id"] for item in queue["items"]} == set(listed)
    assert queue["deferred"]["remaining_backlog"] == 3
    assert notice in queue["deferred"]["reason"]
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog[unlisted]["transcript_status"] == "pending"


def test_promoted_channel_ids_match_channels_registry():
    from youtube.constants import PROMOTED_CHANNEL_IDS

    registry = yaml.safe_load(open("data/youtube/channels.yaml", encoding="utf-8"))["channels"]
    ids = {c["id"] for c in registry}
    assert len(PROMOTED_CHANNEL_IDS) == 9
    assert set(PROMOTED_CHANNEL_IDS) <= ids


def test_backfill_workflow_exposes_apify_promoted_only_safe_default():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    data = yaml.safe_load((root / ".github/workflows/youtube-backfill.yml").read_text(encoding="utf-8"))
    triggers = data.get("on", data.get(True))
    inputs = triggers["workflow_dispatch"]["inputs"]
    assert "apify_promoted_only" in inputs
    assert inputs["apify_promoted_only"]["default"] is False
    assert inputs["apify_promoted_only"]["required"] is False
    assert inputs["apify_promoted_only"]["type"] == "boolean"
    steps = next(iter(data["jobs"].values()))["steps"]
    script = next(step for step in steps if step.get("id") == "run")["run"]
    assert "--apify-promoted-only" in script
    assert "inputs.apify_promoted_only && '--apify-promoted-only'" in script


def test_backfill_apify_cap_records_progress_and_leaves_remaining_queued(tmp_path, monkeypatch):
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump({"channels": [{"name": "Chan One", "id": "UCchan1", "handle": "@one", "lang": "en"}]}),
        encoding="utf-8",
    )
    vids = ["vidQ1000001", "vidQ2000001", "vidQ3000001"]
    save_uploads_cache(tmp_path, "UCchan1", "Chan One", [{"video_id": vid} for vid in vids], limit=500)
    rows = [
        {**_catalog_row(vid, channel_id="UCchan1", published="2026-12-20T00:00:00Z"), "route": "whisper"}
        for vid in vids
    ]
    save_catalog(catalog_path(tmp_path), rows)
    transport = FakeApifyTransport(handler=_transcript_handler(set(vids)))
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeYtdlp(blocked=True))
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod,
        "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=transport, sleep=lambda s: None, log=log),
    )
    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="apify",
        apify_max_runs=1,
        apify_api_key="apify-key",
        log=lambda m: None,
    )
    assert exit_code == 0
    assert summary["stop_kind"] == "apify_credits"
    assert "Apify run budget reached" in summary["stop_reason"]
    progress = summary["apify_progress"]
    assert progress["attempts"] == 1
    assert progress["runs_spent"] == 1 and progress["runs_cap"] == 1
    assert progress["remaining_backlog"] == 2
    assert progress["remaining_by_channel"] == {"Chan One": 2}
    assert "remaining rows stay queued" in progress["remaining_reason"]
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog[vids[0]]["transcript_status"] == "ok"
    assert catalog[vids[1]]["transcript_status"] == "pending"
    assert catalog[vids[2]]["transcript_status"] == "pending"
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    queued_ids = {item["video_id"] for item in queue["items"]}
    assert queued_ids == {vids[1], vids[2]}
    assert queue["deferred"]["stop_kind"] == "apify_credits"
    assert "remaining rows stay queued" in queue["deferred"]["reason"]
    assert queue["deferred"]["remaining_backlog"] == 2


def test_backfill_apify_wall_time_stop_records_progress_and_leaves_remaining_queued(tmp_path, monkeypatch):
    channels_file = tmp_path / "channels.yaml"
    channels_file.write_text(
        yaml.safe_dump({"channels": [{"name": "Chan One", "id": "UCchan1", "handle": "@one", "lang": "en"}]}),
        encoding="utf-8",
    )
    vids = ["vidW1000001", "vidW2000001"]
    save_uploads_cache(tmp_path, "UCchan1", "Chan One", [{"video_id": vid} for vid in vids], limit=500)
    rows = [
        {**_catalog_row(vid, channel_id="UCchan1", published="2026-12-20T00:00:00Z"), "route": "whisper"}
        for vid in vids
    ]
    save_catalog(catalog_path(tmp_path), rows)
    transport = FakeApifyTransport(handler=_transcript_handler(set(vids)))
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeYtdlp(blocked=True))
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod,
        "ApifyClient",
        lambda token=None, log=None: ApifyClient(token, transport=transport, sleep=lambda s: None, log=log),
    )
    summary, exit_code = run_backfill(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=10,
        source="apify",
        apify_max_runs=10,
        apify_wall_seconds=1e-9,
        apify_api_key="apify-key",
        log=lambda m: None,
    )
    assert exit_code == 0
    assert transport.calls == []
    assert summary["stop_kind"] == "apify_wall_time"
    assert "Apify job wall time reached" in summary["stop_reason"]
    progress = summary["apify_progress"]
    assert progress["attempts"] == 0 and progress["runs_spent"] == 0
    assert progress["remaining_backlog"] == 2
    assert "remaining rows stay queued" in progress["remaining_reason"]
    catalog = load_catalog(catalog_path(tmp_path))
    assert all(catalog[vid]["transcript_status"] == "pending" for vid in vids)
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert {item["video_id"] for item in queue["items"]} == set(vids)
    assert queue["deferred"]["stop_kind"] == "apify_wall_time"
    assert "remaining rows stay queued" in queue["deferred"]["reason"]
    assert queue["deferred"]["remaining_backlog"] == 2
