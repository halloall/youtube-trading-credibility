"""Storage rule for large data files: git up to 100 MiB, GitHub Releases above it.

A stored Parquet file whose compressed size is at or below ``GIT_FILE_LIMIT_BYTES``
stays in the repository at its normal path. A file above the limit is published
as a GitHub Release asset and removed from the working tree so it never enters
plain git. ``data/releases/index.json`` stays small and in the repository; each
entry names the release tag, asset name, row count and date range.

The limit is 100 MiB (104,857,600 bytes), GitHub's per-file limit.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import requests

GIT_FILE_LIMIT_BYTES = 100 * 1024 * 1024
RELEASE_INDEX_RELPATH = Path("data") / "releases" / "index.json"
DEFAULT_REPO = "halloall/youtube-trading-credibility"
RULE_TEXT = (
    "Files at or below 100 MiB (104,857,600 bytes) after compression stay in git "
    "at their normal path. Files above that limit are published as GitHub Release "
    "assets; this index names the release tag, asset name, row count and date range "
    "for each one."
)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def release_index_path(root: str | Path) -> Path:
    return Path(root) / RELEASE_INDEX_RELPATH


def load_release_index(root: str | Path) -> dict[str, Any]:
    path = release_index_path(root)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("files"), list):
            return data
    return {
        "schema": 1,
        "rule": RULE_TEXT,
        "limit_bytes": GIT_FILE_LIMIT_BYTES,
        "files": [],
    }


def save_release_index(root: str | Path, index: dict[str, Any]) -> Path:
    path = release_index_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(index)
    payload.setdefault("schema", 1)
    payload["rule"] = RULE_TEXT
    payload["limit_bytes"] = GIT_FILE_LIMIT_BYTES
    payload["files"] = sorted(
        list(payload.get("files") or []),
        key=lambda item: str(item.get("path", "")),
    )
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".index-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def needs_release(path: str | Path) -> bool:
    return Path(path).stat().st_size > GIT_FILE_LIMIT_BYTES


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _api_headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _get_or_create_release(
    repo: str,
    tag: str,
    token: str,
    *,
    release_name: str | None = None,
    body: str | None = None,
) -> dict[str, Any]:
    api = f"https://api.github.com/repos/{repo}/releases"
    headers = _api_headers(token)
    response = requests.get(f"{api}/tags/{tag}", headers=headers, timeout=30)
    if response.status_code == 200:
        return response.json()
    if response.status_code != 404:
        raise RuntimeError(
            f"GitHub release lookup failed for tag {tag}: HTTP {response.status_code} {response.text[:300]}"
        )
    response = requests.post(
        api,
        headers=headers,
        json={
            "tag_name": tag,
            "name": release_name or tag,
            "body": body or RULE_TEXT,
        },
        timeout=30,
    )
    if response.status_code not in (200, 201):
        raise RuntimeError(
            f"GitHub release create failed for tag {tag}: HTTP {response.status_code} {response.text[:300]}"
        )
    return response.json()


def publish_if_large(
    root: str | Path,
    path: str | Path,
    *,
    rows: int,
    date_range: list[str] | tuple[str, ...],
    release_tag: str | None = None,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    source: str | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    """Enforce the storage rule for one written Parquet file.

    Returns ``{"release": False, ...}`` when the file stays in git. When the file
    is above the limit, uploads it to a GitHub Release, writes an index entry
    (release tag, asset name, row count, date range) under ``data/releases`` and
    removes the local file so it is never committed.
    """
    root_path = Path(root).resolve()
    file_path = Path(path).resolve()
    if not file_path.exists():
        raise FileNotFoundError(file_path)
    size = file_path.stat().st_size
    if size <= GIT_FILE_LIMIT_BYTES:
        return {
            "release": False,
            "bytes": size,
            "limit_bytes": GIT_FILE_LIMIT_BYTES,
            "path": file_path.relative_to(root_path).as_posix(),
        }

    resolved_token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not resolved_token:
        raise RuntimeError(
            f"{file_path.relative_to(root_path)} is {size} bytes, above the "
            f"{GIT_FILE_LIMIT_BYTES}-byte git limit. Set GITHUB_TOKEN to publish "
            "it as a GitHub Release asset."
        )
    try:
        relative = file_path.relative_to(root_path).as_posix()
    except ValueError as exc:
        raise RuntimeError(f"{file_path} is not inside repository root {root_path}") from exc
    tag = release_tag or f"price-data-{datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
    asset_name = relative.replace("/", "__")
    release = _get_or_create_release(
        repo,
        tag,
        resolved_token,
        release_name=f"Price data {tag}",
        body=(
            "Large price-data files (>100 MiB compressed) stored as Release assets. "
            "See data/releases/index.json in the repository for release tag, asset "
            "name, row count and date range."
        ),
    )
    upload_url = str(release.get("upload_url", "")).split("{", 1)[0]
    if not upload_url:
        raise RuntimeError(f"GitHub release {tag} has no upload_url")
    headers = _api_headers(resolved_token)
    headers["Content-Type"] = "application/octet-stream"
    response = requests.post(
        upload_url,
        headers=headers,
        params={"name": asset_name},
        data=file_path.read_bytes(),
        timeout=900,
    )
    if response.status_code not in (200, 201):
        raise RuntimeError(
            f"GitHub release asset upload failed for {asset_name}: "
            f"HTTP {response.status_code} {response.text[:300]}"
        )
    asset = response.json()
    digest = _sha256(file_path)
    entry = {
        "path": relative,
        "release_tag": tag,
        "asset_name": asset_name,
        "rows": int(rows),
        "date_range": [str(value) for value in date_range],
        "bytes": size,
        "sha256": digest,
        "compression": {"codec": "zstd", "level": 17},
        "source": source,
        "download_url": asset.get("browser_download_url"),
        "created_at": now_utc(),
    }
    index = load_release_index(root_path)
    index["files"] = [
        item for item in index.get("files", []) if item.get("path") != relative
    ]
    index["files"].append(entry)
    save_release_index(root_path, index)
    file_path.unlink()
    log(f"[release] {relative} ({size} bytes) -> Release {tag} asset {asset_name}")
    return {"release": True, **entry}
