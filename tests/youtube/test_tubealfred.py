"""TubeAlfred fallback tests. No network: the HTTP transport is mocked."""

import json
from datetime import datetime, timezone

import pytest

from youtube.catalog import merge_catalog
from youtube.channels import Channel
from youtube.cli import build_parser
from youtube.runner import Fetcher, _base_summary, _new_channel_stats, _setup_tubealfred, format_summary
from youtube.storage import TRANSCRIPT_FIELDS, load_all_transcripts
from youtube.transcript import build_transcript_row
from youtube.tubealfred import (
    TubeAlfredBudget,
    TubeAlfredClient,
    TubeAlfredError,
    load_usage,
    month_key,
    parse_transcript_payload,
    usage_path,
)
from youtube.util import parse_utc
from youtube.ytdlp import YtdlpError

API_KEY = "test-key-not-real"
VIDEO_ID = "XGprSA41GNA"
CUTOFF = parse_utc("2025-12-29T00:00:00Z")


# --------------------------------------------------------------------------- helpers


def _json_response(status, payload, headers=None):
    return status, headers or {}, json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _success_payload(video_id=VIDEO_ID, *, auto=False, language_code="zh-Hans"):
    return {
        "status": "success",
        "data": {
            "video_id": video_id,
            "type": "video",
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "language": "Chinese (Simplified)",
            "language_code": language_code,
            "is_auto_generated": auto,
            "transcript": [
                {"text": "大家好", "start_ms": "500", "end_ms": "2500", "start_time_text": "0:00"},
                {"text": "今天聊聊美股", "start_ms": 2500, "end_ms": "5200", "start_time_text": "0:02"},
            ],
            "transcript_only_text": "大家好\n今天聊聊美股",
            "available_tracks": [
                {"language_code": language_code, "language_name": "Chinese (Simplified)", "kind": "auto" if auto else "manual", "is_translatable": True}
            ],
        },
    }


def _no_captions_payload(video_id="nocap123456"):
    return {
        "status": "success",
        "data": {
            "video_id": video_id,
            "availability": {"status": "unavailable", "reason": "no_captions"},
            "transcript": [],
            "transcript_only_text": "",
        },
    }


def _video_id_from_url(url):
    return url.split("/video/", 1)[1].split("/", 1)[0].split("?", 1)[0]


class FakeTransport:
    """Scripted HTTP transport: returns (status, headers, body) tuples or raises."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __call__(self, url, headers, timeout):
        self.calls.append({"url": url, "headers": headers, "timeout": timeout})
        item = self.responses.pop(0) if self.responses else (500, {}, b'{"message":"no scripted response"}')
        if isinstance(item, Exception):
            raise item
        return item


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


def _channel():
    return Channel(id="UCtest000000000000000001", name="Test Channel", handle="@test", lang="zh-Hans", kind="trading")


def _dated_catalog(video_ids, published="2026-12-20T00:00:00Z"):
    rows = [
        {
            "video_id": vid,
            "channel_id": _channel().id,
            "channel_name": "Test Channel",
            "title": f"Title {vid}",
            "published_at": published,
            "transcript_status": "pending",
        }
        for vid in video_ids
    ]
    catalog, _ = merge_catalog({}, rows)
    return catalog


def _fixed_now():
    return datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)


# --------------------------------------------------------------------------- client + mapping


def test_fetch_transcript_success_maps_to_internal_record():
    transport = FakeTransport([_json_response(200, _success_payload())])
    sleeps = []
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=sleeps.append)

    result = client.fetch_transcript(VIDEO_ID, language="zh-Hans")

    assert len(transport.calls) == 1
    call = transport.calls[0]
    assert call["url"] == f"https://api.tubealfred.com/v1/youtube/video/{VIDEO_ID}/transcript/fast?language=zh-Hans"
    assert call["headers"]["Authorization"] == f"Bearer {API_KEY}"
    assert call["headers"]["Accept"] == "application/json"
    assert sleeps == []

    assert result["result"] == "transcript"
    assert result["text"] == "大家好 今天聊聊美股"
    assert result["segments"] == [
        {"start": 0.5, "end": 2.5, "text": "大家好"},
        {"start": 2.5, "end": 5.2, "text": "今天聊聊美股"},
    ]
    assert result["language"] == "zh-Hans"
    assert result["source"] == "manual"
    assert result["is_auto_generated"] is False
    assert result["video_id"] == VIDEO_ID

    # The record shape is the same one the yt-dlp source writes.
    row = build_transcript_row(
        video_id=VIDEO_ID,
        channel_id="c1",
        channel_name="Test Channel",
        title="Title",
        published_at="2026-12-20T00:00:00Z",
        duration=60,
        url=None,
        description="",
        language=result["language"],
        transcript_source=result["source"],
        fetched_at="2026-12-29T00:00:00Z",
        text=result["text"],
        segments=result["segments"],
    )
    assert set(row) == set(TRANSCRIPT_FIELDS)


def test_auto_generated_flag_maps_to_auto_source():
    result = parse_transcript_payload(_success_payload(auto=True), video_id=VIDEO_ID)
    assert result["source"] == "auto"
    assert result["is_auto_generated"] is True


def test_transcript_without_segments_builds_one_segment_from_text():
    payload = {
        "status": "success",
        "data": {"video_id": VIDEO_ID, "language_code": "en", "transcript": [], "transcript_only_text": "hello world"},
    }
    result = parse_transcript_payload(payload)
    assert result["result"] == "transcript"
    assert result["text"] == "hello world"
    assert result["segments"] == [{"start": 0.0, "end": 0.0, "text": "hello world"}]
    assert result["language"] == "en"


def test_no_captions_payload_is_terminal_result_with_zero_credits():
    transport = FakeTransport([_json_response(200, _no_captions_payload())])
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=lambda s: None)
    result = client.fetch_transcript("nocap123456")
    assert result["result"] == "no_captions"
    assert result["reason"] == "no_captions"
    assert result["video_id"] == "nocap123456"
    assert "text" not in result and "segments" not in result


def test_empty_transcript_payload_is_no_captions():
    payload = {"status": "success", "data": {"video_id": "v1", "transcript": [], "transcript_only_text": "   "}}
    assert parse_transcript_payload(payload)["result"] == "no_captions"


def test_unavailable_availability_wins_even_if_segments_are_present():
    payload = {
        "status": "success",
        "data": {
            "video_id": "v1",
            "availability": {"status": "unavailable", "reason": "no_captions"},
            "transcript": [{"text": "junk", "start_ms": 0, "end_ms": 1000}],
            "transcript_only_text": "junk",
        },
    }
    assert parse_transcript_payload(payload)["result"] == "no_captions"


# --------------------------------------------------------------------------- HTTP error handling


@pytest.mark.parametrize(
    ("status", "kind", "body"),
    [
        (401, "auth", {"message": "Invalid or missing API key."}),
        (403, "forbidden", {"message": "This API key does not have the required ability."}),
        (402, "credits", {"message": "Insufficient credits to call this endpoint.", "context": {"required_credits": 1, "available_credits": 0}}),
        (404, "not_found", {"message": "Video not found or unavailable."}),
        (422, "client", {"message": "The video_id field is invalid."}),
    ],
)
def test_non_retryable_http_errors_are_not_retried(status, kind, body):
    transport = FakeTransport([_json_response(status, body)])
    sleeps = []
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=sleeps.append)
    with pytest.raises(TubeAlfredError) as excinfo:
        client.fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == kind
    assert excinfo.value.status == status
    assert excinfo.value.message == body["message"]
    assert len(transport.calls) == 1
    assert sleeps == []


def test_429_honours_retry_after_and_then_succeeds():
    transport = FakeTransport(
        [
            _json_response(429, {"message": "Rate limit exceeded."}, headers={"Retry-After": "2"}),
            _json_response(200, _success_payload()),
        ]
    )
    sleeps = []
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=sleeps.append)
    assert client.fetch_transcript(VIDEO_ID)["result"] == "transcript"
    assert len(transport.calls) == 2
    assert sleeps == [2.0]


def test_429_exhausts_retries_with_backoff():
    transport = FakeTransport([_json_response(429, {"message": "Rate limit exceeded."}) for _ in range(5)])
    sleeps = []
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=sleeps.append, max_retries=2)
    with pytest.raises(TubeAlfredError) as excinfo:
        client.fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == "rate_limited"
    assert excinfo.value.status == 429
    assert len(transport.calls) == 3
    assert sleeps == [10.0, 20.0]


def test_5xx_is_retried_and_succeeds():
    transport = FakeTransport(
        [
            _json_response(503, {"message": "YouTube upstream retries were exhausted."}),
            _json_response(502, {"message": "YouTube upstream request failed."}),
            _json_response(200, _success_payload()),
        ]
    )
    sleeps = []
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=sleeps.append)
    assert client.fetch_transcript(VIDEO_ID)["result"] == "transcript"
    assert len(transport.calls) == 3
    assert sleeps == [10.0, 20.0]


def test_5xx_gives_up_after_retries():
    transport = FakeTransport([_json_response(500, {"message": "YouTube response parsing failed."}) for _ in range(5)])
    sleeps = []
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=sleeps.append, max_retries=1)
    with pytest.raises(TubeAlfredError) as excinfo:
        client.fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == "server"
    assert excinfo.value.status == 500
    assert len(transport.calls) == 2
    assert sleeps == [10.0]


def test_network_errors_are_retried_then_raised():
    transport = FakeTransport([OSError("connection reset"), _json_response(200, _success_payload())])
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=lambda s: None)
    assert client.fetch_transcript(VIDEO_ID)["result"] == "transcript"
    assert len(transport.calls) == 2

    failing = FakeTransport([OSError("connection reset"), OSError("connection reset")])
    client2 = TubeAlfredClient(API_KEY, transport=failing, sleep=lambda s: None, max_retries=1)
    with pytest.raises(TubeAlfredError) as excinfo:
        client2.fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == "network"
    assert len(failing.calls) == 2


def test_invalid_json_and_bad_envelope_are_protocol_errors():
    bad_json = FakeTransport([(200, {}, b"not json")])
    with pytest.raises(TubeAlfredError) as excinfo:
        TubeAlfredClient(API_KEY, transport=bad_json, sleep=lambda s: None).fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == "protocol"
    assert len(bad_json.calls) == 1

    bad_envelope = FakeTransport([_json_response(200, {"status": "error", "message": "nope"})])
    with pytest.raises(TubeAlfredError) as excinfo:
        TubeAlfredClient(API_KEY, transport=bad_envelope, sleep=lambda s: None).fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == "protocol"

    bad_data = FakeTransport([_json_response(200, {"status": "success", "data": []})])
    with pytest.raises(TubeAlfredError) as excinfo:
        TubeAlfredClient(API_KEY, transport=bad_data, sleep=lambda s: None).fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == "protocol"


def test_missing_api_key_is_auth_error_and_no_request_is_made():
    transport = FakeTransport([])
    client = TubeAlfredClient("", transport=transport, sleep=lambda s: None)
    with pytest.raises(TubeAlfredError) as excinfo:
        client.fetch_transcript(VIDEO_ID)
    assert excinfo.value.kind == "auth"
    assert transport.calls == []


# --------------------------------------------------------------------------- credit ledger


def test_month_key_uses_utc_calendar_month():
    assert month_key(datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)) == "2026-12"
    assert month_key(datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc)) == "2027-01"


def test_budget_run_cap_and_ledger(tmp_path):
    budget = TubeAlfredBudget(tmp_path, max_credits=2, monthly_cap=50, now=_fixed_now())
    assert budget.check() is None
    assert budget.run_remaining == 2
    assert budget.month_spent == 0 and budget.month_remaining == 50

    budget.note_request()
    budget.record_transcript()  # 1 credit
    budget.note_request()
    budget.record_no_captions()  # 0 credits
    assert budget.run_credits == 1 and budget.month_spent == 1 and budget.month_remaining == 49

    budget.note_request()
    budget.record_transcript()  # 2 credits -> run cap reached
    budget.note_request()
    budget.record_error()  # 0 credits
    assert budget.run_credits == 2
    assert budget.check() == "run_cap"
    assert budget.can_spend() is False
    assert budget.run_remaining == 0

    info = budget.finish()
    assert info["enabled"] is True
    assert info["credits_spent"] == 2 and info["credits_spent_this_month"] == 2
    assert info["monthly_remaining"] == 48
    assert info["transcripts"] == 2 and info["no_captions"] == 1 and info["errors"] == 1 and info["requests"] == 4

    ledger = load_usage(tmp_path)
    assert ledger["months"]["2026-12"]["credits_spent"] == 2
    assert ledger["months"]["2026-12"]["transcripts"] == 2
    assert ledger["months"]["2026-12"]["no_captions"] == 1
    assert ledger["months"]["2026-12"]["runs"] == 1
    assert ledger["totals"]["credits_spent"] == 2
    assert ledger["last_run"]["credits_spent"] == 2
    assert ledger["updated_at"]


def test_budget_monthly_cap_from_ledger_stops_mid_run(tmp_path):
    # An earlier run this month already spent 3 credits.
    first = TubeAlfredBudget(tmp_path, max_credits=10, monthly_cap=5, now=_fixed_now())
    for _ in range(3):
        first.note_request()
        first.record_transcript()
    first.finish()

    # New run, same month: only 2 credits left even though the run cap is 10.
    second = TubeAlfredBudget(tmp_path, max_credits=10, monthly_cap=5, now=_fixed_now())
    assert second.month_spent == 3 and second.month_remaining == 2 and second.run_remaining == 2
    second.note_request()
    second.record_transcript()
    second.note_request()
    second.record_transcript()
    assert second.run_credits == 2
    assert second.check() == "monthly_cap"
    second.finish()

    ledger = load_usage(tmp_path)
    assert ledger["months"]["2026-12"]["credits_spent"] == 5
    assert ledger["months"]["2026-12"]["runs"] == 2
    assert ledger["totals"]["credits_spent"] == 5

    # A new UTC month starts from zero.
    third = TubeAlfredBudget(tmp_path, max_credits=10, monthly_cap=5, now=datetime(2027, 1, 1, 0, 5, tzinfo=timezone.utc))
    assert third.month_spent == 0 and third.month_remaining == 5 and third.can_spend() is True


def test_budget_saves_ledger_after_each_credit(tmp_path):
    budget = TubeAlfredBudget(tmp_path, max_credits=3, monthly_cap=50, now=_fixed_now())
    assert not usage_path(tmp_path).exists()
    budget.note_request()
    budget.record_transcript()
    ledger = load_usage(tmp_path)
    assert ledger["months"]["2026-12"]["credits_spent"] == 1
    budget.note_request()
    budget.record_transcript()
    ledger = load_usage(tmp_path)
    assert ledger["months"]["2026-12"]["credits_spent"] == 2


def test_setup_tubealfred_disabled_cases(tmp_path):
    logs = []
    log = logs.append

    client, budget, info = _setup_tubealfred(tmp_path, source="ytdlp", max_credits=5, monthly_cap=50, api_key="k", log=log)
    assert client is None and budget is None
    assert info["enabled"] is False and "ytdlp" in info["disabled_reason"]

    client, budget, info = _setup_tubealfred(tmp_path, source="tubealfred", max_credits=0, monthly_cap=50, api_key="k", log=log)
    assert client is None and budget is None
    assert info["enabled"] is False and "max-credits" in info["disabled_reason"]
    assert any("max-credits" in message for message in logs)

    logs.clear()
    client, budget, info = _setup_tubealfred(tmp_path, source="tubealfred", max_credits=5, monthly_cap=50, api_key="   ", log=log)
    assert client is None and budget is None
    assert info["enabled"] is False and "TUBEALFRED_API_KEY" in info["disabled_reason"]
    assert any("WARNING" in message and "TUBEALFRED_API_KEY" in message for message in logs)
    assert not usage_path(tmp_path).exists()


def test_setup_tubealfred_enabled_and_monthly_cap_reached(tmp_path, monkeypatch):
    monkeypatch.delenv("TUBEALFRED_API_KEY", raising=False)
    client, budget, info = _setup_tubealfred(tmp_path, source="auto", max_credits=5, monthly_cap=50, api_key="secret-key", log=lambda m: None)
    assert isinstance(client, TubeAlfredClient) and isinstance(budget, TubeAlfredBudget)
    assert info["enabled"] is True and client.api_key == "secret-key"
    assert budget.max_credits == 5 and budget.monthly_cap == 50

    # Fill this month's bucket to the cap: the next run cannot spend anything.
    ledger = load_usage(tmp_path)
    ledger["months"][month_key()] = {
        "credits_spent": 50, "transcripts": 50, "no_captions": 0, "errors": 0, "requests": 50, "runs": 1, "last_run_at": None
    }
    usage_path(tmp_path).write_text(json.dumps(ledger), encoding="utf-8")
    logs = []
    client2, budget2, info2 = _setup_tubealfred(tmp_path, source="tubealfred", max_credits=5, monthly_cap=50, api_key="secret-key", log=logs.append)
    assert info2["enabled"] is True and budget2 is not None
    assert budget2.check() == "monthly_cap"
    assert budget2.month_remaining == 0
    assert any("monthly cap reached" in message for message in logs)


# --------------------------------------------------------------------------- Fetcher wiring


def test_fetcher_tubealfred_only_stops_mid_run_when_run_cap_is_reached(tmp_path):
    channel = _channel()
    video_ids = ["vid1", "vid2", "vid3", "vid4", "vid5"]
    catalog = _dated_catalog(video_ids)
    stats = {channel.id: _new_channel_stats()}
    calls = []

    def transport(url, headers, timeout):
        calls.append(url)
        return _json_response(200, _success_payload(_video_id_from_url(url)))

    budget = TubeAlfredBudget(tmp_path, max_credits=2, monthly_cap=50, now=_fixed_now())
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=lambda s: None)
    ytdlp = FakeYtdlp(blocked=True)
    fetcher = Fetcher(
        tmp_path, ytdlp, catalog, {}, stats, source="tubealfred", tubealfred=client, tubealfred_budget=budget, log=lambda m: None
    )

    outcomes = []
    for vid in video_ids:
        if fetcher.stopped:
            break
        outcomes.append(fetcher.process_video(vid, channel, cutoff=CUTOFF))

    assert outcomes == ["transcript", "transcript", "credits"]
    assert fetcher.stopped is True and fetcher.stop_kind == "credits"
    assert "run_cap" in fetcher.stop_reason
    assert len(calls) == 2  # the cap stops the run before vid3 is requested
    assert ytdlp.calls == []  # --source tubealfred makes no yt-dlp metadata/subtitle calls
    assert budget.run_credits == 2 and budget.month_spent == 2 and budget.run_remaining == 0

    rows = load_all_transcripts(tmp_path)
    assert sorted(r["video_id"] for r in rows) == ["vid1", "vid2"]
    assert [r["transcript_source"] for r in rows] == ["manual", "manual"]
    assert all(r["language"] == "zh-Hans" for r in rows)
    assert all(r["text"] == "大家好 今天聊聊美股" for r in rows)
    assert fetcher.catalog["vid1"]["transcript_status"] == "ok"
    assert fetcher.catalog["vid2"]["transcript_status"] == "ok"
    assert fetcher.catalog["vid3"]["transcript_status"] == "pending"
    assert stats[channel.id]["transcripts_new"] == 2
    assert stats[channel.id]["manual"] == 2
    assert stats[channel.id]["tubealfred_transcripts"] == 2

    info = budget.finish()
    assert info["credits_spent"] == 2 and info["credits_spent_this_month"] == 2
    assert info["monthly_remaining"] == 48 and info["transcripts"] == 2 and info["requests"] == 2
    ledger = load_usage(tmp_path)
    assert ledger["months"]["2026-12"]["credits_spent"] == 2
    assert ledger["last_run"]["credits_spent"] == 2


def test_fetcher_tubealfred_only_respects_monthly_cap_from_ledger(tmp_path):
    channel = _channel()
    catalog = _dated_catalog(["vid1", "vid2", "vid3"])
    stats = {channel.id: _new_channel_stats()}
    calls = []

    def transport(url, headers, timeout):
        calls.append(url)
        return _json_response(200, _success_payload(_video_id_from_url(url)))

    # Ledger says 49 of 50 credits are already spent this month.
    ledger = load_usage(tmp_path)
    ledger["months"][month_key(_fixed_now())] = {
        "credits_spent": 49, "transcripts": 49, "no_captions": 0, "errors": 0, "requests": 49, "runs": 2, "last_run_at": None
    }
    ledger["monthly_cap"] = 50
    usage_path(tmp_path).write_text(json.dumps(ledger), encoding="utf-8")

    budget = TubeAlfredBudget(tmp_path, max_credits=10, monthly_cap=50, now=_fixed_now())
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=lambda s: None)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, stats, source="tubealfred", tubealfred=client, tubealfred_budget=budget, log=lambda m: None
    )
    outcomes = []
    for vid in ["vid1", "vid2", "vid3"]:
        if fetcher.stopped:
            break
        outcomes.append(fetcher.process_video(vid, channel, cutoff=CUTOFF))

    assert outcomes == ["transcript", "credits"]
    assert len(calls) == 1
    assert fetcher.stopped is True and fetcher.stop_kind == "credits"
    assert "monthly_cap" in fetcher.stop_reason
    assert budget.run_credits == 1 and budget.month_spent == 50 and budget.month_remaining == 0
    budget.finish()
    assert load_usage(tmp_path)["months"]["2026-12"]["credits_spent"] == 50


def test_fetcher_tubealfred_no_captions_is_terminal_and_not_requested_again(tmp_path):
    channel = _channel()
    catalog = _dated_catalog(["nocap123456"])
    stats = {channel.id: _new_channel_stats()}
    calls = []

    def transport(url, headers, timeout):
        calls.append(url)
        return _json_response(200, _no_captions_payload("nocap123456"))

    budget = TubeAlfredBudget(tmp_path, max_credits=5, monthly_cap=50, now=_fixed_now())
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=lambda s: None)
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, stats, source="tubealfred", tubealfred=client, tubealfred_budget=budget, log=lambda m: None
    )

    assert fetcher.process_video("nocap123456", channel, cutoff=CUTOFF) == "unavailable"
    row = fetcher.catalog["nocap123456"]
    assert row["transcript_status"] == "unavailable"
    assert row["transcript_reason"] == "no_captions"
    assert budget.run_credits == 0 and budget.month_spent == 0
    assert budget.run_no_captions == 1
    assert stats[channel.id]["no_captions"] == 1 and stats[channel.id]["tubealfred_no_captions"] == 1
    assert load_all_transcripts(tmp_path) == []
    assert len(calls) == 1

    # Same run: the terminal state means no new request and no credit.
    assert fetcher.process_video("nocap123456", channel, cutoff=CUTOFF) == "cached"
    assert len(calls) == 1 and budget.run_credits == 0
    # A fresh Fetcher built from the stored catalog also skips it.
    fetcher2 = Fetcher(
        tmp_path,
        FakeYtdlp(),
        fetcher.catalog,
        {},
        {channel.id: _new_channel_stats()},
        source="tubealfred",
        tubealfred=client,
        tubealfred_budget=budget,
        log=lambda m: None,
    )
    assert fetcher2.process_video("nocap123456", channel, cutoff=CUTOFF) == "cached"
    assert len(calls) == 1
    budget.finish()
    ledger = load_usage(tmp_path)
    assert ledger["months"]["2026-12"]["credits_spent"] == 0
    assert ledger["months"]["2026-12"]["no_captions"] == 1


def test_fetcher_auto_falls_back_to_tubealfred_when_ytdlp_is_blocked(tmp_path):
    channel = _channel()
    catalog = _dated_catalog([VIDEO_ID])
    stats = {channel.id: _new_channel_stats()}
    calls = []

    def transport(url, headers, timeout):
        calls.append(url)
        return _json_response(200, _success_payload(VIDEO_ID, auto=True))

    budget = TubeAlfredBudget(tmp_path, max_credits=5, monthly_cap=50, now=_fixed_now())
    client = TubeAlfredClient(API_KEY, transport=transport, sleep=lambda s: None)
    ytdlp = FakeYtdlp(blocked=True)
    fetcher = Fetcher(
        tmp_path, ytdlp, catalog, {}, stats, source="auto", tubealfred=client, tubealfred_budget=budget, log=lambda m: None
    )

    assert fetcher.process_video(VIDEO_ID, channel, cutoff=CUTOFF) == "transcript"
    assert ytdlp.calls == [("metadata", VIDEO_ID)]  # yt-dlp tried first
    assert len(calls) == 1 and "language=zh-Hans" in calls[0]
    row = fetcher.catalog[VIDEO_ID]
    assert row["transcript_status"] == "ok"
    assert row["transcript_source"] == "auto"  # is_auto_generated = true
    assert row["language"] == "zh-Hans"
    assert row["transcript_reason"] is None
    assert budget.run_credits == 1
    assert stats[channel.id]["auto"] == 1 and stats[channel.id]["tubealfred_transcripts"] == 1
    assert stats[channel.id]["blocked_errors"] == 0
    assert fetcher.stopped is False
    rows = load_all_transcripts(tmp_path)
    assert len(rows) == 1 and rows[0]["video_id"] == VIDEO_ID and rows[0]["transcript_source"] == "auto"


def test_fetcher_ytdlp_source_never_uses_tubealfred(tmp_path):
    channel = _channel()
    catalog = _dated_catalog(["vid1"])
    stats = {channel.id: _new_channel_stats()}
    calls = []
    budget = TubeAlfredBudget(tmp_path, max_credits=5, monthly_cap=50, now=_fixed_now())
    client = TubeAlfredClient(
        API_KEY, transport=lambda url, headers, timeout: calls.append(url) or _json_response(200, _success_payload("vid1")), sleep=lambda s: None
    )
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(blocked=True), catalog, {}, stats, source="ytdlp", tubealfred=client, tubealfred_budget=budget, log=lambda m: None
    )
    assert fetcher.process_video("vid1", channel, cutoff=CUTOFF) == "blocked"
    assert calls == [] and budget.run_credits == 0
    assert stats[channel.id]["blocked_errors"] == 1
    assert fetcher.catalog["vid1"]["transcript_status"] == "pending"
    assert load_all_transcripts(tmp_path) == []


def test_fetcher_tubealfred_only_pauses_channel_scan_when_upload_date_is_unknown(tmp_path):
    channel = _channel()
    catalog = _dated_catalog(["vid1"])
    # A second upload from the flat listing has no catalog row and therefore no date.
    stats = {channel.id: _new_channel_stats()}
    calls = []
    budget = TubeAlfredBudget(tmp_path, max_credits=5, monthly_cap=50, now=_fixed_now())
    client = TubeAlfredClient(
        API_KEY, transport=lambda url, headers, timeout: calls.append(url) or _json_response(200, _success_payload("undated1")), sleep=lambda s: None
    )
    fetcher = Fetcher(
        tmp_path, FakeYtdlp(), catalog, {}, stats, source="tubealfred", tubealfred=client, tubealfred_budget=budget, log=lambda m: None
    )
    assert fetcher.process_video("undated1", channel, cutoff=CUTOFF) == "needs_metadata"
    assert calls == [] and budget.run_credits == 0
    assert fetcher.stopped is False
    # Without a cutoff (explicit fetch / monitor) an undated catalog row is fetched normally.
    assert fetcher.process_video("undated1", channel, cutoff=None) == "transcript"
    assert len(calls) == 1 and budget.run_credits == 1


# --------------------------------------------------------------------------- CLI + summary + catalog


def test_format_summary_prints_exact_tubealfred_credit_numbers():
    stats = {_channel().id: _new_channel_stats()}
    summary = _base_summary("backfill", "2026-12-29T00:00:00Z", {"source": "tubealfred", "tubealfred_max_credits": 2}, stats, [])
    summary["tubealfred"] = {
        "enabled": True,
        "max_credits": 2,
        "monthly_cap": 50,
        "credits_spent": 2,
        "credits_spent_this_month": 7,
        "monthly_remaining": 43,
        "transcripts": 2,
        "no_captions": 1,
        "errors": 0,
        "requests": 3,
        "stop_reason": "run_cap",
    }
    text = format_summary(summary, {_channel().id: "Test Channel"})
    assert (
        "TubeAlfred credits: this run 2/2 | this month 7/50 (remaining 43) | "
        "transcripts 2 | no captions 1 | errors 0 | requests 3 | state: stopped: run_cap"
    ) in text

    summary["tubealfred"] = {"enabled": False, "disabled_reason": "--tubealfred-max-credits is 0 (source is off)"}
    text_off = format_summary(summary, {})
    assert "TubeAlfred: off (--tubealfred-max-credits is 0 (source is off))" in text_off


def test_cli_parses_source_and_tubealfred_flags():
    parser = build_parser()
    args = parser.parse_args(["backfill", "--source", "tubealfred", "--tubealfred-max-credits", "7", "--tubealfred-monthly-cap", "40"])
    assert args.source == "tubealfred"
    assert args.tubealfred_max_credits == 7
    assert args.tubealfred_monthly_cap == 40

    defaults = parser.parse_args(["backfill"])
    assert defaults.source == "auto"
    assert defaults.tubealfred_max_credits == 0
    assert defaults.tubealfred_monthly_cap == 50

    fetch = parser.parse_args(["fetch", "--video-id", VIDEO_ID, "--source", "tubealfred", "--tubealfred-max-credits", "1"])
    assert fetch.source == "tubealfred"
    assert fetch.tubealfred_max_credits == 1
    assert fetch.tubealfred_monthly_cap == 50

    with pytest.raises(SystemExit):
        parser.parse_args(["backfill", "--source", "bogus"])


def test_catalog_transcript_reason_roundtrip_and_upgrade():
    existing, _ = merge_catalog({}, [{"video_id": "v1", "channel_id": "c1", "title": "T"}])
    merged, _ = merge_catalog(
        existing, [{"video_id": "v1", "channel_id": "c1", "transcript_status": "unavailable", "transcript_reason": "no_captions"}]
    )
    assert merged["v1"]["transcript_status"] == "unavailable"
    assert merged["v1"]["transcript_reason"] == "no_captions"

    # A plain metadata refresh keeps the terminal reason.
    refreshed, _ = merge_catalog(merged, [{"video_id": "v1", "title": "New title"}])
    assert refreshed["v1"]["title"] == "New title"
    assert refreshed["v1"]["transcript_reason"] == "no_captions"

    # A real transcript replaces the state and clears the reason.
    upgraded, _ = merge_catalog(
        refreshed,
        [
            {
                "video_id": "v1",
                "transcript_status": "ok",
                "transcript_source": "manual",
                "language": "zh-Hans",
                "fetched_at": "2026-12-29T00:00:00Z",
            }
        ],
    )
    assert upgraded["v1"]["transcript_status"] == "ok"
    assert upgraded["v1"]["transcript_reason"] is None
