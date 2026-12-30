"""Offline tests for the data push retry helper (local git repos only)."""

from __future__ import annotations

import random
import subprocess
from pathlib import Path

from youtube.push_data import backoff_delays, changed_data_paths, push_data_changes

REPO_ROOT = Path(__file__).resolve().parents[2]


def _git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(["git", *args], cwd=str(cwd), text=True, capture_output=True, check=False)
    if check and result.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {result.stderr or result.stdout}")
    return result


def _configure(repo: Path) -> None:
    _git(repo, "config", "user.name", "Test Bot")
    _git(repo, "config", "user.email", "test@example.com")


def _setup_repos(tmp_path: Path):
    remote = tmp_path / "remote.git"
    _git(tmp_path, "init", "--bare", "--initial-branch=main", str(remote))
    seed = tmp_path / "seed"
    _git(tmp_path, "clone", str(remote), str(seed))
    _configure(seed)
    (seed / "data/youtube").mkdir(parents=True)
    (seed / "data/youtube/catalog.jsonl").write_text('{"video_id": "OLD"}\n', encoding="utf-8")
    (seed / "data/youtube/whisper_queue.json").write_text('{"items": []}\n', encoding="utf-8")
    (seed / "data/youtube/captions_proxy_pool.json").write_text('{"proxies": {}}\n', encoding="utf-8")
    (seed / "notes.txt").write_text("seed\n", encoding="utf-8")
    _git(seed, "add", "-A")
    _git(seed, "commit", "-m", "seed data")
    _git(seed, "push", "-u", "origin", "main")
    worker = tmp_path / "worker"
    _git(tmp_path, "clone", str(remote), str(worker))
    _configure(worker)
    other = tmp_path / "other"
    _git(tmp_path, "clone", str(remote), str(other))
    _configure(other)
    return remote, worker, other


def _commit_names(repo: Path, rev: str = "HEAD") -> set[str]:
    out = _git(repo, "show", "--pretty=format:", "--name-only", rev).stdout
    return {line.strip() for line in out.splitlines() if line.strip()}


def test_proxy_pool_committed_separately_and_rebase_retry_after_rejected_push(tmp_path):
    remote, worker, other = _setup_repos(tmp_path)
    (worker / "data/youtube/catalog.jsonl").write_text(
        '{"video_id": "OLD"}\n{"video_id": "NEW"}\n', encoding="utf-8"
    )
    (worker / "data/youtube/whisper_queue.json").write_text('{"items": [{"video_id": "NEW"}]}\n', encoding="utf-8")
    (worker / "data/youtube/captions_proxy_pool.json").write_text('{"proxies": {"http://p:1": {}}}\n', encoding="utf-8")
    assert changed_data_paths(worker) == [
        "data/youtube/captions_proxy_pool.json",
        "data/youtube/catalog.jsonl",
        "data/youtube/whisper_queue.json",
    ]

    def push_race(attempt: int) -> None:
        if attempt != 1:
            return
        # Another chat lands a commit after our fetch/rebase/commit, before our push.
        (other / "notes.txt").write_text("seed\nrace\n", encoding="utf-8")
        _git(other, "add", "notes.txt")
        _git(other, "commit", "-m", "other chat race commit")
        _git(other, "push", "origin", "HEAD:main")

    sleeps: list[float] = []
    logs: list[str] = []
    result = push_data_changes(
        worker,
        message="data(youtube): proxy captions 2026-12-30 [skip ci]",
        pool_message="data(youtube): proxy pool sample 2026-12-30 [skip ci]",
        max_attempts=3,
        base_delay=2.0,
        max_delay=10.0,
        jitter=0.5,
        rng=random.Random(7),
        sleep=sleeps.append,
        log=logs.append,
        before_push=push_race,
    )

    assert result["status"] == "pushed"
    assert result["attempts"] == 2
    assert len(result["commits"]) == 2
    assert len(sleeps) == 1
    assert 1.0 <= sleeps[0] <= 3.0  # jittered 2 s base delay

    # Latest commit holds catalog/queue only; the previous commit holds the pool sample only.
    assert _commit_names(worker, "HEAD") == {
        "data/youtube/catalog.jsonl",
        "data/youtube/whisper_queue.json",
    }
    assert _commit_names(worker, "HEAD~1") == {"data/youtube/captions_proxy_pool.json"}
    messages = _git(worker, "log", "--format=%s", "origin/main").stdout.splitlines()
    assert "other chat race commit" in messages
    assert "data(youtube): proxy pool sample 2026-12-30 [skip ci]" in messages
    assert "data(youtube): proxy captions 2026-12-30 [skip ci]" in messages
    remote_log = _git(remote, "log", "--format=%s", "main").stdout
    assert "other chat race commit" in remote_log
    assert "data(youtube): proxy captions 2026-12-30 [skip ci]" in remote_log


def test_retry_gives_up_after_max_attempts_and_keeps_changes_for_next_run(tmp_path):
    _remote, worker, other = _setup_repos(tmp_path)
    (worker / "data/youtube/catalog.jsonl").write_text(
        '{"video_id": "OLD"}\n{"video_id": "RACE"}\n', encoding="utf-8"
    )

    def keep_pushing(_attempt: int) -> None:
        (other / "notes.txt").write_text(f"race {random.random()}\n", encoding="utf-8")
        _git(other, "add", "notes.txt")
        _git(other, "commit", "-m", "matrix race")
        _git(other, "push", "origin", "HEAD:main")

    sleeps: list[float] = []
    result = push_data_changes(
        worker,
        message="data(youtube): proxy captions 2026-12-30 [skip ci]",
        pool_message="data(youtube): proxy pool sample 2026-12-30 [skip ci]",
        max_attempts=2,
        base_delay=1.0,
        max_delay=5.0,
        jitter=0.0,
        sleep=sleeps.append,
        log=lambda _m: None,
        before_push=keep_pushing,
    )
    assert result["status"] == "failed"
    assert result["attempts"] == 2
    assert len(sleeps) == 1
    # The uncommitted change is still in the working tree so a later run can commit it.
    status = _git(worker, "status", "--porcelain", "--", "data/youtube").stdout
    assert "data/youtube/catalog.jsonl" in status


def test_backoff_delays_are_jittered_exponential_and_about_ten_minutes():
    mid = backoff_delays(8, rng=random.Random(0))
    # jitter depends on rng draws; compute deterministic mid-point with a stub rng.
    class MidRng:
        def uniform(self, low: float, high: float) -> float:
            return 0.0

    exact = backoff_delays(8, rng=MidRng())  # type: ignore[arg-type]
    assert exact == [6.0, 12.0, 24.0, 48.0, 96.0, 192.0, 240.0]
    assert 590.0 <= sum(exact) <= 650.0  # ~10.3 minutes at the midpoint
    seed_a = backoff_delays(8, rng=random.Random(1))
    seed_b = backoff_delays(8, rng=random.Random(2))
    assert seed_a != seed_b
    for raw, jittered in zip(exact, seed_a):
        assert 0.5 * raw <= jittered <= 1.5 * raw
    assert len(mid) == 7


def test_workflow_uses_push_helper_with_fetch_rebase_retry():
    workflow = (REPO_ROOT / ".github/workflows/youtube-proxy-captions.yml").read_text(encoding="utf-8")
    assert "scripts/youtube/push_data_changes.py" in workflow
    assert "git pull --rebase" not in workflow
    assert "--pool-file data/youtube/captions_proxy_pool.json" in workflow
    assert "--max-attempts 8" in workflow
