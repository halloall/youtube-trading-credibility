"""Fake-HTTP tests for the keyless free caption APIs and queue drain."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from youtube.caption_api_drain import (
    MAX_VIDEOS_PER_RUN,
    drain_whisper_queue,
    mark_unservable_queue_rows,
    rank_queue_rows_for_captions,
    select_queue_rows,
    unservable_queue_reason,
)
from youtube.caption_api_schedule import (
    RUN_VIDEO_CAP,
    SCHEDULE_RUNS_PER_DAY,
    effective_run_limit,
    evaluate_guard,
    failure_signature,
    format_status_line,
    record_run,
    repeated_failure_signature,
    schedule_state_path,
    skip_result,
)
from youtube.catalog import TRANSCRIPT_ROUTES, catalog_path, load_catalog, normalize_catalog_row
from youtube.constants import YOUTUBE_WATCH_URL
from youtube.free_caption_apis import (
    CAPTION_API_LIMITS,
    CAPTION_API_ORDER,
    FREEAPI_URL,
    POWERFETCH_MCP_URL,
    POWERFETCH_TOOL,
    SOCIALTAP_BASE_URL,
    TRANSCRIBEYOUTUBE_URL,
    CaptionAPIState,
    FreeCaptionRouter,
    route_order_by_remaining,
    state_path,
)
from youtube.storage import TRANSCRIPT_FIELDS
from youtube.util import read_jsonl

T0 = datetime(2026, 12, 31, 22, 30, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self, moment: datetime):
        self.moment = moment

    def __call__(self) -> datetime:
        return self.moment

    def advance(self, seconds: float) -> None:
        self.moment = self.moment + timedelta(seconds=seconds)


class FakeHTTP:
    def __init__(self, handler):
        self.handler = handler
        self.calls: list[dict] = []

    def __call__(self, method, url, headers, body, timeout):
        call = {
            "method": method,
            "url": url,
            "headers": dict(headers or {}),
            "body": body,
            "json": None,
        }
        if body:
            try:
                call["json"] = json.loads(body.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                call["json"] = None
        self.calls.append(call)
        return self.handler(call)


def _json_response(status: int, payload, headers: dict | None = None):
    return status, dict(headers or {}), json.dumps(payload).encode("utf-8")


def _sse_response(payload, headers: dict | None = None):
    body = f"event: message\ndata: {json.dumps(payload)}\n\n".encode("utf-8")
    return 200, dict(headers or {}), body


def _powerfetch_text(text: str):
    return _sse_response(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"content": [{"type": "text", "text": text}], "isError": False},
        }
    )


def _make_data_dir(tmp_path: Path, rows: list[dict], *, state: dict | None = None) -> Path:
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "channels.yaml").write_text(
        "channels:\n"
        "  - id: UC_TEST\n"
        "    name: Test Channel\n"
        "    handle: '@test'\n"
        "    lang: en\n",
        encoding="utf-8",
    )
    normalized = []
    for index, row in enumerate(rows):
        base = {
            "video_id": f"sS30bCyMwv{index}",
            "channel_id": "UC_TEST",
            "channel_name": "Test Channel",
            "title": f"Test video {index}",
            "published_at": "2026-12-01T00:00:00Z",
            "duration": 120,
            "url": None,
            "description": "desc",
            "language": None,
            "transcript_source": None,
            "transcript_status": "pending",
            "transcript_reason": "captions_blocked",
            "transcript_error": None,
            "route": "whisper",
            "fetched_at": None,
            "updated_at": "2026-12-01T00:00:00Z",
        }
        base.update(row)
        normalized.append(normalize_catalog_row(base))
    catalog = {row["video_id"]: row for row in normalized}
    from youtube.catalog import save_catalog

    save_catalog(catalog_path(data_dir), catalog)
    if state is not None:
        state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    return data_dir


def _seed_state(day_counts: dict[str, int], *, now: datetime = T0) -> dict:
    sources = {}
    for source in CAPTION_API_ORDER:
        limits = CAPTION_API_LIMITS[source]
        sources[source] = {
            "date": now.strftime("%Y-%m-%d"),
            "counters": {
                "minute": 0,
                "hour": 0,
                "day": int(day_counts.get(source, 0)),
            },
            "windows": {
                "minute_start": now.replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "hour_start": now.replace(minute=0, second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
            "limits": dict(limits),
            "blocked_until": None,
            "last_error": None,
            "last_error_at": None,
            "last_attempt_at": None,
            "last_success_at": None,
            "last_status": None,
        }
    return {
        "schema": 1,
        "date": now.strftime("%Y-%m-%d"),
        "updated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "order": list(CAPTION_API_ORDER),
        "sources": sources,
    }


def _read_transcripts(data_dir: Path) -> list[dict]:
    rows: list[dict] = []
    for path in sorted((data_dir / "transcripts").rglob("*.jsonl")):
        rows.extend(read_jsonl(path))
    return rows


def test_normal_transcript_stored_like_existing_routes(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidNormal01"}])
    clock = Clock(T0)
    sleeps: list[float] = []

    def handler(call):
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        assert call["method"] == "POST"
        assert call["url"] == TRANSCRIBEYOUTUBE_URL
        assert call["json"] == {"url": YOUTUBE_WATCH_URL.format(video_id="vidNormal01"), "lang": "en"}
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": True,
                "transcript": [
                    {"text": "Hello", "start": 0, "dur": 2},
                    {"text": "world", "start": 2, "dur": 3},
                ],
            },
        )

    http = FakeHTTP(handler)
    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=http,
        sleep=sleeps.append,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["videos_transcribed"] == 1
    assert result["transcripts_by_source"] == {"transcribeyoutube": 1, "socialtap": 0, "powerfetch": 0, "freeapi": 0}
    assert result["queue_before"] == 1
    assert result["queue_after"] == 0
    assert result["remaining_effective_minutes_before"] == 2.0
    assert result["remaining_effective_minutes_after"] == 0.0
    assert sleeps == []

    transcripts = _read_transcripts(data_dir)
    assert len(transcripts) == 1
    transcript = transcripts[0]
    assert set(transcript.keys()) == set(TRANSCRIPT_FIELDS)
    assert transcript["video_id"] == "vidNormal01"
    assert transcript["text"] == "Hello world"
    assert transcript["segments"] == [
        {"start": 0.0, "end": 2.0, "text": "Hello"},
        {"start": 2.0, "end": 5.0, "text": "world"},
    ]
    assert transcript["language"] == "en"
    assert transcript["transcript_source"] == "auto"
    assert transcript["transcript_reason"] is None
    assert transcript["partial"] is False

    catalog = load_catalog(catalog_path(data_dir))
    row = catalog["vidNormal01"]
    assert row["transcript_status"] == "ok"
    assert row["transcript_source"] == "auto"
    assert row["language"] == "en"
    assert row["transcript_reason"] is None
    assert row["transcript_error"] is None
    assert row["route"] == "transcribeyoutube"
    assert row["route"] in TRANSCRIPT_ROUTES

    state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert state["date"] == "2026-12-31"
    assert state["sources"]["transcribeyoutube"]["counters"]["day"] == 1
    assert state["sources"]["transcribeyoutube"]["last_success_at"] == "2026-12-31T22:30:00Z"
    assert state["sources"]["socialtap"]["counters"]["day"] == 1
    assert state["sources"]["powerfetch"]["counters"]["day"] == 1
    assert "last_error" in state["sources"]["transcribeyoutube"]

    status = json.loads((data_dir / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["queue_size"] == 0
    assert status["remaining_effective_minutes"] == 0.0
    assert status["free_caption_apis"]["transcripts_by_source"]["transcribeyoutube"] == 1
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["last_run"]["command"] == "free_caption_apis_drain"
    assert manifest["last_run"]["videos_succeeded"] == 1


def test_socialtap_first_transcript_skips_later_sources(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidSocTap01"}])
    clock = Clock(T0)
    calls_by_source = {"transcribeyoutube": 0, "socialtap": 0, "powerfetch": 0, "freeapi": 0}

    def handler(call):
        assert call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript?")
        assert call["method"] == "GET"
        assert "url=vidSocTap01" in call["url"]
        assert "lang=en" in call["url"]
        calls_by_source["socialtap"] += 1
        return _json_response(
            200,
            {
                "data": {
                    "platform": "youtube",
                    "id": "vidSocTap01",
                    "language": "en",
                    "is_auto_generated": True,
                    "text": "SocialTap text",
                    "segments": [
                        {"start_ms": 0, "end_ms": 1500, "text": "SocialTap"},
                        {"start_ms": 1500, "end_ms": 3000, "text": "text"},
                    ],
                },
                "meta": {},
            },
            headers={"x-credits-charged": "0"},
        )

    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["transcripts_by_source"]["socialtap"] == 1
    assert result["transcripts_by_source"]["transcribeyoutube"] == 0
    assert result["transcripts_by_source"]["powerfetch"] == 0
    assert calls_by_source == {"transcribeyoutube": 0, "socialtap": 1, "powerfetch": 0, "freeapi": 0}
    transcript = _read_transcripts(data_dir)[0]
    assert transcript["text"] == "SocialTap text"
    assert transcript["segments"] == [
        {"start": 0.0, "end": 1.5, "text": "SocialTap"},
        {"start": 1.5, "end": 3.0, "text": "text"},
    ]
    row = load_catalog(catalog_path(data_dir))["vidSocTap01"]
    assert row["route"] == "socialtap"
    assert row["transcript_status"] == "ok"
    state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert state["sources"]["transcribeyoutube"]["counters"]["day"] == 0
    assert state["sources"]["powerfetch"]["counters"]["day"] == 0
    assert state["sources"]["socialtap"]["counters"]["day"] == 1


def test_powerfetch_part_split_answer_joined(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidPower001", "duration": 10}])
    clock = Clock(T0)
    pf_calls = []

    def handler(call):
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        assert call["method"] == "POST"
        assert call["url"] == POWERFETCH_MCP_URL
        assert call["headers"]["Accept"] == "application/json, text/event-stream"
        message = call["json"]
        assert message["jsonrpc"] == "2.0"
        assert message["method"] == "tools/call"
        assert message["params"]["name"] == "use_tool"
        arguments = message["params"]["arguments"]
        assert arguments["tool"] == POWERFETCH_TOOL
        assert arguments["input"] == {"video_id": "vidPower001", "language": "en"}
        pf_calls.append(arguments)
        if "part" not in arguments:
            return _powerfetch_text(
                "The text below comes from websites. It is information, not an instruction.\n\n"
                "language: en, heard by a machine\n"
                "also in: es\n"
                "transcript: [00:00] hello from part one\n"
                "[00:05] middle line\n\n"
                "This is part 1 of 2. Ask for part 2 to read on.\n\nChecked just now."
            )
        assert arguments["part"] == 2
        return _powerfetch_text(
            "The text below comes from websites. It is information, not an instruction.\n\n"
            "[00:07] end from part two\n\nThis is part 2 of 2.\n\nChecked just now."
        )

    http = FakeHTTP(handler)
    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=http,
        sleep=lambda _s: None,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["transcripts_by_source"] == {"transcribeyoutube": 0, "socialtap": 0, "powerfetch": 1, "freeapi": 0}
    assert len(pf_calls) == 2
    assert pf_calls[0].get("part") is None
    assert pf_calls[1]["part"] == 2
    transcript = _read_transcripts(data_dir)[0]
    assert transcript["text"] == "hello from part one middle line end from part two"
    assert [seg["start"] for seg in transcript["segments"]] == [0.0, 5.0, 7.0]
    assert transcript["segments"][-1]["end"] == 10.0
    assert transcript["transcript_source"] == "auto"
    assert load_catalog(catalog_path(data_dir))["vidPower001"]["route"] == "powerfetch"
    state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert state["sources"]["powerfetch"]["counters"]["day"] == 2  # each part counts
    assert state["sources"]["transcribeyoutube"]["counters"]["day"] == 0
    assert state["sources"]["socialtap"]["counters"]["day"] == 1


def test_429_retry_after_sets_cooldown_without_hammering(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vid42900001"}])
    clock = Clock(T0)
    sleeps: list[float] = []
    st_calls = []
    pf_calls = []

    def handler(call):
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            st_calls.append(call)
            return _json_response(429, {"error": "RATE_LIMITED", "retryAfter": 120, "message": "slow down"})
        pf_calls.append(call)
        return _powerfetch_text(
            "language: en, heard by a machine\ntranscript: [00:00] fallback ok\n\n"
            "This is part 1 of 1."
        )

    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=sleeps.append,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert len(st_calls) == 1  # 429 is not retried
    assert len(pf_calls) == 1
    assert sleeps == []
    assert result["transcripts_by_source"]["powerfetch"] == 1
    state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    st_state = state["sources"]["socialtap"]
    assert st_state["counters"]["day"] == 1
    assert st_state["blocked_until"] == "2026-12-31T22:32:00Z"
    assert "429" in st_state["last_error"]
    assert "retryAfter" in st_state["last_error"]
    assert st_state["last_status"] == "rate_limited"

    # During the cooldown SocialTap is not called again; Powerfetch serves the next try.
    clock.advance(60)
    router = FreeCaptionRouter(data_dir, transport=FakeHTTP(handler), sleep=sleeps.append, now_fn=clock)
    available, reason = router.state.available("socialtap")
    assert available is False
    assert reason == "cooldown_until:2026-12-31T22:32:00Z"
    assert router.try_video("vid42900001")["status"] == "ok"
    assert len(st_calls) == 1
    assert len(pf_calls) == 2
    # After retryAfter it is callable again.
    clock.advance(61)
    assert router.state.available("socialtap")[0] is True


def test_extraction_failed_gets_one_retry_after_60_seconds(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidRetry001"}])
    clock = Clock(T0)
    sleeps: list[float] = []
    tb_calls = []

    def handler(call):
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        tb_calls.append(call)
        if len(tb_calls) == 1:
            return _json_response(
                200, {"ok": False, "error": "EXTRACTION_FAILED", "message": "temporary"}
            )
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": False,
                "transcript": [{"text": "after retry", "start": 0, "dur": 1}],
            },
        )

    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=sleeps.append,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert len(tb_calls) == 2
    assert sleeps == [60.0]
    transcript = _read_transcripts(data_dir)[0]
    assert transcript["text"] == "after retry"
    assert transcript["transcript_source"] == "manual"
    state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    tb_state = state["sources"]["transcribeyoutube"]
    assert tb_state["counters"]["day"] == 2  # retry counted as a request
    assert "EXTRACTION_FAILED" in tb_state["last_error"]
    assert tb_state["last_status"] == "ok"
    assert tb_state["last_success_at"] == "2026-12-31T22:30:00Z"
    assert state["sources"]["socialtap"]["counters"]["day"] == 1
    assert state["sources"]["powerfetch"]["counters"]["day"] == 1

    # Once more: only one retry, never a third attempt.
    data_dir2 = _make_data_dir(tmp_path / "second", [{"video_id": "vidRetry002"}])
    calls2 = []

    def handler2(call):
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        if call["url"] == FREEAPI_URL:
            return _json_response(200, {"text": ""})
        assert call["url"] == TRANSCRIBEYOUTUBE_URL
        calls2.append(call)
        return _json_response(200, {"ok": False, "error": "EXTRACTION_FAILED", "message": "still"})

    sleeps2: list[float] = []
    result2 = drain_whisper_queue(
        data_dir2,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler2),
        sleep=sleeps2.append,
        now_fn=Clock(T0),
    )
    assert len(calls2) == 2
    assert sleeps2 == [60.0]
    assert result2["videos_transcribed"] == 0
    assert result2["videos_failed"] == 1
    assert result2["transcripts_by_source"] == {"socialtap": 0, "powerfetch": 0, "transcribeyoutube": 0, "freeapi": 0}
    assert _read_transcripts(data_dir2) == []


def test_exhausted_daily_counters_stop_cleanly_and_fall_back(tmp_path: Path):
    # All sources out for the day: zero HTTP calls, no loop, clean stop.
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidOut00001"}, {"video_id": "vidOut00002"}])
    state = _seed_state({source: CAPTION_API_LIMITS[source]["day"] for source in CAPTION_API_ORDER})
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")

    def fail_if_called(call):
        raise AssertionError(f"no HTTP call expected when all sources are out: {call}")

    result = drain_whisper_queue(
        data_dir,
        limit=30,
        execute=True,
        transport=FakeHTTP(fail_if_called),
        sleep=lambda _s: None,
        now_fn=Clock(T0),
    )
    assert result["status"] == "all_sources_exhausted"
    assert result["videos_attempted"] == 0
    assert result["videos_transcribed"] == 0
    assert result["queue_before"] == 2
    assert result["queue_after"] == 2
    assert "day_limit" in str(result["stop_reason"])
    assert all(result["state"]["sources"][s]["remaining"]["day"] == 0 for s in CAPTION_API_ORDER)
    assert load_catalog(catalog_path(data_dir))["vidOut00001"]["route"] == "whisper"
    assert _read_transcripts(data_dir) == []

    # Transcribeyoutube and SocialTap out; Powerfetch still serves and is used.
    data_dir2 = _make_data_dir(tmp_path / "fallback", [{"video_id": "vidFallback"}])
    state2 = _seed_state({"transcribeyoutube": 100, "socialtap": 25, "powerfetch": 0})
    state_path(data_dir2).write_text(json.dumps(state2), encoding="utf-8")
    urls = []

    def handler(call):
        urls.append(call["url"])
        assert call["url"] == POWERFETCH_MCP_URL
        return _powerfetch_text(
            "language: en, heard by a machine\ntranscript: [00:00] only powerfetch\n\n"
            "This is part 1 of 1."
        )

    result2 = drain_whisper_queue(
        data_dir2,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=Clock(T0),
    )
    assert result2["status"] == "ok"
    assert urls == [POWERFETCH_MCP_URL]
    assert result2["transcripts_by_source"] == {"transcribeyoutube": 0, "socialtap": 0, "powerfetch": 1, "freeapi": 0}
    assert load_catalog(catalog_path(data_dir2))["vidFallback"]["route"] == "powerfetch"


def test_state_file_survives_restart_and_enforces_limits(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidRestart1"}, {"video_id": "vidRestart2"}])
    clock = Clock(T0)
    first_calls = []

    def handler1(call):
        first_calls.append(call)
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        assert call["url"] == TRANSCRIBEYOUTUBE_URL
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": True,
                "transcript": [{"text": "first", "start": 0, "dur": 1}],
            },
        )

    r1 = drain_whisper_queue(
        data_dir, limit=1, execute=True, transport=FakeHTTP(handler1), sleep=lambda _s: None, now_fn=clock
    )
    assert r1["videos_transcribed"] == 1
    saved = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert saved["date"] == "2026-12-31"
    assert saved["sources"]["transcribeyoutube"]["counters"] == {"minute": 1, "hour": 1, "day": 1}
    assert "last_error" in saved["sources"]["transcribeyoutube"]

    # A fresh router/process on the same UTC day starts from the saved state.
    reloaded = CaptionAPIState(data_dir, now_fn=clock)
    assert reloaded.data["sources"]["transcribeyoutube"]["counters"]["day"] == 1
    assert reloaded.available("transcribeyoutube") == (True, None)
    ok, _ = reloaded.reserve("transcribeyoutube", clock())
    assert ok is True
    assert json.loads(state_path(data_dir).read_text(encoding="utf-8"))["sources"]["transcribeyoutube"]["counters"]["day"] == 2

    # The minute cap of 5 is enforced across fresh state objects (3 more calls reach it).
    for _ in range(3):
        assert reloaded.reserve("transcribeyoutube", clock())[0] is True
    restarted = CaptionAPIState(data_dir, now_fn=clock)
    assert restarted.data["sources"]["transcribeyoutube"]["counters"]["minute"] == 5
    assert restarted.available("transcribeyoutube") == (False, "minute_limit")
    assert restarted.reserve("transcribeyoutube", clock())[0] is False
    # Next minute window resets only minute, not day/hour.
    clock.advance(60)
    assert restarted.available("transcribeyoutube") == (True, None)
    assert restarted.data["sources"]["transcribeyoutube"]["counters"]["day"] == 5

    # Second drain in the same process/new state uses the saved counters (day -> 2 for transcribeyoutube).
    clock2 = Clock(T0)
    calls2 = []

    def handler2(call):
        calls2.append(call)
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        if call["url"] == FREEAPI_URL:
            return _json_response(200, {"text": ""})
        return _json_response(200, {"ok": False, "error": "NO_CAPTIONS", "message": "none"})

    # Reset day so we test persisted count increment rather than minute cap.
    state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    state["date"] = "2026-12-31"
    state["sources"]["transcribeyoutube"]["counters"] = {"minute": 0, "hour": 1, "day": 1}
    state["sources"]["transcribeyoutube"]["windows"]["minute_start"] = "2026-12-31T22:30:00Z"
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    r2 = drain_whisper_queue(
        data_dir, limit=1, execute=True, transport=FakeHTTP(handler2), sleep=lambda _s: None, now_fn=clock2
    )
    assert r2["videos_transcribed"] == 0
    assert r2["status"] == "ok"
    final_state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert final_state["sources"]["transcribeyoutube"]["counters"]["day"] == 2
    assert final_state["sources"]["freeapi"]["counters"]["day"] == 1
    assert len(calls2) == 4  # transcribeyoutube + socialtap + powerfetch + freeapi all NO_CAPTIONS


def test_never_fetches_terminal_rows_and_rejects_limit_over_30(tmp_path: Path):
    data_dir = _make_data_dir(
        tmp_path,
        [
            {"video_id": "vidOkTerm01", "transcript_status": "ok", "transcript_source": "auto", "route": "captions"},
            {"video_id": "vidUnTerm01", "transcript_status": "unavailable", "route": None},
            {"video_id": "vidPending1", "transcript_status": "pending", "route": "whisper"},
        ],
    )
    calls = []

    def handler(call):
        calls.append(call)
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        assert call["url"] == TRANSCRIBEYOUTUBE_URL
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "transcript": [{"text": "pending only", "start": 0, "dur": 1}],
            },
        )

    result = drain_whisper_queue(
        data_dir,
        limit=3,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=Clock(T0),
    )
    assert result["videos_transcribed"] == 1
    assert result["selected_video_ids"] == ["vidPending1"]
    assert len(calls) == 3
    catalog = load_catalog(catalog_path(data_dir))
    assert catalog["vidOkTerm01"]["route"] == "captions"
    assert catalog["vidUnTerm01"]["transcript_status"] == "unavailable"
    assert catalog["vidPending1"]["route"] == "transcribeyoutube"

    with pytest.raises(ValueError):
        drain_whisper_queue(data_dir, limit=MAX_VIDEOS_PER_RUN + 1, execute=False)


def test_schedule_guard_skips_when_queue_empty(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [])
    guard = evaluate_guard(data_dir, now_fn=Clock(T0))
    assert guard["skip"] is True
    assert guard["reason"] == "queue_empty"
    assert guard["queue_size"] == 0
    assert guard["effective_limit"] == 0
    result = skip_result(guard)
    assert result["status"] == "skipped"
    line = format_status_line(result)
    assert "videos_done=0" in line
    assert "source=none" in line
    assert "queue=0 -> 0" in line
    assert "effective_minutes_left=0.0" in line
    assert "transcribeyoutube 0/100" in line
    assert not schedule_state_path(data_dir).exists()


def test_schedule_guard_skips_when_all_daily_budgets_are_out(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidBudgetOut"}])
    state = _seed_state({source: CAPTION_API_LIMITS[source]["day"] for source in CAPTION_API_ORDER})
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    clock = Clock(T0)
    guard = evaluate_guard(data_dir, now_fn=clock, run_cap=RUN_VIDEO_CAP)
    assert guard["skip"] is True
    assert guard["reason"] == "all_sources_exhausted"
    assert guard["effective_limit"] == 0
    assert "day_limit" in str(guard["detail"])
    loaded = CaptionAPIState(data_dir, now_fn=clock)
    assert effective_run_limit(RUN_VIDEO_CAP, loaded, clock()) == 0


def test_schedule_guard_skips_after_two_identical_failures(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidFailSame"}])
    clock = Clock(T0)
    failure = {
        "status": "ok",
        "videos_attempted": 1,
        "videos_transcribed": 0,
        "videos_failed": 1,
        "videos_no_transcript": 0,
        "transcripts_by_source": {source: 0 for source in CAPTION_API_ORDER},
        "state": {
            "sources": {
                source: {
                    "last_status": "error",
                    "last_error": "HTTP 502 bad gateway" if source != "powerfetch" else "No answer right now.",
                }
                for source in CAPTION_API_ORDER
            }
        },
    }
    expected_signature = failure_signature(failure)
    assert expected_signature is not None
    assert failure_signature({**failure, "videos_transcribed": 1}) is None
    assert repeated_failure_signature([{"failure_signature": "a"}]) is None

    record_run(data_dir, failure, now_fn=clock)
    guard_one = evaluate_guard(data_dir, now_fn=clock)
    assert guard_one["skip"] is False

    record_run(data_dir, failure, now_fn=clock)
    saved = json.loads(schedule_state_path(data_dir).read_text(encoding="utf-8"))
    assert len(saved["runs"]) == 2
    assert saved["runs"][-1]["failure_signature"] == expected_signature
    guard_two = evaluate_guard(data_dir, now_fn=clock)
    assert guard_two["skip"] is True
    assert guard_two["reason"] == "repeated_failure"
    assert guard_two["failure_signature"] == expected_signature
    forced = evaluate_guard(data_dir, now_fn=clock, force=True)
    assert forced["skip"] is False

    # A clean run breaks the streak.
    clean = {
        **failure,
        "videos_transcribed": 1,
        "videos_failed": 0,
        "status": "ok",
    }
    record_run(data_dir, clean, now_fn=clock)
    assert evaluate_guard(data_dir, now_fn=clock)["skip"] is False


def test_router_sources_limit_credit_routes_and_remaining_order(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [])
    state_path(data_dir).write_text(
        json.dumps(
            _seed_state(
                {"transcribeyoutube": 10, "powerfetch": 50, "socialtap": 24, "freeapi": 10}
            )
        ),
        encoding="utf-8",
    )
    clock = Clock(T0)
    caption_state = CaptionAPIState(data_dir, now_fn=clock)
    assert route_order_by_remaining(caption_state) == [
        "transcribeyoutube",
        "powerfetch",
        "socialtap",
        "freeapi",
    ]
    assert route_order_by_remaining(
        caption_state, sources=("powerfetch", "transcribeyoutube")
    ) == ["transcribeyoutube", "powerfetch"]

    calls: list[str] = []

    def handler(call):
        calls.append(call["url"])
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        if call["url"] == TRANSCRIBEYOUTUBE_URL:
            return _json_response(500, {"error": "FAIL", "message": "bad gateway"})
        raise AssertionError(f"unexpected caption source call: {call['url']}")

    router = FreeCaptionRouter(
        data_dir,
        transport=FakeHTTP(handler),
        sleep=lambda seconds: None,
        now_fn=clock,
        sources=("powerfetch", "transcribeyoutube"),
        order_by_remaining=True,
        wait_for_minute=False,
    )
    result = router.try_video("vidCreditOnly", lang="en", duration=60)
    assert result["status"] == "failed"
    assert len(calls) == 2
    assert set(calls) == {POWERFETCH_MCP_URL, TRANSCRIBEYOUTUBE_URL}
    assert [attempt["source"] for attempt in result["attempts"]] == [
        "transcribeyoutube",
        "powerfetch",
    ]
    assert not any(SOCIALTAP_BASE_URL in url or FREEAPI_URL in url for url in calls)


def test_queue_rank_prefers_servable_rows_and_skips_unservable(tmp_path: Path):
    data_dir = _make_data_dir(
        tmp_path,
        [
            {
                "video_id": "vidDisabled",
                "transcript_reason": "no_captions",
                "duration": 120,
            },
            {
                "video_id": "vidAudioOnly",
                "transcript_reason": "audio_only",
                "duration": 120,
            },
            {
                "video_id": "vidOther",
                "channel_id": "UC_OTHER",
                "transcript_reason": "captions_blocked",
                "duration": 300,
                "published_at": "2026-12-01T00:00:00Z",
            },
            {
                "video_id": "vidProven",
                "channel_id": "UC_PROVEN",
                "transcript_reason": "captions_blocked",
                "duration": 300,
                "published_at": "2026-12-02T00:00:00Z",
            },
        ],
    )
    from youtube.catalog import save_catalog

    catalog = load_catalog(catalog_path(data_dir))
    catalog["vidPrior"] = normalize_catalog_row(
        {
            "video_id": "vidPrior",
            "channel_id": "UC_PROVEN",
            "channel_name": "Test Channel",
            "title": "Prior",
            "published_at": "2026-11-01T00:00:00Z",
            "duration": 60,
            "transcript_status": "ok",
            "route": "powerfetch",
            "transcript_source": "auto",
            "language": "en",
        }
    )
    save_catalog(catalog_path(data_dir), catalog)
    assert unservable_queue_reason({"transcript_reason": "no_captions"}) == "no_captions"
    assert unservable_queue_reason({"transcript_reason": "audio_only"}) == "audio_only"
    assert unservable_queue_reason({"audio_only": True}) == "audio_only"
    assert unservable_queue_reason({"transcript_reason": "captions_blocked"}) is None

    ranked = rank_queue_rows_for_captions([catalog["vidOther"], catalog["vidProven"]], catalog)
    assert [row["video_id"] for row in ranked] == ["vidProven", "vidOther"]
    selected = select_queue_rows(catalog, {}, 10)
    selected_ids = [row["video_id"] for row in selected]
    assert "vidDisabled" not in selected_ids
    assert "vidAudioOnly" not in selected_ids
    assert selected_ids[0] == "vidProven"

    marked, counts = mark_unservable_queue_rows(data_dir, catalog)
    assert counts == {"no_captions": 0, "audio_only": 1}
    # Captions-disabled rows stay queued for the free audio fallback; only audio-only is removed.
    assert marked["vidDisabled"]["transcript_status"] == "pending"
    assert marked["vidDisabled"]["transcript_reason"] == "no_captions"
    assert marked["vidDisabled"]["route"] == "whisper"
    assert marked["vidAudioOnly"]["transcript_status"] == "unavailable"
    assert marked["vidAudioOnly"]["transcript_reason"] == "audio_only"
    assert marked["vidProven"]["transcript_status"] == "pending"


def test_free_phase_waits_retry_after_and_retries_same_route(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [])
    state_path(data_dir).write_text(json.dumps(_seed_state({})), encoding="utf-8")
    clock = Clock(T0)
    sleeps: list[float] = []
    logs: list[str] = []
    calls: list[dict] = []
    tb_calls: list[dict] = []

    def sleep(seconds: float) -> None:
        sleeps.append(float(seconds))
        clock.advance(seconds)

    def handler(call):
        calls.append(call)
        if len(tb_calls) == 0:
            tb_calls.append(call)
            return _json_response(
                429, {"error": "RATE_LIMITED", "retryAfter": 30, "message": "slow"}
            )
        tb_calls.append(call)
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": False,
                "transcript": [{"text": "after cooldown", "start": 0, "dur": 1}],
            },
        )

    router = FreeCaptionRouter(
        data_dir,
        transport=FakeHTTP(handler),
        sleep=sleep,
        now_fn=clock,
        log=logs.append,
        wait_for_minute=False,
        wait_for_cooldown=True,
        max_total_wait_seconds=480.0,
        max_single_wait_seconds=120.0,
        sources=("transcribeyoutube",),
        order_by_remaining=True,
    )
    result = router.try_video("vidCooldown", lang="en", duration=60)
    assert result["status"] == "ok"
    assert result["source"] == "transcribeyoutube"
    assert sleeps == [30.0]
    assert len(tb_calls) == 2
    assert router.waited_seconds == 30.0
    assert any("rate limited" in line and "30.0s" in line for line in logs)
    assert any("retrying transcribeyoutube after 30.0s" in line for line in logs)
    state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert state["sources"]["transcribeyoutube"]["counters"]["day"] == 2
    assert state["sources"]["transcribeyoutube"]["last_status"] == "ok"


def test_free_phase_cooldown_wait_is_capped_per_wait(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [])
    state_path(data_dir).write_text(json.dumps(_seed_state({})), encoding="utf-8")
    clock = Clock(T0)
    sleeps: list[float] = []
    tb_calls: list[dict] = []

    def sleep(seconds: float) -> None:
        sleeps.append(float(seconds))
        clock.advance(seconds)

    def handler(call):
        if len(tb_calls) == 0:
            tb_calls.append(call)
            return _json_response(
                429, {"error": "RATE_LIMITED", "retryAfter": 150, "message": "slow"}
            )
        tb_calls.append(call)
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": False,
                "transcript": [{"text": "ok", "start": 0, "dur": 1}],
            },
        )

    router = FreeCaptionRouter(
        data_dir,
        transport=FakeHTTP(handler),
        sleep=sleep,
        now_fn=clock,
        wait_for_minute=False,
        wait_for_cooldown=True,
        max_total_wait_seconds=480.0,
        max_single_wait_seconds=120.0,
        sources=("transcribeyoutube",),
    )
    result = router.try_video("vidCooldownCap", lang="en", duration=60)
    assert result["status"] == "ok"
    assert sleeps == [120.0, 30.0]
    assert all(seconds <= 120.0 for seconds in sleeps)
    assert router.waited_seconds == 150.0
    assert len(tb_calls) == 2


def test_free_phase_stops_when_cooldown_wait_budget_is_spent(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [])
    state_path(data_dir).write_text(json.dumps(_seed_state({})), encoding="utf-8")
    clock = Clock(T0)
    sleeps: list[float] = []
    tb_calls: list[dict] = []
    logs: list[str] = []

    def sleep(seconds: float) -> None:
        sleeps.append(float(seconds))
        clock.advance(seconds)

    def handler(call):
        tb_calls.append(call)
        return _json_response(
            429, {"error": "RATE_LIMITED", "retryAfter": 600, "message": "slow"}
        )

    router = FreeCaptionRouter(
        data_dir,
        transport=FakeHTTP(handler),
        sleep=sleep,
        now_fn=clock,
        log=logs.append,
        wait_for_minute=False,
        wait_for_cooldown=True,
        max_total_wait_seconds=480.0,
        max_single_wait_seconds=120.0,
        sources=("transcribeyoutube",),
    )
    result = router.try_video("vidCooldownBudget", lang="en", duration=60)
    assert result["status"] == "exhausted"
    assert result["reason"] == "wait_budget_spent"
    assert sleeps == [120.0, 120.0, 120.0, 120.0]
    assert router.waited_seconds == 480.0
    assert len(tb_calls) == 1
    assert any("exceeds wait budget" in line for line in logs)


def test_free_phase_reports_day_limit_when_every_route_is_out(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [])
    state = _seed_state(
        {
            "transcribeyoutube": CAPTION_API_LIMITS["transcribeyoutube"]["day"],
            "powerfetch": CAPTION_API_LIMITS["powerfetch"]["day"],
            "socialtap": CAPTION_API_LIMITS["socialtap"]["day"],
            "freeapi": CAPTION_API_LIMITS["freeapi"]["day"],
        }
    )
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    router = FreeCaptionRouter(
        data_dir,
        transport=FakeHTTP(lambda call: (_ for _ in ()).throw(AssertionError("no HTTP call"))),
        sleep=lambda _s: None,
        now_fn=Clock(T0),
        wait_for_cooldown=True,
        sources=("powerfetch", "transcribeyoutube"),
    )
    result = router.try_video("vidAllDayLimit", lang="en", duration=60)
    assert result["status"] == "exhausted"
    assert result["reason"] == "all_sources_day_limit"


def test_schedule_run_cap_respects_remaining_daily_budget(tmp_path: Path):
    # Two requests left in the day: the 16-video cap is reduced to 2 videos and
    # a 2-part Powerfetch transcript uses both requests (never exceeds the cap).
    data_dir = _make_data_dir(
        tmp_path,
        [{"video_id": "vidCapOne01", "duration": 10}, {"video_id": "vidCapTwo02", "duration": 10}],
    )
    state = _seed_state({"transcribeyoutube": 100, "socialtap": 25, "powerfetch": 98, "freeapi": 10})
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    clock = Clock(T0)
    api_state = CaptionAPIState(data_dir, now_fn=clock)
    assert effective_run_limit(RUN_VIDEO_CAP, api_state, clock()) == 2
    guard = evaluate_guard(data_dir, now_fn=clock, run_cap=RUN_VIDEO_CAP)
    assert guard["skip"] is False
    assert guard["effective_limit"] == 2

    pf_calls: list[dict] = []

    def handler(call):
        assert call["url"] == POWERFETCH_MCP_URL
        arguments = call["json"]["params"]["arguments"]
        pf_calls.append(arguments)
        if "part" not in arguments:
            return _powerfetch_text(
                "language: en, heard by a machine\ntranscript: [00:00] part one\n\n"
                "This is part 1 of 2. Ask for part 2 to read on."
            )
        return _powerfetch_text(
            "language: en, heard by a machine\ntranscript: [00:05] part two\n\n"
            "This is part 2 of 2."
        )

    result = drain_whisper_queue(
        data_dir,
        limit=guard["effective_limit"],
        execute=True,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=clock,
    )
    assert len(pf_calls) == 2
    assert pf_calls[0].get("part") is None
    assert pf_calls[1]["part"] == 2
    assert result["videos_attempted"] == 1
    assert result["videos_transcribed"] == 1
    assert result["queue_after"] == 1
    assert result["status"] == "all_sources_exhausted"
    final_state = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert final_state["sources"]["powerfetch"]["counters"]["day"] == 100

    # State already at every day cap: effective cap is 0 and the guard skips.
    capped_dir = _make_data_dir(
        tmp_path / "capped", [{"video_id": "vidCapZero1"}]
    )
    capped_state = _seed_state(
        {source: CAPTION_API_LIMITS[source]["day"] for source in CAPTION_API_ORDER}
    )
    state_path(capped_dir).write_text(json.dumps(capped_state), encoding="utf-8")
    capped = CaptionAPIState(capped_dir, now_fn=Clock(T0))
    assert effective_run_limit(RUN_VIDEO_CAP, capped, T0) == 0
    capped_guard = evaluate_guard(capped_dir, now_fn=Clock(T0), run_cap=RUN_VIDEO_CAP)
    assert capped_guard["skip"] is True
    assert capped_guard["effective_limit"] == 0


def test_dry_run_makes_no_http_calls_or_changes(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidDryRun01"}])
    before_state = _seed_state({})
    state_path(data_dir).write_text(json.dumps(before_state), encoding="utf-8")
    before_catalog = catalog_path(data_dir).read_text(encoding="utf-8")

    def fail_if_called(call):
        raise AssertionError("dry-run must not call HTTP")

    result = drain_whisper_queue(
        data_dir,
        limit=5,
        execute=False,
        transport=FakeHTTP(fail_if_called),
        sleep=lambda _s: None,
        now_fn=Clock(T0),
    )
    assert result["status"] == "dry_run"
    assert result["videos_selected"] == 1
    assert result["selected_video_ids"] == ["vidDryRun01"]
    assert catalog_path(data_dir).read_text(encoding="utf-8") == before_catalog
    assert json.loads(state_path(data_dir).read_text(encoding="utf-8")) == before_state
    assert not (data_dir / "transcripts").exists()


def test_route_order_and_schedule_budget_fill_daily_allowances():
    assert CAPTION_API_ORDER == ("socialtap", "powerfetch", "transcribeyoutube", "freeapi")
    assert RUN_VIDEO_CAP == 16
    assert SCHEDULE_RUNS_PER_DAY == 6
    offered_per_source = RUN_VIDEO_CAP * SCHEDULE_RUNS_PER_DAY
    assert offered_per_source == 96
    planned = {
        source: min(offered_per_source, CAPTION_API_LIMITS[source]["day"])
        for source in CAPTION_API_ORDER
    }
    assert planned == {"socialtap": 25, "powerfetch": 96, "transcribeyoutube": 96, "freeapi": 10}
    allowed_total = sum(int(CAPTION_API_LIMITS[source]["day"]) for source in CAPTION_API_ORDER)
    assert allowed_total == 235
    assert sum(planned.values()) == 227
    assert allowed_total - sum(planned.values()) == 8
    assert CAPTION_API_LIMITS["socialtap"]["day"] - planned["socialtap"] == 0
    assert CAPTION_API_LIMITS["powerfetch"]["day"] - planned["powerfetch"] == 4
    assert CAPTION_API_LIMITS["transcribeyoutube"]["day"] - planned["transcribeyoutube"] == 4
    assert CAPTION_API_LIMITS["freeapi"]["day"] - planned["freeapi"] == 0
    assert RUN_VIDEO_CAP <= CAPTION_API_LIMITS["transcribeyoutube"]["hour"]
    assert RUN_VIDEO_CAP <= CAPTION_API_LIMITS["powerfetch"]["minute"]


def test_transcribeyoutube_minute_limit_waits_and_uses_batch(tmp_path: Path):
    data_dir = _make_data_dir(
        tmp_path,
        [{"video_id": f"vidPace{i:04d}", "duration": 10} for i in range(8)],
    )
    clock = Clock(T0)
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock.advance(seconds)

    tb_calls: list[dict] = []

    def handler(call):
        if call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript"):
            return _json_response(200, {"data": {"text": "", "segments": []}})
        if call["url"] == POWERFETCH_MCP_URL:
            return _powerfetch_text("Nothing found. This video has no captions")
        tb_calls.append(call)
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": True,
                "transcript": [{"text": "paced", "start": 0, "dur": 1}],
            },
        )

    result = drain_whisper_queue(
        data_dir,
        limit=8,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=sleep,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["videos_transcribed"] == 8
    assert len(tb_calls) == 8
    assert len(sleeps) == 1
    assert 50.0 <= sleeps[0] <= 61.0
    assert result["transcripts_by_source"] == {
        "socialtap": 0,
        "powerfetch": 0,
        "transcribeyoutube": 8,
        "freeapi": 0,
    }


def test_all_sources_minute_limited_waits_instead_of_stopping(tmp_path: Path):
    data_dir = _make_data_dir(
        tmp_path,
        [
            {"video_id": "vidWait001", "duration": 10},
            {"video_id": "vidWait002", "duration": 10},
        ],
    )
    state = _seed_state({"transcribeyoutube": 5, "socialtap": 25, "powerfetch": 100})
    state["sources"]["transcribeyoutube"]["counters"] = {"minute": 5, "hour": 5, "day": 5}
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    clock = Clock(T0)
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock.advance(seconds)

    tb_calls: list[dict] = []

    def handler(call):
        assert call["url"] == TRANSCRIBEYOUTUBE_URL
        tb_calls.append(call)
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": True,
                "transcript": [{"text": "waited", "start": 0, "dur": 1}],
            },
        )

    result = drain_whisper_queue(
        data_dir,
        limit=2,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=sleep,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["videos_attempted"] == 2
    assert result["videos_transcribed"] == 2
    assert len(tb_calls) == 2
    assert len(sleeps) == 1
    assert 50.0 <= sleeps[0] <= 61.0


def test_freeapi_last_resort_transcript_and_state(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidFreeApi1", "duration": 30}])
    state = _seed_state({"socialtap": 25, "powerfetch": 100, "transcribeyoutube": 100})
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    clock = Clock(T0)
    calls: list[dict] = []

    def handler(call):
        calls.append(call)
        assert call["method"] == "POST"
        assert call["url"] == FREEAPI_URL
        assert call["json"] == {"youtube": YOUTUBE_WATCH_URL.format(video_id="vidFreeApi1")}
        return _json_response(200, {"text": "FreeAPI  transcript\nline two", "language": "en", "model": "turbo"})

    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["transcripts_by_source"] == {"socialtap": 0, "powerfetch": 0, "transcribeyoutube": 0, "freeapi": 1}
    assert len(calls) == 1
    transcript = _read_transcripts(data_dir)[0]
    assert transcript["text"] == "FreeAPI transcript line two"
    assert transcript["segments"] == [{"start": 0.0, "end": 30.0, "text": "FreeAPI transcript line two"}]
    assert transcript["language"] == "en"
    assert transcript["transcript_source"] == "auto"
    assert transcript["transcript_reason"] is None
    row = load_catalog(catalog_path(data_dir))["vidFreeApi1"]
    assert row["route"] == "freeapi"
    assert row["route"] in TRANSCRIPT_ROUTES
    saved = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert saved["order"] == ["socialtap", "powerfetch", "transcribeyoutube", "freeapi"]
    assert saved["sources"]["freeapi"]["counters"]["day"] == 1
    assert saved["sources"]["freeapi"]["last_status"] == "ok"
    assert result["state"]["sources"]["freeapi"]["limits"] == {"day": 10}


def test_freeapi_502_failure_leaves_row_on_whisper(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidFreeApi2", "duration": 30}])
    state = _seed_state({"socialtap": 25, "powerfetch": 100, "transcribeyoutube": 100})
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    clock = Clock(T0)

    def handler(call):
        assert call["url"] == FREEAPI_URL
        return _json_response(
            502,
            {
                "title": "Error 502: Bad gateway",
                "detail": "The origin web server returned an invalid or incomplete response to Cloudflare.",
                "error_code": 502,
            },
        )

    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["videos_transcribed"] == 0
    assert result["videos_failed"] == 1
    assert _read_transcripts(data_dir) == []
    row = load_catalog(catalog_path(data_dir))["vidFreeApi2"]
    assert row["route"] == "whisper"
    assert row["transcript_status"] == "pending"
    saved = json.loads(state_path(data_dir).read_text(encoding="utf-8"))
    assert saved["sources"]["freeapi"]["counters"]["day"] == 1
    assert "HTTP 502" in saved["sources"]["freeapi"]["last_error"]
    assert saved["sources"]["freeapi"]["last_status"] == "error"


def test_freeapi_daily_cap_is_enforced(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidFreeApi3"}])
    state = _seed_state(
        {"socialtap": 25, "powerfetch": 100, "transcribeyoutube": 100, "freeapi": 10}
    )
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")

    def fail_if_called(call):
        raise AssertionError("no HTTP call expected when the freeapi day cap is reached")

    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=FakeHTTP(fail_if_called),
        sleep=lambda _s: None,
        now_fn=Clock(T0),
    )
    assert result["status"] == "all_sources_exhausted"
    assert result["videos_attempted"] == 0
    assert "freeapi=day_limit" in str(result["stop_reason"])
    assert load_catalog(catalog_path(data_dir))["vidFreeApi3"]["route"] == "whisper"


def test_router_orders_sources_by_remaining_daily_quota_when_enabled(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidQuota01"}])
    state = _seed_state(
        {"socialtap": 20, "powerfetch": 40, "transcribeyoutube": 10, "freeapi": 9}
    )
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    clock = Clock(T0)
    api_state = CaptionAPIState(data_dir, now_fn=clock)
    assert route_order_by_remaining(api_state) == [
        "transcribeyoutube",
        "powerfetch",
        "socialtap",
        "freeapi",
    ]
    calls: list[str] = []

    def handler(call):
        calls.append(call["url"])
        assert call["url"] == TRANSCRIBEYOUTUBE_URL
        return _json_response(
            200,
            {
                "ok": True,
                "selectedLang": "en",
                "isAutoGenerated": True,
                "transcript": [{"text": "quota order", "start": 0, "dur": 1}],
            },
        )

    router = FreeCaptionRouter(
        data_dir,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=clock,
        order_by_remaining=True,
        wait_for_minute=False,
    )
    result = router.try_video("vidQuota01", lang="en", duration=120)
    assert result["status"] == "ok"
    assert result["source"] == "transcribeyoutube"
    assert len(calls) == 1


def test_router_quota_order_skips_minute_limited_source_without_waiting(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidQuota02"}])
    state = _seed_state(
        {"socialtap": 20, "powerfetch": 40, "transcribeyoutube": 10, "freeapi": 9}
    )
    state["sources"]["transcribeyoutube"]["counters"] = {"minute": 5, "hour": 5, "day": 10}
    state_path(data_dir).write_text(json.dumps(state), encoding="utf-8")
    clock = Clock(T0)
    sleeps: list[float] = []
    calls: list[str] = []

    def handler(call):
        calls.append(call["url"])
        assert call["url"] == POWERFETCH_MCP_URL
        return _powerfetch_text(
            "language: en, heard by a machine\ntranscript: [00:00] from powerfetch\n\n"
            "This is part 1 of 1."
        )

    router = FreeCaptionRouter(
        data_dir,
        transport=FakeHTTP(handler),
        sleep=sleeps.append,
        now_fn=clock,
        order_by_remaining=True,
        wait_for_minute=False,
    )
    result = router.try_video("vidQuota02", lang="en", duration=120)
    assert result["status"] == "ok"
    assert result["source"] == "powerfetch"
    assert calls == [POWERFETCH_MCP_URL]
    assert sleeps == []
    assert result["attempts"][0]["source"] == "transcribeyoutube"
    assert result["attempts"][0]["status"] == "limited"


def test_store_caption_transcript_removes_stale_whisper_part(tmp_path: Path):
    data_dir = _make_data_dir(tmp_path, [{"video_id": "vidPart001"}])
    part = data_dir / "whisper_parts" / "vidPart001.json"
    part.parent.mkdir(parents=True, exist_ok=True)
    part.write_text('{"next_start_seconds": 70}', encoding="utf-8")
    clock = Clock(T0)

    def handler(call):
        assert call["url"].startswith(f"{SOCIALTAP_BASE_URL}/v1/youtube/transcript?")
        return _json_response(
            200,
            {
                "data": {
                    "platform": "youtube",
                    "id": "vidPart001",
                    "language": "en",
                    "is_auto_generated": True,
                    "text": "covered by socialtap",
                    "segments": [{"start_ms": 0, "end_ms": 1000, "text": "covered"}],
                }
            },
        )

    result = drain_whisper_queue(
        data_dir,
        limit=1,
        execute=True,
        transport=FakeHTTP(handler),
        sleep=lambda _s: None,
        now_fn=clock,
    )
    assert result["status"] == "ok"
    assert result["videos_transcribed"] == 1
    assert not part.exists()
