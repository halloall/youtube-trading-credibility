"""Offline tests for the saved free proxy pool module and its health records."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from youtube.proxy_pool import (
    ProxyPool,
    is_benched,
    is_fresh,
    load_pool,
    parse_proxy_list,
    pool_stale,
    prune_pool,
    refresh_pool,
    save_pool,
    usable_proxies,
)
from youtube.proxy_pool import proxy_pool_path

NOW = datetime(2026, 12, 29, 12, 0, 0, tzinfo=timezone.utc)
STAMP = "2026-12-29T12:00:00Z"


def make_audio(path: Path, size: int = 200 * 1024, magic: bytes = b"\x00\x00\x00\x20ftypM4A ") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(magic + b"\x00" * max(0, size - len(magic)))
    return path


def test_refresh_records_health_counts_and_saves_pool(tmp_path):
    lists = {
        "https://a/http.txt": ["http://p1:1", "http://p2:2", "http://p3:3"],
        "https://b/http.txt": ["http://p1:1", "http://p4:4"],  # p1 duplicate across sources
    }
    seen_urls: list[str] = []

    def list_fetcher(url):
        seen_urls.append(url)
        return lists[url]

    working = {"http://p1:1", "http://p4:4"}
    stats = refresh_pool(
        tmp_path,
        max_entries=200,
        probe_limit=10,
        sources=(("a-http", "https://a/http.txt", "http"), ("b-http", "https://b/http.txt", "http")),
        list_fetcher=list_fetcher,
        probe_fn=lambda proxy, vid: proxy in working,
        now=lambda: NOW,
    )
    assert seen_urls == ["https://a/http.txt", "https://b/http.txt"]
    assert stats["tested"] == 4
    assert stats["worked"] == 2
    assert stats["by_source"]["a-http"] == {"tested": 3, "worked": 1}
    assert stats["by_source"]["b-http"] == {"tested": 1, "worked": 1}
    assert stats["kept"] == 4
    assert stats["usable"] == 2
    pool = load_pool(tmp_path)
    entry = pool["proxies"]["http://p1:1"]
    assert entry["last_ok"] == STAMP
    assert entry["last_checked"] == STAMP
    assert entry["successes"] == 1
    assert entry["failures"] == 0
    assert entry["consecutive_failures"] == 0
    assert entry["source"] == "a-http"
    failed = pool["proxies"]["http://p2:2"]
    assert failed["last_ok"] is None
    assert failed["failures"] == 1
    assert failed["consecutive_failures"] == 1
    assert usable_proxies(pool, NOW) == ["http://p1:1", "http://p4:4"]
    assert pool["last_refresh"]["tested"] == 4


def test_pool_is_capped_at_200_best_entries(tmp_path):
    proxies = {f"http://10.0.0.{i}:8080": {"last_checked": STAMP, "last_failed": None} for i in range(1, 251)}
    # Give the last 10 entries a good health record; they must survive the cap.
    for i in range(241, 251):
        proxies[f"http://10.0.0.{i}:8080"] = {
            "last_ok": STAMP,
            "last_checked": STAMP,
            "last_download": STAMP,
            "successes": 5,
            "downloads": 2,
            "failures": 0,
        }
    pool = {"proxies": proxies}
    pruned, info = prune_pool(pool, NOW, max_entries=200)
    assert len(pruned["proxies"]) == 200
    assert info["over_cap"] == 50
    for i in range(241, 251):
        assert f"http://10.0.0.{i}:8080" in pruned["proxies"]


def test_save_pool_never_writes_more_than_max_entries(tmp_path):
    pool = {
        "proxies": {
            f"http://10.0.{i}:80": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1}
            for i in range(250)
        }
    }
    path = save_pool(tmp_path, pool, now=NOW)
    saved = json.loads(path.read_text())
    assert len(saved["proxies"]) == 200


def test_dead_proxies_are_dropped_after_three_consecutive_failures():
    stamps = ["2026-12-29T11:00:00Z", "2026-12-29T11:30:00Z", "2026-12-29T12:00:00Z"]
    for count, stamp in enumerate(stamps, start=1):
        pool = {
            "proxies": {
                "http://dead:1": {
                    "last_checked": stamp,
                    "last_ok": None,
                    "failures": count,
                    "consecutive_failures": count,
                },
                "http://good:1": {
                    "last_ok": stamp,
                    "last_checked": stamp,
                    "successes": 1,
                    "failures": 0,
                    "consecutive_failures": 0,
                },
            }
        }
        pruned, info = prune_pool(pool, NOW)
        if count < 3:
            assert "http://dead:1" in pruned["proxies"]
        else:
            assert "http://dead:1" not in pruned["proxies"]
            assert info["dead"] == 1
        assert "http://good:1" in pruned["proxies"]


def test_stale_unchecked_entries_are_dropped():
    old = "2026-12-01T00:00:00Z"
    pool = {
        "proxies": {
            "http://old:1": {"last_ok": None, "last_checked": old, "failures": 1},
            "http://new:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1},
        }
    }
    pruned, info = prune_pool(pool, NOW)
    assert "http://old:1" not in pruned["proxies"]
    assert info["dead"] == 1
    assert "http://new:1" in pruned["proxies"]


def test_pool_staleness_uses_last_refresh_and_fresh_entries(tmp_path):
    pool = {"proxies": {}, "last_refresh": {"at": STAMP}}
    assert pool_stale(pool, NOW) is True  # no usable entries
    pool["proxies"] = {"http://a:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1}}
    assert pool_stale(pool, NOW) is False
    assert pool_stale(pool, NOW + timedelta(hours=4, seconds=1)) is True


def test_fresh_and_benched_rules():
    ok = {"last_ok": STAMP, "last_checked": STAMP, "successes": 1}
    assert is_fresh(ok, NOW) is True
    assert is_fresh(ok, NOW + timedelta(hours=1, seconds=1)) is False
    assert is_benched(ok, NOW) is False
    failed_after_ok = {"last_ok": STAMP, "last_checked": "2026-12-29T12:05:00Z", "successes": 1}
    assert is_fresh(failed_after_ok, NOW + timedelta(minutes=10)) is False
    benched = {"last_ok": STAMP, "last_checked": STAMP, "last_failed": STAMP, "successes": 1}
    assert is_benched(benched, NOW) is True
    assert is_benched(benched, NOW + timedelta(hours=1, seconds=1)) is False


def test_refresh_rechecks_existing_entries_not_in_lists(tmp_path):
    pool = {
        "proxies": {
            "http://old-pool:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 2, "consecutive_failures": 0}
        }
    }
    save_pool(tmp_path, pool, now=NOW)
    probed: list[str] = []

    def probe_fn(proxy, vid):
        probed.append(proxy)
        return False  # the old entry is now dead

    stats = refresh_pool(
        tmp_path,
        max_entries=200,
        probe_limit=10,
        sources=(("a-http", "https://a/http.txt", "http"),),
        list_fetcher=lambda url: ["http://new:1"],
        probe_fn=probe_fn,
        now=lambda: NOW + timedelta(hours=4),
    )
    assert "http://old-pool:1" in probed
    assert stats["tested"] == 2
    assert stats["worked"] == 0
    assert stats["by_source"]["pool-recheck"]["tested"] == 1
    entry = load_pool(tmp_path)["proxies"]["http://old-pool:1"]
    assert entry["failures"] == 1
    assert entry["last_checked"] == "2026-12-29T16:00:00Z"


def test_pool_uses_saved_fresh_entries_without_probing(tmp_path):
    pool = {
        "last_refresh": {"at": STAMP},
        "proxies": {
            "http://a:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": STAMP,
                "successes": 3,
                "downloads": 1,
                "failures": 0,
                "consecutive_failures": 0,
            },
            "http://b:2": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "successes": 2,
                "failures": 0,
                "consecutive_failures": 0,
            },
        },
    }
    save_pool(tmp_path, pool, now=NOW)
    list_calls: list[str] = []
    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        list_fetcher=lambda url: list_calls.append(url) or [],
        probe_fn=lambda proxy, vid: False,
        now=lambda: NOW,
    )
    assert pool_obj.candidates("vid") == ["http://a:1", "http://b:2"]  # proven download first
    assert list_calls == []  # no per-run list search when the saved pool is fresh


def test_pool_refreshes_on_schedule_when_saved_entries_are_stale(tmp_path):
    old = "2026-12-29T06:00:00Z"
    pool = {
        "last_refresh": {"at": old},
        "proxies": {
            "http://old:1": {
                "last_ok": old,
                "last_checked": old,
                "successes": 1,
                "failures": 0,
                "consecutive_failures": 0,
            }
        },
    }
    save_pool(tmp_path, pool, now=NOW)
    probed: list[str] = []

    def probe_fn(proxy, vid):
        probed.append(proxy)
        return proxy == "http://new:1"

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        sources=(("a-http", "https://a/http.txt", "http"),),
        list_fetcher=lambda url: ["http://new:1"],
        probe_fn=probe_fn,
        now=lambda: NOW,
    )
    # 6 hours later: old entry is stale, so the pool re-probes the list and the old entry.
    assert pool_obj.candidates("vid") == ["http://new:1"]
    assert "http://new:1" in probed
    assert "http://old:1" in probed
    assert pool_obj.last_refresh["tested"] == 2
    assert pool_obj.last_refresh["worked"] == 1


def test_download_records_verified_download_and_drops_failed_proxy(tmp_path):
    pool = {
        "last_refresh": {"at": STAMP},
        "proxies": {
            "http://p1:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0, "consecutive_failures": 0},
            "http://p2:2": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0, "consecutive_failures": 0},
        },
    }
    save_pool(tmp_path, pool, now=NOW)
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        if proxy == "http://p1:1":
            raise RuntimeError("TLS error")
        return make_audio(workdir / f"{video_id}.m4a")

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    path = pool_obj.download_audio("vid", tmp_path / "work", expected_duration=34)
    assert path is not None
    # Each proxy gets one retry before it is benched and the next proxy is tried.
    assert attempted == ["http://p1:1", "http://p1:1", "http://p2:2"]
    saved = load_pool(tmp_path)["proxies"]
    assert saved["http://p1:1"]["failures"] == 1
    assert saved["http://p1:1"]["last_failed"] == STAMP
    assert saved["http://p2:2"]["last_download"] == STAMP
    assert saved["http://p2:2"]["downloads"] == 1
    assert saved["http://p2:2"]["successes"] == 2
    assert pool_obj.summary()["downloads"] == 1
    assert pool_obj.summary()["failures"] == 1


def test_parse_proxy_list_accepts_plain_and_scheme_lines():
    text = "1.2.3.4:8080\nhttp://5.6.7.8:3128\nbad\n# c\nsocks5://9.9.9.9:1080\n"
    assert parse_proxy_list(text, default_scheme="http") == [
        "http://1.2.3.4:8080",
        "http://5.6.7.8:3128",
        "socks5://9.9.9.9:1080",
    ]


def test_refresh_verify_audio_keeps_only_audio_capable_and_records_results(tmp_path):
    lists = {
        "https://a/http.txt": ["http://p1:1", "http://p2:2"],
        "https://b/http.txt": ["http://p3:3"],
    }
    results = {
        "http://p1:1": {"ok": True, "seconds": 4.2, "bytes": 548362},
        "http://p2:2": {"ok": False, "seconds": 60.0, "error": "timed out"},
        "http://p3:3": {"ok": True, "seconds": 9.9, "bytes": 548362},
    }
    stats = refresh_pool(
        tmp_path,
        max_entries=200,
        probe_limit=10,
        sources=(("a-http", "https://a/http.txt", "http"), ("b-http", "https://b/http.txt", "http")),
        list_fetcher=lambda url: lists[url],
        probe_fn=lambda proxy, vid: True,
        audio_test_fn=lambda proxy, vid: results[proxy],
        verify_audio=True,
        now=lambda: NOW,
    )
    assert stats["worked"] == 3
    assert stats["verify_audio"] is True
    assert stats["audio_tested"] == 3
    assert stats["audio_capable"] == 2
    assert stats["by_source"]["a-http"]["audio_capable"] == 1
    assert stats["by_source"]["b-http"]["audio_capable"] == 1
    assert stats["audio_results"]["http://p2:2"]["ok"] is False
    assert "timed out" in stats["audio_results"]["http://p2:2"]["error"]
    pool = load_pool(tmp_path)
    assert pool["audio_verified"] is True
    assert set(pool["proxies"]) == {"http://p1:1", "http://p3:3"}
    entry = pool["proxies"]["http://p1:1"]
    assert entry["audio_ok"] is True
    assert entry["audio_checked"] == STAMP
    assert entry["audio_test_bytes"] == 548362
    assert entry["last_download"] == STAMP
    assert entry["downloads"] == 1
    assert sorted(usable_proxies(pool, NOW)) == ["http://p1:1", "http://p3:3"]


def test_proxy_audio_records_success_and_failure(monkeypatch, tmp_path):
    import youtube.proxy_pool as pool_mod

    def fake_run(proxy, video_id, workdir, *, command=None, timeout=60.0):
        if proxy == "http://bad:1":
            raise pool_mod.ProxyPoolError("failed", "boom")
        return make_audio(Path(workdir) / f"{video_id}.m4a")

    monkeypatch.setattr(pool_mod, "_run_ytdlp_proxy", fake_run)
    good = pool_mod.test_proxy_audio("http://good:1", "vid123", timeout=5)
    assert good["ok"] is True and good["bytes"] > 100 * 1024
    bad = pool_mod.test_proxy_audio("http://bad:1", "vid123", timeout=5)
    assert bad["ok"] is False and "boom" in bad["error"]


def test_pool_refresh_with_verify_audio_calls_audio_test(tmp_path):
    seen: dict[str, str] = {}

    def audio_fn(proxy, vid):
        seen[proxy] = vid
        return {"ok": proxy == "http://good:1", "seconds": 1.0, "bytes": 200000}

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        sources=(("s-http", "https://s/http.txt", "http"),),
        list_fetcher=lambda url: ["http://good:1", "http://bad:2"],
        probe_fn=lambda proxy, vid: True,
        verify_audio=True,
        audio_test_fn=audio_fn,
        now=lambda: NOW,
    )
    assert pool_obj.candidates("vid") == ["http://good:1"]
    assert set(seen) == {"http://good:1", "http://bad:2"}
    assert all(vid for vid in seen.values())


def test_usable_proxies_ranks_more_successful_downloads_first(tmp_path):
    pool = {
        "proxies": {
            "http://tested-only:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": STAMP,
                "successes": 2,
                "downloads": 1,
                "failures": 0,
                "consecutive_failures": 0,
            },
            "http://proven:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": STAMP,
                "successes": 4,
                "downloads": 3,
                "failures": 0,
                "consecutive_failures": 0,
            },
            "http://never-downloaded:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "successes": 9,
                "downloads": 0,
                "failures": 0,
                "consecutive_failures": 0,
            },
        }
    }
    assert usable_proxies(pool, NOW) == [
        "http://proven:1",
        "http://tested-only:1",
        "http://never-downloaded:1",
    ]


def test_proven_proxy_fails_once_then_next_proxy_is_tried_without_retry(tmp_path):
    pool = {
        "last_refresh": {"at": STAMP},
        "proxies": {
            "http://proven:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": STAMP,
                "successes": 2,
                "downloads": 1,
                "failures": 0,
                "consecutive_failures": 0,
            },
            "http://fresh:2": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "successes": 1,
                "downloads": 0,
                "failures": 0,
                "consecutive_failures": 0,
            },
        },
    }
    save_pool(tmp_path, pool, now=NOW)
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        if proxy == "http://proven:1":
            raise RuntimeError("second download failed")
        return make_audio(workdir / f"{video_id}.m4a")

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    path = pool_obj.download_audio("vid", tmp_path / "work", expected_duration=34)
    assert path is not None
    # The proven proxy gets one try only; the failure is recorded and the next proxy runs.
    assert attempted == ["http://proven:1", "http://fresh:2"]
    saved = load_pool(tmp_path)["proxies"]
    assert saved["http://proven:1"]["failures"] == 1
    assert saved["http://proven:1"]["last_failed"] == STAMP
    assert saved["http://fresh:2"]["downloads"] == 1
