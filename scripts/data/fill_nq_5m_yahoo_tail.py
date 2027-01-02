#!/usr/bin/env python3
"""Add free Yahoo NQ=F 5m bars missing from the stored NQ 5m file.

Only real Yahoo 5m bars absent from the stored file are appended; existing
stored bars stay unchanged and win on timestamp overlap.  No paid data, login
or key.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from marketdb.nq_5m import fill_nq_5m_yahoo_tail  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    fill_nq_5m_yahoo_tail(args.repo_root.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
