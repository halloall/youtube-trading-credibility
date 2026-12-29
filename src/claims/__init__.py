"""Deterministic rule-based claim extraction (Phase 3).

Turns transcript and written-post text into structured claim records that
validate against ``schemas/claim.schema.json``. No API key and no network.
"""

from __future__ import annotations

from .extractor import EXTRACTOR_VERSION, extract_claims

__all__ = ["EXTRACTOR_VERSION", "extract_claims"]
