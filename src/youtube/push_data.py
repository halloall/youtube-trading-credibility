"""Commit ``data/youtube`` changes and push with fetch + rebase retry.

The free proxy captions and backfill workflows write the proxy pool sample and
the catalog/queue files.  Another run or chat may push to ``main`` at the same
time.  This helper:

- commits the proxy pool sample in a separate commit from the catalog/queue
  changes;
- pushes the commits; when the push is rejected it fetches, rebases onto the
  new ``main`` and retries up to 3 times with a short backoff;
- prints every step (commits, push rejection, fetch, rebase, retry delay,
  success or a clear failure message);
- when a rebase conflict happens and this run has no new transcript files, the
  local data files are stale copies of files that the incoming commit already
  updated, so it drops them, resets to ``origin/main`` and reports
  ``up_to_date`` instead of failing;
- when a rebase conflict happens with new transcript files, it aborts the
  rebase, keeps the changes uncommitted in the working tree and fails with a
  clear message.
"""

from __future__ import annotations

import random
import subprocess
import time
from pathlib import Path
from typing import Callable

MAX_RETRIES_DEFAULT = 3
RETRY_DELAY_DEFAULT = 2.0
BACKOFF_FACTOR_DEFAULT = 2.0
MAX_DELAY_DEFAULT = 15.0
JITTER_DEFAULT = 0.25
POOL_FILE_DEFAULT = "data/youtube/captions_proxy_pool.json"
DATA_DIR_DEFAULT = "data/youtube"


class GitCommandError(RuntimeError):
    def __init__(self, args: list[str], result: subprocess.CompletedProcess):
        detail = _detail(result, "no output")
        super().__init__(f"git {' '.join(args)} failed: {detail}")
        self.args_list = args
        self.result = result


def _detail(result: subprocess.CompletedProcess, fallback: str) -> str:
    """One-line error text from a git result (stderr first, then stdout)."""
    text = (getattr(result, "stderr", "") or getattr(result, "stdout", "") or "").strip()
    if not text:
        return fallback
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return " | ".join(lines)[:400] or fallback


def backoff_delays(
    max_retries: int = MAX_RETRIES_DEFAULT,
    *,
    retry_delay: float = RETRY_DELAY_DEFAULT,
    factor: float = BACKOFF_FACTOR_DEFAULT,
    max_delay: float = MAX_DELAY_DEFAULT,
    jitter: float = JITTER_DEFAULT,
    rng: random.Random | None = None,
) -> list[float]:
    """Return jittered short exponential delays for each retry after the first push."""
    generator = rng if rng is not None else random.Random()
    delays: list[float] = []
    for retry_index in range(max(0, int(max_retries))):
        raw = min(float(max_delay), float(retry_delay) * (float(factor) ** retry_index))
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


def _transcript_changes(repo: Path | str, commit_count: int, data_rel: str) -> list[str]:
    """Files changed under <data_rel>/transcripts by the local commits ahead of their base."""
    if commit_count <= 0:
        return []
    result = _git(
        repo,
        "diff",
        "--name-only",
        f"HEAD~{commit_count}..HEAD",
        "--",
        f"{data_rel}/transcripts",
    )
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _keep_uncommitted(repo: Path | str, commit_count: int, log: Callable[[str], None]) -> None:
    """Put committed data changes back in the working tree for the next run."""
    if commit_count <= 0:
        return
    result = _git(repo, "reset", "--soft", f"HEAD~{commit_count}")
    if result.returncode != 0:
        log(f"[push-data] warning: could not keep local changes uncommitted: {_detail(result, 'git reset --soft failed')}")


def push_data_changes(
    repo: Path | str = ".",
    *,
    data_dir: str = DATA_DIR_DEFAULT,
    pool_file: str = POOL_FILE_DEFAULT,
    message: str,
    pool_message: str = "data(youtube): proxy pool sample [skip ci]",
    remote: str = "origin",
    branch: str = "main",
    max_retries: int = MAX_RETRIES_DEFAULT,
    retry_delay: float = RETRY_DELAY_DEFAULT,
    factor: float = BACKOFF_FACTOR_DEFAULT,
    max_delay: float = MAX_DELAY_DEFAULT,
    jitter: float = JITTER_DEFAULT,
    rng: random.Random | None = None,
    sleep: Callable[[float], None] = time.sleep,
    log: Callable[[str], None] = print,
    before_push: Callable[[int], None] | None = None,
) -> dict:
    """Commit data changes, push, and on a rejected push fetch + rebase + retry.

    The local changes are committed once (pool sample separately from the
    catalog/queue/other data).  Each rejected push is followed by a short
    backoff, ``git fetch <remote>``, ``git rebase <remote>/<branch>`` and a new
    push, up to ``max_retries`` times (default 3 retries = 4 pushes).
    """
    root = Path(repo)
    data_rel = _relative_dir(root, data_dir)
    pool_rel = _relative_dir(root, pool_file)
    retries_allowed = max(0, int(max_retries))
    attempts_allowed = retries_allowed + 1
    delays = backoff_delays(
        retries_allowed,
        retry_delay=retry_delay,
        factor=factor,
        max_delay=max_delay,
        jitter=jitter,
        rng=rng,
    )

    paths = changed_data_paths(root, data_rel)
    if not paths:
        log("[push-data] no data changes to commit")
        return {"status": "no_changes", "attempts": 0, "retries": 0, "delays": [], "commits": []}
    pool_paths = [path for path in paths if path == pool_rel]
    other_paths = [path for path in paths if path != pool_rel]
    log(
        f"[push-data] changes: pool {len(pool_paths)} path(s), "
        f"catalog/queue/other {len(other_paths)} path(s)"
    )

    commits: list[str] = []
    try:
        pool_sha = _commit_paths(root, pool_paths, pool_message, log)
        if pool_sha:
            commits.append(pool_sha)
        other_sha = _commit_paths(root, other_paths, message, log)
        if other_sha:
            commits.append(other_sha)
    except GitCommandError as exc:
        _keep_uncommitted(root, len(commits), log)
        log(f"[push-data] FAILED: could not commit data changes: {exc}")
        return {
            "status": "failed",
            "error": str(exc),
            "attempts": 0,
            "retries": retries_allowed,
            "delays": [],
            "commits": commits,
            "pool_paths": pool_paths,
            "other_paths": other_paths,
        }
    if not commits:
        log("[push-data] no data changes left to commit")
        return {
            "status": "no_changes",
            "attempts": 0,
            "retries": retries_allowed,
            "delays": [],
            "commits": [],
            "pool_paths": pool_paths,
            "other_paths": other_paths,
        }

    delays_used: list[float] = []
    last_error = ""
    for attempt in range(1, attempts_allowed + 1):
        if attempt > 1:
            delay = delays[min(attempt - 2, len(delays) - 1)] if delays else 0.0
            delays_used.append(delay)
            log(
                f"[push-data] attempt {attempt}/{attempts_allowed}: sleeping {delay:.1f}s, "
                f"then fetch {remote} and rebase onto {remote}/{branch}"
            )
            if delay > 0:
                sleep(delay)
            fetch = _git(root, "fetch", remote)
            if fetch.returncode != 0:
                last_error = f"git fetch {remote} failed: {_detail(fetch, 'no output')}"
                log(f"[push-data] attempt {attempt}/{attempts_allowed}: {last_error}")
                continue
            rebase = _git(root, "rebase", f"{remote}/{branch}")
            if rebase.returncode != 0:
                _git(root, "rebase", "--abort")
                last_error = f"git rebase {remote}/{branch} failed: {_detail(rebase, 'no output')}"
                log(f"[push-data] attempt {attempt}/{attempts_allowed}: {last_error}")
                transcripts = _transcript_changes(root, len(commits), data_rel)
                if not transcripts:
                    log(
                        "[push-data] this run has no new transcript files; "
                        "the incoming commit already holds the newer data"
                    )
                    reset = _git(root, "reset", "--hard", f"{remote}/{branch}")
                    if reset.returncode == 0:
                        log(
                            f"[push-data] dropped stale local data changes; "
                            f"{remote}/{branch} is up to date (no push needed)"
                        )
                        return {
                            "status": "up_to_date",
                            "attempts": attempt,
                            "retries": retries_allowed,
                            "delays": delays_used,
                            "commits": [],
                            "dropped_commits": commits,
                            "pool_paths": pool_paths,
                            "other_paths": other_paths,
                        }
                    last_error = (
                        f"git reset --hard {remote}/{branch} failed: "
                        f"{_detail(reset, 'no output')}"
                    )
                else:
                    log(
                        "[push-data] this run has new transcript files: "
                        + ", ".join(transcripts[:5])
                        + (" ..." if len(transcripts) > 5 else "")
                    )
                _keep_uncommitted(root, len(commits), log)
                log(
                    f"[push-data] FAILED: rebase conflict on data files; "
                    f"local changes kept uncommitted: {last_error}"
                )
                return {
                    "status": "failed",
                    "error": last_error,
                    "attempts": attempt,
                    "retries": retries_allowed,
                    "delays": delays_used,
                    "commits": commits,
                    "pool_paths": pool_paths,
                    "other_paths": other_paths,
                }
            rebased = _git(
                root, "rev-list", "--reverse", f"HEAD~{len(commits)}..HEAD"
            ).stdout.split()
            if len(rebased) == len(commits):
                commits = [sha.strip() for sha in rebased if sha.strip()]
            new_head = _git(root, "rev-parse", "--short", "HEAD").stdout.strip()
            log(
                f"[push-data] attempt {attempt}/{attempts_allowed}: "
                f"rebased onto {remote}/{branch} at {new_head}"
            )

        if before_push is not None:
            before_push(attempt)
        log(f"[push-data] attempt {attempt}/{attempts_allowed}: push {remote} HEAD:{branch}")
        push = _git(root, "push", remote, f"HEAD:{branch}")
        if push.returncode == 0:
            log(
                f"[push-data] pushed {len(commits)} commit(s) on attempt "
                f"{attempt}/{attempts_allowed}"
            )
            return {
                "status": "pushed",
                "attempts": attempt,
                "retries": retries_allowed,
                "delays": delays_used,
                "commits": commits,
                "pool_paths": pool_paths,
                "other_paths": other_paths,
            }
        last_error = f"git push rejected: {_detail(push, 'no output')}"
        log(f"[push-data] attempt {attempt}/{attempts_allowed}: {last_error}")

    _keep_uncommitted(root, len(commits), log)
    log(
        f"[push-data] FAILED after {attempts_allowed} attempt(s) "
        f"({retries_allowed} retries): {last_error}"
    )
    return {
        "status": "failed",
        "error": last_error,
        "attempts": attempts_allowed,
        "retries": retries_allowed,
        "delays": delays_used,
        "commits": commits,
        "pool_paths": pool_paths,
        "other_paths": other_paths,
    }
