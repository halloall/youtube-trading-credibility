#!/usr/bin/env python3
"""Run the local mihomo audio route for the YouTube backfill job.

Subcommands:
  start   fetch node lists, start mihomo, test nodes, write proxy_url.txt
  finish  update node health from run.log and attach counts to whisper_status
  stop    cleanly stop the mihomo process for a workdir

All node lists, configs and credentials stay in the temp workdir and are
never written to the repository.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.constants import (  # noqa: E402
    PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
    PROXY_AUDIO_TEST_VIDEO_ID,
)
from youtube.mihomo import (  # noqa: E402
    DEFAULT_AUDIO_PROBE_CANDIDATES,
    DEFAULT_AUDIO_PROBE_SECONDS,
    DEFAULT_CONTROLLER_PORT,
    DEFAULT_LISTENER_PORT_START,
    DEFAULT_MAX_NODES,
    DEFAULT_MIXED_PORT,
    build_config,
    fetch_clash_lists,
    health_update_from_log,
    node_key,
    parse_health,
    rank_working_nodes,
    select_audio_nodes,
    summarize_counts,
    test_nodes,
    update_health,
)
from youtube.proxy_pool import test_proxy_audio  # noqa: E402
from youtube.util import atomic_write_text  # noqa: E402


def _write_json(path: Path, payload: Any) -> None:
    atomic_write_text(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _write_proxy_url(workdir: Path, urls: list[str]) -> None:
    atomic_write_text(workdir / "proxy_url.txt", ",".join(urls) + "\n")


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _start_mihomo(binary: Path, workdir: Path, config_path: Path) -> subprocess.Popen:
    log_path = workdir / "mihomo.log"
    with log_path.open("ab") as log_file:
        proc = subprocess.Popen(
            [str(binary), "-d", str(workdir), "-f", str(config_path)],
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    atomic_write_text(workdir / "mihomo.pid", f"{proc.pid}\n")
    return proc


def _wait_tcp(host: str, port: int, timeout: float = 25.0) -> bool:
    deadline = time.monotonic() + max(0.1, float(timeout))
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, int(port)), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.25)
    return False


def _wait_ready(controller_base: str, host: str, mixed_port: int, timeout: float = 25.0) -> bool:
    deadline = time.monotonic() + max(0.1, float(timeout))
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{controller_base}/version", timeout=1.0) as response:
                if response.status != 200:
                    raise OSError("controller not ready")
            with socket.create_connection((host, int(mixed_port)), timeout=0.5):
                return True
        except (OSError, urllib.error.URLError):
            time.sleep(0.25)
    return False


def _select_global(controller_base: str, node_name: str) -> None:
    request = urllib.request.Request(
        f"{controller_base}/proxies/GLOBAL",
        data=json.dumps({"name": node_name}).encode("utf-8"),
        method="PUT",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=5.0) as response:
        if response.status not in (200, 204):
            raise RuntimeError(f"GLOBAL select returned HTTP {response.status}")


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _stop_process(workdir: Path, timeout: float = 8.0) -> None:
    pid_file = Path(workdir) / "mihomo.pid"
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return
    if _pid_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        deadline = time.monotonic() + max(0.1, float(timeout))
        while time.monotonic() < deadline and _pid_alive(pid):
            time.sleep(0.2)
        if _pid_alive(pid):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
            time.sleep(0.1)
    try:
        pid_file.unlink()
    except OSError:
        pass


def cmd_start(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    started = time.time()
    health_file = Path(args.health_file) if args.health_file else None
    if getattr(args, "ytdlp_bin", ""):
        os.environ["YTDLP_BIN"] = str(args.ytdlp_bin)
    summary: dict[str, Any] = {
        "sources": [],
        "listed": 0,
        "unique_nodes": 0,
        "reached_204": 0,
        "watch_ok": 0,
        "selected": 0,
        "per_type": {},
        "selected_types": {},
        "selected_nodes": [],
        "errors": [],
        "timings": {},
        "audio_probe": {},
        "wall_seconds": 0.0,
    }
    _write_proxy_url(workdir, [])
    keep_running = False
    try:
        fetch_started = time.monotonic()
        nodes, fetch_summary = fetch_clash_lists()
        summary["timings"]["node_list_seconds"] = round(time.monotonic() - fetch_started, 2)
        summary.update(
            {
                "sources": fetch_summary.get("sources") or [],
                "listed": int(fetch_summary.get("listed") or 0),
                "unique_nodes": int(fetch_summary.get("unique") or len(nodes)),
                "errors": list(fetch_summary.get("errors") or []),
            }
        )
        if not nodes:
            summary["errors"].append({"stage": "fetch", "error": "no usable nodes"})
            summary["wall_seconds"] = round(time.time() - started, 2)
            _write_json(workdir / "summary.json", summary)
            print("mihomo: no usable nodes; HTTP fallback", flush=True)
            return 0

        controller_base = f"http://127.0.0.1:{int(args.controller_port)}"
        test_config = workdir / "config.test.yaml"
        atomic_write_text(
            test_config,
            build_config(
                nodes,
                mixed_port=args.listen_port,
                controller_port=args.controller_port,
            ),
        )
        binary = Path(args.bin)
        if not binary.is_file():
            raise RuntimeError(f"mihomo binary not found: {binary}")
        results: list[dict[str, Any]] = []
        selected: list[dict[str, Any]] = []
        try:
            test_started = time.monotonic()
            _start_mihomo(binary, workdir, test_config)
            if not _wait_ready(controller_base, "127.0.0.1", args.listen_port, timeout=args.startup_timeout):
                raise RuntimeError("mihomo test instance did not become ready")
            summary["timings"]["test_start_seconds"] = round(time.monotonic() - test_started, 2)
            results = test_nodes(
                controller_base,
                nodes,
                workers=args.workers,
                timings=summary["timings"],
            )
            health = parse_health(health_file) if health_file else {}
            watch_ok = [row for row in results if row.get("watch_ok")]
            ranked = rank_working_nodes(watch_ok, health, max_nodes=None)
            probe_started = time.monotonic()

            def _probe_audio(node: dict[str, Any]) -> dict[str, Any]:
                _select_global(controller_base, str(node.get("name") or ""))
                result = test_proxy_audio(
                    f"http://127.0.0.1:{int(args.listen_port)}",
                    PROXY_AUDIO_TEST_VIDEO_ID,
                    timeout=PROXY_AUDIO_TEST_TIMEOUT_SECONDS,
                )
                print(
                    f"mihomo: audio-probe type={str(node.get('type') or '').lower()} "
                    f"ok={bool(result.get('ok'))} seconds={result.get('seconds')} "
                    f"reason={result.get('reason') or ''}",
                    flush=True,
                )
                return result

            selection = select_audio_nodes(
                ranked,
                health,
                max_nodes=args.max_nodes,
                probe_fn=_probe_audio,
                limit=min(DEFAULT_AUDIO_PROBE_CANDIDATES, len(ranked)) if ranked else 0,
                time_budget_seconds=DEFAULT_AUDIO_PROBE_SECONDS,
            )
            selected = list(selection["selected"])
            health = selection["health"]
            summary["timings"]["audio_probe_seconds"] = round(time.monotonic() - probe_started, 2)
            summary["audio_probe"] = {
                "candidates": len(ranked),
                "probed": int(selection["probed"]),
                "ok": int(selection["ok"]),
                "proven": int(selection["proven"]),
                "fallback": bool(selection["fallback"]),
            }
            if health_file:
                update_health(health_file, health)
        finally:
            _stop_process(workdir)

        counts = summarize_counts(results, selected)
        summary["reached_204"] = int(counts["totals"]["reached_204"])
        summary["watch_ok"] = int(counts["totals"]["watch_ok"])
        summary["selected"] = len(selected)
        summary["per_type"] = counts["per_type"]
        summary["selected_types"] = dict(
            sorted(Counter(str(node.get("type") or "").lower() for node in selected).items())
        )
        if not selected:
            summary["wall_seconds"] = round(time.time() - started, 2)
            _write_json(workdir / "summary.json", summary)
            print(
                f"mihomo: tested {len(results)} unique={summary['unique_nodes']} "
                f"reached_204={summary['reached_204']} watch_ok={summary['watch_ok']} "
                f"selected=0 audio_probe={json.dumps(summary['audio_probe'], sort_keys=True)}; "
                f"HTTP fallback",
                flush=True,
            )
            return 0

        listener_ports = [
            (node["name"], DEFAULT_LISTENER_PORT_START + index)
            for index, node in enumerate(selected[1:])
        ]
        final_config = workdir / "config.yaml"
        atomic_write_text(
            final_config,
            build_config(
                selected,
                mixed_port=args.listen_port,
                controller_port=args.controller_port,
                listener_ports=listener_ports,
            ),
        )
        final_started = time.monotonic()
        _start_mihomo(binary, workdir, final_config)
        keep_running = True
        if not _wait_ready(controller_base, "127.0.0.1", args.listen_port, timeout=args.startup_timeout):
            raise RuntimeError("mihomo final instance did not become ready")
        _select_global(controller_base, selected[0]["name"])
        proxy_urls = [f"http://127.0.0.1:{int(args.listen_port)}"]
        for _, port in listener_ports:
            if not _wait_tcp("127.0.0.1", port, timeout=5.0):
                raise RuntimeError(f"mihomo listener port {port} did not open")
            proxy_urls.append(f"http://127.0.0.1:{int(port)}")
        summary["timings"]["final_start_seconds"] = round(time.monotonic() - final_started, 2)
        health = parse_health(health_file) if health_file else health
        selected_nodes = []
        for index, node in enumerate(selected):
            entry = health.get(node_key(node)) or {}
            selected_nodes.append(
                {
                    "key": node_key(node),
                    "type": str(node.get("type") or "").lower(),
                    "proxy_url": proxy_urls[index],
                    "recent_success": int(entry.get("successes") or 0) > 0
                    or int(entry.get("probe_successes") or 0) > 0,
                }
            )
        summary["selected_nodes"] = selected_nodes
        summary["wall_seconds"] = round(time.time() - started, 2)
        _write_json(workdir / "summary.json", summary)
        _write_proxy_url(workdir, proxy_urls)
        print(
            f"mihomo: tested {len(results)} unique={summary['unique_nodes']} "
            f"reached_204={summary['reached_204']} watch_ok={summary['watch_ok']} "
            f"selected={len(selected)} per_type={json.dumps(counts['per_type'], sort_keys=True)} "
            f"audio_probe={json.dumps(summary['audio_probe'], sort_keys=True)} "
            f"timings={json.dumps(summary['timings'], sort_keys=True)} "
            f"proxy_urls={','.join(proxy_urls)}",
            flush=True,
        )
        return 0
    except Exception as exc:  # noqa: BLE001 - leave HTTP fallback working
        if keep_running:
            _stop_process(workdir)
        _write_proxy_url(workdir, [])
        summary["selected"] = 0
        summary["selected_nodes"] = []
        summary["errors"] = list(summary.get("errors") or []) + [
            {"stage": "start", "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
        ]
        summary["wall_seconds"] = round(time.time() - started, 2)
        _write_json(workdir / "summary.json", summary)
        print(f"mihomo: setup failed ({type(exc).__name__}: {str(exc)[:160]}); HTTP fallback", flush=True)
        return 0


def cmd_stop(args: argparse.Namespace) -> int:
    _stop_process(Path(args.workdir))
    return 0


def cmd_finish(args: argparse.Namespace) -> int:
    workdir = Path(args.workdir)
    summary = _read_json(workdir / "summary.json")
    if not isinstance(summary, dict):
        print("mihomo: no summary.json; nothing to record", flush=True)
        return 0
    health_file = Path(args.health_file)
    health = parse_health(health_file)
    selected = summary.get("selected_nodes") or []
    run_log_path = Path(args.run_log)
    try:
        run_log = run_log_path.read_text(encoding="utf-8", errors="replace") if run_log_path.exists() else ""
    except OSError:
        run_log = ""
    try:
        if selected:
            health = health_update_from_log(health, summary, run_log)
        update_health(health_file, health)
    except OSError as exc:
        print(f"mihomo: could not update health file: {exc}", flush=True)
    status_file = Path(args.status_file)
    current_run_id = os.environ.get("GITHUB_RUN_ID", "").strip()
    if status_file.exists():
        status = _read_json(status_file)
        if isinstance(status, dict) and (
            not current_run_id or str(status.get("run_id") or "") == current_run_id
        ):
            status["mihomo_route"] = {
                "wall_seconds": summary.get("wall_seconds"),
                "listed": summary.get("listed"),
                "unique_nodes": summary.get("unique_nodes"),
                "reached_204": summary.get("reached_204"),
                "watch_ok": summary.get("watch_ok"),
                "selected": summary.get("selected"),
                "per_type": summary.get("per_type") or {},
                "selected_types": summary.get("selected_types") or {},
                "timings": summary.get("timings") or {},
                "audio_probe": summary.get("audio_probe") or {},
            }
            atomic_write_text(
                status_file,
                json.dumps(status, ensure_ascii=False, separators=(",", ":")) + "\n",
            )
            print(
                f"mihomo: recorded route counts selected={summary.get('selected')} "
                f"types={json.dumps(summary.get('selected_types') or {}, sort_keys=True)}",
                flush=True,
            )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the local mihomo audio route")
    sub = parser.add_subparsers(dest="command", required=True)

    start = sub.add_parser("start", help="Fetch lists, start mihomo, test nodes")
    start.add_argument("--bin", required=True, help="Path to the mihomo binary")
    start.add_argument("--workdir", required=True, help="Temp work directory (outside the repo)")
    start.add_argument("--health-file", default="", help="Persistent node health JSON path (outside the repo)")
    start.add_argument("--max-nodes", type=int, default=DEFAULT_MAX_NODES, help="Max local mihomo proxy URLs to expose")
    start.add_argument("--listen-port", type=int, default=DEFAULT_MIXED_PORT, help="Local mixed-port HTTP proxy port")
    start.add_argument("--controller-port", type=int, default=DEFAULT_CONTROLLER_PORT, help="Local mihomo controller port")
    start.add_argument("--workers", type=int, default=64, help="Parallel node test workers")
    start.add_argument("--startup-timeout", type=float, default=25.0, help="Seconds to wait for mihomo startup")
    start.add_argument("--ytdlp-bin", default="", help="yt-dlp executable for the audio capability probe")
    start.set_defaults(func=cmd_start)

    stop = sub.add_parser("stop", help="Stop the mihomo process for a workdir")
    stop.add_argument("--workdir", required=True, help="Temp work directory")
    stop.set_defaults(func=cmd_stop)

    finish = sub.add_parser("finish", help="Update health and status from the run")
    finish.add_argument("--workdir", required=True, help="Temp work directory")
    finish.add_argument("--health-file", required=True, help="Persistent node health JSON path")
    finish.add_argument("--run-log", required=True, help="Backfill run log path")
    finish.add_argument("--status-file", required=True, help="data/youtube/whisper_status.json path")
    finish.set_defaults(func=cmd_finish)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
