"""Prepare the 11 fully stated specs for the missing engine-block pass.

Run from the repo root before the normal claims batch runner::

    .venv/bin/python scripts/backtest/unblock_engine_block_specs.py
    .venv/bin/python scripts/incremental/run_batch.py --max-wall-minutes 25

The script writes complete rule cards for the four buildable groups, removes
their old blocked rows from the batch state, summary and results index so the
normal batch runner treats them as pending, and refines the blocked reason for
the Choppiness Index spec (its stored quote has no exit, stop or target).
It never edits data/claims/ or any cost/threshold/label setting.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from backtest.runner import load_claim  # noqa: E402

SELECTED = [
    "01fafca5333c59e9",
    "19a6d57dc7b6d92e",
    "46e6effcb0c24091",
    "d2f04387456e14c4",
    "df1518b2071234d4",
    "2e1e0800c397265b",
    "76c51c27e9780e8c",
    "c7f82bf75c01585e",
    "9f0f91ea1eff81ac",
    "d8091ed6c11e830d",
    "ef32e11756d8a7b2",
]

CHOPPINESS_ID = "1f566cb1bc01b34c"
CHOPPINESS_REASON = (
    "The 15-day Choppiness Index block now exists, but the stored quote states no exit, stop or "
    "target; its exit_rule field is context-filled from a different Monday-close strategy, so the "
    "rule cannot run without guessing an exit."
)

MONDAY_IDS = SELECTED[0:5]
SHORT_IDS = SELECTED[5:8]
VWAP_ID = "9f0f91ea1eff81ac"
LAST_HOUR_IDS = ["d8091ed6c11e830d", "ef32e11756d8a7b2"]


def _configs() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    monday_basis = {
        "01fafca5333c59e9": (
            'Stored quote: "We buy the S&P 500 at the close on Monday if the market has closed '
            'lower for two consecutive days."'
        ),
        "19a6d57dc7b6d92e": (
            'Stored quote: "today’s close is lower than Friday’s close, and Friday’s close was '
            'lower than Thursday’s close" — two lower closes ending on Monday.'
        ),
        "46e6effcb0c24091": (
            'Stored quote: "today’s close is lower than Friday’s close, and Friday’s close was '
            'lower than Thursday’s close" — two lower closes ending on Monday.'
        ),
        "d2f04387456e14c4": (
            'Stored quote: "Here the weakness has to build over two sessions. The setup buys the '
            'Monday close..." and "Two down closes into Monday".'
        ),
        "df1518b2071234d4": (
            'Stored quote: "the market has to be down two days in a row ending on a Monday. If '
            'that happens, you go long at the Monday close."'
        ),
    }
    monday_exit_basis = (
        'Stored quote: "We exit the position when the close rises above yesterday’s high" / '
        '"You exit when the close is higher than yesterday’s high."'
    )
    for cid in MONDAY_IDS:
        out[cid] = {
            "asset": "SPY",
            "timeframe": "1d",
            "side": "long",
            "venue": "yahoo",
            "entry_timing": "close_of_bar",
            "summary": "Long SPY at the Monday close after two consecutive lower daily closes; exit on a close above yesterday's high.",
            "entry": [
                {
                    "block": "consecutive_lower_closes",
                    "params": {"count": 2, "weekday": 0},
                    "basis": monday_basis[cid],
                }
            ],
            "exit": [
                {
                    "block": "prev_high_exit",
                    "params": {"lookback": 1},
                    "basis": monday_exit_basis,
                }
            ],
            "stop": ("none", "No stop loss is stated in the stored quote."),
            "target": ("none", "No price target is stated; the exit is the previous-high rule."),
            "ambiguity": "Nothing was unclear in the stored quote; the rule was taken as stated, with no default substitution.",
        }

    short_entry_basis = {
        "2e1e0800c397265b": 'Stored quote: "If today’s close is higher than yesterday’s close, short SPY at the close."',
        "76c51c27e9780e8c": 'Stored quote: "If today’s close is higher than yesterday’s close, short SPY at the close."',
        "c7f82bf75c01585e": 'Stored quote: "If today’s close is higher than yesterday’s close, short SPY at the close."',
    }
    for cid in SHORT_IDS:
        out[cid] = {
            "asset": "SPY",
            "timeframe": "1d",
            "side": "short",
            "venue": "yahoo",
            "entry_timing": "close_of_bar",
            "summary": "Short SPY at the close after a higher daily close; cover at the close of the next trading day.",
            "entry": [
                {
                    "block": "close_above_prev_close",
                    "params": {},
                    "basis": short_entry_basis[cid],
                }
            ],
            "exit": [
                {
                    "block": "time_exit",
                    "params": {"bars": 1, "execution": "close"},
                    "basis": 'Stored quote: "Cover the short position at the close of the following trading day."',
                }
            ],
            "stop": ("none", 'Stored quote: "We have no stop-loss..."'),
            "target": ("none", 'Stored quote: "no stop-loss, profit target... or additional entry conditions."'),
            "ambiguity": "Nothing was unclear in the stored quote; the rule was taken as stated, with no default substitution.",
        }

    out[VWAP_ID] = {
        "asset": "QQQ",
        "timeframe": "5m",
        "side": "long",
        "venue": "nasdaq_intraday",
        "entry_timing": "next_open",
        "summary": "QQQ 5m: buy the next open after the first 10:00-13:00 ET bar more than 0.10% below session VWAP and above the prior high, with bottom-40% close and earlier closes under 1% above VWAP; exit next open after a close at least 0.025% above VWAP, else session close.",
        "entry": [
            {
                "block": "session_vwap_reversion",
                "params": {
                    "start_time_et": "10:00",
                    "end_time_et": "13:00",
                    "vwap_discount_pct": 0.10,
                    "range_position_max": 0.40,
                    "earlier_vwap_max_pct": 1.0,
                },
                "basis": (
                    'Stored quote: "From 10:00 to 13:00 Eastern time, find the first five-minute bar '
                    'that finishes more than 0.10% below session VWAP and above the prior bar’s high. '
                    'Buy at the next bar’s open only if the signal bar closes in the bottom 40% of '
                    "the day’s range as observed at that moment and every earlier five-minute close "
                    'was less than 1% above its own session VWAP."'
                ),
            }
        ],
        "exit": [
            {
                "block": "session_vwap_exit",
                "params": {"threshold_pct": 0.025},
                "basis": (
                    'Stored exit rule: "From the entry bar onward, exit at the next bar’s open '
                    'following a close at least 0.025% above VWAP."'
                ),
            },
            {
                "block": "session_end_exit",
                "params": {},
                "basis": (
                    'Stored exit rule: "If that exit never triggers, close the trade at the regular '
                    'session close."'
                ),
            },
        ],
        "stop": ("none", "No stop loss is stated in the stored quote."),
        "target": ("none", "No price target is stated; the exit rules close the trade."),
        "ambiguity": "Nothing was unclear in the stored quote and its stored exit rule; no default substitution.",
    }

    for cid in LAST_HOUR_IDS:
        out[cid] = {
            "asset": "SPY",
            "timeframe": "5m",
            "side": "both",
            "venue": "nasdaq_intraday",
            "entry_timing": "next_open",
            "summary": "SPY 5m: buy the next open after a last-hour low; short the next open after a last-hour high; exit both at 11:30 ET on the entry day.",
            "entry": [
                {
                    "block": "last_hour_extreme_entry",
                    "params": {},
                    "basis": (
                        'Stored quote: "This test buys the next open after a last-hour low and '
                        'tests a short after a last-hour high."'
                    ),
                }
            ],
            "exit": [
                {
                    "block": "time_of_day_exit",
                    "params": {"time_et": "11:30"},
                    "basis": 'Stored quote: "Both trades exit at 11:30 on the entry day."',
                }
            ],
            "stop": ("none", "No stop loss is stated in the stored quote."),
            "target": ("none", "No price target is stated; both trades exit at 11:30."),
            "ambiguity": "Nothing was unclear in the stored quote; the rule was taken as stated, with no default substitution.",
        }
    return out


def _fmt_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return str(value)


def _block_line(block: dict[str, Any]) -> str:
    params = [
        f"{key}={_fmt_value(value)}"
        for key, value in sorted((block.get("params") or {}).items())
    ]
    head = f"`{block['block']}`"
    if params:
        head += " (" + ", ".join(params) + ")"
    return f"{head} — basis: {block['basis']}"


def _card_text(claim: dict[str, Any], cfg: dict[str, Any]) -> str:
    cid = str(claim["claim_id"])
    title = str(claim.get("title") or cid)
    source_url = str(claim.get("source_url") or "")
    source_type = str(claim.get("source_type") or "source")
    published = claim.get("published_at") or "date not recorded in stored metadata"
    quote = " ".join(str(claim.get("quoted_text") or "").split())
    lines = [
        f"# Rule card: {cid} — {title}",
        "",
        f"- **Rule (one line):** {cfg['summary']}",
        f"- **Channel:** {claim.get('channel') or 'unknown'}",
        f"- **Source:** [{title}]({source_url}) ({source_type}), published {published}",
        f'- **Claim quote (stored):** "{quote}"',
        "",
        "## Rule detail",
        "",
        f"- **Asset:** {cfg['asset']}",
        f"- **Timeframe:** {cfg['timeframe']}",
        f"- **Side:** {cfg['side']}",
        f"- **Venue:** {cfg['venue']}",
        f"- **Entry timing:** {cfg['entry_timing']}",
        "- **Rule source:** quoted",
        "",
        "- **Entry:**",
    ]
    for block in cfg["entry"]:
        lines.append(f"  - {_block_line(block)}")
    for label, key in (("Stop", "stop"), ("Target", "target")):
        name, basis = cfg[key]
        lines.append(f"- **{label}:** `{name}` — basis: {basis}")
    lines.append("- **Exit:**")
    for block in cfg["exit"]:
        lines.append(f"  - {_block_line(block)}")
    lines.extend(
        [
            "",
            "## Costs and results",
            "",
            "- **Status:** Ready. Pending backtest.",
            "",
            "## Ambiguity",
            "",
            cfg["ambiguity"],
            "",
            "## Data and links",
            "",
            f"- **Spec:** [specs/{cid}.yaml](../../specs/{cid}.yaml)",
            f"- **Source URL:** {source_url}",
            "",
        ]
    )
    return "\n".join(lines)


def _blocked_card_text(root: Path) -> str:
    spec = yaml.safe_load((root / "specs" / f"{CHOPPINESS_ID}.yaml").read_text(encoding="utf-8")) or {}
    claim = load_claim(root, CHOPPINESS_ID)
    quote = " ".join(str(claim.get("quoted_text") or "").split())
    title = str(claim.get("title") or CHOPPINESS_ID)
    return "\n".join(
        [
            f"# Rule card: {CHOPPINESS_ID} — {title}",
            "",
            f"- **Rule (one line):** Blocked: {CHOPPINESS_REASON}",
            f"- **Channel:** {claim.get('channel') or 'Quantified Strategies'}",
            f"- **Source:** [{title}]({claim.get('source_url') or ''}) ({claim.get('source_type') or 'blog'}), published {claim.get('published_at') or 'n/a'}",
            f'- **Claim quote (stored):** "{quote}"',
            "",
            "## Rule detail",
            "",
            "- **Asset:** GLD",
            "- **Timeframe:** 1d",
            "- **Side:** long",
            "- **Venue:** yahoo",
            "- **Rule source:** quoted",
            "",
            f"- **Blocked:** {CHOPPINESS_REASON}",
            "",
            "## Costs and results",
            "",
            "- **Status:** Blocked. The runner writes a blocked spec with the reason above and does not run a backtest.",
            "",
            "## Ambiguity",
            "",
            CHOPPINESS_REASON,
            "",
            "## Data and links",
            "",
            f"- **Spec:** [specs/{CHOPPINESS_ID}.yaml](../../specs/{CHOPPINESS_ID}.yaml) (blocked; no backtest)",
            f"- **Source URL:** {claim.get('source_url') or ''}",
            "",
        ]
    )


def unblock(root: str | Path = ".") -> dict[str, Any]:
    root_path = Path(root)
    configs = _configs()
    cards_dir = root_path / "docs" / "strategies"
    specs_dir = root_path / "specs"
    for cid, cfg in configs.items():
        claim = load_claim(root_path, cid)
        (cards_dir / f"{cid}.md").write_text(_card_text(claim, cfg), encoding="utf-8")

    # Refine the Choppiness spec: its entry block now exists but no exit/stop is stored.
    chop_spec = yaml.safe_load((specs_dir / f"{CHOPPINESS_ID}.yaml").read_text(encoding="utf-8")) or {}
    chop_spec["blocked_reason"] = CHOPPINESS_REASON
    (specs_dir / f"{CHOPPINESS_ID}.yaml").write_text(
        yaml.safe_dump(chop_spec, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    chop_card = _blocked_card_text(root_path)
    (cards_dir / f"{CHOPPINESS_ID}.md").write_text(chop_card, encoding="utf-8")
    chop_card_sha = hashlib.sha256(chop_card.encode("utf-8")).hexdigest()

    selected = set(configs)
    for cid in selected:
        path = specs_dir / f"{cid}.yaml"
        if path.exists():
            path.unlink()

    state_path = root_path / "data" / "backtest" / "claims_batch_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    for cid in selected:
        state.get("claims", {}).pop(cid, None)
    if CHOPPINESS_ID in state.get("claims", {}):
        state["claims"][CHOPPINESS_ID]["reason"] = CHOPPINESS_REASON
        state["claims"][CHOPPINESS_ID]["card_sha256"] = chop_card_sha
    state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary_path = root_path / "data" / "backtest" / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["specs"] = [r for r in summary.get("specs") or [] if r.get("claim_id") not in selected]
    if isinstance(summary.get("blocked"), list):
        summary["blocked"] = [r for r in summary["blocked"] if r.get("claim_id") not in selected]
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    index_path = root_path / "data" / "backtest" / "results_index.parquet"
    if index_path.is_file():
        frame = pd.read_parquet(index_path)
        frame = frame[~frame["claim_id"].astype(str).isin(selected)]
        frame.to_parquet(index_path, index=False)

    return {"cards": sorted(configs), "choppiness_updated": CHOPPINESS_ID}


def main() -> int:
    result = unblock(ROOT)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
