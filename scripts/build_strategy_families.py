#!/usr/bin/env python3
"""Build, expand and check strategy families from config/strategy_families.yaml."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from families.build import (  # noqa: E402
    CONFIG_RELATIVE_PATH,
    DOC_RELATIVE_PATH,
    build_outputs,
    check_roundtrip,
    dump_spec_yaml,
    expand_family,
    load_config,
)


def _short_value(value: object, limit: int = 120) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    if len(text) > limit:
        return text[: limit - 3] + "..."
    return text


def _format_diff(diff: dict[str, object]) -> str:
    return (
        f"{diff['field']} (rebuilt={_short_value(diff['rebuilt'])}, "
        f"spec={_short_value(diff['spec'])})"
    )


def _run_roundtrip(root: Path) -> int:
    config = load_config(root)
    report = check_roundtrip(root, config=config)
    total = report["total"]
    identical = report["identical"]
    print(
        f"roundtrip: {identical}/{total} specs rebuild identical across "
        f"{len(report['families'])} families; {total - identical} differ"
    )
    for family in config.get("families", []):
        family_id = family["id"]
        family_report = report["families"][family_id]
        print(f"family {family_id}: {family_report['identical']}/{family_report['total']} identical")
        for spec_id in family["members"]:
            item = report["specs"].get(spec_id)
            if item is None:
                continue
            if item["identical"]:
                print(f"  OK   {spec_id}")
            else:
                details = "; ".join(_format_diff(diff) for diff in item["diffs"])
                print(f"  DIFF {spec_id}: {details}")
    for spec_id in report.get("unmapped", []):
        item = report["specs"][spec_id]
        details = "; ".join(_format_diff(diff) for diff in item["diffs"])
        print(f"  DIFF {spec_id} (not in config): {details}")
    return 0 if identical == total else 1


def _run_expand(root: Path, family_id: str, member: str | None) -> int:
    config = load_config(root)
    selected = [member] if member is not None else None
    expanded = expand_family(config, family_id, member_ids=selected)
    documents: list[str] = []
    for spec_id, spec in expanded.items():
        header = f"# family: {family_id}\n# member: {spec_id}\n"
        documents.append(header + dump_spec_yaml(spec))
    if len(documents) == 1:
        print(documents[0], end="")
    else:
        print("---\n".join(documents), end="")
    return 0


def _run_set(root: Path, family_id: str, assignment: str, member: str | None) -> int:
    if "=" not in assignment:
        print(f"error: --set expects VAR=VALUE, got {assignment!r}", file=sys.stderr)
        return 2
    variable, raw_value = assignment.split("=", 1)
    if not variable:
        print("error: --set variable name is empty", file=sys.stderr)
        return 2
    config = load_config(root)
    families = {family["id"]: family for family in config.get("families", [])}
    if family_id not in families:
        print(f"error: unknown family id {family_id!r}", file=sys.stderr)
        return 2
    family = families[family_id]
    member_id = member if member is not None else family["members"][0]
    try:
        value = yaml.safe_load(raw_value)
    except yaml.YAMLError as exc:
        print(f"error: cannot parse value {raw_value!r} as YAML: {exc}", file=sys.stderr)
        return 2
    expanded = expand_family(
        config,
        family_id,
        overrides={variable: value},
        member_ids=[member_id],
    )
    spec = expanded[member_id]
    print(
        f"# set preview: family={family_id} member={member_id} "
        f"{variable}={_short_value(value, limit=200)}"
    )
    print("# no spec file written; no backtest run")
    print(dump_spec_yaml(spec), end="")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root (default: repo root)")
    parser.add_argument(
        "--member",
        metavar="SPEC_ID",
        help="Member spec id for --expand or --set (default: all members for --expand, first member for --set).",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="Check that the config and doc are current; write nothing and exit 1 when stale.",
    )
    mode.add_argument(
        "--expand",
        metavar="FAMILY_ID",
        help="Rebuild and print member specs for one family from config/strategy_families.yaml.",
    )
    mode.add_argument(
        "--check-roundtrip",
        action="store_true",
        help="Rebuild every family and compare each spec with the real file in specs/.",
    )
    mode.add_argument(
        "--set",
        dest="set_value",
        nargs=2,
        metavar=("FAMILY_ID", "VAR=VALUE"),
        help="Print one member spec with VAR set to VALUE; write no files and run no backtest.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.check_roundtrip:
            return _run_roundtrip(root)
        if args.expand:
            return _run_expand(root, args.expand, args.member)
        if args.set_value:
            family_id, assignment = args.set_value
            return _run_set(root, family_id, assignment, args.member)
        config, config_text, doc_text = build_outputs(root)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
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
