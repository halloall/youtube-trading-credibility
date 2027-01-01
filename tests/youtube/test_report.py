"""Whisper queue report: selection, size estimate, table rendering and JSON export."""

import json

from youtube.catalog import catalog_path, load_catalog, save_catalog
from youtube.report import (
    WHISPER_AUDIO_KBPS,
    build_whisper_queue,
    estimate_audio_bytes,
    format_duration,
    format_size,
    main,
    render_whisper_queue,
)


def _row(video_id, channel_id="UCa", channel_name="Alpha", *, route=None, duration=300, title=None, published="2026-12-20T00:00:00Z"):
    return {
        "video_id": video_id,
        "channel_id": channel_id,
        "channel_name": channel_name,
        "title": title or f"Video {video_id}",
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "published_at": published,
        "duration": duration,
        "transcript_status": "pending" if route == "whisper" else "pending",
        "transcript_reason": "no_captions" if route == "whisper" else None,
        "route": route,
    }


def _sample_rows():
    return [
        _row("v1aaaaaaaaa", "UCb", "Beta", route="whisper", duration=90, title="Short one", published="2026-12-25T00:00:00Z"),
        _row("v2aaaaaaaaa", "UCa", "Alpha", route="whisper", duration=3600, title="  Long   title  ", published="2026-12-20T00:00:00Z"),
        _row("v3aaaaaaaaa", "UCa", "Alpha", route="whisper", duration=None, title="No duration", published="2026-12-10T00:00:00Z"),
        _row("v4aaaaaaaaa", "UCb", "Beta", route="supadata", duration=300),
        _row("v5aaaaaaaaa", "UCb", "Beta", route=None, duration=300),
        _row("v6aaaaaaaaa", "UCb", "Beta", route="captions", duration=300),
    ]


def test_estimate_audio_bytes():
    assert estimate_audio_bytes(600) == 600 * WHISPER_AUDIO_KBPS * 1000 // 8
    assert estimate_audio_bytes(3600) == 28_800_000
    assert estimate_audio_bytes(None) is None
    assert estimate_audio_bytes(0) == 0


def test_build_whisper_queue_selects_route_whisper_grouped_by_channel():
    catalog = {row["video_id"]: row for row in _sample_rows()}
    queue = build_whisper_queue(catalog, generated_at="2026-12-29T00:00:00Z")
    assert queue["route"] == "whisper"
    assert queue["generated_at"] == "2026-12-29T00:00:00Z"
    assert queue["audio_size_estimate"]["assumed_bitrate_kbps"] == WHISPER_AUDIO_KBPS
    assert queue["totals"]["videos"] == 3
    assert queue["totals"]["duration_known_videos"] == 2
    assert queue["totals"]["duration_seconds"] == 3690
    assert queue["totals"]["audio_size_estimate_bytes"] == 3690 * WHISPER_AUDIO_KBPS * 1000 // 8
    assert [group["channel_id"] for group in queue["channels"]] == ["UCa", "UCb"]
    alpha, beta = queue["channels"]
    assert alpha["channel_name"] == "Alpha" and alpha["videos"] == 2
    assert [item["video_id"] for item in alpha["items"]] == ["v2aaaaaaaaa", "v3aaaaaaaaa"]
    assert alpha["items"][0]["title"] == "  Long   title  " and alpha["items"][0]["duration"] == 3600
    assert alpha["items"][1]["duration"] is None and alpha["items"][1]["audio_size_estimate_bytes"] is None
    assert beta["videos"] == 1 and beta["items"][0]["video_id"] == "v1aaaaaaaaa"
    assert beta["items"][0]["audio_size_estimate_bytes"] == 90 * WHISPER_AUDIO_KBPS * 1000 // 8
    # supadata / captions / unrouted rows are not in the whisper queue.
    all_ids = [item["video_id"] for group in queue["channels"] for item in group["items"]]
    assert all_ids == ["v2aaaaaaaaa", "v3aaaaaaaaa", "v1aaaaaaaaa"]


def test_render_whisper_queue_table_grouped_by_channel():
    catalog = {row["video_id"]: row for row in _sample_rows()}
    text = render_whisper_queue(build_whisper_queue(catalog))
    lines = text.splitlines()
    assert lines[0].startswith("Whisper queue (route: whisper): 3 videos in 2 channels")
    assert "duration 1h 01m" in lines[0]
    assert "without duration" in lines[0]
    assert any(line.startswith("Alpha (2 videos,") for line in lines)
    assert any(line.startswith("Beta (1 videos,") for line in lines)
    assert any("v2aaaaaaaaa" in line and "1:00:00" in line and "Long title" in line for line in lines)
    assert any("v3aaaaaaaaa" in line and "No duration" in line for line in lines)
    assert any("v1aaaaaaaaa" in line and "1:30" in line and "Short one" in line for line in lines)
    assert "v4aaaaaaaaa" not in text and "v5aaaaaaaaa" not in text and "v6aaaaaaaaa" not in text


def test_format_helpers():
    assert format_duration(90) == "1:30"
    assert format_duration(3600) == "1:00:00"
    assert format_duration(None) == "?"
    assert format_size(1024 * 1024) == "1.0 MB"
    assert format_size(2 * 1024 * 1024 * 1024) == "2.00 GB"
    assert format_size(None) == "?"


def test_report_cli_prints_table_and_exports_whisper_queue(tmp_path, capsys):
    save_catalog(catalog_path(tmp_path), _sample_rows())
    out = tmp_path / "whisper_queue.json"
    rc = main(["--data-dir", str(tmp_path), "--export-whisper-queue", str(out)])
    assert rc == 0
    captured = capsys.readouterr().out
    assert "Whisper queue (route: whisper): 3 videos in 2 channels" in captured
    assert "v2aaaaaaaaa" in captured
    assert f"Wrote whisper queue: 3 videos in 2 channels" in captured and str(out) in captured

    exported = json.loads(out.read_text(encoding="utf-8"))
    assert exported["route"] == "whisper"
    assert exported["totals"]["videos"] == 3
    assert exported["totals"]["duration_seconds"] == 3690
    assert [group["channel_id"] for group in exported["channels"]] == ["UCa", "UCb"]
    assert [item["video_id"] for item in exported["channels"][0]["items"]] == ["v2aaaaaaaaa", "v3aaaaaaaaa"]
    # The export reflects the catalog on disk and stays machine-readable.
    fresh = build_whisper_queue(load_catalog(catalog_path(tmp_path)))
    exported.pop("generated_at")
    fresh.pop("generated_at")
    assert exported == fresh


def test_report_cli_export_only_skips_table(tmp_path, capsys):
    save_catalog(catalog_path(tmp_path), _sample_rows())
    out = tmp_path / "nested" / "whisper_queue.json"
    rc = main(["--data-dir", str(tmp_path), "--export-whisper-queue", str(out), "--no-table"])
    assert rc == 0
    captured = capsys.readouterr().out
    assert "Whisper queue (route: whisper)" not in captured
    assert out.exists() and json.loads(out.read_text(encoding="utf-8"))["totals"]["videos"] == 3


def test_whisper_queue_keeps_route_whisper_rows_and_excludes_terminal_rows():
    from youtube.report import is_whisper_queue_row, whisper_effective_seconds, whisper_work_rows

    catalog = {
        "vLong": {
            "video_id": "vLong",
            "channel_id": "UCa",
            "transcript_status": "pending",
            "transcript_reason": "no_captions",
            "route": "whisper",
            "duration": 7200,
            "published_at": "2026-12-01T00:00:00Z",
        },
        "vNoCap": {
            "video_id": "vNoCap",
            "channel_id": "UCa",
            "transcript_status": "unavailable",
            "transcript_reason": "no_captions",
            "duration": 100,
            "published_at": "2026-12-02T00:00:00Z",
        },
        "vMid": {
            "video_id": "vMid",
            "channel_id": "UCb",
            "transcript_status": "failed",
            "transcript_reason": "no_captions",
            "route": "whisper",
            "duration": 500,
            "published_at": "2026-12-03T00:00:00Z",
        },
        "vOk": {
            "video_id": "vOk",
            "channel_id": "UCb",
            "transcript_status": "ok",
            "route": "whisper",
            "duration": 10,
        },
    }
    assert is_whisper_queue_row(catalog["vNoCap"]) is False
    assert is_whisper_queue_row(catalog["vOk"]) is False
    assert is_whisper_queue_row(catalog["vMid"]) is True
    assert whisper_effective_seconds(catalog["vLong"]) == 45 * 60
    rows = whisper_work_rows(catalog)
    assert [row["video_id"] for row in rows] == ["vLong", "vMid"]
    queue = build_whisper_queue(catalog, generated_at="2026-12-29T00:00:00Z")
    assert queue["order"] == "promoted_first_oldest_first"
    assert [item["video_id"] for item in queue["items"]] == ["vLong", "vMid"]
    assert queue["items"][0]["partial_clip_seconds"] == 45 * 60
    assert queue["items"][0]["route"] == "whisper"
    assert queue["items"][0]["transcript_reason"] == "no_captions"
    assert queue["totals"]["videos"] == 2
    assert queue["totals"]["effective_duration_seconds"] == 500 + 2700


def test_write_whisper_queue_updates_file(tmp_path):
    from youtube.report import write_whisper_queue

    catalog = {
        "v1": {
            "video_id": "v1",
            "channel_id": "UCa",
            "transcript_status": "pending",
            "route": "whisper",
            "duration": 60,
        }
    }
    path = write_whisper_queue(tmp_path, catalog)
    assert path == tmp_path / "whisper_queue.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert [item["video_id"] for item in data["items"]] == ["v1"]


def test_whisper_order_promoted_channels_first_then_oldest():
    from youtube.constants import WHISPER_PRIORITY_CHANNEL_IDS
    from youtube.report import whisper_work_rows

    promoted = WHISPER_PRIORITY_CHANNEL_IDS[0]
    catalog = {
        "vNewPromoted": {
            "video_id": "vNewPromoted",
            "channel_id": promoted,
            "transcript_status": "pending",
            "route": "whisper",
            "duration": 100,
            "published_at": "2026-12-20T00:00:00Z",
        },
        "vOldPromoted": {
            "video_id": "vOldPromoted",
            "channel_id": promoted,
            "transcript_status": "pending",
            "route": "whisper",
            "duration": 3600,
            "published_at": "2026-12-01T00:00:00Z",
        },
        "vOldOther": {
            "video_id": "vOldOther",
            "channel_id": "UCother",
            "transcript_status": "pending",
            "route": "whisper",
            "duration": 50,
            "published_at": "2025-01-01T00:00:00Z",
        },
        "vDonePromoted": {
            "video_id": "vDonePromoted",
            "channel_id": promoted,
            "transcript_status": "ok",
            "route": "whisper",
            "duration": 50,
            "published_at": "2024-01-01T00:00:00Z",
        },
        "vUnavailablePromoted": {
            "video_id": "vUnavailablePromoted",
            "channel_id": promoted,
            "transcript_status": "unavailable",
            "transcript_reason": "members_only",
            "route": None,
            "duration": 50,
            "published_at": "2024-01-01T00:00:00Z",
        },
    }
    rows = whisper_work_rows(catalog)
    assert [row["video_id"] for row in rows] == [
        "vOldPromoted",
        "vNewPromoted",
        "vOldOther",
    ]
