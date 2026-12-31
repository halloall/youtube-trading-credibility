#!/usr/bin/env python3
"""Build config/strategy_families.yaml and docs/strategy-families.md from specs and rule cards."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from families.build import CONFIG_RELATIVE_PATH, DOC_RELATIVE_PATH, build_outputs  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root (default: repo root)")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Check that the config and doc are current; write nothing and exit 1 when stale.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    config, config_text, doc_text = build_outputs(root)
    config_path = root / CONFIG_RELATIVE_PATH
    doc_path = root / DOC_RELATIVE_PATH
    if args.check:
        stale = []
        for path, text in ((config_path, config_text), (doc_path, doc_text)):
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(path))
        if stale:
            print("stale: " + ", ".join(stale), file=sys.stderr)
            return 1
        counts = config["counts"]
        print(
            f"strategy families up to date: {counts['specs']} specs, {counts['families']} families, "
            f"{counts['free_variables']} free variables"
        )
        return 0
    config_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(config_text, encoding="utf-8")
    doc_path.write_text(doc_text, encoding="utf-8")
    counts = config["counts"]
    print(
        f"strategy families: {counts['specs']} specs -> {counts['families']} families "
        f"({counts['rule_families']} rule + {counts['blocked_families']} blocked), "
        f"{counts['free_variables']} free variables; wrote {CONFIG_RELATIVE_PATH} and {DOC_RELATIVE_PATH}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
