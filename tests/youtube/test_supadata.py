"""Supadata fallback tests. No network: the HTTP layer is mocked."""

import json
from datetime import datetime, timezone

import pytest

from youtube.channels import Channel
from youtube.cli import build_parser
from youtube.runner import (
    Fetcher,
    _base_summary,
    _fetcher_exit_code,
    _new_channel_stats,
    _setup_supadata,
    format_summary,
)
from youtube.storage import load_all_transcripts
from youtube.supadata import (
    SupadataBudget,
    SupadataClient,
    SupadataError,
    clean_supadata_text,
    estimate_credits,
    load_usage,
    month_key,
    parse_transcript_payload,
)
from youtube.ytdlp import YtdlpError

API_KEY = "test-supadata-key"
VIDEO_ID = "946sFU0XHCc"
NOW = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
CUTOFF = datetime(2025, 12, 29, tzinfo=timezone.utc)
CHANNEL = Channel(id="UCtest", name="Test Channel", handle="@test", lang="zh-Hans")


def _json_response(status, payload, headers=None):
    return status, headers or {}, json.dumps(payload, ensure_ascii=False).encode("utf-8")


class FakeTransport:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, method, url, headers, body, timeout):
        self.calls.append({"method": method, "url": url, "headers": headers, "body": body, "timeout": timeout})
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


class FakeYtdlp:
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
        raise AssertionError("unexpected non-blocked metadata call")

    def download_subtitle(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("unexpected yt-dlp subtitle call")

    def download_audio(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("unexpected yt-dlp audio call")


def _catalog_row(video_id=VIDEO_ID, *, status="pending", published="2026-12-01T00:00:00Z", duration=780, channel_id="UCtest"):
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


# --------------------------------------------------------------------------- text cleanup


def test_clean_supadata_text_strips_cjk_spaces_and_joins_acronyms():
    assert clean_supadata_text("大家好 今天 聊聊 美股 M AC D 指标", lang="zh") == "大家好今天聊聊美股 MACD 指标"
    assert clean_supadata_text("人工 智能 A I 概念", lang="zh-Hans") == "人工智能 AI 概念"
    assert clean_supadata_text("今天 用 Python 写 代码", lang="zh") == "今天用 Python 写代码"
    assert clean_supadata_text("第一行\n\n  第二行  ", lang="zh") == "第一行\n第二行"
    assert clean_supadata_text("", lang="zh") == ""
    assert clean_supadata_text(None) == ""


def test_clean_supadata_text_keeps_english_phrases_and_spaces():
    assert clean_supadata_text("I AM A trader and M AC D is a tool", lang="en") == "I AM A trader and M AC D is a tool"
    assert clean_supadata_text("The market is open", lang="en") == "The market is open"
    # Split acronym right next to CJK characters is joined even when lang is not CJK.
    assert clean_supadata_text("中文 M AC D ok", lang="en") == "中文 MACD ok"


def test_estimate_credits():
    assert estimate_credits(60) == 2
    assert estimate_credits(61) == 3
    assert estimate_credits(780) == 26
    assert estimate_credits(30) == 1
    assert estimate_credits(None) == 30
    assert estimate_credits(0) == 30


def test_parse_transcript_payload_direct():
    res = parse_transcript_payload({"content": "大家好 今天 聊 M AC D", "lang": "zh"})
    assert res["result"] == "transcript"
    assert res["text"] == "大家好今天聊 MACD"
    assert res["language"] == "zh-Hans"
    assert res["segments"] == [{"start": 0.0, "end": 0.0, "text": "大家好今天聊 MACD"}]
    assert res["source"] == "auto" and res["is_auto_generated"] is True

    empty = parse_transcript_payload({"content": "", "lang": "en"})
    assert empty["result"] == "no_captions" and empty["reason"] == "empty_content"


# --------------------------------------------------------------------------- client paths


def test_client_200_direct_path():
    transport = FakeTransport(
        [
            _json_response(
                200,
                {"content": "大家好 今天 聊 M AC D", "lang": "zh", "availableLangs": ["zh"]},
                {"x-billable-requests": "6"},
            )
        ]
    )
    client = SupadataClient(API_KEY, transport=transport, sleep=lambda s: None)
    result = client.fetch_transcript(VIDEO_ID, lang="zh-Hans", duration_seconds=780)

    assert result["result"] == "transcript"
    assert result["text"] == "大家好今天聊 MACD"
    assert result["credits"] == 6 and result["credits_source"] == "header"
    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == (
        "https://api.supadata.ai/v1/transcript?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3D"
        f"{VIDEO_ID}&text=true&mode=generate"
    )
    assert call["headers"]["x-api-key"] == API_KEY


def test_client_202_polls_until_completed():
    clock = FakeClock()
    transport = FakeTransport(
        [
            _json_response(202, {"jobId": "job-abc"}, {"x-billable-requests": "4"}),
            _json_response(200, {"status": "queued"}),
            _json_response(200, {"status": "active"}),
            _json_response(200, {"status": "completed", "content": "标题 是 M AC D 指标", "lang": "zh"}),
        ]
    )
    client = SupadataClient(
        API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock, poll_interval=2.0, poll_timeout=120.0
    )
    result = client.fetch_transcript(VIDEO_ID, lang="zh-Hans", duration_seconds=780)

    assert result["result"] == "transcript"
    assert result["text"] == "标题是 MACD 指标"
    assert result["credits"] == 4 and result["credits_source"] == "header"
    assert result["job_id"] == "job-abc" and result["polls"] == 3
    assert [c["method"] for c in transport.calls] == ["GET", "GET", "GET", "GET"]
    assert transport.calls[0]["url"].endswith(f"v%3D{VIDEO_ID}&text=true&mode=generate")
    assert transport.calls[1]["url"] == "https://api.supadata.ai/v1/transcript/job-abc"
    assert transport.calls[1]["headers"]["x-api-key"] == API_KEY
    assert clock.sleeps == [2.0, 2.0, 2.0]


def test_client_202_times_out_with_clear_message():
    clock = FakeClock()
    transport = FakeTransport(
        [(202, {}, b'{"jobId":"job-x"}')] + [(200, {}, b'{"status":"queued"}')] * 50
    )
    client = SupadataClient(
        API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock, poll_interval=2.0, poll_timeout=10.0
    )
    with pytest.raises(SupadataError) as excinfo:
        client.fetch_transcript(VIDEO_ID, duration_seconds=300)
    err = excinfo.value
    assert err.kind == "timeout"
    assert "job-x" in err.message
    assert "not completed after 5 polls" in err.message
    assert "10s timeout" in err.message
    assert "last status: queued" in err.message
    assert len(transport.calls) == 6  # 1 transcript call + 5 polls
    assert clock.now == 10.0


def test_client_202_failed_job_raises():
    clock = FakeClock()
    transport = FakeTransport(
        [
            _json_response(202, {"jobId": "job-f"}),
            _json_response(200, {"status": "failed", "error": {"message": "no audio track"}}),
        ]
    )
    client = SupadataClient(API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock)
    with pytest.raises(SupadataError) as excinfo:
        client.fetch_transcript(VIDEO_ID, duration_seconds=300)
    assert excinfo.value.kind == "job_failed"
    assert "no audio track" in excinfo.value.message


def test_client_206_is_unavailable_one_credit():
    transport = FakeTransport([(206, {"x-billable-requests": "1"}, b"")])
    client = SupadataClient(API_KEY, transport=transport, sleep=lambda s: None)
    result = client.fetch_transcript("vid20600001", duration_seconds=600)
    assert result["result"] == "no_captions"
    assert result["reason"] == "transcript_unavailable"
    assert result["credits"] == 1 and result["credits_source"] == "header"


def test_client_429_limit_is_not_retried_and_401_is_auth():
    sleeps = []
    transport = FakeTransport([(429, {}, b'{"error":"limit-exceeded","message":"Monthly limit reached"}')])
    client = SupadataClient(API_KEY, transport=transport, sleep=sleeps.append)
    with pytest.raises(SupadataError) as excinfo:
        client.fetch_transcript(VIDEO_ID, duration_seconds=300)
    assert excinfo.value.kind == "limit" and excinfo.value.status == 429
    assert sleeps == [] and len(transport.calls) == 1

    transport2 = FakeTransport([(401, {}, b'{"message":"Invalid API key"}')])
    client2 = SupadataClient(API_KEY, transport=transport2, sleep=sleeps.append)
    with pytest.raises(SupadataError) as excinfo2:
        client2.fetch_transcript(VIDEO_ID, duration_seconds=300)
    assert excinfo2.value.kind == "auth"
    assert sleeps == [] and len(transport2.calls) == 1


def test_client_retries_5xx_then_succeeds():
    sleeps = []
    transport = FakeTransport(
        [
            (503, {}, b'{"message":"unavailable"}'),
            _json_response(200, {"content": "hello  world", "lang": "en"}, {"x-billable-requests": "2"}),
        ]
    )
    client = SupadataClient(API_KEY, transport=transport, sleep=sleeps.append)
    result = client.fetch_transcript(VIDEO_ID, lang="en", duration_seconds=120)
    assert result["result"] == "transcript" and result["text"] == "hello world"
    assert result["credits"] == 2
    assert sleeps[0] == 10.0 and all(s <= 1.25 for s in sleeps[1:]) and len(transport.calls) == 2


def test_client_429_rate_limit_is_retried_then_succeeds():
    clock = FakeClock()
    transport = FakeTransport(
        [
            (
                429,
                {},
                b'{"error":"limit-exceeded","message":"Limit Exceeded","details":"Request rate limit on current plan was exceeded."}',
            ),
            _json_response(200, {"content": "hello", "lang": "en"}, {"x-billable-requests": "2"}),
        ]
    )
    client = SupadataClient(API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock)
    result = client.fetch_transcript(VIDEO_ID, lang="en", duration_seconds=120)
    assert result["result"] == "transcript" and result["text"] == "hello"
    assert len(transport.calls) == 2 and clock.sleeps == [5.0]


def test_client_429_quota_exhaustion_is_not_retried():
    clock = FakeClock()
    body = (
        b'{"error":"limit-exceeded","message":"Limit Exceeded","details":"Plan usage limit was exceeded.",'
        b'"upgradeUrl":"https://dash.supadata.ai/organizations/x/settings/organization/billing"}'
    )
    transport = FakeTransport([(429, {}, body)])
    client = SupadataClient(API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock)
    with pytest.raises(SupadataError) as excinfo:
        client.fetch_transcript(VIDEO_ID, duration_seconds=300)
    assert excinfo.value.kind == "limit" and excinfo.value.status == 429
    assert len(transport.calls) == 1 and clock.sleeps == []


def test_client_spaces_requests_by_min_interval():
    clock = FakeClock()
    transport = FakeTransport(
        [
            _json_response(200, {"content": "one", "lang": "en"}),
            _json_response(200, {"content": "two", "lang": "en"}),
        ]
    )
    client = SupadataClient(API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock)
    assert client.fetch_transcript("vid00000001", lang="en", duration_seconds=60)["text"] == "one"
    assert client.fetch_transcript("vid00000002", lang="en", duration_seconds=60)["text"] == "two"
    assert len(transport.calls) == 2 and clock.sleeps == [pytest.approx(1.25)]


def test_client_429_rate_limit_during_poll_keeps_polling():
    clock = FakeClock()
    transport = FakeTransport(
        [
            _json_response(202, {"jobId": "job-1"}, {"x-billable-requests": "2"}),
            (429, {}, b'{"error":"limit-exceeded","message":"Limit Exceeded","details":"Global request rate limit was exceeded."}'),
            _json_response(200, {"status": "completed", "content": "done", "lang": "en"}),
        ]
    )
    client = SupadataClient(API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock)
    result = client.fetch_transcript(VIDEO_ID, duration_seconds=60)
    assert result["result"] == "transcript" and result["text"] == "done"
    assert len(transport.calls) == 3 and clock.sleeps == [2.0, 2.0]


# --------------------------------------------------------------------------- budget + ledger


def test_budget_reservation_and_caps(tmp_path):
    data_dir = tmp_path
    budget = SupadataBudget(data_dir, max_credits=6, monthly_cap=100, now=NOW)
    assert budget.check_for(7) == "run_cap"
    assert budget.check_for(6) is None
    budget.note_request(6)
    assert budget.run_requests == 1 and budget.reserved == 6
    budget.record_transcript(4)
    assert budget.run_credits == 4 and budget.month_spent == 4 and budget.reserved == 0
    assert budget.check_for(3) == "run_cap"
    budget.note_request(2)
    budget.record_no_captions(1)
    assert budget.run_credits == 5 and budget.run_no_captions == 1
    budget.note_request(1)
    budget.record_error()
    assert budget.run_errors == 1 and budget.reserved == 0 and budget.run_credits == 5
    info = budget.finish()
    assert info["credits_spent"] == 5 and info["credits_spent_this_month"] == 5
    assert info["monthly_remaining"] == 95 and info["transcripts"] == 1
    assert info["no_captions"] == 1 and info["errors"] == 1 and info["requests"] == 3
    ledger = load_usage(data_dir)
    bucket = ledger["months"][month_key(NOW)]
    assert bucket["credits_spent"] == 5 and bucket["transcripts"] == 1
    assert ledger["totals"]["credits_spent"] == 5

    # Monthly cap persists across runs in the same month.
    budget2 = SupadataBudget(data_dir, max_credits=50, monthly_cap=6, now=NOW)
    assert budget2.month_spent == 5 and budget2.month_remaining == 1
    assert budget2.check_for(2) == "monthly_cap"
    assert budget2.check_for(1) is None
    budget2.record_transcript(1)
    assert budget2.check_for(0) == "monthly_cap"
    budget2.finish()
    assert load_usage(data_dir)["totals"]["credits_spent"] == 6


# --------------------------------------------------------------------------- setup


def test_setup_supadata_disabled_missing_key_and_enabled(tmp_path, monkeypatch):
    logs = []
    monkeypatch.delenv("SUPADATA_API_KEY", raising=False)
    client, budget, info = _setup_supadata(tmp_path, source="auto", max_credits=0, monthly_cap=100, api_key=None, log=logs.append)
    assert client is None and budget is None and info["enabled"] is False
    assert "max-credits is 0" in info["disabled_reason"]
    assert logs == []

    client, budget, info = _setup_supadata(tmp_path, source="supadata", max_credits=0, monthly_cap=100, api_key=None, log=logs.append)
    assert client is None and "WARNING" in logs[0]

    logs.clear()
    client, budget, info = _setup_supadata(tmp_path, source="auto", max_credits=50, monthly_cap=100, api_key="", log=logs.append)
    assert client is None and budget is None and info["enabled"] is False
    assert info["disabled_reason"] == "SUPADATA_API_KEY is not set; Supadata skipped"
    assert logs == ["[supadata] WARNING: SUPADATA_API_KEY is not set; Supadata skipped"]

    client, budget, info = _setup_supadata(tmp_path, source="ytdlp", max_credits=50, monthly_cap=100, api_key="k", log=logs.append)
    assert client is None and info["enabled"] is False and "does not use Supadata" in info["disabled_reason"]

    client, budget, info = _setup_supadata(tmp_path, source="auto", max_credits=50, monthly_cap=100, api_key="k", log=logs.append)
    assert client is not None and budget is not None and info["enabled"] is True
    assert info["max_credits"] == 50 and info["monthly_cap"] == 100


# --------------------------------------------------------------------------- Fetcher supadata-only mode


def test_supadata_only_source_fetches_and_stores(tmp_path):
    catalog = {VIDEO_ID: _catalog_row(duration=780)}
    stats = {}
    transport = FakeTransport(
        [_json_response(200, {"content": "大家 好 今天 聊 M AC D", "lang": "zh"}, {"x-billable-requests": "6"})]
    )
    client = SupadataClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    ytdlp = FakeYtdlp()
    fetcher = Fetcher(
        tmp_path, ytdlp, catalog, {}, stats,
        source="supadata", supadata=client, supadata_budget=budget, log=lambda m: None,
    )
    assert fetcher.process_video(VIDEO_ID, CHANNEL, cutoff=CUTOFF) == "transcript"
    assert ytdlp.calls == []  # no yt-dlp call at all
    assert budget.run_credits == 6 and budget.run_transcripts == 1 and budget.run_requests == 1
    row = fetcher.catalog[VIDEO_ID]
    assert row["transcript_status"] == "ok" and row["transcript_source"] == "auto"
    assert row["language"] == "zh-Hans"
    transcripts = load_all_transcripts(tmp_path)
    assert len(transcripts) == 1
    assert transcripts[0]["text"] == "大家好今天聊 MACD"
    assert transcripts[0]["segments"] == [{"start": 0.0, "end": 780.0, "text": "大家好今天聊 MACD"}]
    assert stats[CHANNEL.id]["supadata_transcripts"] == 1 and stats[CHANNEL.id]["auto"] == 1
    assert stats[CHANNEL.id]["transcripts_new"] == 1


def test_supadata_only_dated_checks_and_window_rules(tmp_path):
    undated = "undated0001"
    old = "oldvideo001"
    catalog = {
        undated: _catalog_row(undated, published=None),
        old: _catalog_row(old, published="2024-01-01T00:00:00Z"),
    }
    calls = []
    transport = FakeTransport([])
    client = SupadataClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, {},
        source="supadata", supadata=client, supadata_budget=budget, log=lambda m: None,
    )
    assert fetcher.process_video(undated, CHANNEL, cutoff=CUTOFF) == "needs_metadata"
    assert fetcher.process_video(old, CHANNEL, cutoff=CUTOFF) == "old"
    assert transport.calls == [] and calls == []
    assert budget.run_credits == 0 and fetcher.stopped is False
    # Without a cutoff (explicit fetch) an undated catalog row is fetched normally.
    transport.responses = [_json_response(200, {"content": "hello", "lang": "en"}, {"x-billable-requests": "2"})]
    assert fetcher.process_video(undated, CHANNEL, cutoff=None) == "transcript"
    assert budget.run_credits == 2


def test_supadata_only_budget_stop_and_exit_code_is_zero(tmp_path):
    catalog = {VIDEO_ID: _catalog_row(duration=780)}  # estimate 26 credits
    transport = FakeTransport([])
    client = SupadataClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = SupadataBudget(tmp_path, max_credits=5, monthly_cap=100, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, {},
        source="supadata", supadata=client, supadata_budget=budget, log=lambda m: None,
    )
    assert fetcher.process_video(VIDEO_ID, CHANNEL, cutoff=None) == "credits"
    assert transport.calls == [] and budget.run_credits == 0
    assert fetcher.stopped is True and fetcher.stop_kind == "supadata_credits"
    assert "Supadata credit budget reached" in fetcher.stop_reason
    assert _fetcher_exit_code(fetcher) == 0


def test_supadata_only_429_stops_source_with_exit_zero(tmp_path):
    vid = "vid42900001"
    catalog = {vid: _catalog_row(vid, duration=300)}
    transport = FakeTransport([(429, {}, b'{"error":"limit-exceeded","message":"Monthly limit reached"}')])
    client = SupadataClient(API_KEY, transport=transport, sleep=lambda s: None)
    budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, {},
        source="supadata", supadata=client, supadata_budget=budget, log=lambda m: None,
    )
    assert fetcher.process_video(vid, CHANNEL, cutoff=None) == "credits"
    assert budget.run_errors == 1 and budget.run_credits == 0
    assert fetcher.supadata_stopped is True and fetcher.supadata_stop_kind == "limit"
    assert fetcher.stopped is True and fetcher.stop_kind == "supadata_limit"
    assert _fetcher_exit_code(fetcher) == 0
    assert fetcher.catalog[vid]["transcript_status"] == "pending"


def test_supadata_only_timeout_is_recorded_as_failure(tmp_path):
    vid = "vidto000001"
    catalog = {vid: _catalog_row(vid, duration=300)}
    clock = FakeClock()
    transport = FakeTransport([(202, {}, b'{"jobId":"job-t"}')] + [(200, {}, b'{"status":"queued"}')] * 10)
    client = SupadataClient(
        API_KEY, transport=transport, sleep=clock.sleep, clock=clock.clock, poll_interval=2.0, poll_timeout=6.0
    )
    budget = SupadataBudget(tmp_path, max_credits=50, monthly_cap=100, now=NOW)
    logs = []
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, {},
        source="supadata", supadata=client, supadata_budget=budget, log=logs.append,
    )
    assert fetcher.process_video(vid, CHANNEL, cutoff=None) == "failed"
    assert budget.run_errors == 1 and budget.run_credits == 0
    assert any("[supadata:timeout]" in line and "6s timeout" in line for line in logs)
    assert fetcher.catalog[vid]["transcript_status"] == "failed"
    assert fetcher.stopped is False


# --------------------------------------------------------------------------- summary + CLI


def test_format_summary_apify_and_supadata_lines():
    summary = _base_summary("backfill", "2026-12-29T12:00:00Z", {}, {"UCx": _new_channel_stats()}, [])
    summary["apify"] = {
        "enabled": True,
        "runs_spent": 2,
        "max_runs": 10,
        "runs_spent_this_month": 5,
        "monthly_cap": 1800,
        "monthly_remaining": 1795,
        "batch_calls": 1,
        "transcripts": 2,
        "no_captions": 1,
        "errors": 0,
        "requests": 3,
        "estimated_cost_usd": 0.0055,
        "stop_reason": "",
    }
    summary["supadata"] = {
        "enabled": True,
        "credits_spent": 6,
        "max_credits": 50,
        "credits_spent_this_month": 6,
        "monthly_cap": 100,
        "monthly_remaining": 94,
        "transcripts": 1,
        "no_captions": 0,
        "errors": 0,
        "requests": 1,
        "stop_reason": "",
    }
    text = format_summary(summary, {"UCx": "Channel X"})
    assert "Apify runs: this run 2/10 | this month 5/1800 (remaining 1795) | batch calls 1 | transcripts 2 | no captions 1 | errors 0 | requests 3 | est. cost $0.0055 | state: ok" in text
    assert "Supadata credits: this run 6/50 | this month 6/100 (remaining 94) | transcripts 1 | no captions 0 | errors 0 | requests 1 | state: ok" in text
    assert "apify 0 | supadata 0" in text

    summary["apify"] = {"enabled": False, "disabled_reason": "APIFY_TOKEN is not set; Apify skipped"}
    summary["supadata"] = {"enabled": False, "disabled_reason": "--supadata-max-credits is 0 (source is off)"}
    text2 = format_summary(summary)
    assert "Apify: off (APIFY_TOKEN is not set; Apify skipped)" in text2
    assert "Supadata: off (--supadata-max-credits is 0 (source is off))" in text2


def test_cli_parser_apify_and_supadata_flags():
    parser = build_parser()
    args = parser.parse_args(["backfill"])
    assert args.source == "auto"
    assert args.apify_max_runs == 0 and args.apify_monthly_cap == 1800
    assert args.supadata_max_credits == 0 and args.supadata_monthly_cap == 100
    assert args.tubealfred_max_credits == 0

    args = parser.parse_args(
        [
            "backfill",
            "--source", "apify",
            "--apify-max-runs", "30",
            "--apify-monthly-cap", "1000",
            "--supadata-max-credits", "20",
            "--supadata-monthly-cap", "80",
        ]
    )
    assert args.source == "apify"
    assert args.apify_max_runs == 30 and args.apify_monthly_cap == 1000
    assert args.supadata_max_credits == 20 and args.supadata_monthly_cap == 80

    args = parser.parse_args(["fetch", "--video-id", "x", "--source", "supadata", "--supadata-max-credits", "5"])
    assert args.source == "supadata" and args.supadata_max_credits == 5

    with pytest.raises(SystemExit):
        parser.parse_args(["backfill", "--source", "bogus"])
