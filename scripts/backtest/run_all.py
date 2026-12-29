#!/usr/bin/env python3
"""Run every ready YAML strategy spec and refresh the combined summary.

Usage:
    python scripts/backtest/run_all.py

Blocked specs (status: blocked) and no-signal specs (status: no_signal) are
validated and listed in the summary but are never simulated. Writes docs/strategies/<claim_id>.md, data/backtest/<claim_id>.json,
data/backtest/summary.json and data/backtest/summary.md. Exit codes: 0 ok,
2 invalid spec/data, 3 no ready specs.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from backtest.runner import build_result, render_summary_markdown, update_summary, write_result  # noqa: E402
from backtest.spec import SpecError, load_spec  # noqa: E402


def run_all(
    root: str | Path = ".",
    random_runs: int = 200,
    seed: int = 20261229,
) -> dict:
    root = Path(root).resolve()
    specs_dir = root / "specs"
    spec_paths = sorted(specs_dir.glob("*.yaml")) if specs_dir.exists() else []
    ready: list[tuple[Path, dict]] = []
    blocked: list[str] = []
    no_signal: list[str] = []
    for spec_path in spec_paths:
        spec = load_spec(spec_path)
        if spec["status"] == "blocked":
            blocked.append(spec["claim_id"])
        elif spec["status"] == "no_signal":
            no_signal.append(spec["claim_id"])
        else:
            ready.append((spec_path, spec))
    print(f"specs={len(spec_paths)} ready={len(ready)} blocked={len(blocked)} no_signal={len(no_signal)}", flush=True)
    if not ready:
        update_summary(root)
        return update_summary(root)
    for spec_path, spec in ready:
        cid = spec["claim_id"]
        print(f"running {cid} ({spec.get('asset')} {spec.get('timeframe')})...", flush=True)
        result = build_result(spec_path, root=root, random_runs=random_runs, seed=seed)
        write_result(result, root=root)
        m = result["metrics"]
        rc = result["random_control"].get("total_return", {})
        wf = result["walk_forward"]
        print(
            f"done {cid}: trades={m.get('trades')} win_rate={m.get('win_rate')} "
            f"profit_factor={m.get('profit_factor')} total_return={m.get('total_return')} "
            f"max_drawdown={m.get('max_drawdown')} random_percentile={rc.get('percentile')} "
            f"is={wf['in_sample']['metrics'].get('total_return')} "
            f"oos={wf['out_of_sample']['metrics'].get('total_return')}",
            flush=True,
        )
    summary = update_summary(root)
    print("", flush=True)
    print(render_summary_markdown(summary), flush=True)
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run every ready YAML backtest spec.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument("--random-runs", type=int, default=200, help="Random-entry control runs (default 200)")
    parser.add_argument("--seed", type=int, default=20261229, help="Random-entry control seed")
    args = parser.parse_args(argv)
    try:
        summary = run_all(root=args.root, random_runs=args.random_runs, seed=args.seed)
    except (SpecError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if summary.get("done_count", 0) == 0:
        print("error: no ready specs were run", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
