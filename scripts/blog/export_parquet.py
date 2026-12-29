#!/usr/bin/env python3
"""Export blog item JSON files to Parquet (zstd level 17)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from blog.exporter import export_blog_parquet  # noqa: E402

if __name__ == "__main__":
    data_dir = sys.argv[1] if len(sys.argv) > 1 else "data"
    print(json.dumps(export_blog_parquet(data_dir), ensure_ascii=False, indent=2))
