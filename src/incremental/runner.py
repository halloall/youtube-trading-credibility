"""Claims batch runner: written rule card -> spec -> backtest -> results index.

One run finds written rule cards (``docs/strategies/<claim_id>.md``) that have
no result yet, builds the spec from the card when the card is complete, runs
the backtest with the existing engine, and writes the result to
``data/backtest/<claim_id>.json``, ``data/backtest/summary.json``,
``data/backtest/results_index.parquet`` and the spec status files
(``specs/<claim_id>.yaml``).

The runner is idempotent and resumable:

- a claim with a result, a blocked spec, or a terminal status in
  ``data/backtest/claims_batch_state.json`` is skipped, so a second run does
  no work and changes nothing;
- a blocked or no-signal claim stays terminal and is not retried in a loop;
- a testable claim without a written rule card is skipped with the reason
  ``missing_rule_card``;
- a wall-clock cap defers the remaining cards to the next run.

It reuses the existing engine and rules unchanged: no threshold, cap, cost or
band value is defined or changed here.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable

import pyarrow.parquet as pq
import yaml

from backtest.incremental import RESULTS_INDEX_REL, claim_cluster_lookup, write_results_index
from backtest.spec import validate_spec

from .cards import (
    build_spec_from_card,
    card_rel_path,
    discover_card_paths,
    load_rule_card,
    yaml_text,
)
from .state import (
    STATE_REL,
    TERMINAL_STATUSES,
    load_state,
    now_iso,
    save_state,
)

__all__ = ["RESULTS_INDEX_REL", "STATE_REL", "run_claims_batch"]


def _raw_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _one_line(value: Any) -> str:
    return " ".join(str(value or "").split())


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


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


def _load_claims(root: Path) -> dict[str, dict[str, Any]]:
    path = root / "data" / "claims" / "index.jsonl"
    claims: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return claims
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if not text:
                continue
            try:
                record = json.loads(text)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            claim_id = record.get("claim_id")
            if isinstance(claim_id, str) and claim_id:
                claims[claim_id] = record
    return claims


def _load_specs(root: Path) -> dict[str, dict[str, Any]]:
    specs: dict[str, dict[str, Any]] = {}
    specs_dir = root / "specs"
    if not specs_dir.is_dir():
        return specs
    for path in sorted(specs_dir.glob("*.yaml")):
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        if not isinstance(raw, dict):
            continue
        claim_id = raw.get("claim_id")
        if not isinstance(claim_id, str) or not claim_id:
            continue
        specs[claim_id] = {
            "status": str(raw.get("status") or "ready"),
            "blocked_reason": raw.get("blocked_reason"),
            "blocker": raw.get("blocker"),
            "spec_path": f"specs/{path.name}",
        }
    return specs


def _load_existing_status(root: Path) -> tuple[dict[str, str], dict[str, str]]:
    summary = _raw_json(root / "data" / "backtest" / "summary.json")
    summary_status: dict[str, str] = {}
    for row in summary.get("specs") or []:
        if isinstance(row, dict) and isinstance(row.get("claim_id"), str) and row.get("claim_id"):
            summary_status[str(row["claim_id"])] = str(row.get("status") or "")
    index_status: dict[str, str] = {}
    index_path = root / RESULTS_INDEX_REL
    if index_path.is_file():
        try:
            table = pq.read_table(index_path, columns=["claim_id", "run_status"])
        except Exception:
            table = None
        if table is not None:
            for row in table.to_pylist():
                claim_id = row.get("claim_id")
                if isinstance(claim_id, str) and claim_id:
                    index_status[claim_id] = str(row.get("run_status") or "")
    return summary_status, index_status


def _existing_skip(
    claim_id: str,
    *,
    root: Path,
    state: dict[str, Any],
    summary_status: dict[str, str],
    index_status: dict[str, str],
    specs: dict[str, dict[str, Any]],
    cards_only: bool = False,
) -> tuple[str, str] | None:
    """Return (reason, detail) when a claim must not be processed again."""
    record = state["claims"].get(claim_id)
    if isinstance(record, dict):
        status = str(record.get("status") or "")
        if status in TERMINAL_STATUSES:
            detail = f"Recorded as {status} in {STATE_REL}; not retried."
            reason = str(record.get("reason") or "").strip()
            if reason and status in ("blocked", "error"):
                detail = f"{detail} {_one_line(reason)}"
            return f"already_{status}", detail
        if cards_only and status == "spec_ready":
            return (
                "already_ready_spec",
                f"Ready spec exists for {claim_id}; cards-only mode does not write it again.",
            )

    spec = specs.get(claim_id) or {}
    spec_status = str(spec.get("status") or "")
    status = index_status.get(claim_id) or summary_status.get(claim_id) or ""
    result_path = root / "data" / "backtest" / f"{claim_id}.json"

    if status == "no_signal" or spec_status == "no_signal":
        return "already_no_signal", f"No-signal spec or result exists for {claim_id}; not retried."
    if result_path.is_file() or status == "done":
        return (
            "already_has_result",
            f"Result exists at data/backtest/{claim_id}.json or in the results index; not retested.",
        )
    if status == "blocked" or spec_status == "blocked":
        reason = _one_line(spec.get("blocked_reason") or "blocked spec exists")
        return "already_blocked", f"Blocked: {reason}"
    return None


def _write_text_if_changed(path: Path, text: str) -> bool:
    if path.is_file():
        try:
            if path.read_text(encoding="utf-8") == text:
                return False
        except OSError:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)
    return True


def _write_result_json(result: dict[str, Any], root: Path, claim_id: str) -> bool:
    path = root / "data" / "backtest" / f"{claim_id}.json"
    text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    return _write_text_if_changed(path, text)


def _with_no_signal_status(spec: dict[str, Any], signal_count: int) -> dict[str, Any]:
    raw = dict(spec)
    raw["status"] = "no_signal"
    raw["signal_count"] = int(signal_count)
    return validate_spec(raw)


def _result_summary(claim_id: str, result: dict[str, Any]) -> dict[str, Any]:
    metrics = result.get("metrics") or {}
    scenarios = result.get("cost_scenarios") or {}
    low_metrics = ((scenarios.get("2") or {}).get("metrics") or {}) if isinstance(scenarios, dict) else {}
    return {
        "claim_id": claim_id,
        "trades": _as_int(metrics.get("trades")),
        "profit_factor_5bp": _as_float(metrics.get("profit_factor")),
        "profit_factor_2bp": _as_float(low_metrics.get("profit_factor")),
        "total_return_5bp": _as_float(metrics.get("total_return")),
        "total_return_2bp": _as_float(low_metrics.get("total_return")),
    }


def _default_execute(spec_path: Path, root: Path, random_runs: int, seed: int) -> dict[str, Any]:
    from backtest.runner import build_result

    return build_result(spec_path, root=root, random_runs=random_runs, seed=seed)


def _summary_counts(summary: dict[str, Any]) -> tuple[int, dict[str, int]]:
    counts = {
        "done": int(summary.get("done_count") or 0),
        "no_signal": int(summary.get("no_signal_count") or 0),
        "blocked": int(summary.get("blocked_count") or 0),
        "not_run": int(summary.get("not_run_count") or 0),
    }
    return int(summary.get("count") or 0), counts


def run_claims_batch(
    root: str | Path = ".",
    *,
    max_wall_minutes: float = 25.0,
    random_runs: int = 200,
    seed: int = 20261229,
    execute: Callable[[Path, Path, int, int], Any] | None = None,
    monotonic_fn: Callable[[], float] | None = None,
    now_fn: Callable[[], str] | None = None,
    cards_only: bool = False,
) -> dict[str, Any]:
    """Run one claims batch: find cards, build specs, run backtests, index.

    With ``cards_only=True`` the runner builds and writes specs only: ready
    specs are recorded as ``spec_ready`` (not terminal) so the next normal run
    tests them, and blocked cards are recorded as ``blocked`` as usual.
    """
    root = Path(root).resolve()
    now = now_fn or now_iso
    monotonic = monotonic_fn or time.monotonic
    execute = execute or _default_execute
    started = monotonic()
    run_at = now()

    state = load_state(root)
    claims = _load_claims(root)
    specs = _load_specs(root)
    summary_status, index_status = _load_existing_status(root)
    clusters_doc = _raw_json(root / "data" / "claims" / "clusters.json")
    cluster_lookup = claim_cluster_lookup(clusters_doc)
    card_paths = discover_card_paths(root)
    card_ids = {path.stem for path in card_paths}

    skipped: list[dict[str, str]] = []
    pending: list[Path] = []
    for path in card_paths:
        claim_id = path.stem
        skip = _existing_skip(
            claim_id,
            root=root,
            state=state,
            summary_status=summary_status,
            index_status=index_status,
            specs=specs,
            cards_only=cards_only,
        )
        if skip is not None:
            skipped.append({"claim_id": claim_id, "reason": skip[0], "detail": skip[1]})
            continue
        if claim_id not in claims:
            skipped.append(
                {
                    "claim_id": claim_id,
                    "reason": "claim_not_found",
                    "detail": f"No claim record for {claim_id} in data/claims/index.jsonl.",
                }
            )
            continue
        pending.append(path)

    testable_ids = sorted(
        claim_id for claim_id, claim in claims.items() if claim.get("testability") == "testable"
    )
    for claim_id in testable_ids:
        if claim_id in card_ids:
            continue
        skip = _existing_skip(
            claim_id,
            root=root,
            state=state,
            summary_status=summary_status,
            index_status=index_status,
            specs=specs,
            cards_only=cards_only,
        )
        if skip is not None:
            skipped.append({"claim_id": claim_id, "reason": skip[0], "detail": skip[1]})
            continue
        skipped.append(
            {
                "claim_id": claim_id,
                "reason": "missing_rule_card",
                "detail": (
                    f"No written rule card at {card_rel_path(claim_id)}; "
                    "the claim is skipped until a card is written."
                ),
            }
        )

    pending_before = len(pending)
    wall_cap_seconds = float(max_wall_minutes) * 60.0 if max_wall_minutes > 0 else 0.0
    changed = False
    worked: list[dict[str, Any]] = []
    ran_ids: list[str] = []
    no_signal_ids: list[str] = []
    blocked_ids: list[str] = []
    ready_spec_ids: list[str] = []
    error_ids: list[str] = []
    deferred_ids: list[str] = []
    specs_written: list[str] = []
    results_written: list[str] = []
    new_results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for index, path in enumerate(pending):
        if wall_cap_seconds and (monotonic() - started) >= wall_cap_seconds:
            deferred_ids = [item.stem for item in pending[index:]]
            break
        claim_id = path.stem
        claim = claims[claim_id]
        card = load_rule_card(path)
        spec, blocked_reason = build_spec_from_card(card, claim, root=root)
        spec_rel = f"specs/{claim_id}.yaml"
        spec_path = root / spec_rel
        if _write_text_if_changed(spec_path, yaml_text(spec)):
            specs_written.append(spec_rel)
            changed = True

        previous = state["claims"].get(claim_id)
        first_seen = (
            previous.get("first_seen_at") if isinstance(previous, dict) else None
        ) or run_at
        record: dict[str, Any] = {
            "card_path": card_rel_path(claim_id),
            "card_sha256": card.sha256,
            "spec_path": spec_rel,
            "cluster_id": cluster_lookup.get(claim_id),
            "status": None,
            "tested": False,
            "reason": None,
            "blocker": None,
            "result_path": None,
            "first_seen_at": first_seen,
            "last_run_at": None,
        }

        if blocked_reason is not None:
            record.update(
                {
                    "status": "blocked",
                    "blocker": spec.get("blocker"),
                    "reason": blocked_reason,
                }
            )
            blocked_ids.append(claim_id)
            worked.append({"claim_id": claim_id, "outcome": "blocked", "reason": blocked_reason})
        elif cards_only:
            record.update(
                {
                    "status": "spec_ready",
                    "tested": False,
                    "reason": None,
                }
            )
            ready_spec_ids.append(claim_id)
            worked.append({"claim_id": claim_id, "outcome": "spec_ready"})
        else:
            try:
                result = execute(spec_path, root, random_runs, seed)
                if not isinstance(result, dict):
                    raise ValueError("execute must return a result dict")
                metrics = result.get("metrics") or {}
                trades = _as_int(metrics.get("trades")) or 0
                result_rel = f"data/backtest/{claim_id}.json"
                if trades <= 0:
                    signal_count = _as_int(metrics.get("signals_total")) or 0
                    no_signal_spec = _with_no_signal_status(spec, signal_count)
                    if _write_text_if_changed(spec_path, yaml_text(no_signal_spec)):
                        if spec_rel not in specs_written:
                            specs_written.append(spec_rel)
                        changed = True
                    if _write_result_json(result, root, claim_id):
                        results_written.append(result_rel)
                        changed = True
                    record.update(
                        {
                            "status": "no_signal",
                            "tested": True,
                            "result_path": result_rel,
                            "reason": "No trades in the test window.",
                        }
                    )
                    no_signal_ids.append(claim_id)
                    worked.append({"claim_id": claim_id, "outcome": "no_signal", "trades": 0})
                else:
                    if _write_result_json(result, root, claim_id):
                        results_written.append(result_rel)
                        changed = True
                    record.update(
                        {
                            "status": "done",
                            "tested": True,
                            "result_path": result_rel,
                        }
                    )
                    ran_ids.append(claim_id)
                    new_results.append(_result_summary(claim_id, result))
                    worked.append({"claim_id": claim_id, "outcome": "done", "trades": trades})
            except Exception as exc:  # keep the batch moving; state records the error
                message = f"{type(exc).__name__}: {exc}"
                record.update({"status": "error", "tested": False, "reason": message})
                error_ids.append(claim_id)
                errors.append({"claim_id": claim_id, "error": message})
                worked.append({"claim_id": claim_id, "outcome": "error", "reason": message})

        record["last_run_at"] = now()
        state["claims"][claim_id] = record
        state["index_dirty"] = True
        state["updated_at"] = now()
        save_state(root, state)
        changed = True

    index_info: dict[str, Any] = {"rows": 0, "bytes": None, "path": RESULTS_INDEX_REL}
    summary_counts: dict[str, int] = {}
    specs_total = 0
    if changed or state.get("index_dirty"):
        from backtest.runner import update_summary

        summary = update_summary(root)
        index_info = write_results_index(
            root,
            summary=summary,
            clusters_doc=clusters_doc,
            state=state,
        )
        specs_total, summary_counts = _summary_counts(summary)
        state["index_dirty"] = False
        state["updated_at"] = now()
        state["last_run"] = {
            "run_at": run_at,
            "cards_only": bool(cards_only),
            "handled_claims": len(worked),
            "claims_tested": len(ran_ids) + len(no_signal_ids),
            "ran_claim_ids": ran_ids,
            "no_signal_claim_ids": no_signal_ids,
            "blocked_claim_ids": blocked_ids,
            "ready_spec_claim_ids": ready_spec_ids,
            "error_claim_ids": error_ids,
            "deferred_claim_ids": deferred_ids,
            "skipped_counts": dict(sorted(Counter(item["reason"] for item in skipped).items())),
            "results_index_rows": index_info["rows"],
            "results_index_bytes": index_info["bytes"],
            "wall_seconds": round(monotonic() - started, 2),
            "max_wall_minutes": float(max_wall_minutes),
        }
        save_state(root, state)
        changed = True
        no_op = False
    else:
        no_op = True
        summary = _raw_json(root / "data" / "backtest" / "summary.json")
        if summary:
            specs_total, summary_counts = _summary_counts(summary)
        index_path = root / RESULTS_INDEX_REL
        if index_path.is_file():
            try:
                rows = pq.ParquetFile(index_path).metadata.num_rows
            except Exception:
                rows = 0
            index_info = {
                "rows": int(rows),
                "bytes": index_path.stat().st_size,
                "path": RESULTS_INDEX_REL,
            }

    skipped_counts = dict(sorted(Counter(item["reason"] for item in skipped).items()))
    return {
        "run_at": run_at,
        "no_op": no_op,
        "changed": changed,
        "cards_only": bool(cards_only),
        "cards_total": len(card_paths),
        "testable_claims_total": len(testable_ids),
        "pending_before": pending_before,
        "handled_claims": len(worked),
        "claims_tested": len(ran_ids) + len(no_signal_ids),
        "ran_claim_ids": ran_ids,
        "no_signal_claim_ids": no_signal_ids,
        "blocked_claim_ids": blocked_ids,
        "ready_spec_claim_ids": ready_spec_ids,
        "error_claim_ids": error_ids,
        "deferred_claim_ids": deferred_ids,
        "errors": errors,
        "new_results": new_results,
        "handled": worked,
        "specs_written": specs_written,
        "results_written": results_written,
        "skipped_counts": skipped_counts,
        "missing_rule_card_claim_ids": [
            item["claim_id"] for item in skipped if item["reason"] == "missing_rule_card"
        ],
        "skipped": skipped,
        "max_wall_minutes": float(max_wall_minutes),
        "wall_seconds": round(monotonic() - started, 2),
        "summary_counts": summary_counts,
        "specs_total": specs_total,
        "results_index_path": RESULTS_INDEX_REL,
        "results_index_rows": int(index_info.get("rows") or 0),
        "results_index_bytes": index_info.get("bytes"),
        "state_path": STATE_REL,
    }
