#!/usr/bin/env python3
"""Export stored claim JSON files to Parquet (zstd)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from claims.exporter import export_claims_parquet  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export claims to Parquet")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out", default="")
    parser.add_argument("--compression-level", type=int, default=17)
    args = parser.parse_args(argv)
    result = export_claims_parquet(
        args.data_dir,
        args.out or None,
        compression_level=args.compression_level,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
