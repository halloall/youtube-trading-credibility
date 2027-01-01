"""Schedule guard and status line for the daily free-caption drain.

The scheduled workflow runs every 4 hours at minute 40 UTC (6 runs/day) with a
cap of 16 videos per run:

- 6 x 16 = 96 video slots/day.  Route order is SocialTap -> Powerfetch ->
  transcribeyoutube -> freeapi, so each route is offered at most 96 requests/day:
  SocialTap uses at most its 25/day cap (margin 0, the guard stops at 25);
  Powerfetch uses at most 96 of 100/day (margin 4); transcribeyoutube uses at
  most 96 of 100/day (margin 4), paced across UTC minute windows at 5/minute
  and at most 16 per hour window (below 30/hour); freeapi.pro is a last-resort
  audio transcriber with a self-imposed 10/day cap, so it uses at most 10
  requests/day.  Planned total is at most 25 + 96 + 96 + 10 = 227 requests/day
  against the 235 nominal daily budget (margin 8).
- The per-run cap is also limited by the remaining daily budget in
  ``data/youtube/caption_api_state.json``: when the state file is already at its
  day caps the guard skips the run, and when only N requests remain the run
  attempts at most N videos.  The source layer still checks and saves every
  request before it is sent, so a fresh runner cannot overspend a limit.
- The guard exits early (exit 0, no HTTP call) when the queue has no eligible
  row, when every source is out of budget, hour budget or in cooldown, or when
  the last two attempted runs failed with the same failure signature.
  ``force=True`` bypasses only the repeated-failure guard.

Run outcomes are kept in ``data/youtube/caption_api_schedule_state.json``
(git-tracked next to the caption API state file).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

from .caption_api_drain import _remaining_effective_minutes, select_queue_rows
from .catalog import catalog_path, load_catalog
from .free_caption_apis import (
    CAPTION_API_ORDER,
    CaptionAPIState,
    _iso,
    _utc,
)
from .report import whisper_work_rows
from .storage import load_transcript_index
from .util import atomic_write_json, utcnow

RUN_VIDEO_CAP = 16
SCHEDULE_CRON = "40 */4 * * *"
SCHEDULE_RUNS_PER_DAY = 6
SCHEDULE_STATE_FILENAME = "caption_api_schedule_state.json"
FAILURE_STREAK_LIMIT = 2
MAX_RECORDED_RUNS = 12
_FAILURE_STATUSES = ("error", "network", "protocol", "failed")
_WS_RE = re.compile(r"\s+")
_RETRY_RE = re.compile(r"retryafter\s+\d+(?:\.\d+)?s", re.IGNORECASE)


def schedule_state_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / SCHEDULE_STATE_FILENAME


def load_schedule_state(data_dir: str | Path) -> dict[str, Any]:
    path = schedule_state_path(data_dir)
    fresh: dict[str, Any] = {"schema": 1, "updated_at": None, "runs": []}
    if not path.exists():
        return fresh
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fresh
    if not isinstance(raw, dict):
        return fresh
    runs = [item for item in (raw.get("runs") or []) if isinstance(item, dict)]
    return {
        "schema": 1,
        "updated_at": raw.get("updated_at"),
        "runs": runs[-MAX_RECORDED_RUNS:],
    }


def save_schedule_state(data_dir: str | Path, state: dict[str, Any]) -> Path:
    path = schedule_state_path(data_dir)
    payload = {
        "schema": 1,
        "updated_at": state.get("updated_at"),
        "runs": list(state.get("runs") or [])[-MAX_RECORDED_RUNS:],
    }
    atomic_write_json(path, payload)
    return path


def effective_run_limit(
    run_cap: int,
    state: CaptionAPIState,
    now: Any | None = None,
) -> int:
    """Per-run video cap, never above the remaining total daily request budget."""
    remaining_total = 0
    for source in CAPTION_API_ORDER:
        info = state.source_summary(source, now)
        remaining_total += max(0, int((info.get("remaining") or {}).get("day") or 0))
    return max(0, min(max(0, int(run_cap)), remaining_total))


def _normalise_error(value: Any) -> str:
    text = _WS_RE.sub(" ", str(value or "").strip().lower())
    text = _RETRY_RE.sub("retryafter Ns", text)
    return text[:300]


def failure_signature(result: dict[str, Any]) -> str | None:
    """Stable signature for a failed run, or None for a clean/normal run."""
    status = str(result.get("status") or "")
    if status in ("dry_run", "queue_empty", "all_sources_exhausted", "skipped"):
        return None
    if status in ("error", "failed"):
        detail = result.get("error") or result.get("stop_reason") or status
        return f"{status}:{_normalise_error(detail)}"
    if status != "ok":
        return f"status:{status}"
    attempted = int(result.get("videos_attempted") or 0)
    transcribed = int(result.get("videos_transcribed") or 0)
    failed = int(result.get("videos_failed") or 0)
    if not attempted or transcribed > 0 or failed <= 0:
        return None
    sources = (result.get("state") or {}).get("sources") or {}
    parts: list[str] = []
    for source in CAPTION_API_ORDER:
        info = sources.get(source) or {}
        last_status = str(info.get("last_status") or "")
        if last_status in _FAILURE_STATUSES:
            parts.append(
                f"{source}={last_status}:{_normalise_error(info.get('last_error'))}"
            )
    if not parts:
        return None
    return "sources_failed:" + "|".join(parts)


def repeated_failure_signature(runs: list[dict[str, Any]]) -> str | None:
    """Return the shared failure signature when the last two runs failed the same way."""
    attempted = [run for run in runs if isinstance(run, dict)]
    if len(attempted) < FAILURE_STREAK_LIMIT:
        return None
    last_two = attempted[-FAILURE_STREAK_LIMIT:]
    signatures = [str(run.get("failure_signature") or "") for run in last_two]
    if signatures[0] and signatures[0] == signatures[1]:
        return signatures[0]
    return None


def record_run(
    data_dir: str | Path,
    result: dict[str, Any],
    *,
    now_fn: Callable[[], Any] | None = None,
) -> dict[str, Any]:
    """Append one attempted run (never a dry run) to the schedule state file."""
    data_path = Path(data_dir)
    clock: Callable[[], Any] = now_fn or utcnow
    now = _utc(clock())
    state = load_schedule_state(data_path)
    status = str(result.get("status") or "")
    if status == "dry_run":
        return state
    runs = list(state.get("runs") or [])
    entry: dict[str, Any] = {
        "finished_at": str(result.get("updated_at") or _iso(now)),
        "status": status,
        "stop_reason": result.get("stop_reason"),
        "failure_signature": failure_signature(result),
        "queue_before": result.get("queue_before"),
        "queue_after": result.get("queue_after"),
        "videos_attempted": int(result.get("videos_attempted") or 0),
        "videos_transcribed": int(result.get("videos_transcribed") or 0),
        "transcripts_by_source": result.get("transcripts_by_source") or {},
    }
    if result.get("error"):
        entry["error"] = str(result.get("error"))[:500]
    runs.append(entry)
    updated = {
        "schema": 1,
        "updated_at": _iso(now),
        "runs": runs[-MAX_RECORDED_RUNS:],
    }
    save_schedule_state(data_path, updated)
    return updated


def evaluate_guard(
    data_dir: str | Path,
    *,
    now_fn: Callable[[], Any] | None = None,
    run_cap: int = RUN_VIDEO_CAP,
    force: bool = False,
    state: CaptionAPIState | None = None,
    catalog: dict[str, dict[str, Any]] | None = None,
    transcript_index: dict[str, dict[str, Any]] | None = None,
    schedule_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Decide whether a scheduled run must exit early. No HTTP call is made here."""
    data_path = Path(data_dir)
    api_state = state or CaptionAPIState(data_path, now_fn=now_fn)
    now = api_state.now()
    catalog_data = catalog if catalog is not None else load_catalog(catalog_path(data_path))
    index = (
        transcript_index
        if transcript_index is not None
        else load_transcript_index(data_path)
    )
    queue_rows = whisper_work_rows(catalog_data)
    eligible = select_queue_rows(catalog_data, index, 1)
    state_summary = api_state.summary(now)
    base: dict[str, Any] = {
        "queue_size": len(queue_rows),
        "remaining_effective_minutes": _remaining_effective_minutes(queue_rows),
        "run_cap": max(0, int(run_cap)),
        "effective_limit": 0,
        "state": state_summary,
        "skip": False,
        "reason": None,
        "detail": None,
        "failure_signature": None,
    }
    if not eligible:
        return {
            **base,
            "skip": True,
            "reason": "queue_empty",
            "detail": "no eligible whisper-queue rows",
        }
    all_out, reasons = api_state.all_exhausted(now)
    if all_out:
        return {
            **base,
            "skip": True,
            "reason": "all_sources_exhausted",
            "detail": "all sources unavailable: "
            + ", ".join(f"{source}={reasons.get(source)}" for source in CAPTION_API_ORDER),
        }
    effective = effective_run_limit(run_cap, api_state, now)
    base["effective_limit"] = effective
    if effective <= 0:
        return {
            **base,
            "skip": True,
            "reason": "day_budget_exhausted",
            "detail": "no daily request budget left",
        }
    if not force:
        sched = (
            schedule_state
            if schedule_state is not None
            else load_schedule_state(data_path)
        )
        signature = repeated_failure_signature(list(sched.get("runs") or []))
        if signature:
            return {
                **base,
                "skip": True,
                "reason": "repeated_failure",
                "detail": f"last two runs failed the same way: {signature}",
                "failure_signature": signature,
            }
    return base


def skip_result(guard: dict[str, Any]) -> dict[str, Any]:
    """Result-shaped summary for a guard skip (exit 0, no HTTP call)."""
    state = guard.get("state") or {}
    queue = int(guard.get("queue_size") or 0)
    minutes = float(guard.get("remaining_effective_minutes") or 0.0)
    reason = str(guard.get("reason") or "skipped")
    detail = guard.get("detail")
    stop_reason = f"guard {reason}" + (f": {detail}" if detail else "")
    return {
        "status": "skipped",
        "skip_reason": reason,
        "stop_reason": stop_reason,
        "queue_before": queue,
        "queue_after": queue,
        "remaining_effective_minutes_before": minutes,
        "remaining_effective_minutes_after": minutes,
        "videos_selected": 0,
        "videos_attempted": 0,
        "videos_transcribed": 0,
        "videos_no_transcript": 0,
        "videos_failed": 0,
        "videos_kept_for_existing_route": 0,
        "skipped_terminal": 0,
        "transcripts_by_source": {source: 0 for source in CAPTION_API_ORDER},
        "source_attempts": {source: 0 for source in CAPTION_API_ORDER},
        "selected_video_ids": [],
        "stored": [],
        "chars_written": 0,
        "state": state,
        "updated_at": state.get("updated_at"),
    }


def format_status_line(result: dict[str, Any]) -> str:
    """One small status line: videos done, source used, queue, minutes, counters."""
    by_source = result.get("transcripts_by_source") or {}
    used = [
        f"{source}={int(by_source.get(source) or 0)}"
        for source in CAPTION_API_ORDER
        if int(by_source.get(source) or 0)
    ]
    source_text = " ".join(used) if used else "none"
    state = result.get("state") or {}
    state_sources = state.get("sources") or {}
    counters: list[str] = []
    for source in CAPTION_API_ORDER:
        info = state_sources.get(source) or {}
        current = info.get("counters") or {}
        limits = info.get("limits") or {}
        text = f"{source} {int(current.get('day') or 0)}/{limits.get('day')}"
        extras: list[str] = []
        if limits.get("hour") is not None:
            extras.append(f"h {int(current.get('hour') or 0)}/{limits.get('hour')}")
        if limits.get("minute") is not None:
            extras.append(f"m {int(current.get('minute') or 0)}/{limits.get('minute')}")
        if extras:
            text += " (" + ", ".join(extras) + ")"
        counters.append(text)
    return (
        f"free-caption-status: videos_done={int(result.get('videos_transcribed') or 0)}"
        f" | source={source_text}"
        f" | queue={result.get('queue_before')} -> {result.get('queue_after')}"
        f" | effective_minutes_left={result.get('remaining_effective_minutes_after')}"
        f" | counters={'; '.join(counters)}"
    )
