"""Offline tests for the saved free proxy pool module and its health records."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from youtube.proxy_pool import (
    ProxyPool,
    ProxyPoolError,
    check_pool,
    classify_error_reason,
    is_benched,
    is_fresh,
    load_pool,
    parse_proxy_list,
    pool_stale,
    prune_pool,
    proxy_score,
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


def test_preferred_mihomo_proxy_falls_back_to_http_pool_on_dead(tmp_path):
    save_pool(
        tmp_path,
        {
            "proxies": {
                "http://http:1": {
                    "last_ok": STAMP,
                    "last_checked": STAMP,
                    "successes": 1,
                    "downloads": 0,
                    "failures": 0,
                    "consecutive_failures": 0,
                }
            }
        },
        now=NOW,
    )
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        if proxy == "http://127.0.0.1:7890":
            raise ProxyPoolError("proxy_dead", "Unable to connect to proxy")
        return make_audio(workdir / f"{video_id}.m4a")

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        preferred_proxies=["http://127.0.0.1:7890"],
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    path = pool_obj.download_audio("vid", tmp_path / "work", expected_duration=34)
    assert path is not None
    # Dead preferred route is dropped at once; the saved HTTP proxy is the fallback.
    assert attempted == ["http://127.0.0.1:7890", "http://http:1"]
    assert pool_obj.last_used_preferred is False
    saved = load_pool(tmp_path)["proxies"]
    assert "http://127.0.0.1:7890" not in saved
    assert saved["http://http:1"]["downloads"] == 1


def test_mihomo_env_preferred_proxy_works_without_pool_entry(tmp_path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_MIHOMO_PROXY", "http://127.0.0.1:7890")
    attempted: list[str] = []

    def list_fetcher(url):
        raise AssertionError("list fetch must not run when the preferred route works")

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        return make_audio(workdir / f"{video_id}.m4a")

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=1,
        pool_size=10,
        list_fetcher=list_fetcher,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    assert pool_obj.candidates("vid") == ["http://127.0.0.1:7890"]
    path = pool_obj.download_audio("vid", tmp_path / "work", expected_duration=34)
    assert path is not None
    assert attempted == ["http://127.0.0.1:7890"]
    assert pool_obj.last_used_preferred is True
    assert load_pool(tmp_path)["proxies"] == {}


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


def test_proven_proxy_gets_retry_on_fresh_connection_before_next(tmp_path):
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
    workdirs: list[Path] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        workdirs.append(Path(workdir))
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
    # Every proxy gets the initial try plus one retry on a fresh workdir/connection.
    assert attempted == ["http://proven:1", "http://proven:1", "http://fresh:2"]
    assert workdirs[0] != workdirs[1]
    saved = load_pool(tmp_path)["proxies"]
    assert saved["http://proven:1"]["failures"] == 1
    assert saved["http://proven:1"]["last_failed"] == STAMP
    assert saved["http://fresh:2"]["downloads"] == 1


def test_classify_error_reason_categories():
    assert classify_error_reason("Unable to connect to proxy: Connection refused") == "proxy_dead"
    assert classify_error_reason("RemoteDisconnected('Remote end closed connection without response')") == "proxy_dead"
    assert classify_error_reason("Sign in to confirm you're not a bot") == "bot_blocked"
    assert classify_error_reason("HTTP Error 403: Forbidden") == "http_403"
    assert classify_error_reason("Sign in to confirm your age") == "age_restricted"
    assert classify_error_reason("Requested format is not available") == "no_audio_stream"
    assert classify_error_reason("Join this channel to get access to members-only content") == "members_only"
    assert classify_error_reason("yt-dlp through proxy timed out after 25s") == "slow_download"
    assert classify_error_reason("HTTP Error 429: Too Many Requests") == "rate_limited"
    assert classify_error_reason("Premieres in 17 hours") == "video_unavailable"
    assert classify_error_reason("something odd") == "other"


def test_save_pool_writes_scores_and_sorts_descending(tmp_path):
    pool = {
        "proxies": {
            "http://slow:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": STAMP,
                "successes": 1,
                "downloads": 1,
                "failures": 2,
                "consecutive_failures": 2,
                "audio_test_seconds": 70.0,
            },
            "http://fast:2": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": STAMP,
                "successes": 4,
                "downloads": 3,
                "failures": 0,
                "consecutive_failures": 0,
                "audio_test_seconds": 4.0,
            },
        }
    }
    save_pool(tmp_path, pool, now=NOW)
    saved = json.loads(proxy_pool_path(tmp_path).read_text())
    assert saved["scored_at"] == STAMP
    keys = list(saved["proxies"])
    assert keys == ["http://fast:2", "http://slow:1"]
    assert saved["proxies"]["http://fast:2"]["score"] > saved["proxies"]["http://slow:1"]["score"]
    assert 0 <= saved["proxies"]["http://slow:1"]["score"] <= 100
    assert proxy_score(saved["proxies"]["http://fast:2"], NOW) == saved["proxies"]["http://fast:2"]["score"]


def test_check_pool_keeps_working_drops_failed_and_records_reason(tmp_path):
    pool = {
        "last_refresh": {"at": STAMP},
        "proxies": {
            "http://ok1:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "downloads": 1, "failures": 0},
            "http://bad:2": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "downloads": 0, "failures": 0},
            "http://ok3:3": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "downloads": 0, "failures": 0},
        },
    }
    save_pool(tmp_path, pool, now=NOW)

    def fake_test(proxy, vid):
        if proxy == "http://bad:2":
            return {"ok": False, "seconds": 1.0, "error": "ERROR: HTTP Error 403: Forbidden"}
        return {"ok": True, "seconds": 2.5, "bytes": 548362}

    stats = check_pool(tmp_path, timeout=25, workers=2, test_fn=fake_test, now=lambda: NOW)
    assert stats["checked"] == 3
    assert stats["working"] == 2
    assert stats["failed"] == 1
    assert stats["by_reason"] == {"http_403": 1}
    assert stats["results"]["http://bad:2"]["reason"] == "http_403"
    saved = load_pool(tmp_path)
    assert set(saved["proxies"]) == {"http://ok1:1", "http://ok3:3"}
    assert saved["last_check"]["checked"] == 3
    assert saved["proxies"]["http://ok1:1"]["downloads"] == 2
    assert saved["proxies"]["http://ok1:1"]["last_download"] == STAMP
    assert "score" in saved["proxies"]["http://ok1:1"]


def test_check_pool_success_unbenches_proxy_for_next_drain(tmp_path):
    pool = {
        "proxies": {
            "http://ok:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_failed": "2026-12-29T11:30:00Z",
                "successes": 1,
                "downloads": 1,
                "failures": 1,
                "consecutive_failures": 1,
            }
        }
    }
    save_pool(tmp_path, pool, now=NOW)
    assert usable_proxies(load_pool(tmp_path), NOW) == []

    def fake_test(proxy, vid):
        return {"ok": True, "seconds": 10.0, "bytes": 548362}

    check_pool(tmp_path, timeout=25, workers=1, test_fn=fake_test, now=lambda: NOW)
    checked = load_pool(tmp_path)
    assert "last_failed" not in checked["proxies"]["http://ok:1"]
    assert checked["proxies"]["http://ok:1"]["consecutive_failures"] == 0
    assert usable_proxies(checked, NOW) == ["http://ok:1"]


def test_check_pool_keep_failed_keeps_benched_entry_with_reason(tmp_path):
    pool = {"proxies": {"http://ok:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1}}}
    save_pool(tmp_path, pool, now=NOW)

    def fake_test(proxy, vid):
        return {"ok": False, "seconds": 25.0, "error": "yt-dlp through proxy timed out after 25s"}

    stats = check_pool(tmp_path, timeout=25, workers=1, test_fn=fake_test, now=lambda: NOW, keep_failed=True)
    assert stats["by_reason"] == {"slow_download": 1}
    saved = load_pool(tmp_path)
    assert "http://ok:1" in saved["proxies"]
    assert saved["proxies"]["http://ok:1"]["audio_ok"] is False
    assert saved["proxies"]["http://ok:1"]["last_reason"] == "slow_download"
    assert saved["proxies"]["http://ok:1"]["consecutive_failures"] == 1


def test_drain_tries_best_ranked_proxy_first_for_every_video(tmp_path):
    pool = {
        "last_refresh": {"at": STAMP},
        "proxies": {
            "http://best:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": "2026-12-29T11:59:00Z",
                "successes": 3,
                "downloads": 2,
                "failures": 0,
            },
            "http://backup:2": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "successes": 1,
                "downloads": 0,
                "failures": 0,
            },
        },
    }
    save_pool(tmp_path, pool, now=NOW)
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        return make_audio(workdir / f"{video_id}.m4a")

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=3,
        pool_size=10,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    for vid in ("v1", "v2", "v3"):
        assert pool_obj.download_audio(vid, tmp_path / "work", expected_duration=34) is not None
    assert attempted == ["http://best:1", "http://best:1", "http://best:1"]


def test_usable_proxies_ranks_recent_audio_success_first():
    pool = {
        "proxies": {
            "http://old-many:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": "2026-12-29T11:30:00Z",
                "successes": 8,
                "downloads": 5,
                "failures": 0,
            },
            "http://never:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "successes": 9,
                "downloads": 0,
                "failures": 0,
            },
            "http://recent:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "last_download": "2026-12-29T11:59:00Z",
                "successes": 2,
                "downloads": 1,
                "failures": 0,
            },
        }
    }
    assert usable_proxies(pool, NOW) == [
        "http://recent:1",
        "http://old-many:1",
        "http://never:1",
    ]


def test_health_records_failure_reasons_last_good_and_success_counts(tmp_path):
    pool = {
        "proxies": {
            "http://ok:1": {
                "last_ok": STAMP,
                "last_checked": STAMP,
                "successes": 2,
                "downloads": 1,
                "failures": 0,
            },
            "http://dead:2": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0},
            "http://slow:3": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0},
            "http://bot:4": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0},
            "http://403:5": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0},
            "http://noaudio:6": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0},
        }
    }
    save_pool(tmp_path, pool, now=NOW)
    failures = {
        "http://dead:2": "Unable to connect to proxy: Connection refused",
        "http://slow:3": "yt-dlp through proxy timed out after 60s",
        "http://bot:4": "Sign in to confirm you're not a bot",
        "http://403:5": "HTTP Error 403: Forbidden",
        "http://noaudio:6": "audio_unavailable: no audio after all proxies",
    }

    def fake_test(proxy, vid):
        if proxy in failures:
            return {"ok": False, "error": failures[proxy]}
        return {"ok": True, "seconds": 3.0, "bytes": 548362}

    check_pool(tmp_path, timeout=25, workers=5, test_fn=fake_test, now=lambda: NOW, keep_failed=True)
    saved = load_pool(tmp_path)
    ok = saved["proxies"]["http://ok:1"]
    assert ok["last_good"] == STAMP
    assert ok["successes"] == 3
    assert ok["downloads"] == 2
    expected = {"proxy_dead", "slow_download", "bot_blocked", "http_403", "audio_unavailable"}
    for reason_key, proxy in (
        ("proxy_dead", "http://dead:2"),
        ("slow_download", "http://slow:3"),
        ("bot_blocked", "http://bot:4"),
        ("http_403", "http://403:5"),
        ("audio_unavailable", "http://noaudio:6"),
    ):
        entry = saved["proxies"][proxy]
        assert expected <= set(entry["failures_by_reason"])
        assert entry["failures_by_reason"][reason_key] == 1
        assert entry["failures"] == 1


def test_probe_failure_records_proxy_dead_reason_and_last_good(tmp_path):
    lists = {"https://a/http.txt": ["http://probe-dead:1", "http://good:3"]}
    stats = refresh_pool(
        tmp_path,
        max_entries=200,
        probe_limit=10,
        sources=(("a-http", "https://a/http.txt", "http"),),
        list_fetcher=lambda url: lists[url],
        probe_fn=lambda proxy, vid: proxy != "http://probe-dead:1",
        now=lambda: NOW,
    )
    assert stats["by_source"]["a-http"]["tested"] == 2
    assert stats["by_source"]["a-http"]["worked"] == 1
    saved = load_pool(tmp_path)
    good = saved["proxies"]["http://good:3"]
    assert good["last_good"] == STAMP
    assert good["failures_by_reason"]["proxy_dead"] == 0
    dead = saved["proxies"]["http://probe-dead:1"]
    assert dead["last_good"] is None
    assert dead["failures"] == 1
    assert dead["failures_by_reason"]["proxy_dead"] == 1


def test_dead_proxy_is_dropped_after_one_failed_attempt(tmp_path):
    import youtube.proxy_pool as pool_mod

    pool = {
        "last_refresh": {"at": STAMP},
        "proxies": {
            "http://a-dead:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0},
            "http://z-backup:2": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0},
        },
    }
    save_pool(tmp_path, pool, now=NOW)
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        if proxy == "http://a-dead:1":
            raise pool_mod.ProxyPoolError("proxy_dead", "Unable to connect to proxy: Connection refused")
        return make_audio(workdir / f"{video_id}.m4a")

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    assert pool_obj.download_audio("vid", tmp_path / "work", expected_duration=34) is not None
    assert attempted == ["http://a-dead:1", "http://z-backup:2"]
    saved = load_pool(tmp_path)["proxies"]
    assert saved["http://a-dead:1"]["failures"] == 1
    assert saved["http://a-dead:1"]["failures_by_reason"]["proxy_dead"] == 1


def test_pool_health_file_keeps_bounded_audio_results(tmp_path):
    proxies = [f"http://10.1.{i // 250}.{i % 250}:8080" for i in range(300)]
    stats = refresh_pool(
        tmp_path,
        max_entries=25,
        probe_limit=400,
        sources=(("big-http", "https://big/http.txt", "http"),),
        list_fetcher=lambda url: proxies,
        probe_fn=lambda proxy, vid: True,
        audio_test_fn=lambda proxy, vid: (
            {"ok": True, "seconds": 2.0, "bytes": 548362}
            if proxies.index(proxy) < 5
            else {"ok": False, "error": "probe failed " + "x" * 300}
        ),
        verify_audio=True,
        now=lambda: NOW,
    )
    assert stats["audio_capable"] == 5
    saved = load_pool(tmp_path)
    assert len(saved["proxies"]) <= 25
    assert len(saved["last_refresh"]["audio_results"]) <= 25
    raw = proxy_pool_path(tmp_path).read_text(encoding="utf-8")
    assert len(raw.encode("utf-8")) < 200_000
    for entry in saved["proxies"].values():
        assert set(entry["failures_by_reason"]) >= {
            "proxy_dead",
            "slow_download",
            "bot_blocked",
            "http_403",
            "audio_unavailable",
        }


def test_download_wall_guard_stops_before_slow_proxy_eats_run(monkeypatch, tmp_path):
    import youtube.proxy_pool as pool_mod

    pool = {
        "last_refresh": {"at": STAMP},
        "proxies": {"http://a:1": {"last_ok": STAMP, "last_checked": STAMP, "successes": 1, "failures": 0}},
    }
    save_pool(tmp_path, pool, now=NOW)
    clock = {"now": 100.0}
    monkeypatch.setattr(pool_mod.time, "monotonic", lambda: clock["now"])
    called: list[str] = []

    def attempt_fn_before(proxy, video_id, workdir):
        called.append(proxy)
        return make_audio(workdir / f"{video_id}.m4a")

    pool_obj = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        attempt_fn=attempt_fn_before,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    assert pool_obj.download_audio("v1", tmp_path / "work", deadline=100.0) is None
    assert called == []
    assert pool_obj.wall_guard_stopped is True
    assert load_pool(tmp_path)["proxies"]["http://a:1"]["failures"] == 0

    seen_timeouts: list[float] = []

    def attempt_fn_slow(proxy, video_id, workdir, timeout=None):
        called.append(proxy)
        seen_timeouts.append(float(timeout or 0))
        clock["now"] += 10.0
        raise pool_mod.ProxyPoolError("slow_download", "yt-dlp through proxy timed out after 5s")

    pool_obj2 = ProxyPool(
        tmp_path,
        max_tries=2,
        pool_size=10,
        attempt_fn=attempt_fn_slow,
        duration_probe=lambda p: 34.0,
        now=lambda: NOW,
    )
    assert pool_obj2.download_audio("v2", tmp_path / "work2", deadline=105.0) is None
    assert seen_timeouts == [5.0]
    assert pool_obj2.wall_guard_stopped is True
    assert pool_obj2.failures == 0
    assert load_pool(tmp_path)["proxies"]["http://a:1"]["failures"] == 0


def test_run_ytdlp_proxy_prefers_stderr_error_over_stdout_last_line(monkeypatch, tmp_path):
    import subprocess
    import youtube.proxy_pool as pool_mod

    def fake_run(cmd, **kwargs):
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout="[youtube] vid: Downloading visionos player API JSON\n",
            stderr="ERROR: [youtube] vid: HTTP Error 403: Forbidden\n",
        )

    monkeypatch.setattr(pool_mod.subprocess, "run", fake_run)
    with pytest.raises(pool_mod.ProxyPoolError) as exc:
        pool_mod._run_ytdlp_proxy("http://p:1", "vid", tmp_path / "w", timeout=5)
    assert exc.value.kind == "http_403"
    assert "403" in exc.value.message


def test_check_proxy_pool_script_main(monkeypatch, tmp_path, capsys):
    import importlib.util

    root = Path(__file__).resolve().parents[2]
    script = root / "scripts" / "youtube" / "check_proxy_pool.py"
    spec = importlib.util.spec_from_file_location("check_proxy_pool_script", script)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    seen: dict = {}

    def fake_check(data_dir, **kwargs):
        seen["data_dir"] = Path(data_dir)
        seen.update(kwargs)
        return {
            "at": STAMP,
            "checked": 2,
            "working": 1,
            "failed": 1,
            "by_reason": {"http_403": 1},
            "results": {},
        }

    monkeypatch.setattr(mod, "check_pool", fake_check)
    rc = mod.main(["--data-dir", str(tmp_path), "--timeout", "20", "--workers", "2"])
    assert rc == 0
    assert seen["data_dir"] == tmp_path
    assert seen["timeout"] == 20.0
    assert seen["workers"] == 2
    assert seen["keep_failed"] is False
    out = json.loads(capsys.readouterr().out)
    assert out["checked"] == 2
    assert out["working"] == 1
    assert out["path"].endswith("proxy_pool.json")
