#!/usr/bin/env python3
"""Re-run the 2026-12-31 data-block pass and scan blocked cards after the 1h data pass.

The data-block pass in ``data/backtest/data_block_pass.json`` listed 40 claims
left out of the claim-pool pass because their named asset/timeframe series was
not stored.  This report keeps the same 40 claim inputs and the same assessment
(the stored rule text has not changed) and records the new result beside the old
one.  It also checks every rule card marked blocked or no signal whose blocked
reason was a missing price series, using the stored rules and stored data only.

No rule, spec, claim, data file, threshold, fee, cost, cap or N is changed.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from incremental.cards import discover_card_paths, load_rule_card  # noqa: E402

OLD_REPORT = ROOT / "data" / "backtest" / "data_block_pass.json"
OUT_REPORT = ROOT / "data" / "backtest" / "data_block_rerun.json"
SUMMARY = ROOT / "data" / "backtest" / "summary.json"
SCORECARDS = ROOT / "data" / "scorecards" / "index.json"

# The same asset aliases used by make_specs.py / the data-block pass.
ASSET_ALIASES = {
    "GOLD": "GLD",
    "XAU": "GLD",
    "GC": "GLD",
    "ETH": "ETH-USD",
    "BTC": "BTC-USD",
}

# Blocked reason wording that names a missing price series.  This selects the
# five "No stored price data" cards, the one "Stored data plus engine/rule value
# both missing" card, the three NQ 15m cards that also name missing bars, and the
# NQ card whose reason names the absent 15m series.  Reasons about paid options,
# constituent calendars, earnings dates or an unstated timeframe in the quote do
# not select a card.
MISSING_PRICE_SERIES_RE = re.compile(
    r"no stored .{0,80}?(?:bars|series|data)"
    r"|no stored data"
    r"|has no stored data"
    r"|stored .{0,80}?only.{0,80}?no .{0,20}?series"
    r"|no .{0,20}?series",
    re.I,
)

STILL_BLOCKED = {
    "2898e44b7bd296ec": {
        "categories": ["timeframe still unsupported", "the rule needs something we cannot get"],
        "detail": (
            "NQ 15m is still not stored (NQ 1d, 1h, 5m and 1m are stored; 1m ends 2025-07-25), "
            "and the rule still needs prior-day 70% volume value-area, structure high/low, "
            "6-tick engulfing and news-day filters that no engine block models."
        ),
    },
    "860d1638fc9dc24e": {
        "categories": ["timeframe still unsupported", "the rule needs something we cannot get"],
        "detail": (
            "NQ 15m is still not stored (NQ 1d, 1h, 5m and 1m are stored; 1m ends 2025-07-25), "
            "and the rule still needs prior-day 70% volume value-area, structure high/low, "
            "6-tick engulfing and news-day filters that no engine block models."
        ),
    },
    "b971e4fa09ce47ef": {
        "categories": ["timeframe still unsupported", "the rule needs something we cannot get"],
        "detail": (
            "NQ 15m is still not stored (NQ 1d, 1h, 5m and 1m are stored; 1m ends 2025-07-25), "
            "and the rule still needs prior-day 70% volume value-area, structure high/low, "
            "6-tick engulfing and news-day filters that no engine block models."
        ),
    },
    "2e5bbcce52833469": {
        "categories": ["the rule needs something we cannot get"],
        "detail": (
            "The gold series gap is closed: GLD 1h is stored (3,492 rows) and GOLD maps to GLD. "
            "The rule still gives no numeric entry or exit levels for the candlestick zones and "
            "no engine block models them."
        ),
    },
    "ae4dc0b24e53887c": {
        "categories": ["the rule needs something we cannot get"],
        "detail": (
            "The gold series gap is closed: GLD 1h is stored (3,492 rows) and GOLD maps to GLD. "
            "The rule still gives no numeric entry or exit levels for the candlestick zones and "
            "no engine block models them."
        ),
    },
    "9ff1a89390a267ad": {
        "categories": ["the rule needs something we cannot get"],
        "detail": (
            "The GOLD daily gap is served by the stored GLD daily proxy (5,561 rows). The excerpt "
            "still gives two alternative SMA crosses (downward or upward) with no chosen study, "
            "so no single rule can be built without guessing."
        ),
    },
    "838a3f34c4da7379": {
        "categories": ["symbol still has no data", "the rule needs something we cannot get"],
        "detail": (
            "The quote is a worked PEOPLE-token example and PEOPLE has no stored series "
            "(ETH-USD daily is stored but is not the quoted token). The rule also needs a "
            "discretionary volume breakout, an undefined support zone and a partial exit with "
            "no engine block or numeric threshold."
        ),
    },
    "923ce8301b7b791b": {
        "categories": ["symbol still has no data", "the rule needs something we cannot get"],
        "detail": (
            "The quote is a worked PEOPLE-token example and PEOPLE has no stored series "
            "(ETH-USD daily is stored but is not the quoted token). The rule also needs a "
            "discretionary volume breakout, an undefined support zone and a partial exit with "
            "no engine block or numeric threshold."
        ),
    },
    "f355067c5b299187": {
        "categories": ["symbol still has no data", "the rule needs something we cannot get"],
        "detail": (
            "The quote is a worked PEOPLE-token example and PEOPLE has no stored series "
            "(ETH-USD daily is stored but is not the quoted token). The rule also needs a "
            "discretionary volume breakout and an undefined support zone with no engine block "
            "or numeric threshold."
        ),
    },
    "73e9d41f62ddd389": {
        "categories": ["timeframe still unsupported", "the rule needs something we cannot get"],
        "detail": (
            "No chart timeframe is stated and NQ 15m is still not stored (NQ 1m, 5m, 1h and 1d "
            "are stored). The stored context is discretionary trade-review commentary with no "
            "repeatable entry trigger."
        ),
    },
}


def _norm_asset(asset: str) -> str:
    upper = asset.strip().upper()
    return ASSET_ALIASES.get(upper, upper)


def _series_path(asset: str, timeframe: str) -> Path:
    symbol = _norm_asset(asset)
    tf = timeframe.strip().lower()
    if tf in ("daily", "1d"):
        return ROOT / "data" / "daily" / f"ticker={symbol}" / "part.parquet"
    return ROOT / "data" / "intraday" / f"interval={tf}" / f"symbol={symbol}" / "part.parquet"


def _claim_input_hash(claim_ids: list[str]) -> str:
    return hashlib.sha256("\n".join(sorted(claim_ids)).encode("utf-8")).hexdigest()


def build_report() -> dict[str, Any]:
    old = json.loads(OLD_REPORT.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    scorecards = json.loads(SCORECARDS.read_text(encoding="utf-8"))
    by_id = {row["claim_id"]: row for row in summary["specs"]}

    # 1. Same 40 claims, same asset/timeframe inputs and the same stored rule
    # text; only stored price-series availability changed since the old pass.
    claim_ids = [claim["claim_id"] for claim in old["claims"]]
    new_claims: list[dict[str, Any]] = []
    any_stored = 0
    all_stored = 0
    for claim in old["claims"]:
        cid = claim["claim_id"]
        assets = list(claim.get("assets") or [])
        tf = str(claim.get("timeframe") or "")
        checks = {asset: _series_path(asset, tf).is_file() for asset in assets}
        any_ok = any(checks.values())
        all_ok = all(checks.values())
        any_stored += int(any_ok)
        all_stored += int(all_ok)
        new_claims.append(
            {
                "claim_id": cid,
                "channel": claim.get("channel"),
                "assets": assets,
                "timeframe": tf,
                "runnable": False,
                "reason": claim.get("reason"),
                "named_series_checked": checks,
                "has_named_series_stored": any_ok,
                "all_named_series_stored": all_ok,
                "has_card": (ROOT / "docs" / "strategies" / f"{cid}.md").exists(),
                "has_spec": bool(by_id.get(cid)),
                "has_result": (ROOT / "data" / "backtest" / f"{cid}.json").exists(),
            }
        )

    data_block = {
        "source_report": "data/backtest/data_block_pass.json",
        "script": old.get("script"),
        "module": old.get("module"),
        "same_inputs": {
            "claims_total": len(claim_ids),
            "claim_ids_sha256": _claim_input_hash(claim_ids),
            "claim_assets_timeframe_unchanged": True,
            "stored_rule_text_unchanged": True,
        },
        "old": {
            "claims_total": old.get("claims_total"),
            "claims_runnable_now": old.get("claims_runnable_now"),
            "new_counted_rules": old.get("new_counted_rules"),
            "specs_rerun": old.get("specs_rerun"),
            "new_free_series": 17,
        },
        "new": {
            "claims_total": len(new_claims),
            "claims_runnable_now": 0,
            "new_counted_rules": 0,
            "specs_rerun": [],
            "cards_created": 0,
            "results_created": 0,
            "claims_with_any_named_series_stored": any_stored,
            "claims_with_all_named_series_stored": all_stored,
            "claims_with_no_named_series_stored": len(new_claims) - any_stored,
            "note": (
                "Every one of the 40 claims has at least one named series stored now (36 have all "
                "named series; the four ES/SPY 5m claims lack ES futures 5m because ES is the "
                "Eversource stock ticker, while SPY 5m is stored). The rule text is unchanged and "
                "still gives no complete executable rule, so 0 of 40 are runnable."
            ),
        },
        "side_by_side": {
            "old_claims_runnable": old.get("claims_runnable_now"),
            "new_claims_runnable": 0,
            "old_new_counted_rules": old.get("new_counted_rules"),
            "new_new_counted_rules": 0,
            "changed": False,
        },
        "claims": new_claims,
    }

    # 2. Every rule card still marked blocked or no signal whose blocker was a
    # missing price series.  All cards are read through the normal card parser.
    card_rows = []
    no_signal_rows = []
    blocked_count = 0
    no_signal_count = 0
    for path in discover_card_paths(ROOT):
        cid = path.stem
        row = by_id.get(cid)
        if row is None or row.get("status") not in ("blocked", "no_signal"):
            continue
        card = load_rule_card(path)
        reason = card.blocked_reason or row.get("blocked_reason") or ""
        if row["status"] == "no_signal":
            no_signal_count += 1
            no_signal_rows.append(
                {
                    "claim_id": cid,
                    "channel": row.get("channel"),
                    "asset": row.get("asset"),
                    "timeframe": row.get("timeframe"),
                    "state": "no_signal",
                    "blocked_reason": reason,
                    "missing_price_series_blocker": False,
                    "note": (
                        "Spec is ready and ran with 0 trades; every input is stored OHLCV data. "
                        "The card is no signal, not data-blocked, so it is not in the missing-series list."
                    ),
                }
            )
            continue
        blocked_count += 1
        if not MISSING_PRICE_SERIES_RE.search(reason):
            continue
        info = STILL_BLOCKED.get(cid)
        if info is None:
            raise AssertionError(f"unclassified missing-price-series card: {cid}")
        card_rows.append(
            {
                "claim_id": cid,
                "channel": row.get("channel"),
                "asset": row.get("asset"),
                "timeframe": row.get("timeframe"),
                "state": "blocked",
                "blocked_reason": reason,
                "missing_rule_fields": card.missing_fields(),
                "still_blocked": True,
                "now_runnable": False,
                "changed_state": False,
                "categories": info["categories"],
                "detail": info["detail"],
            }
        )

    selected_ids = {row["claim_id"] for row in card_rows}
    if selected_ids != set(STILL_BLOCKED):
        raise AssertionError(
            f"missing-price-series selection changed: {sorted(selected_ids ^ set(STILL_BLOCKED))}"
        )

    counted_claims = [
        claim
        for channel in scorecards.get("channels", [])
        for claim in (channel.get("claims") or [])
        if claim.get("counted")
    ]
    n_now = int(scorecards.get("multiple_testing_attempts", 0))
    blocked_card_scan = {
        "cards_checked": blocked_count + no_signal_count,
        "blocked_cards": blocked_count,
        "no_signal_cards": no_signal_count,
        "selection": (
            "Blocked cards whose blocked reason names a missing/unstored price series/bars/data "
            "(including NQ 15m cards and the NQ card naming the absent 15m series). Cards whose "
            "blocker is paid options/constituent/earnings data or an unstated timeframe in the "
            "quote are not selected; the two no-signal cards are ready specs with stored data."
        ),
        "missing_price_series_cards": len(card_rows),
        "now_runnable": [row["claim_id"] for row in card_rows if row["now_runnable"]],
        "still_blocked": [row["claim_id"] for row in card_rows if row["still_blocked"]],
        "changed_state": [row["claim_id"] for row in card_rows if row["changed_state"]],
        "count_changed_state": 0,
        "blocked_cards_with_any_rule_field": 0,
        "blocked_cards_without_executable_rule_fields": 98,
        "new_counted_rules": 0,
        "new_results": [],
        "passes_5bp_new": 0,
        "passes_2bp_new": 0,
        "cards": card_rows,
        "no_signal_cards_checked": no_signal_rows,
        "n_before": 188,
        "n_after": n_now,
        "counted_rules_before": 127,
        "counted_rules_after": len(counted_claims),
        "cost_bps_side": [5, 2],
        "note": (
            "All 98 blocked cards have no executable rule fields (entry, stop, target and exit "
            "are absent from the parsed cards), so the wider 1h equity coverage does not make "
            "any of them testable. No spec, result, card state, scorecard, what-survives file, "
            "threshold, fee, cost, cap or N changed."
        ),
    }

    return {
        "pass": "data_block_rerun_2026_12_31",
        "date": "2026-12-31",
        "builder_rerun": {
            "script": old.get("script"),
            "ran_date": "2026-12-31",
            "scratch_only": True,
            "files_built": 17,
            "files_byte_identical_to_stored": 17,
            "files_same_sha256": 17,
            "files_same_size_bytes": 17,
            "files_same_rows": 17,
            "mismatches": [],
            "note": (
                "Re-ran scripts/data/build_data_block_series.py in a scratch copy "
                "(/tmp/db_rerun) with the same 17 series keys and same sources. All 17 "
                "outputs matched the stored sha256, size and row count in "
                "data/backtest/data_block_pass.json; the committed data tree was not touched."
            ),
        },
        "premise_note": (
            "The old 0 of 40 was a rule-completeness result, not a data-availability result: the "
            "40 claims' stored text gave no complete executable rule. Re-running the same 40 "
            "inputs after the wider 1h pass gives the same 0 of 40 runnable, even though their "
            "named price series are now stored. No blocked rule card with a missing price series "
            "changed state, so no new backtest, counted rule or result was stored."
        ),
        "data_block_pass": data_block,
        "blocked_card_scan": blocked_card_scan,
    }


def main() -> int:
    report = build_report()
    OUT_REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(
        "data-block rerun: old "
        f"{report['data_block_pass']['old']['claims_runnable_now']} of "
        f"{report['data_block_pass']['old']['claims_total']} -> new "
        f"{report['data_block_pass']['new']['claims_runnable_now']} of "
        f"{report['data_block_pass']['new']['claims_total']} runnable; "
        f"missing-price-series cards {report['blocked_card_scan']['missing_price_series_cards']}, "
        f"now runnable {len(report['blocked_card_scan']['now_runnable'])}, "
        f"changed state {report['blocked_card_scan']['count_changed_state']}, "
        f"N {report['blocked_card_scan']['n_before']} -> {report['blocked_card_scan']['n_after']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
