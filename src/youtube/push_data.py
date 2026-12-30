"""Commit ``data/youtube`` changes and push with fetch + rebase retry.

The free proxy captions workflow writes the pool sample and the catalog/queue
files.  Another chat may push to ``main`` at the same time.  This helper:

- commits the proxy pool sample in a separate commit from the catalog/queue
  changes;
- on every push attempt it stashes local changes, runs ``git fetch origin``
  and ``git rebase origin/main``, then re-creates the separate commits and
  pushes again;
- waits with jittered exponential backoff over about 10 minutes between
  attempts (8 attempts, base 6 s, cap 240 s; average total ~10.3 minutes).
"""

from __future__ import annotations

import random
import subprocess
import time
from pathlib import Path
from typing import Callable

MAX_ATTEMPTS_DEFAULT = 8
BASE_DELAY_DEFAULT = 6.0
BACKOFF_FACTOR_DEFAULT = 2.0
MAX_DELAY_DEFAULT = 240.0
JITTER_DEFAULT = 0.5
POOL_FILE_DEFAULT = "data/youtube/captions_proxy_pool.json"
DATA_DIR_DEFAULT = "data/youtube"


class GitCommandError(RuntimeError):
    def __init__(self, args: list[str], result: subprocess.CompletedProcess):
        detail = (result.stderr or result.stdout or "").strip()
        super().__init__(f"git {' '.join(args)} failed: {detail[:300]}")
        self.args_list = args
        self.result = result


def backoff_delays(
    max_attempts: int = MAX_ATTEMPTS_DEFAULT,
    *,
    base_delay: float = BASE_DELAY_DEFAULT,
    factor: float = BACKOFF_FACTOR_DEFAULT,
    max_delay: float = MAX_DELAY_DEFAULT,
    jitter: float = JITTER_DEFAULT,
    rng: random.Random | None = None,
) -> list[float]:
    """Return jittered exponential delays for the retries after the first attempt."""
    generator = rng if rng is not None else random.Random()
    delays: list[float] = []
    for retry_index in range(1, max(1, int(max_attempts))):
        raw = min(float(max_delay), float(base_delay) * (float(factor) ** (retry_index - 1)))
        wobble = 1.0 + generator.uniform(-float(jitter), float(jitter)) if jitter else 1.0
        delays.append(round(max(0.0, raw * wobble), 3))
    return delays


def _git(repo: Path | str, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        text=True,
        capture_output=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise GitCommandError(list(args), result)
    return result


def _relative_dir(repo: Path | str, data_dir: str | Path) -> str:
    root = Path(repo).resolve()
    path = Path(data_dir)
    if path.is_absolute():
        try:
            path = path.resolve().relative_to(root)
        except ValueError:
            path = path.resolve()
    text = path.as_posix().strip("/")
    return text or "."


def changed_data_paths(repo: Path | str, data_dir: str | Path = DATA_DIR_DEFAULT) -> list[str]:
    """Changed or untracked (not ignored) paths under the data directory."""
    dir_rel = _relative_dir(repo, data_dir)
    result = _git(
        repo,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
        "--",
        dir_rel,
    )
    if result.returncode != 0:
        raise GitCommandError(["status"], result)
    paths: set[str] = set()
    tokens = result.stdout.split("\0")
    index = 0
    while index < len(tokens):
        entry = tokens[index]
        index += 1
        if not entry or len(entry) < 4:
            continue
        status = entry[:2]
        paths.add(entry[3:])
        if "R" in status or "C" in status:
            if index < len(tokens) and tokens[index]:
                paths.add(tokens[index])
                index += 1
    return sorted(paths)


def _has_changes(repo: Path | str, data_dir: str) -> bool:
    result = _git(repo, "status", "--porcelain", "--untracked-files=all", "--", data_dir)
    if result.returncode != 0:
        raise GitCommandError(["status"], result)
    return bool(result.stdout.strip())


def _commit_paths(
    repo: Path | str,
    paths: list[str],
    message: str,
    log: Callable[[str], None],
) -> str | None:
    if not paths:
        return None
    _git(repo, "add", "-A", "--", *paths, check=True)
    staged = _git(repo, "diff", "--cached", "--quiet", "--", *paths)
    if staged.returncode == 0:
        return None
    _git(repo, "commit", "-m", message, "--", *paths, check=True)
    sha = _git(repo, "rev-parse", "HEAD", check=True).stdout.strip()
    log(f"[push-data] committed {sha[:10]}: {message} ({len(paths)} path(s))")
    return sha


def _sleep_backoff(delays: list[float], retry_index: int, sleep: Callable[[float], None]) -> float:
    delay = delays[min(retry_index, len(delays) - 1)] if delays else 0.0
    if delay > 0:
        sleep(delay)
    return delay


def push_data_changes(
    repo: Path | str = ".",
    *,
    data_dir: str = DATA_DIR_DEFAULT,
    pool_file: str = POOL_FILE_DEFAULT,
    message: str,
    pool_message: str = "data(youtube): proxy pool sample [skip ci]",
    remote: str = "origin",
    branch: str = "main",
    max_attempts: int = MAX_ATTEMPTS_DEFAULT,
    base_delay: float = BASE_DELAY_DEFAULT,
    factor: float = BACKOFF_FACTOR_DEFAULT,
    max_delay: float = MAX_DELAY_DEFAULT,
    jitter: float = JITTER_DEFAULT,
    rng: random.Random | None = None,
    sleep: Callable[[float], None] = time.sleep,
    log: Callable[[str], None] = print,
    before_push: Callable[[int], None] | None = None,
) -> dict:
    """Commit pool sample separately and push with fetch+rebase retry.

    Every attempt does: stash local data changes, ``git fetch origin``,
    ``git rebase origin/main``, restore the changes, commit the pool sample
    separately, commit the other data changes, then ``git push``.  A rejected
    push is uncommitted with ``git reset --soft`` before the jittered backoff.
    """
    root = Path(repo)
    data_rel = _relative_dir(root, data_dir)
    pool_rel = _relative_dir(root, pool_file)
    attempts_allowed = max(1, int(max_attempts))
    delays = backoff_delays(
        attempts_allowed,
        base_delay=base_delay,
        factor=factor,
        max_delay=max_delay,
        jitter=jitter,
        rng=rng,
    )

    paths = changed_data_paths(root, data_rel)
    if not paths:
        log("[push-data] no data changes to commit")
        return {"status": "no_changes", "attempts": 0, "delays": [], "commits": []}
    pool_paths = [path for path in paths if path == pool_rel]
    other_paths = [path for path in paths if path != pool_rel]
    log(
        f"[push-data] changes: pool {len(pool_paths)} path(s), "
        f"catalog/queue/other {len(other_paths)} path(s)"
    )

    delays_used: list[float] = []
    commits: list[str] = []
    last_error = ""
    for attempt in range(1, attempts_allowed + 1):
        stashed = False
        if _has_changes(root, data_rel):
            stash = _git(
                root,
                "stash",
                "push",
                "--include-untracked",
                "-m",
                f"{message} (attempt {attempt})",
                "--",
                data_rel,
            )
            if stash.returncode != 0:
                last_error = (stash.stderr or stash.stdout or "git stash failed").strip()
                if attempt < attempts_allowed:
                    delays_used.append(_sleep_backoff(delays, attempt - 1, sleep))
                    continue
                return {
                    "status": "failed",
                    "error": last_error,
                    "attempts": attempt,
                    "delays": delays_used,
                    "commits": commits,
                }
            stashed = True

        fetch = _git(root, "fetch", remote)
        if fetch.returncode != 0:
            last_error = (fetch.stderr or fetch.stdout or "git fetch failed").strip()
            log(f"[push-data] attempt {attempt}: git fetch {remote} failed")
            if stashed:
                _git(root, "stash", "pop", "--quiet")
            if attempt < attempts_allowed:
                delays_used.append(_sleep_backoff(delays, attempt - 1, sleep))
                continue
            return {
                "status": "failed",
                "error": last_error,
                "attempts": attempt,
                "delays": delays_used,
                "commits": commits,
            }

        rebase = _git(root, "rebase", f"{remote}/{branch}")
        if rebase.returncode != 0:
            _git(root, "rebase", "--abort")
            last_error = (rebase.stderr or rebase.stdout or "git rebase failed").strip()
            log(f"[push-data] attempt {attempt}: git rebase {remote}/{branch} failed")
            if stashed:
                _git(root, "stash", "pop", "--quiet")
            if attempt < attempts_allowed:
                delays_used.append(_sleep_backoff(delays, attempt - 1, sleep))
                continue
            return {
                "status": "failed",
                "error": last_error,
                "attempts": attempt,
                "delays": delays_used,
                "commits": commits,
            }

        if stashed:
            pop = _git(root, "stash", "pop", "--quiet")
            if pop.returncode != 0:
                last_error = (pop.stderr or pop.stdout or "git stash pop failed").strip()
                return {
                    "status": "failed",
                    "error": last_error,
                    "attempts": attempt,
                    "delays": delays_used,
                    "commits": commits,
                }

        commits = []
        try:
            pool_sha = _commit_paths(root, pool_paths, pool_message, log)
            if pool_sha:
                commits.append(pool_sha)
            other_sha = _commit_paths(root, other_paths, message, log)
            if other_sha:
                commits.append(other_sha)
        except GitCommandError as exc:
            return {
                "status": "failed",
                "error": str(exc),
                "attempts": attempt,
                "delays": delays_used,
                "commits": commits,
            }
        if not commits:
            log("[push-data] no data changes left to commit after rebase")
            return {"status": "no_changes", "attempts": attempt, "delays": delays_used, "commits": []}

        if before_push is not None:
            before_push(attempt)
        push = _git(root, "push", remote, f"HEAD:{branch}")
        if push.returncode == 0:
            log(f"[push-data] pushed {len(commits)} commit(s) on attempt {attempt}")
            return {
                "status": "pushed",
                "attempts": attempt,
                "delays": delays_used,
                "commits": commits,
                "pool_paths": pool_paths,
                "other_paths": other_paths,
            }

        last_error = (push.stderr or push.stdout or "git push failed").strip()
        log(f"[push-data] attempt {attempt}: push rejected")
        if commits:
            reset = _git(root, "reset", "--soft", f"HEAD~{len(commits)}")
            if reset.returncode != 0:
                return {
                    "status": "failed",
                    "error": (reset.stderr or reset.stdout or "git reset --soft failed").strip(),
                    "attempts": attempt,
                    "delays": delays_used,
                    "commits": commits,
                }
        if attempt >= attempts_allowed:
            break
        delays_used.append(_sleep_backoff(delays, attempt - 1, sleep))

    log(f"[push-data] failed after {attempts_allowed} attempt(s): {last_error[:200]}")
    return {
        "status": "failed",
        "error": last_error,
        "attempts": attempts_allowed,
        "delays": delays_used,
        "commits": commits,
    }
