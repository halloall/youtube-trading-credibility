#!/usr/bin/env python3
"""Build the lengthened NQ 5m history from stored NQ 1m plus free HF syncster 1m.

No paid data, login or key.  Raw syncster 1m stays in memory; only derived 5m
bars are written, with Parquet zstd level 17 and stale manifest entries updated.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.nq_5m import build_nq_5m_history  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    build_nq_5m_history(args.repo_root.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
