from youtube.catalog import load_catalog, merge_catalog, normalize_catalog_row, save_catalog


def test_merge_catalog_dedupes_by_video_id_and_latest_metadata_wins():
    incoming = [
        {"video_id": "v1", "channel_id": "c1", "channel_name": "Chan", "title": "Old title", "published_at": "2026-01-02T00:00:00Z", "transcript_status": "pending"},
        {"video_id": "v1", "channel_id": "c1", "title": "New title", "duration": 120.0, "description": "  hi   there  "},
        {"video_id": "v2", "channel_id": "c1", "title": "Second", "published_at": "2026-01-01T00:00:00Z"},
        {"video_id": "v2", "channel_id": "c1", "title": "Second updated"},
        {"video_id": "", "title": "no id"},
    ]
    merged, new_ids = merge_catalog({}, incoming)
    assert set(merged) == {"v1", "v2"}
    assert new_ids == ["v1", "v2"]  # each new video is reported once
    assert merged["v1"]["title"] == "New title"
    assert merged["v1"]["duration"] == 120
    assert merged["v1"]["description"] == "hi there"
    assert merged["v1"]["channel_name"] == "Chan"
    assert merged["v1"]["published_at"] == "2026-01-02T00:00:00Z"
    assert merged["v2"]["title"] == "Second updated"
    assert merged["v2"]["published_at"] == "2026-01-01T00:00:00Z"
    assert merged["v1"]["transcript_status"] == "pending"
    assert merged["v1"]["url"] == "https://www.youtube.com/watch?v=v1"


def test_merge_catalog_is_idempotent():
    rows = [
        {"video_id": "v1", "channel_id": "c1", "title": "T", "published_at": "2026-01-02T00:00:00Z"},
        {"video_id": "v2", "channel_id": "c1", "title": "T2", "transcript_status": "ok", "transcript_source": "auto", "language": "en", "fetched_at": "2026-01-03T00:00:00Z"},
    ]
    once, new_once = merge_catalog({}, rows)
    twice, new_twice = merge_catalog(once, rows)
    assert new_once == ["v1", "v2"]
    assert new_twice == []
    assert twice == once


def test_merge_catalog_preserves_transcript_against_plain_metadata_refresh():
    existing = {
        "v1": {
            "video_id": "v1",
            "channel_id": "c1",
            "title": "T",
            "transcript_status": "ok",
            "transcript_source": "manual",
            "language": "zh-Hans",
            "fetched_at": "2026-01-03T00:00:00Z",
        }
    }
    incoming = [
        {"video_id": "v1", "title": "T2", "transcript_status": "pending"},
        {"video_id": "v1", "title": "T3", "transcript_status": "unavailable"},
        {"video_id": "v1", "title": "T4", "transcript_source": None, "language": None},
    ]
    merged, new_ids = merge_catalog(existing, incoming)
    assert new_ids == []
    row = merged["v1"]
    assert row["title"] == "T4"
    assert row["transcript_status"] == "ok"
    assert row["transcript_source"] == "manual"
    assert row["language"] == "zh-Hans"
    assert row["fetched_at"] == "2026-01-03T00:00:00Z"


def test_merge_catalog_transcript_upgrades_and_replacements():
    existing = {
        "v1": {"video_id": "v1", "channel_id": "c1", "transcript_status": "pending"},
        "v2": {"video_id": "v2", "channel_id": "c1", "transcript_status": "unavailable"},
        "v3": {"video_id": "v3", "channel_id": "c1", "transcript_status": "failed"},
        "v4": {"video_id": "v4", "channel_id": "c1", "transcript_status": "ok", "transcript_source": "auto", "language": "en", "fetched_at": "2026-01-01T00:00:00Z"},
    }
    incoming = [
        {"video_id": "v1", "transcript_status": "ok", "transcript_source": "auto", "language": "en", "fetched_at": "2026-01-04T00:00:00Z"},
        {"video_id": "v2", "transcript_status": "ok", "transcript_source": "whisper", "language": "zh-Hans", "fetched_at": "2026-01-05T00:00:00Z"},
        {"video_id": "v3", "transcript_status": "ok", "transcript_source": "manual", "language": "en", "fetched_at": "2026-01-06T00:00:00Z"},
        {"video_id": "v4", "transcript_status": "ok", "transcript_source": "whisper", "language": "en", "fetched_at": "2026-01-07T00:00:00Z"},
    ]
    merged, new_ids = merge_catalog(existing, incoming)
    assert new_ids == []
    assert merged["v1"]["transcript_status"] == "ok" and merged["v1"]["transcript_source"] == "auto"
    assert merged["v2"]["transcript_status"] == "ok" and merged["v2"]["transcript_source"] == "whisper"
    assert merged["v2"]["language"] == "zh-Hans"
    assert merged["v3"]["transcript_status"] == "ok" and merged["v3"]["transcript_source"] == "manual"
    assert merged["v4"]["transcript_source"] == "whisper" and merged["v4"]["fetched_at"] == "2026-01-07T00:00:00Z"


def test_normalize_truncates_description_and_defaults():
    long_desc = "word " * 200
    row = normalize_catalog_row(
        {
            "video_id": "v1",
            "description": long_desc,
            "duration": "42.6",
            "published_at": 1767225600,  # 2026-01-01T00:00:00Z
            "transcript_source": "manual",
        }
    )
    assert row["duration"] == 43
    assert row["published_at"] == "2026-01-01T00:00:00Z"
    assert len(row["description"]) <= 500
    assert row["transcript_status"] == "ok"
    assert row["url"] == "https://www.youtube.com/watch?v=v1"
    assert row["transcript_source"] == "manual"
    assert set(row) == set(normalize_catalog_row({}).keys())


def test_save_and_load_catalog_roundtrip_sort_order(tmp_path):
    path = tmp_path / "catalog.jsonl"
    rows = [
        {"video_id": "b_old", "channel_id": "c1", "title": "old", "published_at": "2025-12-01T00:00:00Z"},
        {"video_id": "b_new", "channel_id": "c1", "title": "new", "published_at": "2026-12-01T00:00:00Z"},
        {"video_id": "b_undated", "channel_id": "c1", "title": "undated"},
        {"video_id": "a_new", "channel_id": "c0", "title": "newest", "published_at": "2026-12-15T00:00:00Z"},
        {"video_id": "b_new", "channel_id": "c1", "title": "new duplicate", "published_at": "2026-12-01T00:00:00Z"},
    ]
    save_catalog(path, rows)
    loaded = load_catalog(path)
    assert list(loaded) == ["a_new", "b_new", "b_old", "b_undated"]
    assert loaded["b_new"]["title"] == "new duplicate", "last duplicate wins"
    assert len(path.read_text(encoding="utf-8").strip().splitlines()) == 4
    # Loading again is stable.
    save_catalog(path, loaded)
    assert list(load_catalog(path)) == list(loaded)


def test_catalog_route_normalization_and_merge():
    assert normalize_catalog_row({"video_id": "v1", "route": "whisper"})["route"] == "whisper"
    assert normalize_catalog_row({"video_id": "v1", "route": "supadata"})["route"] == "supadata"
    assert normalize_catalog_row({"video_id": "v1", "route": "captions"})["route"] == "captions"
    assert normalize_catalog_row({"video_id": "v1", "route": "bogus"})["route"] is None
    assert normalize_catalog_row({"video_id": "v1", "route": ""})["route"] is None

    existing = {
        "v1": {"video_id": "v1", "channel_id": "c1", "transcript_status": "pending", "route": "captions"},
        "v2": {"video_id": "v2", "channel_id": "c1", "transcript_status": "pending", "transcript_reason": "no_captions", "route": "whisper"},
    }
    merged, _ = merge_catalog(
        existing,
        [
            # plain metadata refresh keeps the route
            {"video_id": "v1", "channel_id": "c1", "title": "New title", "transcript_status": "pending"},
            # transcript update replaces the route (ok clears it)
            {"video_id": "v2", "transcript_status": "ok", "transcript_source": "auto", "language": "en"},
        ],
    )
    assert merged["v1"]["title"] == "New title" and merged["v1"]["route"] == "captions"
    assert merged["v2"]["transcript_status"] == "ok" and merged["v2"]["route"] is None

    # pending/no_captions update carries the new route
    merged2, _ = merge_catalog(
        {"v3": {"video_id": "v3", "channel_id": "c1", "transcript_status": "unavailable", "transcript_reason": "no_captions"}},
        [{"video_id": "v3", "transcript_status": "pending", "transcript_reason": "no_captions", "route": "whisper"}],
    )
    assert merged2["v3"]["transcript_status"] == "pending"
    assert merged2["v3"]["transcript_reason"] == "no_captions"
    assert merged2["v3"]["route"] == "whisper"


def test_catalog_keeps_audio_failure_fields():
    assert normalize_catalog_row({})["audio_failure_count"] == 0
    assert normalize_catalog_row({})["audio_failure_reason"] is None
    assert normalize_catalog_row({"audio_failure_count": "2", "audio_failure_reason": "members_only"})[
        "audio_failure_count"
    ] == 2
    existing = {
        "v1": {
            "video_id": "v1",
            "transcript_status": "pending",
            "route": "whisper",
            "audio_failure_count": 2,
            "audio_failure_reason": "members_only",
        }
    }
    merged, _ = merge_catalog(
        existing,
        [{"video_id": "v1", "title": "plain refresh", "transcript_status": "pending"}],
    )
    assert merged["v1"]["audio_failure_count"] == 2
    assert merged["v1"]["audio_failure_reason"] == "members_only"
    merged2, _ = merge_catalog(
        existing,
        [
            {
                "video_id": "v1",
                "transcript_status": "pending",
                "audio_failure_count": 3,
                "audio_failure_reason": "members_only",
            }
        ],
    )
    assert merged2["v1"]["audio_failure_count"] == 3
