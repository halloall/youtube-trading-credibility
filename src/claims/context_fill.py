"""Reviewed context fills for one-field-short credible claims.

Each entry in ``context_fills.json`` was read from about 4000 characters before
and after the stored quote (post text or transcript). Only explicit creator
statements are kept; nothing is inferred. The matching key is
``channel|source_id|sha1(quoted_text)[:12]`` so a re-extraction of the same
source and quote finds the same reviewed statement.
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

FILLS_PATH = Path(__file__).with_name("context_fills.json")

# Credible channels under the owner's test policy (red forward band, or gray,
# or red backtest band). Used only to record the written short reason.
CREDIBLE_CHANNELS = {
    "Quantified Strategies",
    "PyQuant News",
    "Algomatic Trading Database",
    "The Algorithmic Advantage",
    "The Rumers",
    "HangukQuant Research",
    # Gray written-only creators added 2026-12-30; no verdict yet.
    "Financial Wisdom",
    "Laofeng Trading",
    "美股大数据",
    "Day Trading Geek",
    "Data Trader",
    "Trade with Pat",
}


def quote_sha1(quoted_text: str) -> str:
    return hashlib.sha1(quoted_text.encode("utf-8")).hexdigest()[:12]


def claim_key(channel: str, source_id: str, quoted_text: str) -> str:
    return f"{channel}|{source_id}|{quote_sha1(quoted_text)}"


@lru_cache(maxsize=1)
def _load_fills() -> dict[str, dict[str, Any]]:
    if not FILLS_PATH.exists():
        return {}
    doc = json.loads(FILLS_PATH.read_text(encoding="utf-8"))
    return {str(item["key"]): item for item in doc.get("fills", [])}


def get_reviewed_fill(channel: str, source_id: str, quoted_text: str) -> dict[str, Any] | None:
    return _load_fills().get(claim_key(channel, source_id, quoted_text))


def one_field_missing(reason: str) -> str | None:
    """Return the single missing field name from a testability reason."""
    if not reason.startswith("Missing:"):
        return None
    parts = [part.strip() for part in reason[len("Missing:"):].strip().rstrip(".").split(",") if part.strip()]
    return parts[0] if len(parts) == 1 else None


def reviewed_exit_normalised(sentence: str, prose: bool) -> dict[str, Any]:
    """Normalise one reviewed explicit exit/target sentence.

    The general extractor stays strict. A reviewed sentence is known to state
    the missing exit or target explicitly, so build a minimal exit_condition
    block when the strict normaliser does not recognise the wording.
    """
    import re

    from .complete_rules import analyze_rule_sentences
    from .extractor import parse_number_token, split_sentences

    text = " ".join(str(sentence).split())
    sents = split_sentences(text) or [text]
    ran = analyze_rule_sentences(sents, prose=prose)
    if ran.get("has_target_or_exit") and ran.get("target_normalised"):
        return ran
    lowered = text.lower()
    if not re.search(r"\b(sell|selling|sells|exit|target|get\s+out|buy\s+back|buying\s+it\s+back|held\s+for|hold\s+for|take\s+profit|cover)\b", lowered):
        return ran
    indicator: str | None = None
    operator: str | None = None
    period: float | None = None
    value: float | None = None
    if re.search(r"\brsi\b", lowered):
        indicator = "rsi"
        match = re.search(r"\brsi\b[^0-9]{0,30}(\d+(?:\.\d+)?)", lowered)
        if match:
            value = parse_number_token(match.group(1))
            value = float(value) if value is not None else None
        operator = "above" if re.search(r"\b(above|over|reaches|above\s+50)\b", lowered) else "below"
    elif re.search(r"\bema\b", lowered):
        indicator = "ema"
        match = re.search(r"(\d+)[- ]?(?:day\s+|period\s+)?ema\b", lowered)
        period = float(match.group(1)) if match else None
        operator = "below" if re.search(r"\b(until|below|crosses?\s+below)\b", lowered) else "above"
    elif re.search(r"moving\s+average|\bma\b", lowered):
        indicator = "ma"
        match = re.search(r"(\d+)[- ]?(?:day\s+|period\s+)?(?:moving\s+average|ma)\b", lowered)
        period = float(match.group(1)) if match else None
        operator = "below" if re.search(r"\b(price\s+below|below|get\s+out)\b", lowered) else "above"
    else:
        indicator = "close" if re.search(r"\bclose\b", lowered) else "price"
        if re.search(r"\b(price\s+below|below|lower|bottom|base|get\s+out)\b", lowered):
            operator = "below"
        elif re.search(r"\b(above|higher|upper|top)\b", lowered):
            operator = "above"
    block = {
        "block": "exit_condition",
        "indicator": indicator,
        "operator": operator,
        "period": period,
        "value": value,
        "unit": "price" if indicator in ("price", "close") else None,
        "fraction": 1.0 if re.search(r"\ball\b", lowered) else None,
        "text": text[:500],
    }
    return {
        "has_target_or_exit": True,
        "has_target": False,
        "has_exit": True,
        "target_rule": text,
        "exit_rule": text,
        "target_normalised": block,
    }
