"""Offline tests for the free captions route via yt-dlp and the proxy pool."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from youtube.captions_from_ytdlp import (
    CAPTION_ROUTE,
    CaptionsFromYtdlpError,
    build_captions_command,
    caption_lang_pattern,
    caption_language_keys,
    fetch_captions_from_ytdlp,
    run_ytdlp_captions_proxy,
)
from youtube.catalog import normalize_catalog_row
from youtube.proxy_pool import ProxyPool, proxy_pool_path, save_pool
from youtube.vtt import clean_vtt

NOW = datetime(2026, 12, 30, 1, 0, 0, tzinfo=timezone.utc)
VIDEO_ID = "abcDEF12345"
VTT = """WEBVTT

00:00:00.000 --> 00:00:02.000
hello world

00:00:02.000 --> 00:00:04.500
hello world
second line
"""


def _info(**overrides):
    base = {
        "id": VIDEO_ID,
        "channel_id": "UCtest",
        "channel": "Test Channel",
        "title": "Test video",
        "timestamp": 1796083200,
        "duration": 300,
        "description": "A   description",
        "view_count": 42,
        "tags": ["stocks"],
        "was_live": False,
        "subtitles": {"en": [{"ext": "vtt"}]},
        "automatic_captions": {"en": [{"ext": "vtt"}]},
    }
    base.update(overrides)
    return base


def _write_attempt(workdir: Path, info: dict, files: dict[str, str] | None = None) -> None:
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / f"{VIDEO_ID}.info.json").write_text(json.dumps(info), encoding="utf-8")
    for name, text in (files or {}).items():
        (workdir / name).write_text(text, encoding="utf-8")


def _pool(tmp_path, proxies=("http://p1:1", "http://p2:2"), max_tries=2):
    pool = ProxyPool(
        tmp_path,
        max_tries=max_tries,
        pool_size=len(proxies),
        sources=(("test", "http://list", "http"),),
        list_fetcher=lambda url: list(proxies),
        probe_fn=lambda proxy, vid: True,
        now=lambda: NOW,
    )
    return pool


def test_caption_command_has_proxy_user_agent_subs_and_language_pattern():
    cmd = build_captions_command(
        VIDEO_ID,
        "http://proxy:8080",
        "/tmp/work",
        "zh-Hans",
        command=["yt-dlp"],
    )
    joined = " ".join(cmd)
    assert "--proxy http://proxy:8080" in joined
    assert "--user-agent youtube-credibility-bot/1.0" in joined
    assert "--write-auto-subs" in cmd and "--write-subs" in cmd
    assert "--sub-format vtt" in joined and "--convert-subs vtt" in joined
    assert "--write-info-json" in cmd and "--skip-download" in cmd
    pattern = caption_lang_pattern("zh-Hans")
    assert pattern == cmd[cmd.index("--sub-langs") + 1]
    import re

    assert re.fullmatch(pattern, "zh-Hans") and re.fullmatch(pattern, "en")
    assert "en" in caption_language_keys("en")
    assert caption_language_keys("fr")[:2] == ["fr", "en"]


def test_manual_captions_preferred_and_cleaned_vtt(tmp_path):
    _write_attempt(
        tmp_path,
        _info(subtitles={"en": [{}]}, automatic_captions={"en": [{}]}),
        {f"{VIDEO_ID}.en.vtt": VTT},
    )
    proc = subprocess.CompletedProcess(["yt-dlp"], 0, "", "")
    from youtube.captions_from_ytdlp import _read_workdir

    got = _read_workdir(tmp_path, VIDEO_ID, "en", proc)
    assert got["status"] == "transcript"
    assert got["source"] == "manual" and got["language"] == "en"
    assert got["metadata"]["title"] == "Test video"
    assert got["metadata"]["published_at"] == "2026-12-01T00:00:00Z"
    assert got["metadata"]["duration"] == 300
    plain, segments = clean_vtt(VTT)
    assert got["text"] == plain and got["segments"] == segments
    assert "second line" in plain


def test_auto_captions_used_when_no_manual_and_no_captions_status(tmp_path):
    from youtube.captions_from_ytdlp import _read_workdir

    auto_dir = tmp_path / "auto"
    _write_attempt(
        auto_dir,
        _info(subtitles={}, automatic_captions={"zh-Hans": [{}]}),
        {f"{VIDEO_ID}.zh-Hans.vtt": VTT},
    )
    proc = subprocess.CompletedProcess(["yt-dlp"], 0, "", "")
    got = _read_workdir(auto_dir, VIDEO_ID, "zh-Hans", proc)
    assert got["status"] == "transcript"
    assert got["source"] == "auto" and got["language"] == "zh-Hans"

    none_dir = tmp_path / "none"
    _write_attempt(none_dir, _info(subtitles={}, automatic_captions={}))
    got2 = _read_workdir(none_dir, VIDEO_ID, "en", proc)
    assert got2["status"] == "no_captions"
    assert got2["metadata"]["title"] == "Test video"


def test_fetch_rotates_proxy_on_failure_and_caps_tries(tmp_path):
    pool = _pool(tmp_path, max_tries=2)
    calls = []

    def attempt(proxy, video_id, workdir, *, channel_lang, log=None):
        calls.append((proxy, video_id, channel_lang))
        if proxy == "http://p1:1":
            raise CaptionsFromYtdlpError("timeout", "proxy timed out")
        return {"status": "transcript", "source": "manual", "language": "en", "text": "hello", "segments": [{"start": 0, "end": 1, "text": "hello"}], "metadata": {"title": "t"}}

    result = fetch_captions_from_ytdlp(VIDEO_ID, "en", pool=pool, attempt_fn=attempt)
    assert result["status"] == "transcript" and result["proxy"] == "http://p2:2"
    assert calls == [("http://p1:1", VIDEO_ID, "en"), ("http://p2:2", VIDEO_ID, "en")]
    assert pool.tried == 2 and pool.failures == 1 and pool.downloads == 1
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://p1:1"]["failures"] >= 1
    assert cache["proxies"]["http://p2:2"]["last_ok"] == "2026-12-30T01:00:00Z"


def test_fetch_respects_max_tries_and_no_captions_does_not_mark_download(tmp_path):
    pool = _pool(tmp_path, max_tries=1)
    calls = []

    def no_caps(proxy, video_id, workdir, *, channel_lang, log=None):
        calls.append(proxy)
        return {"status": "no_captions", "metadata": {"title": "t"}}

    result = fetch_captions_from_ytdlp(VIDEO_ID, "en", pool=pool, attempt_fn=no_caps)
    assert result["status"] == "no_captions" and result["proxy"] == "http://p1:1"
    assert calls == ["http://p1:1"]
    assert pool.tried == 1 and pool.downloads == 0
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://p1:1"].get("downloads", 0) == 0


def test_pool_exhausted_returns_clean_status(tmp_path):
    pool = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=1,
        sources=(("test", "http://list", "http"),),
        list_fetcher=lambda url: ["http://bad:1"],
        probe_fn=lambda proxy, vid: False,
        now=lambda: NOW,
    )
    result = fetch_captions_from_ytdlp(VIDEO_ID, "en", pool=pool, attempt_fn=lambda *a, **k: None)
    assert result["status"] == "pool_exhausted"
    assert pool.exhausted is True


def test_catalog_keeps_ytdlp_proxy_route_label():
    row = normalize_catalog_row(
        {
            "video_id": VIDEO_ID,
            "channel_id": "UCtest",
            "transcript_status": "ok",
            "transcript_source": "manual",
            "route": CAPTION_ROUTE,
        }
    )
    assert row["route"] == "ytdlp_proxy"
