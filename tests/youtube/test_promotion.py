"""Promotion and whisper-queue dedup tests (offline)."""

from __future__ import annotations

from pathlib import Path

import yaml

from youtube.catalog import load_catalog, save_catalog
from youtube.promotion import enqueue_whisper_rows, promote_candidates
from youtube.report import build_whisper_queue


def _write_yaml(path: Path, key: str, rows: list[dict]) -> None:
    path.write_text(
        yaml.safe_dump({key: rows}, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def test_promoting_a_candidate_moves_it_and_does_not_duplicate_a_row(tmp_path):
    candidates_file = tmp_path / "candidates.yaml"
    channels_file = tmp_path / "channels.yaml"
    _write_yaml(
        candidates_file,
        "candidates",
        [
            {
                "name": "New Pick",
                "id": "UCnewpick000000000000001",
                "handle": "@newpick",
                "link": "https://www.youtube.com/channel/UCnewpick000000000000001",
                "lang": "en",
                "kind": "swing strategy",
                "upload_count": 12,
                "latest_upload": "2026-12-31",
                "rule_score": 3,
                "rule_evidence": "entry and stop rules in video titles",
            },
            {"name": "Kept Candidate", "id": "UCkept000000000000000002", "handle": "@kept"},
        ],
    )
    _write_yaml(
        channels_file,
        "channels",
        [
            {"name": "Seed", "id": "UCseed000000000000000000", "handle": "@seed", "lang": "en", "kind": "seed", "latest_upload": "2026-12-30"}
        ],
    )

    result = promote_candidates(candidates_file, channels_file, ["New Pick"])

    assert result["added"] == ["New Pick"]
    assert result["channels_total"] == 2
    assert result["removed_candidates"] == 1
    channels = yaml.safe_load(channels_file.read_text(encoding="utf-8"))["channels"]
    candidates = yaml.safe_load(candidates_file.read_text(encoding="utf-8"))["candidates"]
    assert [c["name"] for c in channels] == ["Seed", "New Pick"]
    assert [c["name"] for c in candidates] == ["Kept Candidate"]
    moved = channels[1]
    assert moved["id"] == "UCnewpick000000000000001"
    assert moved["handle"] == "@newpick"
    assert set(("name", "id", "handle", "lang", "kind", "latest_upload")) <= set(moved)
    assert sum(1 for c in channels if c["id"] == moved["id"]) == 1

    # A second promotion is a no-op and does not duplicate the row.
    again = promote_candidates(candidates_file, channels_file, ["New Pick"])
    assert again["added"] == []
    assert again["channels_total"] == 2
    assert sum(1 for c in yaml.safe_load(channels_file.read_text(encoding="utf-8"))["channels"] if c["id"] == moved["id"]) == 1


def test_channel_already_in_channels_is_skipped(tmp_path):
    candidates_file = tmp_path / "candidates.yaml"
    channels_file = tmp_path / "channels.yaml"
    _write_yaml(
        channels_file,
        "channels",
        [
            {"name": "Already Here", "id": "UCalready0000000000000001", "handle": "@already", "lang": "en", "kind": "strategy", "latest_upload": "2026-12-30"}
        ],
    )
    _write_yaml(
        candidates_file,
        "candidates",
        [
            {"name": "Already Here", "id": "UCalready0000000000000001", "handle": "@already", "lang": "en", "kind": "strategy"},
        ],
    )

    result = promote_candidates(candidates_file, channels_file, ["UCalready0000000000000001"])

    assert result["added"] == []
    assert result["skipped"][0]["reason"] == "already_tracked_id"
    channels = yaml.safe_load(channels_file.read_text(encoding="utf-8"))["channels"]
    assert len(channels) == 1
    assert sum(1 for c in channels if c["id"] == "UCalready0000000000000001") == 1
    candidates = yaml.safe_load(candidates_file.read_text(encoding="utf-8"))["candidates"]
    assert candidates == []


def test_new_queue_row_is_not_a_duplicate(tmp_path):
    catalog = {
        "existing_vid": {
            "video_id": "existing_vid",
            "channel_id": "UCaaa",
            "channel_name": "Alpha",
            "title": "Old queue row",
            "duration": 120,
            "transcript_status": "pending",
            "route": "whisper",
            "transcript_reason": "no_captions",
            "published_at": "2026-12-01T00:00:00Z",
        }
    }
    incoming = [
        {
            "video_id": "existing_vid",
            "channel_id": "UCaaa",
            "channel_name": "Alpha",
            "title": "Old queue row",
            "duration": 120,
        },
        {
            "video_id": "new_vid",
            "channel_id": "UCbbb",
            "channel_name": "Beta",
            "title": "New queue row",
            "duration": 300,
            "published_at": "2026-12-20T00:00:00Z",
            "url": "https://www.youtube.com/watch?v=new_vid",
        },
        {
            "video_id": "new_vid",
            "channel_id": "UCbbb",
            "channel_name": "Beta",
            "title": "Duplicate new row",
            "duration": 300,
            "published_at": "2026-12-20T00:00:00Z",
        },
    ]

    merged, added = enqueue_whisper_rows(catalog, incoming)

    assert added == ["new_vid"]
    assert len(merged) == 2
    assert list(catalog) == ["existing_vid"]  # caller dict is not mutated
    queue = build_whisper_queue(merged)
    ids = [item["video_id"] for group in queue["channels"] for item in group["items"]]
    assert sorted(ids) == ["existing_vid", "new_vid"]
    assert len(ids) == len(set(ids))
    new_item = next(item for group in queue["channels"] for item in group["items"] if item["video_id"] == "new_vid")
    assert new_item["route"] == "whisper"
    assert new_item["transcript_status"] == "pending"
    assert new_item["transcript_reason"] == "no_captions"

    # Saving and loading the catalog keeps one row per video id.
    path = tmp_path / "catalog.jsonl"
    save_catalog(path, merged)
    reloaded = load_catalog(path)
    assert sorted(reloaded) == ["existing_vid", "new_vid"]
    assert build_whisper_queue(reloaded)["totals"]["videos"] == 2
