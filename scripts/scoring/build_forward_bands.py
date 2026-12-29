#!/usr/bin/env python3
"""Build data/scorecards/forward_bands.json and forward_bands.md.

Reads data/forward/summary.json. Rules are defined in docs/scoring.md. This
script never edits the forward summary or any backtest band.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from scoring.forward_bands import (  # noqa: E402
    build_forward_bands,
    render_markdown,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build per-channel forward bands from forward returns.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute and print the forward band table without writing files",
    )
    args = parser.parse_args(argv)
    try:
        index = build_forward_bands(root=args.root, dry_run=args.dry_run)
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(render_markdown(index))
    else:
        print(
            f"wrote data/scorecards/forward_bands.json and data/scorecards/forward_bands.md "
            f"for {index.get('channel_count', 0)} channels"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
