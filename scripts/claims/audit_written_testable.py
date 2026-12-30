#!/usr/bin/env python3
"""Audit the 22 written-post claims marked testable before the strict pass.

The list and old records come from commit 7f3d5cde, the last commit that stored
those 22 written-post testable claims. Commit 035ff320 already contains the
strict two-sentence pass and stores 0 testable claims for the same source
posts. Stored post text is read from 035ff320 so the evidence is fixed.

Run: PYTHONPATH=src .venv/bin/python scripts/claims/audit_written_testable.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from claims.extractor import (  # noqa: E402
    _sentence_spans,
    extract_claims,
    lookup_context_sentences,
    split_sentences,
    window_sentences,
)

OLD_COMMIT = "7f3d5cde"
STRICT_COMMIT = "035ff320"
DEFAULT_OUT = ROOT / "data" / "claims" / "audit_written_testable_22.json"

# Old written-source testable claims in stored row order.
OLD_CLAIM_IDS = [
    "433b5b021f093656",
    "ec55f6b3333ba724",
    "0c4d17086333369a",
    "cf461dcc67c71af3",
    "0ec1f05a43771b83",
    "47cd9c3fe1434001",
    "4f54d6ae617af738",
    "a2eaf407044f6af7",
    "bf79b6784c139509",
    "c3c0cf2d0e903439",
    "db7d3334a3ea1ee4",
    "f404427bb63f1bae",
    "07f088d18bd5b6ca",
    "3072ae430fb1c962",
    "37ea56377f96bfda",
    "b57653de6ad0f4c3",
    "bea65cf62d7fb2e1",
    "56e1ad175eecad89",
    "7a45881e132db95b",
    "ea15245325a74695",
    "f9a09c7af7ab89d5",
    "15c845217dff2ee2",
]

SOURCE_PATHS = {
    "c9dda35f4b9a72c9": "data/blog/financial-wisdom/c9dda35f4b9a72c9.json",
    "363716ee16a76141": "data/blog/financial-wisdom/363716ee16a76141.json",
    "cff7942bd92c7e37": "data/blog/laofeng-trading/cff7942bd92c7e37.json",
    "e9bd3298ed23bda3": "data/blog/laofeng-trading/e9bd3298ed23bda3.json",
    "b783b48b1ad60250": "data/blog/laofeng-trading/b783b48b1ad60250.json",
    "ac5695de85a7b8dd": "data/blog/laofeng-trading/ac5695de85a7b8dd.json",
    "da1ca5be1c473458": "data/blog/stockwe/da1ca5be1c473458.json",
}

# Sentence indices in split_sentences(stored post text at 035ff320).
# The quote text is read from the stored post, not typed here.
FIELD_SENTENCES: dict[str, dict[str, list[int]]] = {
    "433b5b021f093656": {"entry": [87, 88], "stop": [105], "asset": [109], "timeframe": [90]},
    "ec55f6b3333ba724": {"entry": [87, 88], "stop": [105], "asset": [109], "timeframe": [90]},
    "0c4d17086333369a": {"entry": [105], "stop": [93], "asset": [111], "timeframe": [111]},
    "cf461dcc67c71af3": {"entry": [135], "stop": [141], "asset": [111], "timeframe": [111]},
    "0ec1f05a43771b83": {
        "entry": [116],
        "stop": [181],
        "target": [183],
        "asset": [185],
        "timeframe": [127],
    },
    "47cd9c3fe1434001": {
        "entry": [219],
        "stop": [181, 205],
        "target": [183],
        "asset": [239],
        "timeframe": [242],
    },
    "4f54d6ae617af738": {"entry": [109], "stop": [181], "asset": [63], "timeframe": [127]},
    "a2eaf407044f6af7": {
        "entry": [202],
        "stop": [205],
        "target": [183],
        "asset": [239],
        "timeframe": [242],
    },
    "bf79b6784c139509": {
        "entry": [173],
        "stop": [181],
        "target": [183],
        "asset": [185, 239],
        "timeframe": [242],
    },
    "c3c0cf2d0e903439": {
        "entry": [88],
        "stop": [26, 27],
        "asset": [63],
        "timeframe": [127],
    },
    "db7d3334a3ea1ee4": {
        "entry": [208],
        "stop": [205],
        "target": [183],
        "asset": [239],
        "timeframe": [242],
    },
    "f404427bb63f1bae": {
        "entry": [157],
        "exit": [156],
        "asset": [153],
        "timeframe": [192],
    },
    "07f088d18bd5b6ca": {
        "entry": [161],
        "stop": [161],
        "target": [156],
        "asset": [202],
        "timeframe": [202],
    },
    "3072ae430fb1c962": {
        "entry": [123],
        "stop": [125],
        "target": [156],
        "asset": [120],
        "timeframe": [121],
    },
    "37ea56377f96bfda": {
        "entry": [180],
        "stop": [125, 136],
        "target": [156],
        "asset": [202],
        "timeframe": [202],
    },
    "b57653de6ad0f4c3": {
        "entry": [111],
        "stop": [125, 136],
        "target": [156],
        "asset": [113],
        "timeframe": [118],
    },
    "bea65cf62d7fb2e1": {
        "entry": [98],
        "stop": [125, 136],
        "target": [156],
        "asset": [113, 144],
        "timeframe": [107],
    },
    "56e1ad175eecad89": {
        "entry": [93],
        "stop": [94],
        "asset": [102],
        "timeframe": [53],
    },
    "7a45881e132db95b": {
        "entry": [86, 88],
        "stop": [94, 107],
        "asset": [102],
        "timeframe": [53],
    },
    "ea15245325a74695": {
        "entry": [88, 93],
        "stop": [94],
        "asset": [102],
        "timeframe": [53],
    },
    "f9a09c7af7ab89d5": {
        "entry": [106],
        "stop": [107],
        "asset": [117],
        "timeframe": [53],
    },
    "15c845217dff2ee2": {
        "entry": [107],
        "exit": [108, 111],
        "target": [108, 111],
        "asset": [105],
        "timeframe": [140],
    },
}

VERDICTS: dict[str, tuple[str, str]] = {
    "433b5b021f093656": (
        "field from another trade",
        "Asset NVDA comes from the later NVIDIA example at 1,039 chars (>750). Stop <15% is at 877 chars (>750). Entry combines a market comment and a heading, not a trigger. New extractor: not_testable (no asset/timeframe).",
    ),
    "ec55f6b3333ba724": (
        "field from another trade",
        "Asset NVDA comes from the later NVIDIA example at 999 chars (>750). Stop <15% is at 837 chars (>750). Entry is a heading plus a market comment. New extractor: not_testable (no asset/timeframe).",
    ),
    "0c4d17086333369a": (
        "other",
        "Claim sentence says institutions cannot enter quickly; it is not a trade rule. QQQ and 'daily' come from the market-filter sentence at 313 chars; '10-day EMA' matches the daily timeframe pattern by mistake. New extractor: not_testable.",
    ),
    "cf461dcc67c71af3": (
        "missing field",
        "Claim is a definition of an Episodic Pivot. QQQ and 'daily' come from the QQQ market-filter sentence at 1,017 chars (>750); stop quote at 375 is the opening-range-breakout FAQ answer and is not filled by the new strict check. New extractor: not_testable (no asset/timeframe).",
    ),
    "0ec1f05a43771b83": (
        "field from another trade",
        "Asset EURUSD comes from a hypothetical example at 983 chars (>750). Stop (905) and target (937) are outside +/-750. '1m' comes from a warning not to stare at 1-minute or 5-minute charts at 153. Entry '再考虑入场' is a fragment.",
    ),
    "47cd9c3fe1434001": (
        "other",
        "Claim is an item in the 'common mistakes' warning list ('看到 FVG 就直接入场'); the new warning-list guard rejects context fills. Asset GOLD is from an audience list (242), timeframe daily from '每天频繁交易' (287), stop/target from other sections.",
    ),
    "4f54d6ae617af738": (
        "other",
        "Entry is a fragment ('而是作为回调入场区域'). Asset LH is the lower-high abbreviation, not ticker LH (684). '1m' comes from the 1-minute/5-minute warning (228). Stop is at 980 chars (>750).",
    ),
    "a2eaf407044f6af7": (
        "missing field",
        "Asset GOLD is from an audience list (570), timeframe daily from '每天频繁交易' (615), and entry '就可以开始规划空头入场' is advice, not a concrete trigger. Stop (86) and target (179) are present, but the new strict checks leave missing asset, timeframe and entry. New extractor: not_testable.",
    ),
    "bf79b6784c139509": (
        "field from another trade",
        "Entry is a warning not to chase fast candles (65). Asset EURUSD is a hypothetical example (252) and GOLD is from an audience list (1,031); 'daily' is from '每天频繁交易' (1,076 >750). Stop (174) and target (206) are generic section lines. New extractor: not_testable.",
    ),
    "c3c0cf2d0e903439": (
        "missing field",
        "Stop is at 762/772 chars (>750) from the generic support/resistance stop definitions. Asset LH is the lower-high abbreviation (358); '1m' comes from the 1-minute/5-minute warning (552); entry only says to watch for a short opportunity (1).",
    ),
    "db7d3334a3ea1ee4": (
        "other",
        "Entry is negated: 'the point is not to short on seeing FVG'. Asset GOLD is from an audience list (417); timeframe daily from '每天频繁交易' (462); target from a general section (361). Stop is from the same short model (35), but the entry is not affirmative.",
    ),
    "f404427bb63f1bae": (
        "other",
        "Claim is an FTMO prohibited-conduct rule, not a trading strategy. 'CME' is the exchange (24); 'daily' comes from 'Daily Loss' at 777 chars (>750). Entry and exit are prohibited behaviours. No stop or target.",
    ),
    "07f088d18bd5b6ca": (
        "other",
        "Claim is a review checklist ('record entry basis and stop distance'), not an entry or stop rule. Asset PM and timeframe 1h come from 'last hour range' at 786 chars (>750); PM is pre-market range, not ticker PM. Target is at 55.",
    ),
    "3072ae430fb1c962": (
        "missing field",
        "Entry 'after confirmation' has no concrete trigger. Asset PM is pre-market range, not ticker PM (29). Stop (16) and target (570) are from the same model, and old 5m is at 16; the new extractor keeps this as partly_testable, missing asset and entry condition.",
    ),
    "37ea56377f96bfda": (
        "other",
        "Claim is a warning ('before entry I do not know which pool'), not an entry action. Stop combines long and short stops at 997/781 chars (>750). Asset PM (435) is pre-market range and timeframe 1h (435) is last-hour range, not chart timeframe. New extractor: not_testable.",
    ),
    "b57653de6ad0f4c3": (
        "field from another trade",
        "Entry is negated ('cannot buy just because price is at a discount'). Stop combines short-model stop above the swing high (255) and long-model stop below the swing low (469); the long claim takes the opposite-side stop. Asset PM (18) is pre-market range; timeframe 1h (106) is last-hour range; target 809 >750.",
    ),
    "bea65cf62d7fb2e1": (
        "field from another trade",
        "Entry is negated ('the point is not to short immediately on a new high'). Old 5m quote (123) is from the separate bullish scenario ('偏多场景...向上突破'). Stop combines both sides (456/670); asset PM (219) is pre-market and NQ (821 >750) is from a section heading; target 1,010 >750.",
    ),
    "56e1ad175eecad89": (
        "missing field",
        "Timeframe 'weekly' comes from '周线或日内区间有重叠' (612), which names both weekly and intraday/daily; the strict same-trade check rejects the ambiguity. Asset quote lists NQ, ES or YM (127), three markets; old record kept NQ/ES. Entry '才有理由考虑做多' (1) is conditional and vague; stop (0) is a valid long stop. No exit or target.",
    ),
    "7a45881e132db95b": (
        "field from another trade",
        "Entry combines a negation ('not a standalone entry signal', 6) and a vague instruction (0). Stop combines the long stop (74) and the opposite short stop (341). Asset quote lists NQ, ES or YM (225); timeframe '周线或日内' is ambiguous (528); no exit or target.",
    ),
    "ea15245325a74695": (
        "missing field",
        "Timeframe 'weekly' comes from '周线或日内区间有重叠' (572), ambiguous between weekly and intraday/daily. Asset quote lists NQ, ES or YM (177). Entry combines two vague clauses (34 and 17); stop (26) is a valid long stop; no exit or target.",
    ),
    "f9a09c7af7ab89d5": (
        "other",
        "Entry is negated ('do not short early on entering premium'). Timeframe 'weekly' is at 864 chars (>750) and '周线或日内' is ambiguous. Asset quote is the general comparison instruction listing NQ, ES and YM (179), not one trade asset. Stop (3) is a valid short stop; no exit or target.",
    ),
    "15c845217dff2ee2": (
        "no exit",
        "Claim is an analyst rating and price target, not an executable trade. Exit/target quote is average target $393.96 and highest target $515 (0/34), not an exit rule; no stop. 'daily' comes from promotional '每天处理海量股票数据' at 546, not a chart timeframe. New extractor: partly_testable missing timeframe.",
    ),
}


def git_show(ref: str, path: str) -> str:
    return subprocess.check_output(["git", "show", f"{ref}:{path}"], cwd=ROOT, text=True)


def norm(value: str | None) -> str:
    return " ".join(str(value or "").split())


def distance_chars(spans: list[tuple[int, int]], claim_idx: int, other_idx: int) -> int:
    if other_idx == claim_idx:
        return 0
    cs, ce = spans[claim_idx]
    os_, oe = spans[other_idx]
    if oe <= cs:
        return cs - oe
    if os_ >= ce:
        return os_ - ce
    return 0


def find_claim_index(sentences: list[str], quoted_text: str) -> int:
    target = norm(quoted_text)
    matched = [
        index
        for index in range(len(sentences))
        if norm(" ".join(window_sentences(sentences, index, before=3, after=3))) == target
    ]
    if len(matched) != 1:
        raise ValueError(f"expected one claim sentence, got {matched}")
    return matched[0]


def audit_rows() -> dict[str, Any]:
    old_tree = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", OLD_COMMIT, "data/claims"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    old_path_by_id = {
        path.rsplit("/", 1)[-1][:-5]: path
        for path in old_tree
        if path.endswith(".json")
    }
    strict_rows = [
        json.loads(line)
        for line in git_show(STRICT_COMMIT, "data/claims/index.jsonl").splitlines()
    ]
    source_ids = set(SOURCE_PATHS)
    strict_source_rows = [row for row in strict_rows if row.get("source_id") in source_ids]

    sources: dict[str, dict[str, Any]] = {}
    current_claims: dict[str, list[dict[str, Any]]] = {}
    for source_id, path in SOURCE_PATHS.items():
        source = json.loads(git_show(STRICT_COMMIT, path))
        sources[source_id] = source
        text = source["text"]
        meta = {
            "channel": source["channel_name"],
            "channel_id": source["channel_id"],
            "source_type": "blog",
            "source_id": source["item_id"],
            "source_url": source.get("source_url") or source.get("url"),
            "published_at": source.get("published_at"),
            "title": source.get("title"),
            "language": source.get("language"),
        }
        current_claims[source_id] = extract_claims(text, meta)

    rows: list[dict[str, Any]] = []
    for claim_id in OLD_CLAIM_IDS:
        old = json.loads(git_show(OLD_COMMIT, old_path_by_id[claim_id]))
        source_id = old["source_id"]
        text = sources[source_id]["text"]
        sentences = split_sentences(text)
        spans = _sentence_spans(sentences, text)
        claim_idx = find_claim_index(sentences, old["quoted_text"])
        lookup_before, lookup_after = lookup_context_sentences(sentences, claim_idx, text)
        lookup_idx = {
            entry["sentence"]: (entry["window"], int(entry["distance_chars"]))
            for entry in lookup_before + lookup_after
        }
        quotes: dict[str, list[dict[str, Any]]] = {}
        for field, indices in FIELD_SENTENCES[claim_id].items():
            items = []
            for sentence_index in indices:
                quote = sentences[sentence_index]
                if norm(quote) not in norm(text):
                    raise ValueError(f"quote not in stored post: {claim_id} {sentence_index}")
                in_window = sentence_index == claim_idx or quote in lookup_idx
                items.append(
                    {
                        "quote": quote,
                        "distance_chars": distance_chars(spans, claim_idx, sentence_index),
                        "sentence_index": sentence_index,
                        "in_new_1500_window": in_window,
                        "window": (
                            "claim_sentence"
                            if sentence_index == claim_idx
                            else (lookup_idx[quote][0] if quote in lookup_idx else None)
                        ),
                    }
                )
            quotes[field] = items

        verdict_category, reason = VERDICTS[claim_id]
        claim_sentence = sentences[claim_idx]
        matching_current = [
            {
                "claim_id": claim["claim_id"],
                "testability": claim["testability"],
                "reason": claim["testability_reason"],
            }
            for claim in current_claims[source_id]
            if norm(claim_sentence) in norm(claim.get("quoted_text"))
        ]
        passes_new_window = any(
            claim["testability"] == "testable" and norm(claim_sentence) in norm(claim.get("quoted_text"))
            for claim in current_claims[source_id]
        )
        rows.append(
            {
                "claim_id": claim_id,
                "source_id": source_id,
                "source_title": old["title"],
                "channel": old["channel"],
                "source_path": SOURCE_PATHS[source_id],
                "claim_sentence": claim_sentence,
                "claim_sentence_index": claim_idx,
                "claim_sentence_span": list(spans[claim_idx]),
                "old_fields": {
                    "assets": old["assets"],
                    "timeframe": old["timeframe"],
                    "direction": old["direction"],
                    "entry": old["entry_rule"],
                    "exit": old["exit_rule"],
                    "stop": old["stop_rule"],
                    "target": old["target_rule"],
                    "context_fill_parts": old["context_fill_parts"],
                    "context_fill_range": old["context_fill_range"],
                },
                "field_quotes": quotes,
                "verdict": "not_testable",
                "strict_check_failed": verdict_category,
                "reason": reason,
                "passes_new_window": passes_new_window,
                "matching_current_claims": matching_current,
            }
        )

    category_counts = Counter(row["strict_check_failed"] for row in rows)
    summary = {
        "old_commit": OLD_COMMIT,
        "strict_commit": STRICT_COMMIT,
        "old_claims": len(rows),
        "genuinely_pass_new_window": sum(1 for row in rows if row["passes_new_window"]),
        "category_counts": dict(sorted(category_counts.items())),
        "strict_source_posts": len(SOURCE_PATHS),
        "strict_source_posts_claims": len(strict_source_rows),
        "strict_source_posts_testable": sum(
            1 for row in strict_source_rows if row.get("testability") == "testable"
        ),
        "current_source_posts_testable": sum(
            1
            for claims in current_claims.values()
            for claim in claims
            if claim["testability"] == "testable"
        ),
    }
    if summary["genuinely_pass_new_window"] != 0:
        raise ValueError("audit expected zero passing rows")
    if summary["strict_source_posts_testable"] != 0:
        raise ValueError("035ff320 should store zero testable claims on these source posts")
    if summary["current_source_posts_testable"] != 0:
        raise ValueError("current extractor should store zero testable claims on these source posts")
    return {"summary": summary, "rows": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    payload = audit_rows()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
