"""Offline tests for manual audio intake (scripts/transcribe_audio.py)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from youtube.audio_intake import AudioIntakeError, transcribe_video
from youtube.catalog import catalog_path, load_catalog, save_catalog
from youtube.report import write_whisper_queue
from youtube.storage import TRANSCRIPT_FIELDS, load_all_transcripts, upsert_transcript

ROOT = Path(__file__).resolve().parents[2]

VIDEO_ID = "vidManual01"
CHANNEL_ID = "UCtest"
TEXT = "This is a test transcript from manual audio intake with enough characters for the quality floor. " * 3


def _setup_data(tmp_path: Path, *, duration: int = 60) -> Path:
    data_dir = tmp_path / "youtube"
    data_dir.mkdir()
    (data_dir / "channels.yaml").write_text(
        yaml.safe_dump(
            {
                "channels": [
                    {
                        "id": CHANNEL_ID,
                        "name": "Test Channel",
                        "handle": "@test",
                        "lang": "en",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    save_catalog(
        catalog_path(data_dir),
        [
            {
                "video_id": VIDEO_ID,
                "channel_id": CHANNEL_ID,
                "channel_name": "Test Channel",
                "title": "Manual audio test video",
                "published_at": "2026-12-20T00:00:00Z",
                "duration": duration,
                "url": f"https://www.youtube.com/watch?v={VIDEO_ID}",
                "description": "desc",
                "transcript_status": "pending",
                "transcript_reason": "no_captions",
                "route": "whisper",
            }
        ],
    )
    write_whisper_queue(data_dir, load_catalog(catalog_path(data_dir)))
    (data_dir / "whisper_status.json").write_text(
        json.dumps({"queue_size": 1, "remaining_effective_minutes": 1.0, "status": "ok"}),
        encoding="utf-8",
    )
    return data_dir


def _mp3(tmp_path: Path, name: str = "audio.mp3", size: int = 4096) -> Path:
    path = tmp_path / name
    path.write_bytes(b"ID3" + b"\0" * (size - 3))
    return path


def _fake_transcribe(calls: list[dict], *, text: str = TEXT, language: str = "en", end: float = 5.0):
    def fake(audio_path, workdir, **kwargs):
        calls.append({"audio_path": Path(audio_path), "workdir": Path(workdir), **kwargs})
        return {
            "text": text,
            "segments": [{"start": 0.0, "end": end, "text": text}],
            "language": language,
            "partial": False,
            "transcribed_seconds": end,
        }

    return fake


def _probe(value: float):
    return lambda _path: value


def test_stores_transcript_updates_catalog_queue_manifest_and_deletes_audio(tmp_path):
    data_dir = _setup_data(tmp_path)
    audio = _mp3(tmp_path)
    calls: list[dict] = []
    logs: list[str] = []
    result = transcribe_video(
        VIDEO_ID,
        [audio],
        data_dir=data_dir,
        duration_probe=_probe(60.0),
        transcribe_fn=_fake_transcribe(calls),
        log=logs.append,
        now="2026-12-31T17:00:00Z",
    )

    assert result["status"] == "stored"
    assert result["chars"] == len(TEXT.strip())
    assert result["language"] == "en"
    assert result["model"] == "small"
    assert result["compute_type"] == "int8"
    assert result["queue_before"] == 1
    assert result["queue_after"] == 0
    assert result["transcribed_seconds"] == 60.0
    assert result["partial"] is False
    assert calls[0]["model_name"] == "small"
    assert calls[0]["compute_type"] == "int8"
    assert calls[0]["language_hint"] == "en"
    assert calls[0]["channel_lang"] == "en"

    # Same path and schema as normal intake.
    transcript_file = data_dir / "transcripts" / CHANNEL_ID / "2026-12.jsonl"
    assert Path(result["transcript_path"]) == transcript_file
    rows = load_all_transcripts(data_dir)
    assert len(rows) == 1
    row = rows[0]
    assert set(row) == set(TRANSCRIPT_FIELDS)
    assert row["video_id"] == VIDEO_ID
    assert row["channel_id"] == CHANNEL_ID
    assert row["channel_name"] == "Test Channel"
    assert row["title"] == "Manual audio test video"
    assert row["language"] == "en"
    assert row["transcript_source"] == "whisper"
    assert row["transcript_reason"] == "generated_from_audio"
    assert row["text"] == TEXT.strip()
    assert row["segments"] == [{"start": 0.0, "end": 5.0, "text": TEXT.strip()}]
    assert row["partial"] is False
    assert row["fetched_at"] == "2026-12-31T17:00:00Z"

    catalog = load_catalog(catalog_path(data_dir))
    saved = catalog[VIDEO_ID]
    assert saved["transcript_status"] == "ok"
    assert saved["transcript_source"] == "whisper"
    assert saved["transcript_reason"] == "generated_from_audio"
    assert saved["route"] is None
    assert saved["transcript_error"] is None
    assert saved["language"] == "en"

    queue = json.loads((data_dir / "whisper_queue.json").read_text(encoding="utf-8"))
    assert queue["items"] == []
    assert queue["totals"]["videos"] == 0
    status = json.loads((data_dir / "whisper_status.json").read_text(encoding="utf-8"))
    assert status["queue_size"] == 0
    assert status["remaining_effective_minutes"] == 0.0
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["totals"]["transcripts"] == 1
    assert manifest["totals"]["whisper"] == 1

    # Audio is deleted after the transcript is stored.
    assert not audio.exists()
    assert result["audio_deleted"] == [str(audio)]
    assert any("deleted audio" in line for line in logs)


def test_skip_video_that_already_has_a_transcript(tmp_path):
    data_dir = _setup_data(tmp_path)
    upsert_transcript(
        data_dir,
        {
            "video_id": VIDEO_ID,
            "channel_id": CHANNEL_ID,
            "channel_name": "Test Channel",
            "title": "Manual audio test video",
            "published_at": "2026-12-20T00:00:00Z",
            "duration": 60,
            "url": "",
            "description": "",
            "language": "en",
            "transcript_source": "auto",
            "transcript_reason": None,
            "fetched_at": "2026-12-30T00:00:00Z",
            "text": "existing transcript text",
            "segments": [{"start": 0.0, "end": 1.0, "text": "existing"}],
            "partial": False,
            "transcribed_seconds": None,
        },
    )
    catalog = load_catalog(catalog_path(data_dir))
    catalog[VIDEO_ID]["transcript_status"] = "ok"
    catalog[VIDEO_ID]["transcript_source"] = "auto"
    catalog[VIDEO_ID]["route"] = None
    save_catalog(catalog_path(data_dir), catalog)
    audio = _mp3(tmp_path)
    calls: list[dict] = []
    logs: list[str] = []
    result = transcribe_video(
        VIDEO_ID,
        [audio],
        data_dir=data_dir,
        duration_probe=_probe(60.0),
        transcribe_fn=_fake_transcribe(calls),
        log=logs.append,
    )
    assert result["status"] == "skipped"
    assert result["reason"] == "already_has_transcript"
    assert result["queue_before"] == result["queue_after"] == 0
    assert calls == []
    assert audio.exists()  # no work done, no audio deleted
    rows = load_all_transcripts(data_dir)
    assert len(rows) == 1 and rows[0]["transcript_source"] == "auto"
    assert any("already has a transcript" in line for line in logs)


def test_model_and_language_options_and_cjk_quality(tmp_path):
    data_dir = _setup_data(tmp_path, duration=120)
    audio = _mp3(tmp_path)
    calls: list[dict] = []
    cjk_text = "这是一个用于测试手动音频转录的中文文本内容，包含足够的汉字数量来通过质量检查。" * 2
    fake = _fake_transcribe(calls, text=cjk_text, language="zh-Hans", end=10.0)
    result = transcribe_video(
        VIDEO_ID,
        [audio],
        data_dir=data_dir,
        model_name="base",
        language="zh-Hans",
        duration_probe=_probe(120.0),
        transcribe_fn=fake,
        log=lambda _m: None,
    )
    assert result["status"] == "stored"
    assert result["model"] == "base"
    assert result["language"] == "zh-Hans"
    assert calls[0]["model_name"] == "base"
    assert calls[0]["language_hint"] == "zh-Hans"
    assert calls[0]["channel_lang"] == "zh-Hans"
    row = load_all_transcripts(data_dir)[0]
    assert row["language"] == "zh-Hans"
    assert row["text"] == cjk_text
    assert result["quality"] != "empty"


def test_multiple_parts_join_into_one_transcript_with_offsets(tmp_path):
    data_dir = _setup_data(tmp_path, duration=60)
    part1 = _mp3(tmp_path, "part_00.mp3")
    part2 = _mp3(tmp_path, "part_01.mp3")
    calls: list[dict] = []
    results = [
        {
            "text": "part one text",
            "segments": [{"start": 0.0, "end": 5.0, "text": "part one text"}],
            "language": "en",
            "partial": False,
            "transcribed_seconds": 30.0,
        },
        {
            "text": "part two text",
            "segments": [{"start": 1.0, "end": 4.0, "text": "part two text"}],
            "language": "en",
            "partial": False,
            "transcribed_seconds": 30.0,
        },
    ]

    def fake(audio_path, workdir, **kwargs):
        calls.append({"audio_path": Path(audio_path), **kwargs})
        return results[len(calls) - 1]

    durations = {part1: 30.0, part2: 30.0}
    result = transcribe_video(
        VIDEO_ID,
        [part1, part2],
        data_dir=data_dir,
        duration_probe=lambda path: durations[Path(path)],
        transcribe_fn=fake,
        log=lambda _m: None,
    )
    assert result["status"] == "stored"
    assert result["segments"] == 2
    assert result["transcribed_seconds"] == 60.0
    row = load_all_transcripts(data_dir)[0]
    assert row["text"] == "part one text part two text"
    assert row["segments"] == [
        {"start": 0.0, "end": 5.0, "text": "part one text"},
        {"start": 31.0, "end": 34.0, "text": "part two text"},
    ]
    assert not part1.exists() and not part2.exists()
    assert len(result["audio_deleted"]) == 2


def test_duration_check_rejects_mismatch_and_allow_partial_marks_partial(tmp_path):
    data_dir = _setup_data(tmp_path, duration=300)
    bad = _mp3(tmp_path, "wrong_duration.mp3")
    calls: list[dict] = []
    with pytest.raises(AudioIntakeError, match="does not match catalog"):
        transcribe_video(
            VIDEO_ID,
            [bad],
            data_dir=data_dir,
            duration_probe=_probe(60.0),
            transcribe_fn=_fake_transcribe(calls),
            log=lambda _m: None,
        )
    assert calls == []
    assert bad.exists()
    assert load_catalog(catalog_path(data_dir))[VIDEO_ID]["transcript_status"] == "pending"
    assert len(load_all_transcripts(data_dir)) == 0

    result = transcribe_video(
        VIDEO_ID,
        [bad],
        data_dir=data_dir,
        duration_probe=_probe(60.0),
        allow_partial=True,
        transcribe_fn=_fake_transcribe(calls),
        log=lambda _m: None,
    )
    assert result["status"] == "stored"
    assert result["partial"] is True
    assert result["transcribed_seconds"] == 60.0
    row = load_all_transcripts(data_dir)[0]
    assert row["partial"] is True
    assert not bad.exists()


def test_bad_audio_file_checks_fail_before_transcription(tmp_path):
    data_dir = _setup_data(tmp_path)
    wav = tmp_path / "audio.wav"
    wav.write_bytes(b"RIFF" + b"\0" * 4096)
    with pytest.raises(AudioIntakeError, match="unsupported audio type"):
        transcribe_video(
            VIDEO_ID,
            [wav],
            data_dir=data_dir,
            duration_probe=_probe(60.0),
            transcribe_fn=_fake_transcribe([]),
            log=lambda _m: None,
        )
    bogus = tmp_path / "bogus.mp3"
    bogus.write_bytes(b"not audio at all" * 500)
    with pytest.raises(AudioIntakeError, match="MP3 header"):
        transcribe_video(
            VIDEO_ID,
            [bogus],
            data_dir=data_dir,
            duration_probe=_probe(60.0),
            transcribe_fn=_fake_transcribe([]),
            log=lambda _m: None,
        )
    small = tmp_path / "small.mp3"
    small.write_bytes(b"ID3")
    with pytest.raises(AudioIntakeError, match="file too small"):
        transcribe_video(
            VIDEO_ID,
            [small],
            data_dir=data_dir,
            duration_probe=_probe(60.0),
            transcribe_fn=_fake_transcribe([]),
            log=lambda _m: None,
        )
    m4a_bad = tmp_path / "bad.m4a"
    m4a_bad.write_bytes(b"xxxx" * 1000)
    with pytest.raises(AudioIntakeError, match="ftyp header"):
        transcribe_video(
            VIDEO_ID,
            [m4a_bad],
            data_dir=data_dir,
            duration_probe=_probe(60.0),
            transcribe_fn=_fake_transcribe([]),
            log=lambda _m: None,
        )
    m4a_ok = tmp_path / "ok.m4a"
    m4a_ok.write_bytes(b"\0\0\0\x20ftypM4A " + b"\0" * 4096)
    calls: list[dict] = []
    result = transcribe_video(
        VIDEO_ID,
        [m4a_ok],
        data_dir=data_dir,
        duration_probe=_probe(60.0),
        transcribe_fn=_fake_transcribe(calls),
        log=lambda _m: None,
    )
    assert result["status"] == "stored"


def test_no_speech_leaves_queue_and_catalog_unchanged_and_keeps_audio(tmp_path):
    data_dir = _setup_data(tmp_path)
    audio = _mp3(tmp_path)
    calls: list[dict] = []

    def silent(audio_path, workdir, **kwargs):
        calls.append({"audio_path": Path(audio_path)})
        return {"text": "", "segments": [], "language": "en", "partial": False, "transcribed_seconds": 60.0}

    with pytest.raises(AudioIntakeError, match="no speech"):
        transcribe_video(
            VIDEO_ID,
            [audio],
            data_dir=data_dir,
            duration_probe=_probe(60.0),
            transcribe_fn=silent,
            log=lambda _m: None,
        )
    assert len(calls) == 1
    assert audio.exists()
    assert load_catalog(catalog_path(data_dir))[VIDEO_ID]["transcript_status"] == "pending"
    assert len(load_all_transcripts(data_dir)) == 0
    queue = json.loads((data_dir / "whisper_queue.json").read_text(encoding="utf-8"))
    assert queue["totals"]["videos"] == 1
    assert json.loads((data_dir / "whisper_status.json").read_text(encoding="utf-8"))["queue_size"] == 1


def test_script_cli_requires_audio_and_video_id():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "transcribe_audio.py"), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "--video-id" in proc.stdout
    assert "--audio" in proc.stdout
    assert "--model" in proc.stdout
    assert "--language" in proc.stdout


def test_workflow_has_manual_audio_inputs_and_deletes_audio():
    workflow = (ROOT / ".github" / "workflows" / "youtube-audio-intake.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in workflow
    for key in ("video_id", "audio_url", "language", "model", "allow_partial"):
        assert key in workflow
    assert "scripts/transcribe_audio.py" in workflow
    assert "scripts/youtube/push_data_changes.py" in workflow
    assert "Delete temporary audio" in workflow
    assert "whisper-${{ inputs.model || 'small' }}-${{ runner.os }}-v1" in workflow
