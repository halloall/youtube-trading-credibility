#!/usr/bin/env python3
"""Backfill uploads + transcripts for tracked channels (default: last 12 months, cap 150 transcripts)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["backfill", *sys.argv[1:]]))
