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
from youtube.storage import load_all_transcripts

CHANNEL = Channel(id="UCtest", name="Test Channel", handle="@test", lang="en")


def _row(video_id, *, duration=300, status="pending", route="whisper", published="2026-12-20T00:00:00Z"):
    return {
        "video_id": video_id,
        "channel_id": CHANNEL.id,
        "channel_name": CHANNEL.name,
        "title": f"Video {video_id}",
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "published_at": published,
        "duration": duration,
        "transcript_status": status,
        "transcript_reason": "no_captions",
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
