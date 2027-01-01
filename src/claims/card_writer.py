"""Write one rule card per stored claim, using the claim record only.

The generator reads ``data/claims/index.jsonl`` and the full per-claim JSON
files under ``data/claims/<channel_slug>/<claim_id>.json``. It never calls a
model, an API or the network, and it never fills a missing rule value with a
default. Missing values are written as missing, with one short line saying
what the creator did not state.

A claim that already has a backtest spec/result keeps that stored result on its
card. Every other card says ``not yet run`` for both 5 bp and 2 bp. Existing
cards are updated at the same ``docs/strategies/<claim_id>.md`` path; extra
``## Notes`` (or other non-standard) sections are preserved.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

CARD_ID_RE = re.compile(r"^[0-9a-f]{16}$")
CARD_SECTIONS = {"rule detail", "costs and results", "ambiguity", "data and links"}
CORE_FIELDS = ("asset", "timeframe", "direction", "entry", "exit", "stop")
DISPLAY_FIELDS = ("asset", "timeframe", "direction", "entry", "exit", "stop", "target", "size", "costs")
MISSING_TEXT = {
    "asset": "an asset or ticker",
    "timeframe": "a timeframe",
    "direction": "a direction (long or short)",
    "entry": "an entry rule",
    "exit": "an exit rule",
    "stop": "a stop or invalidation level",
    "target": "a target",
    "size": "position size or risk per trade",
    "costs": "costs",
}
FIELD_LABELS = {
    "asset": "Asset",
    "timeframe": "Timeframe",
    "direction": "Side",
    "entry": "Entry",
    "exit": "Exit",
    "stop": "Stop",
    "target": "Target",
    "size": "Size",
    "costs": "Costs",
}


def _one_line(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return bool(value)
    return True


def _text_value(value: Any) -> str | None:
    """Return a one-line display value from a claim field, without inventing one."""
    if not _has_value(value):
        return None
    if isinstance(value, str):
        return _one_line(value) or None
    if isinstance(value, dict):
        text = value.get("text")
        if isinstance(text, str) and text.strip():
            return _one_line(text)
        if "block" in value:
            bits = [str(value["block"])]
            for key in sorted(k for k in value if k not in {"block", "basis"}):
                item = value[key]
                if item is not None:
                    bits.append(f"{key}={json.dumps(item, ensure_ascii=False) if isinstance(item, (list, dict)) else item}")
            basis = value.get("basis")
            if basis:
                bits.append(str(basis))
            return _one_line("; ".join(bits))
        return _one_line(json.dumps(value, ensure_ascii=False, sort_keys=True))
    if isinstance(value, list):
        parts = []
        for item in value:
            text = _text_value(item)
            if text and text not in parts:
                parts.append(text)
        return " / ".join(parts) if parts else None
    return _one_line(value) or None


def _load_card_renderer():
    path = Path(__file__).resolve().parents[1] / "site" / "rule_cards.py"
    spec = importlib.util.spec_from_file_location("_claim_card_rule_cards", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load rule-card renderer at {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_RULE_CARDS = None


def _rule_cards():
    global _RULE_CARDS
    if _RULE_CARDS is None:
        _RULE_CARDS = _load_card_renderer()
    return _RULE_CARDS


def _claim_path(root: Path, row: dict[str, Any]) -> Path | None:
    claim_id = str(row.get("claim_id") or "")
    slug = str(row.get("channel_slug") or "")
    if slug and claim_id:
        path = root / "data" / "claims" / slug / f"{claim_id}.json"
        if path.is_file():
            return path
    if claim_id:
        matches = sorted((root / "data" / "claims").glob(f"*/{claim_id}.json"))
        if matches:
            return matches[0]
    return None


def load_claims(root: str | Path) -> list[dict[str, Any]]:
    root_path = Path(root)
    index_path = root_path / "data" / "claims" / "index.jsonl"
    if not index_path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in index_path.read_text(encoding="utf-8").splitlines():
        text = line.strip()
        if not text:
            continue
        try:
            row = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict) or not row.get("claim_id"):
            continue
        record = dict(row)
        path = _claim_path(root_path, row)
        if path is not None:
            try:
                full = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                full = None
            if isinstance(full, dict):
                for key, value in full.items():
                    if value is not None or key not in record:
                        record[key] = value
                record["channel_slug"] = row.get("channel_slug") or slug_from_path(root_path, path)
        rows.append(record)
    return rows


def slug_from_path(root: Path, path: Path) -> str:
    try:
        rel = path.relative_to(root / "data" / "claims")
        return rel.parts[0] if len(rel.parts) > 1 else ""
    except ValueError:
        return ""


def claim_fields(claim: dict[str, Any]) -> dict[str, str | None]:
    """Extract display values from one claim record. No value is inferred."""
    rules = claim.get("rules_normalised")
    rules = rules if isinstance(rules, dict) else {}
    assets = claim.get("assets")
    asset: str | None = None
    if isinstance(assets, list):
        names = [_one_line(item) for item in assets if _one_line(item)]
        if names:
            asset = ", ".join(names)
    if not asset:
        asset = _text_value(rules.get("asset"))
    entry = _text_value(claim.get("entry_rule"))
    if not entry:
        entry = _text_value(rules.get("entry_blocks"))
    costs = claim.get("costs_mentioned")
    costs_text = (
        "mentioned in the claim text (the claim record stores a boolean only, not a cost amount)"
        if costs is True
        else None
    )
    return {
        "asset": asset,
        "timeframe": _text_value(claim.get("timeframe")) or _text_value(rules.get("timeframe")),
        "direction": _text_value(claim.get("direction")) or _text_value(rules.get("direction")),
        "entry": entry,
        "exit": _text_value(claim.get("exit_rule")),
        "stop": _text_value(claim.get("stop_rule")) or _text_value(rules.get("stop_rule")),
        "target": _text_value(claim.get("target_rule")) or _text_value(rules.get("target_rule")),
        "size": _text_value(claim.get("risk_rule")),
        "costs": costs_text,
        "filters": _text_value(claim.get("filters")),
        "regime": _text_value(claim.get("regime")),
    }


def missing_fields(fields: dict[str, str | None]) -> list[str]:
    return [name for name in DISPLAY_FIELDS if not fields.get(name)]


def missing_core_fields(fields: dict[str, str | None]) -> list[str]:
    return [name for name in CORE_FIELDS if not fields.get(name)]


def missing_line(name: str) -> str:
    return f"missing — creator did not state {MISSING_TEXT[name]}."


def _as_text(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def _format_date(published: Any) -> str:
    if published in (None, ""):
        return "date not recorded in stored metadata"
    return _one_line(published)


def _rule_summary(claim: dict[str, Any], fields: dict[str, str | None], missing: list[str]) -> str:
    if not missing:
        prefix = " ".join(
            part
            for part in (
                str(fields.get("direction") or "").capitalize(),
                str(fields.get("asset") or ""),
                str(fields.get("timeframe") or ""),
            )
            if part
        )
        bits = []
        for name, label in (("entry", "Entry"), ("stop", "Stop"), ("target", "Target"), ("exit", "Exit")):
            if fields.get(name):
                bits.append(f"{label}: {fields[name]}")
        rule = "; ".join(bits)
        return _one_line(f"{prefix}: {rule}" if prefix else rule)
    bits = [f"{FIELD_LABELS[name]}: {fields[name]}" for name in CORE_FIELDS if fields.get(name)]
    prefix = "Missing " + ", ".join(missing)
    return _one_line(prefix + (" — " + "; ".join(bits) if bits else ""))


def _extract_hand_notes(existing: str | None) -> str:
    """Preserve hand-written sections (for example ``## Notes``) from a card."""
    if not existing:
        return ""
    lines = existing.replace("\r\n", "\n").split("\n")
    preserved: list[str] = []
    current: list[str] | None = None
    current_heading = ""
    for line in lines:
        if line.startswith("## "):
            heading = line[3:].strip()
            if current is not None:
                if current_heading.lower() not in CARD_SECTIONS:
                    preserved.append("\n".join(current).rstrip())
                current = None
            if heading.lower() in CARD_SECTIONS:
                current_heading = ""
                continue
            current_heading = heading
            current = [line]
        elif current is not None:
            current.append(line)
    if current is not None and current_heading.lower() not in CARD_SECTIONS:
        preserved.append("\n".join(current).rstrip())
    # Also keep a short note line placed before the first section (old hand cards).
    header_notes = []
    for line in lines:
        if line.startswith("## "):
            break
        if re.match(r"^(?:note|notes|hand[- ]written)\s*:", line, re.I):
            header_notes.append(line.rstrip())
    if header_notes:
        preserved.insert(0, "\n".join(header_notes))
    return "\n\n".join(part for part in preserved if part.strip())


def _append_notes(text: str, notes: str) -> str:
    base = text.rstrip()
    if not notes.strip():
        return base + "\n"
    return (
        base
        + "\n\n<!-- hand-written notes preserved by write_claim_cards.py -->\n\n"
        + notes.strip()
        + "\n"
    )


def _load_spec(root: Path, claim_id: str) -> dict[str, Any] | None:
    path = root / "specs" / f"{claim_id}.yaml"
    if not path.is_file():
        return None
    try:
        import yaml

        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return loaded if isinstance(loaded, dict) else None


def _load_result(root: Path, claim_id: str) -> dict[str, Any] | None:
    path = root / "data" / "backtest" / f"{claim_id}.json"
    if not path.is_file():
        return None
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return loaded if isinstance(loaded, dict) else None


def _status_and_backtest(
    fields: dict[str, str | None],
    missing: list[str],
    missing_core: list[str],
    spec: dict[str, Any] | None,
    result: dict[str, Any] | None,
) -> tuple[str, str, str]:
    """Return ``(card_status, card_fields, results_section)``.

    ``results_section`` is the canonical block when no stored done result is
    present. Done results use the existing renderer's full cost/result block.
    """
    spec_status = str((spec or {}).get("status") or "")
    result_has_costs = bool(isinstance(result, dict) and result.get("cost_scenarios"))
    card_fields = "complete" if not missing_core else "missing a field (" + ", ".join(missing_core) + ")"
    if spec_status == "blocked":
        reason = _one_line((spec or {}).get("blocked_reason") or "the existing spec is blocked")
        lines = [
            "## Costs and results",
            "",
            "- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.",
            "- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.",
            f"- **Status:** blocked — {reason}",
            "",
        ]
        return "blocked — existing spec does not run a backtest", card_fields, "\n".join(lines)
    if spec_status == "no_signal":
        trades = None
        if isinstance(result, dict):
            metrics = result.get("metrics")
            if isinstance(metrics, dict):
                trades = metrics.get("trades")
        trade_text = f"{trades} trades" if trades is not None else "0 trades"
        lines = [
            "## Costs and results",
            "",
            f"- **Costs at 5 bp per side (headline):** no signal — stored backtest result has {trade_text}.",
            f"- **Costs at 2 bp per side (optimistic):** no signal — stored backtest result has {trade_text}.",
            f"- **Status:** no signal ({trade_text}); not a counted rule.",
            "",
        ]
        return "no signal — stored backtest result has no trades", card_fields, "\n".join(lines)
    if result_has_costs:
        return "done — stored backtest result at 5 bp and 2 bp per side", card_fields, ""
    if missing_core:
        status = "missing a field — no backtest spec written"
        note = f"incomplete card — missing {', '.join(missing_core)}; no value was guessed"
    elif spec_status in {"ready", "done"}:
        status = "complete — not yet run (ready spec exists, no stored result)"
        note = "not yet run — a ready spec exists but no stored backtest result"
    else:
        status = "complete — not yet run (no backtest spec exists)"
        note = "not yet run — no backtest spec or stored result exists for this claim"
    lines = [
        "## Costs and results",
        "",
        f"- **Costs at 5 bp per side (headline):** not yet run — {note}.",
        f"- **Costs at 2 bp per side (optimistic):** not yet run — {note}.",
        f"- **Status:** {status}.",
        "",
    ]
    return status, card_fields, "\n".join(lines)


def _canonical_card(
    root: Path,
    claim: dict[str, Any],
    fields: dict[str, str | None],
    missing: list[str],
    missing_core: list[str],
    spec: dict[str, Any] | None,
    result: dict[str, Any] | None,
) -> str:
    claim_id = str(claim.get("claim_id") or "")
    title = _one_line(claim.get("title") or claim_id)
    channel = _one_line(claim.get("channel") or "unknown channel")
    source_url = _one_line(claim.get("source_url"))
    source_type = _one_line(claim.get("source_type") or "source")
    published = _format_date(claim.get("published_at"))
    quote = _one_line(claim.get("quoted_text"))
    testability = _one_line(claim.get("testability") or "unknown")
    testability_reason = _one_line(claim.get("testability_reason"))
    status, card_fields, results_section = _status_and_backtest(
        fields, missing, missing_core, spec, result
    )
    spec_status = str((spec or {}).get("status") or "")
    spec_reason = _one_line((spec or {}).get("blocked_reason"))

    lines: list[str] = [f"# Rule card: {claim_id} — {title}", ""]
    lines.append(f"- **Rule (one line):** {_rule_summary(claim, fields, missing_core)}")
    lines.append(f"- **Channel:** {channel}")
    lines.append(f"- **Creator:** {channel}")
    if source_url:
        lines.append(f"- **Source:** [{title}]({source_url}) ({source_type}), published {published}")
        lines.append(f"- **Source URL:** {source_url}")
    else:
        lines.append(f"- **Source:** {title} ({source_type}), published {published}")
        lines.append("- **Source URL:** missing — claim record has no source URL.")
    if quote:
        lines.append(f'- **Claim quote (stored):** "{quote}"')
    else:
        lines.append("- **Claim quote (stored):** missing — claim record has no stored quote.")
    lines.append(f"- **Status:** {status}.")
    lines.append(f"- **Card fields:** {card_fields}.")
    if testability_reason:
        lines.append(f"- **Claim testability:** {testability} — {testability_reason}.")
    else:
        lines.append(f"- **Claim testability:** {testability}.")
    lines.append("")

    lines.append("## Rule detail")
    lines.append("")
    for name in ("asset", "timeframe", "direction"):
        value = fields.get(name)
        lines.append(f"- **{FIELD_LABELS[name]}:** {value if value else missing_line(name)}")
    lines.append("- **Venue:** missing — creator did not state a venue.")
    lines.append("- **Entry timing:** missing — creator did not state entry timing.")
    lines.append("- **Rule source:** quoted")
    lines.append("")
    for name in ("entry", "stop", "target", "exit", "size", "costs"):
        value = fields.get(name)
        lines.append(f"- **{FIELD_LABELS[name]}:** {value if value else missing_line(name)}")
    if fields.get("filters"):
        lines.append(f"- **Filters (claim record):** {fields['filters']}")
    if fields.get("regime"):
        lines.append(f"- **Regime (claim record):** {fields['regime']}")
    if spec_status == "blocked":
        lines.append("")
        lines.append(f"- **Blocked:** {spec_reason or 'the existing spec is blocked'}")
    elif missing_core and spec_status != "no_signal":
        lines.append("")
        lines.append(
            "- **Blocked:** Card incomplete: missing "
            + ", ".join(missing_core)
            + "; the creator did not state these values, so no value was guessed and the card stays out of backtests."
        )
    lines.append("")

    lines.append(results_section.rstrip())
    lines.append("")

    lines.append("## Ambiguity")
    lines.append("")
    lines.append(
        "- **No default was chosen:** every value in this card comes from the claim record; "
        "the generator did not guess a period, threshold, direction, ticker, venue or default."
    )
    for name in missing:
        lines.append(f"- **Missing — {name}:** creator did not state {MISSING_TEXT[name]}.")
    if claim.get("filled_from_context") is True or claim.get("context_fill_parts"):
        parts = claim.get("context_fill_parts")
        part_text = ", ".join(str(item) for item in parts) if isinstance(parts, list) else _one_line(parts)
        lines.append(
            "- **Context-filled fields in the claim record:** "
            + (part_text or "recorded by the claim extractor")
            + ". The generator used the stored record as-is and added no other values."
        )
    field_sources = claim.get("field_sources")
    if isinstance(field_sources, dict) and field_sources:
        source_bits = []
        for key in sorted(field_sources):
            item = field_sources[key]
            src = item.get("source") if isinstance(item, dict) else item
            source_bits.append(f"{key} ({src or 'recorded'})")
        lines.append("- **Claim field sources:** " + ", ".join(source_bits) + ".")
    if claim.get("missing_field"):
        lines.append(f"- **Claim record missing field:** {_one_line(claim.get('missing_field'))}")
    if spec_status == "blocked" and spec_reason:
        lines.append(f"- **Existing spec blocked reason:** {spec_reason}")
    if testability_reason:
        lines.append(f"- **Claim testability reason:** {testability_reason}")
    lines.append("")

    lines.append("## Data and links")
    lines.append("")
    slug = _one_line(claim.get("channel_slug"))
    if slug and claim_id:
        lines.append(
            f"- **Claim record:** [data/claims/{slug}/{claim_id}.json](../../data/claims/{slug}/{claim_id}.json)"
        )
    else:
        lines.append("- **Claim record:** data/claims/index.jsonl (full claim file not found by channel slug).")
    if spec is not None:
        lines.append(
            f"- **Spec:** [specs/{claim_id}.yaml](../../specs/{claim_id}.yaml) (status: {spec_status or 'unknown'})"
        )
    else:
        lines.append("- **Spec:** not written — no backtest spec exists for this claim.")
    if result is not None:
        lines.append(
            f"- **Machine-readable result:** [data/backtest/{claim_id}.json](../../data/backtest/{claim_id}.json)"
        )
    else:
        lines.append("- **Result:** not yet run — no stored backtest result.")
    lines.append("")
    return "\n".join(lines)


def _done_result_card(
    root: Path,
    claim: dict[str, Any],
    fields: dict[str, str | None],
    missing: list[str],
    missing_core: list[str],
    spec: dict[str, Any],
    result: dict[str, Any],
) -> str:
    """Reuse the stored-result renderer, then add claim metadata and gaps."""
    base = _rule_cards().render_card(result, spec)
    claim_id = str(claim.get("claim_id") or "")
    channel = _one_line(claim.get("channel") or (result.get("meta") or {}).get("channel") or "unknown channel")
    source_url = _one_line(claim.get("source_url") or spec.get("source_url"))
    card_fields = "complete" if not missing_core else "missing a field (" + ", ".join(missing_core) + ")"
    extra_header = []
    if source_url:
        extra_header.append(f"- **Source URL:** {source_url}")
    extra_header.append(f"- **Status:** done — stored backtest result at 5 bp and 2 bp per side.")
    extra_header.append(f"- **Card fields:** {card_fields}.")
    # Insert after the Channel line without touching the existing rule/results body.
    marker = f"- **Channel:** {channel}\n"
    replacement = marker + f"- **Creator:** {channel}\n" + "\n".join(extra_header) + "\n"
    if marker in base:
        base = base.replace(marker, replacement, 1)
    else:
        base = base.replace("\n## Rule detail\n", "\n" + "\n".join(extra_header) + "\n\n## Rule detail\n", 1)

    if missing:
        gap_lines = [
            "Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):",
            "",
        ]
        for name in missing:
            gap_lines.append(f"- **{FIELD_LABELS[name]}:** {missing_line(name)}")
        gap_block = "\n".join(gap_lines) + "\n\n"
        if "\n## Data and links\n" in base:
            base = base.replace("\n## Data and links\n", "\n" + gap_block + "## Data and links\n", 1)
        else:
            base = base.rstrip() + "\n\n" + gap_block.rstrip() + "\n"
    return base


def render_claim_card(
    root: str | Path,
    claim: dict[str, Any],
    existing_text: str | None = None,
) -> str:
    """Render the deterministic card text for one claim record."""
    root_path = Path(root)
    claim_id = str(claim.get("claim_id") or "")
    fields = claim_fields(claim)
    missing = missing_fields(fields)
    missing_core = missing_core_fields(fields)
    spec = _load_spec(root_path, claim_id)
    result = _load_result(root_path, claim_id)
    result_has_costs = bool(isinstance(result, dict) and result.get("cost_scenarios"))
    spec_status = str((spec or {}).get("status") or "")
    spec_ready_result = bool(
        result_has_costs and spec_status in {"ready", "done", ""} and spec is not None
    )
    if spec_ready_result:
        text = _done_result_card(root_path, claim, fields, missing, missing_core, spec or {}, result or {})
    else:
        text = _canonical_card(root_path, claim, fields, missing, missing_core, spec, result)
    notes = _extract_hand_notes(existing_text)
    return _append_notes(text, notes)


def _difference_line(expected: str, actual: str) -> str:
    exp_lines = expected.splitlines()
    act_lines = actual.splitlines()
    for index, (left, right) in enumerate(zip(exp_lines, act_lines), start=1):
        if left != right:
            return f"line {index}: expected {left[:120]!r}, found {right[:120]!r}"
    if len(exp_lines) != len(act_lines):
        return f"line count {len(exp_lines)} expected, {len(act_lines)} found"
    return "content differs"


def write_claim_cards(root: str | Path, *, check: bool = False) -> dict[str, Any]:
    """Write or check one card per claim, then rebuild docs/strategies/index.md."""
    root_path = Path(root)
    claims = load_claims(root_path)
    cards_dir = root_path / "docs" / "strategies"
    cards_dir.mkdir(parents=True, exist_ok=True)
    stats: dict[str, Any] = {
        "claims_read": len(claims),
        "cards_exist": 0,
        "cards_written": 0,
        "cards_updated": 0,
        "cards_unchanged": 0,
        "cards_complete": 0,
        "cards_missing_field": 0,
        "missing_by_field": {name: 0 for name in DISPLAY_FIELDS},
        "missing_core_by_field": {name: 0 for name in CORE_FIELDS},
        "with_spec": 0,
        "with_result": 0,
        "problems": [],
    }
    problems: list[str] = []
    for claim in claims:
        claim_id = str(claim.get("claim_id") or "")
        if not CARD_ID_RE.match(claim_id):
            problems.append(f"{claim_id}: invalid claim id (expected 16 lowercase hex)")
            continue
        fields = claim_fields(claim)
        missing = missing_fields(fields)
        missing_core = missing_core_fields(fields)
        stats["cards_complete" if not missing_core else "cards_missing_field"] += 1
        for name in missing:
            stats["missing_by_field"][name] += 1
        for name in missing_core:
            stats["missing_core_by_field"][name] += 1
        spec = _load_spec(root_path, claim_id)
        result = _load_result(root_path, claim_id)
        if spec is not None:
            stats["with_spec"] += 1
        if result is not None:
            stats["with_result"] += 1
        card_path = cards_dir / f"{claim_id}.md"
        existing_text = card_path.read_text(encoding="utf-8") if card_path.is_file() else None
        expected = render_claim_card(root_path, claim, existing_text)
        if existing_text is not None:
            stats["cards_exist"] += 1
        if check:
            if existing_text is None:
                problems.append(f"{claim_id}: missing card {card_path.relative_to(root_path)}")
            elif existing_text != expected:
                problems.append(
                    f"{claim_id}: card disagrees with claim ({_difference_line(expected, existing_text)})"
                )
            continue
        if existing_text is None:
            card_path.write_text(expected, encoding="utf-8")
            stats["cards_written"] += 1
        elif existing_text != expected:
            card_path.write_text(expected, encoding="utf-8")
            stats["cards_updated"] += 1
        else:
            stats["cards_unchanged"] += 1

    index_path = cards_dir / "index.md"
    index_info: dict[str, Any] = {}
    if check:
        if not index_path.is_file():
            problems.append("docs/strategies/index.md: missing card index")
        else:
            index_text = index_path.read_text(encoding="utf-8")
            for claim in claims:
                claim_id = str(claim.get("claim_id") or "")
                if f"]({claim_id}.md)" not in index_text:
                    problems.append(f"{claim_id}: not linked from docs/strategies/index.md")
    else:
        index_info = _rule_cards().write_cards_index(root_path)
    stats["problems"] = problems
    stats["index"] = index_info
    stats["cards_exist_after"] = len(list(cards_dir.glob("*.md"))) - (
        1 if index_path.is_file() else 0
    )
    return stats
