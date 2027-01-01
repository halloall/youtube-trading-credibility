"""Incremental backtest batch runner.

The runner finds claim clusters that have no spec/result yet, builds their
YAML specs with the existing spec generator, runs the ready specs, updates the
existing summary, appends the results index and records state so the same
claim or cluster is never tested twice.

Existing limits are reused unchanged from ``backtest.priority``:
``BATCH_CAP`` (40 new specs per run) and ``NON_CREDIBLE_PER_CHANNEL_CAP``
(8 new specs per non-credible creator), with the credible-creator policy
(no per-channel cap) from ``build_queue``.
"""

from __future__ import annotations

import importlib.util
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from backtest.priority import (
    BATCH_CAP,
    NON_CREDIBLE_PER_CHANNEL_CAP,
    build_queue,
)
from claims.cluster import select_top_clusters

STATE_SCHEMA = "backtest-incremental-state-v1"
STATE_REL = "data/backtest/incremental_state.json"
RESULTS_INDEX_REL = "data/backtest/results_index.parquet"

RESULTS_INDEX_COLUMNS = (
    "claim_id",
    "cluster_id",
    "channel",
    "spec_path",
    "run_status",
    "trades",
    "trades_2bp",
    "win_rate_5bp",
    "profit_factor_5bp",
    "total_return_5bp",
    "max_drawdown_5bp",
    "random_control_percentile_5bp",
    "matched_exit_random_control_percentile_5bp",
    "in_sample_return_5bp",
    "out_of_sample_return_5bp",
    "profit_factor_2bp",
    "total_return_2bp",
    "max_drawdown_2bp",
    "random_control_percentile_2bp",
    "matched_exit_random_control_percentile_2bp",
    "in_sample_return_2bp",
    "out_of_sample_return_2bp",
    "generated_at",
)

_RESULTS_INDEX_SCHEMA = pa.schema(
    [
        ("claim_id", pa.string()),
        ("cluster_id", pa.string()),
        ("channel", pa.string()),
        ("spec_path", pa.string()),
        ("run_status", pa.string()),
        ("trades", pa.int64()),
        ("trades_2bp", pa.int64()),
        ("win_rate_5bp", pa.float64()),
        ("profit_factor_5bp", pa.float64()),
        ("total_return_5bp", pa.float64()),
        ("max_drawdown_5bp", pa.float64()),
        ("random_control_percentile_5bp", pa.float64()),
        ("matched_exit_random_control_percentile_5bp", pa.float64()),
        ("in_sample_return_5bp", pa.float64()),
        ("out_of_sample_return_5bp", pa.float64()),
        ("profit_factor_2bp", pa.float64()),
        ("total_return_2bp", pa.float64()),
        ("max_drawdown_2bp", pa.float64()),
        ("random_control_percentile_2bp", pa.float64()),
        ("matched_exit_random_control_percentile_2bp", pa.float64()),
        ("in_sample_return_2bp", pa.float64()),
        ("out_of_sample_return_2bp", pa.float64()),
        ("generated_at", pa.string()),
    ]
)

_SPEC_GENERATOR_MODULE: Any | None = None


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _raw_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _load_spec_generator() -> Any:
    global _SPEC_GENERATOR_MODULE
    if _SPEC_GENERATOR_MODULE is None:
        path = Path(__file__).resolve().parents[2] / "scripts" / "backtest" / "make_specs.py"
        spec = importlib.util.spec_from_file_location("backtest_incremental_make_specs", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Cannot load spec generator at {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _SPEC_GENERATOR_MODULE = module
    return _SPEC_GENERATOR_MODULE


def _load_yaml_spec(path: Path) -> dict[str, Any]:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return {}
    return raw if isinstance(raw, dict) else {}


def claim_cluster_lookup(clusters_doc: dict[str, Any]) -> dict[str, str]:
    """Map every member and representative claim id to its cluster id."""
    lookup: dict[str, str] = {}
    for cluster in clusters_doc.get("clusters") or []:
        if not isinstance(cluster, dict):
            continue
        cluster_id = str(cluster.get("cluster_id") or "")
        if not cluster_id:
            continue
        members = [str(x) for x in (cluster.get("member_claim_ids") or []) if x]
        rep = cluster.get("representative_claim_id")
        if rep:
            members.append(str(rep))
        for claim_id in members:
            lookup[claim_id] = cluster_id
    return lookup


def _cluster_member_ids(cluster: dict[str, Any]) -> set[str]:
    members = {str(x) for x in (cluster.get("member_claim_ids") or []) if x}
    rep = cluster.get("representative_claim_id")
    if rep:
        members.add(str(rep))
    return members


def empty_state() -> dict[str, Any]:
    return {
        "schema": STATE_SCHEMA,
        "updated_at": None,
        "claims": {},
        "clusters": {},
        "last_run": None,
    }


def load_state(root: str | Path = ".") -> dict[str, Any]:
    root = Path(root)
    state = _raw_json(root / STATE_REL)
    if not state:
        return empty_state()
    base = empty_state()
    base.update(state)
    if not isinstance(base.get("claims"), dict):
        base["claims"] = {}
    if not isinstance(base.get("clusters"), dict):
        base["clusters"] = {}
    base["schema"] = STATE_SCHEMA
    return base


def save_state(root: str | Path, state: dict[str, Any]) -> Path:
    path = Path(root) / STATE_REL
    _write_json(path, state)
    return path


def sync_state_with_specs(
    root: str | Path,
    state: dict[str, Any],
    clusters_doc: dict[str, Any],
    *,
    now: str | None = None,
) -> bool:
    """Record every existing spec/result in state so old claims are not retested.

    Returns True when a new claim or cluster record was added or a previously
    untested claim now has a result.
    """
    root = Path(root)
    now = now or _now_iso()
    lookup = claim_cluster_lookup(clusters_doc)
    changed = False
    results_dir = root / "data" / "backtest"
    specs_dir = root / "specs"
    if not specs_dir.is_dir():
        return False
    for spec_path in sorted(specs_dir.glob("*.yaml")):
        raw = _load_yaml_spec(spec_path)
        claim_id = raw.get("claim_id")
        if not isinstance(claim_id, str) or not claim_id:
            continue
        spec_status = str(raw.get("status") or "ready")
        has_result = (results_dir / f"{claim_id}.json").is_file()
        if spec_status == "blocked":
            effective = "blocked"
            tested = False
        elif spec_status == "no_signal":
            effective = "no_signal"
            tested = True
        elif has_result:
            effective = "done"
            tested = True
        else:
            effective = "not_run"
            tested = False
        cluster_id = lookup.get(claim_id)
        rel_spec = spec_path.relative_to(root).as_posix()
        record = state["claims"].get(claim_id)
        if record is None:
            state["claims"][claim_id] = {
                "cluster_id": cluster_id,
                "spec_path": rel_spec,
                "status": effective,
                "tested": tested,
                "first_seen_at": now,
                "last_run_at": now if tested else None,
            }
            changed = True
            record = state["claims"][claim_id]
        else:
            if record.get("cluster_id") is None and cluster_id:
                record["cluster_id"] = cluster_id
                changed = True
            if record.get("spec_path") != rel_spec:
                record["spec_path"] = rel_spec
                changed = True
            if tested and not record.get("tested"):
                record["tested"] = True
                record["status"] = effective
                record["last_run_at"] = record.get("last_run_at") or now
                record.pop("error", None)
                changed = True
            elif not tested and record.get("status") in (None, "", "ready"):
                record["status"] = effective
                changed = True
        if cluster_id:
            cluster_record = state["clusters"].get(cluster_id)
            if cluster_record is None:
                state["clusters"][cluster_id] = {
                    "representative_claim_id": claim_id,
                    "spec_path": rel_spec,
                    "status": effective,
                    "tested": tested,
                }
                changed = True
            elif tested and not cluster_record.get("tested"):
                cluster_record["tested"] = True
                cluster_record["status"] = effective
                changed = True
    return changed


def select_new_clusters(
    root: str | Path = ".",
    state: dict[str, Any] | None = None,
    *,
    clusters_doc: dict[str, Any] | None = None,
    queue_doc: dict[str, Any] | None = None,
    overall_cap: int = BATCH_CAP,
    per_channel_cap: int = NON_CREDIBLE_PER_CHANNEL_CAP,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Select new waiting clusters with the existing priority and caps.

    A cluster is skipped when it is already covered by an existing spec/result
    (``build_queue``) or when its cluster id or any member claim id is already
    recorded in state.
    """
    root = Path(root)
    clusters_doc = clusters_doc or _raw_json(root / "data" / "claims" / "clusters.json")
    queue = queue_doc if queue_doc is not None else build_queue(root, clusters_doc)
    state = state or empty_state()
    state_claims = set((state.get("claims") or {}).keys())
    state_clusters = set((state.get("clusters") or {}).keys())
    excluded = {str(cid) for cid in (queue.get("excluded_cluster_ids") or [])}
    for cluster in clusters_doc.get("clusters") or []:
        if not isinstance(cluster, dict):
            continue
        cluster_id = str(cluster.get("cluster_id") or "")
        if not cluster_id:
            continue
        if cluster_id in state_clusters or (_cluster_member_ids(cluster) & state_claims):
            excluded.add(cluster_id)
    has_scorecards = (root / "data" / "scorecards" / "index.json").is_file()
    uncapped = set(queue.get("credible_channel_slugs") or []) if has_scorecards else set()
    priority = {str(k): int(v) for k, v in (queue.get("priority_by_cluster") or {}).items()}
    selected = select_top_clusters(
        clusters_doc,
        per_channel=per_channel_cap,
        overall=overall_cap,
        priority=priority,
        excluded=excluded,
        uncapped_channels=uncapped,
    )
    waiting = [row for row in (queue.get("clusters") or []) if row.get("status") == "waiting"]
    meta = {
        "clusters_total": int(queue.get("clusters_total") or 0),
        "clusters_eligible": int(queue.get("clusters_eligible") or 0),
        "clusters_waiting": len(waiting),
        "clusters_waiting_before": len(waiting),
        "already_tested_clusters": int(queue.get("already_tested_clusters") or 0),
        "skipped_black_band_repeat": int(queue.get("skipped_black_band_repeat") or 0),
        "incomplete_clusters": int(queue.get("incomplete_clusters") or 0),
        "credible_channel_slugs": sorted(uncapped),
        "non_credible_channel_slugs": sorted(
            str(row.get("channel_slug") or "")
            for row in (queue.get("channels") or [])
            if not row.get("credible") and row.get("channel_slug")
        ),
        "batch_cap": int(overall_cap),
        "non_credible_per_channel_cap": int(per_channel_cap),
        "excluded_cluster_count": len(excluded),
        "queue": queue,
    }
    return selected, meta


def _picked_claim_ids(clusters: list[dict[str, Any]]) -> list[str]:
    claims: set[str] = set()
    for cluster in clusters:
        claims.update(_cluster_member_ids(cluster))
    return sorted(claims)


def _create_specs(
    root: Path,
    selected: list[dict[str, Any]],
    state: dict[str, Any],
    *,
    now: str,
) -> list[dict[str, Any]]:
    generator = _load_spec_generator()
    created: list[dict[str, Any]] = []
    for cluster in selected:
        rep_id = str(cluster.get("representative_claim_id") or "")
        if not rep_id:
            continue
        spec_path = root / "specs" / f"{rep_id}.yaml"
        if spec_path.exists():
            continue
        spec = generator.generate_spec_for_cluster(cluster, root=root)
        spec_path.parent.mkdir(parents=True, exist_ok=True)
        spec_path.write_text(generator.yaml_text(spec), encoding="utf-8")
        rel_spec = spec_path.relative_to(root).as_posix()
        status = str(spec.get("status") or "ready")
        cluster_id = str(cluster.get("cluster_id") or "") or None
        members = sorted(_cluster_member_ids(cluster))
        record = {
            "claim_id": rep_id,
            "cluster_id": cluster_id,
            "channel": str(cluster.get("channel") or ""),
            "channel_slug": str(cluster.get("channel_slug") or ""),
            "spec_path": rel_spec,
            "status": status,
            "blocker": spec.get("blocker"),
            "indicator": spec.get("indicator"),
            "member_claim_ids": members,
        }
        state["claims"][rep_id] = {
            "cluster_id": cluster_id,
            "spec_path": rel_spec,
            "status": "blocked" if status == "blocked" else "not_run",
            "tested": False,
            "first_seen_at": now,
            "last_run_at": None,
            "member_claim_ids": members,
        }
        if cluster_id:
            state["clusters"][cluster_id] = {
                "representative_claim_id": rep_id,
                "spec_path": rel_spec,
                "status": state["claims"][rep_id]["status"],
                "tested": False,
            }
        created.append(record)
    return created


def find_pending_ready_specs(
    root: str | Path,
    state: dict[str, Any],
    clusters_doc: dict[str, Any],
) -> list[dict[str, Any]]:
    """Find ready specs without a result from an earlier capped batch."""
    root = Path(root)
    lookup = claim_cluster_lookup(clusters_doc)
    pending: list[dict[str, Any]] = []
    specs_dir = root / "specs"
    if not specs_dir.is_dir():
        return pending
    for spec_path in sorted(specs_dir.glob("*.yaml")):
        raw = _load_yaml_spec(spec_path)
        claim_id = raw.get("claim_id")
        if not isinstance(claim_id, str) or not claim_id:
            continue
        if str(raw.get("status") or "ready") != "ready":
            continue
        if (root / "data" / "backtest" / f"{claim_id}.json").is_file():
            continue
        record = state["claims"].get(claim_id) or {}
        if record.get("tested"):
            continue
        if record.get("status") == "error":
            continue
        cluster_id = record.get("cluster_id") or lookup.get(claim_id)
        pending.append(
            {
                "claim_id": claim_id,
                "cluster_id": cluster_id,
                "channel": str(raw.get("channel") or ""),
                "channel_slug": str(cluster_id or ""),
                "spec_path": spec_path.relative_to(root).as_posix(),
                "status": "ready",
                "pending": True,
            }
        )
    return pending


def _default_execute(
    spec_path: Path,
    root: Path,
    random_runs: int,
    seed: int,
) -> Any:
    from backtest.runner import build_result, write_result

    result = build_result(spec_path, root=root, random_runs=random_runs, seed=seed)
    write_result(result, root=root)
    return result


def _as_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number:
        return None
    return number


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def write_results_index(
    root: str | Path = ".",
    *,
    summary: dict[str, Any] | None = None,
    clusters_doc: dict[str, Any] | None = None,
    state: dict[str, Any] | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Write one row per spec to ``data/backtest/results_index.parquet``.

    Rows include blocked and not-run specs so every spec is visible, with
    nullable metrics. ``run_status`` is done, no_signal, blocked, not_run or
    error. The Parquet file uses zstd level 17.
    """
    root = Path(root)
    if summary is None:
        summary = _raw_json(root / "data" / "backtest" / "summary.json")
    if clusters_doc is None:
        clusters_doc = _raw_json(root / "data" / "claims" / "clusters.json")
    lookup = claim_cluster_lookup(clusters_doc)
    state_claims = (state or {}).get("claims") or {}
    for claim_id, record in state_claims.items():
        if isinstance(record, dict) and record.get("cluster_id") and claim_id not in lookup:
            lookup[str(claim_id)] = str(record["cluster_id"])
    rows: list[dict[str, Any]] = []
    for row in summary.get("specs") or []:
        if not isinstance(row, dict):
            continue
        claim_id = str(row.get("claim_id") or "")
        if not claim_id:
            continue
        run_status = str(row.get("status") or "")
        record = state_claims.get(claim_id) or {}
        if record.get("status") == "error" and run_status == "not_run":
            run_status = "error"
        rows.append(
            {
                "claim_id": claim_id,
                "cluster_id": lookup.get(claim_id) or record.get("cluster_id"),
                "channel": row.get("channel"),
                "spec_path": row.get("spec_path"),
                "run_status": run_status,
                "trades": _as_int(row.get("trades")),
                "trades_2bp": _as_int(row.get("low_cost_trades")),
                "win_rate_5bp": _as_float(row.get("win_rate")),
                "profit_factor_5bp": _as_float(row.get("profit_factor")),
                "total_return_5bp": _as_float(row.get("total_return")),
                "max_drawdown_5bp": _as_float(row.get("max_drawdown")),
                "random_control_percentile_5bp": _as_float(
                    row.get("random_control_percentile")
                ),
                "matched_exit_random_control_percentile_5bp": _as_float(
                    row.get("matched_exit_random_control_percentile")
                ),
                "in_sample_return_5bp": _as_float(row.get("in_sample_return")),
                "out_of_sample_return_5bp": _as_float(row.get("out_of_sample_return")),
                "profit_factor_2bp": _as_float(row.get("low_cost_profit_factor")),
                "total_return_2bp": _as_float(row.get("low_cost_total_return")),
                "max_drawdown_2bp": _as_float(row.get("low_cost_max_drawdown")),
                "random_control_percentile_2bp": _as_float(
                    row.get("low_cost_random_control_percentile")
                ),
                "matched_exit_random_control_percentile_2bp": _as_float(
                    row.get("low_cost_matched_exit_random_control_percentile")
                ),
                "in_sample_return_2bp": _as_float(row.get("low_cost_in_sample_return")),
                "out_of_sample_return_2bp": _as_float(
                    row.get("low_cost_out_of_sample_return")
                ),
                "generated_at": row.get("generated_at"),
            }
        )
    rows.sort(key=lambda r: r["claim_id"])
    table = pa.Table.from_pylist(rows, schema=_RESULTS_INDEX_SCHEMA)
    out = Path(output_path) if output_path else root / RESULTS_INDEX_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    pq.write_table(table, tmp, compression="zstd", compression_level=17)
    tmp.replace(out)
    try:
        rel = out.relative_to(root).as_posix()
    except ValueError:
        rel = str(out)
    return {
        "rows": len(rows),
        "path": rel,
        "bytes": out.stat().st_size,
        "compression": "zstd:17",
        "columns": list(RESULTS_INDEX_COLUMNS),
    }


def run_incremental_batch(
    root: str | Path = ".",
    *,
    max_wall_minutes: float = 25.0,
    random_runs: int = 200,
    seed: int = 20261229,
    overall_cap: int = BATCH_CAP,
    per_channel_cap: int = NON_CREDIBLE_PER_CHANNEL_CAP,
    execute: Callable[[Path, Path, int, int], Any] | None = None,
    monotonic_fn: Callable[[], float] | None = None,
    now_fn: Callable[[], str] | None = None,
    update_scorecards: bool = True,
) -> dict[str, Any]:
    """Run one incremental batch: select, build specs, run ready specs, index."""
    root = Path(root).resolve()
    now = now_fn or _now_iso
    monotonic = monotonic_fn or time.monotonic
    execute = execute or _default_execute
    started = monotonic()
    clusters_doc = _raw_json(root / "data" / "claims" / "clusters.json")
    state_path = root / STATE_REL
    state_existed = state_path.is_file()
    index_existed = (root / RESULTS_INDEX_REL).is_file()
    state = load_state(root)
    run_at = now()
    bootstrap_changed = sync_state_with_specs(root, state, clusters_doc, now=run_at)

    # Finish ready specs left from an earlier capped batch before making new ones.
    pending = find_pending_ready_specs(root, state, clusters_doc)
    selection_deferred = bool(pending)
    selected: list[dict[str, Any]] = []
    queue_meta: dict[str, Any] = {}
    if not selection_deferred:
        selected, queue_meta = select_new_clusters(
            root,
            state,
            clusters_doc=clusters_doc,
            overall_cap=overall_cap,
            per_channel_cap=per_channel_cap,
        )
    else:
        # Build queue metadata without selecting new clusters for the report.
        _, queue_meta = select_new_clusters(
            root,
            state,
            clusters_doc=clusters_doc,
            overall_cap=0,
            per_channel_cap=per_channel_cap,
        )
    picked_claims = _picked_claim_ids(selected)
    created = _create_specs(root, selected, state, now=run_at) if selected else []

    ready_new = [row for row in created if row["status"] == "ready"]
    ready_queue = list(pending) + ready_new
    ran: list[str] = []
    errors: list[dict[str, str]] = []
    deferred: list[str] = []
    wall_cap_seconds = float(max_wall_minutes) * 60.0 if max_wall_minutes else 0.0
    for index, item in enumerate(ready_queue):
        claim_id = str(item["claim_id"])
        record = state["claims"].get(claim_id)
        if record is None:
            record = {
                "cluster_id": item.get("cluster_id"),
                "spec_path": item.get("spec_path"),
                "status": "not_run",
                "tested": False,
                "first_seen_at": run_at,
                "last_run_at": None,
            }
            state["claims"][claim_id] = record
        if record.get("tested"):
            continue
        if wall_cap_seconds and (monotonic() - started) >= wall_cap_seconds:
            deferred = [str(x["claim_id"]) for x in ready_queue[index:]]
            break
        spec_path = root / str(item["spec_path"])
        try:
            execute(spec_path, root, random_runs, seed)
        except Exception as exc:  # keep the batch moving; state records the error
            message = f"{type(exc).__name__}: {exc}"
            record["status"] = "error"
            record["error"] = message
            record["tested"] = False
            errors.append({"claim_id": claim_id, "error": message})
            continue
        record["status"] = "done"
        record["tested"] = True
        record["last_run_at"] = now()
        record.pop("error", None)
        cluster_id = record.get("cluster_id")
        if cluster_id and cluster_id in state["clusters"]:
            state["clusters"][cluster_id]["status"] = "done"
            state["clusters"][cluster_id]["tested"] = True
        ran.append(claim_id)
    for claim_id in deferred:
        record = state["claims"].get(claim_id)
        if record is not None and not record.get("tested"):
            record["status"] = "not_run"
    deferred_ready = [
        item for item in ready_queue if str(item["claim_id"]) in set(deferred)
    ]

    created_ids = [str(row["claim_id"]) for row in created]
    blocked_count = sum(1 for row in created if row["status"] == "blocked")
    ready_created = sum(1 for row in created if row["status"] == "ready")
    changed = (
        (not state_existed)
        or (not index_existed)
        or bootstrap_changed
        or bool(created)
        or bool(ran)
        or bool(errors)
        or bool(deferred_ready and (pending or created))
    )
    wall_seconds = round(monotonic() - started, 2)
    base_result: dict[str, Any] = {
        "run_at": run_at,
        "no_op": not changed,
        "clusters_waiting_before": int(queue_meta.get("clusters_waiting_before") or 0),
        "clusters_picked": len(selected),
        "claims_picked": len(picked_claims),
        "picked_cluster_ids": [str(c.get("cluster_id") or "") for c in selected],
        "picked_claim_ids": picked_claims,
        "picked_clusters": [
            {
                "cluster_id": c.get("cluster_id"),
                "claim_id": c.get("representative_claim_id"),
                "channel": c.get("channel"),
                "channel_slug": c.get("channel_slug"),
                "claims": len(_cluster_member_ids(c)),
            }
            for c in selected
        ],
        "selection_deferred_for_pending": selection_deferred,
        "specs_created": len(created),
        "specs_blocked": blocked_count,
        "specs_ready_created": ready_created,
        "specs_ran": len(ran),
        "ran_claim_ids": ran,
        "specs_deferred": len(deferred_ready),
        "deferred_claim_ids": [str(x["claim_id"]) for x in deferred_ready],
        "errors": errors,
        "batch_cap": int(overall_cap),
        "non_credible_per_channel_cap": int(per_channel_cap),
        "max_wall_minutes": float(max_wall_minutes),
        "wall_seconds": wall_seconds,
        "specs_total": 0,
        "summary_counts": {},
        "results_index_rows": 0,
        "results_index_path": RESULTS_INDEX_REL,
        "results_index_bytes": None,
        "state_path": STATE_REL,
    }
    if not changed:
        existing_rows = 0
        index_path = root / RESULTS_INDEX_REL
        if index_path.is_file():
            try:
                existing_rows = pq.ParquetFile(index_path).metadata.num_rows
            except Exception:
                existing_rows = 0
        base_result["results_index_rows"] = existing_rows
        return base_result

    from backtest.runner import update_summary

    summary = update_summary(root)
    index_info = write_results_index(
        root,
        summary=summary,
        clusters_doc=clusters_doc,
        state=state,
    )
    if update_scorecards and ran:
        from scoring.scorecard import build_scorecards

        build_scorecards(root=root)
    state["updated_at"] = now()
    state["last_run"] = {
        "run_at": run_at,
        "clusters_waiting_before": base_result["clusters_waiting_before"],
        "clusters_picked": base_result["clusters_picked"],
        "claims_picked": base_result["claims_picked"],
        "picked_cluster_ids": base_result["picked_cluster_ids"],
        "specs_created": base_result["specs_created"],
        "specs_blocked": base_result["specs_blocked"],
        "specs_ready_created": base_result["specs_ready_created"],
        "specs_ran": base_result["specs_ran"],
        "ran_claim_ids": base_result["ran_claim_ids"],
        "specs_deferred": base_result["specs_deferred"],
        "deferred_claim_ids": base_result["deferred_claim_ids"],
        "errors": base_result["errors"],
        "results_index_rows": index_info["rows"],
        "results_index_bytes": index_info["bytes"],
        "wall_seconds": wall_seconds,
        "max_wall_minutes": float(max_wall_minutes),
    }
    save_state(root, state)
    base_result.update(
        {
            "specs_total": int(summary.get("count") or 0),
            "summary_counts": {
                "done": int(summary.get("done_count") or 0),
                "no_signal": int(summary.get("no_signal_count") or 0),
                "blocked": int(summary.get("blocked_count") or 0),
                "not_run": int(summary.get("not_run_count") or 0),
            },
            "results_index_rows": index_info["rows"],
            "results_index_bytes": index_info["bytes"],
            "results_index_compression": index_info["compression"],
            "created_specs": created,
            "wall_seconds": wall_seconds,
        }
    )
    return base_result
