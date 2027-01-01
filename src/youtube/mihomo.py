"""Helpers for the Actions-run local mihomo audio route.

Fetches public Clash node lists into a temp directory, builds a mihomo config
without TUN, tests nodes through the mihomo controller, ranks the nodes that
reach the YouTube watch page, and keeps small health records outside git.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

import requests
import yaml

from .constants import PROXY_USER_AGENT
from .util import atomic_write_text

# Public Clash YAML lists used in the 2027-01-01 local proof. Licence notes
# are kept here and in docs/youtube-download-sources.md. No node list is
# committed to the repository.
MIHOMO_SOURCES: tuple[dict[str, str], ...] = (
    {
        "name": "f735",
        "url": "https://735754647.github.io/Free-Nodes/clash.yaml",
        "license": "MIT",
        "note": "Twice daily, publish self-test",
    },
    {
        "name": "nilvox",
        "url": "https://raw.githubusercontent.com/nilvox/node-subscription/main/dist/clash.yaml",
        "license": "MIT",
        "note": "About hourly/2 h, self-tested sample of 500",
    },
    {
        "name": "mahdi",
        "url": "https://raw.githubusercontent.com/mahdibland/V2RayAggregator/master/Eternity.yml",
        "license": "GPL-3.0",
        "note": "About every 12 h, tested",
    },
    {
        "name": "wzm",
        "url": "https://raw.githubusercontent.com/wzmwayne/proxy-node/main/output/aio/clash.yaml",
        "license": "The Unlicense",
        "note": "Every 4 h, tested",
    },
    {
        "name": "snakem",
        "url": "https://raw.githubusercontent.com/snakem982/proxypool/main/source/clash-meta-2.yaml",
        "license": "GPL-3.0",
        "note": "4 times a day; client url-test, server self-test not confirmed",
    },
)

AUDIO_TYPE_PRIORITY = {
    "ss": 0,
    "vless": 1,
    "vmess": 2,
    "trojan": 2,
}
AUDIO_PREFERRED_TYPES = {"vless", "ss"}
YOUTUBE_204_URL = "https://www.youtube.com/generate_204"
WATCH_PROBE_URL = "https://www.youtube.com/watch?v=946sFU0XHCc"
DEFAULT_MIXED_PORT = 7890
DEFAULT_CONTROLLER_PORT = 9090
DEFAULT_LISTENER_PORT_START = 17891
DEFAULT_MAX_NODES = 4
DEFAULT_AUDIO_PROBE_CANDIDATES = 24
DEFAULT_AUDIO_PROBE_SECONDS = 120.0
SUPPORTED_TYPES = {
    "ss",
    "ssr",
    "vmess",
    "vless",
    "trojan",
    "hysteria",
    "hysteria2",
    "tuic",
    "anytls",
    "socks5",
    "http",
}

_SUCCESS_RE = re.compile(r"\[proxy\] ok \S+ via (http://127\.0\.0\.1:\d+)")
_FAILURE_RE = re.compile(r"\[proxy(?::[^\]]+)?\] (http://127\.0\.0\.1:\d+) failed for")


def _node_signature(node: dict[str, Any]) -> str:
    clean = {k: v for k, v in node.items() if k not in ("name", "src")}
    return json.dumps(clean, sort_keys=True, ensure_ascii=False, default=str)


def node_key(node: dict[str, Any]) -> str:
    """Stable 16-hex fingerprint of a node config (no name or credentials in clear)."""
    return hashlib.sha256(_node_signature(node).encode("utf-8")).hexdigest()[:16]


def parse_clash_yaml(
    text: str,
    source: str,
    seen: set[str] | None = None,
    *,
    max_nodes: int | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Parse one Clash/mihomo YAML list into unique supported proxy nodes."""
    if seen is None:
        seen = set()
    # Some public lists carry stray C0/C1 control characters that PyYAML rejects.
    clean_text = "".join(
        ch for ch in (text or "") if ch in "\n\r\t" or (ord(ch) >= 0x20 and not (0x7F <= ord(ch) <= 0x9F))
    )
    loaded = yaml.safe_load(clean_text) or {}
    proxies = loaded.get("proxies") if isinstance(loaded, dict) else None
    if not isinstance(proxies, list):
        proxies = []
    nodes: list[dict[str, Any]] = []
    by_type: Counter[str] = Counter()
    skipped = 0
    for raw in proxies:
        if max_nodes is not None and len(nodes) >= max_nodes:
            break
        if not isinstance(raw, dict):
            skipped += 1
            continue
        node = copy.deepcopy(raw)
        typ = str(node.get("type") or "").strip().lower()
        name = str(node.get("name") or "").strip()
        server = str(node.get("server") or "").strip()
        try:
            port = int(node.get("port") or 0)
        except (TypeError, ValueError):
            port = 0
        if not typ or typ not in SUPPORTED_TYPES or not name or not server or not (0 < port < 65536):
            skipped += 1
            continue
        node["type"] = typ
        node["port"] = port
        signature = _node_signature(node)
        if signature in seen:
            skipped += 1
            continue
        seen.add(signature)
        node["name"] = f"{source}-{len(nodes) + 1}-{name}"[:180]
        node["src"] = source
        nodes.append(node)
        by_type[typ] += 1
    stats = {
        "source": source,
        "listed": len(proxies),
        "kept": len(nodes),
        "skipped": skipped,
        "by_type": dict(by_type),
    }
    return nodes, stats


def _default_fetcher(url: str, timeout: float = 20.0) -> str:
    response = requests.get(url, timeout=timeout, headers={"User-Agent": PROXY_USER_AGENT})
    response.raise_for_status()
    return response.text


def fetch_clash_lists(
    sources: tuple[dict[str, str], ...] | list[dict[str, str]] = MIHOMO_SOURCES,
    fetcher: Callable[..., str] | None = None,
    timeout: float = 20.0,
    max_nodes: int | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Fetch and merge all public node lists; one failed source does not stop the rest."""
    fetch = fetcher or _default_fetcher
    seen: set[str] = set()
    nodes: list[dict[str, Any]] = []
    by_type: Counter[str] = Counter()
    by_source: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, str]] = []
    total_listed = 0
    total_kept = 0
    source_meta: list[dict[str, str]] = []
    for source in sources:
        name = str(source.get("name") or "")
        url = str(source.get("url") or "")
        meta = {
            "name": name,
            "url": url,
            "license": str(source.get("license") or ""),
            "note": str(source.get("note") or ""),
        }
        source_meta.append(meta)
        entry: dict[str, Any] = {**meta, "listed": 0, "kept": 0, "skipped": 0, "by_type": {}}
        try:
            text = fetch(url, timeout=timeout)
            parsed, stats = parse_clash_yaml(text, name, seen, max_nodes=max_nodes)
        except Exception as exc:  # noqa: BLE001 - keep other sources usable
            message = f"{type(exc).__name__}: {str(exc)[:160]}"
            entry["error"] = message
            by_source[name] = entry
            errors.append({"source": name, "error": message})
            continue
        nodes.extend(parsed)
        by_type.update(stats["by_type"])
        total_listed += int(stats["listed"])
        total_kept += int(stats["kept"])
        entry.update({k: stats[k] for k in ("listed", "kept", "skipped", "by_type")})
        by_source[name] = entry
    summary = {
        "listed": total_listed,
        "kept": total_kept,
        "unique": len(nodes),
        "unique_nodes": len(nodes),
        "by_type": dict(by_type),
        "by_source": by_source,
        "sources": source_meta,
        "errors": errors,
    }
    return nodes, summary


def build_config(
    nodes: list[dict[str, Any]],
    *,
    mixed_port: int = DEFAULT_MIXED_PORT,
    controller_port: int = DEFAULT_CONTROLLER_PORT,
    listener_ports: list[tuple[str, int]] | None = None,
) -> str:
    """Generate a local-only mihomo config (mixed-port HTTP, no TUN)."""
    proxies = []
    for node in nodes:
        clean = {k: v for k, v in node.items() if k not in ("src", "watch_ok", "watch_delay", "reached_204")}
        proxies.append(clean)
    cfg: dict[str, Any] = {
        "mixed-port": int(mixed_port),
        "allow-lan": False,
        "bind-address": "127.0.0.1",
        "mode": "global",
        "log-level": "warning",
        "external-controller": f"127.0.0.1:{int(controller_port)}",
        "tun": {"enable": False},
        "proxies": proxies,
        "rules": ["MATCH,DIRECT"],
    }
    if listener_ports:
        listeners = []
        for index, (node_name, port) in enumerate(listener_ports):
            listeners.append(
                {
                    "name": f"mihomo-{index}",
                    "type": "mixed",
                    "listen": "127.0.0.1",
                    "port": int(port),
                    "proxy": str(node_name),
                    "udp": False,
                }
            )
        cfg["listeners"] = listeners
    return yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=100000)


def _node_proven_now(entry: dict[str, Any]) -> bool:
    """True when the node has an audio success not followed by a newer failure."""
    successes = int(entry.get("successes") or 0)
    probe_successes = int(entry.get("probe_successes") or 0)
    if successes <= 0 and probe_successes <= 0:
        return False
    last_success = float(entry.get("last_success_ts") or 0.0)
    if entry.get("last_probe_ok"):
        last_success = max(last_success, float(entry.get("last_probe_ts") or 0.0))
    last_failure = float(entry.get("last_failure_ts") or 0.0)
    if entry.get("last_probe_ok") is False:
        last_failure = max(last_failure, float(entry.get("last_probe_ts") or 0.0))
    return last_failure <= last_success


def rank_working_nodes(
    watch_ok: list[dict[str, Any]],
    health: dict[str, Any],
    *,
    max_nodes: int | None = DEFAULT_MAX_NODES,
) -> list[dict[str, Any]]:
    """Rank watch-ok nodes: proven audio nodes first, then SS, VLESS, others, then delay.

    Nodes with recorded audio download or probe successes stay at the top across
    runs until a newer failure.  Nodes with recorded failures or failed audio
    probes are demoted.  Pass ``max_nodes=None`` to get the full ranked list.
    """
    health = health if isinstance(health, dict) else {}
    working = [node for node in watch_ok if node.get("watch_ok")]

    def sort_key(node: dict[str, Any]) -> tuple:
        typ = str(node.get("type") or "").lower()
        entry = health.get(node_key(node)) or {}
        if not isinstance(entry, dict):
            entry = {}
        successes = int(entry.get("successes") or 0)
        probe_successes = int(entry.get("probe_successes") or 0)
        failures = int(entry.get("failures") or 0)
        probe_failures = int(entry.get("probe_failures") or 0)
        proven = 0 if _node_proven_now(entry) else 1
        last_success = float(entry.get("last_success_ts") or 0.0)
        if entry.get("last_probe_ok"):
            last_success = max(last_success, float(entry.get("last_probe_ts") or 0.0))
        watch_delay = node.get("watch_delay")
        delay = node.get("delay")
        return (
            proven,
            failures + probe_failures,
            -(successes + probe_successes),
            AUDIO_TYPE_PRIORITY.get(typ, 2),
            -last_success,
            float(watch_delay) if watch_delay is not None else 10**9,
            float(delay) if delay is not None else 10**9,
            str(node.get("name") or ""),
        )

    working.sort(key=sort_key)
    if max_nodes is None:
        return working
    return working[: max(0, int(max_nodes))]


def record_audio_probe(
    health: dict[str, Any],
    node: dict[str, Any],
    result: dict[str, Any],
    *,
    now: float | None = None,
) -> dict[str, Any]:
    """Record one audio-capability probe result in the node health map."""
    target = health if isinstance(health, dict) else {}
    key = node_key(node)
    typ = str(node.get("type") or "").lower()
    entry = target.get(key)
    if not isinstance(entry, dict):
        entry = {"type": typ, "successes": 0, "failures": 0}
    entry["type"] = typ or str(entry.get("type") or "")
    stamp = float(now if now is not None else time.time())
    result = result if isinstance(result, dict) else {"ok": bool(result)}
    if result.get("ok"):
        entry["probe_successes"] = int(entry.get("probe_successes") or 0) + 1
        entry["last_probe_ts"] = stamp
        entry["last_probe_ok"] = True
        entry.pop("last_probe_reason", None)
    else:
        entry["probe_failures"] = int(entry.get("probe_failures") or 0) + 1
        entry["last_probe_ts"] = stamp
        entry["last_probe_ok"] = False
        reason = str(result.get("reason") or result.get("error") or "other").strip() or "other"
        entry["last_probe_reason"] = reason[:160]
    target[key] = entry
    return target


def select_audio_nodes(
    ranked_watch_ok: list[dict[str, Any]],
    health: dict[str, Any],
    *,
    max_nodes: int,
    probe_fn: Callable[[dict[str, Any]], dict[str, Any]],
    limit: int = DEFAULT_AUDIO_PROBE_CANDIDATES,
    time_budget_seconds: float | None = None,
    now: float | None = None,
) -> dict[str, Any]:
    """Select audio-capable nodes from the ranked watch-ok list.

    Nodes currently proven by a real audio download or probe success are kept
    without a new probe.  Other nodes get one real audio probe (``probe_fn``) in
    rank order, up to ``limit`` probes; only audio-capable probes are selected.
    Every probe updates the health map.  When no node passes and
    ``ranked_watch_ok`` is not empty, the top ranked watch-ok nodes are used as
    fallback.
    """
    max_count = max(0, int(max_nodes))
    health_state = health if isinstance(health, dict) else {}
    ranked = [node for node in (ranked_watch_ok or []) if node.get("watch_ok")]
    selected: list[dict[str, Any]] = []
    probes: list[dict[str, Any]] = []
    proven = 0
    probed = 0
    ok_count = 0
    probe_budget = max(0, int(limit))
    probe_started = time.monotonic()
    for node in ranked:
        if max_count <= 0 or len(selected) >= max_count:
            break
        entry = health_state.get(node_key(node))
        entry = entry if isinstance(entry, dict) else {}
        if _node_proven_now(entry):
            selected.append(node)
            proven += 1
            continue
        if probed >= probe_budget:
            continue
        if (
            time_budget_seconds is not None
            and probed > 0
            and time.monotonic() - probe_started >= float(time_budget_seconds)
        ):
            break
        probed += 1
        try:
            result = probe_fn(node)
        except Exception as exc:  # noqa: BLE001 - one probe failure must not stop selection
            result = {
                "ok": False,
                "error": f"{type(exc).__name__}: {str(exc)[:160]}",
                "reason": "other",
            }
        if not isinstance(result, dict):
            result = {"ok": bool(result)}
        record_audio_probe(health_state, node, result, now=now)
        ok = bool(result.get("ok"))
        probes.append(
            {
                "key": node_key(node),
                "type": str(node.get("type") or "").lower(),
                "ok": ok,
                "seconds": result.get("seconds"),
                "reason": "" if ok else str(result.get("reason") or "other")[:160],
            }
        )
        if ok:
            ok_count += 1
            selected.append(node)
    fallback = False
    if not selected and ranked and max_count > 0:
        selected = ranked[:max_count]
        fallback = True
    return {
        "selected": selected,
        "probes": probes,
        "health": health_state,
        "fallback": fallback,
        "probed": probed,
        "ok": ok_count,
        "proven": proven,
    }


def parse_health(path: str | Path) -> dict[str, Any]:
    target = Path(path)
    if not target.exists():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def update_health(path: str | Path, health: dict[str, Any]) -> None:
    atomic_write_text(Path(path), json.dumps(health, ensure_ascii=False, separators=(",", ":")) + "\n")


def health_update_from_log(
    health: dict[str, Any],
    summary: dict[str, Any],
    run_log: str,
    *,
    now: float | None = None,
) -> dict[str, Any]:
    """Update per-node successes/failures from ProxyPool log lines for selected proxies."""
    result = copy.deepcopy(health if isinstance(health, dict) else {})
    selected = summary.get("selected_nodes") if isinstance(summary, dict) else None
    by_url: dict[str, dict[str, Any]] = {}
    for item in selected or []:
        if isinstance(item, dict) and item.get("proxy_url") and item.get("key"):
            by_url[str(item["proxy_url"])] = item
    if not by_url or not run_log:
        return result
    stamp = float(now if now is not None else time.time())
    for line in str(run_log).splitlines():
        match = _SUCCESS_RE.search(line)
        event = "success"
        if match is None:
            match = _FAILURE_RE.search(line)
            event = "failure"
        if match is None:
            continue
        proxy_url = match.group(1)
        item = by_url.get(proxy_url)
        if item is None:
            continue
        key = str(item["key"])
        entry = result.setdefault(key, {"type": str(item.get("type") or ""), "successes": 0, "failures": 0})
        if not isinstance(entry, dict):
            entry = {"type": str(item.get("type") or ""), "successes": 0, "failures": 0}
            result[key] = entry
        entry["type"] = str(item.get("type") or entry.get("type") or "")
        entry["successes"] = int(entry.get("successes") or 0)
        entry["failures"] = int(entry.get("failures") or 0)
        if event == "success":
            entry["successes"] += 1
            entry["last_success_ts"] = stamp
        else:
            entry["failures"] += 1
            entry["last_failure_ts"] = stamp
    return result


def summarize_counts(
    results: list[dict[str, Any]],
    selected: list[dict[str, Any]],
) -> dict[str, Any]:
    """Per-type tested/reached_204/watch_ok/selected counts and totals."""
    types = sorted(
        ({str(r.get("type") or "").lower() for r in results}
         | {str(s.get("type") or "").lower() for s in selected})
        - {""}
    )
    per_type: dict[str, dict[str, int]] = {
        typ: {"tested": 0, "reached_204": 0, "watch_ok": 0, "selected": 0} for typ in types
    }
    for result in results:
        typ = str(result.get("type") or "").lower()
        if not typ:
            continue
        item = per_type.setdefault(typ, {"tested": 0, "reached_204": 0, "watch_ok": 0, "selected": 0})
        item["tested"] += 1
        if result.get("reached_204"):
            item["reached_204"] += 1
        if result.get("watch_ok"):
            item["watch_ok"] += 1
    for node in selected:
        typ = str(node.get("type") or "").lower()
        if not typ:
            continue
        item = per_type.setdefault(typ, {"tested": 0, "reached_204": 0, "watch_ok": 0, "selected": 0})
        item["selected"] += 1
    totals = {
        key: sum(item[key] for item in per_type.values())
        for key in ("tested", "reached_204", "watch_ok", "selected")
    }
    return {"per_type": per_type, "totals": totals}


def probe_node_delay(
    controller_base: str,
    node_name: str,
    url: str,
    timeout_ms: int,
    http_timeout: float | None = None,
) -> dict[str, Any]:
    """Ask mihomo controller to test one proxy against a URL (one fast try)."""
    base = controller_base.rstrip("/")
    quoted_name = urllib.parse.quote(node_name, safe="")
    quoted_url = urllib.parse.quote(url, safe="")
    request_url = f"{base}/proxies/{quoted_name}/delay?timeout={int(timeout_ms)}&url={quoted_url}"
    wait = float(http_timeout) if http_timeout is not None else max(2.0, int(timeout_ms) / 1000.0 + 1.5)
    try:
        with urllib.request.urlopen(request_url, timeout=wait) as response:
            data = json.loads(response.read().decode("utf-8", "replace"))
        delay = data.get("delay") if isinstance(data, dict) else None
        if isinstance(delay, (int, float)) and delay > 0:
            return {"ok": True, "delay": int(delay)}
        return {"ok": False, "error": "no delay in controller response"}
    except urllib.error.HTTPError as exc:
        return {"ok": False, "status": exc.code, "error": f"HTTP {exc.code}"}
    except Exception as exc:  # noqa: BLE001 - dead nodes are expected
        return {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:120]}"}


def test_nodes(
    controller_base: str,
    nodes: list[dict[str, Any]],
    *,
    workers: int = 64,
    delay_timeout_ms: int = 3000,
    watch_timeout_ms: int = 6000,
    probe_fn: Callable[[str, str, str, int], dict[str, Any]] | None = None,
    timings: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Two-stage node test: YouTube 204, then watch page only for 204-ok nodes."""
    probe = probe_fn or probe_node_delay
    results: list[dict[str, Any]] = []
    for node in nodes:
        item = dict(node)
        item["delay"] = None
        item["reached_204"] = False
        item["watch_delay"] = None
        item["watch_ok"] = False
        results.append(item)
    if not results:
        if timings is not None:
            timings.setdefault("probe_204_seconds", 0.0)
            timings.setdefault("watch_probe_seconds", 0.0)
        return results

    def run_one(index: int, url: str, timeout_ms: int) -> dict[str, Any]:
        try:
            return probe(controller_base, str(results[index].get("name") or ""), url, timeout_ms)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:120]}"}

    pool_size = max(1, int(workers))
    stage1_started = time.monotonic()
    with ThreadPoolExecutor(max_workers=pool_size) as executor:
        stage1 = list(executor.map(lambda idx: run_one(idx, YOUTUBE_204_URL, delay_timeout_ms), range(len(results))))
    if timings is not None:
        timings["probe_204_seconds"] = round(time.monotonic() - stage1_started, 2)
    passed: list[int] = []
    for index, response in enumerate(stage1):
        if response.get("ok"):
            results[index]["reached_204"] = True
            results[index]["delay"] = response.get("delay")
            passed.append(index)
    if passed:
        stage2_started = time.monotonic()
        with ThreadPoolExecutor(max_workers=min(pool_size, max(1, len(passed)))) as executor:
            stage2 = list(executor.map(lambda idx: run_one(idx, WATCH_PROBE_URL, watch_timeout_ms), passed))
        if timings is not None:
            timings["watch_probe_seconds"] = round(time.monotonic() - stage2_started, 2)
        for index, response in zip(passed, stage2):
            if response.get("ok"):
                results[index]["watch_ok"] = True
                results[index]["watch_delay"] = response.get("delay")
    elif timings is not None:
        timings["watch_probe_seconds"] = 0.0
    return results
