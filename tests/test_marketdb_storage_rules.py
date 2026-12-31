"""Offline tests for the 100 MiB storage rule and GitHub Release index."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from marketdb import releases as rl


class _Response:
    def __init__(self, status_code: int, payload: dict | None = None, text: str = ""):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text

    def json(self) -> dict:
        return self._payload


def test_small_file_stays_in_git_and_no_index_entry(tmp_path):
    rel = Path("data/intraday/interval=1h/symbol=TEST/part.parquet")
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_bytes(b"small parquet")
    result = rl.publish_if_large(
        tmp_path, path, rows=7, date_range=["2026-01-01T00:00:00+00:00", "2026-01-01T06:00:00+00:00"]
    )
    assert result["release"] is False
    assert result["bytes"] == len(b"small parquet")
    assert path.exists()
    index = rl.load_release_index(tmp_path)
    assert index["files"] == []
    assert index["limit_bytes"] == 100 * 1024 * 1024


def test_large_file_without_token_fails_and_keeps_file(tmp_path, monkeypatch):
    rel = Path("data/intraday/interval=1h/symbol=BIG/part.parquet")
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_bytes(b"x" * 11)
    monkeypatch.setattr(rl, "GIT_FILE_LIMIT_BYTES", 10)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="GitHub Release"):
        rl.publish_if_large(
            tmp_path, path, rows=3, date_range=["2026-01-01", "2026-01-02"], token=None
        )
    assert path.exists()
    assert rl.load_release_index(tmp_path)["files"] == []


def test_large_file_uploads_to_release_writes_index_and_removes_local_file(tmp_path, monkeypatch):
    rel = Path("data/intraday/interval=1h/symbol=BIG/part.parquet")
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    content = b"x" * 11
    path.write_bytes(content)
    monkeypatch.setattr(rl, "GIT_FILE_LIMIT_BYTES", 10)
    calls: list[tuple[str, dict]] = []

    def fake_get(url, headers=None, timeout=None):
        calls.append(("GET", {"url": url}))
        assert url.endswith("/releases/tags/price-data-2026-12-31")
        return _Response(404)

    def fake_post(url, headers=None, json=None, data=None, params=None, timeout=None):
        calls.append(("POST", {"url": url, "json": json, "params": params, "len": len(data or b"")}))
        if url.endswith("/releases"):
            return _Response(
                201,
                {
                    "tag_name": "price-data-2026-12-31",
                    "upload_url": "https://uploads.github.com/repos/o/r/releases/1/assets{?name,label}",
                },
            )
        assert url == "https://uploads.github.com/repos/o/r/releases/1/assets"
        assert params == {"name": "data__intraday__interval=1h__symbol=BIG__part.parquet"}
        assert data == content
        return _Response(
            201,
            {"browser_download_url": "https://github.com/o/r/releases/download/price-data-2026-12-31/asset"},
        )

    monkeypatch.setattr(rl.requests, "get", fake_get)
    monkeypatch.setattr(rl.requests, "post", fake_post)

    result = rl.publish_if_large(
        tmp_path,
        path,
        rows=42,
        date_range=["2020-01-01T00:00:00+00:00", "2026-12-31T00:00:00+00:00"],
        release_tag="price-data-2026-12-31",
        token="test-token",
        source="test",
        log=lambda _line: None,
    )
    assert result["release"] is True
    assert result["release_tag"] == "price-data-2026-12-31"
    assert result["asset_name"] == "data__intraday__interval=1h__symbol=BIG__part.parquet"
    assert result["rows"] == 42
    assert result["date_range"] == ["2020-01-01T00:00:00+00:00", "2026-12-31T00:00:00+00:00"]
    assert result["bytes"] == 11
    assert result["sha256"] == hashlib.sha256(content).hexdigest()
    assert not path.exists()
    index = json.loads((tmp_path / "data" / "releases" / "index.json").read_text())
    assert len(index["files"]) == 1
    entry = index["files"][0]
    assert entry["path"] == rel.as_posix()
    assert entry["release_tag"] == "price-data-2026-12-31"
    assert entry["asset_name"] == "data__intraday__interval=1h__symbol=BIG__part.parquet"
    assert entry["rows"] == 42
    assert entry["date_range"] == ["2020-01-01T00:00:00+00:00", "2026-12-31T00:00:00+00:00"]
    assert any(call[0] == "POST" and call[1]["url"].endswith("/releases") for call in calls)
