"""Group backtest specs into strategy families by rule shape.

The module reads ``specs/*.yaml`` and the rule cards in ``docs/strategies/``.
A rule family is one distinct executable rule shape:

* entry signal (the first entry block)
* filters (the other top-level entry blocks)
* exit signal (the exit blocks; ``none`` when the exit list is empty)
* stop block
* target block
* timeframe
* direction (``side``)

Every parameter inside that shape, plus the asset and entry timing, is exposed
as a family variable.  Blocked specs store no executable rule blocks, so they
are grouped by the blocker that stops them (``rule``, ``data``, ``indicator``
or ``both``).  The rule card side/timeframe/asset fields fill metadata that a
blocked spec leaves blank.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "strategy-families-v1"
CONFIG_RELATIVE_PATH = Path("config/strategy_families.yaml")
DOC_RELATIVE_PATH = Path("docs/strategy-families.md")
CARD_ID_RE = re.compile(r"^[0-9a-f]{16}$")
CARD_FIELD_RE = re.compile(r"^- \*\*(.+?):\*\* (.*)$")
STATUS_MAP = {"ready": "done", "done": "done", "no_signal": "no_signal", "blocked": "blocked"}
STATUS_KEYS = ("done", "no_signal", "blocked")
BLOCKED_VAR_FIELDS = {"asset": "asset", "timeframe": "timeframe", "direction": "side"}
RULE_TOP_FIELDS = {"asset": "asset", "entry_timing": "entry_timing"}
BLOCK_FIELDS = ("entry", "exit", "stop", "target")

# Plain-English labels for the engine blocks.  Unknown blocks fall back to the
# block id with underscores replaced by spaces.
BLOCK_LABELS = {
    # entries and shared blocks
    "adx": "ADX filter",
    "after_previous_exit": "entry after the previous leg exits",
    "always": "always-in-market entry",
    "body_multiple": "large-body condition",
    "bollinger_breakout": "Bollinger band breakout",
    "breakout": "breakout",
    "calendar_entry": "calendar date entry",
    "close_above_prev_close": "higher close than the prior close",
    "close_beyond_prev_extreme": "close beyond the prior extreme",
    "close_lowest": "lowest close in lookback",
    "choppiness": "Choppiness Index threshold",
    "consecutive_lower_closes": "consecutive lower closes",
    "demarker": "DeMarker threshold",
    "ema_ribbon": "EMA ribbon",
    "ema_vs_past": "EMA vs past value",
    "fair_value_gap": "fair-value gap",
    "fomc_entry": "FOMC calendar entry",
    "futures_expiration_entry": "futures-expiration entry",
    "futures_expiration_exit": "the futures-expiration date",
    "htf_ema": "higher-timeframe EMA filter",
    "keltner_breakout": "Keltner channel breakout",
    "large_down_day_volume": "large down day on huge volume",
    "last_hour_extreme_entry": "last-hour day extreme",
    "linreg_hook": "linear-regression hook",
    "ma_cross": "moving-average cross",
    "macd_cross": "MACD cross",
    "macd_triple_divergence": "MACD triple divergence",
    "momentum_cross": "momentum cross",
    "month_flow_schedule": "month-flow schedule",
    "opening_range_breakout": "opening-range breakout",
    "opex_day_entry": "OPEX-day entry",
    "opex_week_entry": "OPEX-week entry",
    "order_block": "order block",
    "outside_bar": "outside-bar reversal",
    "pair_flip": "long/short pair flip",
    "prev_close_break": "prior-close break",
    "price_action": "price-action pattern",
    "price_vs_ma": "price vs moving average",
    "pullback": "pullback entry",
    "pullback_depth": "breakout-then-pullback",
    "qullamaggie_breakout": "Qullamaggie breakout",
    "range_band_ibs": "range-band IBS entry",
    "range_midpoint": "range midpoint",
    "rolling_vwap_discount": "rolling-VWAP discount",
    "rsi_cross": "RSI level cross",
    "rsi_threshold": "RSI threshold",
    "sequential_legs": "two-leg sequential schedule",
    "stoch_rsi_cross": "stochastic RSI cross",
    "support_resistance": "support/resistance bounce",
    "trendline": "trendline touch",
    "vix_term_entry": "VIX term-structure entry",
    "volume_support_resistance": "volume-confirmed support/resistance",
    "weekday_pullback": "weekday pullback",
    "williams_r": "Williams %R threshold",
    "zscore": "z-score threshold",
    # exits
    "bollinger_exit": "the Bollinger band exit",
    "calendar_exit": "the calendar exit date",
    "close_in_profit": "a profitable close",
    "ema_exit": "a move through the moving average",
    "fpo_exit": "the first profitable open",
    "ma_cross_exit": "the opposite moving-average cross",
    "macd_cross_exit": "the opposite MACD cross",
    "month_flow_exit": "the month-flow exit day",
    "next_open_exit": "the next open",
    "opex_day_exit": "the OPEX-day exit",
    "pair_flip_exit": "the monthly pair-flip exit",
    "prev_close_exit": "the prior-close rule",
    "prev_high_exit": "a close above the prior high",
    "qullamaggie_manage": "the partial-profit and trailing rules",
    "rsi_exit": "the RSI exit level",
    "same_bar_close_exit": "the same-day close",
    "sequential_legs_exit": "the two-leg schedule exit",
    "session_end_exit": "the session close",
    "session_vwap_exit": "a close above session VWAP by the stated margin",
    "session_vwap_reversion": "session-VWAP reversion entry",
    "time_exit": "the fixed-bar time exit",
    "time_of_day_exit": "the set time of day",
    "typical_price_exit": "a close through the typical price",
    "vix_term_exit": "the VIX term-structure exit",
    "williams_r_exit": "the Williams %R exit level",
    "zscore_exit": "the z-score exit level",
    # stops
    "signal_bar_extreme": "the signal-bar extreme",
    "signal_bar_extreme_atr": "the signal-bar extreme plus an ATR buffer",
    "pair_none": "no stop (pair flip)",
    "sequence_none": "no stop (two-leg schedule)",
    "prev_bar_extreme_atr": "the prior-bar extreme plus an ATR buffer",
    # targets
    "none": "no fixed target",
    "r_ladder": "the R-multiple target ladder",
    "swing_level": "the swing-level target",
    "range_midpoint": "the range-midpoint target",
    "percent_target": "the percent target",
}

DIRECTION_PHRASES = {
    "long": "Go long",
    "short": "Go short",
    "both": "Trade long and short",
}

BLOCKED_FAMILIES = {
    "rule": {
        "name": "Blocked: rule detail missing",
        "rule": "These specs are blocked because the stored claim does not give the full rule: an entry, exit, stop, target, number or engine block is missing.",
    },
    "data": {
        "name": "Blocked: market data missing",
        "rule": "These specs are blocked because the rule needs price bars that are not stored in the repo.",
    },
    "indicator": {
        "name": "Blocked: indicator definition missing",
        "rule": "These specs are blocked because the indicator settings or definition are not stated in the stored claim.",
    },
    "both": {
        "name": "Blocked: rule and data missing",
        "rule": "These specs are blocked because both the rule detail and the stored price data are missing.",
    },
}

UNKNOWN_BLOCKED_FAMILY = {
    "name": "Blocked: other reason",
    "rule": "These specs are blocked for another recorded reason; see the spec's blocked_reason field.",
}


def load_specs(root: Path | str | None = None) -> dict[str, dict[str, Any]]:
    """Read every specs/*.yaml file, keyed by the 16-hex spec id."""
    base = Path(root) if root is not None else DEFAULT_ROOT
    specs: dict[str, dict[str, Any]] = {}
    for path in sorted((base / "specs").glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(data, dict):
            raise ValueError(f"{path} must contain a YAML mapping")
        spec_id = path.stem
        claim_id = data.get("claim_id")
        if claim_id is not None and str(claim_id) != spec_id:
            raise ValueError(f"{path} claim_id {claim_id!r} does not match file name {spec_id!r}")
        if spec_id in specs:
            raise ValueError(f"duplicate spec id {spec_id}")
        specs[spec_id] = data
    return specs


def load_cards(root: Path | str | None = None) -> dict[str, dict[str, Any]]:
    """Read the stored rule cards in docs/strategies/, keyed by spec id."""
    base = Path(root) if root is not None else DEFAULT_ROOT
    cards: dict[str, dict[str, Any]] = {}
    for path in sorted((base / "docs" / "strategies").glob("*.md")):
        if not CARD_ID_RE.match(path.stem):
            continue
        fields: dict[str, str] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            match = CARD_FIELD_RE.match(line)
            if match:
                fields.setdefault(match.group(1).strip(), match.group(2).strip())
        cards[path.stem] = {
            "path": str(path.relative_to(base)),
            "fields": fields,
            "rule_one_line": fields.get("Rule (one line)"),
            "side": fields.get("Side"),
            "timeframe": fields.get("Timeframe"),
            "asset": fields.get("Asset"),
        }
    return cards


def _card_field(card: dict[str, Any] | None, name: str) -> str | None:
    if not card:
        return None
    value = card.get("fields", {}).get(name)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _top_level_block_names(value: Any) -> list[str]:
    if isinstance(value, dict):
        block = value.get("block")
        return [str(block)] if block else []
    if isinstance(value, list):
        return [str(item["block"]) for item in value if isinstance(item, dict) and item.get("block")]
    return []


def _recursive_block_names(value: Any) -> list[str]:
    names: list[str] = []
    if isinstance(value, dict):
        block = value.get("block")
        if block:
            names.append(str(block))
        for key, item in value.items():
            if key == "block":
                continue
            names.extend(_recursive_block_names(item))
    elif isinstance(value, list):
        for item in value:
            names.extend(_recursive_block_names(item))
    return names


def spec_shape(spec: dict[str, Any]) -> dict[str, Any]:
    """Return the rule shape of one spec.

    Blocked specs have no executable blocks, so their shape records the blocker.
    Executable specs record the first entry block as the entry signal, the other
    top-level entry blocks as filters, all nested entry block ids, the exit
    blocks, the stop and target blocks, the timeframe and the direction.
    """
    if spec.get("status") == "blocked":
        blocker = str(spec.get("blocker") or "rule").strip() or "rule"
        return {"kind": "blocked", "blocker": blocker}

    entry_top = _top_level_block_names(spec.get("entry"))
    entry_all = _recursive_block_names(spec.get("entry"))
    entry_signal = entry_top[0] if entry_top else (entry_all[0] if entry_all else "none")
    filters = entry_top[1:] if entry_top else []
    exit_blocks = _recursive_block_names(spec.get("exit")) or ["none"]
    stop_blocks = _recursive_block_names(spec.get("stop")) or ["none"]
    target_blocks = _recursive_block_names(spec.get("target")) or ["none"]
    return {
        "kind": "rule",
        "entry_signal": entry_signal,
        "filters": filters,
        "entry_blocks": entry_all,
        "exit_signal": exit_blocks,
        "stop": stop_blocks[0],
        "target": target_blocks[0],
        "timeframe": str(spec.get("timeframe") or "not stated"),
        "direction": str(spec.get("side") or "not stated"),
    }


def shape_key(shape: dict[str, Any]) -> str:
    return json.dumps(shape, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "family"


def family_id(shape: dict[str, Any]) -> str:
    """Stable family id derived from the shape itself."""
    if shape["kind"] == "blocked":
        return f"blocked-{_slug(shape['blocker'])}"
    entry = shape["entry_signal"] + ("+" + "+".join(shape["filters"]) if shape["filters"] else "")
    raw = "__".join(
        [
            entry,
            "+".join(shape["exit_signal"]),
            shape["stop"],
            shape["target"],
            shape["timeframe"],
            shape["direction"],
        ]
    )
    slug = _slug(raw.replace("+", " plus "))
    if len(slug) > 72:
        slug = slug[:72].rsplit("-", 1)[0]
    base = slug.rstrip("-")
    digest = hashlib.sha1(shape_key(shape).encode("utf-8")).hexdigest()[:8]
    return f"{base}-{digest}"


def _label(block: str) -> str:
    return BLOCK_LABELS.get(block, block.replace("_", " "))


def family_name(shape: dict[str, Any]) -> str:
    """Plain-English family name from the rule shape."""
    if shape["kind"] == "blocked":
        detail = BLOCKED_FAMILIES.get(shape["blocker"], UNKNOWN_BLOCKED_FAMILY)
        return detail["name"]
    entry = _label(shape["entry_signal"])
    if shape["filters"]:
        count = len(shape["filters"])
        entry = f"{entry} + {count} extra condition{'s' if count > 1 else ''}"
    if shape["exit_signal"] == ["none"]:
        exit_part = "no separate exit block"
    else:
        exit_part = " or ".join(_label(block) for block in shape["exit_signal"])
    name = f"{entry} with {exit_part} ({shape['timeframe']}, {shape['direction']})"
    return name[0].upper() + name[1:]


def family_rule(shape: dict[str, Any]) -> str:
    """One short rule sentence from the rule shape."""
    if shape["kind"] == "blocked":
        detail = BLOCKED_FAMILIES.get(shape["blocker"], UNKNOWN_BLOCKED_FAMILY)
        return detail["rule"]
    direction = shape["direction"]
    direction_phrase = DIRECTION_PHRASES.get(direction, f"Trade {direction}")
    entry = f"{_label(shape['entry_signal'])} fires"
    if shape["filters"]:
        entry += " with filters: " + ", ".join(_label(block) for block in shape["filters"])
    if shape["exit_signal"] == ["none"]:
        exit_part = "there is no separate exit signal"
    else:
        exit_part = "exit on " + " or ".join(_label(block) for block in shape["exit_signal"])
    stop_label = _label(shape["stop"])
    stop_part = stop_label if stop_label.lower().startswith("no stop") else f"stop at {stop_label}"
    if shape["target"] == "none":
        target_part = "no fixed target"
    else:
        target_part = f"take profit at {_label(shape['target'])}"
    return (
        f"{direction_phrase} on {shape['timeframe']} bars when {entry}; "
        f"{exit_part}; {stop_part}; {target_part}."
    )


def _flatten_value(value: Any, prefix: str, out: dict[str, Any]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("basis", "block"):
                continue
            path = f"{prefix}.{key}" if prefix else str(key)
            _flatten_value(item, path, out)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _flatten_value(item, f"{prefix}[{index}]", out)
    else:
        out[prefix] = value


def _rule_variables(spec: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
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
        counts = Counter(names)
        for index, block in enumerate(blocks):
            block_name = names[index] or field
            if counts[block_name] > 1:
                prefix = f"{field}[{index}].{block_name}"
            else:
                prefix = f"{field}.{block_name}"
            payload = {key: item for key, item in block.items() if key not in ("block", "basis")}
            _flatten_value(payload, prefix, out)
    return out


def spec_variables(
    spec: dict[str, Any],
    card: dict[str, Any] | None = None,
    *,
    blocked: bool | None = None,
) -> dict[str, Any]:
    """Return the variable values of one spec, derived from its fields.

    Executable specs expose every entry/exit/stop/target block parameter plus
    ``asset`` and ``entry_timing``.  Blocked specs expose the metadata needed
    to describe them: ``asset``, ``timeframe`` and ``direction``.  Rule-card
    fields fill values that the spec leaves blank.
    """
    if blocked is None:
        blocked = spec.get("status") == "blocked"
    if blocked:
        asset = spec.get("asset") or _card_field(card, "Asset") or "not stated"
        timeframe = spec.get("timeframe") or _card_field(card, "Timeframe") or "not stated"
        direction = spec.get("side") or _card_field(card, "Side") or "not stated"
        return {"asset": asset, "timeframe": timeframe, "direction": direction}
    out = _rule_variables(spec)
    out["asset"] = spec.get("asset") or _card_field(card, "Asset") or "not stated"
    out["entry_timing"] = spec.get("entry_timing") or _card_field(card, "Entry timing") or "not stated"
    return out


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")) 


def _strip_payload_leaves(value: Any) -> Any:
    """Keep block scaffolding (block/basis text and containers), drop variable leaves."""
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if key in ("block", "basis"):
                out[key] = copy.deepcopy(item)
            elif isinstance(item, dict):
                out[key] = _strip_payload_leaves(item)
            elif isinstance(item, list):
                if not item:
                    out[key] = []
                elif all(isinstance(entry, (dict, list)) for entry in item):
                    out[key] = [_strip_payload_leaves(entry) for entry in item]
                # A non-empty scalar list is all variables; drop the key and
                # let expansion rebuild it from the indexed variable values.
            # A scalar payload value is a variable leaf; drop it.
        return out
    if isinstance(value, list):
        return [_strip_payload_leaves(item) if isinstance(item, (dict, list)) else copy.deepcopy(item) for item in value]
    return copy.deepcopy(value)


def spec_fixed_skeleton(spec: dict[str, Any], *, blocked: bool = False) -> dict[str, Any]:
    """Return a copy of the spec with every family variable removed.

    The remaining fields are the fixed part (metadata, creator fields, notes,
    basis texts, block scaffolding).  This is what the family entry stores in
    ``fixed`` and ``member_fixed`` so expansion can rebuild the exact spec.
    """
    skeleton = copy.deepcopy(spec)
    if blocked:
        for key in BLOCKED_VAR_FIELDS.values():
            skeleton.pop(key, None)
        return skeleton
    for key in RULE_TOP_FIELDS.values():
        skeleton.pop(key, None)
    for field in BLOCK_FIELDS:
        if field in skeleton:
            skeleton[field] = _strip_payload_leaves(skeleton[field])
    return skeleton


def _family_fixed_fields(
    member_ids: list[str],
    skeletons: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Split fixed spec fields into family-wide defaults and per-member overrides."""
    common_keys = set(skeletons[member_ids[0]])
    for spec_id in member_ids[1:]:
        common_keys &= set(skeletons[spec_id])
    fixed: dict[str, Any] = {}
    for key in sorted(common_keys):
        value = skeletons[member_ids[0]][key]
        key_text = _canonical(value)
        if all(_canonical(skeletons[spec_id][key]) == key_text for spec_id in member_ids[1:]):
            fixed[key] = copy.deepcopy(value)
    member_fixed: dict[str, dict[str, Any]] = {}
    for spec_id in member_ids:
        overrides: dict[str, Any] = {}
        for key in sorted(skeletons[spec_id]):
            value = skeletons[spec_id][key]
            if key in fixed and _canonical(value) == _canonical(fixed[key]):
                continue
            overrides[key] = copy.deepcopy(value)
        if overrides:
            member_fixed[spec_id] = overrides
    return fixed, member_fixed


def _parse_path_tokens(path: str) -> list[str | int]:
    tokens: list[str | int] = []
    for match in re.finditer(r"([A-Za-z0-9_]+)|\[(\d+)\]", path):
        if match.group(1) is not None:
            tokens.append(match.group(1))
        else:
            tokens.append(int(match.group(2)))
    return tokens


def _locate_block(
    spec: dict[str, Any],
    field: str,
    block_index: int | None,
    block_name: str,
) -> dict[str, Any]:
    container = spec.get(field)
    if isinstance(container, dict):
        if container.get("block") != block_name:
            raise ValueError(f"block {field} has no {block_name!r}")
        return container
    if isinstance(container, list):
        if block_index is not None:
            if block_index >= len(container):
                raise ValueError(f"{field}[{block_index}] is out of range")
            block = container[block_index]
        else:
            matches = [
                item for item in container if isinstance(item, dict) and item.get("block") == block_name
            ]
            if len(matches) != 1:
                raise ValueError(f"{field} has {len(matches)} blocks named {block_name!r}, expected 1")
            block = matches[0]
        if not isinstance(block, dict) or block.get("block") != block_name:
            raise ValueError(f"{field} block {block_name!r} not found")
        return block
    raise ValueError(f"spec has no {field!r} blocks")


def _split_block_variable(name: str) -> tuple[str, int | None, str, str | None]:
    match = re.match(
        r"^(entry|exit|stop|target)(?:\[(\d+)\])?\.([A-Za-z0-9_]+)(?:\.(.+))?$",
        name,
    )
    if not match:
        raise ValueError(f"variable {name!r} is not an entry/exit/stop/target block field")
    field, index_text, block_name, tail = match.groups()
    return field, int(index_text) if index_text is not None else None, block_name, tail


def _delete_tokens(container: Any, tokens: list[str | int]) -> None:
    current = container
    for token in tokens[:-1]:
        if isinstance(token, int):
            if not isinstance(current, list) or token >= len(current):
                return
            current = current[token]
        else:
            if not isinstance(current, dict) or token not in current:
                return
            current = current[token]
    last = tokens[-1]
    if isinstance(last, int):
        if isinstance(current, list) and last < len(current):
            current[last] = None
    elif isinstance(current, dict):
        current.pop(last, None)


def _set_tokens(container: Any, tokens: list[str | int], value: Any) -> None:
    if value is None:
        _delete_tokens(container, tokens)
        return
    current = container
    for position, token in enumerate(tokens):
        last = position == len(tokens) - 1
        if isinstance(token, int):
            if not isinstance(current, list):
                raise ValueError("path index is not inside a list")
            while len(current) <= token:
                current.append(None)
            if last:
                current[token] = copy.deepcopy(value)
                return
            next_token = tokens[position + 1]
            if not isinstance(current[token], (dict, list)):
                current[token] = [] if isinstance(next_token, int) else {}
            current = current[token]
        else:
            if not isinstance(current, dict):
                raise ValueError("path key is not inside a mapping")
            if last:
                current[token] = copy.deepcopy(value)
                return
            next_token = tokens[position + 1]
            if token not in current or not isinstance(current[token], (dict, list)):
                current[token] = [] if isinstance(next_token, int) else {}
            current = current[token]


def _write_variable(spec: dict[str, Any], family_kind: str, name: str, value: Any) -> None:
    if family_kind == "blocked":
        if name not in BLOCKED_VAR_FIELDS:
            raise ValueError(f"unknown blocked-family variable {name!r}")
        key = BLOCKED_VAR_FIELDS[name]
        if value is None:
            spec.pop(key, None)
        else:
            spec[key] = copy.deepcopy(value)
        return
    if name in RULE_TOP_FIELDS:
        key = RULE_TOP_FIELDS[name]
        if value is None:
            spec.pop(key, None)
        else:
            spec[key] = copy.deepcopy(value)
        return
    field, block_index, block_name, tail = _split_block_variable(name)
    if tail is None:
        raise ValueError(f"variable {name!r} has no block payload field")
    block = _locate_block(spec, field, block_index, block_name)
    _set_tokens(block, _parse_path_tokens(tail), value)


def _apply_variable(
    spec: dict[str, Any],
    family: dict[str, Any],
    variable: dict[str, Any],
    spec_id: str,
    *,
    override: bool = False,
    override_value: Any = None,
) -> None:
    name = variable["name"]
    if override:
        _write_variable(spec, family["kind"], name, override_value)
        return
    value = variable["members"].get(spec_id)
    if family["kind"] == "blocked":
        state = variable.get("field_states", {}).get(spec_id, "value")
        if state == "absent":
            return
        if state == "null":
            spec[BLOCKED_VAR_FIELDS[name]] = None
            return
        _write_variable(spec, "blocked", name, value)
        return
    if value is None:
        return
    if name in RULE_TOP_FIELDS:
        _write_variable(spec, "rule", name, value)
        return
    _write_variable(spec, "rule", name, value)


def expand_family(
    config: dict[str, Any],
    family_id: str,
    *,
    overrides: dict[str, Any] | None = None,
    member_ids: list[str] | None = None,
) -> dict[str, dict[str, Any]]:
    """Rebuild spec dicts for one family in memory from the family config."""
    families = {family["id"]: family for family in config.get("families", [])}
    if family_id not in families:
        raise ValueError(f"unknown family id {family_id!r}")
    family = families[family_id]
    variables = family.get("variables", [])
    variable_names = {variable["name"] for variable in variables}
    for name in (overrides or {}):
        if name not in variable_names:
            raise ValueError(f"family {family_id} has no variable {name!r}")
    selected = list(member_ids) if member_ids is not None else list(family.get("members", []))
    for spec_id in selected:
        if spec_id not in family.get("members", []):
            raise ValueError(f"{spec_id!r} is not a member of family {family_id}")
    rebuilt: dict[str, dict[str, Any]] = {}
    for spec_id in selected:
        spec = copy.deepcopy(family.get("fixed", {}))
        for key, value in family.get("member_fixed", {}).get(spec_id, {}).items():
            spec[key] = copy.deepcopy(value)
        for variable in variables:
            if overrides and variable["name"] in overrides:
                _apply_variable(
                    spec,
                    family,
                    variable,
                    spec_id,
                    override=True,
                    override_value=overrides[variable["name"]],
                )
            else:
                _apply_variable(spec, family, variable, spec_id)
        rebuilt[spec_id] = spec
    return rebuilt


def _diff_values(rebuilt: Any, actual: Any, path: str, diffs: list[dict[str, Any]]) -> None:
    if isinstance(rebuilt, dict) and isinstance(actual, dict):
        for key in sorted(set(rebuilt) | set(actual)):
            field = f"{path}.{key}" if path else str(key)
            if key not in rebuilt:
                diffs.append({"field": field, "rebuilt": "<missing>", "spec": actual[key]})
            elif key not in actual:
                diffs.append({"field": field, "rebuilt": rebuilt[key], "spec": "<missing>"})
            else:
                _diff_values(rebuilt[key], actual[key], field, diffs)
        return
    if isinstance(rebuilt, list) and isinstance(actual, list):
        for index in range(max(len(rebuilt), len(actual))):
            field = f"{path}[{index}]"
            if index >= len(rebuilt):
                diffs.append({"field": field, "rebuilt": "<missing>", "spec": actual[index]})
            elif index >= len(actual):
                diffs.append({"field": field, "rebuilt": rebuilt[index], "spec": "<missing>"})
            else:
                _diff_values(rebuilt[index], actual[index], field, diffs)
        return
    if _canonical(rebuilt) != _canonical(actual):
        diffs.append({"field": path, "rebuilt": rebuilt, "spec": actual})


def diff_specs(rebuilt: Any, actual: Any) -> list[dict[str, Any]]:
    """Return exact field-level differences between rebuilt and actual spec data."""
    diffs: list[dict[str, Any]] = []
    _diff_values(rebuilt, actual, "", diffs)
    return diffs


def load_config(root: Path | str | None = None) -> dict[str, Any]:
    """Load config/strategy_families.yaml from a repository root."""
    base = Path(root) if root is not None else DEFAULT_ROOT
    path = base / CONFIG_RELATIVE_PATH
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def check_roundtrip(
    root: Path | str | None = None,
    *,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Expand every family and compare each rebuilt spec with the specs/ file."""
    base = Path(root) if root is not None else DEFAULT_ROOT
    if config is None:
        config = load_config(base)
    specs = load_specs(base)
    report: dict[str, Any] = {
        "total": 0,
        "identical": 0,
        "families": {},
        "specs": {},
        "unmapped": [],
    }
    seen: set[str] = set()
    for family in config.get("families", []):
        family_id = family["id"]
        family_report: dict[str, Any] = {
            "total": 0,
            "identical": 0,
            "diffs": {},
        }
        selected = [spec_id for spec_id in family.get("members", []) if spec_id not in seen]
        expanded: dict[str, dict[str, Any]] = {}
        expand_error: str | None = None
        try:
            expanded = expand_family(config, family_id, member_ids=selected)
        except Exception as exc:  # report expansion errors as per-spec diffs
            expand_error = f"{type(exc).__name__}: {exc}"
        for spec_id in selected:
            seen.add(spec_id)
            report["total"] += 1
            family_report["total"] += 1
            actual = specs.get(spec_id)
            if actual is None:
                diffs = [{"field": "<spec file>", "rebuilt": "present", "spec": "<missing>"}]
            elif spec_id not in expanded:
                diffs = [{"field": "<expand>", "rebuilt": expand_error or "<missing>", "spec": "present"}]
            else:
                diffs = diff_specs(expanded[spec_id], actual)
            identical = not diffs
            if identical:
                report["identical"] += 1
                family_report["identical"] += 1
            else:
                family_report["diffs"][spec_id] = diffs
            report["specs"][spec_id] = {
                "family": family_id,
                "identical": identical,
                "diffs": diffs,
            }
        report["families"][family_id] = family_report
    for spec_id in sorted(set(specs) - seen):
        report["unmapped"].append(spec_id)
        report["total"] += 1
        diffs = [{"field": "<family membership>", "rebuilt": "<not in config>", "spec": "present"}]
        report["specs"][spec_id] = {"family": None, "identical": False, "diffs": diffs}
    return report


def dump_spec_yaml(spec: dict[str, Any]) -> str:
    """Serialize one expanded spec as YAML text."""
    return yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, width=120)


def _value_sort_key(value: Any) -> tuple[int, Any]:
    if value is None:
        return (4, "")
    if isinstance(value, bool):
        return (0, int(value))
    if isinstance(value, (int, float)):
        return (1, float(value))
    if isinstance(value, str):
        return (2, value)
    return (3, _canonical(value))


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _family_variables(
    members: list[str],
    member_vars: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    names = sorted({name for values in member_vars.values() for name in values})
    variables: list[dict[str, Any]] = []
    stats = {
        "variable_entries": 0,
        "numeric_variables": 0,
        "free_variables": 0,
        "numeric_free_variables": 0,
    }
    for name in names:
        member_map = {spec_id: member_vars[spec_id].get(name) for spec_id in members}
        distinct: dict[str, Any] = {}
        for value in member_map.values():
            distinct.setdefault(_canonical(value), value)
        values = sorted(distinct.values(), key=_value_sort_key)
        non_null = [value for value in values if value is not None]
        numeric = bool(non_null) and all(_is_number(value) for value in non_null)
        counts = Counter(_canonical(value) for value in member_map.values() if value is not None)
        if counts:
            best_count = max(counts.values())
            best_keys = [key for key, count in counts.items() if count == best_count]
            best_key = sorted(best_keys, key=lambda key: _value_sort_key(distinct[key]))[0]
            default = distinct[best_key]
        else:
            default = None
        variable: dict[str, Any] = {
            "name": name,
            "default": default,
            "values": values,
        }
        if numeric:
            variable["range"] = [min(non_null), max(non_null)]
            stats["numeric_variables"] += 1
        variable["members"] = member_map
        variables.append(variable)
        stats["variable_entries"] += 1
        if len(values) > 1:
            stats["free_variables"] += 1
            if numeric:
                stats["numeric_free_variables"] += 1
    return variables, stats


def build_families(
    root: Path | str | None = None,
    *,
    specs: dict[str, dict[str, Any]] | None = None,
    cards: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Derive the strategy family config from specs and rule cards."""
    base = Path(root) if root is not None else DEFAULT_ROOT
    if specs is None:
        specs = load_specs(base)
    if cards is None:
        cards = load_cards(base)

    groups: dict[str, list[str]] = defaultdict(list)
    shapes: dict[str, dict[str, Any]] = {}
    for spec_id in sorted(specs):
        shape = spec_shape(specs[spec_id])
        key = shape_key(shape)
        groups[key].append(spec_id)
        shapes.setdefault(key, shape)

    families: list[dict[str, Any]] = []
    used_ids: set[str] = set()
    total_status = Counter()
    totals = {
        "variable_entries": 0,
        "numeric_variables": 0,
        "free_variables": 0,
        "numeric_free_variables": 0,
    }
    for key in sorted(groups, key=lambda item: (-len(groups[item]), item)):
        shape = shapes[key]
        member_ids = sorted(groups[key])
        family_kind = shape["kind"]
        fid = family_id(shape)
        if fid in used_ids:
            digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
            fid = f"{fid}-{digest}"
        if fid in used_ids:
            raise ValueError(f"family id collision for {fid}")
        used_ids.add(fid)
        blocked = family_kind == "blocked"
        member_vars = {
            spec_id: spec_variables(specs[spec_id], cards.get(spec_id), blocked=blocked)
            for spec_id in member_ids
        }
        variables, stats = _family_variables(member_ids, member_vars)
        if blocked:
            for variable in variables:
                field_key = BLOCKED_VAR_FIELDS[variable["name"]]
                states: dict[str, str] = {}
                for spec_id in member_ids:
                    raw_spec = specs[spec_id]
                    if field_key not in raw_spec:
                        states[spec_id] = "absent"
                    elif raw_spec[field_key] is None:
                        states[spec_id] = "null"
                if states:
                    variable["field_states"] = states
        skeletons = {
            spec_id: spec_fixed_skeleton(specs[spec_id], blocked=blocked) for spec_id in member_ids
        }
        fixed, member_fixed = _family_fixed_fields(member_ids, skeletons)
        status_counts = {key_name: 0 for key_name in STATUS_KEYS}
        for spec_id in member_ids:
            raw_status = str(specs[spec_id].get("status"))
            mapped = STATUS_MAP.get(raw_status)
            if mapped is None:
                raise ValueError(f"unknown spec status {raw_status!r} on {spec_id}")
            status_counts[mapped] += 1
            total_status[mapped] += 1
        for key_name, value in stats.items():
            totals[key_name] += value
        families.append(
            {
                "id": fid,
                "kind": family_kind,
                "name": family_name(shape),
                "rule": family_rule(shape),
                "shape": shape,
                "members": member_ids,
                "status_counts": status_counts,
                "fixed": fixed,
                "member_fixed": member_fixed,
                "variables": variables,
            }
        )

    families.sort(key=lambda fam: (0 if fam["kind"] == "rule" else 1, -len(fam["members"]), fam["id"]))
    name_counts = Counter(fam["name"] for fam in families)
    for fam in families:
        if name_counts[fam["name"]] > 1 and fam["kind"] == "rule":
            fam["name"] = (
                f"{fam['name']} — {_label(fam['shape']['stop'])} / {_label(fam['shape']['target'])}"
            )

    counts = {
        "specs": len(specs),
        "done": total_status["done"],
        "no_signal": total_status["no_signal"],
        "blocked": total_status["blocked"],
        "families": len(families),
        "rule_families": sum(1 for fam in families if fam["kind"] == "rule"),
        "blocked_families": sum(1 for fam in families if fam["kind"] == "blocked"),
        "rule_cards_read": len(cards),
        "rule_cards_matched": sum(1 for card_id in cards if card_id in specs),
        **totals,
    }
    return {"schema": SCHEMA, "counts": counts, "families": families}


def dump_config(config: dict[str, Any]) -> str:
    """Serialize the family config with a fixed header and stable ordering."""
    header = (
        "# Strategy families generated by scripts/build_strategy_families.py from specs/*.yaml\n"
        "# and docs/strategies/*.md. Variables hold the changeable numbers; fixed and\n"
        "# member_fixed hold non-variable spec fields. Refresh with the script after spec changes.\n"
    )
    body = yaml.safe_dump(config, sort_keys=False, allow_unicode=True, width=120)
    return header + body


def _format_value(value: Any) -> str:
    if value is None:
        return "not set"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return str(value).replace("|", "\\|")


def _format_values(values: list[Any]) -> str:
    return ", ".join(_format_value(value) for value in values)


def _varying_text(variables: list[dict[str, Any]]) -> str:
    differing = [var for var in variables if len(var["values"]) > 1]
    if not differing:
        return "none (all fixed defaults)"
    return "; ".join(f"`{var['name']}` ({_format_values(var['values'])})" for var in differing)


def _roundtrip_counts(roundtrip: dict[str, Any], family: dict[str, Any]) -> str:
    family_report = roundtrip.get("families", {}).get(family["id"], {})
    identical = family_report.get("identical", 0)
    total = family_report.get("total", len(family.get("members", [])))
    return f"{identical}/{total}"


def render_markdown(
    config: dict[str, Any],
    roundtrip: dict[str, Any] | None = None,
) -> str:
    """Render docs/strategy-families.md from the family config."""
    if roundtrip is None:
        roundtrip = check_roundtrip(None, config=config)
    counts = config["counts"]
    lines = [
        "# Strategy families",
        "",
        "This page groups every spec in `specs/` into strategy families by rule shape. Text is generated by `scripts/build_strategy_families.py` from `specs/*.yaml` and the rule cards in `docs/strategies/`; the machine-readable config is `config/strategy_families.yaml`. Do not edit this page by hand.",
        "",
        f"Snapshot: **{counts['specs']} specs** = **{counts['done']} done**, **{counts['no_signal']} no signal**, **{counts['blocked']} blocked**. The {counts['rule_cards_read']} stored rule cards were read; {counts['rule_cards_matched']} match a spec id.",
        "",
        "## How families are formed",
        "",
        "- A rule family is one distinct executable rule shape: entry signal (first entry block), filters (the other entry blocks), exit signal, stop, target, timeframe and direction. The numbers and value choices inside that shape are the family's variables.",
        f"- **{counts['rule_families']} rule families** cover the {counts['done'] + counts['no_signal']} executable specs (done or no signal).",
        f"- **{counts['blocked_families']} blocked families** cover the {counts['blocked']} blocked specs. Blocked specs store no executable entry, exit, stop or target blocks (a placeholder entry block on a few blocked specs is ignored), so they group by the blocker that stops them (`rule`, `data`, `indicator`, `both`), not by a rule shape.",
        "- Each variable has a `default` (the value used by most members; ties go to the first value in sorted order), the `values` seen across the family, a numeric `range` when all set values are numbers, and a `members` map from spec id to its value (`not set` means the spec leaves that field out).",
        "- Non-variable fields are stored in each family entry as fixed values: `fixed` holds values shared by all members, and `member_fixed` holds per-member values (claim id, creator, title, source, notes, basis text, costs, sizing and other free text or metadata). These are not variables and are not counted as free numbers. For blocked families, `field_states` records members whose `asset`, `timeframe` or `side` field is absent or null, so expansion restores the exact spec field.",
        "- A **free variable** (the free number in the headline) is a variable whose `values` list has more than one value across the family members. Fixed defaults are not free. Free variables can be numbers or value choices such as asset, entry timing, relation, date rule, direction or indicator method.",
        "",
        "## How to change a number",
        "",
        "1. Preview one change with `.venv/bin/python scripts/build_strategy_families.py --set FAMILY_ID VAR=VALUE`. It prints the rebuilt spec for the first member of the family (add `--member SPEC_ID` for another member) with the new value; the value is parsed as YAML. It writes no files and runs no backtest.",
        "2. Print a whole family with the values stored in `config/strategy_families.yaml`: `.venv/bin/python scripts/build_strategy_families.py --expand FAMILY_ID` (add `--member SPEC_ID` for one member). Edit a variable value in the family entry of the config, or use `--set`, to change the printed spec.",
        "3. Check that every rebuilt spec matches `specs/`: `.venv/bin/python scripts/build_strategy_families.py --check-roundtrip`. It reports each spec and every field that differs.",
        "4. What happens next: these commands only rebuild specs in memory. They write no file in `specs/` and run no backtest. A saved change needs a normal spec edit and backtest through the project pipeline. The config and this page are generated from `specs/`; running `scripts/build_strategy_families.py` again replaces hand edits in the config with the current spec values.",
        "",
        "## Rule families",
        "",
        "| Family id | Name | Members | Done | No signal | Blocked | Roundtrip | Variables that differ |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    rule_families = sorted(
        (fam for fam in config["families"] if fam["kind"] == "rule"),
        key=lambda fam: (-len(fam["members"]), fam["id"]),
    )
    for fam in rule_families:
        status = fam["status_counts"]
        lines.append(
            f"| `{fam['id']}` | {fam['name']} | {len(fam['members'])} | {status['done']} | "
            f"{status['no_signal']} | {status['blocked']} | {_roundtrip_counts(roundtrip, fam)} | "
            f"{_varying_text(fam['variables'])} |"
        )
    lines += [
        "",
        "## Blocked families",
        "",
        "| Family id | Name | Members | Done | No signal | Blocked | Roundtrip | Variables that differ |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    blocked_families = sorted(
        (fam for fam in config["families"] if fam["kind"] == "blocked"),
        key=lambda fam: (-len(fam["members"]), fam["id"]),
    )
    for fam in blocked_families:
        status = fam["status_counts"]
        lines.append(
            f"| `{fam['id']}` | {fam['name']} | {len(fam['members'])} | {status['done']} | "
            f"{status['no_signal']} | {status['blocked']} | {_roundtrip_counts(roundtrip, fam)} | "
            f"{_varying_text(fam['variables'])} |"
        )
    total_rt = roundtrip.get("total", 0)
    identical_rt = roundtrip.get("identical", 0)
    differing = [
        spec_id for spec_id, item in roundtrip.get("specs", {}).items() if not item.get("identical")
    ]
    lines += ["", "## Roundtrip result", ""]
    lines.append(
        "`--check-roundtrip` rebuilds every spec from its family entry and compares the parsed YAML "
        f"with the real file in `specs/`: **{identical_rt} of {total_rt} specs rebuild identical** "
        f"across {len(roundtrip.get('families', {}))} families; {total_rt - identical_rt} differ. "
        "Per-family counts are in the Roundtrip column of the two tables above."
    )
    if differing:
        lines.append("")
        lines.append(
            "Specs that do not rebuild identical: " + ", ".join(f"`{spec_id}`" for spec_id in sorted(differing))
            + ". Run `--check-roundtrip` for the exact fields that differ for each spec."
        )
    else:
        lines.append("")
        lines.append(
            f"No spec fails to rebuild: 0 of {counts['specs']} specs differ. The fixed values in each family entry "
            "carry all non-variable fields, so no spec is left out and no spec behaviour is changed to make the check pass."
        )
    lines += [
        "",
        "## Counts",
        "",
        f"- Member counts add up: {counts['rule_families']} rule families + {counts['blocked_families']} blocked families = **{counts['families']} families** and **{counts['specs']} specs** (done {counts['done']} + no signal {counts['no_signal']} + blocked {counts['blocked']}).",
        f"- Variable entries: **{counts['variable_entries']}** in the config; **{counts['free_variables']}** are free variables that differ across their family members (**{counts['numeric_free_variables']}** of them are numeric values).",
        "",
        f"**{counts['specs']} specs are really {counts['families']} families, with {counts['free_variables']} free numbers.**",
        "",
    ]
    return "\n".join(lines)


def build_outputs(root: Path | str | None = None) -> tuple[dict[str, Any], str, str]:
    """Build config and return (config, config_yaml, doc_markdown)."""
    config = build_families(root)
    roundtrip = check_roundtrip(root, config=config)
    return config, dump_config(config), render_markdown(config, roundtrip=roundtrip)


def write_outputs(root: Path | str | None = None) -> dict[str, Any]:
    """Build and write config/strategy_families.yaml and docs/strategy-families.md."""
    base = Path(root) if root is not None else DEFAULT_ROOT
    config, config_text, doc_text = build_outputs(base)
    config_path = base / CONFIG_RELATIVE_PATH
    doc_path = base / DOC_RELATIVE_PATH
    config_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(config_text, encoding="utf-8")
    doc_path.write_text(doc_text, encoding="utf-8")
    return config
