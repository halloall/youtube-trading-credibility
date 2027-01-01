"""Tests for the strategy family grouping (config, builder and doc)."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pytest
import yaml

from families.build import (
    CONFIG_RELATIVE_PATH,
    DOC_RELATIVE_PATH,
    build_outputs,
    check_roundtrip,
    diff_specs,
    dump_config,
    expand_family,
    render_markdown,
)

ROOT = Path(__file__).resolve().parents[1]
CARD_FIELD_RE = re.compile(r"^- \*\*(.+?):\*\* (.*)$")
CARD_ID_RE = re.compile(r"^[0-9a-f]{16}$")


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _load_specs():
    specs = {}
    for path in sorted((ROOT / "specs").glob("*.yaml")):
        specs[path.stem] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return specs


def _load_card_texts():
    cards = {}
    for path in sorted((ROOT / "docs" / "strategies").glob("*.md")):
        if CARD_ID_RE.match(path.stem):
            cards[path.stem] = path.read_text(encoding="utf-8")
    return cards


def _card_field(text, name):
    for line in text.splitlines():
        match = CARD_FIELD_RE.match(line)
        if match and match.group(1).strip() == name:
            value = match.group(2).strip()
            return value or None
    return None


def _expected_shape(spec):
    """Independent rule-shape derivation from one spec YAML file."""
    if spec.get("status") == "blocked":
        return {"kind": "blocked", "blocker": str(spec.get("blocker") or "rule").strip() or "rule"}

    def top_blocks(value):
        if isinstance(value, dict):
            return [str(value["block"])] if value.get("block") else []
        if isinstance(value, list):
            return [str(item["block"]) for item in value if isinstance(item, dict) and item.get("block")]
        return []

    def recursive_blocks(value):
        found = []
        if isinstance(value, dict):
            if value.get("block"):
                found.append(str(value["block"]))
            for key, item in value.items():
                if key != "block":
                    found.extend(recursive_blocks(item))
        elif isinstance(value, list):
            for item in value:
                found.extend(recursive_blocks(item))
        return found

    entry_top = top_blocks(spec.get("entry"))
    entry_all = recursive_blocks(spec.get("entry"))
    return {
        "kind": "rule",
        "entry_signal": entry_top[0] if entry_top else (entry_all[0] if entry_all else "none"),
        "filters": entry_top[1:] if entry_top else [],
        "entry_blocks": entry_all,
        "exit_signal": recursive_blocks(spec.get("exit")) or ["none"],
        "stop": (recursive_blocks(spec.get("stop")) or ["none"])[0],
        "target": (recursive_blocks(spec.get("target")) or ["none"])[0],
        "timeframe": str(spec.get("timeframe") or "not stated"),
        "direction": str(spec.get("side") or "not stated"),
    }


def _flatten(value, prefix, out):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("basis", "block"):
                continue
            _flatten(item, f"{prefix}.{key}" if prefix else str(key), out)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _flatten(item, f"{prefix}[{index}]", out)
    else:
        out[prefix] = value


def _expected_variables(spec, card_text):
    """Independent variable extraction from one spec and its rule card."""
    if spec.get("status") == "blocked":
        card_text = card_text or ""
        return {
            "asset": spec.get("asset") or _card_field(card_text, "Asset") or "not stated",
            "timeframe": spec.get("timeframe") or _card_field(card_text, "Timeframe") or "not stated",
            "direction": spec.get("side") or _card_field(card_text, "Side") or "not stated",
        }
    out = {}
    for field in ("entry", "exit", "stop", "target"):
        value = spec.get(field)
        if value is None:
            continue
        if isinstance(value, dict):
            blocks = [value]
        elif isinstance(value, list):
            blocks = [item for item in value if isinstance(item, dict)]
        else:
            continue
        names = [str(block.get("block", "")) for block in blocks]
        for index, block in enumerate(blocks):
            name = names[index] or field
            if names.count(name) > 1:
                prefix = f"{field}[{index}].{name}"
            else:
                prefix = f"{field}.{name}"
            _flatten({k: v for k, v in block.items() if k not in ("block", "basis")}, prefix, out)
    card_text = card_text or ""
    out["asset"] = spec.get("asset") or _card_field(card_text, "Asset") or "not stated"
    out["entry_timing"] = spec.get("entry_timing") or _card_field(card_text, "Entry timing") or "not stated"
    return out


@pytest.fixture(scope="module")
def repo_data():
    specs = _load_specs()
    cards = _load_card_texts()
    config_path = ROOT / CONFIG_RELATIVE_PATH
    doc_path = ROOT / DOC_RELATIVE_PATH
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return {
        "specs": specs,
        "cards": cards,
        "config": config,
        "config_text": config_path.read_text(encoding="utf-8"),
        "doc_text": doc_path.read_text(encoding="utf-8"),
    }


def test_one_family_per_distinct_rule_shape(repo_data):
    specs = repo_data["specs"]
    config = repo_data["config"]
    families = config["families"]

    groups = defaultdict(set)
    for spec_id, spec in specs.items():
        groups[_canonical(_expected_shape(spec))].add(spec_id)

    assert len(families) == len(groups)
    assert len({fam["id"] for fam in families}) == len(families)
    seen_shapes = set()
    for family in families:
        shape_key = _canonical(family["shape"])
        assert shape_key not in seen_shapes, f"duplicate shape for family {family['id']}"
        seen_shapes.add(shape_key)
        assert shape_key in groups, f"family {family['id']} has a shape no spec produces"
        assert set(family["members"]) == groups[shape_key]
        for spec_id in family["members"]:
            assert _canonical(_expected_shape(specs[spec_id])) == shape_key
        assert family["name"].strip()
        assert family["rule"].strip()
        assert family["kind"] in ("rule", "blocked")
    assert seen_shapes == set(groups)
    # Blocked specs have no executable shape: one distinct blocked family per blocker value.
    blocked_families = [fam for fam in families if fam["kind"] == "blocked"]
    blockers = {spec.get("blocker") or "rule" for spec in specs.values() if spec.get("status") == "blocked"}
    assert len(blocked_families) == len(blockers)


def test_every_spec_in_exactly_one_family(repo_data):
    specs = repo_data["specs"]
    families = repo_data["config"]["families"]
    all_members = [spec_id for fam in families for spec_id in fam["members"]]
    assert len(all_members) == len(set(all_members)), "a spec appears in more than one family"
    assert set(all_members) == set(specs)
    assert len(all_members) == len(specs)
    for family in families:
        assert family["members"], f"empty family {family['id']}"
        assert len(family["members"]) == len(set(family["members"]))
        assert len(family["variables"]) > 0 or family["kind"] == "blocked"


def test_counts_add_up(repo_data):
    specs = repo_data["specs"]
    config = repo_data["config"]
    counts = config["counts"]
    families = config["families"]

    expected_status = {"done": 0, "no_signal": 0, "blocked": 0}
    expected_map = {"ready": "done", "done": "done", "no_signal": "no_signal", "blocked": "blocked"}
    for spec in specs.values():
        expected_status[expected_map[spec["status"]]] += 1

    assert counts["specs"] == len(specs)
    assert counts["done"] == expected_status["done"]
    assert counts["no_signal"] == expected_status["no_signal"]
    assert counts["blocked"] == expected_status["blocked"]
    assert sum(expected_status.values()) == counts["specs"]
    assert counts["families"] == len(families)
    assert counts["rule_families"] + counts["blocked_families"] == counts["families"]
    assert counts["rule_families"] == sum(1 for fam in families if fam["kind"] == "rule")
    assert counts["blocked_families"] == sum(1 for fam in families if fam["kind"] == "blocked")
    assert counts["rule_cards_read"] == len(repo_data["cards"])
    assert counts["rule_cards_matched"] == sum(1 for card_id in repo_data["cards"] if card_id in specs)

    total_members = sum(len(fam["members"]) for fam in families)
    total_done = sum(fam["status_counts"]["done"] for fam in families)
    total_no_signal = sum(fam["status_counts"]["no_signal"] for fam in families)
    total_blocked = sum(fam["status_counts"]["blocked"] for fam in families)
    assert total_members == counts["specs"] == 429
    assert (total_done, total_no_signal, total_blocked) == (counts["done"], counts["no_signal"], counts["blocked"])
    assert total_done + total_no_signal + total_blocked == total_members

    variable_entries = 0
    free_variables = 0
    numeric_free_variables = 0
    numeric_variables = 0
    for family in families:
        assert set(family["status_counts"]) == {"done", "no_signal", "blocked"}
        assert sum(family["status_counts"].values()) == len(family["members"])
        for variable in family["variables"]:
            variable_entries += 1
            values = variable["values"]
            non_null = [value for value in values if value is not None]
            numeric = bool(non_null) and all(
                isinstance(value, (int, float)) and not isinstance(value, bool) for value in non_null
            )
            assert ("range" in variable) == numeric
            if numeric:
                numeric_variables += 1
            if len(values) > 1:
                free_variables += 1
                if numeric:
                    numeric_free_variables += 1
    assert variable_entries == counts["variable_entries"]
    assert numeric_variables == counts["numeric_variables"]
    assert free_variables == counts["free_variables"]
    assert numeric_free_variables == counts["numeric_free_variables"]


def test_variable_defaults_match_member_specs(repo_data):
    specs = repo_data["specs"]
    cards = repo_data["cards"]
    families = repo_data["config"]["families"]

    for family in families:
        member_ids = family["members"]
        member_expected = {}
        for spec_id in member_ids:
            spec = specs[spec_id]
            card_text = cards.get(spec_id)
            member_expected[spec_id] = _expected_variables(spec, card_text)
        family_names = set()
        for variable in family["variables"]:
            name = variable["name"]
            family_names.add(name)
            assert set(variable) >= {"name", "default", "values", "members"}
            assert isinstance(variable["values"], list) and len(variable["values"]) >= 1
            assert set(variable["members"]) == set(member_ids)
            expected_map = {spec_id: member_expected[spec_id].get(name) for spec_id in member_ids}
            assert {spec_id: _canonical(value) for spec_id, value in variable["members"].items()} == {
                spec_id: _canonical(value) for spec_id, value in expected_map.items()
            }, f"{family['id']} {name} members do not match the spec fields"

            values_by_key = {_canonical(value): value for value in expected_map.values()}
            assert {_canonical(value) for value in variable["values"]} == set(values_by_key)
            assert _canonical(variable["default"]) in values_by_key

            # Default is the most common non-null value (our tie-break is deterministic;
            # the test only requires that no other value is used more often).
            non_null = [value for value in expected_map.values() if value is not None]
            if non_null:
                assert variable["default"] is not None
                default_count = sum(1 for value in non_null if _canonical(value) == _canonical(variable["default"]))
                for value in non_null:
                    count = sum(1 for other in non_null if _canonical(other) == _canonical(value))
                    assert default_count >= count, f"{family['id']} {name} default is not the most common value"
                assert any(_canonical(value) == _canonical(variable["default"]) for value in non_null)
            else:
                assert variable["default"] is None

            if "range" in variable:
                numbers = [float(value) for value in non_null]
                assert variable["range"] == [min(numbers), max(numbers)]
                for value in non_null:
                    assert isinstance(value, (int, float)) and not isinstance(value, bool)
        # Every variable present on a member must be listed on the family.
        for spec_id in member_ids:
            assert set(member_expected[spec_id]) <= family_names


def test_rule_card_side_fallback_for_blocked_specs(repo_data):
    """docs/strategies rule cards fill blocked-spec side when the spec has none."""
    specs = repo_data["specs"]
    cards = repo_data["cards"]
    config = repo_data["config"]
    direction_by_member = {}
    for family in config["families"]:
        for variable in family["variables"]:
            if variable["name"] == "direction":
                direction_by_member.update(variable["members"])
    checked = 0
    for spec_id, spec in specs.items():
        if spec.get("status") != "blocked" or spec.get("side"):
            continue
        card_side = _card_field(cards.get(spec_id, ""), "Side")
        if card_side:
            assert direction_by_member[spec_id] == card_side
            checked += 1
    assert checked > 0
    assert config["counts"]["rule_cards_read"] == len(cards)


def test_config_and_doc_are_current(repo_data):
    config, config_text, doc_text = build_outputs(ROOT)
    assert repo_data["config"] == config
    assert repo_data["config_text"] == config_text == dump_config(config)
    assert repo_data["doc_text"] == doc_text == render_markdown(config)
    assert doc_text.rstrip().splitlines()[-1] == (
        f"**{config['counts']['specs']} specs are really {config['counts']['families']} families, "
        f"with {config['counts']['free_variables']} free numbers.**"
    )
    assert "388 specs are really" in doc_text.rstrip().splitlines()[-1] or config["counts"]["specs"] != 388


MA_FAMILY = "ma-cross-ma-cross-exit-signal-bar-extreme-none-1d-long-5c37cbde"
BLOCKED_FAMILY = "blocked-rule"


def _run_cli(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_strategy_families.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )


def _fingerprint():
    paths = [ROOT / CONFIG_RELATIVE_PATH, ROOT / DOC_RELATIVE_PATH]
    paths.extend(sorted((ROOT / "specs").glob("*.yaml")))
    return {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def _family(config, family_id):
    return next(family for family in config["families"] if family["id"] == family_id)


def test_expand_family_applies_values_and_overrides(repo_data):
    config = repo_data["config"]
    specs = repo_data["specs"]
    family = _family(config, MA_FAMILY)

    rebuilt = expand_family(config, MA_FAMILY)
    assert set(rebuilt) == set(family["members"])
    for spec_id, spec in rebuilt.items():
        assert spec == specs[spec_id], f"expanded {spec_id} does not match its spec"

    overridden = expand_family(config, MA_FAMILY, overrides={"entry.ma_cross.fast_period": 21})
    for spec_id, spec in overridden.items():
        assert spec["entry"][0]["fast_period"] == 21
        diffs = diff_specs(spec, specs[spec_id])
        assert [diff["field"] for diff in diffs] == ["entry[0].fast_period"]
        assert diffs[0]["rebuilt"] == 21
        assert diffs[0]["spec"] == specs[spec_id]["entry"][0]["fast_period"]

    # Editing a variable member value in the config changes the expanded spec.
    edited = copy.deepcopy(config)
    edited_family = _family(edited, MA_FAMILY)
    variable = next(
        var for var in edited_family["variables"] if var["name"] == "entry.ma_cross.fast_period"
    )
    member_id = edited_family["members"][0]
    variable["members"][member_id] = 33
    edited_rebuilt = expand_family(edited, MA_FAMILY, member_ids=[member_id])
    assert edited_rebuilt[member_id]["entry"][0]["fast_period"] == 33
    assert specs[member_id]["entry"][0]["fast_period"] != 33

    # Blocked families preserve absent/null metadata fields exactly.
    blocked = _family(config, BLOCKED_FAMILY)
    blocked_rebuilt = expand_family(config, BLOCKED_FAMILY)
    for spec_id, spec in blocked_rebuilt.items():
        assert spec == specs[spec_id], f"expanded blocked spec {spec_id} differs"
    absent_id = next(spec_id for spec_id in blocked["members"] if "asset" not in specs[spec_id])
    null_id = next(
        spec_id
        for spec_id in blocked["members"]
        if "asset" in specs[spec_id] and specs[spec_id]["asset"] is None
    )
    assert "asset" not in blocked_rebuilt[absent_id]
    assert "asset" in blocked_rebuilt[null_id] and blocked_rebuilt[null_id]["asset"] is None
    blocked_set = expand_family(config, BLOCKED_FAMILY, overrides={"asset": "QQQ"}, member_ids=[absent_id])
    assert blocked_set[absent_id]["asset"] == "QQQ"

    # Indexed list variables rebuild too.
    nested_family = next(
        fam
        for fam in config["families"]
        if any(var["name"] == "target.r_ladder.legs[0].r_multiple" for var in fam["variables"])
    )
    nested_member = nested_family["members"][0]
    nested_rebuilt = expand_family(
        config,
        nested_family["id"],
        overrides={"target.r_ladder.legs[0].r_multiple": 3.5},
        member_ids=[nested_member],
    )
    assert nested_rebuilt[nested_member]["target"]["legs"][0]["r_multiple"] == 3.5
    assert nested_rebuilt[nested_member]["target"]["legs"][0] == {
        **specs[nested_member]["target"]["legs"][0],
        "r_multiple": 3.5,
    }

    with pytest.raises(ValueError, match="no variable"):
        expand_family(config, MA_FAMILY, overrides={"not.a.variable": 1})
    with pytest.raises(ValueError, match="unknown family"):
        expand_family(config, "no-such-family")
    with pytest.raises(ValueError, match="not a member"):
        expand_family(config, MA_FAMILY, member_ids=["0000000000000000"])


def test_check_roundtrip_matches_every_spec_on_disk_and_fails_loudly(repo_data, monkeypatch):
    report = check_roundtrip(ROOT)
    bad = {
        spec_id: item["diffs"]
        for spec_id, item in report["specs"].items()
        if not item["identical"]
    }
    if bad:
        details = []
        for spec_id, diffs in sorted(bad.items()):
            family = report["specs"][spec_id]["family"]
            fields = "; ".join(
                f"{diff['field']} (rebuilt={diff['rebuilt']!r}, spec={diff['spec']!r})"
                for diff in diffs
            )
            details.append(f"{spec_id} [{family}]: {fields}")
        pytest.fail(
            "specs on disk no longer match their strategy family; "
            "run scripts/build_strategy_families.py after checking the spec change:\n"
            + "\n".join(details)
        )
    assert report["total"] == len(repo_data["specs"]) == 429
    assert report["identical"] == 429
    assert report["unmapped"] == []
    assert len(report["families"]) == len(repo_data["config"]["families"]) == 110
    for family_id, family_report in report["families"].items():
        assert family_report["total"] > 0
        assert family_report["identical"] == family_report["total"], family_id

    # A changed or new spec on disk is reported with exact field differences.
    changed_specs = copy.deepcopy(repo_data["specs"])
    family = _family(repo_data["config"], MA_FAMILY)
    spec_id = family["members"][0]
    changed_specs[spec_id]["entry"][0]["fast_period"] = 999
    changed_specs[spec_id]["notes"] = ["changed note"]
    changed_specs[spec_id]["title"] = "changed title"
    monkeypatch.setattr("families.build.load_specs", lambda base=None: changed_specs)
    changed_report = check_roundtrip(ROOT, config=repo_data["config"])
    assert changed_report["identical"] == 428
    diffs = changed_report["specs"][spec_id]["diffs"]
    fields = {diff["field"] for diff in diffs}
    assert {"entry[0].fast_period", "notes[0]", "title"} <= fields
    assert changed_report["families"][MA_FAMILY]["identical"] == len(family["members"]) - 1

    changed_specs["ffffffffffffffff"] = dict(changed_specs[spec_id], claim_id="ffffffffffffffff")
    new_report = check_roundtrip(ROOT, config=repo_data["config"])
    assert new_report["unmapped"] == ["ffffffffffffffff"]
    assert new_report["specs"]["ffffffffffffffff"]["identical"] is False


def test_expand_cli_prints_family_and_member_specs_from_config(repo_data):
    family = _family(repo_data["config"], MA_FAMILY)
    before = _fingerprint()
    result = _run_cli("--expand", MA_FAMILY)
    assert result.returncode == 0, result.stderr
    docs = list(yaml.safe_load_all(result.stdout))
    assert len(docs) == len(family["members"])
    assert {doc["claim_id"] for doc in docs} == set(family["members"])
    assert result.stdout.count("# family:") == len(family["members"])

    member_id = family["members"][0]
    one = _run_cli("--expand", MA_FAMILY, "--member", member_id)
    assert one.returncode == 0, one.stderr
    assert yaml.safe_load(one.stdout) == repo_data["specs"][member_id]
    assert _fingerprint() == before


def test_set_cli_prints_new_spec_without_writing_files(repo_data):
    family = _family(repo_data["config"], MA_FAMILY)
    member_id = family["members"][0]
    before = _fingerprint()
    result = _run_cli("--set", MA_FAMILY, "entry.ma_cross.fast_period=21", "--member", member_id)
    assert result.returncode == 0, result.stderr
    assert "# no spec file written; no backtest run" in result.stdout
    data = yaml.safe_load(result.stdout)
    assert data["claim_id"] == member_id
    assert data["entry"][0]["fast_period"] == 21
    diffs = diff_specs(data, repo_data["specs"][member_id])
    assert [diff["field"] for diff in diffs] == ["entry[0].fast_period"]
    assert diffs[0]["rebuilt"] == 21

    # Without --member, the default is the first family member.
    default_set = _run_cli("--set", MA_FAMILY, "entry.ma_cross.fast_period=22")
    assert default_set.returncode == 0, default_set.stderr
    assert yaml.safe_load(default_set.stdout)["claim_id"] == member_id
    assert yaml.safe_load(default_set.stdout)["entry"][0]["fast_period"] == 22

    # Values are parsed as YAML scalars, including booleans and indexed paths.
    bool_set = _run_cli(
        "--set",
        "pair-flip-pair-flip-exit-pair-none-none-1d-both-aa5efa67",
        "entry.pair_flip.flat_between_legs=false",
    )
    assert bool_set.returncode == 0, bool_set.stderr
    assert yaml.safe_load(bool_set.stdout)["entry"][0]["flat_between_legs"] is False

    nested_family = next(
        fam
        for fam in repo_data["config"]["families"]
        if any(var["name"] == "target.r_ladder.legs[0].r_multiple" for var in fam["variables"])
    )
    nested_member = nested_family["members"][0]
    nested_set = _run_cli(
        "--set",
        nested_family["id"],
        "target.r_ladder.legs[0].r_multiple=3.5",
        "--member",
        nested_member,
    )
    assert nested_set.returncode == 0, nested_set.stderr
    nested_data = yaml.safe_load(nested_set.stdout)
    assert nested_data["target"]["legs"][0]["r_multiple"] == 3.5
    assert nested_data["target"]["legs"][1:] == repo_data["specs"][nested_member]["target"]["legs"][1:]

    blocked_set = _run_cli("--set", BLOCKED_FAMILY, "asset=QQQ")
    assert blocked_set.returncode == 0, blocked_set.stderr
    assert yaml.safe_load(blocked_set.stdout)["asset"] == "QQQ"

    bad_var = _run_cli("--set", MA_FAMILY, "no.such.variable=1")
    assert bad_var.returncode == 2
    assert "no variable" in bad_var.stderr
    bad_family = _run_cli("--set", "no-such-family", "asset=SPY")
    assert bad_family.returncode == 2
    bad_assignment = _run_cli("--set", MA_FAMILY, "entry.ma_cross.fast_period")
    assert bad_assignment.returncode == 2
    assert _fingerprint() == before


def test_check_roundtrip_cli_reports_per_spec_and_fields(repo_data):
    family = _family(repo_data["config"], MA_FAMILY)
    member_id = family["members"][0]
    result = _run_cli("--check-roundtrip")
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert lines[0] == "roundtrip: 429/429 specs rebuild identical across 110 families; 0 differ"
    assert f"family {MA_FAMILY}: {len(family['members'])}/{len(family['members'])} identical" in lines
    assert f"  OK   {member_id}" in lines
    assert "DIFF" not in result.stdout


def test_fixed_fields_and_doc_explain_roundtrip(repo_data):
    config = repo_data["config"]
    doc_text = repo_data["doc_text"]
    for family in config["families"]:
        assert isinstance(family["fixed"], dict)
        assert isinstance(family["member_fixed"], dict)
        assert set(family["member_fixed"]) <= set(family["members"])
    blocked_vars = [
        variable
        for family in config["families"]
        if family["kind"] == "blocked"
        for variable in family["variables"]
    ]
    assert any("field_states" in variable for variable in blocked_vars)
    assert "## How to change a number" in doc_text
    assert "--set FAMILY_ID VAR=VALUE" in doc_text
    assert "--check-roundtrip" in doc_text
    assert "## Roundtrip result" in doc_text
    assert "**429 of 429 specs rebuild identical** across 110 families; 0 differ" in doc_text
    assert "Roundtrip" in doc_text
