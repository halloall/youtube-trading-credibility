"""Paths and helpers for the claim JSON Schema."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CLAIM_SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas" / "claim.schema.json"

SOURCE_TYPES = ("video", "blog", "telegram", "post")
ASSET_CLASSES = ("crypto", "equity", "etf", "futures", "fx")
TIMEFRAMES = ("1m", "5m", "15m", "1h", "4h", "daily", "weekly")
DIRECTIONS = ("long", "short", "both", "neutral")
TESTABILITIES = ("testable", "partly_testable", "not_testable")
REVIEW_STATES = ("pending", "accepted", "rejected", "needs_human")
EXTRACTORS = ("rule_based", "llm")

CLAIM_FIELDS = (
    "claim_id",
    "channel",
    "channel_id",
    "source_type",
    "source_id",
    "source_url",
    "published_at",
    "title",
    "language",
    "quoted_text",
    "context",
    "asset_class",
    "assets",
    "timeframe",
    "direction",
    "regime",
    "entry_rule",
    "exit_rule",
    "stop_rule",
    "target_rule",
    "risk_rule",
    "filters",
    "costs_mentioned",
    "claimed_result",
    "claimed_numbers",
    "filled_from_context",
    "context_fill_range",
    "context_fill_parts",
    "field_source",
    "field_source_sentence",
    "context_fill_quotes",
    "context_fill_details",
    "field_sources",
    "rules_normalised",
    "testability",
    "testability_reason",
    "missing_field",
    "short_reason",
    "policy_reason",
    "merged_count",
    "confidence",
    "extractor",
    "extractor_version",
    "review",
    "field_window",
)

# Light index row: every claim field except the heavy quoted_text/context,
# plus the storage channel slug. Full claims are read from the per-claim JSON
# file.
INDEX_FIELDS = tuple(f for f in CLAIM_FIELDS if f not in ("quoted_text", "context")) + ("channel_slug",)


def load_schema() -> dict[str, Any]:
    return json.loads(CLAIM_SCHEMA_PATH.read_text(encoding="utf-8"))


def _check_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def validate_claim(claim: dict[str, Any], schema: dict[str, Any] | None = None) -> list[str]:
    """Validate a claim against the JSON Schema subset used by claim.schema.json.

    Returns a list of error strings (empty means valid). This is a small offline
    checker used by the extractor tests and the storage layer; no third-party
    jsonschema dependency is needed.
    """
    schema = schema or load_schema()
    # ``field_window`` is written-post metadata added by the block-window
    # pass. The shared schema file is kept unchanged, so accept this one
    # optional label here when validating claims.
    props = schema.get("properties")
    if isinstance(props, dict) and "field_window" not in props and schema.get("additionalProperties") is False:
        schema = dict(schema)
        schema["properties"] = dict(props)
        schema["properties"]["field_window"] = {
            "type": ["string", "null"],
            "enum": ["strict", "block", None],
        }
    errors: list[str] = []

    def walk(value: Any, node: dict[str, Any], path: str) -> None:
        expected = node.get("type")
        if expected is not None:
            types = expected if isinstance(expected, list) else [expected]
            if not any(_check_type(value, t) for t in types):
                errors.append(f"{path}: expected type {expected}, got {type(value).__name__}")
                return
        if "enum" in node:
            if value not in node["enum"]:
                errors.append(f"{path}: {value!r} not in enum {node['enum']}")
        if isinstance(value, str):
            if "minLength" in node and len(value) < node["minLength"]:
                errors.append(f"{path}: string shorter than {node['minLength']}")
            if "pattern" in node:
                import re

                if re.search(node["pattern"], value) is None:
                    errors.append(f"{path}: {value!r} does not match {node['pattern']}")
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if "minimum" in node and value < node["minimum"]:
                errors.append(f"{path}: {value} < minimum {node['minimum']}")
            if "maximum" in node and value > node["maximum"]:
                errors.append(f"{path}: {value} > maximum {node['maximum']}")
        if isinstance(value, dict):
            for req in node.get("required", []):
                if req not in value:
                    errors.append(f"{path}.{req}: missing required field")
            props = node.get("properties", {})
            if node.get("additionalProperties") is False:
                for key in value:
                    if key not in props:
                        errors.append(f"{path}.{key}: additional property not allowed")
            for key, sub in props.items():
                if key in value:
                    walk(value[key], sub, f"{path}.{key}")
        if isinstance(value, list):
            if "uniqueItems" in node and node["uniqueItems"]:
                seen = []
                for item in value:
                    if item in seen:
                        errors.append(f"{path}: duplicate item {item!r}")
                    seen.append(item)
            item_node = node.get("items")
            if isinstance(item_node, dict):
                for i, item in enumerate(value):
                    walk(item, item_node, f"{path}[{i}]")

    walk(claim, schema, "$")
    return errors
