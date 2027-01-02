"""Whisper throughput settings, clipping, audio-time batching and canceled-run persistence."""

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from youtube import runner as runner_mod
from youtube import whisper as whisper_mod
from youtube.catalog import catalog_path, load_catalog, save_catalog
from youtube.channels import Channel
from youtube.manifest import save_uploads_cache
from youtube.report import build_whisper_queue
from youtube.storage import load_all_transcripts, upsert_transcript

CHANNEL = Channel(id="UCtest", name="Test Channel", handle="@test", lang="en")


def _row(
    video_id,
    *,
    duration=300,
    status="pending",
    route="whisper",
    published="2026-12-20T00:00:00Z",
    reason="captions_blocked",
):
    return {
        "video_id": video_id,
        "channel_id": CHANNEL.id,
        "channel_name": CHANNEL.name,
        "title": f"Video {video_id}",
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "published_at": published,
        "duration": duration,
        "transcript_status": status,
        "transcript_reason": reason,
        "route": route,
    }


def _channels_file(tmp_path):
    path = tmp_path / "channels.yaml"
    path.write_text(
        "channels:\n"
        "  - id: UCtest\n"
        "    name: Test Channel\n"
        "    handle: '@test'\n"
        "    lang: en\n",
        encoding="utf-8",
    )
    return path


class _FakeClient:
    def __init__(self):
        self.downloads = []

    def sleep_between_videos(self):
        pass

    def sleep_short(self):
        pass

    def download_audio(self, video_id, workdir):
        self.downloads.append(video_id)
        path = Path(workdir) / f"{video_id}.mp3"
        path.write_bytes(b"ID3fakeaudio")
        return path

    def list_uploads(self, channel_id, limit=500):  # pragma: no cover - cache is seeded
        raise AssertionError("list_uploads should not be called")


def _fake_result(text="hello from audio", *, partial=False, transcribed_seconds=300.0, language="en"):
    return {
        "text": text,
        "segments": [{"start": 0.0, "end": 2.0, "text": text}],
        "language": language,
        "partial": partial,
        "transcribed_seconds": transcribed_seconds,
    }


def _setup_backfill(tmp_path, monkeypatch, rows):
    channels_file = _channels_file(tmp_path)
    save_catalog(catalog_path(tmp_path), rows)
    save_uploads_cache(tmp_path, CHANNEL.id, CHANNEL.name, [{"video_id": row["video_id"]} for row in rows], limit=500)
    client = _FakeClient()
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: client)
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    return channels_file, client


def _run(tmp_path, channels_file, **kwargs):
    params = dict(
        data_dir=tmp_path,
        channels_file=channels_file,
        channel_spec="all",
        months=12,
        max_transcripts=100,
        source="whisper",
        whisper=True,
        whisper_max=0,
        whisper_max_audio_minutes=90.0,
        whisper_max_wall_minutes=0.0,
        whisper_realtime_factor=0.0,
        webdl_max_requests=0,
        proxy_max_tries=0,
        apify_max_runs=0,
        supadata_max_credits=0,
        tubealfred_max_credits=0,
        resume=True,
        log=lambda message: None,
    )
    params.update(kwargs)
    return runner_mod.run_backfill(**params)


# ------------------------------------------------------------------ decode defaults


def test_get_model_passes_cpu_threads_and_single_worker(monkeypatch):
    created = {}

    class FakeWhisperModel:
        def __init__(self, model_name, **kwargs):
            created["model_name"] = model_name
            created["kwargs"] = kwargs

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=FakeWhisperModel))
    monkeypatch.setattr(whisper_mod, "_MODEL_CACHE", {})
    whisper_mod.get_model("small", "int8")
    assert created["model_name"] == "small"
    assert created["kwargs"]["device"] == "cpu"
    assert created["kwargs"]["compute_type"] == "int8"
    assert created["kwargs"]["cpu_threads"] == max(1, os.cpu_count() or 1)
    assert created["kwargs"]["num_workers"] == 1


def test_transcribe_audio_uses_fast_decode_defaults(tmp_path, monkeypatch):
    calls = {}

    class Info:
        language = "en"
        duration = 12.5

    class Segment:
        start = 0.0
        end = 2.5
        text = " hello world "

    class Model:
        def transcribe(self, path, **kwargs):
            calls["transcribe_kwargs"] = kwargs
            return iter([Segment()]), Info()

    def fake_extract(audio_path, wav_path, *, max_seconds=None):
        calls["max_seconds"] = max_seconds
        Path(wav_path).write_text("x", encoding="utf-8")
        return Path(wav_path)

    def fake_get_model(model_name=None, compute_type=None, cpu_threads=None):
        calls["get_model"] = (model_name, compute_type, cpu_threads)
        return Model()

    monkeypatch.setattr(whisper_mod, "extract_wav", fake_extract)
    monkeypatch.setattr(whisper_mod, "get_model", fake_get_model)
    result = whisper_mod.transcribe_audio("audio.mp3", tmp_path, language_hint="en", channel_lang="en")
    kwargs = calls["transcribe_kwargs"]
    assert kwargs["vad_filter"] is True
    assert kwargs["beam_size"] == 1
    assert kwargs["condition_on_previous_text"] is False
    assert kwargs["no_speech_threshold"] == pytest.approx(0.5)
    assert calls["max_seconds"] is None
    assert result["text"] == "hello world"
    assert result["partial"] is False
    assert result["transcribed_seconds"] == pytest.approx(12.5)


def test_transcribe_audio_clips_long_audio_and_marks_partial(tmp_path, monkeypatch):
    calls = {}

    class Info:
        language = "en"
        duration = 2700.0

    class Model:
        def transcribe(self, path, **kwargs):
            calls["kwargs"] = kwargs
            return iter([]), Info()

    def fake_extract(audio_path, wav_path, *, max_seconds=None):
        calls["max_seconds"] = max_seconds
        Path(wav_path).write_text("x", encoding="utf-8")
        return Path(wav_path)

    monkeypatch.setattr(whisper_mod, "extract_wav", fake_extract)
    monkeypatch.setattr(whisper_mod, "get_model", lambda *args, **kwargs: Model())
    result = whisper_mod.transcribe_audio("long.mp3", tmp_path, max_seconds=2700)
    assert calls["max_seconds"] == 2700
    assert calls["kwargs"]["vad_filter"] is True
    assert result["partial"] is True
    assert result["transcribed_seconds"] == pytest.approx(2700.0)


def test_extract_wav_passes_max_seconds_to_ffmpeg(tmp_path, monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        Path(cmd[-1]).write_text("x", encoding="utf-8")
        return SimpleNamespace(returncode=0, stderr="")

    monkeypatch.setattr(whisper_mod, "resolve_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(whisper_mod.subprocess, "run", fake_run)
    whisper_mod.extract_wav("in.mp3", tmp_path / "out.wav", max_seconds=2700)
    cmd = seen["cmd"]
    assert cmd[cmd.index("-t") + 1] == "2700.000"
    assert cmd[-1] == str(tmp_path / "out.wav")


# ------------------------------------------------------------------ batch/cancel/resume


def test_canceled_run_keeps_catalog_and_queue_progress(tmp_path, monkeypatch):
    rows = [
        _row("vidLong", duration=3000, published="2026-12-21T00:00:00Z"),
        _row("vidShort", duration=60, published="2026-12-20T00:00:00Z"),
    ]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    calls = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        calls.append((Path(audio_path).stem, kwargs.get("max_seconds")))
        if len(calls) == 1:
            return _fake_result("short transcript", transcribed_seconds=60.0)
        raise KeyboardInterrupt("job canceled")

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    with pytest.raises(KeyboardInterrupt):
        _run(tmp_path, channels_file)

    # Shortest first; job was canceled while the second video was being transcribed.
    assert calls[0][0] == "vidShort" and calls[0][1] is None
    assert calls[1][0] == "vidLong" and calls[1][1] is None

    on_disk = load_catalog(catalog_path(tmp_path))
    assert on_disk["vidShort"]["transcript_status"] == "ok"
    assert on_disk["vidShort"]["transcript_source"] == "whisper"
    assert on_disk["vidLong"]["transcript_status"] == "pending"

    transcripts = load_all_transcripts(tmp_path)
    assert [row["video_id"] for row in transcripts] == ["vidShort"]
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert [item["video_id"] for item in queue["items"]] == ["vidLong"]


def test_whisper_batch_by_audio_time_and_resume(tmp_path, monkeypatch):
    rows = [
        _row("vid1", duration=60),
        _row("vid2", duration=60),
        _row("vid3", duration=60),
    ]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    calls = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        stem = Path(audio_path).stem
        calls.append(stem)
        return _fake_result(f"text {stem}", transcribed_seconds=60.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    summary, exit_code = _run(tmp_path, channels_file, whisper_max_audio_minutes=2.0)
    assert exit_code == 0
    assert summary["whisper_batch"]["videos_done"] == 2
    assert summary["whisper_batch"]["audio_minutes"] == 2.0
    assert summary["whisper_batch"]["remaining"] == 1
    assert summary["whisper_batch"]["chars_written"] == sum(len(f"text {vid}") for vid in calls)
    assert [row["video_id"] for row in load_all_transcripts(tmp_path)] == ["vid1", "vid2"]
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert [item["video_id"] for item in queue["items"]] == ["vid3"]

    # Resume: catalog says vid1/vid2 are done, so the next batch only transcribes vid3.
    calls.clear()
    summary2, exit_code2 = _run(tmp_path, channels_file, whisper_max_audio_minutes=90.0, resume=True)
    assert exit_code2 == 0
    assert calls == ["vid3"]
    assert summary2["whisper_batch"]["videos_done"] == 1
    assert summary2["whisper_batch"]["remaining"] == 0
    queue2 = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert queue2["items"] == []
    assert build_whisper_queue(load_catalog(catalog_path(tmp_path)))["totals"]["videos"] == 0


def test_wall_window_cap_sizes_batch_from_measured_rtf_and_resumes(tmp_path, monkeypatch):
    from youtube.report import whisper_plan_realtime_factor

    assert whisper_plan_realtime_factor({"realtime_factor": 0.5}) == 0.5
    assert whisper_plan_realtime_factor({}, override=0.25) == 0.25
    rows = [_row(f"vid{i}", duration=120) for i in range(5)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    (tmp_path / "whisper_status.json").write_text(json.dumps({"realtime_factor": 0.5}), encoding="utf-8")
    clock = {"now": 1000.0}
    monkeypatch.setattr(runner_mod.time, "monotonic", lambda: clock["now"])
    calls: list[str] = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        stem = Path(audio_path).stem
        calls.append(stem)
        clock["now"] += 60.0  # 120 s audio at 0.5 rtf uses 60 s wall
        return _fake_result(f"text {stem}", transcribed_seconds=120.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    # 3 min wall window / 0.5 realtime factor = 6 audio min = three 2-min rows.
    summary, exit_code = _run(
        tmp_path, channels_file, whisper_max_wall_minutes=3.0, whisper_max_audio_minutes=90.0, resume=True
    )
    assert exit_code == 0
    assert calls == ["vid0", "vid1", "vid2"]
    batch = summary["whisper_batch"]
    assert batch["max_wall_minutes"] == 3.0
    assert batch["realtime_factor_used"] == 0.5
    assert batch["planned_audio_minutes"] == 6.0
    assert batch["predicted_wall_minutes"] == 3.0
    assert batch["videos_done"] == 3
    assert batch["remaining"] == 2
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["max_wall_minutes"] == 3.0
    assert status["realtime_factor_used"] == 0.5
    assert status["planned_audio_minutes"] == 6.0

    # Resume: the next batch picks up the two remaining rows.
    calls.clear()
    summary2, exit_code2 = _run(tmp_path, channels_file, whisper_max_wall_minutes=3.0, resume=True)
    assert exit_code2 == 0
    assert calls == ["vid3", "vid4"]
    assert summary2["whisper_batch"]["remaining"] == 0


def test_wall_window_extends_batch_when_observed_speed_beats_stored_rtf(tmp_path, monkeypatch):
    rows = [_row(f"vid{i}", duration=60) for i in range(5)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    # Stored planning factor makes the first plan only 3 rows for 3 min wall.
    (tmp_path / "whisper_status.json").write_text(json.dumps({"realtime_factor": 1.0}), encoding="utf-8")
    clock = {"now": 1000.0}
    monkeypatch.setattr(runner_mod.time, "monotonic", lambda: clock["now"])
    calls: list[str] = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        stem = Path(audio_path).stem
        calls.append(stem)
        clock["now"] += 10.0  # measured 0.167x: much faster than stored 1.0x
        return _fake_result(f"text {stem}", transcribed_seconds=60.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    summary, exit_code = _run(
        tmp_path, channels_file, whisper_max_wall_minutes=3.0, whisper_max_audio_minutes=90.0, resume=True
    )
    assert exit_code == 0
    assert calls == ["vid0", "vid1", "vid2", "vid3", "vid4"]
    batch = summary["whisper_batch"]
    assert batch["videos_done"] == 5
    assert batch["remaining"] == 0
    assert batch["planned_audio_minutes"] == 5.0
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["videos_done"] == 5
    assert status["planned_audio_minutes"] == 5.0


def test_batch_continues_past_permanent_video_failures_without_tripping_audio_guard(tmp_path, monkeypatch):
    import youtube.proxy_pool as proxy_mod

    rows = [_row(f"vidPerm{i}", duration=60) for i in range(4)]
    channels_file, _client = _setup_backfill(tmp_path, monkeypatch, rows)
    monkeypatch.setenv("YOUTUBE_MIHOMO_PROXY", "http://127.0.0.1:7890")
    calls: list[str] = []

    def fake_run(proxy, video_id, workdir, **kwargs):
        calls.append(video_id)
        if video_id != "vidPerm3":
            raise proxy_mod.ProxyPoolError(
                "members_only", "Join this channel to get access to members-only content"
            )
        path = Path(workdir) / f"{video_id}.m4a"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x00\x00\x00\x20ftypM4A " + b"\x00" * (200 * 1024))
        return path

    monkeypatch.setattr(proxy_mod, "_run_ytdlp_proxy", fake_run)
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: _fake_result("survived", transcribed_seconds=60.0),
    )
    summary, exit_code = _run(
        tmp_path,
        channels_file,
        proxy_max_tries=1,
        proxy_pool_size=1,
        whisper_max_audio_minutes=0,
    )
    assert exit_code == 0
    assert calls == ["vidPerm0", "vidPerm1", "vidPerm2", "vidPerm3"]
    assert summary["whisper_batch"]["videos_done"] == 1
    assert summary["status"] == "ok"
    assert summary["whisper_batch"]["failures_by_reason"] == {"members_only": 3}


def test_batch_fills_window_with_whole_video_instead_of_chunking_long_row(tmp_path, monkeypatch):
    rows = [
        _row("vidShort1", duration=60, published="2026-12-18T00:00:00Z"),
        _row("vidLong", duration=600, published="2026-12-19T00:00:00Z"),
        _row("vidShort2", duration=60, published="2026-12-20T00:00:00Z"),
    ]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    (tmp_path / "whisper_status.json").write_text(json.dumps({"realtime_factor": 0.5}), encoding="utf-8")
    clock = {"now": 1000.0}
    monkeypatch.setattr(runner_mod.time, "monotonic", lambda: clock["now"])
    calls: list[str] = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        stem = Path(audio_path).stem
        calls.append(stem)
        clock["now"] += 30.0
        return _fake_result(f"text {stem}", transcribed_seconds=60.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    summary, exit_code = _run(
        tmp_path, channels_file, whisper_max_wall_minutes=2.0, whisper_max_audio_minutes=90.0, resume=True
    )
    assert exit_code == 0
    assert calls[:2] == ["vidShort1", "vidShort2"]
    batch = summary["whisper_batch"]
    assert batch["videos_done"] == 2
    assert batch["partial_chunks"] == 1
    on_disk = load_catalog(catalog_path(tmp_path))
    assert on_disk["vidLong"]["transcript_status"] == "pending"


def test_whisper_batch_reports_download_and_whisper_stage_seconds(tmp_path, monkeypatch):
    rows = [_row("vidTime", duration=60)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    clock = {"now": 1000.0}
    monkeypatch.setattr(runner_mod.time, "monotonic", lambda: clock["now"])
    original_download = client.download_audio

    def slow_download(video_id, workdir):
        clock["now"] += 1.5
        return original_download(video_id, workdir)

    client.download_audio = slow_download

    def fake_transcribe(audio_path, workdir, **kwargs):
        clock["now"] += 2.0
        return _fake_result("timed text", transcribed_seconds=60.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    summary, exit_code = _run(tmp_path, channels_file)
    assert exit_code == 0
    batch = summary["whisper_batch"]
    assert batch["audio_download_seconds"] == pytest.approx(1.5)
    assert batch["whisper_seconds"] == pytest.approx(2.0)
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["audio_download_seconds"] == pytest.approx(1.5)
    assert status["whisper_seconds"] == pytest.approx(2.0)


def test_small_wall_window_splits_row_into_chunks_and_resumes(tmp_path, monkeypatch):
    rows = [_row("vid1", duration=180)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    (tmp_path / "whisper_status.json").write_text(json.dumps({"realtime_factor": 0.5}), encoding="utf-8")
    calls: list[tuple[float, float | None]] = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        start = float(kwargs.get("start_seconds", 0.0) or 0.0)
        limit = kwargs.get("max_seconds")
        calls.append((start, limit))
        chunk = min(180.0 - start, float(limit)) if limit is not None else 180.0 - start
        text = f"chunk {int(start)}"
        return {
            "text": text,
            "segments": [{"start": start, "end": start + chunk, "text": text}],
            "language": "en",
            "partial": limit is not None,
            "chunk_seconds": chunk,
            "transcribed_seconds": start + chunk,
        }

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)

    # 1 min wall / 0.5 rtf = 120 audio s, minus 30 s download reserve = 60 s chunk.
    summary, exit_code = _run(tmp_path, channels_file, whisper_max_wall_minutes=1.0, resume=True)
    assert exit_code == 0
    assert len(calls) == 1
    assert calls[0][0] == 0.0 and calls[0][1] == pytest.approx(60.0, abs=0.05)
    batch = summary["whisper_batch"]
    assert batch["videos_done"] == 0
    assert batch["partial_chunks"] == 1
    assert batch["audio_minutes"] == 1.0
    assert batch["remaining"] == 1
    part = json.loads((tmp_path / "whisper_parts" / "vid1.json").read_text(encoding="utf-8"))
    assert part["next_start_seconds"] == pytest.approx(60.0, abs=0.05)
    assert len(part["segments"]) == 1
    assert load_all_transcripts(tmp_path) == []

    # The audio stays cached; the next run continues from 60 s and finishes.
    client.downloads.clear()
    summary2, exit_code2 = _run(tmp_path, channels_file, whisper_max_wall_minutes=1.0, resume=True)
    assert exit_code2 == 0
    assert len(calls) == 2
    assert calls[1][0] == pytest.approx(60.0, abs=0.05)
    assert calls[1][1] == pytest.approx(120.0, abs=0.05)
    assert summary2["whisper_batch"]["videos_done"] == 1
    assert summary2["whisper_batch"]["remaining"] == 0
    assert client.downloads == []
    assert not (tmp_path / "whisper_parts" / "vid1.json").exists()
    transcripts = load_all_transcripts(tmp_path)
    assert len(transcripts) == 1
    assert transcripts[0]["transcribed_seconds"] == pytest.approx(180.0)
    assert len(transcripts[0]["segments"]) == 2
    assert transcripts[0]["text"].startswith("chunk 0 chunk 5")


def test_wall_guard_stops_before_next_row_when_window_is_used(tmp_path, monkeypatch):
    rows = [_row(f"vid{i}", duration=120) for i in range(3)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    (tmp_path / "whisper_status.json").write_text(json.dumps({"realtime_factor": 0.5}), encoding="utf-8")
    clock = {"now": 1000.0}
    monkeypatch.setattr(runner_mod.time, "monotonic", lambda: clock["now"])
    calls: list[str] = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        stem = Path(audio_path).stem
        calls.append(stem)
        clock["now"] += 170.0
        return _fake_result(f"text {stem}", transcribed_seconds=120.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)
    summary, exit_code = _run(tmp_path, channels_file, whisper_max_wall_minutes=3.0, resume=True)
    assert exit_code == 0
    assert calls == ["vid0"]
    batch = summary["whisper_batch"]
    assert batch["videos_done"] == 1
    assert batch["wall_cap_stopped"] is True
    assert batch["remaining"] == 2


def test_github_actions_wall_window_clamped_to_job_limit_with_margin(tmp_path, monkeypatch):
    from youtube.report import whisper_job_wall_budget_seconds

    assert whisper_job_wall_budget_seconds() == 18000.0
    rows = [_row("vid1", duration=60)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    (tmp_path / "whisper_status.json").write_text(json.dumps({"realtime_factor": 0.5}), encoding="utf-8")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: _fake_result(transcribed_seconds=60.0),
    )
    summary, exit_code = _run(tmp_path, channels_file, whisper_max_wall_minutes=999.0, resume=True)
    assert exit_code == 0
    assert summary["whisper_batch"]["max_wall_minutes"] == 300.0
    assert summary["whisper_batch"]["videos_done"] == 1
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["max_wall_minutes"] == 300.0


def test_saved_audio_cache_batch_reports_cache_route(tmp_path, monkeypatch):
    rows = [_row("vidCached", duration=60)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    cached = tmp_path / "audio_cache" / "vidCached" / "vidCached.m4a"
    cached.parent.mkdir(parents=True)
    cached.write_bytes(b"cached audio")
    seen = []

    def fake_transcribe(audio_path, workdir, **kwargs):
        seen.append(Path(audio_path).name)
        return _fake_result("cached text", transcribed_seconds=60.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)
    summary, exit_code = _run(tmp_path, channels_file)
    assert exit_code == 0
    assert seen == ["vidCached.m4a"]
    assert client.downloads == []
    assert summary["whisper_batch"]["videos_done"] == 1
    assert summary["whisper_batch"]["route_used"] == "cache"
    assert summary["totals"]["cache_transcripts"] == 1
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["route_used"] == "cache"
    assert not cached.exists()  # deleted after a successful transcript
    transcript = load_all_transcripts(tmp_path)[0]
    assert transcript["transcript_reason"] == "generated_from_audio"


def test_long_video_is_clipped_to_45_minutes_with_partial_fields(tmp_path, monkeypatch):
    rows = [_row("vidVeryLong", duration=4 * 60 * 60)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    seen = {}

    def fake_transcribe(audio_path, workdir, **kwargs):
        seen["max_seconds"] = kwargs.get("max_seconds")
        return _fake_result("partial text", partial=True, transcribed_seconds=2700.0)

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)
    summary, exit_code = _run(tmp_path, channels_file)
    assert exit_code == 0
    assert seen["max_seconds"] == 2700.0
    transcripts = load_all_transcripts(tmp_path)
    assert len(transcripts) == 1
    assert transcripts[0]["partial"] is True
    assert transcripts[0]["transcribed_seconds"] == pytest.approx(2700.0)
    assert summary["whisper_batch"]["partial_transcripts"] == 1
    assert summary["whisper_batch"]["audio_minutes"] == pytest.approx(45.0)
    on_disk = load_catalog(catalog_path(tmp_path))
    assert on_disk["vidVeryLong"]["transcript_status"] == "ok"


# ------------------------------------------------------------------ drain guards, status, schedule


def test_empty_queue_skip_guard_is_quiet(tmp_path, monkeypatch):
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, [])
    summary, exit_code = _run(tmp_path, channels_file, resume=True)
    assert exit_code == 0
    assert summary["status"] == "skipped"
    assert summary["skip_reason"] == "queue_empty"
    assert summary["whisper_batch"]["videos_done"] == 0
    assert client.downloads == []
    # A quiet skip must not create a status/queue commit or touch transcripts.
    assert not (tmp_path / "whisper_status.json").exists()
    assert not (tmp_path / "whisper_queue.json").exists()
    assert load_all_transcripts(tmp_path) == []


def test_resume_with_nothing_pending_skips_quietly(tmp_path, monkeypatch):
    rows = [_row("vidDone", duration=120)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    # Stale catalog row: transcript already exists in the transcript index.
    upsert_transcript(
        tmp_path,
        {
            "video_id": "vidDone",
            "channel_id": CHANNEL.id,
            "channel_name": CHANNEL.name,
            "title": "Video vidDone",
            "published_at": "2026-12-20T00:00:00Z",
            "duration": 120,
            "url": "https://www.youtube.com/watch?v=vidDone",
            "transcript_source": "whisper",
            "language": "en",
            "text": "already done",
            "segments": [{"start": 0.0, "end": 1.0, "text": "already done"}],
        },
    )
    summary, exit_code = _run(tmp_path, channels_file, resume=True)
    assert exit_code == 0
    assert summary["status"] == "skipped"
    assert summary["skip_reason"] == "nothing_pending"
    assert client.downloads == []
    assert not (tmp_path / "whisper_status.json").exists()


class _FakeWebdlBudget:
    def __init__(self, spent, *, cap=500, max_requests=439):
        self.monthly_cap = cap
        self.month_spent = spent
        self.month_remaining = max(0, cap - spent)
        self.max_requests = max_requests
        self.run_requests = 0
        self.finished = False

    def finish(self):
        self.finished = True
        return {"enabled": True, "monthly_cap": self.monthly_cap, "requests_this_month": self.month_spent}


def test_ledger_guard_skips_batch_when_next_batch_would_cross_cap_with_margin(tmp_path, monkeypatch):
    rows = [_row(f"vid{i}", duration=60) for i in range(6)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    fake_budget = _FakeWebdlBudget(spent=480)  # 6 planned + 20 margin = 506 > 500
    monkeypatch.setattr(
        runner_mod,
        "_setup_webdl",
        lambda *args, **kwargs: (None, fake_budget, {"enabled": True, "monthly_cap": 500}),
    )
    calls = []
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: calls.append(audio_path) or _fake_result(),
    )

    summary, exit_code = _run(
        tmp_path, channels_file, webdl_max_requests=439, webdl_monthly_cap=500
    )
    assert exit_code == 0
    assert summary["status"] == "skipped"
    assert "monthly_cap_margin" in summary["skip_reason"]
    assert calls == []
    assert client.downloads == []
    assert load_all_transcripts(tmp_path) == []
    assert not fake_budget.finished  # no requests, ledger not touched
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "skipped"
    assert "monthly_cap_margin" in status["skip_reason"]
    assert status["queue_size"] == 6
    assert status["videos_done"] == 0
    assert status["route_used"] == "none"
    assert "run_id" in status
    on_disk = load_catalog(catalog_path(tmp_path))
    assert all(row["transcript_status"] == "pending" for row in on_disk.values())


def test_ledger_guard_allows_batch_inside_cap_and_margin(tmp_path, monkeypatch):
    rows = [_row("vid1", duration=60), _row("vid2", duration=60)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    monkeypatch.setenv("GITHUB_RUN_ID", "53181508722")
    fake_budget = _FakeWebdlBudget(spent=400)  # 400 + 2 + 20 <= 500
    monkeypatch.setattr(
        runner_mod,
        "_setup_webdl",
        lambda *args, **kwargs: (None, fake_budget, {"enabled": True, "monthly_cap": 500}),
    )
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: _fake_result(transcribed_seconds=60.0),
    )
    summary, exit_code = _run(
        tmp_path, channels_file, webdl_max_requests=439, webdl_monthly_cap=500
    )
    assert exit_code == 0
    assert summary["status"] == "ok"
    assert summary["whisper_batch"]["videos_done"] == 2
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "ok"
    assert status["queue_size"] == 0
    assert status["videos_done"] == 2
    assert status["audio_minutes"] == 2.0
    assert status["route_used"] == "direct"
    assert status["run_id"] == "53181508722"


def test_both_audio_routes_failing_whole_batch_ends_as_skipped(tmp_path, monkeypatch):
    rows = [_row(f"vid{i}", duration=60) for i in range(3)]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    attempts = []

    def failing_download(video_id, workdir):
        attempts.append(video_id)
        return None  # webdl failed and the free proxy fallback found no audio

    client.download_audio = failing_download
    summary, exit_code = _run(tmp_path, channels_file)
    assert exit_code == 0
    assert summary["status"] == "skipped"
    assert summary["skip_reason"].startswith("audio_routes_failed")
    assert summary["whisper_batch"]["videos_done"] == 0
    assert summary["whisper_batch"]["route_used"] == "none"
    # No retry loop: each planned video is tried once, in shortest-first order.
    assert attempts == ["vid0", "vid1", "vid2"]
    assert load_all_transcripts(tmp_path) == []
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "skipped"
    assert status["skip_reason"].startswith("audio_routes_failed")
    assert status["queue_size"] == 3
    assert status["route_used"] == "none"


def test_write_whisper_status_keeps_free_caption_block_and_last_rtf(tmp_path):
    from youtube.report import read_whisper_status, whisper_status_payload, write_whisper_status

    write_whisper_status(
        tmp_path,
        {
            "realtime_factor": 0.42,
            "free_caption_apis": {"queue_before": 195, "queue_after": 192},
        },
    )
    write_whisper_status(
        tmp_path,
        whisper_status_payload(
            {
                "status": "skipped",
                "skip_reason": "audio_routes_failed",
                "whisper_batch": {"realtime_factor": None, "remaining": 192},
            },
            run_id="1",
        ),
    )
    kept = read_whisper_status(tmp_path)
    assert kept["status"] == "skipped"
    assert kept["realtime_factor"] == 0.42
    assert kept["free_caption_apis"] == {"queue_before": 195, "queue_after": 192}
    write_whisper_status(
        tmp_path,
        whisper_status_payload(
            {
                "status": "ok",
                "whisper_batch": {
                    "realtime_factor": 0.2,
                    "remaining": 190,
                    "failures_by_reason": {"audio_unavailable": 2},
                },
            },
            run_id="2",
        ),
    )
    latest = read_whisper_status(tmp_path)
    assert latest["realtime_factor"] == 0.2
    assert latest["failures_by_reason"] == {"audio_unavailable": 2}
    assert latest["free_caption_apis"] == {"queue_before": 195, "queue_after": 192}


def test_whisper_backfill_reports_mihomo_route_from_env(tmp_path, monkeypatch):
    import youtube.proxy_pool as proxy_mod

    rows = [_row("vidMihomo", duration=60)]
    channels_file, _client = _setup_backfill(tmp_path, monkeypatch, rows)
    monkeypatch.setenv("YOUTUBE_MIHOMO_PROXY", "http://127.0.0.1:7890")
    attempted: list[str] = []

    def fake_run(proxy, video_id, workdir, **kwargs):
        attempted.append(proxy)
        path = Path(workdir) / f"{video_id}.m4a"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\x00\x00\x00\x20ftypM4A " + b"\x00" * (200 * 1024))
        return path

    monkeypatch.setattr(proxy_mod, "_run_ytdlp_proxy", fake_run)
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: _fake_result("mihomo text", transcribed_seconds=60.0),
    )
    messages: list[str] = []
    summary, exit_code = _run(
        tmp_path,
        channels_file,
        proxy_max_tries=1,
        proxy_pool_size=1,
        whisper_max_audio_minutes=0,
        log=messages.append,
    )
    assert exit_code == 0
    assert attempted == ["http://127.0.0.1:7890"]
    assert summary["whisper_batch"]["route_used"] == "mihomo"
    assert summary["totals"]["mihomo_transcripts"] == 1
    assert summary["totals"]["proxy_transcripts"] == 0
    assert any("whisper:mihomo" in message for message in messages)
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["route_used"] == "mihomo"


def test_whisper_source_disables_paid_webdl_audio(tmp_path):
    client, budget, info = runner_mod._setup_webdl(
        tmp_path,
        source="whisper",
        max_requests=25,
        monthly_cap=500,
        api_key="test-key",
        log=lambda message: None,
    )
    assert client is None and budget is None
    assert info["enabled"] is False
    assert "proxy audio route only" in info["disabled_reason"]


def test_backfill_workflow_has_4_hourly_schedule_and_single_job_concurrency():
    import yaml

    root = Path(__file__).resolve().parents[2]
    data = yaml.safe_load((root / ".github/workflows/youtube-backfill.yml").read_text(encoding="utf-8"))
    triggers = data.get("on", data.get(True))
    assert isinstance(triggers, dict)
    crons = [item["cron"] for item in triggers["schedule"]]
    assert "17 */4 * * *" in crons
    assert data["concurrency"]["group"] == "youtube-pipeline"
    assert data["concurrency"]["cancel-in-progress"] is False
    # The non-whisper backfill job stays single; scheduled whisper runs use the
    # prepare + 8-way matrix + finalize shard jobs tested in test_whisper_shards.py.
    assert {"backfill", "prepare", "whisper-shard", "finalize"} <= set(data["jobs"])
    steps = data["jobs"]["backfill"]["steps"]
    run_step = next(step for step in steps if step.get("id") == "run")
    script = run_step["run"]
    assert "--whisper-max-audio-minutes" in script
    assert "--whisper-max-wall-minutes" in script
    assert "github.event_name == 'schedule'" in script
    assert "schedule' && '0'" in script
    assert "schedule' && '300'" in script
    assert "--webdl-max-requests" in script and "'439'" not in script
    assert "inputs.source == 'whisper'" in script
    assert "--webdl-monthly-cap" in script and "'500'" in script
    assert any(step.get("name") == "Restore whisper audio cache (resume after a stop)" for step in steps)
    inputs = triggers["workflow_dispatch"]["inputs"]
    assert "whisper_max_wall_minutes" in inputs
    assert inputs["whisper_max_wall_minutes"]["default"] == "300"
    assert inputs["whisper_max_audio_minutes"]["default"] == "0"
    assert inputs["refresh_listing"]["default"] is False
    assert "inputs.refresh_listing && '--refresh-listing'" in script
    assert "inputs.refresh_listing == 'true'" not in script
    commit_step = next(step for step in steps if step.get("name") == "Commit data changes")
    assert "scripts/youtube/push_data_changes.py" in commit_step["run"]
    assert "--pool-file data/youtube/proxy_pool.json" in commit_step["run"]


def test_ytdlp_base_args_uses_mihomo_proxy():
    from youtube.ytdlp import YtdlpClient

    client = YtdlpClient.__new__(YtdlpClient)
    old = os.environ.pop("YOUTUBE_MIHOMO_PROXY", None)
    try:
        args = client._base_args()
        assert "--proxy" not in args
        os.environ["YOUTUBE_MIHOMO_PROXY"] = "http://127.0.0.1:7890,http://127.0.0.1:17891"
        args = client._base_args()
        assert args[-2:] == ["--proxy", "http://127.0.0.1:7890"]
    finally:
        if old is None:
            os.environ.pop("YOUTUBE_MIHOMO_PROXY", None)
        else:
            os.environ["YOUTUBE_MIHOMO_PROXY"] = old


def test_backfill_workflow_runs_mihomo_route_for_whisper_only():
    import yaml

    root = Path(__file__).resolve().parents[2]
    data = yaml.safe_load((root / ".github/workflows/youtube-backfill.yml").read_text(encoding="utf-8"))
    env = data["env"]
    assert env["MIHOMO_VERSION"] == "v1.19.36"
    assert env["MIHOMO_SHA256"] == "05b3d60ccfd828ce62f5b70e1e24f15b8e4cda312e4795d82775ed3ce0c0ffcf"
    steps = next(iter(data["jobs"].values()))["steps"]
    by_name = {step.get("name"): step for step in steps}

    cache_mihomo = by_name["Cache mihomo binary"]
    assert cache_mihomo["uses"].startswith("actions/cache@")
    assert cache_mihomo["with"]["path"] == "~/.cache/mihomo/mihomo"
    assert "amd64" in cache_mihomo["with"]["key"]
    assert "env.MIHOMO_VERSION" in cache_mihomo["with"]["key"]
    assert "github.event_name == 'schedule'" in cache_mihomo["if"]
    assert "inputs.source == 'whisper'" in cache_mihomo["if"]

    download = by_name["Download pinned mihomo"]
    assert "steps.cache-mihomo.outputs.cache-hit != 'true'" in download["if"]
    assert "inputs.source == 'whisper'" in download["if"]
    assert "MetaCubeX/mihomo/releases/download/${MIHOMO_VERSION}/mihomo-linux-amd64-${MIHOMO_VERSION}.gz" in download["run"]
    assert "sha256sum -c -" in download["run"]
    assert "gzip -dc" in download["run"] and "chmod +x" in download["run"]
    assert "$HOME/.cache/mihomo/mihomo" in download["run"]
    assert "Show mihomo version" in by_name

    health_cache = by_name["Restore mihomo node health cache"]
    assert health_cache["uses"].startswith("actions/cache@")
    assert health_cache["with"]["path"] == "~/.cache/mihomo/health.json"
    assert "restore-keys" in health_cache["with"]

    start = next(step for step in steps if step.get("id") == "mihomo")
    assert "scripts/youtube/mihomo_route.py start" in start["run"]
    assert "--max-nodes 4" in start["run"]
    assert "proxy_url.txt" in start["run"] and "$GITHUB_OUTPUT" in start["run"]
    assert "github.event_name == 'schedule'" in start["if"]
    assert "inputs.source == 'whisper'" in start["if"]
    assert '--ytdlp-bin "$HOME/.cache/yt-dlp/yt-dlp"' in start["run"]

    backfill = next(step for step in steps if step.get("id") == "run")
    assert backfill["env"]["YOUTUBE_MIHOMO_PROXY"] == "${{ steps.mihomo.outputs.proxy_url }}"
    assert "YOUTUBE_MIHOMO_PROXY" not in env
    assert all(
        "YOUTUBE_MIHOMO_PROXY" not in step.get("env", {})
        for step in steps
        if step.get("id") != "run"
    )
    assert "--whisper-max-wall-minutes" in backfill["run"]
    assert "--whisper-max-audio-minutes" in backfill["run"]
    assert "--resume" in backfill["run"]

    finish = by_name["Record mihomo route health and status"]
    assert "always()" in finish["if"]
    assert "scripts/youtube/mihomo_route.py finish" in finish["run"]
    assert "--status-file data/youtube/whisper_status.json" in finish["run"]
    assert "Upload mihomo route summary" in by_name

    stop = by_name["Stop mihomo"]
    assert "always()" in stop["if"]
    assert "scripts/youtube/mihomo_route.py stop" in stop["run"]
    assert steps[-1].get("name") == "Stop mihomo"
    assert "github.event_name == 'schedule'" in stop["if"]
    assert "inputs.source == 'whisper'" in stop["if"]


# ------------------------------------------------------------------ free caption routes before audio
def test_plan_whisper_batch_packs_short_whole_videos_before_chunking_long_row():
    from youtube.report import plan_whisper_batch

    rows = [
        _row("vidLong", duration=600),
        _row("vidShort1", duration=60),
        _row("vidShort2", duration=60),
    ]
    planned, total = plan_whisper_batch(
        rows, budget_seconds=120.0, wall_budget_seconds=0.0, realtime_factor=0.0
    )
    assert [row["video_id"] for row in planned] == ["vidShort1", "vidShort2"]
    assert total == pytest.approx(120.0)


def test_whisper_batch_tries_free_caption_routes_before_audio_and_skips_covered(tmp_path, monkeypatch):
    rows = [
        _row("vidFree1", duration=60, published="2026-12-18T00:00:00Z"),
        _row("vidFree2", duration=60, published="2026-12-19T00:00:00Z"),
        _row("vidAudio3", duration=60, published="2026-12-20T00:00:00Z"),
        _row("vidDone", duration=60, published="2026-12-17T00:00:00Z"),
    ]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    upsert_transcript(
        tmp_path,
        {
            "video_id": "vidDone",
            "channel_id": CHANNEL.id,
            "channel_name": CHANNEL.name,
            "title": "Video vidDone",
            "published_at": "2026-12-17T00:00:00Z",
            "duration": 60,
            "url": "https://www.youtube.com/watch?v=vidDone",
            "transcript_source": "whisper",
            "language": "en",
            "text": "already covered",
            "segments": [{"start": 0.0, "end": 1.0, "text": "already covered"}],
        },
    )
    stale_part = tmp_path / "whisper_parts" / "vidDone.json"
    stale_part.parent.mkdir(parents=True, exist_ok=True)
    stale_part.write_text('{"next_start_seconds": 30}', encoding="utf-8")
    attempts: list[str] = []
    router_kwargs: dict = {}

    class FakeRouter:
        def __init__(self, data_dir, **kwargs):
            router_kwargs.update(kwargs)

        def try_video(self, video_id, *, lang="en", duration=None):
            attempts.append(video_id)
            if video_id == "vidFree1":
                return {
                    "status": "ok",
                    "source": "powerfetch",
                    "text": "free caption text",
                    "segments": [{"start": 0.0, "end": 60.0, "text": "free caption text"}],
                    "language": "en",
                    "transcript_source": "auto",
                    "attempts": [{"source": "powerfetch", "status": "ok"}],
                }
            if video_id == "vidFree2":
                return {
                    "status": "no_transcript",
                    "reason": "no_captions",
                    "attempts": [
                        {"source": "powerfetch", "status": "no_transcript"},
                        {"source": "transcribeyoutube", "status": "no_transcript"},
                    ],
                }
            return {
                "status": "failed",
                "error": "temporary failure",
                "attempts": [
                    {"source": "powerfetch", "status": "failed", "error": "No answer right now."},
                    {"source": "transcribeyoutube", "status": "failed", "error": "AUTOMATED_ACCESS"},
                ],
            }

    monkeypatch.setattr(runner_mod, "FreeCaptionRouter", FakeRouter)
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: _fake_result(
            f"audio {Path(audio_path).stem}", transcribed_seconds=60.0
        ),
    )
    summary, exit_code = _run(
        tmp_path,
        channels_file,
        free_captions=True,
        whisper_max_audio_minutes=90.0,
        whisper_max_wall_minutes=0.0,
    )
    assert exit_code == 0
    assert router_kwargs["order_by_remaining"] is True
    assert router_kwargs["wait_for_minute"] is True
    assert router_kwargs["wait_for_cooldown"] is True
    assert router_kwargs["max_total_wait_seconds"] == 480.0
    assert router_kwargs["max_single_wait_seconds"] == 120.0
    assert tuple(router_kwargs["sources"]) == ("powerfetch", "transcribeyoutube")
    assert attempts == ["vidFree1", "vidFree2", "vidAudio3"]
    assert client.downloads == ["vidFree2", "vidAudio3"]
    batch = summary["whisper_batch"]
    assert batch["free_caption_transcripts"] == 1
    assert batch["free_caption_attempts"] == 3
    assert batch["free_caption_unavailable"] == 1
    assert batch["free_caption_unavailable_by_reason"] == {"no_captions": 1, "audio_only": 0}
    assert batch["free_caption_by_source"] == {
        "socialtap": 0,
        "powerfetch": 1,
        "transcribeyoutube": 0,
        "freeapi": 0,
    }
    assert batch["videos_done"] == 2
    assert batch["total_transcripts"] == 3
    assert summary["totals"]["free_caption_transcripts"] == 1
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog["vidFree1"]["route"] == "powerfetch"
    assert catalog["vidFree1"]["transcript_status"] == "ok"
    # Free caption routes reported no transcript; the row kept its reason and fell back to audio.
    assert catalog["vidFree2"]["transcript_status"] == "ok"
    assert catalog["vidFree2"]["transcript_source"] == "whisper"
    assert catalog["vidFree2"]["route"] is None
    assert catalog["vidAudio3"]["transcript_status"] == "ok"
    assert batch["skipped_captions_disabled"] == 0
    assert batch["skipped_audio_only"] == 0
    assert stale_part.exists() is False  # stale part removed when a route already covers the row
    by_id = {row["video_id"]: row for row in load_all_transcripts(tmp_path)}
    assert set(by_id) == {"vidDone", "vidFree1", "vidFree2", "vidAudio3"}
    assert by_id["vidFree1"]["text"] == "free caption text"
    assert by_id["vidFree2"]["text"] == "audio vidFree2"
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["free_caption_transcripts"] == 1
    assert status["total_transcripts"] == 3
    assert status["free_caption_unavailable"] == 1


def test_refill_listing_rows_enter_whisper_queue_and_rss_uses_whisper_route(tmp_path: Path, monkeypatch):
    listings = {
        CHANNEL.id: [
            {
                "video_id": "vidListNew",
                "title": "Listing new",
                "duration": 120,
                "url": "https://www.youtube.com/watch?v=vidListNew",
            },
            {
                "video_id": "vidOld",
                "title": "Old",
                "duration": 60,
                "url": "https://www.youtube.com/watch?v=vidOld",
            },
        ]
    }
    catalog = {
        "vidOld": {
            "video_id": "vidOld",
            "channel_id": CHANNEL.id,
            "transcript_status": "ok",
            "route": "captions",
        }
    }
    merged, added = runner_mod._refill_whisper_queue_from_listings(
        [CHANNEL], listings, catalog, log=lambda _m: None
    )
    assert added == 1
    row = merged["vidListNew"]
    assert row["route"] == "whisper"
    assert row["transcript_status"] == "pending"
    assert row["published_at"] is None
    assert row["duration"] == 120
    assert row["title"] == "Listing new"
    assert merged["vidOld"]["transcript_status"] == "ok"

    channels_file = _channels_file(tmp_path)
    save_catalog(catalog_path(tmp_path), [_row("vidOld", duration=60, status="ok")])
    client = _FakeClient()
    client.list_uploads = lambda channel_id, limit=500: listings[CHANNEL.id]
    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: client)
    rss_rows = [
        {
            "video_id": "vidRssNew",
            "channel_id": CHANNEL.id,
            "channel_name": CHANNEL.name,
            "title": "RSS new",
            "published_at": "2026-12-31T00:00:00Z",
            "url": "https://www.youtube.com/watch?v=vidRssNew",
            "description": "",
        }
    ]
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: rss_rows)
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: _fake_result(
            f"audio {Path(audio_path).stem}", transcribed_seconds=120.0
        ),
    )
    summary, exit_code = _run(
        tmp_path,
        channels_file,
        refresh_listing=True,
        free_captions=False,
        whisper_max_audio_minutes=90.0,
        whisper_max_wall_minutes=0.0,
    )
    assert exit_code == 0
    assert summary["listing_refill_new"] == 1
    catalog_after = load_catalog(catalog_path(tmp_path))
    assert catalog_after["vidRssNew"]["published_at"] == "2026-12-31T00:00:00Z"
    assert catalog_after["vidRssNew"]["transcript_status"] == "ok"
    assert catalog_after["vidListNew"]["title"] == "Listing new"
    assert catalog_after["vidListNew"]["transcript_status"] == "ok"
    assert set(client.downloads) == {"vidListNew", "vidRssNew"}
    transcripts = {row["video_id"] for row in load_all_transcripts(tmp_path)}
    assert {"vidListNew", "vidRssNew"} <= transcripts


def test_whisper_keeps_captions_disabled_for_audio_and_skips_audio_only(tmp_path, monkeypatch):
    rows = [
        _row("vidDisabled", duration=600, reason="no_captions"),
        _row("vidAudioOnly", duration=600, reason="audio_only"),
        _row("vidKeep", duration=60, reason="captions_blocked"),
    ]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: _fake_result(
            f"audio {Path(audio_path).stem}",
            transcribed_seconds=600.0 if Path(audio_path).stem == "vidDisabled" else 60.0,
        ),
    )
    summary, exit_code = _run(
        tmp_path,
        channels_file,
        free_captions=False,
        whisper_max_audio_minutes=90.0,
        whisper_max_wall_minutes=0.0,
    )
    assert exit_code == 0
    assert client.downloads == ["vidDisabled", "vidKeep"]
    batch = summary["whisper_batch"]
    assert batch["skipped_captions_disabled"] == 0
    assert batch["skipped_audio_only"] == 1
    catalog = load_catalog(catalog_path(tmp_path))
    assert catalog["vidDisabled"]["transcript_status"] == "ok"
    assert catalog["vidDisabled"]["transcript_source"] == "whisper"
    assert catalog["vidDisabled"]["route"] is None
    assert catalog["vidAudioOnly"]["transcript_status"] == "unavailable"
    assert catalog["vidAudioOnly"]["transcript_reason"] == "audio_only"
    assert catalog["vidAudioOnly"]["route"] is None
    assert catalog["vidKeep"]["transcript_status"] == "ok"
    status = json.loads((tmp_path / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["skipped_captions_disabled"] == 0
    assert status["skipped_audio_only"] == 1
    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    queue_ids = {row["video_id"] for row in queue.get("items", [])}
    assert "vidDisabled" not in queue_ids
    assert "vidAudioOnly" not in queue_ids


def test_whisper_batch_keeps_back_half_for_full_transcripts_and_stops_free_probes(tmp_path, monkeypatch):
    rows = [
        _row("vidLongA", duration=600),
        _row("vidLongB", duration=600),
    ]
    channels_file, client = _setup_backfill(tmp_path, monkeypatch, rows)
    (tmp_path / "whisper_status.json").write_text(json.dumps({"realtime_factor": 0.5}), encoding="utf-8")
    clock = {"now": 1000.0}
    monkeypatch.setattr(runner_mod.time, "monotonic", lambda: clock["now"])
    free_calls: list[str] = []

    class SlowFakeRouter:
        def __init__(self, data_dir, **kwargs):
            pass

        def try_video(self, video_id, *, lang="en", duration=None):
            free_calls.append(video_id)
            clock["now"] += 70.0  # probe consumes more than the first half of the 120 s window
            return {
                "status": "no_transcript",
                "reason": "no_captions",
                "attempts": [{"source": "powerfetch", "status": "no_transcript"}],
            }

    monkeypatch.setattr(runner_mod, "FreeCaptionRouter", SlowFakeRouter)
    monkeypatch.setattr(
        runner_mod,
        "transcribe_audio",
        lambda audio_path, workdir, **kwargs: pytest.fail("back half must not start a partial chunk"),
    )
    summary, exit_code = _run(
        tmp_path,
        channels_file,
        free_captions=True,
        whisper_max_audio_minutes=90.0,
        whisper_max_wall_minutes=2.0,
    )
    assert exit_code == 0
    assert free_calls == ["vidLongA"]
    batch = summary["whisper_batch"]
    assert batch["free_caption_attempts"] == 1
    assert batch["free_caption_seconds"] == pytest.approx(70.0)
    assert batch["videos_done"] == 0
    assert batch["partial_chunks"] == 0
    assert batch["wall_cap_stopped"] is True
    assert client.downloads == []


def test_backfill_workflow_enables_free_captions_for_whisper_runs():
    import yaml

    root = Path(__file__).resolve().parents[2]
    data = yaml.safe_load((root / ".github/workflows/youtube-backfill.yml").read_text(encoding="utf-8"))
    steps = next(iter(data["jobs"].values()))["steps"]
    script = next(step for step in steps if step.get("id") == "run")["run"]
    assert "--free-captions" in script
    assert "inputs.source == 'whisper'" in script
