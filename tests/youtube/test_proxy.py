"""Offline tests for the free HTTP proxy pool used for yt-dlp audio downloads."""

from __future__ import annotations

import json
import ssl
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from youtube.runner import Channel, Fetcher
from youtube.util import read_jsonl
from youtube.webdl import (
    PROXY_MIN_AUDIO_BYTES,
    PROXY_PROBE_WORKERS,
    ProxyPool,
    WebdlError,
    parse_proxy_list,
    probe_proxies,
    probe_proxy,
    proxy_pool_path,
    verify_audio_file,
)
from youtube.ytdlp import YtdlpClient

NOW = datetime(2026, 12, 29, 12, 0, 0, tzinfo=timezone.utc)


def make_audio(path: Path, size: int = 200 * 1024, magic: bytes = b"\x00\x00\x00\x20ftypM4A ") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(magic + b"\x00" * max(0, size - len(magic)))
    return path


def make_pool(tmp_path: Path, **kwargs) -> ProxyPool:
    kwargs.setdefault("now", lambda: NOW)
    kwargs.setdefault("max_tries", 2)
    kwargs.setdefault("pool_size", 3)
    return ProxyPool(tmp_path, **kwargs)


# --------------------------------------------------------------------------- list + probe


def test_parse_proxy_list_filters_and_dedupes():
    text = """
    http://1.2.3.4:8080
    http://1.2.3.4:8080
    socks5://5.6.7.8:1080
    ftp://9.9.9.9:21
    not-a-proxy
    http://bad.port:99999
    # comment
    http://10.0.0.1:3128
    """
    assert parse_proxy_list(text) == [
        "http://1.2.3.4:8080",
        "socks5://5.6.7.8:1080",
        "http://10.0.0.1:3128",
    ]


def test_parse_proxy_list_bare_lines_use_source_scheme():
    text = "212.125.21.189:1453\n1.2.3.4:8080\nnot-a-proxy\n"
    assert parse_proxy_list(text, default_scheme="http") == [
        "http://212.125.21.189:1453",
        "http://1.2.3.4:8080",
    ]
    assert parse_proxy_list(text, default_scheme="socks5") == [
        "socks5://212.125.21.189:1453",
        "socks5://1.2.3.4:8080",
    ]


def test_multi_source_probes_first_n_of_each_in_order(tmp_path):
    from youtube.webdl import PROXY_SOURCES

    names = [name for name, _url, _scheme in PROXY_SOURCES]
    assert names[:4] == ["solproxy-mobile", "solproxy-residential", "proxmint-all", "solproxy-datacenter"]
    assert names.index("monosans-socks5") < names.index("proxifly-http") < names.index("proxyscrape-http")
    for extra_source in (
        "stormsia-http",
        "proxy-monster-http",
        "hproxy-http",
        "vmheaven-http",
        "bond2bill-http",
        "proxygenerator-http",
        "proxygenerator-top-http",
        "thordata-top-http",
        "proxyscrape-socks5",
    ):
        assert extra_source in names
    for kept_source in ("monosans-http", "aliilapro-http", "roosterkid-https"):
        assert kept_source in names
    for new_source in (
        "vann-youtube-http",
        "vann-youtube-https",
        "thespeedx-http",
        "iplocate-http",
        "proxyhat-http",
        "mzyui-working-http",
        "didsoft-http",
        "elliottophellia-http",
        "maxfeix-http",
        "ercin-http",
    ):
        assert new_source in names
    from youtube.webdl import PROXY_SOURCE_LICENSES

    assert set(names) <= set(PROXY_SOURCE_LICENSES)
    assert all(PROXY_SOURCE_LICENSES[name] for name in names)
    assert "ALIILAPRO/Proxy" in PROXY_SOURCES[5][1]
    assert "roosterkid/openproxylist" in PROXY_SOURCES[6][1]
    lists = {source[1]: [f"10.0.{i}.{j}:8080" for j in range(1, 6)] for i, source in enumerate(PROXY_SOURCES)}
    urls: list[str] = []
    probed: list[str] = []

    def list_fetcher(url):
        urls.append(url)
        return lists[url]

    def probe_fn(proxy, vid):
        probed.append(proxy)
        return proxy == "http://10.0.1.1:8080"

    pool = make_pool(tmp_path, pool_size=2, sources=PROXY_SOURCES, list_fetcher=list_fetcher, probe_fn=probe_fn)
    got = pool.candidates("vid123")
    assert urls == [source[1] for source in PROXY_SOURCES]
    expected_probed = []
    for i, (_name, _url, scheme) in enumerate(PROXY_SOURCES):
        prefix = "socks5://" if scheme == "socks5" else "http://"
        expected_probed += [f"{prefix}10.0.{i}.{j}:8080" for j in (1, 2)]
    assert probed == expected_probed
    assert got == ["http://10.0.1.1:8080"]
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://10.0.1.1:8080"]["source"] == names[1]


def test_residential_and_mobile_sources_have_source_and_test_frequency_notes():
    from youtube.webdl import PROXY_SOURCE_LICENSES, PROXY_SOURCES

    by_name = {name: (url, scheme) for name, url, scheme in PROXY_SOURCES}
    assert by_name["solproxy-mobile"][0].endswith("/solproxy/sol-free-proxy-list/main/mobile.txt")
    assert by_name["solproxy-residential"][0].endswith("/solproxy/sol-free-proxy-list/main/residential.txt")
    assert by_name["solproxy-datacenter"][0].endswith("/solproxy/sol-free-proxy-list/main/datacenter.txt")
    assert by_name["proxmint-all"][0].endswith("/proxmint/free-proxy-list/main/proxies/all.txt")
    for name in ("solproxy-mobile", "solproxy-residential", "solproxy-datacenter"):
        assert "solproxy/sol-free-proxy-list" in PROXY_SOURCE_LICENSES[name]
        assert "every minute" in PROXY_SOURCE_LICENSES[name]
    assert "CC-BY-4.0" in PROXY_SOURCE_LICENSES["proxmint-all"]
    assert "every 30 minutes" in PROXY_SOURCE_LICENSES["proxmint-all"]


def test_new_auto_tested_sources_have_urls_and_licence_notes():
    from youtube.webdl import PROXY_SOURCE_LICENSES, PROXY_SOURCES

    by_name = {name: (url, scheme) for name, url, scheme in PROXY_SOURCES}
    assert by_name["stormsia-http"][0].endswith("/stormsia/proxy-list/main/http.txt")
    assert by_name["proxy-monster-http"][0].endswith("/proxy-monster/free-proxy-list/main/protocols/http.txt")
    assert by_name["hproxy-http"][0].endswith("/hproxy-com/free-proxy-list/main/http.txt")
    assert by_name["vmheaven-http"][0].endswith("/VMHeaven.io-Free-Proxy-List/main/verified/http.txt")
    assert by_name["bond2bill-http"][0].endswith("/bond2bill/free-proxies/main/http.txt")
    assert by_name["proxygenerator-http"][0].endswith("/ProxyGenerator/main/Stable/http.txt")
    assert by_name["proxygenerator-top-http"][0].endswith("/ProxyGenerator/main/MostStable/http.txt")
    assert by_name["thordata-top-http"][0].endswith("/awesome-free-proxy-list/main/proxies/top-http.txt")
    assert by_name["proxyscrape-socks5"][0].startswith("https://api.proxyscrape.com/v4/")
    assert by_name["proxyscrape-socks5"][1] == "socks5"
    for name, needle in (
        ("stormsia-http", "every minute"),
        ("proxy-monster-http", "every minute"),
        ("hproxy-http", "around the clock"),
        ("vmheaven-http", "every 15 minutes"),
        ("bond2bill-http", "hourly"),
        ("proxygenerator-http", "auto-updated"),
        ("proxygenerator-top-http", "TLS"),
        ("thordata-top-http", "daily-verified"),
        ("proxyscrape-socks5", "every 5 minutes"),
    ):
        assert needle in PROXY_SOURCE_LICENSES[name]


def test_new_auto_tested_sources_are_recorded_with_licences_and_urls():
    from youtube.webdl import PROXY_SOURCE_LICENSES, PROXY_SOURCES

    by_name = {name: (url, scheme) for name, url, scheme in PROXY_SOURCES}
    urls = [url for _name, url, _scheme in PROXY_SOURCES]
    assert len(urls) == len(set(urls))
    expected = {
        "free-proxy-hunter-http": "MuhammadUsamaMX/Free-Proxy-Hunter/main/proxies/http.txt",
        "deproxy-http": "deproxy-io/free-proxy-list/main/proxies/http.txt",
        "vakhov-http": "vakhov/fresh-proxy-list/master/http.txt",
        "proxypulse-http": "BlacKSnowDot0/Proxy-Pulse/main/http.txt",
        "skillter-http": "Skillter/ProxyGather/master/proxies/working-proxies-http.txt",
    }
    for name, suffix in expected.items():
        assert name in by_name
        assert by_name[name][0].endswith(suffix)
        assert by_name[name][1] == "http"
        assert PROXY_SOURCE_LICENSES[name]
        assert "youtube-credibility" not in PROXY_SOURCE_LICENSES[name]
    assert "every 6 hours" in PROXY_SOURCE_LICENSES["free-proxy-hunter-http"]
    assert "hourly" in PROXY_SOURCE_LICENSES["deproxy-http"]
    assert "10 minutes" in PROXY_SOURCE_LICENSES["vakhov-http"]
    assert "6 hours" in PROXY_SOURCE_LICENSES["proxypulse-http"]
    assert "30 minutes" in PROXY_SOURCE_LICENSES["skillter-http"]


def test_source_fetch_failure_falls_through_to_next_source(tmp_path):
    from youtube.webdl import PROXY_SOURCES

    def list_fetcher(url):
        if url == PROXY_SOURCES[0][1]:
            raise WebdlError("network", "down")
        if url == PROXY_SOURCES[1][1]:
            return ["10.9.9.9:8080"]
        return []

    pool = make_pool(tmp_path, sources=PROXY_SOURCES, list_fetcher=list_fetcher, probe_fn=lambda proxy, vid: True)
    assert pool.candidates("vid123") == ["http://10.9.9.9:8080"]


def test_probe_filter_keeps_only_working_in_order(tmp_path):
    proxies = [f"http://10.0.0.{i}:8080" for i in range(1, 7)]
    working = {"http://10.0.0.2:8080", "http://10.0.0.5:8080"}

    pool = make_pool(
        tmp_path,
        pool_size=10,
        list_fetcher=lambda url: proxies,
        probe_fn=lambda proxy, vid: proxy in working,
    )
    assert pool.candidates("vid123") == ["http://10.0.0.2:8080", "http://10.0.0.5:8080"]
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://10.0.0.2:8080"]["last_ok"] == "2026-12-29T12:00:00Z"
    assert cache["proxies"]["http://10.0.0.1:8080"]["last_ok"] is None
    assert cache["proxies"]["http://10.0.0.1:8080"]["failures"] == 1


def test_probe_caps_parallel_workers():
    assert PROXY_PROBE_WORKERS == 30


def test_ssl_self_signed_probe_is_dropped_not_crash():
    def request_fn(url, proxy, timeout):
        if "tls" in proxy:
            raise ssl.SSLCertVerificationError("self-signed certificate")
        if "timeout" in proxy:
            raise TimeoutError("timed out")
        if "ugly" in proxy:
            raise RuntimeError("broken proxy")
        return 200

    proxies = [
        "http://tls-bad:8083",
        "http://slow-timeout:8080",
        "http://good:8086",
        "http://ugly:8080",
    ]
    result = probe_proxies(
        proxies,
        "946sFU0XHCc",
        probe_fn=lambda proxy, vid: probe_proxy(proxy, vid, request_fn=request_fn),
    )
    assert result == ["http://good:8086"]


def test_probe_proxy_non_200_is_false():
    assert probe_proxy("http://p:80", "v", request_fn=lambda u, p, t: 403) is False
    assert probe_proxy("http://p:80", "v", request_fn=lambda u, p, t: 200) is True


def test_all_probes_fail_marks_pool_exhausted(tmp_path):
    pool = make_pool(
        tmp_path,
        pool_size=2,
        list_fetcher=lambda url: ["http://a:1", "http://b:2"],
        probe_fn=lambda proxy, vid: False,
    )
    assert pool.candidates("v1") == []
    assert pool.exhausted is True
    # No second list fetch once exhausted.
    calls = []

    def fetcher(url):
        calls.append(url)
        return ["http://c:3"]

    pool.list_fetcher = fetcher
    assert pool.candidates("v2") == []
    assert calls == []


# --------------------------------------------------------------------------- cache freshness


def test_cache_reused_within_hour_and_reprobed_after():
    clock = {"now": NOW}
    tmp_path = Path(__file__).parent / "_tmp_proxy_cache"
    import shutil

    shutil.rmtree(tmp_path, ignore_errors=True)
    tmp_path.mkdir(parents=True)
    list_calls: list[str] = []
    probe_calls: list[str] = []

    def list_fetcher(url):
        list_calls.append(url)
        return ["http://a:1", "http://b:2"]

    def probe_fn(proxy, vid):
        probe_calls.append(proxy)
        return proxy == "http://a:1"

    pool = make_pool(
        tmp_path,
        now=lambda: clock["now"],
        list_fetcher=list_fetcher,
        probe_fn=probe_fn,
    )
    assert pool.candidates("v1") == ["http://a:1"]
    assert len(list_calls) == 1
    assert len(probe_calls) == 2

    # Fresh cache: no new list fetch, no new probes.
    pool2 = make_pool(
        tmp_path,
        now=lambda: clock["now"],
        list_fetcher=list_fetcher,
        probe_fn=probe_fn,
    )
    assert pool2.candidates("v2") == ["http://a:1"]
    assert len(list_calls) == 1
    assert len(probe_calls) == 2

    # After more than one hour: re-probe.
    clock["now"] = NOW + timedelta(hours=1, seconds=1)
    pool3 = make_pool(
        tmp_path,
        now=lambda: clock["now"],
        list_fetcher=list_fetcher,
        probe_fn=probe_fn,
    )
    assert pool3.candidates("v3") == ["http://a:1"]
    assert len(list_calls) == 2
    assert len(probe_calls) == 4
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://a:1"]["last_ok"] == (NOW + timedelta(hours=1, seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    shutil.rmtree(tmp_path, ignore_errors=True)


# --------------------------------------------------------------------------- file verification


def test_verify_audio_file_size_and_ftyp(tmp_path):
    ok_file = make_audio(tmp_path / "ok.m4a")
    assert verify_audio_file(ok_file) == (True, "ok")

    small = make_audio(tmp_path / "small.m4a", size=50 * 1024)
    ok, reason = verify_audio_file(small)
    assert not ok and "too small" in reason

    exact = make_audio(tmp_path / "exact.m4a", size=PROXY_MIN_AUDIO_BYTES)
    ok, reason = verify_audio_file(exact)
    assert not ok and "too small" in reason

    bad_magic = make_audio(tmp_path / "bad.m4a", magic=b"<html><body>blocked")
    ok, reason = verify_audio_file(bad_magic)
    assert not ok and "ftyp" in reason

    assert verify_audio_file(tmp_path / "missing.m4a")[0] is False


def test_verify_audio_file_duration(tmp_path):
    good = make_audio(tmp_path / "good.m4a")
    assert verify_audio_file(good, expected_duration=34, duration_probe=lambda p: 34.5)[0] is True
    # Within 30 s margin.
    assert verify_audio_file(good, expected_duration=34, duration_probe=lambda p: 60.0)[0] is True
    ok, reason = verify_audio_file(good, expected_duration=600, duration_probe=lambda p: 34.0)
    assert not ok and "duration mismatch" in reason
    # No duration probe result: accept (cannot check).
    assert verify_audio_file(good, expected_duration=34, duration_probe=lambda p: None)[0] is True


# --------------------------------------------------------------------------- download retry logic


def _cached_pool(tmp_path: Path, proxies: list[str], **kwargs):
    pool = make_pool(
        tmp_path,
        list_fetcher=lambda url: proxies,
        probe_fn=lambda proxy, vid: True,
        **kwargs,
    )
    return pool


def test_download_drops_failed_proxy_and_uses_next(tmp_path):
    proxies = ["http://p1:1", "http://p2:2", "http://p3:3"]
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        if proxy == "http://p1:1":
            raise WebdlError("failed", "TLS error on googlevideo")
        return make_audio(workdir / f"{video_id}.m4a")

    pool = _cached_pool(tmp_path, proxies, max_tries=3, attempt_fn=attempt_fn, duration_probe=lambda p: 34.0)
    path = pool.download_audio("vid1", tmp_path / "work", expected_duration=34)
    assert path is not None and path.exists()
    assert attempted == ["http://p1:1", "http://p1:1", "http://p2:2"]
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://p1:1"]["last_failed"] == "2026-12-29T12:00:00Z"
    assert cache["proxies"]["http://p1:1"]["failures"] == 1
    assert cache["proxies"]["http://p1:1"]["consecutive_failures"] == 1
    assert cache["proxies"]["http://p2:2"]["last_ok"] == "2026-12-29T12:00:00Z"
    assert pool.failures == 1
    assert pool.tried == 3
    # p1 is no longer fresh for the next video; p2 is first.
    assert pool.fresh_proxies()[0] == "http://p2:2"
    assert "http://p1:1" not in pool.fresh_proxies()


def test_download_rejects_bad_file_and_tries_next(tmp_path):
    proxies = ["http://p1:1", "http://p2:2"]
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        if proxy == "http://p1:1":
            return make_audio(workdir / f"{video_id}.m4a", size=50 * 1024)  # too small
        return make_audio(workdir / f"{video_id}.m4a")

    pool = _cached_pool(tmp_path, proxies, max_tries=2, attempt_fn=attempt_fn, duration_probe=lambda p: 34.0)
    path = pool.download_audio("vid1", tmp_path / "work", expected_duration=34)
    assert path is not None
    assert attempted == ["http://p1:1", "http://p1:1", "http://p2:2"]
    assert pool.downloads == 1
    assert pool.failures == 1


def test_download_respects_max_tries(tmp_path):
    proxies = [f"http://p{i}:1" for i in range(1, 6)]
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        raise WebdlError("timeout", "timed out")

    pool = _cached_pool(tmp_path, proxies, max_tries=8, attempt_fn=attempt_fn)
    assert pool.download_audio("vid1", tmp_path / "work", max_tries=2) is None
    # 2 proxies x 2 tries each (initial try + one retry per proxy).
    assert len(attempted) == 4
    assert pool.failures == 2
    assert pool.last_attempts == 2
    assert pool.last_error == "timed out"
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://p1:1"]["failures"] == 1
    assert cache["proxies"]["http://p1:1"]["consecutive_failures"] == 1


def test_download_retries_same_proxy_once_and_recovers(tmp_path):
    proxies = ["http://p1:1", "http://p2:2"]
    attempted: list[str] = []

    def attempt_fn(proxy, video_id, workdir):
        attempted.append(proxy)
        if proxy == "http://p1:1" and attempted.count(proxy) == 1:
            raise WebdlError("timeout", "first try timed out")
        if proxy == "http://p1:1":
            return make_audio(workdir / f"{video_id}.m4a")
        raise AssertionError("p2 must not be tried when the retry succeeds")

    pool = _cached_pool(tmp_path, proxies, max_tries=2, attempt_fn=attempt_fn, duration_probe=lambda p: 34.0)
    path = pool.download_audio("vid1", tmp_path / "work", expected_duration=34)
    assert path is not None and path.exists()
    assert attempted == ["http://p1:1", "http://p1:1"]
    assert pool.tried == 2
    assert pool.downloads == 1
    assert pool.failures == 0
    assert pool.last_error == ""
    cache = json.loads(proxy_pool_path(tmp_path).read_text())
    assert cache["proxies"]["http://p1:1"]["failures"] == 0
    assert cache["proxies"]["http://p1:1"]["consecutive_failures"] == 0


def test_download_no_working_proxies_returns_none(tmp_path):
    pool = make_pool(
        tmp_path,
        list_fetcher=lambda url: ["http://a:1"],
        probe_fn=lambda proxy, vid: False,
        attempt_fn=lambda p, v, w: pytest.fail("must not attempt"),
    )
    assert pool.download_audio("vid1", tmp_path / "work") is None
    assert pool.exhausted is True


# --------------------------------------------------------------------------- fallback order


def _channel() -> Channel:
    return Channel(id="UCtest", name="Test Channel", handle="@test", lang="en")


def _video_row() -> dict:
    return {
        "video_id": "4a_80du_GCg",
        "channel_id": "UCtest",
        "channel_name": "Test Channel",
        "title": "Test video",
        "published_at": "2026-12-01T00:00:00Z",
        "duration": 34,
        "url": "https://www.youtube.com/watch?v=4a_80du_GCg",
        "description": "",
        "transcript_status": "pending",
        "transcript_reason": "no_captions",
        "updated_at": "2026-12-01T00:00:00Z",
    }


def _fake_transcribe(monkeypatch):
    import youtube.runner as runner_mod

    calls: list[str] = []

    def fake(
        audio_path,
        workdir,
        *,
        model_name=None,
        compute_type=None,
        language_hint=None,
        channel_lang=None,
        log=None,
        **kwargs,
    ):
        calls.append(str(audio_path))
        return {
            "text": "hello world from proxy audio",
            "segments": [{"start": 0.0, "end": 1.5, "text": "hello world from proxy audio"}],
            "language": "en",
        }

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake)
    return calls


def _make_fetcher(data_dir, monkeypatch, *, proxy_pool=None, webdl_audio=None, budget=None):
    catalog = {"4a_80du_GCg": _video_row()}
    stats: dict = {
        "failed": 0,
        "transcripts_new": 0,
        "whisper": 0,
        "webdl_transcripts": 0,
        "webdl_errors": 0,
        "proxy_transcripts": 0,
    }
    client = YtdlpClient(sleep_min=0, sleep_max=0, log=lambda m: None)
    fetcher = Fetcher(
        data_dir,
        client,
        catalog,
        {},
        stats,
        source="whisper",
        whisper=True,
        whisper_max=5,
        whisper_model="small",
        webdl=webdl_audio,
        webdl_budget=budget,
        proxy_pool=proxy_pool,
        log=lambda m: None,
    )
    fetcher.run_id = "test-run"
    return fetcher, _channel()


def test_fallback_order_webdl_then_whisper_skips_proxy(tmp_path, monkeypatch):
    transcribe_calls = _fake_transcribe(monkeypatch)
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    proxy_pool = make_pool(
        data_dir,
        max_tries=2,
        list_fetcher=lambda url: ["http://good:8086"],
        probe_fn=lambda proxy, vid: True,
        attempt_fn=lambda proxy, vid, workdir: (_ for _ in ()).throw(AssertionError("proxy must not be called when savenow succeeds")),
        duration_probe=lambda p: 34.0,
    )

    class FakeWebdl:
        last_result = {"title": "Test video"}

        def __init__(self):
            self.calls = []

        def fetch_audio_file(self, video_id, dest):
            self.calls.append(video_id)
            return make_audio(Path(dest) / f"{video_id}.mp3")

    fake_webdl = FakeWebdl()
    from youtube.webdl import WebdlBudget

    budget = WebdlBudget(data_dir, max_requests=1, monthly_cap=25, log=lambda m: None)
    fetcher, channel = _make_fetcher(
        data_dir, monkeypatch, proxy_pool=proxy_pool, webdl_audio=fake_webdl, budget=budget
    )
    row = fetcher.catalog["4a_80du_GCg"]
    outcome = fetcher._whisper_video("4a_80du_GCg", channel, row, fetcher.stats, first_request=False)
    assert outcome == "transcript"
    assert fake_webdl.calls == ["4a_80du_GCg"]  # savenow is the first choice
    assert len(transcribe_calls) == 1
    transcript_file = next((data_dir / "transcripts").rglob("*.jsonl"))
    transcript = read_jsonl(transcript_file)[0]
    assert transcript["transcript_source"] == "whisper"
    assert transcript["transcript_reason"] == "generated_from_audio"
    assert transcript["text"] == "hello world from proxy audio"
    assert fetcher.stats["webdl_transcripts"] == 1
    assert fetcher.stats["proxy_transcripts"] == 0
    assert fetcher.stats["webdl_errors"] == 0
    assert budget.run_requests == 1
    assert transcript["language"] == "en"


def test_fallback_order_webdl_failure_then_proxy(tmp_path, monkeypatch):
    transcribe_calls = _fake_transcribe(monkeypatch)
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    proxy_pool = make_pool(
        data_dir,
        max_tries=2,
        list_fetcher=lambda url: ["http://good:8086"],
        probe_fn=lambda proxy, vid: True,
        attempt_fn=lambda proxy, vid, workdir: make_audio(workdir / f"{vid}.m4a"),
        duration_probe=lambda p: 34.0,
    )

    class FakeWebdl:
        last_result = {}

        def __init__(self):
            self.calls = []

        def fetch_audio_file(self, video_id, dest):
            self.calls.append(video_id)
            raise WebdlError("failed", "download failed")

    fake_webdl = FakeWebdl()
    from youtube.webdl import WebdlBudget

    budget = WebdlBudget(data_dir, max_requests=1, monthly_cap=25, log=lambda m: None)
    fetcher, channel = _make_fetcher(
        data_dir, monkeypatch, proxy_pool=proxy_pool, webdl_audio=fake_webdl, budget=budget
    )
    row = fetcher.catalog["4a_80du_GCg"]
    assert fetcher._whisper_video("4a_80du_GCg", channel, row, fetcher.stats, first_request=False) == "transcript"
    assert fake_webdl.calls == ["4a_80du_GCg"]  # savenow tried first
    assert len(transcribe_calls) == 1
    transcript_file = next((data_dir / "transcripts").rglob("*.jsonl"))
    transcript = read_jsonl(transcript_file)[0]
    assert transcript["transcript_source"] == "whisper"
    assert transcript["transcript_reason"] == "generated_from_audio"
    assert fetcher.stats["webdl_errors"] == 1
    assert fetcher.stats["proxy_transcripts"] == 1
    assert fetcher.stats["webdl_transcripts"] == 0
    assert budget.run_requests == 1


def test_fallback_order_both_audio_sources_fail_leaves_no_row(tmp_path, monkeypatch):
    transcribe_calls = _fake_transcribe(monkeypatch)
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    proxy_pool = make_pool(
        data_dir,
        max_tries=1,
        list_fetcher=lambda url: ["http://a:1"],
        probe_fn=lambda proxy, vid: True,
        attempt_fn=lambda proxy, vid, workdir: (_ for _ in ()).throw(WebdlError("failed", "TLS error")),
    )

    class FakeWebdl:
        last_result = {}

        def fetch_audio_file(self, video_id, dest):
            raise WebdlError("failed", "download failed")

    from youtube.webdl import WebdlBudget

    budget = WebdlBudget(data_dir, max_requests=1, monthly_cap=25, log=lambda m: None)
    fetcher, channel = _make_fetcher(
        data_dir, monkeypatch, proxy_pool=proxy_pool, webdl_audio=FakeWebdl(), budget=budget
    )
    row = fetcher.catalog["4a_80du_GCg"]
    assert fetcher._whisper_video("4a_80du_GCg", channel, row, fetcher.stats, first_request=False) == "unavailable"
    assert transcribe_calls == []
    assert not (data_dir / "transcripts").exists()
    # One failure is not terminal: the row stays queued with its failure count.
    kept = fetcher.catalog["4a_80du_GCg"]
    assert kept["transcript_status"] == "pending"
    assert kept["audio_failure_count"] == 1
    assert kept["audio_failure_reason"] == "audio_unavailable"
    assert fetcher.stats["webdl_errors"] == 1
    assert budget.run_requests == 1
    from youtube.webdl import load_usage

    current_month = datetime.now(timezone.utc).strftime("%Y-%m")
    call = load_usage(data_dir)["months"][current_month]["calls"][0]
    assert call["success"] is False


def test_proxy_setup_enabled_only_with_whisper_capable_source(tmp_path):
    import youtube.runner as runner_mod

    pool, info = runner_mod._setup_proxy_pool(tmp_path, source="auto", max_tries=8, pool_size=40, log=lambda m: None)
    assert pool is not None and info["enabled"] is True
    pool, info = runner_mod._setup_proxy_pool(tmp_path, source="whisper", max_tries=2, pool_size=5, log=lambda m: None)
    assert pool is not None and pool.pool_size == 5 and info["enabled"] is True
    pool, info = runner_mod._setup_proxy_pool(tmp_path, source="ytdlp", max_tries=8, pool_size=40, log=lambda m: None)
    assert pool is None and info["enabled"] is False
    pool, info = runner_mod._setup_proxy_pool(tmp_path, source="auto", max_tries=0, pool_size=40, log=lambda m: None)
    assert pool is None and info["enabled"] is False


def test_download_failed_proxy_is_benched_for_an_hour(tmp_path):
    clock = {"now": NOW}
    probes: list[str] = []

    def list_fetcher(url):
        return ["http://a:1", "http://b:2", "http://c:3"]

    def probe_fn(proxy, vid):
        probes.append(proxy)
        return True  # all answer the watch page

    def attempt_fn(proxy, video_id, workdir):
        if proxy == "http://a:1":
            raise WebdlError("failed", "TLS error on googlevideo")
        return make_audio(workdir / f"{video_id}.m4a")

    pool = make_pool(
        tmp_path,
        now=lambda: clock["now"],
        max_tries=3,
        pool_size=10,
        list_fetcher=list_fetcher,
        probe_fn=probe_fn,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
    )
    assert pool.download_audio("v1", tmp_path / "work", expected_duration=34) is not None
    assert pool.fresh_proxies()[0] == "http://b:2"
    assert "http://a:1" not in pool.fresh_proxies()

    # Re-probing within the hour must not re-activate the download-failed proxy.
    pool2 = make_pool(
        tmp_path,
        now=lambda: clock["now"],
        max_tries=3,
        pool_size=10,
        list_fetcher=list_fetcher,
        probe_fn=probe_fn,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
    )
    probes.clear()
    # a is benched after the failed download; b (worked) and c (never tried) stay usable.
    assert pool2.probe_list("v2", refresh=True) == ["http://b:2", "http://c:3"]
    assert "http://a:1" not in pool2.fresh_proxies()
    assert "http://c:3" in pool2.fresh_proxies()

    # After an hour the bench expires and the proxy can work again.
    clock["now"] = NOW + timedelta(hours=1, seconds=1)
    pool3 = make_pool(
        tmp_path,
        now=lambda: clock["now"],
        max_tries=3,
        pool_size=10,
        list_fetcher=list_fetcher,
        probe_fn=probe_fn,
        attempt_fn=attempt_fn,
        duration_probe=lambda p: 34.0,
    )
    assert set(pool3.probe_list("v3", refresh=True)) == {"http://a:1", "http://b:2", "http://c:3"}


def test_audio_failure_keeps_captions_off_row_queued(tmp_path, monkeypatch):
    transcribe_calls = _fake_transcribe(monkeypatch)
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    proxy_pool = make_pool(
        data_dir,
        max_tries=1,
        list_fetcher=lambda url: ["http://a:1"],
        probe_fn=lambda proxy, vid: False,
    )
    fetcher, channel = _make_fetcher(data_dir, monkeypatch, proxy_pool=proxy_pool)
    row = fetcher.catalog["4a_80du_GCg"]
    outcome = fetcher.process_video("4a_80du_GCg", channel)
    assert outcome == "unavailable"
    assert transcribe_calls == []
    assert row["transcript_status"] == "pending"
    assert row["transcript_reason"] == "no_captions"


def test_silent_whisper_audio_marks_row_terminal_and_clears_cache(tmp_path, monkeypatch):
    import youtube.runner as runner_mod

    def fake_empty(audio_path, workdir, **kwargs):
        return {"text": "", "segments": [], "language": "en", "partial": False, "transcribed_seconds": 34.0}

    monkeypatch.setattr(runner_mod, "transcribe_audio", fake_empty)
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    proxy_pool = make_pool(
        data_dir,
        max_tries=1,
        list_fetcher=lambda url: ["http://good:8086"],
        probe_fn=lambda proxy, vid: True,
        attempt_fn=lambda proxy, vid, workdir: make_audio(workdir / f"{vid}.m4a"),
        duration_probe=lambda p: 34.0,
    )
    fetcher, channel = _make_fetcher(data_dir, monkeypatch, proxy_pool=proxy_pool)
    fetcher.catalog["4a_80du_GCg"].update(
        {"transcript_status": "failed", "transcript_reason": "captions_blocked", "route": "whisper"}
    )
    outcome = fetcher.process_video("4a_80du_GCg", channel)
    assert outcome == "unavailable"
    kept = fetcher.catalog["4a_80du_GCg"]
    assert kept["transcript_status"] == "unavailable"
    assert kept["transcript_reason"] == "no_speech"
    assert kept["route"] is None
    assert "no speech" in kept["transcript_error"]
    assert not (data_dir / "audio_cache" / "4a_80du_GCg").exists()


def test_members_only_proxy_error_marks_captions_blocked_row_terminal(tmp_path, monkeypatch):
    from youtube.proxy_pool import ProxyPoolError

    transcribe_calls = _fake_transcribe(monkeypatch)
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    proxy_pool = make_pool(
        data_dir,
        max_tries=2,
        list_fetcher=lambda url: ["http://a:1"],
        probe_fn=lambda proxy, vid: True,
        attempt_fn=lambda proxy, vid, workdir: (_ for _ in ()).throw(
            ProxyPoolError("members_only", "ERROR: Join this channel to get access to members-only content")
        ),
    )
    fetcher, channel = _make_fetcher(data_dir, monkeypatch, proxy_pool=proxy_pool)
    fetcher.catalog["4a_80du_GCg"].update(
        {"transcript_status": "failed", "transcript_reason": "captions_blocked", "route": "whisper"}
    )
    # Three failures for the same permanent reason mark the row terminal.
    assert fetcher.process_video("4a_80du_GCg", channel) == "unavailable"
    kept = fetcher.catalog["4a_80du_GCg"]
    assert kept["transcript_status"] == "failed"
    assert kept["route"] == "whisper"
    assert kept["audio_failure_count"] == 1
    assert fetcher.process_video("4a_80du_GCg", channel) == "unavailable"
    kept = fetcher.catalog["4a_80du_GCg"]
    assert kept["transcript_status"] == "failed"
    assert kept["audio_failure_count"] == 2
    assert fetcher.process_video("4a_80du_GCg", channel) == "unavailable"
    assert transcribe_calls == []
    kept = fetcher.catalog["4a_80du_GCg"]
    assert kept["transcript_status"] == "unavailable"
    assert kept["transcript_reason"] == "members_only"
    assert kept["audio_failure_count"] == 3
    assert kept["route"] is None
    assert "members-only" in kept["transcript_error"]


def test_whisper_video_passes_wall_deadline_to_proxy_download(tmp_path, monkeypatch):
    transcribe_calls = _fake_transcribe(monkeypatch)
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    deadlines = []

    class FakeProxyPool:
        max_tries = 2
        attempts_per_proxy = 2
        exhausted = False
        failures = 0
        last_attempts = 0
        last_error = ""
        last_error_kind = ""

        def download_audio(self, video_id, dest, *, expected_duration=None, deadline=None):
            deadlines.append(deadline)
            return make_audio(Path(dest) / f"{video_id}.m4a")

    fetcher, channel = _make_fetcher(data_dir, monkeypatch, proxy_pool=FakeProxyPool())
    fetcher.whisper_download_deadline = 1234.0
    row = fetcher.catalog["4a_80du_GCg"]
    outcome = fetcher._whisper_video("4a_80du_GCg", channel, row, fetcher.stats, first_request=False)
    assert outcome == "transcript"
    assert deadlines == [1234.0]
    assert len(transcribe_calls) == 1


def test_captions_blocked_row_stays_queued_when_proxy_pool_exhausted(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    proxy_pool = make_pool(
        data_dir,
        max_tries=1,
        list_fetcher=lambda url: ["http://a:1"],
        probe_fn=lambda proxy, vid: True,
        attempt_fn=lambda proxy, vid, workdir: (_ for _ in ()).throw(WebdlError("failed", "TLS error")),
    )
    fetcher, channel = _make_fetcher(data_dir, monkeypatch, proxy_pool=proxy_pool)
    fetcher.catalog["4a_80du_GCg"].update(
        {"transcript_status": "pending", "transcript_reason": "captions_blocked", "route": "whisper"}
    )
    outcome = fetcher.process_video("4a_80du_GCg", channel)
    assert outcome == "unavailable"
    kept = fetcher.catalog["4a_80du_GCg"]
    assert kept["transcript_status"] == "pending"
    assert kept["transcript_reason"] == "captions_blocked"
    assert kept["route"] == "whisper"
