"""Find and parse written rule cards for the claims batch runner.

A written rule card is ``docs/strategies/<claim_id>.md`` (16 lowercase hex
claim id) with a ``## Rule detail`` section in the rule-card format rendered
by ``src/site/rule_cards.py``. The batch runner reads cards only; it never
writes them.

The card is parsed back into the existing spec fields and validated with
``backtest.spec.validate_spec``. A complete card becomes a ready spec. An
incomplete card becomes a blocked spec with a clear reason. No threshold,
cap, cost or band value is invented here.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backtest.costs import fee_rate_from_cost_bps_side
from backtest.defaults import CURRENT_COST_BPS_SIDE
from backtest.instruments import (
    STOCK_LABEL_FUTURES_ROOTS,
    contract_symbol_for,
    default_costs_for_asset,
)
from backtest.spec import ALLOWED_RULE_SOURCES, ALLOWED_VENUES, SpecError, validate_spec

CLAIM_ID_RE = re.compile(r"^[0-9a-f]{16}$")
CARDS_DIR_REL = "docs/strategies"

_RULE_FIELDS = ("Asset", "Timeframe", "Side", "Venue", "Entry timing", "Rule source")
_RULE_BLOCK_FIELDS = ("Entry", "Stop", "Target", "Exit")
_FIELD_RE = re.compile(
    r"^- \*\*(Asset|Timeframe|Side|Venue|Entry timing|Rule source|Entry|Stop|Target|Exit):\*\*\s*(.*)$"
)
_SUBBULLET_RE = re.compile(r"^\s{2,}-\s+(.*)$")
_BASIS_SPLIT_RE = re.compile(r"(?:^|\s+)(?:[—–]\s*basis:|-\s+basis:)\s*", re.I)
_NONE_RE = re.compile(r"^none(?:\b|\s|[—–-])", re.I)
_DEFAULT_RE = re.compile(r"^- `([^`=]+?)\s*=\s*([^`]*?)`\s+[—–-]\s+")
_MAKE_SPECS_MODULE: Any | None = None


@dataclass
class RuleCard:
    """One parsed written rule card."""

    claim_id: str
    path: Path
    sha256: str = ""
    has_rule_detail: bool = False
    channel: str | None = None
    asset: str | None = None
    timeframe: str | None = None
    side: str | None = None
    venue: str | None = None
    entry_timing: str | None = None
    rule_source: str | None = None
    blocked_reason: str | None = None
    entry: list[dict[str, Any]] = field(default_factory=list)
    exit: list[dict[str, Any]] = field(default_factory=list)
    stop: dict[str, Any] | None = None
    target: dict[str, Any] | None = None
    defaults: dict[str, Any] = field(default_factory=dict)
    interpretation: str | None = None
    errors: list[str] = field(default_factory=list)

    def missing_fields(self) -> list[str]:
        """Return the rule fields that a complete card must state."""
        missing: list[str] = []
        if not self.has_rule_detail:
            missing.append("Rule detail section")
        if not self.asset:
            missing.append("Asset")
        if not self.timeframe:
            missing.append("Timeframe")
        if not self.side:
            missing.append("Side")
        if not self.entry:
            missing.append("Entry")
        if self.stop is None:
            missing.append("Stop")
        if self.target is None:
            missing.append("Target")
        return missing


def discover_card_paths(root: str | Path = ".") -> list[Path]:
    """Return ``docs/strategies/<16hex>.md`` paths sorted by claim id."""
    cards_dir = Path(root) / CARDS_DIR_REL
    if not cards_dir.is_dir():
        return []
    paths = [
        path
        for path in cards_dir.glob("*.md")
        if path.is_file() and CLAIM_ID_RE.match(path.stem)
    ]
    return sorted(paths, key=lambda path: path.stem)


def card_rel_path(claim_id: str) -> str:
    return f"{CARDS_DIR_REL}/{claim_id}.md"


def load_rule_card(path: str | Path) -> RuleCard:
    path = Path(path)
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    return parse_rule_card(text, claim_id=path.stem, path=path, sha256=hashlib.sha256(raw).hexdigest())


def parse_rule_card(
    text: str,
    *,
    claim_id: str = "",
    path: Path | None = None,
    sha256: str = "",
) -> RuleCard:
    """Parse one rule-card Markdown document into spec blocks and fields."""
    card = RuleCard(claim_id=claim_id, path=path or Path(card_rel_path(claim_id)), sha256=sha256)
    lines = text.splitlines()

    channel_match = re.search(r"^- \*\*Channel:\*\*\s*(.+?)\s*$", text, re.M)
    if channel_match:
        card.channel = _one_line(channel_match.group(1))

    section = _section_bounds(lines, "Rule detail")
    if section is None:
        return card
    card.has_rule_detail = True
    start, end = section
    blocked_match = re.search(
        r"^- \*\*(?:Blocked|Blocked reason):\*\*\s*(.+?)\s*$",
        "\n".join(lines[start:end]),
        re.M,
    )
    if blocked_match:
        card.blocked_reason = _one_line(blocked_match.group(1))
    index = start
    while index < end:
        line = lines[index]
        match = _FIELD_RE.match(line)
        if match:
            key, rest = match.group(1), match.group(2).strip()
            if key in _RULE_FIELDS:
                value = _clean_value(rest)
                if key == "Asset":
                    card.asset = value or None
                elif key == "Timeframe":
                    card.timeframe = value or None
                elif key == "Side":
                    card.side = value or None
                elif key == "Venue":
                    card.venue = value or None
                elif key == "Entry timing":
                    card.entry_timing = value or None
                elif key == "Rule source":
                    card.rule_source = value or None
                index += 1
                continue
            if key in _RULE_BLOCK_FIELDS:
                items: list[str] = []
                if rest:
                    items.append(rest)
                next_index = index + 1
                while next_index < end:
                    sub = _SUBBULLET_RE.match(lines[next_index])
                    if not sub:
                        break
                    items.append(sub.group(1).strip())
                    next_index += 1
                _apply_block_items(card, key, items)
                index = next_index
                continue
        index += 1

    ambiguity = _section_bounds(lines, "Ambiguity")
    if ambiguity is not None:
        start, end = ambiguity
        if "interpretation: default" in "\n".join(lines[start:end]):
            card.interpretation = "default"
        for line in lines[start:end]:
            match = _DEFAULT_RE.match(line.strip())
            if not match:
                continue
            key = match.group(1).strip()
            raw_value = match.group(2).strip()
            if not key or key in card.defaults:
                continue
            try:
                card.defaults[key] = _parse_default_value(raw_value)
            except ValueError:
                card.defaults[key] = raw_value
        if card.interpretation != "default" and card.defaults:
            card.interpretation = "default"
    return card


def _section_bounds(lines: list[str], title: str) -> tuple[int, int] | None:
    start = None
    for index, line in enumerate(lines):
        if re.match(rf"^##\s+{re.escape(title)}\s*$", line):
            start = index
            break
    if start is None:
        return None
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    return start + 1, end


def _apply_block_items(card: RuleCard, key: str, items: list[str]) -> None:
    if not items:
        card.errors.append(f"{key} line is empty")
        return
    blocks: list[dict[str, Any]] = []
    for item in items:
        text = item.strip()
        if not text:
            card.errors.append(f"{key} line is empty")
            continue
        if _NONE_RE.match(text):
            if key == "Exit":
                continue
            if key == "Target":
                basis = _none_basis(text)
                card.target = {"block": "none", "basis": basis}
                continue
            card.errors.append(f"{key} is 'none' (a {key.lower()} rule is required)")
            continue
        try:
            block = _parse_block_item(text)
        except ValueError as exc:
            card.errors.append(f"{key}: {exc}")
            continue
        blocks.append(block)
    if key == "Entry":
        card.entry = blocks
        return
    if key == "Exit":
        card.exit = blocks
        return
    if not blocks:
        return
    if len(blocks) > 1:
        card.errors.append(f"{key} has more than one block")
        return
    if key == "Stop":
        card.stop = blocks[0]
    elif key == "Target":
        card.target = blocks[0]


def _none_basis(text: str) -> str:
    parts = re.split(r"\s+[—–-]\s+", text, maxsplit=1)
    if len(parts) == 2 and parts[1].strip():
        return _one_line(parts[1])
    return "No separate price target stated in the rule card."


def _parse_block_item(text: str) -> dict[str, Any]:
    item = text.strip()
    if not item.startswith("`"):
        raise ValueError(f"block entry must start with a backticked block name: {item[:60]!r}")
    end = item.find("`", 1)
    if end < 0:
        raise ValueError("block name has no closing backtick")
    name = item[1:end].strip()
    if not name:
        raise ValueError("block name is empty")
    rest = item[end + 1 :].strip()
    basis = ""
    parts = _BASIS_SPLIT_RE.split(rest, maxsplit=1)
    if len(parts) == 2:
        rest = parts[0].strip()
        basis = _one_line(parts[1])
    block: dict[str, Any] = {"block": name}
    if rest.startswith("("):
        close = _matching_paren(rest, 0)
        if close < 0:
            raise ValueError("block parameters have no closing parenthesis")
        _parse_params(rest[1:close], block)
        trailing = rest[close + 1 :].strip()
        if trailing:
            raise ValueError(f"unexpected text after block parameters: {trailing[:60]!r}")
    elif rest:
        raise ValueError(f"unexpected text after block name: {rest[:60]!r}")
    if basis:
        block["basis"] = basis
    return block


def _matching_paren(text: str, start: int) -> int:
    depth = 0
    quote: str | None = None
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in "\"'":
            quote = char
            continue
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            if depth == 0:
                return index if char == ")" else -1
            if depth < 0:
                return -1
    return -1


def _split_top_level(text: str, separator: str = ",") -> list[str]:
    parts: list[str] = []
    depth = 0
    quote: str | None = None
    escaped = False
    start = 0
    for index, char in enumerate(text):
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in "\"'":
            quote = char
            continue
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == separator and depth == 0:
            parts.append(text[start:index])
            start = index + 1
    parts.append(text[start:])
    return parts


def _parse_params(text: str, block: dict[str, Any]) -> None:
    if not text.strip():
        return
    for part in _split_top_level(text):
        token = part.strip()
        if not token:
            continue
        if "=" not in token:
            raise ValueError(f"parameter {token[:60]!r} is not key=value")
        key, raw_value = token.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError("parameter key is empty")
        block[key] = _parse_scalar(raw_value.strip())


def _parse_default_value(raw: str) -> Any:
    text = raw.strip()
    if "," in text and not text.startswith(("[", "{")):
        parts = [part.strip() for part in text.split(",") if part.strip()]
        try:
            values = [_parse_scalar(part) for part in parts]
        except ValueError:
            values = []
        if len(parts) >= 2 and all(
            isinstance(value, (int, float)) and not isinstance(value, bool) for value in values
        ):
            return values
    return _parse_scalar(text)


def _parse_scalar(raw: str) -> Any:
    text = raw.strip()
    if text == "true":
        return True
    if text == "false":
        return False
    if text == "none":
        return None
    if text[:1] in ("[", "{"):
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid JSON parameter value {text[:60]!r}") from exc
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?(?:\d+\.\d*|\d*\.\d+)(?:[eE][+-]?\d+)?", text):
        return float(text)
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        try:
            return ast.literal_eval(text)
        except (ValueError, SyntaxError):
            return text
    return text


def _one_line(value: Any) -> str:
    return " ".join(str(value or "").split())


def _clean_value(value: str) -> str:
    text = _one_line(value)
    if len(text) >= 2 and text[0] == text[-1] == "`":
        text = text[1:-1].strip()
    return text


def _make_specs_module() -> Any:
    global _MAKE_SPECS_MODULE
    if _MAKE_SPECS_MODULE is None:
        path = Path(__file__).resolve().parents[2] / "scripts" / "backtest" / "make_specs.py"
        spec = importlib.util.spec_from_file_location("incremental_batch_make_specs", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Cannot load spec generator at {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _MAKE_SPECS_MODULE = module
    return _MAKE_SPECS_MODULE


def yaml_text(spec: dict[str, Any]) -> str:
    """Serialize a spec with the existing spec generator's YAML writer."""
    return str(_make_specs_module().yaml_text(spec))


def _base_spec(card: RuleCard, claim: dict[str, Any]) -> dict[str, Any]:
    channel = str(claim.get("channel") or "").strip() or card.channel or "unknown"
    spec: dict[str, Any] = {
        "claim_id": card.claim_id,
        "channel": channel,
        "title": str(claim.get("title") or ""),
        "source_url": claim.get("source_url"),
        "source_type": claim.get("source_type"),
        "published_at": claim.get("published_at"),
    }
    return spec


def _rule_source(card: RuleCard) -> str:
    value = str(card.rule_source or "mixed").strip()
    return value if value in ALLOWED_RULE_SOURCES else "mixed"


def _blocked_spec(
    card: RuleCard,
    claim: dict[str, Any],
    reason: str,
    *,
    blocker: str = "rule",
    needed_data: list[str] | None = None,
) -> dict[str, Any]:
    spec = _base_spec(card, claim)
    spec.update(
        {
            "status": "blocked",
            "rule_source": _rule_source(card),
            "blocker": blocker,
            "blocked_reason": _one_line(reason) or "Rule card is incomplete.",
        }
    )
    if card.asset:
        spec["asset"] = card.asset
    if card.timeframe:
        spec["timeframe"] = card.timeframe
    if needed_data:
        spec["needed_data"] = list(needed_data)
    spec["notes"] = [
        f"Blocked by the claims batch runner from rule card {card_rel_path(card.claim_id)}."
    ]
    return validate_spec(spec)


def _resolve_card_venue(
    card: RuleCard,
    root: Path,
    module: Any,
) -> tuple[str, str, str, str] | None:
    """Resolve a multi-asset pair card (for example ``SPY/TLT``) from its venue."""
    venue = _one_line(card.venue)
    if venue not in ALLOWED_VENUES:
        return None
    timeframe = module.TIMEFRAME_MAP.get(_one_line(card.timeframe).lower())
    asset = _one_line(card.asset).upper()
    if not timeframe or not asset:
        return None
    if venue == "yahoo" and timeframe in ("1d", "weekly", "monthly"):
        tickers = [part.strip() for part in asset.split("/") if part.strip()]
        if not tickers:
            return None

        def _stored(ticker: str) -> str:
            if ticker in ("GOLD", "XAU"):
                return "GLD"
            if ticker in STOCK_LABEL_FUTURES_ROOTS:
                return contract_symbol_for(ticker) or ticker
            return ticker

        stored_tickers = [_stored(ticker) for ticker in tickers]
        for stored in stored_tickers:
            path = root / "data" / "daily" / f"ticker={stored}" / "part.parquet"
            if not path.is_file():
                return None
        stored_asset = "/".join(stored_tickers) if len(stored_tickers) > 1 else stored_tickers[0]
        return stored_asset, venue, timeframe, "1900-01-01T00:00:00Z"
    return None


def build_spec_from_card(
    card: RuleCard,
    claim: dict[str, Any],
    *,
    root: str | Path = ".",
) -> tuple[dict[str, Any], str | None]:
    """Return ``(validated spec, blocked_reason)``; reason is None when ready."""
    root = Path(root)
    if card.blocked_reason:
        reason = _one_line(card.blocked_reason) or "Rule card marks the claim blocked."
        return _blocked_spec(card, claim, reason), reason
    missing = card.missing_fields()
    if missing or card.errors:
        parts: list[str] = []
        if missing:
            parts.append("missing " + ", ".join(missing))
        if card.errors:
            parts.append("; ".join(card.errors[:3]))
        reason = "Rule card is incomplete: " + "; ".join(parts) + "."
        return _blocked_spec(card, claim, reason), reason

    assert card.stop is not None and card.target is not None
    module = _make_specs_module()
    try:
        asset, venue, timeframe, data_start = module._resolve_market(
            card.asset, card.timeframe, root
        )
    except module.SpecBlock as exc:
        resolved = _resolve_card_venue(card, root, module)
        if resolved is None:
            reason = _one_line(exc.reason)
            return (
                _blocked_spec(
                    card,
                    claim,
                    reason,
                    blocker=str(exc.blocker or "rule"),
                    needed_data=list(exc.needed_data) if exc.needed_data else None,
                ),
                reason,
            )
        asset, venue, timeframe, data_start = resolved

    fallback_basis = f"Rule card {card_rel_path(card.claim_id)}."
    entry_blocks = [dict(block) for block in card.entry]
    exit_blocks = [dict(block) for block in card.exit]
    stop_block = dict(card.stop)
    target_block = dict(card.target)
    for block in [*entry_blocks, *exit_blocks, stop_block, target_block]:
        if not _one_line(block.get("basis")):
            block["basis"] = fallback_basis

    spec = _base_spec(card, claim)
    spec.update(
        {
            "status": "ready",
            "rule_source": _rule_source(card),
            "asset": asset,
            "venue": venue,
            "timeframe": timeframe,
            "data": {"start": data_start, "end": None},
            "side": _one_line(card.side).lower(),
            "entry_timing": _one_line(card.entry_timing) or "next_open",
            "entry": entry_blocks,
            "exit": exit_blocks,
            "stop": stop_block,
            "target": target_block,
            "sizing": {
                "mode": "fixed_risk",
                "risk_pct": 1.0,
                "initial_equity": 10000.0,
                "leverage_mode": "spot_1x" if venue == "binance_btc" else "no_leverage",
                "max_leverage": 1.0,
            },
            "costs": {
                "fee_rate": fee_rate_from_cost_bps_side(CURRENT_COST_BPS_SIDE),
                "slippage_ticks": 1,
                **default_costs_for_asset(asset),
            },
            "notes": [
                f"Built by the claims batch runner from rule card {card_rel_path(card.claim_id)}."
            ],
        }
    )
    if card.interpretation == "default" and card.defaults:
        spec["interpretation"] = "default"
        spec["defaults"] = dict(card.defaults)
    try:
        validated = validate_spec(spec)
    except SpecError as exc:
        reason = f"Rule card is incomplete: {exc}"
        return _blocked_spec(card, claim, reason), reason
    return validated, None
