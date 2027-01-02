"""Sharded whisper drain: exact-one-shard claims, lease reclaim, audit and merge."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from youtube import runner as runner_mod
from youtube.catalog import catalog_path, load_catalog, save_catalog
from youtube.channels import Channel
from youtube.report import build_whisper_queue
from youtube.storage import load_all_transcripts
from youtube.whisper_shards import (
    CLAIM_LEASE_SECONDS,
    audit_path,
    claims_path,
    finalize_run,
    format_audit_summary,
    load_claims_state,
    prepare_claims,
    run_shard,
)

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
        "transcript_reason": "captions_blocked",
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


def _setup(tmp_path, monkeypatch, rows, *, text="hello from audio"):
    channels_file = _channels_file(tmp_path)
    save_catalog(catalog_path(tmp_path), rows)
    (tmp_path / "whisper_status.json").write_text(
        json.dumps({"realtime_factor": 0.1}), encoding="utf-8"
    )

    class FakeClient:
        def sleep_between_videos(self):
            pass

        def sleep_short(self):
            pass

        def download_audio(self, video_id, workdir):
            path = Path(workdir) / f"{video_id}.mp3"
            path.write_bytes(b"ID3fakeaudio")
            return path

        def list_uploads(self, channel_id, limit=500):  # pragma: no cover
            raise AssertionError("shard workers must not list uploads")

    def fake_transcribe(audio_path, workdir, **kwargs):
        if text is None:
            return {
                "text": "",
                "segments": [],
                "language": "en",
                "partial": False,
                "chunk_seconds": 300.0,
                "transcribed_seconds": 300.0,
            }
        return {
            "text": text,
            "segments": [{"start": 0.0, "end": 2.0, "text": text}],
            "language": "en",
            "partial": False,
            "chunk_seconds": 300.0,
            "transcribed_seconds": 300.0,
        }

    monkeypatch.setattr(runner_mod, "_make_client", lambda **kwargs: FakeClient())
    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_transcribe)
    monkeypatch.setattr(runner_mod, "fetch_channel_rss", lambda channel_id: [])
    monkeypatch.setattr(
        runner_mod,
        "_setup_proxy_pool",
        lambda *args, **kwargs: (None, {"enabled": False, "disabled_reason": "test"}),
    )
    return channels_file


def test_prepare_claims_assigns_each_row_to_exactly_one_shard_with_lease(tmp_path):
    rows = [_row(f"vid{i:02d}", duration=100 + i * 10) for i in range(12)]
    save_catalog(catalog_path(tmp_path), rows)
    now = datetime(2027, 1, 2, 10, 0, tzinfo=timezone.utc)
    state = prepare_claims(
        tmp_path,
        run_id="run-a",
        shard_count=4,
        wall_minutes=300,
        max_audio_minutes=0,
        now=now,
        log=lambda message: None,
    )
    claims = state["claims"]
    assert state["shard_count"] == 4
    assert state["queue_before"] == 12
    assert set(claims) == {f"vid{i:02d}" for i in range(12)}
    shard_ids: dict[int, list[str]] = {}
    for vid, claim in claims.items():
        assert 0 <= int(claim["shard"]) < 4
        assert claim["run_id"] == "run-a"
        assert claim["lease_expires_at"] == (
            now + timedelta(seconds=CLAIM_LEASE_SECONDS)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        shard_ids.setdefault(int(claim["shard"]), []).append(vid)
    assert sum(len(v) for v in shard_ids.values()) == 12
    assert len({vid for v in shard_ids.values() for vid in v}) == 12
    # Balanced by effective audio seconds, not all on shard 0.
    loads = {
        shard: sum(int(next(r["duration"] for r in rows if r["video_id"] == vid)) for vid in vids)
        for shard, vids in shard_ids.items()
    }
    assert max(loads.values()) - min(loads.values()) <= 100


def test_prepare_reclaims_crashed_run_claims_and_expired_leases(tmp_path):
    rows = [_row(f"vid{i:02d}") for i in range(6)]
    save_catalog(catalog_path(tmp_path), rows)
    now = datetime(2027, 1, 2, 10, 0, tzinfo=timezone.utc)
    first = prepare_claims(
        tmp_path, run_id="run-crashed", shard_count=2, wall_minutes=300, now=now, log=lambda m: None
    )
    assert len(first["claims"]) == 6
    # Simulate crash: claims file stays on disk with no finalize.
    second = prepare_claims(
        tmp_path,
        run_id="run-next",
        shard_count=2,
        wall_minutes=300,
        now=now + timedelta(minutes=5),
        log=lambda m: None,
    )
    assert second["reclaimed_previous_claims"] == 6
    assert {c["run_id"] for c in second["claims"].values()} == {"run-next"}
    assert len(second["claims"]) == 6

    # Same run id with an expired lease is reclaimed too (for example a retry).
    third = prepare_claims(
        tmp_path,
        run_id="run-next",
        shard_count=2,
        wall_minutes=300,
        now=now + timedelta(minutes=5) + timedelta(seconds=CLAIM_LEASE_SECONDS + 1),
        log=lambda m: None,
    )
    assert third["reclaimed_expired_claims"] == 6
    assert len(third["claims"]) == 6


def test_prepare_reuses_active_claims_for_same_run(tmp_path):
    rows = [_row("vid1"), _row("vid2")]
    save_catalog(catalog_path(tmp_path), rows)
    now = datetime(2027, 1, 2, 10, 0, tzinfo=timezone.utc)
    first = prepare_claims(
        tmp_path, run_id="run-same", shard_count=2, wall_minutes=300, now=now, log=lambda m: None
    )
    second = prepare_claims(
        tmp_path,
        run_id="run-same",
        shard_count=2,
        wall_minutes=300,
        now=now + timedelta(minutes=1),
        log=lambda m: None,
    )
    assert second["claims"] == first["claims"]


def test_shards_transcribe_exactly_once_and_finalize_merges_audit(tmp_path, monkeypatch):
    rows = [_row(f"vid{i:02d}") for i in range(6)]
    channels_file = _setup(tmp_path, monkeypatch, rows)
    prepare_claims(
        tmp_path,
        run_id="run-1",
        shard_count=3,
        wall_minutes=300,
        max_audio_minutes=0,
        log=lambda m: None,
    )
    calls: list[str] = []
    original_download = runner_mod._make_client

    artifacts = tmp_path / "artifacts"
    for shard in range(2):  # run only shards 0 and 1; shard 2 is simulated crashed
        out = artifacts / f"whisper-shard-run-1-{shard}"
        run_shard(
            tmp_path,
            run_id="run-1",
            shard=shard,
            wall_minutes=300,
            max_audio_minutes=0,
            artifact_dir=out,
            channels_file=channels_file,
            log=lambda m: None,
        )
    # shard 2 crashed before writing its artifact; its rows must be released.
    audit = finalize_run(
        tmp_path,
        run_id="run-1",
        shard_count=3,
        artifacts_dir=artifacts,
        log=lambda m: None,
    )
    assert audit["shards_requested"] == 3
    statuses = {entry["shard"]: entry["status"] for entry in audit["shards"]}
    assert statuses[0] == "ok" and statuses[1] == "ok"
    assert statuses[2] == "missing"
    assert audit["totals"]["transcripts_written"] == len(load_all_transcripts(tmp_path))
    assert audit["queue"]["delta"] == audit["totals"]["transcripts_written"]
    assert audit["queue"]["delta_equals_transcripts_written"] is True
    assert audit["queue"]["after"] == 6 - audit["totals"]["transcripts_written"]
    assert audit["released_claims"] == 6
    assert audit["released_missing_claims"] > 0
    assert audit["shards"][2]["rows_claimed"] > 0
    assert audit["shards"][2]["transcripts_written"] == 0
    assert "shard" in format_audit_summary(audit)
    assert audit_path(tmp_path).is_file()
    assert load_claims_state(tmp_path)["claims"] == {}

    # The crashed shard's rows are claimable again on the next dispatch.
    next_state = prepare_claims(
        tmp_path,
        run_id="run-2",
        shard_count=2,
        wall_minutes=300,
        log=lambda m: None,
    )
    assert set(next_state["claims"]) == {
        row["video_id"]
        for row in rows
        if row["video_id"] not in {r["video_id"] for r in load_all_transcripts(tmp_path)}
    }
    # Queue only moved by real transcripts written.
    queue = build_whisper_queue(load_catalog(catalog_path(tmp_path)))
    assert queue["totals"]["videos"] == len(next_state["claims"])


def test_failure_is_kept_in_queue_and_audited_by_reason(tmp_path, monkeypatch):
    rows = [_row("okvid"), _row("silent")]
    channels_file = _setup(tmp_path, monkeypatch, rows)
    prepare_claims(
        tmp_path, run_id="run-fail", shard_count=1, wall_minutes=300, log=lambda m: None
    )
    out = tmp_path / "artifacts" / "whisper-shard-run-fail-0"
    original = _setup

    # First video succeeds, second gets an empty transcript -> no_speech failure.
    calls = {"n": 0}

    def transcribe(path, workdir, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return {
                "text": "hello",
                "segments": [{"start": 0.0, "end": 2.0, "text": "hello"}],
                "language": "en",
                "partial": False,
                "chunk_seconds": 300.0,
                "transcribed_seconds": 300.0,
            }
        return {
            "text": "",
            "segments": [],
            "language": "en",
            "partial": False,
            "chunk_seconds": 300.0,
            "transcribed_seconds": 300.0,
        }

    monkeypatch.setattr(runner_mod, "transcribe_audio", transcribe)
    result = run_shard(
        tmp_path,
        run_id="run-fail",
        shard=0,
        wall_minutes=300,
        max_audio_minutes=0,
        artifact_dir=out,
        channels_file=channels_file,
        log=lambda m: None,
    )
    assert result["transcripts_written"] == 1
    assert result["failures_by_reason"] == {"no_speech": 1}
    audit = finalize_run(
        tmp_path, run_id="run-fail", shard_count=1, artifacts_dir=tmp_path / "artifacts", log=lambda m: None
    )
    assert audit["totals"]["transcripts_written"] == 1
    assert audit["totals"]["failures_by_reason"] == {"no_speech": 1}
    assert audit["queue"]["before"] == 2
    assert audit["queue"]["after"] == 1
    assert audit["queue"]["delta_equals_transcripts_written"] is True
    catalog = load_catalog(catalog_path(tmp_path))
    failed_row = catalog[[r["video_id"] for r in rows if r["video_id"] != "okvid"][0]]
    assert failed_row["transcript_status"] == "failed"
    assert failed_row["route"] == "whisper"


def test_backfill_workflow_has_sharded_whisper_jobs_and_keeps_caps():
    import yaml

    root = Path(__file__).resolve().parents[2]
    data = yaml.safe_load((root / ".github/workflows/youtube-backfill.yml").read_text(encoding="utf-8"))
    jobs = data["jobs"]
    assert {"backfill", "prepare", "whisper-shard", "finalize"} <= set(jobs)
    triggers = data.get("on", data.get(True))
    assert "17 */4 * * *" in [item["cron"] for item in triggers["schedule"]]
    inputs = triggers["workflow_dispatch"]["inputs"]
    assert inputs["whisper_shards"]["default"] == "8"
    assert inputs["whisper_max_wall_minutes"]["default"] == "300"
    assert inputs["whisper_max_audio_minutes"]["default"] == "0"
    shard_job = jobs["whisper-shard"]
    matrix = shard_job["strategy"]["matrix"]["shard"]
    assert "shard_list" in str(matrix) and "fromJSON" in str(matrix)
    assert shard_job["strategy"]["max-parallel"] == 8
    assert shard_job["strategy"]["fail-fast"] is False
    assert shard_job["if"] == "needs.prepare.outputs.has_work == 'true'"
    assert shard_job["timeout-minutes"] == 360
    assert "whisper_shards.py" in json.dumps(shard_job)
    assert "scripts/youtube/whisper_shards.py prepare" in json.dumps(jobs["prepare"])
    assert "scripts/youtube/whisper_shards.py finalize" in json.dumps(jobs["finalize"])
    assert any(
        "Restore whisper audio cache (resume after a stop)" == step.get("name")
        for step in shard_job["steps"]
    )
    backfill_steps = jobs["backfill"]["steps"]
    commit_step = next(step for step in backfill_steps if step.get("name") == "Commit data changes")
    assert "scripts/youtube/push_data_changes.py" in commit_step["run"]
