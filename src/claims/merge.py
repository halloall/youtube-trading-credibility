"""Merge overlapping claims from one source.

One video can produce many overlapping candidate claims because each clause in
a window becomes a candidate. Claims from the same source that share the same
assets, timeframe, rule direction and rule action collapse into the strongest
claim. The merged claim keeps the strongest quote and text, plus
``merged_count``. Claims with different assets, timeframes or directions never
merge.
"""

from __future__ import annotations

import re
from typing import Any

from .chinese import normalize_for_detection

_TESTABILITY_RANK = {"testable": 2, "partly_testable": 1, "not_testable": 0}

_LONG_ACTION_RE = re.compile(
    r"做多|开多|买入|买进|多头|\b(?:buy|buys|buying|bought|long|go\s+long|"
    r"long\s+entry|buy\s+signal|purchase|purchases)\b",
    re.IGNORECASE,
)
_SHORT_ACTION_RE = re.compile(
    r"做空|开空|卖空|空头|\b(?:sell\s+short|short|shorts|shorted|go\s+short|"
    r"short\s+entry|sell\s+signal)\b",
    re.IGNORECASE,
)


def _entry_action(claim: dict[str, Any]) -> str:
    text = normalize_for_detection(str(claim.get("entry_rule") or ""))
    long_hit = bool(_LONG_ACTION_RE.search(text))
    short_hit = bool(_SHORT_ACTION_RE.search(text))
    if long_hit and short_hit:
        return "entry_both"
    if long_hit:
        return "entry_long"
    if short_hit:
        return "entry_short"
    return "entry"


def _action_key(claim: dict[str, Any]) -> str:
    if claim.get("entry_rule"):
        return _entry_action(claim)
    if claim.get("exit_rule"):
        return "exit"
    if claim.get("stop_rule"):
        return "stop"
    if claim.get("target_rule"):
        return "target"
    return "none"


def _source_key(claim: dict[str, Any]) -> tuple[str, str, str]:
    return (
        str(claim.get("channel_id") or claim.get("channel") or ""),
        str(claim.get("source_type") or ""),
        str(claim.get("source_id") or ""),
    )


def merge_key(claim: dict[str, Any]) -> tuple[Any, ...]:
    """Identity key for merging overlapping claims from one source."""
    assets = tuple(sorted(str(a) for a in (claim.get("assets") or [])))
    return (
        _source_key(claim),
        assets,
        claim.get("timeframe"),
        claim.get("direction"),
        _action_key(claim),
        claim.get("policy_reason"),
    )


def _field_count(claim: dict[str, Any]) -> int:
    count = sum(
        1
        for field in ("entry_rule", "exit_rule", "stop_rule", "target_rule", "risk_rule")
        if claim.get(field)
    )
    normalised = claim.get("rules_normalised") or {}
    count += sum(
        1
        for field in ("entry_blocks", "stop_rule", "target_rule")
        if normalised.get(field)
    )
    return count


def _strength(claim: dict[str, Any]) -> tuple[int, float, int, int]:
    """Rank candidates so the strongest text and quote win a merged group."""
    return (
        _TESTABILITY_RANK.get(str(claim.get("testability") or ""), 0),
        float(claim.get("confidence") or 0.0),
        _field_count(claim),
        len(str(claim.get("quoted_text") or "")),
    )


def merge_overlapping_claims(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse overlapping same-source, same-asset/timeframe/action claims.

    The strongest candidate in each group is copied (not mutated), its
    ``merged_count`` becomes the sum of the pieces, and its placement follows
    the first occurrence of the group. Groups never cross assets, timeframes,
    directions or policy states.
    """
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    order: list[tuple[Any, ...]] = []
    for claim in claims:
        key = merge_key(claim)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(claim)

    merged: list[dict[str, Any]] = []
    for key in order:
        group = groups[key]
        strongest = max(group, key=_strength)
        record = dict(strongest)
        record["merged_count"] = sum(int(c.get("merged_count") or 1) for c in group)
        if record.get("policy_reason"):
            record["testability"] = "partly_testable"
            record["review"] = "needs_human"
        merged.append(record)
    return merged
