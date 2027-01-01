#!/usr/bin/env python3
"""Fill the 2026-10-21..2026-10-31 NQ 5m gap from a free public 1m CSV.

Only rows on the gap dates are used; they are resampled to New York-aligned
5m bars and merged into the stored NQ 5m file.  No paid data, login or key.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.nq_5m import fill_nq_5m_gap  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    fill_nq_5m_gap(args.repo_root.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
