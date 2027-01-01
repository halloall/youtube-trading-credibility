#!/usr/bin/env python3
"""Write one rule card per stored claim under docs/strategies/.

Local pass over data/claims only: no model, no API, no login, no network.
Every value comes from the claim record. Missing values are written as missing
and are never guessed. Existing cards are updated at the same path and their
hand-written note sections are kept. ``--check`` writes nothing and exits 1
when a card is missing, disagrees with its claim, or is not in the card index.

Usage:
    PYTHONPATH=src .venv/bin/python scripts/claims/write_claim_cards.py
    PYTHONPATH=src .venv/bin/python scripts/claims/write_claim_cards.py --check
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from claims.card_writer import write_claim_cards  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Write or check one docs/strategies rule card per claim in data/claims."
    )
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail when a card is missing, disagrees with its claim, or is not linked from the index.",
    )
    return parser


def _print_stats(stats: dict, *, check: bool) -> None:
    if check:
        print(
            f"claim cards check: {stats['claims_read']} claims read, "
            f"{stats['cards_exist']} cards exist, {len(stats['problems'])} problem(s)"
        )
    else:
        index = stats.get("index") or {}
        print(
            f"claim cards: {stats['claims_read']} claims read; "
            f"{stats['cards_written']} written, {stats['cards_updated']} updated, "
            f"{stats['cards_unchanged']} unchanged; {stats['cards_exist_after']} card files"
        )
        print(
            f"card fields: {stats['cards_complete']} complete (asset, timeframe, direction, "
            f"entry, exit, stop all stated), {stats['cards_missing_field']} missing a core field"
        )
        print(
            "missing core by field: "
            + ", ".join(f"{key}={value}" for key, value in stats["missing_core_by_field"].items())
        )
        print(
            "cards with stored data: "
            f"spec={stats['with_spec']}, result={stats['with_result']}; "
            f"index cards={index.get('cards', 0)} "
            f"(done={index.get('done', 0)}, blocked={index.get('blocked', 0)}, "
            f"no_signal={index.get('no_signal', 0)}, card_only={index.get('card_only', 0)})"
        )
    if stats["problems"]:
        for problem in stats["problems"][:20]:
            print(f"  - {problem}", file=sys.stderr)
        if len(stats["problems"]) > 20:
            print(f"  ... and {len(stats['problems']) - 20} more", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    stats = write_claim_cards(args.root, check=args.check)
    _print_stats(stats, check=args.check)
    if args.check:
        return 1 if stats["problems"] else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
