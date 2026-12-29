#!/usr/bin/env python3
"""Fetch YouTube RSS feeds and print the latest uploads (free, no key)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["rss", *sys.argv[1:]]))
