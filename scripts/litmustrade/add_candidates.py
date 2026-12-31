#!/usr/bin/env python3
"""Add the litmustrade next-to-test channels to data/youtube/candidates.yaml.

Takes all Proof channels (30) and the first ranked 15 Weak edge rows from the
committed snapshot. Adds one candidate row per channel not yet in our lists,
with `source: litmustrade` and a note (verdict, test count, unique or shared).
Never touches channels.yaml. No network calls; reads the snapshot only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from next_to_test import CANDIDATES_PATH, REPO_ROOT, build_rows, select_next  # noqa: E402

SNAPSHOT_DIR = REPO_ROOT / "data" / "litmustrade"


def apply_rows(text: str, rows: list[dict]) -> tuple[str, list[dict]]:
    """Insert new candidate rows before the top-level `skipped:` key."""
    raw = yaml.safe_load(text) or {}
    existing = raw.get("candidates", []) or []
    known = {str(row.get("litmustrade_slug") or "") for row in existing if isinstance(row, dict)}
    known.discard("")
    new_rows = [row for row in rows if row["litmustrade_slug"] not in known]
    if not new_rows:
        return text, []
    block = yaml.safe_dump(new_rows, allow_unicode=True, sort_keys=False, default_flow_style=False)
    marker = "\nskipped:\n"
    pos = text.rfind(marker)
    if pos == -1:
        raise SystemExit("candidates.yaml has no top-level skipped: key")
    updated = text[: pos + 1] + block + text[pos + 1 :]
    return updated, new_rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--snapshot-dir", type=Path, default=SNAPSHOT_DIR)
    ap.add_argument("--candidates", type=Path, default=CANDIDATES_PATH)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    ch_df = pd.read_parquet(args.snapshot_dir / "channels.parquet")
    te_df = pd.read_parquet(args.snapshot_dir / "tests.parquet")
    rows = build_rows(ch_df, te_df)
    result = select_next(ch_df, te_df)

    text = args.candidates.read_text(encoding="utf-8")
    updated, added = apply_rows(text, rows)
    if added and not args.dry_run:
        args.candidates.write_text(updated, encoding="utf-8")

    print(json.dumps({
        "next_to_test_channels": result["channels"],
        "next_to_test_unique_tests": result["unique_tests"],
        "unique_tests_by_verdict": dict(result["unique_by_verdict"]),
        "rows_built": len(rows),
        "rows_added": len(added),
        "dry_run": args.dry_run,
    }, indent=1))


if __name__ == "__main__":
    main()
