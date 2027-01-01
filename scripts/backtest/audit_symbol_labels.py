#!/usr/bin/env python3
"""Audit specs for futures-root labels that resolve to stock (equity) series.

A ready spec labelled with a plain futures root such as ``CL``, ``ES`` or
``YM`` would silently test a stock with the same ticker (Colgate-Palmolive,
Eversource Energy, Full Truck Alliance).  This read-only audit lists any such
spec.  A blocked spec is accepted only when its dated one-line reason says
the stored series is the wrong asset.

Usage:
    PYTHONPATH=src .venv/bin/python scripts/backtest/audit_symbol_labels.py
    PYTHONPATH=src .venv/bin/python scripts/backtest/audit_symbol_labels.py --json

Exit codes: 0 clean, 1 issues found, 2 bad root.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from backtest.instruments import symbol_label_issue  # noqa: E402

DATED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}:")
WRONG_ASSET_RE = re.compile(r"\bwrong asset\b", re.I)


def _wrong_asset_block_is_dated_one_line(reason: str) -> bool:
    text = str(reason or "").strip()
    return bool(
        text
        and "\n" not in text
        and DATED_RE.match(text)
        and WRONG_ASSET_RE.search(text)
    )


def audit_specs(root: str | Path = ".") -> dict[str, Any]:
    """Return audit counts, unresolved issues and accepted wrong-asset blocks."""
    root_path = Path(root).resolve()
    specs_dir = root_path / "specs"
    if not specs_dir.is_dir():
        raise FileNotFoundError(f"specs directory not found: {specs_dir}")
    issues: list[dict[str, Any]] = []
    accepted_blocked: list[dict[str, Any]] = []
    count = 0
    for path in sorted(specs_dir.glob("*.yaml")):
        try:
            spec = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            continue
        if not isinstance(spec, dict):
            continue
        count += 1
        asset = spec.get("asset")
        issue = symbol_label_issue(asset)
        if issue is None:
            continue
        status = str(spec.get("status") or "ready")
        reason = str(spec.get("blocked_reason") or "")
        row = {
            "claim_id": str(spec.get("claim_id") or path.stem),
            "asset": asset,
            "status": status,
            "path": path.relative_to(root_path).as_posix(),
            "reason": issue,
        }
        if status == "blocked" and _wrong_asset_block_is_dated_one_line(reason):
            accepted_blocked.append({**row, "blocked_reason": reason})
        else:
            issues.append(row)
    return {"specs": count, "issues": issues, "accepted_blocked": accepted_blocked}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit spec asset labels for futures-root / stock-ticker collisions.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument("--json", action="store_true", help="Print the full JSON report.")
    args = parser.parse_args(argv)
    try:
        report = audit_specs(args.root)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"symbol audit: {report['specs']} specs, {len(report['issues'])} issue(s), "
            f"{len(report['accepted_blocked'])} accepted wrong-asset block(s)"
        )
        for issue in report["issues"]:
            print(f"  - {issue['path']} [{issue['status']}]: {issue['reason']}")
    return 1 if report["issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
