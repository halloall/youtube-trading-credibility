"""Second, separately labelled block window for written posts.

The strict extractor keeps its paragraph / 1,500-character lookup. This module
adds a bounded block window of up to 3,000 characters inside one trade-idea
block, bounded by section headings and other-trade markers. A block claim is
emitted only when entry, an explicit exit and a stop are all exact quotes from
that block, the instrument is named in the claim or its block, and the block
has no paid/premium gate.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from . import extractor as ex
from .merge import merge_overlapping_claims
from .schema import validate_claim

BLOCK_WINDOW_CHARS = 3000
BLOCK_WINDOW_LABEL = "block_3000"
WRITTEN_SOURCE_TYPES = {"blog", "telegram", "post"}

_HEADING_KEYWORD_RE = re.compile(
    r"^(?:#{1,6}\s*)?(?:"
    r"step\s+\d+|part\s+\d+|section\s+\d+|module\s+\d+|phase\s+\d+|"
    r"(?:collaboration\s+)?strategy\s*#?\s*\d+|portfolio\s*#?\s*\d+|"
    r"collaboration\s+strategy\s*[:#—–-]|"
    r"quick\s+answer|key\s+takeaways?|entry\s+criteria|entry\s+rules?|"
    r"exit\s+criteria|exit\s+rules?|target\s+rules?|"
    r"risk\s+management|position\s+siz(?:e|ing)|trade\s+management|checklist|"
    r"conclusion|summary|frequently\s+asked\s+questions|faq|introduction|overview|"
    r"examples?|case\s+stud(?:y|ies)|trading\s+system|strategy\s+rules?|"
    r"setup\s+rules?|best\s+time\s*frame|the\s+trading\s+system"
    r")\b",
    re.I,
)
_BENCHMARK_OR_RESULT_RE = re.compile(
    r"(?i)\b(?:underperform|outperform|buy-and-hold|benchmark|passive|total\s+return|"
    r"annualized|sharpe|recorded\s+\d|backtest|research\s+paper|study|authors|"
    r"s&p\s*500\s+buy)\b|p\.?\s*500"
)


def is_block_section_heading(
    sentence: str,
    span: tuple[int, int] | None = None,
    text: str | None = None,
) -> bool:
    """Return True for a section heading that must not supply or cross a field."""
    s = sentence.strip()
    if not s:
        return False
    if ex._sentence_is_section_heading(s):
        return True
    if _HEADING_KEYWORD_RE.match(s):
        return True
    if re.match(r"(?i)^stop[- ]?loss(?:\s+(?:rules?|levels?|management))?\s*[:：]?$", s):
        return True
    if span is not None and text:
        stripped = text[span[0]:span[1]].strip()
        if (
            len(stripped) <= 110
            and re.match(r"^[A-Z]", stripped)
            and not re.search(r"[.!?。！？；;…]$", stripped)
            and not re.search(r"\d", stripped)
        ):
            para_start, para_end = ex._paragraph_bounds(text, span[0], span[1])
            if text[para_start:para_end].strip() == stripped and not re.match(
                r"(?i)^(?:consider|take|for\s+example|suppose|imagine|let|see|look)\b",
                stripped,
            ):
                return True
    return False


def lookup_block_context_sentences(
    sentences: list[str],
    index: int,
    source_text: str,
    max_chars: int = BLOCK_WINDOW_CHARS,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return same-trade-idea block context within max_chars.

    The block is bounded by section headings and the claim's paragraph or a
    centered 3,000-character window (whichever is smaller). Heading sentences
    are never entries. Other-trade/example sentences stay in the list so the
    normal same-trade guard stops the fill at that boundary.
    """
    if not (0 <= index < len(sentences)):
        return [], []
    text = str(source_text or "")
    spans = ex._sentence_spans(sentences, text)
    if spans[index] is None:
        return [], []
    claim_start, claim_end = spans[index]
    if not text:
        return [], []
    heading_indices = {
        j
        for j, sentence in enumerate(sentences)
        if spans[j] is not None and is_block_section_heading(sentence, spans[j], text)
    }
    lo = 0
    hi = len(sentences)
    for j in range(index - 1, -1, -1):
        if j in heading_indices:
            lo = j + 1
            break
    for j in range(index + 1, len(sentences)):
        if j in heading_indices:
            hi = j
            break
    para_start, para_end = ex._paragraph_bounds(text, claim_start, claim_end)
    para_start = max(para_start, spans[lo][0] if spans[lo] is not None else 0)
    para_end = min(
        para_end,
        spans[hi - 1][1] if hi - 1 >= lo and spans[hi - 1] is not None else len(text),
    )
    paragraph_has_context = any(
        j != index
        and j not in heading_indices
        and spans[j] is not None
        and spans[j][0] >= para_start
        and spans[j][1] <= para_end
        for j in range(lo, hi)
    )
    if paragraph_has_context and para_end - para_start <= max_chars:
        scope_start, scope_end = para_start, para_end
    else:
        center = (claim_start + claim_end) // 2
        half = max_chars // 2
        scope_start = max(0, center - half)
        scope_end = min(len(text), center + half)
        section_start = spans[lo][0] if lo < len(sentences) and spans[lo] is not None else 0
        section_end = (
            spans[hi - 1][1]
            if hi - 1 >= 0 and hi - 1 < len(sentences) and spans[hi - 1] is not None
            else len(text)
        )
        scope_start = max(scope_start, section_start)
        scope_end = min(scope_end, section_end)
    before_entries: list[dict[str, Any]] = []
    after_entries: list[dict[str, Any]] = []
    for j in range(lo, hi):
        if j == index or j in heading_indices or spans[j] is None:
            continue
        s_start, s_end = spans[j]
        if s_start < scope_start or s_end > scope_end:
            continue
        if s_end <= claim_start:
            before_entries.append(
                ex._context_entry(
                    sentences[j],
                    claim_start - s_end,
                    BLOCK_WINDOW_LABEL,
                )
            )
        elif s_start >= claim_end:
            after_entries.append(
                ex._context_entry(
                    sentences[j],
                    s_start - claim_end,
                    BLOCK_WINDOW_LABEL,
                )
            )
    return before_entries, after_entries


def _validate_block_claim(
    claim: dict[str, Any],
    *,
    rule_sentence: str,
    direct: dict[str, Any],
    before_context: list[dict[str, Any]],
    after_context: list[dict[str, Any]],
    prose: bool,
) -> dict[str, Any] | None:
    """Apply the hard block-window rules; return the claim or None."""
    if claim.get("policy_reason"):
        return None
    if ex._CONTEXT_OTHER_TRADE_RE.search(rule_sentence):
        return None
    if is_block_section_heading(rule_sentence):
        return None
    quote_meta: dict[str, tuple[str, int]] = {rule_sentence: ("quote", 0)}
    for entry in before_context + after_context:
        sentence = str(entry.get("sentence") or "")
        if not sentence:
            continue
        quote_meta.setdefault(
            sentence,
            (str(entry.get("window") or BLOCK_WINDOW_LABEL), int(entry.get("distance_chars") or 0)),
        )
    field_sources = dict(claim.get("field_sources") or {})
    direct_fields = {
        "entry_rule": bool(direct.get("has_entry")),
        "exit_rule": bool(direct.get("has_exit")),
        "stop_rule": bool(direct.get("has_stop")),
    }
    required = ("entry_rule", "exit_rule", "stop_rule")
    for field_name in required:
        src = field_sources.get(field_name) or {}
        quote = src.get("quote") if src.get("source") in ("quote", "context") else None
        if not quote and direct_fields[field_name] and claim.get(field_name):
            quote = rule_sentence
        if not quote or quote not in quote_meta:
            return None
        if is_block_section_heading(str(quote)) or ex._CONTEXT_OTHER_TRADE_RE.search(str(quote)):
            return None
        ran = ex._analyze_one_sentence(str(quote), prose)
        if field_name == "entry_rule":
            if not (ran.get("has_entry") and (ran.get("entry_blocks") or ran.get("condition_blocks"))):
                return None
        elif field_name == "exit_rule":
            if not (ran.get("has_exit") and ran.get("exit_rule")):
                return None
        else:
            if not (ran.get("has_stop") and ran.get("stop_normalised")):
                return None
        claim[field_name] = str(quote)
        field_sources[field_name] = {
            "source": "quote" if quote == rule_sentence else "context",
            "quote": str(quote),
            "window": quote_meta[str(quote)][0],
            "distance_chars": quote_meta[str(quote)][1],
        }
    if not all(claim.get(field_name) for field_name in required):
        return None
    assets = [str(a) for a in (claim.get("assets") or [])]
    if len(assets) != 1:
        return None
    asset_src = field_sources.get("assets") or {}
    if asset_src.get("source") == "post_header":
        return None
    asset_quote = asset_src.get("quote") if asset_src.get("source") in ("quote", "context") else None
    if not asset_quote and claim.get("assets"):
        asset_quote = rule_sentence
    if not asset_quote or asset_quote not in quote_meta:
        return None
    if is_block_section_heading(str(asset_quote)) or ex._CONTEXT_OTHER_TRADE_RE.search(str(asset_quote)):
        return None
    detected_assets, asset_class = ex.detect_assets(str(asset_quote))
    if not detected_assets or not set(assets) <= set(detected_assets):
        return None
    if asset_quote != rule_sentence and not ex._context_asset_candidate_ok(
        str(asset_quote), detected_assets
    ):
        return None
    if _BENCHMARK_OR_RESULT_RE.search(str(asset_quote)):
        return None
    claim["asset_class"] = claim.get("asset_class") or asset_class
    field_sources["assets"] = {
        "source": "quote" if asset_quote == rule_sentence else "context",
        "quote": str(asset_quote),
        "window": quote_meta[str(asset_quote)][0],
        "distance_chars": quote_meta[str(asset_quote)][1],
    }
    timeframe = claim.get("timeframe")
    if not timeframe:
        return None
    timeframe_src = field_sources.get("timeframe") or {}
    if timeframe_src.get("source") == "post_header":
        return None
    timeframe_quote = (
        timeframe_src.get("quote")
        if timeframe_src.get("source") in ("quote", "context")
        else None
    )
    if not timeframe_quote and claim.get("timeframe"):
        timeframe_quote = rule_sentence
    if not timeframe_quote or timeframe_quote not in quote_meta:
        return None
    if is_block_section_heading(str(timeframe_quote)) or ex._CONTEXT_OTHER_TRADE_RE.search(
        str(timeframe_quote)
    ):
        return None
    context_tf = ex._detect_context_timeframe(str(timeframe_quote)) or ex.detect_timeframe(
        str(timeframe_quote)
    )
    if context_tf != timeframe:
        return None
    field_sources["timeframe"] = {
        "source": "quote" if timeframe_quote == rule_sentence else "context",
        "quote": str(timeframe_quote),
        "window": quote_meta[str(timeframe_quote)][0],
        "distance_chars": quote_meta[str(timeframe_quote)][1],
    }
    direction = claim.get("rules_normalised", {}).get("direction") or claim.get("direction")
    if direction not in ("long", "short", "both"):
        return None
    claim["direction"] = direction
    claim["rules_normalised"]["direction"] = direction
    claim["field_sources"] = field_sources
    claim["field_window"] = "block"
    claim["testability"] = "testable"
    claim["testability_reason"] = (
        "Block window: entry, exit and stop are exact quotes from the same trade "
        "idea block, with the instrument named in the claim or its block."
    )
    claim["missing_field"] = None
    claim["short_reason"] = None
    claim["policy_reason"] = None
    claim["review"] = "pending" if float(claim.get("confidence") or 0.0) >= 0.5 else "needs_human"
    channel_key = str(claim.get("channel_id") or claim.get("channel") or "")
    claim["claim_id"] = hashlib.sha1(
        f"{channel_key}|block|{ex.claim_signature(claim)}".encode("utf-8")
    ).hexdigest()[:16]
    return claim


def extract_block_claims(
    text: str,
    meta: dict[str, Any],
    *,
    min_confidence: float = 0.0,
) -> list[dict[str, Any]]:
    """Extract only block-window testable claims from one written post."""
    source_type = str(meta.get("source_type") or "").lower()
    if source_type not in WRITTEN_SOURCE_TYPES:
        return []
    prose = source_type == "blog"
    source_text = str(text or "")
    sentences = ex.split_sentences(source_text)
    spans = ex._sentence_spans(sentences, source_text)
    claims: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, sentence in enumerate(sentences):
        if spans[index] is None:
            continue
        if is_block_section_heading(sentence, spans[index], source_text):
            continue
        if not ex._is_candidate_sentence(sentence, prose=prose):
            continue
        direct = ex._analyze_one_sentence(sentence, prose)
        if not (direct.get("has_entry") or direct.get("has_exit") or direct.get("has_stop")):
            continue
        if ex._context_sentence_status(sentence, [], None) != "ok":
            continue
        before_context, after_context = lookup_block_context_sentences(
            sentences, index, source_text, max_chars=BLOCK_WINDOW_CHARS
        )
        if source_type == "blog":
            selected_sentences = ex.window_sentences(sentences, index, before=3, after=3)
            paid_check = (
                [sentence]
                + selected_sentences
                + [entry["sentence"] for entry in before_context + after_context]
            )
        else:
            selected_sentences = ex.window_sentences(sentences, index)
            paid_check = [sentence] + selected_sentences
        if any(ex.PAID_WINDOW_RE.search(s) for s in paid_check):
            continue
        quoted_text = " ".join(selected_sentences)
        if not quoted_text:
            continue
        claim = ex._claim_from_window(
            meta=meta,
            quoted_text=quoted_text,
            window_sentences=selected_sentences,
            source_text=source_text,
            claim_sentence=sentence,
            before_context=before_context,
            after_context=after_context,
            block_mode=True,
        )
        validated = _validate_block_claim(
            claim,
            rule_sentence=sentence,
            direct=direct,
            before_context=before_context,
            after_context=after_context,
            prose=prose,
        )
        if validated is None:
            continue
        if float(validated.get("confidence") or 0.0) < float(min_confidence):
            continue
        errors = validate_claim(validated)
        if errors:
            raise ValueError(f"block claim failed schema validation: {errors[:3]}")
        claim_id = str(validated["claim_id"])
        if claim_id in seen_ids:
            continue
        seen_ids.add(claim_id)
        claims.append(validated)
    merged = merge_overlapping_claims(claims)
    for claim in merged:
        errors = validate_claim(claim)
        if errors:
            raise ValueError(f"merged block claim failed schema validation: {errors[:3]}")
    return merged
