"""Offline tests for the mihomo Actions route helpers and CLI."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

from youtube.mihomo import (
    AUDIO_PREFERRED_TYPES,
    DEFAULT_AUDIO_PROBE_CANDIDATES,
    DEFAULT_CONTROLLER_PORT,
    DEFAULT_LISTENER_PORT_START,
    DEFAULT_MAX_NODES,
    DEFAULT_MIXED_PORT,
    MIHOMO_SOURCES,
    WATCH_PROBE_URL,
    YOUTUBE_204_URL,
    build_config,
    fetch_clash_lists,
    health_update_from_log,
    node_key,
    parse_clash_yaml,
    parse_health,
    rank_working_nodes,
    select_audio_nodes,
    summarize_counts,
    test_nodes as run_node_tests,
    update_health,
)

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "youtube" / "mihomo_route.py"


def _node(name, typ, server, port=443, **extra):
    return {"name": name, "type": typ, "server": server, "port": port, **extra}


def test_parse_clash_yaml_dedupes_and_records_stats():
    text = """proxies:
- name: A
  type: VLESS
  server: a.example
  port: 443
  uuid: u1
- name: B
  type: ss
  server: b.example
  port: 8388
  cipher: aes-128-gcm
  password: p1
- name: A-dup
  type: vless
  server: a.example
  port: 443
  uuid: u1
- name: bad
  type: unknown
  server: x.example
  port: 1
- name: missing
  type: ss
  server: ""
  port: 1
"""
    nodes, stats = parse_clash_yaml(text, "src1")
    assert len(nodes) == 2
    assert nodes[0]["type"] == "vless"
    assert nodes[0]["name"] == "src1-1-A"
    assert nodes[0]["src"] == "src1"
    assert nodes[1]["name"] == "src1-2-B"
    assert nodes[1]["port"] == 8388
    assert stats["listed"] == 5
    assert stats["kept"] == 2
    assert stats["skipped"] == 3
    assert stats["by_type"] == {"vless": 1, "ss": 1}

    seen: set[str] = set()
    first, _ = parse_clash_yaml(text, "s1", seen)
    second, st2 = parse_clash_yaml(text, "s2", seen)
    assert len(first) == 2 and second == []
    assert st2["kept"] == 0 and st2["skipped"] == 5

    # Real lists can contain stray C1 control bytes; strip them before YAML parse.
    noisy = "proxies:\n- name: C\n  type: ss\n  server: c.example\n  port: 1\n  note: bad\x9fbyte\n"
    noisy_nodes, noisy_stats = parse_clash_yaml(noisy, "src2")
    assert [n["name"] for n in noisy_nodes] == ["src2-1-C"]
    assert noisy_stats["kept"] == 1


def test_node_key_is_stable_and_ignores_name():
    a = _node("a", "vless", "same.example", uuid="u1")
    b = _node("b", "vless", "same.example", uuid="u1")
    c = _node("c", "ss", "same.example", cipher="aes-128-gcm", password="p")
    d = _node("d", "vless", "other.example", uuid="u1")
    assert node_key(a) == node_key(b)
    assert len(node_key(a)) == 16
    assert int(node_key(a), 16) >= 0
    assert node_key(a) != node_key(c)
    assert node_key(a) != node_key(d)


def test_fetch_clash_lists_handles_source_failure_and_dedupes():
    yaml_text = "proxies:\n- name: n\n  type: vless\n  server: same.example\n  port: 443\n  uuid: u\n"

    def fetcher(url, timeout=20.0):
        if "mahdibland" in url:
            raise RuntimeError("boom")
        return yaml_text

    nodes, summary = fetch_clash_lists(fetcher=fetcher)
    assert len(MIHOMO_SOURCES) == 5
    assert {s["name"] for s in MIHOMO_SOURCES} == {"f735", "nilvox", "mahdi", "wzm", "snakem"}
    assert all(s.get("license") for s in MIHOMO_SOURCES)
    assert len(nodes) == 1
    assert summary["listed"] == 4
    assert summary["unique"] == 1
    assert summary["by_type"] == {"vless": 1}
    assert len(summary["errors"]) == 1
    assert summary["errors"][0]["source"] == "mahdi"
    assert summary["by_source"]["mahdi"]["error"]
    assert summary["by_source"]["f735"]["kept"] == 1


def test_build_config_has_local_mixed_port_no_tun_and_optional_listeners():
    nodes = [
        {**_node("src-1-a", "vless", "a.example", uuid="u1"), "src": "src"},
        {**_node("src-2-b", "ss", "b.example", cipher="aes-128-gcm", password="p"), "src": "src"},
    ]
    cfg = yaml.safe_load(build_config(nodes))
    assert cfg["mixed-port"] == DEFAULT_MIXED_PORT == 7890
    assert cfg["allow-lan"] is False
    assert cfg["bind-address"] == "127.0.0.1"
    assert cfg["mode"] == "global"
    assert cfg["external-controller"] == f"127.0.0.1:{DEFAULT_CONTROLLER_PORT}"
    assert cfg["tun"] == {"enable": False}
    assert cfg["rules"] == ["MATCH,DIRECT"]
    assert "listeners" not in cfg
    assert all("src" not in p for p in cfg["proxies"])

    cfg2 = yaml.safe_load(
        build_config(
            nodes,
            listener_ports=[("src-2-b", 17891), ("src-1-a", 17892)],
        )
    )
    assert cfg2["listeners"] == [
        {
            "name": "mihomo-0",
            "type": "mixed",
            "listen": "127.0.0.1",
            "port": 17891,
            "proxy": "src-2-b",
            "udp": False,
        },
        {
            "name": "mihomo-1",
            "type": "mixed",
            "listen": "127.0.0.1",
            "port": 17892,
            "proxy": "src-1-a",
            "udp": False,
        },
    ]
    assert DEFAULT_LISTENER_PORT_START == 17891
    assert DEFAULT_MAX_NODES == 4
    assert AUDIO_PREFERRED_TYPES == {"vless", "ss"}


def test_rank_working_nodes_prefers_proven_audio_then_ss_then_vless_then_delay():
    nodes = [
        {**_node("vmess-fast", "vmess", "v.example", port=1), "src": "s", "watch_ok": True, "watch_delay": 5, "delay": 5},
        {**_node("vless-nosuccess", "vless", "a.example", port=2), "src": "s", "watch_ok": True, "watch_delay": 100, "delay": 10},
        {**_node("vless-success", "vless", "a.example", port=3), "src": "s", "watch_ok": True, "watch_delay": 200, "delay": 20},
        {**_node("ss-down", "ss", "c.example", port=4), "src": "s", "watch_ok": False, "watch_delay": None, "delay": None},
        {**_node("vless-faster", "vless", "a.example", port=5), "src": "s", "watch_ok": True, "watch_delay": 50, "delay": 30},
        {**_node("ss-ok", "ss", "d.example", port=6), "src": "s", "watch_ok": True, "watch_delay": 150, "delay": 40},
    ]
    health = {
        node_key(nodes[2]): {"successes": 2, "last_success_ts": 50.0},
        node_key(nodes[1]): {"successes": 0},
    }
    ranked = rank_working_nodes(nodes, health, max_nodes=3)
    assert [n["name"] for n in ranked] == ["vless-success", "ss-ok", "vless-faster"]
    assert all(n["watch_ok"] for n in ranked)

    ranked_all = rank_working_nodes(nodes, health, max_nodes=10)
    assert [n["name"] for n in ranked_all] == [
        "vless-success",
        "ss-ok",
        "vless-faster",
        "vless-nosuccess",
        "vmess-fast",
    ]
    assert "ss-down" not in [n["name"] for n in ranked_all]
    assert len(ranked_all) == 5
    assert [n["name"] for n in rank_working_nodes(nodes, health, max_nodes=None)] == [
        "vless-success",
        "ss-ok",
        "vless-faster",
        "vless-nosuccess",
        "vmess-fast",
    ]


def test_rank_working_nodes_demotes_nodes_with_audio_probe_or_run_failures():
    nodes = [
        {**_node("ss-clean", "ss", "a.example", port=1), "src": "s", "watch_ok": True, "watch_delay": 80, "delay": 10},
        {**_node("ss-failed", "ss", "b.example", port=2), "src": "s", "watch_ok": True, "watch_delay": 20, "delay": 5},
        {**_node("vless-clean", "vless", "c.example", port=3), "src": "s", "watch_ok": True, "watch_delay": 10, "delay": 1},
        {**_node("ss-proven", "ss", "d.example", port=4), "src": "s", "watch_ok": True, "watch_delay": 300, "delay": 90},
    ]
    health = {
        node_key(nodes[1]): {"probe_failures": 2, "last_probe_reason": "bot_blocked"},
        node_key(nodes[3]): {"probe_successes": 1, "last_probe_ts": 99.0},
    }
    ranked = rank_working_nodes(nodes, health, max_nodes=None)
    assert [n["name"] for n in ranked] == ["ss-proven", "ss-clean", "vless-clean", "ss-failed"]


def test_rank_working_nodes_treats_failure_after_success_as_unproven():
    nodes = [
        {**_node("ss-clean", "ss", "a.example", port=1), "src": "s", "watch_ok": True, "watch_delay": 80, "delay": 10},
        {**_node("ss-stale", "ss", "b.example", port=2), "src": "s", "watch_ok": True, "watch_delay": 20, "delay": 5},
    ]
    health = {
        node_key(nodes[1]): {
            "successes": 5,
            "last_success_ts": 1000.0,
            "failures": 1,
            "last_failure_ts": 2000.0,
        }
    }
    ranked = rank_working_nodes(nodes, health, max_nodes=None)
    assert [n["name"] for n in ranked] == ["ss-clean", "ss-stale"]


def test_select_audio_nodes_reprobes_stale_proven_node_after_failure():
    stale = {**_node("ss-stale", "ss", "a.example", port=1), "src": "s", "watch_ok": True}
    health = {
        node_key(stale): {
            "type": "ss",
            "successes": 5,
            "last_success_ts": 1000.0,
            "failures": 1,
            "last_failure_ts": 2000.0,
        }
    }
    calls: list[str] = []

    def probe(node):
        calls.append(node["name"])
        return {"ok": False, "seconds": 1.0, "reason": "bot_blocked"}

    result = select_audio_nodes([stale], health, max_nodes=4, probe_fn=probe, limit=10, now=3000.0)
    assert calls == ["ss-stale"]
    assert result["selected"] == [stale]
    assert result["fallback"] is True
    assert result["probed"] == 1
    assert result["ok"] == 0
    assert health[node_key(stale)]["probe_failures"] == 1


def test_select_audio_nodes_keeps_proven_nodes_and_skips_no_audio_nodes():
    proven = {**_node("ss-proven", "ss", "a.example", port=1), "src": "s", "watch_ok": True}
    probed_proven = {**_node("ss-probed-proven", "ss", "d.example", port=4), "src": "s", "watch_ok": True}
    ok_probe = {**_node("ss-probe", "ss", "b.example", port=2), "src": "s", "watch_ok": True}
    no_audio = {**_node("vless-bad", "vless", "c.example", port=3), "src": "s", "watch_ok": True}
    health = {
        node_key(proven): {"type": "ss", "successes": 1, "failures": 0},
        node_key(probed_proven): {
            "type": "ss",
            "probe_successes": 1,
            "last_probe_ok": True,
            "last_probe_ts": 500.0,
        },
    }
    calls: list[str] = []

    def probe(node):
        calls.append(node["name"])
        if node["name"] == "ss-probe":
            return {"ok": True, "seconds": 3.2, "bytes": 548362}
        return {"ok": False, "seconds": 2.0, "error": "Sign in to confirm you are not a bot", "reason": "bot_blocked"}

    result = select_audio_nodes(
        [proven, ok_probe, no_audio], health, max_nodes=3, probe_fn=probe, limit=10, now=1234.0
    )
    assert [n["name"] for n in result["selected"]] == ["ss-proven", "ss-probe"]
    assert calls == ["ss-probe", "vless-bad"]
    assert result["fallback"] is False
    assert result["probed"] == 2
    assert result["ok"] == 1
    assert result["proven"] == 1
    saved = result["health"]
    assert saved[node_key(proven)]["successes"] == 1
    assert saved[node_key(ok_probe)]["probe_successes"] == 1
    assert saved[node_key(ok_probe)]["last_probe_ts"] == 1234.0
    assert saved[node_key(no_audio)]["probe_failures"] == 1
    assert saved[node_key(no_audio)]["last_probe_reason"] == "bot_blocked"
    assert "http://127.0.0.1" not in json.dumps(saved)
    result2 = select_audio_nodes(
        [probed_proven], health, max_nodes=1, probe_fn=probe, limit=10, now=1300.0
    )
    assert result2["selected"] == [probed_proven]
    assert result2["proven"] == 1
    assert result2["probed"] == 0
    assert calls == ["ss-probe", "vless-bad"]


def test_select_audio_nodes_respects_probe_limit_and_falls_back_to_ranked_watch_ok():
    nodes = [
        {**_node(f"vless-{i}", "vless", f"n{i}.example", port=i + 1), "src": "s", "watch_ok": True}
        for i in range(4)
    ]
    calls: list[str] = []

    def probe(node):
        calls.append(node["name"])
        return {"ok": False, "seconds": 1.0, "reason": "bot_blocked", "error": "bot check"}

    result = select_audio_nodes(nodes, {}, max_nodes=2, probe_fn=probe, limit=3, now=50.0)
    assert [n["name"] for n in result["selected"]] == ["vless-0", "vless-1"]
    assert calls == ["vless-0", "vless-1", "vless-2"]
    assert result["fallback"] is True
    assert result["probed"] == 3
    assert result["ok"] == 0
    assert DEFAULT_AUDIO_PROBE_CANDIDATES >= 4


def test_health_update_from_log_counts_only_selected_proxy_urls():
    summary = {
        "selected_nodes": [
            {"proxy_url": "http://127.0.0.1:7890", "key": "k1", "type": "vless"},
            {"proxy_url": "http://127.0.0.1:17891", "key": "k2", "type": "ss"},
        ]
    }
    run_log = """[proxy:http_403] http://127.0.0.1:7890 failed for v1 (try 1/2): HTTP 403
[proxy] ok v1 via http://127.0.0.1:7890 (123 bytes)
[proxy:proxy_dead] http://127.0.0.1:17891 failed for v2 (try 1/2): connect timeout
[proxy] ok v3 via http://127.0.0.1:9999 (456 bytes)
[proxy] ok v4 via http://127.0.0.1:17891 (789 bytes)
"""
    health = health_update_from_log({}, summary, run_log, now=1000.0)
    assert health["k1"]["type"] == "vless"
    assert health["k1"]["successes"] == 1
    assert health["k1"]["failures"] == 1
    assert health["k1"]["last_success_ts"] == 1000.0
    assert health["k1"]["last_failure_ts"] == 1000.0
    assert health["k2"]["type"] == "ss"
    assert health["k2"]["successes"] == 1
    assert health["k2"]["failures"] == 1
    assert "k3" not in health
    assert all("127.0.0.1" not in key for key in health)


def test_parse_and_update_health_round_trip(tmp_path):
    path = tmp_path / "health.json"
    assert parse_health(path) == {}
    path.write_text("not json", encoding="utf-8")
    assert parse_health(path) == {}
    data = {"k1": {"type": "vless", "successes": 2, "failures": 1}}
    update_health(path, data)
    assert parse_health(path) == data


def test_summarize_counts_per_type_and_totals():
    results = [
        {"type": "vless", "reached_204": True, "watch_ok": True},
        {"type": "vless", "reached_204": True, "watch_ok": False},
        {"type": "ss", "reached_204": False, "watch_ok": False},
        {"type": "vmess", "reached_204": True, "watch_ok": True},
    ]
    selected = [{"type": "vless"}, {"type": "vmess"}]
    summary = summarize_counts(results, selected)
    assert summary["per_type"]["vless"] == {
        "tested": 2,
        "reached_204": 2,
        "watch_ok": 1,
        "selected": 1,
    }
    assert summary["per_type"]["ss"] == {
        "tested": 1,
        "reached_204": 0,
        "watch_ok": 0,
        "selected": 0,
    }
    assert summary["per_type"]["vmess"]["selected"] == 1
    assert summary["totals"] == {
        "tested": 4,
        "reached_204": 3,
        "watch_ok": 2,
        "selected": 2,
    }


def test_test_nodes_runs_watch_stage_only_for_204_passed_nodes():
    nodes = [
        {**_node("a", "vless", "a.example"), "src": "s"},
        {**_node("b", "ss", "b.example"), "src": "s"},
        {**_node("c", "vmess", "c.example"), "src": "s"},
    ]
    calls: list[tuple[str, str, int]] = []

    def probe(base, name, url, timeout_ms):
        calls.append((name, url, timeout_ms))
        if url == YOUTUBE_204_URL:
            return {"ok": name in ("a", "b"), "delay": 10}
        if url == WATCH_PROBE_URL:
            return {"ok": name == "a", "delay": 20}
        raise AssertionError(f"unexpected URL {url}")

    timings: dict[str, float] = {}
    results = run_node_tests("http://127.0.0.1:9090", nodes, workers=4, probe_fn=probe, timings=timings)
    assert timings["probe_204_seconds"] >= 0.0
    assert timings["watch_probe_seconds"] >= 0.0
    assert [r["name"] for r in results] == ["a", "b", "c"]
    assert results[0]["reached_204"] is True and results[0]["watch_ok"] is True
    assert results[0]["delay"] == 10 and results[0]["watch_delay"] == 20
    assert results[1]["reached_204"] is True and results[1]["watch_ok"] is False
    assert results[1]["watch_delay"] is None
    assert results[2]["reached_204"] is False and results[2]["watch_ok"] is False
    assert sum(1 for c in calls if c[1] == YOUTUBE_204_URL) == 3
    assert sum(1 for c in calls if c[1] == WATCH_PROBE_URL) == 2
    assert all(c[2] == 3000 for c in calls if c[1] == YOUTUBE_204_URL)
    assert all(c[2] == 6000 for c in calls if c[1] == WATCH_PROBE_URL)


def _run_cli(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=15,
        env=env,
    )


def test_finish_merges_status_and_updates_health_without_node_secrets(tmp_path):
    workdir = tmp_path / "work"
    workdir.mkdir()
    summary = {
        "wall_seconds": 12.5,
        "listed": 5,
        "unique_nodes": 2,
        "reached_204": 2,
        "watch_ok": 1,
        "selected": 1,
        "per_type": {
            "vless": {"tested": 1, "reached_204": 1, "watch_ok": 1, "selected": 1},
            "ss": {"tested": 1, "reached_204": 1, "watch_ok": 0, "selected": 0},
        },
        "selected_types": {"vless": 1},
        "selected_nodes": [
            {"key": "k1", "type": "vless", "proxy_url": "http://127.0.0.1:7890", "recent_success": False}
        ],
        "timings": {
            "node_list_seconds": 2.0,
            "probe_204_seconds": 5.0,
            "watch_probe_seconds": 6.0,
            "audio_probe_seconds": 4.0,
        },
        "audio_probe": {"candidates": 3, "probed": 2, "ok": 1, "proven": 1, "fallback": False},
    }
    (workdir / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    run_log = tmp_path / "run.log"
    run_log.write_text("[proxy] ok abc via http://127.0.0.1:7890 (100 bytes)\n", encoding="utf-8")
    health = tmp_path / "health.json"
    status = tmp_path / "whisper_status.json"
    status.write_text(
        json.dumps(
            {
                "run_id": "53181508722",
                "route_used": "mihomo",
                "queue_size": 280,
                "free_caption_apis": {"kept": True},
            }
        ),
        encoding="utf-8",
    )
    env = {**os.environ, "GITHUB_RUN_ID": "53181508722"}
    proc = _run_cli(
        "finish",
        "--workdir",
        str(workdir),
        "--health-file",
        str(health),
        "--run-log",
        str(run_log),
        "--status-file",
        str(status),
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(status.read_text(encoding="utf-8"))
    assert result["run_id"] == "53181508722"
    assert result["route_used"] == "mihomo"
    assert result["queue_size"] == 280
    assert result["free_caption_apis"] == {"kept": True}
    route = result["mihomo_route"]
    assert route["unique_nodes"] == 2
    assert route["watch_ok"] == 1
    assert route["selected"] == 1
    assert route["per_type"]["vless"]["selected"] == 1
    assert route["selected_types"] == {"vless": 1}
    assert route["timings"]["probe_204_seconds"] == 5.0
    assert route["audio_probe"]["ok"] == 1
    serialized = json.dumps(result)
    assert "http://127.0.0.1:7890" not in serialized
    assert "selected_nodes" not in route
    saved_health = parse_health(health)
    assert saved_health["k1"]["successes"] == 1
    assert saved_health["k1"]["type"] == "vless"


def test_finish_does_not_annotate_status_for_another_run(tmp_path):
    workdir = tmp_path / "work"
    workdir.mkdir()
    (workdir / "summary.json").write_text(json.dumps({"selected": 1, "per_type": {}}), encoding="utf-8")
    run_log = tmp_path / "run.log"
    run_log.write_text("", encoding="utf-8")
    health = tmp_path / "health.json"
    status = tmp_path / "whisper_status.json"
    original = {"run_id": "old", "route_used": "proxy", "free_caption_apis": {"kept": True}}
    status.write_text(json.dumps(original), encoding="utf-8")
    env = {**os.environ, "GITHUB_RUN_ID": "new"}
    proc = _run_cli(
        "finish",
        "--workdir",
        str(workdir),
        "--health-file",
        str(health),
        "--run-log",
        str(run_log),
        "--status-file",
        str(status),
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(status.read_text(encoding="utf-8")) == original
    assert health.exists()


def test_finish_does_not_annotate_status_without_run_id_under_actions(tmp_path):
    workdir = tmp_path / "work"
    workdir.mkdir()
    (workdir / "summary.json").write_text(
        json.dumps({"selected": 1, "selected_types": {"vless": 1}, "per_type": {}}),
        encoding="utf-8",
    )
    run_log = tmp_path / "run.log"
    run_log.write_text("", encoding="utf-8")
    health = tmp_path / "health.json"
    status = tmp_path / "whisper_status.json"
    original = {"route_used": "proxy", "free_caption_apis": {"kept": True}}
    status.write_text(json.dumps(original), encoding="utf-8")
    env = {**os.environ, "GITHUB_RUN_ID": "53181508722"}
    proc = _run_cli(
        "finish",
        "--workdir",
        str(workdir),
        "--health-file",
        str(health),
        "--run-log",
        str(run_log),
        "--status-file",
        str(status),
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(status.read_text(encoding="utf-8")) == original
    assert health.exists()


def test_stop_cli_handles_missing_pid(tmp_path):
    proc = _run_cli("stop", "--workdir", str(tmp_path / "none"))
    assert proc.returncode == 0, proc.stderr
