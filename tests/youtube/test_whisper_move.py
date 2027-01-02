"""Tests for moving the promoted backlog + cached no_captions rows to route whisper."""

from __future__ import annotations

import json
from pathlib import Path

from youtube.apify import cache_path
from youtube.catalog import catalog_path, load_catalog, save_catalog
from youtube.constants import PROMOTED_CHANNEL_IDS
from youtube.report import whisper_work_rows
from youtube.storage import upsert_transcript
from youtube.whisper_move import check_drain_pickup, move_blocked_to_whisper

CHANNEL_ID = PROMOTED_CHANNEL_IDS[0]
CHANNEL_NAME = "Promoted Test"


def _row(video_id: str, **overrides):
    row = {
        "video_id": video_id,
        "channel_id": CHANNEL_ID,
        "channel_name": CHANNEL_NAME,
        "title": f"Video {video_id}",
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "published_at": "2026-12-20T00:00:00Z",
        "duration": 300,
        "transcript_status": "pending",
        "transcript_reason": None,
        "route": "captions",
    }
    row.update(overrides)
    return row


def _write_fixture(tmp_path: Path):
    channels = tmp_path / "channels.yaml"
    channels.write_text(
        "channels:\n"
        f"  - id: {CHANNEL_ID}\n"
        f"    name: {CHANNEL_NAME}\n"
        "    handle: '@promoted'\n"
        "    lang: en\n",
        encoding="utf-8",
    )
    rows = [
        _row("b_failed", transcript_status="failed", route="captions", duration=600),
        _row("b_pending", transcript_status="pending", route="captions", duration=300),
        _row("z_unknown", transcript_status="failed", route="captions", duration=None),
        _row("b_queue", transcript_status="pending", route="whisper", duration=100),
        _row("b_ok", transcript_status="ok", route=None, transcript_source="auto", duration=90),
        _row("b_unavail", transcript_status="unavailable", route=None, transcript_reason="no_captions", duration=80),
        _row("c_pending", transcript_status="pending", route="supadata", transcript_reason="no_captions", duration=120),
        _row("c_failed", transcript_status="failed", route="supadata", transcript_reason="no_captions", duration=240),
        _row("c_queue", transcript_status="pending", route="whisper", transcript_reason="no_captions", duration=60),
        _row("c_transcribed", transcript_status="pending", route="supadata", transcript_reason="no_captions", duration=70),
    ]
    save_catalog(catalog_path(tmp_path), rows)
    cache_lines = [
        json.dumps({"video_id": vid, "result": "no_captions"})
        for vid in ("c_pending", "c_failed", "c_queue", "c_transcribed")
    ]
    cache_path(tmp_path).write_text("\n".join(cache_lines) + "\n", encoding="utf-8")
    queue_payload = {
        "route": "whisper",
        "items": [
            {"video_id": "b_queue"},
            {"video_id": "c_queue"},
        ],
        "deferred": {"remaining_backlog": 1},
    }
    (tmp_path / "whisper_queue.json").write_text(json.dumps(queue_payload), encoding="utf-8")
    backlog = {
        "channels": [
            {
                "channel_id": CHANNEL_ID,
                "channel_name": CHANNEL_NAME,
                "items": [
                    {"video_id": "b_failed"},
                    {"video_id": "b_pending"},
                    {"video_id": "z_unknown"},
                    {"video_id": "b_queue"},
                    {"video_id": "b_ok"},
                    {"video_id": "b_missing"},
                    {"video_id": "b_unavail"},
                ],
            }
        ]
    }
    backlog_path = tmp_path / "promoted_caption_backlog.json"
    backlog_path.write_text(json.dumps(backlog, indent=2), encoding="utf-8")
    upsert_transcript(
        tmp_path,
        {
            "video_id": "c_transcribed",
            "channel_id": CHANNEL_ID,
            "channel_name": CHANNEL_NAME,
            "title": "Already stored",
            "published_at": "2026-12-20T00:00:00Z",
            "duration": 70,
            "url": "https://www.youtube.com/watch?v=c_transcribed",
            "transcript_source": "auto",
            "language": "en",
            "text": "stored",
            "segments": [{"start": 0.0, "end": 1.0, "text": "stored"}],
        },
    )
    return backlog_path


def test_move_adds_backlog_and_cached_no_captions_and_is_idempotent(tmp_path: Path):
    backlog_path = _write_fixture(tmp_path)
    backlog_before = backlog_path.read_bytes()

    first = move_blocked_to_whisper(tmp_path)

    assert first["candidate_rows"] == 11
    assert first["queue_before"] == 2
    assert first["queue_after"] == 7
    assert first["rows_added"] == 5
    assert first["rows_skipped_duplicates"] == 2
    assert first["rows_skipped_already_transcribed"] == 2
    assert first["rows_skipped_other"] == 2
    assert first["rows_skipped_other_by_reason"] == {
        "missing_catalog_row": 1,
        "status_unavailable": 1,
    }
    assert first["added_by_source"] == {"backlog": 3, "cached_no_captions": 2}
    assert first["reasons_kept"] == {"no_captions": 2, "none": 3}
    assert first["row_field"]["route_label"] == "whisper"
    assert first["added_video_ids"] == ["b_failed", "b_pending", "z_unknown", "c_failed", "c_pending"]
    assert first["added_known_duration_rows"] == 4
    assert first["added_unknown_duration_rows"] == 1
    assert first["added_unknown_duration_ids"] == ["z_unknown"]
    assert first["added_effective_seconds_known"] == 1260
    assert first["added_effective_minutes_known"] == 21.0
    assert first["queue_effective_seconds_before"] == 160
    assert first["queue_effective_seconds_after"] == 1420
    assert backlog_path.read_bytes() == backlog_before

    catalog = load_catalog(catalog_path(tmp_path))
    for video_id in ("b_failed", "b_pending", "z_unknown"):
        assert catalog[video_id]["route"] == "whisper"
    assert catalog["b_failed"]["transcript_reason"] is None
    assert catalog["b_failed"]["transcript_status"] == "failed"
    assert catalog["b_pending"]["transcript_reason"] is None
    assert catalog["c_pending"]["route"] == "whisper"
    assert catalog["c_pending"]["transcript_reason"] == "no_captions"
    assert catalog["c_pending"]["transcript_status"] == "pending"
    assert catalog["c_failed"]["transcript_reason"] == "no_captions"
    assert catalog["c_failed"]["transcript_status"] == "failed"
    assert catalog["b_ok"]["route"] is None
    assert catalog["b_unavail"]["route"] is None
    assert catalog["c_transcribed"]["transcript_reason"] == "no_captions"

    queue = json.loads((tmp_path / "whisper_queue.json").read_text(encoding="utf-8"))
    assert len(queue["items"]) == 7
    assert "deferred" not in queue
    assert {item["video_id"] for item in queue["items"]} == {
        "b_queue",
        "c_queue",
        "b_failed",
        "b_pending",
        "z_unknown",
        "c_pending",
        "c_failed",
    }
    assert all(item["route"] == "whisper" for item in queue["items"])

    catalog_after_first = catalog_path(tmp_path).read_bytes()
    queue_after_first = (tmp_path / "whisper_queue.json").read_bytes()
    manifest_after_first = (tmp_path / "manifest.json").read_bytes()
    second = move_blocked_to_whisper(tmp_path)
    assert second["rows_added"] == 0
    assert second["queue_before"] == 7
    assert second["queue_after"] == 7
    assert second["rows_skipped_duplicates"] == 7
    assert second["rows_skipped_already_transcribed"] == 2
    assert second["rows_skipped_other"] == 2
    assert second["added_effective_seconds_known"] == 0
    assert catalog_path(tmp_path).read_bytes() == catalog_after_first
    assert (tmp_path / "whisper_queue.json").read_bytes() == queue_after_first
    assert (tmp_path / "manifest.json").read_bytes() == manifest_after_first


def test_dry_run_reports_counts_without_writing(tmp_path: Path):
    _write_fixture(tmp_path)
    catalog_before = catalog_path(tmp_path).read_bytes()
    queue_before = (tmp_path / "whisper_queue.json").read_bytes()
    summary = move_blocked_to_whisper(tmp_path, dry_run=True)
    assert summary["dry_run"] is True
    assert summary["rows_added"] == 5
    assert catalog_path(tmp_path).read_bytes() == catalog_before
    assert (tmp_path / "whisper_queue.json").read_bytes() == queue_before


def test_move_then_drain_check_keeps_added_rows_on_audio_route(tmp_path: Path):
    _write_fixture(tmp_path)
    first = move_blocked_to_whisper(tmp_path)
    check = check_drain_pickup(tmp_path, added_ids=first["added_video_ids"], wall_minutes=10000)
    assert check["added_ids_checked"] == 5
    assert check["added_ids_in_queue"] == 5
    assert check["added_ids_after_audio_filter"] == 5
    assert check["planned_added_count"] == 5
    assert set(check["planned_added_ids"]) == set(first["added_video_ids"])
    assert check["queue_rows"] == 7
    catalog = load_catalog(catalog_path(tmp_path))
    assert len(whisper_work_rows(catalog)) == 7
