"""Per-claim status file for the claims batch runner.

``data/backtest/claims_batch_state.json`` stores the terminal status of every
claim the runner handled so the same card is never tested twice and a blocked
or no-signal claim is not retried in a loop.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATE_SCHEMA = "claims-batch-state-v1"
STATE_REL = "data/backtest/claims_batch_state.json"
TERMINAL_STATUSES = ("done", "no_signal", "blocked", "error")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def empty_state() -> dict[str, Any]:
    return {
        "schema": STATE_SCHEMA,
        "updated_at": None,
        "index_dirty": False,
        "claims": {},
        "last_run": None,
    }


def load_state(root: str | Path = ".") -> dict[str, Any]:
    path = Path(root) / STATE_REL
    state = empty_state()
    if not path.is_file():
        return state
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return state
    if not isinstance(raw, dict):
        return state
    state.update(raw)
    if not isinstance(state.get("claims"), dict):
        state["claims"] = {}
    state["schema"] = STATE_SCHEMA
    state["index_dirty"] = bool(state.get("index_dirty"))
    return state


def save_state(root: str | Path, state: dict[str, Any]) -> Path:
    path = Path(root) / STATE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(state)
    payload["schema"] = STATE_SCHEMA
    claims = payload.get("claims")
    if isinstance(claims, dict):
        payload["claims"] = {key: claims[key] for key in sorted(claims)}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)
    return path
