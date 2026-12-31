"""Deterministic one-field fills for near-complete evidence-gap claims.

Only claims that match the evidence-gap one-field-short groups are touched:

- ``timeframe``: entry, assets and exit/stop/target are present, timeframe is missing.
- ``assets``: entry, timeframe and exit/stop/target are present, assets are missing.
- ``exit_rule, stop_rule, target_rule``: entry, assets and timeframe are present,
  all three exit/stop/target fields are missing.

Every fill comes from stored text only (title, description, claim quote/context or
the stored source text for timeframe/assets; only the claim-local quote/context/
title/description for exit/stop so a distant unrelated section cannot be attached).
The filled value keeps its exact sentence quote and character span. If the text
is silent or states more than one value, nothing is filled.
"""

from __future__ import annotations

import json
import re
from typing import Any

GROUP_TIMEFRAME = "timeframe"
GROUP_ASSETS = "assets"
GROUP_EXIT_STOP = "exit_rule, stop_rule, target_rule"
GAP_GROUPS = (GROUP_TIMEFRAME, GROUP_ASSETS, GROUP_EXIT_STOP)

_SCOPE_TO_SPAN_SOURCE = {
    "title": "title",
    "description": "description",
    "quote": "quote",
    "context": "context",
    "source_text": "source_text",
}


def _has(value: Any) -> bool:
    return bool(str(value or "").strip())


def missing_field_group(claim: dict[str, Any]) -> str | None:
    """Return the exact schema field group missing from a near-complete claim."""
    entry = _has(claim.get("entry_rule"))
    has_exit = any(
        _has(claim.get(key)) for key in ("exit_rule", "stop_rule", "target_rule")
    )
    has_asset = bool(claim.get("assets"))
    has_timeframe = _has(claim.get("timeframe"))
    if entry and has_asset and has_timeframe and not has_exit:
        return GROUP_EXIT_STOP
    if entry and has_asset and not has_timeframe and has_exit:
        return GROUP_TIMEFRAME
    if entry and not has_asset and has_timeframe and has_exit:
        return GROUP_ASSETS
    return None


def _scope_texts(
    claim: dict[str, Any],
    meta: dict[str, Any],
    source_text: str | None,
    *,
    include_source: bool = True,
) -> list[tuple[str, str]]:
    candidates = [
        ("title", str(meta.get("title") or claim.get("title") or "")),
        ("quote", str(claim.get("quoted_text") or "")),
        ("context", str(claim.get("context") or "")),
        ("description", str(meta.get("description") or "")),
        ("source_text", str(source_text or "")),
    ]
    scopes: list[tuple[str, str]] = []
    for name, text in candidates:
        if name == "source_text" and not include_source:
            continue
        if text.strip():
            scopes.append((name, text))
    return scopes


def _split_sentences(text: str) -> list[str]:
    from .extractor import split_sentences

    return split_sentences(text)


def _source_local_bounds(
    text: str,
    quote_span: list[int],
    *,
    prose: bool,
    video_window: int,
) -> tuple[int, int]:
    if prose:
        from .extractor import _paragraph_bounds

        para_start, para_end = _paragraph_bounds(text, quote_span[0], quote_span[1])
        return int(para_start), int(para_end)
    return (
        max(0, quote_span[0] - video_window),
        min(len(text), quote_span[1] + video_window),
    )


def _span_in_bounds(span: list[int] | tuple[int, int], bounds: tuple[int, int]) -> bool:
    return span[0] >= bounds[0] and span[1] <= bounds[1]


def _span_distance(span: list[int] | tuple[int, int], quote_span: list[int] | tuple[int, int]) -> int:
    if span[1] <= quote_span[0]:
        return quote_span[0] - span[1]
    if span[0] >= quote_span[1]:
        return span[0] - quote_span[1]
    return 0


def _spans_overlap(span: list[int] | tuple[int, int], quote_span: list[int] | tuple[int, int]) -> bool:
    return not (span[1] <= quote_span[0] or span[0] >= quote_span[1])


def _quote_span(scope_text: str, claim: dict[str, Any]) -> list[int] | None:
    from .extractor import _find_quote_span

    quoted = str(claim.get("quoted_text") or "")
    if not quoted.strip():
        return None
    found = _find_quote_span(scope_text, quoted)
    if found is None and len(quoted) > 40:
        found = _find_quote_span(scope_text, quoted[:80])
    if found is None:
        return None
    return [int(found[0]), int(found[1])]


def _aligned_sentence_spans(sentences: list[str], text: str) -> list[list[int] | None]:
    from .extractor import _sentence_spans

    raw = _sentence_spans(sentences, text)
    spans: list[list[int] | None] = []
    for item in raw:
        if item is None:
            spans.append(None)
        else:
            spans.append([int(item[0]), int(item[1])])
    return spans


def _asset_topic_statement(sentence: str) -> bool:
    return bool(_ASSET_TOPIC_VERB_RE.search(sentence))


def _sentence_is_question_or_advice(sentence: str) -> bool:
    from .extractor import _context_sentence_is_question_or_advice

    stripped = sentence.strip()
    if _TAG_QUESTION_RE.search(stripped):
        trimmed = _TAG_QUESTION_RE.sub(".", stripped)
        return _context_sentence_is_question_or_advice(trimmed)
    return _context_sentence_is_question_or_advice(stripped)


def _locate_span(
    scope_name: str,
    scope_text: str,
    sentence: str,
    source_text: str | None,
) -> tuple[str, list[int], str]:
    """Return exact quote, character span and which stored field holds the span."""
    quote = sentence.strip() or sentence
    start = scope_text.find(quote)
    if start < 0:
        quote = sentence
        start = scope_text.find(quote)
    if start < 0:
        quote = scope_text.strip() or scope_text
        start = scope_text.find(quote)
        if start < 0:
            start = 0
            quote = scope_text
    span = [start, start + len(quote)]
    span_source = _SCOPE_TO_SPAN_SOURCE.get(scope_name, "source_text")
    if scope_name in ("quote", "context") and source_text:
        from .extractor import _find_quote_span

        found = _find_quote_span(source_text, quote)
        if found is not None:
            span = [found[0], found[1]]
            span_source = "source_text"
    return quote, span, span_source


_TIMEFRAME_TIE_BASE_PATTERN = (
    r"\b(?:on|using|switch(?:ing)?\s+to|look\s+at|trade[sd]?\s+(?:on|the))\s+"
    r"(?:the\s+)?(?:(?:1|5|15)[- ]?(?:min(?:ute)?s?|m)|(?:1|4)[- ]?(?:hour|h)s?|"
    r"daily|weekly|hourly)\s+(?:chart|timeframe|time\s+frame|candles?|bars?|graph|"
    r"ema|sma|rsi|macd|atr|vwap|close|trend|setup|signal|rule|rules|entry|exit|"
    r"stop|target|support|resistance)\b|"
    r"\b(?:(?:1|5|15)[- ]?(?:min(?:ute)?s?|m)|(?:1|4)[- ]?(?:hour|h)s?|daily|weekly|hourly)\s+"
    r"(?:chart|timeframe|time\s+frame|candles?|bars?|ema|sma|rsi|macd|atr|vwap|close|"
    r"trend|setup|signal|rule|rules|entry|exit|stop|target|support|resistance)\b|"
    r"(?:日线|日線|周线|周線|小时|小時|分钟|分鐘|15分钟|1小时|4小时)"
    r"[^。！？\n]{0,4}(?:图|圖|K线|K線|级别|周期|均线|收盘|趋势|策略|信号|入场|出场|"
    r"止损|止盈|做多|做空)|"
    r"(?:看|切换到|换成|用)\s*(?:日线|周线|小时|分钟)[^。！？\n]{0,2}"
    r"(?:图|K线|级别|周期)"
)
_TIMEFRAME_TIE_BASE_RE = re.compile(_TIMEFRAME_TIE_BASE_PATTERN, re.I)
_TIMEFRAME_TIE_EXTRA_PATTERN = (
    r"\b(?:(?:1|5|15)[- ]?(?:min(?:ute)?s?|m)|(?:1|4)[- ]?(?:hour|h)s?|"
    r"daily|weekly|hourly|\d+[- ]?day)\s+"
    r"(?:moving\s+average|ma|fvg|fair\s+value\s+gap|order\s+block|"
    r"buy[-\s]?side|sell[-\s]?side|imbalance|inefficiency|poi|point\s+of\s+interest|"
    r"liquidity(?:\s+pool)?|market\s+structure|break\s+of\s+structure|mss|bos|choch|"
    r"sib(?:i|bi|y)|sippy|sivy)\b|"
    r"\b\d+[- ]?day\s+(?:moving\s+average|ema|sma|ma)\b"
)
_TIMEFRAME_TIE_RE = re.compile(
    f"(?:{_TIMEFRAME_TIE_BASE_PATTERN})|(?:{_TIMEFRAME_TIE_EXTRA_PATTERN})",
    re.I,
)
_ASSET_TOPIC_VERB_RE = re.compile(
    r"\b(?:watch(?:ing)?|look(?:ing)?\s+at|check(?:ing)?(?:\s+out)?|"
    r"let'?s\s+(?:see|look(?:\s+at)?|check(?:\s+out)?))\b",
    re.I,
)
_TAG_QUESTION_RE = re.compile(
    r"\s*\b(?:right|okay|ok|yeah|huh|correct)\?\s*$", re.I
)
_ASSET_STRICT_ACTION_RE = re.compile(
    r"\b(?:buy|buys|buying|sell|sells|selling|short|shorts|shorting|enter|enters|"
    r"entering|entry|exit|exits|exiting|stop|stops|target|targets|go\s+long|"
    r"go\s+short|long\s+entry|short\s+entry)\b|"
    r"买入|买进|卖出|做多|做空|进场|入场|止损|止盈|目标|出场|开仓|建仓|加仓|减仓|平仓",
    re.I,
)
_LABELLED_ASSET_RE = re.compile(
    r"(?im)^\s*(?:pair|symbol|instrument|asset|market)\s*[:：]\s*([^\n]{1,100})$"
)
_TIMEFRAME_REJECT_RE = re.compile(
    r"\b(?:for\s+example|for\s+instance|e\.g\.|example|suppose|imagine|"
    r"hypothetical|random\s+historic|workout|exercise|quiz|practice|"
    r"homework|load\s+up|let'?s\s+say|if\s+you\s+use|to\s+understand\s+how|"
    r"consider\s+an\s+actual|do\s+not|don't|never|avoid|falsely|mistake|error|"
    r"misconception|study|understand|learn|such\s+as|something\s+like|"
    r"point\s+forecast|pull\s+up|let'?s\s+check\s+the|"
    r"switch(?:ing)?\s+into)\b",
    re.I,
)
_WORD_TIMEFRAME_MAP = (
    (re.compile(r"\bone[- ]min(?:ute)?s?\b", re.I), "1 minute"),
    (re.compile(r"\bfive[- ]min(?:ute)?s?\b", re.I), "5 minute"),
    (re.compile(r"\bfifteen[- ]min(?:ute)?s?\b", re.I), "15 minute"),
    (re.compile(r"\bone[- ]hours?\b", re.I), "1 hour"),
    (re.compile(r"\bfour[- ]hours?\b", re.I), "4 hour"),
)
_UNSUPPORTED_WORD_TIMEFRAME_RE = re.compile(
    r"\b(?:two|three|six|seven|eight|nine|ten|twenty|thirty|sixty|"
    r"twelve|twenty-four)[-\s]+(?:minute|min|hour)s?\b",
    re.I,
)
_ASSET_ILLUSTRATIVE_RE = re.compile(
    r"\b(?:such\s+as|something\s+like|point\s+forecast|demonstrat(?:e|es|ing)|"
    r"decision\s+table|for\s+illustration|for\s+example|scenario)\b|\be\.g\.",
    re.I,
)
_NAMED_LEVEL_INDICATORS = frozenset(
    {
        "low",
        "high",
        "close",
        "open",
        "range",
        "value_area",
        "order_block",
        "consequent_encroachment",
        "fvg",
        "imbalance",
        "support_resistance",
    }
)


def _normalise_word_timeframes(sentence: str) -> str:
    text = sentence
    for pattern, replacement in _WORD_TIMEFRAME_MAP:
        text = pattern.sub(replacement, text)
    return text


def _timeframe_values(sentence: str) -> set[str]:
    from .chinese import normalize_for_detection
    from .extractor import TIMEFRAME_PATTERNS

    text = normalize_for_detection(_normalise_word_timeframes(sentence))
    # TIMEFRAME_PATTERNS accepts a space, not a hyphen, in "1-hour" / "15-minute".
    text = re.sub(
        r"(?<=\d)\s*-\s*(?=(?:min(?:ute)?s?|hours?|m\b|h\b))", " ", text, flags=re.I
    )
    values: set[str] = set()
    for timeframe, pattern in TIMEFRAME_PATTERNS:
        if pattern.search(text):
            values.add(timeframe)
    return values


def _timeframe_plan(
    claim: dict[str, Any],
    meta: dict[str, Any],
    source_text: str | None,
) -> tuple[list[dict[str, Any]], str | None]:
    from .extractor import _context_timeframe_candidate_ok, detect_assets

    claim_assets = set(str(a) for a in (claim.get("assets") or []))
    prose = str(meta.get("source_type") or claim.get("source_type") or "") in (
        "blog",
        "telegram",
        "post",
    )
    quoted_values: set[str] = set()
    for sentence in _split_sentences(str(claim.get("quoted_text") or "")):
        quoted_values.update(_timeframe_values(sentence))
    if len(quoted_values) > 1:
        return [], "ambiguous_timeframe"
    source_sentences = _split_sentences(str(source_text or ""))
    source_assets = {
        asset
        for sentence in source_sentences
        for asset in detect_assets(sentence)[0]
    }
    single_asset_source = bool(source_assets) and source_assets <= claim_assets
    for scope_name, scope_text in _scope_texts(claim, meta, source_text):
        if scope_name == "title" and re.search(r"\btimeframes?\b", scope_text, re.I):
            continue
        if scope_name == "description" and re.search(
            r"\b(?:CFTC|hypothetical|risk\s+disclosure|disclaimer)\b", scope_text, re.I
        ):
            continue
        sentences = _split_sentences(scope_text)
        is_source = scope_name == "source_text"
        quote_span = _quote_span(scope_text, claim) if is_source else None
        spans = (
            _aligned_sentence_spans(sentences, scope_text)
            if is_source
            else [None] * len(sentences)
        )
        bounds = (
            _source_local_bounds(
                scope_text, quote_span, prose=prose, video_window=800
            )
            if is_source and quote_span
            else None
        )
        local_assets: set[str] = set()
        if is_source and bounds:
            for sentence, sp in zip(sentences, spans):
                if sp and _span_in_bounds(sp, bounds):
                    local_assets.update(detect_assets(sentence)[0])
        candidates: list[tuple[str, set[str]]] = []
        for sentence, sp in zip(sentences, spans):
            values = _timeframe_values(sentence)
            if not values:
                continue
            normalised_sentence = _normalise_word_timeframes(sentence)
            if not _TIMEFRAME_TIE_RE.search(normalised_sentence):
                continue
            if _UNSUPPORTED_WORD_TIMEFRAME_RE.search(sentence):
                continue
            if re.search(
                r"\bgo(?:ing)?\s+(?:right\s+)?(?:on\s+)?into\b", sentence, re.I
            ) and not re.search(
                r"\bwant\s+you\s+to\s+go\s+into\s+your\b", sentence, re.I
            ):
                continue
            within_local = bool(
                is_source
                and bounds
                and sp
                and _span_in_bounds(sp, bounds)
            )
            # Source evidence must be local to the claim quote; distant chart
            # talk from another section is not attached to this claim.
            if is_source and not within_local:
                continue
            if quoted_values and not values <= quoted_values:
                continue
            if _TIMEFRAME_REJECT_RE.search(sentence):
                continue
            if scope_name in ("quote", "context", "description", "source_text"):
                sentence_assets = set(detect_assets(sentence)[0])
                if sentence_assets:
                    if not (sentence_assets & claim_assets):
                        continue
                elif is_source:
                    if not (
                        str(meta.get("source_type") or claim.get("source_type"))
                        == "video"
                        and single_asset_source
                    ) and not (within_local and local_assets <= claim_assets):
                        continue
            if not _context_timeframe_candidate_ok(sentence):
                continue
            candidates.append((sentence, values))
        if not candidates:
            continue
        values = set().union(*(item[1] for item in candidates))
        if len(values) > 1:
            return [], "ambiguous_timeframe"
        timeframe = next(iter(values))
        sentence = candidates[0][0]
        quote, span, span_source = _locate_span(
            scope_name, scope_text, sentence, source_text
        )
        return (
            [
                {
                    "group": GROUP_TIMEFRAME,
                    "field": "timeframe",
                    "value": timeframe,
                    "quote": quote,
                    "span": span,
                    "span_source": span_source,
                    "scope": scope_name,
                }
            ],
            None,
        )
    return [], "no_timeframe_stated"


def _asset_plan(
    claim: dict[str, Any],
    meta: dict[str, Any],
    source_text: str | None,
) -> tuple[list[dict[str, Any]], str | None]:
    from .extractor import (
        _CONTEXT_ILLUSTRATIVE_RE,
        _CONTEXT_META_RE,
        _CONTEXT_OTHER_TRADE_RE,
        _CONTEXT_WARNING_RE,
        _context_asset_candidate_ok,
        _context_sentence_is_question_or_advice,
        _explicit_entry_direction,
        detect_assets,
    )
    from .policy import detect_policy_reason

    for scope_name, scope_text in _scope_texts(claim, meta, source_text):
        if scope_name == "source_text":
            # Only the nearest explicit labelled asset line is used from the
            # full source; arbitrary transcript ticker words are not guessed.
            from .extractor import _find_quote_span

            quote_span = _find_quote_span(
                scope_text, str(claim.get("quoted_text") or "")
            )
            if quote_span is None:
                continue
            labelled: list[
                tuple[int, int, int, str, list[str], str | None]
            ] = []
            for match in _LABELLED_ASSET_RE.finditer(scope_text):
                assets, asset_class = detect_assets(match.group(1))
                if not assets:
                    continue
                quote = match.group(0).strip()
                start = match.start() + match.group(0).find(quote)
                end = start + len(quote)
                if end <= quote_span[0]:
                    distance = quote_span[0] - end
                elif start >= quote_span[1]:
                    distance = start - quote_span[1]
                else:
                    distance = 0
                labelled.append(
                    (distance, start, end, quote, assets, asset_class)
                )
            if not labelled:
                # No explicit labelled line: use a nearby single-asset topic
                # sentence only (bounded window around the claim quote).
                sentences = _split_sentences(scope_text)
                spans = _aligned_sentence_spans(sentences, scope_text)
                qspan = [int(quote_span[0]), int(quote_span[1])]
                prose = str(
                    meta.get("source_type") or claim.get("source_type") or ""
                ) in ("blog", "telegram", "post")
                bounds = _source_local_bounds(
                    scope_text, qspan, prose=prose, video_window=1200
                )
                window = [
                    (sentence, sp)
                    for sentence, sp in zip(sentences, spans)
                    if sp and _span_in_bounds(sp, bounds)
                ]
                if not window:
                    continue
                window_assets: set[str] = set()
                for sentence, _sp in window:
                    window_assets.update(detect_assets(sentence)[0])
                if len(window_assets) > 1:
                    return [], "ambiguous_asset"
                entry_dir = _explicit_entry_direction(
                    str(claim.get("entry_rule") or claim.get("quoted_text") or "")
                )
                local_candidates: list[
                    tuple[int, str, list[str], str | None]
                ] = []
                for sentence, sp in window:
                    if _spans_overlap(sp, qspan):
                        continue
                    assets, asset_class = detect_assets(sentence)
                    if len(set(assets)) != 1:
                        continue
                    if window_assets and not window_assets <= set(assets):
                        continue
                    if not (
                        _context_asset_candidate_ok(sentence, assets)
                        or _asset_topic_statement(sentence)
                    ):
                        continue
                    if (
                        _sentence_is_question_or_advice(sentence)
                        or _CONTEXT_OTHER_TRADE_RE.search(sentence)
                        or detect_policy_reason(sentence)
                    ):
                        continue
                    if (
                        _CONTEXT_META_RE.search(sentence)
                        or _CONTEXT_ILLUSTRATIVE_RE.search(sentence)
                        or _CONTEXT_WARNING_RE.search(sentence)
                        or _ASSET_ILLUSTRATIVE_RE.search(sentence)
                    ):
                        continue
                    sentence_dir = _explicit_entry_direction(sentence)
                    if (
                        entry_dir in ("long", "short")
                        and sentence_dir in ("long", "short", "both")
                        and sentence_dir != entry_dir
                    ):
                        continue
                    local_candidates.append(
                        (_span_distance(sp, qspan), sentence, assets, asset_class)
                    )
                if not local_candidates:
                    continue
                local_candidates.sort(key=lambda item: item[0])
                _distance, sentence, assets, asset_class = local_candidates[0]
                quote, span, span_source = _locate_span(
                    "source_text", scope_text, sentence, source_text
                )
                return (
                    [
                        {
                            "group": GROUP_ASSETS,
                            "field": "assets",
                            "value": [assets[0]],
                            "asset_class": asset_class,
                            "quote": quote,
                            "span": span,
                            "span_source": span_source,
                            "scope": "source_text",
                        }
                    ],
                    None,
                )
            preceding = [item for item in labelled if item[1] <= quote_span[0]]
            pool = preceding or labelled
            best_distance = min(item[0] for item in pool)
            nearest = [item for item in pool if item[0] == best_distance]
            nearest_assets: list[str] = []
            for item in nearest:
                for asset in item[4]:
                    if asset not in nearest_assets:
                        nearest_assets.append(asset)
            if len(nearest_assets) > 1:
                return [], "ambiguous_asset"
            _, start, end, quote, assets, asset_class = nearest[0]
            return (
                [
                    {
                        "group": GROUP_ASSETS,
                        "field": "assets",
                        "value": [nearest_assets[0]],
                        "asset_class": asset_class,
                        "quote": quote,
                        "span": [start, end],
                        "span_source": "source_text",
                        "scope": scope_name,
                    }
                ],
                None,
            )
        candidates: list[tuple[str, list[str], str | None]] = []
        seen_assets: list[str] = []
        for sentence in _split_sentences(scope_text):
            assets, asset_class = detect_assets(sentence)
            if not assets:
                continue
            if scope_name in ("quote", "context"):
                if (
                    _CONTEXT_OTHER_TRADE_RE.search(sentence)
                    or _context_sentence_is_question_or_advice(sentence)
                ):
                    continue
                if not (
                    _context_asset_candidate_ok(sentence, assets)
                    or _asset_topic_statement(sentence)
                ):
                    continue
                if scope_name == "context" and not _ASSET_STRICT_ACTION_RE.search(sentence):
                    continue
            if scope_name == "description":
                if (
                    _CONTEXT_OTHER_TRADE_RE.search(sentence)
                    or _context_sentence_is_question_or_advice(sentence)
                ):
                    continue
            candidates.append((sentence, assets, asset_class))
            for asset in assets:
                if asset not in seen_assets:
                    seen_assets.append(asset)
        if not candidates:
            continue
        if len(seen_assets) > 1:
            return [], "ambiguous_asset"
        sentence, assets, asset_class = next(
            item for item in candidates if seen_assets[0] in item[1]
        )
        quote, span, span_source = _locate_span(
            scope_name, scope_text, sentence, source_text
        )
        return (
            [
                {
                    "group": GROUP_ASSETS,
                    "field": "assets",
                    "value": [seen_assets[0]],
                    "asset_class": asset_class,
                    "quote": quote,
                    "span": span,
                    "span_source": span_source,
                    "scope": scope_name,
                }
            ],
            None,
        )
    return [], "no_asset_stated"


def _exit_stop_plan(
    claim: dict[str, Any],
    meta: dict[str, Any],
    source_text: str | None,
    *,
    prose: bool,
) -> tuple[list[dict[str, Any]], str | None]:
    from .extractor import (
        _CONTEXT_OTHER_TRADE_RE,
        _context_sentence_is_question_or_advice,
        analyze_rule_sentences,
        detect_assets,
        split_sentences,
    )
    from .policy import detect_policy_reason

    guard_assets = set(str(a) for a in (claim.get("assets") or []))
    strikes: list[tuple[str, dict[str, Any], dict[str, Any], str, str]] = []
    exits: list[tuple[str, dict[str, Any], dict[str, Any], str, str]] = []

    def plausible_stop(block: dict[str, Any]) -> bool:
        kind = block.get("block")
        value = block.get("value")
        indicator = block.get("indicator")
        operator = block.get("operator")
        if kind == "percentage":
            return value is not None and 0 < float(value) <= 50
        if kind == "atr":
            return value is not None and float(value) > 0
        if kind == "indicator":
            return bool(indicator)
        if kind == "price_level":
            if value is not None:
                return True
            return bool(
                operator in ("above", "below")
                and indicator in _NAMED_LEVEL_INDICATORS
            )
        return False

    def plausible_exit(block: dict[str, Any]) -> bool:
        kind = block.get("block")
        value = block.get("value")
        indicator = block.get("indicator")
        operator = block.get("operator")
        if kind == "r_multiple":
            return value is not None and float(value) > 0
        if kind == "percentage":
            return value is not None and 0 < float(value) <= 100
        if kind == "price_level":
            if value is not None:
                return True
            return bool(indicator in _NAMED_LEVEL_INDICATORS)
        if kind in ("indicator", "exit_condition"):
            if indicator in (None, "price", "level", "entry"):
                return False
            return bool(operator in ("above", "below") or value is not None)
        return False

    def consider(sentence: str, scope_name: str, scope_text: str) -> None:
        if not sentence.strip():
            return
        if (
            detect_policy_reason(sentence)
            or _CONTEXT_OTHER_TRADE_RE.search(sentence)
            or _sentence_is_question_or_advice(sentence)
        ):
            return
        sentence_assets, _ = detect_assets(sentence)
        if (
            sentence_assets
            and guard_assets
            and not set(sentence_assets) <= guard_assets
        ):
            return
        ran = analyze_rule_sentences([sentence], prose=prose)
        stop = ran.get("stop_normalised") if ran.get("has_stop") else None
        target = (
            ran.get("target_normalised") if ran.get("has_target_or_exit") else None
        )
        if stop and plausible_stop(stop):
            strikes.append((sentence, stop, ran, scope_name, scope_text))
        if target and plausible_exit(target):
            exits.append((sentence, target, ran, scope_name, scope_text))

    # The claim's own quote/context first; then the bounded local source window
    # around the claim quote (never a distant section or title/description).
    for scope_name, scope_text in _scope_texts(
        claim, meta, source_text, include_source=False
    ):
        if scope_name not in ("quote", "context"):
            continue
        for sentence in split_sentences(scope_text):
            consider(sentence, scope_name, scope_text)

    raw_source = str(source_text or "")
    if raw_source:
        qspan = _quote_span(raw_source, claim)
        if qspan is not None:
            source_sentences = split_sentences(raw_source)
            source_spans = _aligned_sentence_spans(source_sentences, raw_source)
            asset_sets = [set(detect_assets(s)[0]) for s in source_sentences]
            prose = str(
                meta.get("source_type") or claim.get("source_type") or ""
            ) in ("blog", "telegram", "post")
            bounds = _source_local_bounds(
                raw_source, qspan, prose=prose, video_window=1010
            )
            quote_assets: set[str] = set()
            for sentence_assets, sp in zip(asset_sets, source_spans):
                if sp and _spans_overlap(sp, qspan):
                    quote_assets.update(sentence_assets)
            skip_source = False
            if not quote_assets:
                preceding_quote_assets: set[str] | None = None
                for prev in range(len(source_sentences) - 1, -1, -1):
                    prev_span = source_spans[prev]
                    if (
                        prev_span
                        and prev_span[1] <= qspan[0]
                        and asset_sets[prev]
                    ):
                        preceding_quote_assets = asset_sets[prev]
                        break
                if (
                    preceding_quote_assets
                    and guard_assets
                    and not preceding_quote_assets <= guard_assets
                ):
                    skip_source = True
            if not skip_source:
                for index, (sentence, sp) in enumerate(
                    zip(source_sentences, source_spans)
                ):
                    if sp is None:
                        continue
                    if _spans_overlap(sp, qspan) or not _span_in_bounds(sp, bounds):
                        continue
                    sent_assets = asset_sets[index]
                    if sent_assets and guard_assets and not sent_assets <= guard_assets:
                        continue
                    if not sent_assets:
                        preceding_assets: set[str] | None = None
                        for prev in range(index - 1, -1, -1):
                            prev_span = source_spans[prev]
                            if (
                                prev_span
                                and _span_in_bounds(prev_span, bounds)
                                and asset_sets[prev]
                            ):
                                preceding_assets = asset_sets[prev]
                                break
                        if (
                            preceding_assets
                            and guard_assets
                            and not preceding_assets <= guard_assets
                        ):
                            continue
                    consider(sentence, "source_text", raw_source)

    def unique(items: list[tuple[str, dict[str, Any], dict[str, Any], str, str]]):
        seen: dict[str, tuple[str, dict[str, Any], dict[str, Any], str, str]] = {}
        for item in items:
            signature = json.dumps(item[1], sort_keys=True, ensure_ascii=False)
            if signature not in seen:
                seen[signature] = item
        return list(seen.values())

    unique_stops = unique(strikes)
    unique_exits = unique(exits)
    fills: list[dict[str, Any]] = []
    if len(unique_stops) == 1:
        sentence, block, _ran, scope_name, scope_text = unique_stops[0]
        quote, span, span_source = _locate_span(
            scope_name, scope_text, sentence, source_text
        )
        fills.append(
            {
                "group": GROUP_EXIT_STOP,
                "field": "stop_rule",
                "value": block,
                "quote": quote,
                "span": span,
                "span_source": span_source,
                "scope": scope_name,
                "normalised_key": "stop_rule",
            }
        )
    if len(unique_exits) == 1:
        sentence, block, ran, scope_name, scope_text = unique_exits[0]
        quote, span, span_source = _locate_span(
            scope_name, scope_text, sentence, source_text
        )
        field = "target_rule" if ran.get("has_target") else "exit_rule"
        fills.append(
            {
                "group": GROUP_EXIT_STOP,
                "field": field,
                "value": block,
                "quote": quote,
                "span": span,
                "span_source": span_source,
                "scope": scope_name,
                "normalised_key": "target_rule",
            }
        )
    if fills:
        return fills, None
    if len(unique_stops) > 1 or len(unique_exits) > 1:
        return [], "ambiguous_exit_or_stop"
    return [], "no_exit_or_stop_stated"


def evaluate_gap_fill(
    claim: dict[str, Any],
    meta: dict[str, Any],
    source_text: str | None,
    *,
    prose: bool = False,
) -> dict[str, Any]:
    """Return fill events and a written reason without mutating the claim."""
    group = missing_field_group(claim)
    if group is None:
        return {"group": None, "fills": [], "reason": "not_one_field_short"}
    if group == GROUP_TIMEFRAME:
        fills, reason = _timeframe_plan(claim, meta, source_text)
    elif group == GROUP_ASSETS:
        fills, reason = _asset_plan(claim, meta, source_text)
    else:
        fills, reason = _exit_stop_plan(
            claim, meta, source_text, prose=prose
        )
    return {"group": group, "fills": fills, "reason": reason}


def apply_gap_fills(
    claim: dict[str, Any],
    meta: dict[str, Any],
    source_text: str | None,
    *,
    prose: bool = False,
) -> dict[str, Any]:
    """Apply deterministic fills in place and return the fill decision."""
    decision = evaluate_gap_fill(claim, meta, source_text, prose=prose)
    fills = decision.get("fills") or []
    if not fills:
        return decision
    field_sources = claim.get("field_sources")
    if not isinstance(field_sources, dict):
        field_sources = {}
        claim["field_sources"] = field_sources
    normalised = claim.get("rules_normalised")
    if not isinstance(normalised, dict):
        normalised = {}
        claim["rules_normalised"] = normalised
    for fill in fills:
        field = str(fill["field"])
        field_sources[field] = {
            "source": "stored_text",
            "quote": str(fill["quote"]),
            "span": list(fill["span"]),
            "span_source": str(fill["span_source"]),
        }
        if field == "timeframe":
            claim["timeframe"] = fill["value"]
            normalised["timeframe"] = fill["value"]
        elif field == "assets":
            claim["assets"] = list(fill["value"])
            claim["asset_class"] = claim.get("asset_class") or fill.get("asset_class")
            normalised["asset"] = list(fill["value"])[0]
        elif field == "stop_rule":
            claim["stop_rule"] = fill["quote"]
            normalised["stop_rule"] = fill["value"]
        elif field in ("exit_rule", "target_rule"):
            claim[field] = fill["quote"]
            normalised["target_rule"] = fill["value"]
    claim["field_source"] = "stored_text"
    claim["field_source_sentence"] = str(fills[0]["quote"])
    return decision
