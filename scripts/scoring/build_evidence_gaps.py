#!/usr/bin/env python3
"""Build docs/evidence-gaps.md from stored data only.

Reads data/claims/index.jsonl, specs/ + data/backtest/summary.json,
docs/strategies/*.md, data/scorecards/, data/youtube/ and
config/claims_sources.yaml. Never edits the pipeline, runs a backtest or
fetches data.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from scoring.evidence_gaps import (  # noqa: E402
    EVIDENCE_GAPS_TITLE,
    build_evidence_gaps,
    build_evidence_gaps_markdown,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the read-only evidence-gap report.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--output",
        default=None,
        help="Output markdown (default: <root>/docs/evidence-gaps.md)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print summary counts without writing the markdown.",
    )
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    output = (
        Path(args.output).resolve()
        if args.output
        else root / "docs" / "evidence-gaps.md"
    )
    report = build_evidence_gaps(root)
    markdown = build_evidence_gaps_markdown(report)
    if not args.dry_run:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown, encoding="utf-8")
    summary = report.get("summary") or {}
    one_short = summary.get("one_rule_short_channels") or []
    action = "would write" if args.dry_run else f"wrote {output}"
    print(
        f"evidence gaps: {summary.get('tracked_channels', 0)} tracked channels "
        f"({summary.get('main_channels', 0)} main, {summary.get('too_little_channels', 0)} too little); "
        f"{summary.get('testable_claims', 0)} testable claims; "
        f"{summary.get('rule_cards', 0)} rule cards; "
        f"{summary.get('counted_rules', 0)} counted; "
        f"{summary.get('blocked_specs', 0)} blocked specs; "
        f"{len(one_short)} channel(s) 1 step from 3; "
        f"{len(report.get('work_list') or [])} work steps; {action}"
    )
    print(f"title: {EVIDENCE_GAPS_TITLE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
