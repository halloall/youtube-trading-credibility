"""Safe shard claiming, leasing, per-shard audit and final merge for whisper drain.

The coordinator (``prepare``) selects one batch from the whisper queue inside the
existing global wall/audio caps, assigns every row to exactly one shard, and
writes lease records to ``whisper_claims.json``.  Each shard worker reads only its
claims and writes its transcripts, catalog updates and partial whisper chunks to
an isolated artifact.  The finalizer downloads every shard artifact, merges the
real transcripts into main once, releases claims (including crashed shards), and
writes one audit summary.

A claim is reclaimable when its lease expires or when it belongs to any other
run id.  The workflow concurrency group keeps matrix runs of different dispatches
from overlapping, so an old run id's unreleased claims are safe to reclaim on the
next dispatch; a crashed shard's rows are therefore claimable again.
"""

from __future__ import annotations

import json
import shutil
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from .catalog import catalog_path, load_catalog, merge_catalog, save_catalog
from .report import (
    plan_whisper_batch,
    read_whisper_status,
    whisper_audio_budget_seconds,
    whisper_effective_seconds,
    whisper_job_wall_budget_seconds,
    whisper_plan_realtime_factor,
    whisper_status_payload,
    whisper_work_rows,
    write_whisper_queue,
    write_whisper_status,
)
from .storage import load_transcript_index, transcript_month, transcript_path, upsert_transcript
from .util import (
    atomic_write_json,
    read_jsonl,
    to_utc_iso,
    utcnow,
    utcnow_iso,
    write_jsonl,
)

Logger = Callable[[str], None]

CLAIMS_FILENAME = "whisper_claims.json"
AUDIT_FILENAME = "whisper_shard_audit.json"
MAX_SHARDS = 8
CLAIM_LEASE_SECONDS = 6 * 60 * 60  # 360 minutes: covers a full 300-min batch + setup.


def _utc(value: datetime | None = None) -> datetime:
    if value is None:
        return utcnow()
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def claims_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / CLAIMS_FILENAME


def audit_path(data_dir: str | Path) -> Path:
    return Path(data_dir) / AUDIT_FILENAME


def load_claims_state(data_dir: str | Path) -> dict[str, Any]:
    path = claims_path(data_dir)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_claims_state(data_dir: str | Path, state: dict[str, Any]) -> Path:
    path = claims_path(data_dir)
    atomic_write_json(path, state, indent=2)
    return path


def _claim_expired(claim: dict[str, Any], now: datetime) -> bool:
    expires = claim.get("lease_expires_at")
    if not expires:
        return True
    try:
        moment = datetime.fromisoformat(str(expires).replace("Z", "+00:00"))
    except ValueError:
        return True
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc) <= now


def _claim_reclaimable(claim: dict[str, Any], now: datetime, run_id: str) -> bool:
    """True when a claim can be reassigned safely.

    A claim from a different workflow run is stale because the shared concurrency
    group never overlaps whisper runs; an expired lease is reclaimed even when the
    run id is the same (for example a rerun after a crash).
    """
    if str(claim.get("run_id") or "") != str(run_id):
        return True
    return _claim_expired(claim, now)


def prepare_claims(
    data_dir: str | Path,
    *,
    run_id: str,
    shard_count: int = MAX_SHARDS,
    wall_minutes: float = 300.0,
    max_audio_minutes: float = 0.0,
    max_videos: int = 0,
    realtime_factor: float = 0.0,
    now: datetime | None = None,
    log: Logger = print,
) -> dict[str, Any]:
    """Select rows within the global caps and assign each row to one shard."""
    data_path = Path(data_dir)
    shards = max(1, min(MAX_SHARDS, int(shard_count or 1)))
    moment = _utc(now)
    stamp = to_utc_iso(moment) or ""
    existing = load_claims_state(data_path)
    existing_claims = existing.get("claims") if isinstance(existing.get("claims"), dict) else {}
    if (
        str(existing.get("run_id") or "") == str(run_id)
        and existing_claims
        and not any(
            isinstance(claim, dict) and _claim_expired(claim, moment)
            for claim in existing_claims.values()
        )
    ):
        log(f"[whisper-shards] prepare reused existing claims for run {run_id} ({len(existing_claims)} rows)")
        return existing

    catalog = load_catalog(catalog_path(data_path))
    queue_rows = whisper_work_rows(catalog)
    old_claims = existing.get("claims") if isinstance(existing.get("claims"), dict) else {}
    reclaimed_old = sum(1 for claim in old_claims.values() if isinstance(claim, dict))
    expired_old = sum(
        1
        for claim in old_claims.values()
        if isinstance(claim, dict) and _claim_expired(claim, moment)
    )

    wall_seconds = max(0.0, float(wall_minutes)) * 60.0
    if os_is_github_actions():
        safe_wall = whisper_job_wall_budget_seconds()
        if wall_seconds > safe_wall:
            log(
                f"[whisper-shards] wall window {wall_seconds/60:g} min exceeds the GitHub Actions "
                f"safe limit {safe_wall/60:g} min; using {safe_wall/60:g} min"
            )
            wall_seconds = safe_wall
    audio_minutes_cap = max(0.0, float(max_audio_minutes))
    rtf = whisper_plan_realtime_factor(read_whisper_status(data_path), override=float(realtime_factor or 0.0))
    planned, planned_seconds = plan_whisper_batch(
        queue_rows,
        transcript_ids=set(),
        budget_seconds=audio_minutes_cap * 60.0,
        wall_budget_seconds=wall_seconds,
        realtime_factor=rtf,
    )
    if int(max_videos or 0) > 0:
        planned = planned[: int(max_videos)]
        planned_seconds = sum(float(whisper_effective_seconds(row) or 0) for row in planned)

    rows_by_shard: list[list[dict[str, Any]]] = [[] for _ in range(shards)]
    loads = [0.0 for _ in range(shards)]
    for order, row in enumerate(planned):
        eff = whisper_effective_seconds(row)
        weight = float(eff) if eff is not None else 0.0
        shard = min(range(shards), key=lambda i: (round(loads[i], 3), len(rows_by_shard[i]), i))
        rows_by_shard[shard].append(row)
        loads[shard] += weight
        row["_shard_order"] = order

    lease_until = to_utc_iso(moment + timedelta(seconds=CLAIM_LEASE_SECONDS)) or ""
    claims: dict[str, dict[str, Any]] = {}
    for shard, rows in enumerate(rows_by_shard):
        for row in rows:
            vid = str(row.get("video_id") or "").strip()
            if not vid:
                continue
            order = int(row.pop("_shard_order", 0))
            claims[vid] = {
                "video_id": vid,
                "shard": shard,
                "shard_count": shards,
                "order": order,
                "run_id": str(run_id),
                "claimed_at": stamp,
                "lease_expires_at": lease_until,
                "planned_effective_seconds": whisper_effective_seconds(row),
            }

    queue_eff = sum(float(whisper_effective_seconds(row) or 0) for row in queue_rows)
    state = {
        "version": 1,
        "run_id": str(run_id),
        "shard_count": shards,
        "created_at": stamp,
        "updated_at": stamp,
        "lease_seconds": CLAIM_LEASE_SECONDS,
        "queue_before": len(queue_rows),
        "queue_before_effective_minutes": round(queue_eff / 60.0, 1),
        "planned_rows": len(claims),
        "planned_audio_minutes": round(planned_seconds / 60.0, 2),
        "budget": {
            "total_wall_minutes": round(wall_seconds / 60.0, 2),
            "per_shard_wall_minutes": round((wall_seconds / 60.0) / shards, 2),
            "max_audio_minutes": round(audio_minutes_cap, 2),
            "per_shard_audio_minutes": round(audio_minutes_cap / shards, 2),
            "audio_budget_minutes": round(
                whisper_audio_budget_seconds(
                    audio_minutes_cap * 60.0,
                    wall_budget_seconds=wall_seconds,
                    realtime_factor=rtf,
                )
                / 60.0,
                2,
            ),
            "realtime_factor_used": round(rtf, 3),
            "predicted_wall_minutes": round(planned_seconds * rtf / 60.0, 2),
            "max_videos": int(max_videos or 0),
        },
        "reclaimed_previous_claims": reclaimed_old,
        "reclaimed_expired_claims": expired_old,
        "claims": claims,
    }
    save_claims_state(data_path, state)
    log(
        f"[whisper-shards] prepared run {run_id}: shards {shards} | queue {len(queue_rows)} | "
        f"claimed {len(claims)} rows ({planned_seconds/60:.1f} audio min) | "
        f"wall cap {wall_seconds/60:g} min ({wall_seconds/60/shards:.2f} min/shard) | "
        f"rtf {rtf:.3f} | reclaimed {reclaimed_old} previous claims"
    )
    return state


def os_is_github_actions() -> bool:
    import os

    return os.environ.get("GITHUB_ACTIONS", "").lower() == "true"


def shard_claim_records(state: dict[str, Any], shard: int) -> list[dict[str, Any]]:
    claims = state.get("claims") if isinstance(state.get("claims"), dict) else {}
    rows = [
        dict(claim)
        for claim in claims.values()
        if isinstance(claim, dict) and int(claim.get("shard") or 0) == int(shard)
    ]
    rows.sort(key=lambda record: (int(record.get("order") or 0), str(record.get("video_id") or "")))
    return rows


def _read_transcript_rows_for_ids(data_dir: Path, catalog: dict[str, dict], ids: Iterable[str]) -> list[dict]:
    """Read stored transcript rows for the given successful video ids."""
    wanted = {str(vid) for vid in ids if str(vid)}
    if not wanted:
        return []
    found: dict[str, dict] = {}
    tried: set[Path] = set()

    def load_file(path: Path) -> None:
        if path in tried or not path.is_file():
            return
        tried.add(path)
        for row in read_jsonl(path):
            vid = str(row.get("video_id") or "")
            if vid in wanted and vid not in found:
                found[vid] = row
                if len(found) == len(wanted):
                    return

    for vid in sorted(wanted):
        row = catalog.get(vid) or {}
        channel_id = str(row.get("channel_id") or "unknown")
        candidate_months: list[str] = []
        for field in ("published_at", "fetched_at", "updated_at"):
            value = row.get(field)
            if value and len(str(value)) >= 7:
                candidate_months.append(str(value)[:7])
        candidate_months.append(transcript_month(row))
        for month in dict.fromkeys(candidate_months):
            load_file(transcript_path(data_dir, channel_id, month))
            if vid in found:
                break
        if vid in found:
            continue
        root = data_dir / "transcripts" / channel_id
        if root.is_dir():
            for path in sorted(root.glob("*.jsonl")):
                load_file(path)
                if vid in found:
                    break
    return [found[vid] for vid in sorted(found)]


def _git_changed_paths(repo: Path, scope: str) -> list[str]:
    """Changed or untracked paths under scope (best effort when not a git checkout)."""
    import subprocess

    result = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", scope],
        cwd=str(repo),
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        return []
    paths: list[str] = []
    for entry in result.stdout.split("\0"):
        if len(entry) >= 4:
            paths.append(entry[3:])
    return paths


def run_shard(
    data_dir: str | Path,
    *,
    run_id: str,
    shard: int,
    wall_minutes: float = 300.0,
    max_audio_minutes: float = 0.0,
    artifact_dir: str | Path,
    channels_file: str | Path | None = None,
    log: Logger = print,
) -> dict[str, Any]:
    """Run one shard over its claimed rows and write its audit/merge artifact."""
    from .runner import run_backfill  # local import keeps module loading light

    data_path = Path(data_dir)
    out_dir = Path(artifact_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    state = load_claims_state(data_path)
    if str(state.get("run_id") or "") != str(run_id):
        raise RuntimeError(
            f"claims belong to run {state.get('run_id')!r}, not {run_id!r}; refusing to transcribe"
        )
    shard_count = max(1, int(state.get("shard_count") or 1))
    records = shard_claim_records(state, shard)
    claimed_ids = [str(record.get("video_id") or "") for record in records if record.get("video_id")]
    result: dict[str, Any] = {
        "run_id": str(run_id),
        "shard": int(shard),
        "shard_count": shard_count,
        "status": "skipped",
        "error": None,
        "rows_claimed": len(claimed_ids),
        "rows_processed": 0,
        "transcripts_written": 0,
        "transcript_ids": [],
        "failures_by_reason": {},
        "audio_minutes_done": 0.0,
        "chars_written": 0,
        "partial_chunks": 0,
        "partial_transcripts": 0,
        "wall_seconds": 0.0,
        "worker_wall_seconds": 0.0,
        "route_used": "none",
    }
    if not claimed_ids:
        atomic_write_json(out_dir / "result.json", result, indent=2)
        write_jsonl(out_dir / "transcript_rows.jsonl", [])
        atomic_write_json(out_dir / "catalog_updates.json", [], indent=2)
        log(f"[whisper-shards] shard {shard}: no claimed rows")
        return result

    baseline_catalog = load_catalog(catalog_path(data_path))
    per_shard_wall = max(0.0, float(wall_minutes)) / shard_count
    per_shard_audio = max(0.0, float(max_audio_minutes)) / shard_count
    started = time.monotonic()
    summary: dict[str, Any] = {}
    error: str | None = None
    exit_code = 0
    try:
        summary, exit_code = run_backfill(
            data_dir=data_path,
            channels_file=channels_file,
            channel_spec="all",
            months=12,
            max_transcripts=150,
            source="whisper",
            whisper=True,
            free_captions=False,
            whisper_max=0,
            whisper_max_audio_minutes=per_shard_audio,
            whisper_max_wall_minutes=per_shard_wall,
            whisper_realtime_factor=0.0,
            whisper_max_videos=0,
            whisper_claim_ids=claimed_ids,
            whisper_keep_failed_in_queue=True,
            whisper_skip_rss=True,
            whisper_skip_listing=True,
            resume=True,
            tubealfred_max_credits=0,
            apify_max_runs=0,
            supadata_max_credits=0,
            webdl_max_requests=0,
            proxy_max_tries=8,
            proxy_pool_size=120,
            log=log,
        )
    except Exception as exc:  # noqa: BLE001 - leave an artifact for the finalizer
        error = f"{type(exc).__name__}: {exc}"
        exit_code = 1
        log(f"[whisper-shards] shard {shard} failed: {error}")
    worker_wall = time.monotonic() - started
    local_catalog = load_catalog(catalog_path(data_path))
    success_ids = [
        vid
        for vid in claimed_ids
        if str((local_catalog.get(vid) or {}).get("transcript_status") or "") == "ok"
        and str((baseline_catalog.get(vid) or {}).get("transcript_status") or "") != "ok"
    ]
    transcript_rows = _read_transcript_rows_for_ids(data_path, local_catalog, success_ids)
    written_ids = [str(row.get("video_id") or "") for row in transcript_rows]
    # A catalog row may say ok only when its transcript row is really on disk.
    success_ids = [vid for vid in success_ids if vid in set(written_ids)]
    write_jsonl(out_dir / "transcript_rows.jsonl", transcript_rows)

    catalog_updates: list[dict] = []
    for vid in claimed_ids:
        local_row = local_catalog.get(vid)
        if local_row is None:
            continue
        baseline_row = baseline_catalog.get(vid)
        if baseline_row is not None and local_row == baseline_row:
            continue
        if str(local_row.get("transcript_status") or "") == "ok" and vid not in success_ids:
            # Never send an ok catalog update without a real transcript row.
            continue
        catalog_updates.append(local_row)
    atomic_write_json(out_dir / "catalog_updates.json", catalog_updates, indent=2)

    parts_dir = data_path / "whisper_parts"
    out_parts = out_dir / "whisper_parts"
    if out_parts.exists():
        shutil.rmtree(out_parts, ignore_errors=True)
    for vid in claimed_ids:
        if vid in success_ids:
            continue
        source = parts_dir / f"{vid}.json"
        if source.is_file():
            out_parts.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, out_parts / source.name)

    batch = summary.get("whisper_batch") if isinstance(summary.get("whisper_batch"), dict) else {}
    failures = {
        str(reason): int(count)
        for reason, count in (batch.get("failures_by_reason") or {}).items()
        if int(count or 0) > 0
    }
    result.update(
        {
            "status": "error" if error else "ok",
            "error": error,
            "rows_claimed": len(claimed_ids),
            "rows_processed": int((summary.get("totals") or {}).get("attempts") or 0),
            "transcripts_written": len(success_ids),
            "transcript_ids": success_ids,
            "failures_by_reason": dict(sorted(failures.items())),
            "audio_minutes_done": float(batch.get("audio_minutes") or 0.0),
            "chars_written": int(batch.get("chars_written") or 0),
            "partial_chunks": int(batch.get("partial_chunks") or 0),
            "partial_transcripts": int(batch.get("partial_transcripts") or 0),
            "wall_seconds": float(batch.get("wall_seconds") or 0.0),
            "worker_wall_seconds": round(worker_wall, 2),
            "route_used": str(batch.get("route_used") or "none"),
            "realtime_factor": batch.get("realtime_factor"),
            "exit_code": int(exit_code or 0),
        }
    )
    atomic_write_json(out_dir / "result.json", result, indent=2)
    log(
        f"[whisper-shards] shard {shard} done: claimed {result['rows_claimed']} | "
        f"transcripts {result['transcripts_written']} | audio {result['audio_minutes_done']:.2f} min | "
        f"wall {result['wall_seconds']:.1f}s | failures {result['failures_by_reason'] or 'none'}"
    )
    return result


def _artifact_dir_for(artifacts_dir: Path, run_id: str, shard: int) -> Path | None:
    for candidate in (
        artifacts_dir / f"whisper-shard-{run_id}-{shard}",
        artifacts_dir / f"shard-{shard}",
        artifacts_dir / str(shard),
    ):
        if candidate.is_dir():
            return candidate
    return None


def _audit_entry(
    shard: int,
    *,
    rows_claimed: int,
    status: str,
    result: dict[str, Any] | None,
    error: str | None = None,
) -> dict[str, Any]:
    result = result or {}
    return {
        "shard": int(shard),
        "status": status,
        "rows_claimed": int(rows_claimed),
        "rows_processed": int(result.get("rows_processed") or 0),
        "transcripts_written": int(result.get("transcripts_written") or 0),
        "failures_by_reason": dict(sorted((result.get("failures_by_reason") or {}).items())),
        "audio_minutes_done": round(float(result.get("audio_minutes_done") or 0.0), 2),
        "chars_written": int(result.get("chars_written") or 0),
        "partial_chunks": int(result.get("partial_chunks") or 0),
        "partial_transcripts": int(result.get("partial_transcripts") or 0),
        "wall_seconds": round(float(result.get("wall_seconds") or 0.0), 1),
        "worker_wall_seconds": round(float(result.get("worker_wall_seconds") or 0.0), 1),
        "route_used": result.get("route_used") or "none",
        "realtime_factor": result.get("realtime_factor"),
        "error": error if error is not None else result.get("error"),
    }


def finalize_run(
    data_dir: str | Path,
    *,
    run_id: str,
    shard_count: int | None = None,
    artifacts_dir: str | Path,
    run_url: str | None = None,
    log: Logger = print,
) -> dict[str, Any]:
    """Merge all shard artifacts once, release claims, and write the audit."""
    data_path = Path(data_dir)
    artifacts = Path(artifacts_dir)
    state = load_claims_state(data_path)
    state_claims = state.get("claims") if isinstance(state.get("claims"), dict) else {}
    expected_shards = max(
        1, min(MAX_SHARDS, int(shard_count or state.get("shard_count") or 1))
    )
    catalog = load_catalog(catalog_path(data_path))
    queue_before = state.get("queue_before")
    if queue_before is None:
        queue_before = len(whisper_work_rows(catalog))
    queue_before = int(queue_before)

    parts_out = data_path / "whisper_parts"
    entries: list[dict[str, Any]] = []
    for shard in range(expected_shards):
        shard_claims = [
            dict(claim)
            for claim in state_claims.values()
            if isinstance(claim, dict) and int(claim.get("shard") or 0) == shard
        ]
        claimed_ids = sorted(
            {
                str(claim.get("video_id") or "")
                for claim in shard_claims
                if claim.get("video_id")
            }
        )
        claimed_set = set(claimed_ids)
        found_dir = _artifact_dir_for(artifacts, run_id, shard)
        result_file = found_dir / "result.json" if found_dir else None
        if result_file is None or not result_file.is_file():
            entries.append(
                _audit_entry(
                    shard,
                    rows_claimed=len(claimed_ids),
                    status="missing",
                    result=None,
                    error="shard artifact missing (crashed or failed before upload); rows released for reclaim",
                )
            )
            log(
                f"[whisper-shards] shard {shard}: artifact missing; {len(claimed_ids)} claimed rows released for reclaim"
            )
            continue
        try:
            result = json.loads(result_file.read_text(encoding="utf-8"))
            if not isinstance(result, dict):
                raise ValueError("result.json is not an object")
        except (OSError, ValueError) as exc:
            entries.append(
                _audit_entry(
                    shard,
                    rows_claimed=len(claimed_ids),
                    status="missing",
                    result=None,
                    error=f"unreadable shard artifact: {exc}",
                )
            )
            continue

        if not claimed_ids:
            claimed_ids = [
                str(vid)
                for vid in (result.get("transcript_ids") or [])
                if str(vid)
            ]
            claimed_set = set(claimed_ids)

        transcript_file = found_dir / "transcript_rows.jsonl"
        transcript_rows = read_jsonl(transcript_file) if transcript_file.is_file() else []
        written_ids: set[str] = set()
        for row in transcript_rows:
            vid = str(row.get("video_id") or "")
            if not vid or (claimed_set and vid not in claimed_set):
                continue
            upsert_transcript(data_path, row)
            written_ids.add(vid)

        updates_file = found_dir / "catalog_updates.json"
        updates = []
        if updates_file.is_file():
            try:
                loaded_updates = json.loads(updates_file.read_text(encoding="utf-8"))
                if isinstance(loaded_updates, list):
                    updates = loaded_updates
            except (OSError, ValueError):
                updates = []
        for update in updates:
            if not isinstance(update, dict):
                continue
            vid = str(update.get("video_id") or "")
            if not vid:
                continue
            if claimed_set and vid not in claimed_set:
                continue
            current = catalog.get(vid)
            if current is None:
                continue
            incoming_status = str(update.get("transcript_status") or "")
            if incoming_status == "ok" and vid not in written_ids:
                continue
            if str(current.get("transcript_status") or "") == "ok" and incoming_status != "ok":
                continue
            merged, _ = merge_catalog({vid: current}, [update])
            if vid in merged:
                catalog[vid] = merged[vid]
            if vid in written_ids:
                try:
                    (parts_out / f"{vid}.json").unlink(missing_ok=True)
                except OSError:
                    pass

        # A partial chunk must not resurrect a transcript that another shard wrote.
        shard_parts = found_dir / "whisper_parts"
        if shard_parts.is_dir():
            for part_file in sorted(shard_parts.glob("*.json")):
                vid = part_file.stem
                if claimed_set and vid not in claimed_set:
                    continue
                if vid in written_ids:
                    continue
                current = catalog.get(vid)
                if current is None:
                    continue
                if str(current.get("transcript_status") or "") not in ("pending", "failed"):
                    continue
                parts_out.mkdir(parents=True, exist_ok=True)
                shutil.copy2(part_file, parts_out / part_file.name)

        entry = _audit_entry(
            shard,
            rows_claimed=len(claimed_ids) if claimed_set else int(result.get("rows_claimed") or 0),
            status=str(result.get("status") or "ok"),
            result=result,
            error=result.get("error"),
        )
        entry["transcripts_written"] = len(written_ids)
        entry["transcript_ids"] = sorted(written_ids)
        entries.append(entry)

    save_catalog(catalog_path(data_path), catalog)
    write_whisper_queue(data_path, catalog)
    remaining_rows = whisper_work_rows(catalog)
    queue_after = len(remaining_rows)
    queue_delta = queue_before - queue_after

    finished = utcnow_iso()
    released = len(state_claims)
    missing_claims = sum(entry["rows_claimed"] for entry in entries if entry["status"] == "missing")
    state.update(
        {
            "updated_at": finished,
            "finished_at": finished,
            "claims": {},
            "queue_after": queue_after,
            "released_claims": released,
            "released_missing_claims": missing_claims,
        }
    )
    save_claims_state(data_path, state)

    total_claimed = sum(entry["rows_claimed"] for entry in entries)
    total_processed = sum(entry["rows_processed"] for entry in entries)
    total_transcripts = sum(entry["transcripts_written"] for entry in entries)
    total_audio = round(sum(entry["audio_minutes_done"] for entry in entries), 2)
    total_chars = sum(entry["chars_written"] for entry in entries)
    total_partial = sum(entry["partial_chunks"] for entry in entries)
    failures: dict[str, int] = {}
    for entry in entries:
        for reason, count in (entry.get("failures_by_reason") or {}).items():
            failures[str(reason)] = failures.get(str(reason), 0) + int(count or 0)
    failures = dict(sorted(failures.items()))
    audio_seconds = sum(float(entry.get("audio_minutes_done") or 0.0) * 60.0 for entry in entries)
    shard_wall_sum = sum(float(entry.get("wall_seconds") or 0.0) for entry in entries)
    measured_rtf = round(shard_wall_sum / audio_seconds, 3) if audio_seconds > 0 else None
    queue_delta_ok = queue_delta == total_transcripts
    missing_shards = [entry["shard"] for entry in entries if entry["status"] == "missing"]
    if missing_shards:
        run_status = "degraded"
    elif total_claimed == 0:
        run_status = "skipped"
    else:
        run_status = "ok"
    skip_reason = None
    if run_status == "skipped":
        skip_reason = "queue_empty" if queue_before == 0 else "nothing_pending"
    elif run_status == "degraded":
        skip_reason = f"missing_shards: {missing_shards}"

    remaining_eff = sum(float(whisper_effective_seconds(row) or 0) for row in remaining_rows)
    remaining_raw = sum(float(row.get("duration") or 0) for row in remaining_rows)
    audit = {
        "updated_at": finished,
        "run_id": str(run_id),
        "run_url": run_url,
        "status": run_status,
        "shards_requested": expected_shards,
        "shards_completed": sum(1 for entry in entries if entry["status"] != "missing"),
        "queue": {
            "before": queue_before,
            "after": queue_after,
            "delta": queue_delta,
            "delta_equals_transcripts_written": queue_delta_ok,
            "before_effective_minutes": state.get("queue_before_effective_minutes"),
            "after_effective_minutes": round(remaining_eff / 60.0, 1),
        },
        "budget": state.get("budget") or {},
        "shards": entries,
        "totals": {
            "rows_claimed": total_claimed,
            "rows_processed": total_processed,
            "transcripts_written": total_transcripts,
            "failures_by_reason": failures,
            "audio_minutes_done": total_audio,
            "chars_written": total_chars,
            "partial_chunks": total_partial,
        },
        "realtime_factor": measured_rtf,
        "released_claims": released,
        "released_missing_claims": missing_claims,
    }
    atomic_write_json(audit_path(data_path), audit, indent=2)

    route_parts = sorted(
        {
            part
            for entry in entries
            for part in str(entry.get("route_used") or "").split("+")
            if part and part != "none"
        }
    )
    batch = {
        "resume": True,
        "audio_minutes": total_audio,
        "max_audio_minutes": float((state.get("budget") or {}).get("max_audio_minutes") or 0.0),
        "max_wall_minutes": float((state.get("budget") or {}).get("total_wall_minutes") or 0.0),
        "realtime_factor_used": (state.get("budget") or {}).get("realtime_factor_used"),
        "audio_budget_minutes": (state.get("budget") or {}).get("audio_budget_minutes"),
        "planned_audio_minutes": state.get("planned_audio_minutes"),
        "predicted_wall_minutes": (state.get("budget") or {}).get("predicted_wall_minutes"),
        "total_transcripts": total_transcripts,
        "videos_done": total_transcripts,
        "chars_written": total_chars,
        "partial_transcripts": sum(int(entry.get("partial_transcripts") or 0) for entry in entries),
        "partial_chunks": total_partial,
        "failures_by_reason": failures,
        "wall_seconds": round(max((float(entry.get("wall_seconds") or 0.0) for entry in entries), default=0.0), 1),
        "wall_minutes": round(
            max((float(entry.get("wall_seconds") or 0.0) for entry in entries), default=0.0) / 60.0, 2
        ),
        "realtime_factor": measured_rtf,
        "remaining": queue_after,
        "remaining_effective_minutes": round(remaining_eff / 60.0, 1),
        "remaining_raw_minutes": round(remaining_raw / 60.0, 1),
        "route_used": "+".join(route_parts) if route_parts else ("none" if total_transcripts == 0 else "direct"),
        "status": run_status,
        "skip_reason": skip_reason,
        "free_caption_transcripts": 0,
        "free_caption_attempts": 0,
        "free_caption_by_source": {},
        "free_caption_source_attempts": {},
        "free_caption_chars": 0,
        "free_caption_seconds": 0.0,
        "free_caption_wait_seconds": 0.0,
        "free_caption_stopped_reason": None,
        "free_caption_sources": [],
        "free_caption_unavailable": 0,
        "free_caption_unavailable_by_reason": {"no_captions": 0, "audio_only": 0},
        "skipped_captions_disabled": 0,
        "skipped_audio_only": 0,
        "shards_requested": expected_shards,
        "shards_completed": audit["shards_completed"],
        "shard_audit_file": f"data/youtube/{AUDIT_FILENAME}",
        "queue_before": queue_before,
        "queue_after": queue_after,
        "queue_delta": queue_delta,
        "queue_delta_equals_transcripts_written": queue_delta_ok,
    }
    payload = whisper_status_payload(
        {"status": run_status, "skip_reason": skip_reason, "whisper_batch": batch},
        run_id=str(run_id),
    )
    payload["shard_audit"] = {
        "shards": entries,
        "totals": audit["totals"],
        "queue": audit["queue"],
        "budget": audit["budget"],
    }
    write_whisper_status(data_path, payload)
    log(
        f"[whisper-shards] finalize run {run_id}: shards {audit['shards_completed']}/{expected_shards} | "
        f"claimed {total_claimed} | transcripts {total_transcripts} | failures {failures or 'none'} | "
        f"audio {total_audio:.2f} min | queue {queue_before}->{queue_after} "
        f"(delta {queue_delta}, equals transcripts: {queue_delta_ok}) | rtf {measured_rtf}"
    )
    return audit


def format_audit_summary(audit: dict[str, Any]) -> str:
    """Markdown table for GITHUB_STEP_SUMMARY and the final summary artifact."""
    queue = audit.get("queue") or {}
    totals = audit.get("totals") or {}
    budget = audit.get("budget") or {}
    lines = [
        "# Whisper shard drain summary",
        "",
        f"- Run: {audit.get('run_id')} ({audit.get('run_url') or 'local'})",
        f"- Status: {audit.get('status')} | shards: {audit.get('shards_completed')}/{audit.get('shards_requested')}",
        f"- Budget: wall {budget.get('total_wall_minutes')} min total "
        f"({budget.get('per_shard_wall_minutes')} min/shard), audio cap {budget.get('max_audio_minutes')} min, "
        f"audio budget {budget.get('audio_budget_minutes')} min, rtf used {budget.get('realtime_factor_used')}, "
        f"measured rtf {audit.get('realtime_factor')}",
        f"- Queue: {queue.get('before')} -> {queue.get('after')} (delta {queue.get('delta')}) | "
        f"queue delta equals transcripts written: {queue.get('delta_equals_transcripts_written')}",
        "",
        "| shard | rows claimed | rows processed | transcripts written | failures by reason | audio minutes done | wall seconds | status |",
        "| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |",
    ]
    for entry in audit.get("shards") or []:
        failures = ", ".join(f"{key} {value}" for key, value in (entry.get("failures_by_reason") or {}).items()) or "none"
        lines.append(
            f"| {entry.get('shard')} | {entry.get('rows_claimed')} | {entry.get('rows_processed')} | "
            f"{entry.get('transcripts_written')} | {failures} | {entry.get('audio_minutes_done')} | "
            f"{entry.get('wall_seconds')} | {entry.get('status')} |"
        )
    total_failures = ", ".join(f"{key} {value}" for key, value in (totals.get("failures_by_reason") or {}).items()) or "none"
    lines.extend(
        [
            f"| total | {totals.get('rows_claimed')} | {totals.get('rows_processed')} | "
            f"{totals.get('transcripts_written')} | {total_failures} | {totals.get('audio_minutes_done')} | | {audit.get('status')} |",
            "",
        ]
    )
    return "\n".join(lines)
