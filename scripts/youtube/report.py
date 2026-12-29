#!/usr/bin/env python3
"""Print the whisper queue table (route: whisper) and optionally export it as JSON."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from youtube.report import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
