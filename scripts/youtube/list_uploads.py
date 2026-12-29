#!/usr/bin/env python3
"""Channel upload listing: yt-dlp flat playlist of /videos, optionally filtered to the last N months."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["list-uploads", *sys.argv[1:]]))
