#!/usr/bin/env python3
"""Build the static public site into site/ from generated scorecards.

Reads data/scorecards/index.json, data/backtest/summary.json, specs/*.yaml,
docs/strategies/*.md and docs/scoring.md. Prints the counts it published.
Fails loudly when a scorecard channel has no generated page.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
SITE_SRC = SRC / "site"
for _path in (str(SRC), str(SITE_SRC)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

# Import the builder by path directory to avoid the stdlib `site` module name.
from site_builder import (  # noqa: E402
    BAND_WORDING,
    DISCLAIMER,
    SiteBuildError,
    build_site,
    render_forward_audit_page,
    render_forward_section,
    verify_channel_pages,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the static public site into site/.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--output",
        default=None,
        help="Output directory (default: <root>/site)",
    )
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    output = Path(args.output).resolve() if args.output else root / "site"
    try:
        counts = build_site(root=root, output_dir=output)
    except (SiteBuildError, FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print("published " + " ".join(f"{key}={value}" for key, value in counts.items()))
    print(
        f"Published {counts['channels']} channels, {counts['tested_claims']} tested claims, "
        f"{counts['total_trades']} total trades, {counts['tested_rule_rows']} tested-rule rows, "
        f"{counts['rule_cards']} rule cards, {counts['pages']} pages to site/ "
        f"(Part 1: {counts['part1_pages']} pages; Part 2: {counts['part2_pages']} pages)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
