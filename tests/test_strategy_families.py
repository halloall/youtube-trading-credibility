"""Tests for the strategy family grouping (config, builder and doc)."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import pytest
import yaml

from families.build import (
    CONFIG_RELATIVE_PATH,
    DOC_RELATIVE_PATH,
    build_outputs,
    dump_config,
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
    assert total_members == counts["specs"] == 366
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
    assert "366 specs are really" in doc_text.rstrip().splitlines()[-1] or config["counts"]["specs"] != 366
