"""Manifest helpers. data/manifest.json is tracked in git and describes every dataset."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def manifest_path(repo_root: Path) -> Path:
    return Path(repo_root) / "data" / "manifest.json"


def load_manifest(repo_root: Path) -> dict:
    path = manifest_path(repo_root)
    if path.exists():
        return json.loads(path.read_text())
    return {"schema": 1, "generated_at": None, "constituents": None, "datasets": {}, "samples": {}}


def save_manifest(manifest: dict, repo_root: Path) -> Path:
    path = manifest_path(repo_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest["generated_at"] = now_utc()
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".manifest-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as fh:
            json.dump(manifest, fh, separators=(",", ":"), sort_keys=False)
            fh.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def update_dataset(repo_root: Path, key: str, entry: dict) -> dict:
    manifest = load_manifest(repo_root)
    entry = dict(entry)
    entry.setdefault("updated_at", now_utc())
    manifest.setdefault("datasets", {})[key] = entry
    save_manifest(manifest, repo_root)
    return manifest
