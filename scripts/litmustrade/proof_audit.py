#!/usr/bin/env python3
"""Audit the 25 unique litmustrade Proof tests: public rule vs our result.

The free litmustrade pages give the test name, market, timeframe, trades, win
rate, after-cost result and verdict. They keep the exact entry, exit, stop and
filter settings in the paid report. This module joins the committed snapshot
(data/litmustrade/*.parquet) with the hand-checked public rule statements in
data/litmustrade/proof_rule_statements.yaml, checks that every unique Proof test
is covered, and renders the two comparison tables for the cross-check doc.

No network calls and no paid access. Fields that the page does not state stay
"not stated"; no number is guessed.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from next_to_test import select_next  # noqa: E402

SNAPSHOT_DIR = REPO_ROOT / "data" / "litmustrade"
STATEMENTS_PATH = SNAPSHOT_DIR / "proof_rule_statements.yaml"
CACHE_DIR = REPO_ROOT / "data" / "_cache" / "litmustrade"
NOT_RUNNABLE = "not runnable as stated"
HEADING = "Proof tests: rules as litmustrade states them"
CREATOR_HEADING = "Proof tests: the creators state the rules for free"
COMPARISON_HEADING = "Proof tests: our result against litmustrade"
CREATOR_FIELDS = (
    "source_kind",
    "source_url",
    "source_title",
    "quote",
    "entry",
    "exit",
    "stop",
    "filters",
    "numbers",
    "missing",
    "status",
    "claim_id",
    "spec_status",
    "spec_blocker",
    "comparison",
    "comparison_reason",
)
CLAIM_ID_RE = re.compile(r"^[0-9a-f]{16}$")
MIN_COMPARED_TRADES = 20
ALLOWED_COMPARISONS = ("agree", "disagree", "too few trades", "different data", "not runnable")

REQUIRED_FIELDS = (
    "lead_slug",
    "strategy",
    "members",
    "asset",
    "market",
    "timeframe",
    "period",
    "entry",
    "exit",
    "stop",
    "numbers",
    "quote",
    "missing",
    "status",
)
ASSET_TICKER = {
    "SPY": "SPY",
    "QQQ": "QQQ",
    "TQQQ": "TQQQ",
    "BTC": "BTC-USD",
    "Nifty 50": "NIFTY 50",
}
ASSET_MARKET_WORDS = {
    "SPY": ("S&P 500", "SPY"),
    "QQQ": ("Nasdaq 100", "QQQ"),
    "TQQQ": ("TQQQ",),
    "BTC": ("Bitcoin", "BTC"),
    "Nifty 50": ("Nifty 50",),
}


def _fmt(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    text = str(value).replace("|", "\\|").replace("\n", " ")
    return "" if text == "nan" else text


def _pct(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    try:
        return f"{float(value):g}%"
    except (TypeError, ValueError):
        return str(value)


def _table(rows: list[list[str]], headers: list[str]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(_fmt(cell) for cell in row) + " |")
    return "\n".join(lines)


def load_statements(path: Path = STATEMENTS_PATH) -> list[dict[str, Any]]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    tests = raw.get("tests")
    if not isinstance(tests, list) or not tests:
        raise ValueError(f"{path}: missing non-empty tests list")
    return tests


def proof_groups(ch_df: pd.DataFrame, te_df: pd.DataFrame) -> list[dict[str, Any]]:
    """Return the 25 unique Proof test groups from the snapshot, in next-to-test order."""
    result = select_next(ch_df, te_df)
    return [group for group in result["groups"] if group["verdict"] == "Proof"]


def _main_test_row(te_df: pd.DataFrame, slug: str, market_raw: str) -> pd.Series | None:
    """Return the lead member's main Proof test row (exact market match, else first Proof row)."""
    rows = te_df[(te_df["channel_slug"] == slug) & (te_df["verdict"] == "Proof")]
    exact = rows[rows["market_raw"] == market_raw]
    if len(exact):
        return exact.iloc[0]
    if len(rows):
        return rows.iloc[0]
    return None


def main_test_strategy(te_df: pd.DataFrame, slug: str, market_raw: str) -> str:
    """Return the full test-name cell for the lead member's main Proof test row."""
    row = _main_test_row(te_df, slug, market_raw)
    return str(row["strategy"]) if row is not None else ""


def _asset_in_market(asset: str, market: str) -> bool:
    words = ASSET_MARKET_WORDS.get(asset, (asset,))
    return any(word in market for word in words)


def _normalise_page(page_html: str) -> str:
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page_html, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text)


def validate_statements(
    ch_df: pd.DataFrame,
    te_df: pd.DataFrame,
    statements: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Return a list of problems; an empty list means the audit inputs are consistent."""
    statements = statements if statements is not None else load_statements()
    problems: list[str] = []
    groups = proof_groups(ch_df, te_df)
    if len(groups) != 25:
        problems.append(f"expected 25 unique Proof tests, found {len(groups)}")
    by_lead = {str(item.get("lead_slug") or ""): item for item in statements}
    if len(by_lead) != len(statements):
        problems.append("duplicate lead_slug in proof_rule_statements.yaml")
    expected_leads = [str(group["members"][0]["slug"]) for group in groups]
    if set(by_lead) != set(expected_leads):
        missing = sorted(set(expected_leads) - set(by_lead))
        extra = sorted(set(by_lead) - set(expected_leads))
        problems.append(f"lead_slug mismatch: missing={missing} extra={extra}")
    for item in statements:
        lead = str(item.get("lead_slug") or "?")
        for field in REQUIRED_FIELDS:
            if field not in item or item[field] in (None, "", []):
                problems.append(f"{lead}: missing field {field}")
        if item.get("status") != NOT_RUNNABLE:
            problems.append(f"{lead}: status must be {NOT_RUNNABLE!r}")
        for field in ("exit", "stop"):
            if "not stated" not in str(item.get(field, "")).lower():
                problems.append(f"{lead}: {field} must say what is not stated")
        if "not stated" not in str(item.get("missing", "")).lower() and "paid report" not in str(item.get("missing", "")).lower():
            problems.append(f"{lead}: missing must name the missing item")
        cf = item.get("creator_free")
        if not isinstance(cf, dict):
            problems.append(f"{lead}: missing creator_free mapping")
            continue
        for field in CREATOR_FIELDS:
            if field not in cf:
                problems.append(f"{lead}: creator_free missing field {field}")
        if cf.get("source_kind") != "creator_free":
            problems.append(f"{lead}: creator_free.source_kind must be 'creator_free'")
        if not str(cf.get("source_url") or "").startswith("http"):
            problems.append(f"{lead}: creator_free.source_url must be an http(s) link")
        for field in ("source_title", "quote", "entry", "exit", "stop", "filters", "numbers", "missing", "comparison_reason"):
            if not str(cf.get(field) or "").strip():
                problems.append(f"{lead}: creator_free.{field} must be non-empty")
        if cf.get("status") not in ("runnable", "not runnable"):
            problems.append(f"{lead}: creator_free.status must be runnable or not runnable")
        if cf.get("comparison") not in ALLOWED_COMPARISONS:
            problems.append(f"{lead}: creator_free.comparison has an invalid value")
        if "creator_number_note" in cf and not str(cf.get("creator_number_note") or "").strip():
            problems.append(f"{lead}: creator_free.creator_number_note must be non-empty when present")
        if cf.get("status") == "runnable":
            claim_id = str(cf.get("claim_id") or "")
            if not CLAIM_ID_RE.fullmatch(claim_id):
                problems.append(f"{lead}: runnable creator rule needs a 16-hex claim_id")
            else:
                card = REPO_ROOT / "docs" / "strategies" / f"{claim_id}.md"
                spec = REPO_ROOT / "specs" / f"{claim_id}.yaml"
                if not card.is_file():
                    problems.append(f"{lead}: rule card missing for claim {claim_id}")
                elif cf.get("spec_status") == "blocked" and "- **Blocked:**" not in card.read_text(encoding="utf-8"):
                    problems.append(f"{lead}: rule card {claim_id} must carry a Blocked line")
                if not spec.is_file():
                    problems.append(f"{lead}: spec missing for claim {claim_id}")
            if cf.get("spec_status") not in ("blocked", "run"):
                problems.append(f"{lead}: creator_free.spec_status must be blocked or run")
            if str(cf.get("spec_blocker") or "").strip() == "":
                problems.append(f"{lead}: runnable creator rule needs the one engine block reason or 'none'")
            if cf.get("missing") != "none":
                problems.append(f"{lead}: runnable creator rule must have missing: none")
            if cf.get("spec_status") == "blocked":
                claim_id = str(cf.get("claim_id") or "")
                spec = REPO_ROOT / "specs" / f"{claim_id}.yaml"
                if spec.is_file():
                    try:
                        spec_data = yaml.safe_load(spec.read_text(encoding="utf-8")) or {}
                    except yaml.YAMLError:
                        spec_data = {}
                    if spec_data.get("status") != "blocked" or str(spec_data.get("blocked_reason") or "").strip() != str(cf.get("spec_blocker") or "").strip():
                        problems.append(f"{lead}: blocked spec {claim_id} must state the blocker")
                if cf.get("comparison") != "not runnable" or not str(cf.get("comparison_reason") or "").startswith("spec blocked: "):
                    problems.append(f"{lead}: blocked spec must be not runnable with reason 'spec blocked: ...'")
            elif cf.get("spec_status") == "run":
                claim_id = str(cf.get("claim_id") or "")
                card = REPO_ROOT / "docs" / "strategies" / f"{claim_id}.md"
                spec = REPO_ROOT / "specs" / f"{claim_id}.yaml"
                if card.is_file() and "- **Blocked:**" in card.read_text(encoding="utf-8"):
                    problems.append(f"{lead}: run rule card {claim_id} must not carry a Blocked line")
                if spec.is_file():
                    try:
                        spec_data = yaml.safe_load(spec.read_text(encoding="utf-8")) or {}
                    except yaml.YAMLError:
                        spec_data = {}
                    if spec_data.get("status") == "blocked":
                        problems.append(f"{lead}: run spec {claim_id} must not be blocked")
                if str(cf.get("spec_blocker") or "").strip().lower() != "none":
                    problems.append(f"{lead}: run creator rule must have spec_blocker 'none'")
                if cf.get("comparison") not in ("agree", "disagree", "too few trades"):
                    problems.append(f"{lead}: run creator rule needs comparison agree, disagree or too few trades")
                our = load_our_result(claim_id)
                if our is None:
                    problems.append(f"{lead}: run creator rule needs our result at data/backtest/{claim_id}.json")
                else:
                    after = _first_test_after_costs(te_df, lead)
                    expected, _reason = compare_our_result(our, after)
                    if cf.get("comparison") != expected:
                        problems.append(
                            f"{lead}: creator_free.comparison {cf.get('comparison')!r} != derived {expected!r}"
                        )
        else:
            if cf.get("claim_id") is not None:
                problems.append(f"{lead}: not runnable creator rule must have claim_id null")
            if cf.get("spec_status") != "not written":
                problems.append(f"{lead}: not runnable creator rule must have spec_status 'not written'")
            if cf.get("spec_blocker") not in (None, ""):
                problems.append(f"{lead}: not runnable creator rule must have spec_blocker null")
            if str(cf.get("missing") or "").strip().lower() in ("", "none", "n/a"):
                problems.append(f"{lead}: not runnable creator rule must name the exact missing item")
            if cf.get("comparison") != "not runnable":
                problems.append(f"{lead}: not runnable creator rule must have comparison 'not runnable'")
    for group in groups:
        lead = str(group["members"][0]["slug"])
        item = by_lead.get(lead)
        if item is None:
            continue
        snapshot_strategy = main_test_strategy(te_df, lead, str(group["market"]))
        if str(item["strategy"]).strip() != snapshot_strategy.strip():
            problems.append(f"{lead}: strategy {item['strategy']!r} != snapshot {snapshot_strategy!r}")
        member_slugs = [str(member["slug"]) for member in group["members"]]
        if set(item["members"]) != set(member_slugs):
            problems.append(f"{lead}: members {item['members']} != snapshot {member_slugs}")
        market = str(group["market"])
        if not _asset_in_market(str(item["asset"]), market):
            problems.append(f"{lead}: asset {item['asset']!r} not in snapshot market {market!r}")
        if str(item["period"]) not in market:
            problems.append(f"{lead}: period {item['period']!r} not in snapshot market {market!r}")
    return problems


def quote_problems(statements: list[dict[str, Any]] | None = None, cache_dir: Path = CACHE_DIR) -> list[str]:
    """Check each public quote against the cached free page; skip when the cache is absent."""
    statements = statements if statements is not None else load_statements()
    if not cache_dir.is_dir():
        return []
    problems: list[str] = []
    for item in statements:
        lead = str(item["lead_slug"])
        path = cache_dir / f"{lead}.html"
        if not path.is_file():
            problems.append(f"{lead}: cached page missing at {path}")
            continue
        page = _normalise_page(path.read_text(encoding="utf-8", errors="ignore"))
        quote = re.sub(r"\s+", " ", str(item["quote"])).strip()
        if quote not in page:
            problems.append(f"{lead}: quote not found on cached page: {quote!r}")
    return problems


def our_data_status(asset: str, timeframe: str, root: Path = REPO_ROOT) -> tuple[str, str]:
    """Return ('stored' | 'not stored', label) for the exact asset and timeframe."""
    if asset == "BTC":
        if timeframe == "4-hour":
            path = root / "data" / "intraday" / "interval=4h" / "symbol=BTC-USD" / "part.parquet"
            label = "BTC-USD 4-hour"
        else:
            path = root / "data" / "daily" / "ticker=BTC-USD" / "part.parquet"
            label = "BTC-USD daily"
    elif timeframe == "1-min":
        ticker = ASSET_TICKER.get(asset, asset)
        path = root / "data" / "intraday" / "interval=1m" / f"symbol={ticker}" / "part.parquet"
        label = f"{asset} 1-min"
    else:
        ticker = ASSET_TICKER.get(asset, asset)
        path = root / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
        label = f"{ticker} daily"
    return ("stored" if path.is_file() else "not stored"), label


def _scenario_metrics(result: dict[str, Any], bps: int) -> dict[str, Any]:
    scenarios = result.get("cost_scenarios") or {}
    for key, value in scenarios.items():
        try:
            matches = float(key) == float(bps)
        except (TypeError, ValueError):
            continue
        if matches and isinstance(value, dict) and isinstance(value.get("metrics"), dict):
            return value["metrics"]
    if bps == 5 and isinstance(result.get("metrics"), dict):
        return result["metrics"]
    return {}


def _first_test_after_costs(te_df: pd.DataFrame, lead_slug: str) -> str | None:
    if "channel_slug" not in te_df.columns or "after_costs" not in te_df.columns:
        return None
    rows = te_df[te_df["channel_slug"] == lead_slug]
    if rows.empty:
        return None
    value = rows.iloc[0].get("after_costs")
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return str(value)


def _their_after_costs_positive(text: str | None) -> bool | None:
    if text is None:
        return None
    s = str(text).strip().lower()
    if not s or s == "nan":
        return None
    if "not profitable" in s or "unprofitable" in s or s.startswith("-"):
        return False
    if s.startswith("+") or "profitab" in s:
        return True
    return None


def _fmt_pf(value: Any) -> str:
    if value is None:
        return "n/a"
    pf = float(value)
    if pf < 0.01:
        return f"{pf:.4f}"
    return f"{pf:.2f}"


def compare_our_result(our: dict[str, Any] | None, their_after_costs: str | None) -> tuple[str, str]:
    """Derive agree / disagree / too few trades from our result and litmustrade's sign."""
    if our is None or our.get("trades") is None:
        return "not runnable", "No result in data/backtest for this claim."
    trades = int(our.get("trades") or 0)
    pf5 = our.get("profit_factor_5bp")
    pf2 = our.get("profit_factor_2bp")
    r5 = our.get("return_5bp")
    r2 = our.get("return_2bp")
    win = our.get("win_rate")
    win_txt = "n/a" if win is None else f"{float(win):.1f}%"
    r5_txt = "n/a" if r5 is None else f"{float(r5):+.2f}%"
    r2_txt = "n/a" if r2 is None else f"{float(r2):+.2f}%"
    metric_text = (
        f"Our {trades} trades, {win_txt} win rate, PF {_fmt_pf(pf5)} at 5 bp and {_fmt_pf(pf2)} "
        f"at 2 bp (total return {r5_txt} / {r2_txt})."
    )
    their_text = str(their_after_costs or "not stated")
    if trades < MIN_COMPARED_TRADES:
        return (
            "too few trades",
            f"{metric_text} Fewer than {MIN_COMPARED_TRADES} trades, so not compared to litmustrade's {their_text}.",
        )
    our_positive = pf5 is not None and float(pf5) > 1
    their_positive = _their_after_costs_positive(their_after_costs)
    agree = their_positive is not None and our_positive == their_positive
    if agree:
        tail = f"Agrees with litmustrade's after-cost result ({their_text}) on the 5 bp headline."
    else:
        side = "above" if our_positive else "at or below"
        tail = (
            f"Disagrees with litmustrade's after-cost result ({their_text}): our 5 bp profit factor is {side} 1."
        )
    return ("agree" if agree else "disagree"), f"{metric_text} {tail}"


def load_our_result(claim_id: str, root: Path = REPO_ROOT) -> dict[str, Any] | None:
    """Load our result JSON for a claim; None when the claim has not been run."""
    path = root / "data" / "backtest" / f"{claim_id}.json"
    if not path.is_file():
        return None
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(result, dict):
        return None
    m5 = _scenario_metrics(result, 5)
    m2 = _scenario_metrics(result, 2)

    def _win_rate(metrics: dict[str, Any]) -> float | None:
        value = metrics.get("win_rate")
        return None if value is None else float(value) * 100.0

    def _return(metrics: dict[str, Any]) -> float | None:
        value = metrics.get("total_return")
        return None if value is None else float(value) * 100.0

    return {
        "trades": m5.get("trades"),
        "win_rate": _win_rate(m5),
        "profit_factor_5bp": m5.get("profit_factor"),
        "return_5bp": _return(m5),
        "profit_factor_2bp": m2.get("profit_factor"),
        "return_2bp": _return(m2),
    }


def build_audit(
    ch_df: pd.DataFrame,
    te_df: pd.DataFrame,
    statements: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    statements = statements if statements is not None else load_statements()
    problems = validate_statements(ch_df, te_df, statements)
    if problems:
        raise ValueError("proof rule statements are not consistent with the snapshot: " + "; ".join(problems))
    by_lead = {str(item["lead_slug"]): item for item in statements}
    ch_by_slug = ch_df.set_index("slug")
    records: list[dict[str, Any]] = []
    for index, group in enumerate(proof_groups(ch_df, te_df), 1):
        members = group["members"]
        lead_slug = str(members[0]["slug"])
        item = by_lead[lead_slug]
        lead_row = ch_by_slug.loc[lead_slug]
        test_row = _main_test_row(te_df, lead_slug, str(group["market"]))
        after_costs = str(lead_row["after_costs"])
        if test_row is not None and not pd.isna(test_row.get("after_costs")):
            after_costs = str(test_row["after_costs"])
        channels = [
            {"slug": str(member["slug"]), "name": str(member["channel_name"])}
            for member in members
        ]
        data_status, data_label = our_data_status(str(item["asset"]), str(item["timeframe"]))
        cf = item.get("creator_free") or {}
        claim_id = cf.get("claim_id")
        our_result = load_our_result(str(claim_id)) if claim_id else None
        if cf.get("spec_status") == "run" and our_result is not None:
            comparison, base_reason = compare_our_result(our_result, after_costs)
            note = str(cf.get("creator_number_note") or "").strip()
            comparison_reason = base_reason + (f" {note}" if note else "")
        else:
            comparison = str(cf.get("comparison") or "not runnable")
            comparison_reason = str(cf.get("comparison_reason") or "")
        records.append(
            {
                "index": index,
                "lead_slug": lead_slug,
                "test": main_test_strategy(te_df, lead_slug, str(group["market"])) or str(item["strategy"]),
                "channels": channels,
                "shared": bool(group["shared"]),
                "asset": str(item["asset"]),
                "market": str(item["market"]),
                "timeframe": str(item["timeframe"]),
                "period": str(item["period"]),
                "entry": str(item["entry"]),
                "exit": str(item["exit"]),
                "stop": str(item["stop"]),
                "numbers": str(item["numbers"]),
                "missing": str(item["missing"]),
                "status": str(item["status"]),
                "their": {
                    "trades": int(group["trades"]),
                    "win_rate": group["measured_win_rate"],
                    "after_costs": after_costs,
                    "versions_profitable": str(group["versions_profitable"]),
                    "claimed_win_rate": None if pd.isna(lead_row.get("claimed_win_rate")) else float(lead_row["claimed_win_rate"]),
                },
                "our_data": data_status,
                "our_data_label": data_label,
                "creator_free": cf,
                "creator_status": str(cf.get("status") or ""),
                "spec_status": str(cf.get("spec_status") or ""),
                "spec_blocker": cf.get("spec_blocker"),
                "comparison_reason": comparison_reason,
                "creator_number_note": str(cf.get("creator_number_note") or ""),
                "our": our_result,
                "comparison": comparison,
            }
        )
    runnable = [r for r in records if r["creator_status"] == "runnable"]
    litmustrade_runnable = [r for r in records if r["status"] != NOT_RUNNABLE]
    specs_run = [r for r in runnable if r["our"] is not None]
    compared = [r for r in records if r["comparison"] in ("agree", "disagree")]
    too_few = [r for r in records if r["comparison"] == "too few trades"]
    data_missing = [r for r in records if r["our_data"] != "stored"]

    def top3(cost: str) -> list[dict[str, Any]]:
        key = f"profit_factor_{cost}"
        ret = f"return_{cost}"
        rows = [r for r in runnable if r["our"] is not None and r["our"].get(key) is not None]
        rows.sort(key=lambda r: float(r["our"][key]), reverse=True)
        return [
            {
                "lead_slug": r["lead_slug"],
                "claim_id": r["creator_free"].get("claim_id"),
                "test": r["test"],
                "trades": r["our"].get("trades"),
                "win_rate": r["our"].get("win_rate"),
                "profit_factor": round(float(r["our"][key]), 4),
                "return_pct": r["our"].get(ret),
            }
            for r in rows[:3]
        ]

    return {
        "snapshot_date": str(yaml.safe_load(STATEMENTS_PATH.read_text(encoding="utf-8")).get("snapshot_date") or ""),
        "total": len(records),
        "runnable": len(runnable),
        "runnable_litmustrade": len(litmustrade_runnable),
        "not_stated": len(records) - len(runnable),
        "specs_written": sum(1 for r in runnable if r["creator_free"].get("claim_id")),
        "specs_blocked": sum(1 for r in runnable if r["spec_status"] == "blocked"),
        "specs_run": len(specs_run),
        "compared": len(compared),
        "agree": sum(1 for r in records if r["comparison"] == "agree"),
        "disagree": sum(1 for r in records if r["comparison"] == "disagree"),
        "too_few_trades": len(too_few),
        "different_data": sum(1 for r in records if r["comparison"] == "different data"),
        "not_runnable": sum(1 for r in records if r["comparison"] == "not runnable"),
        "our_data_missing": len(data_missing),
        "our_data_missing_labels": sorted({r["our_data_label"] for r in data_missing}),
        "top3_5bp": top3("5bp"),
        "top3_2bp": top3("2bp"),
        "tests": records,
    }


def _top3_text(audit: dict[str, Any], label: str, items: list[dict[str, Any]]) -> str:
    if not items:
        return f"**Top three by our profit factor at {label}:** none (no spec ran)."
    parts = []
    for item in items:
        win = "n/a" if item.get("win_rate") is None else _pct(round(float(item["win_rate"]), 2))
        ret = "n/a" if item.get("return_pct") is None else f"{float(item['return_pct']):.2f}%"
        parts.append(
            f"{item['test']} (`{item['claim_id']}`, {item['lead_slug']}): PF {_fmt_pf(item['profit_factor'])}, "
            f"{item.get('trades')} trades, win rate {win}, return {ret}"
        )
    return f"**Top three by our profit factor at {label}:** " + "; ".join(parts) + "."


def render_sections(audit: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"## {HEADING}")
    lines.append("")
    lines.append(
        f"Snapshot {audit['snapshot_date']}. These are the **{audit['total']} unique Proof tests** "
        "(30 Proof channels; three shared-test groups count once). Facts come from the free pages only: "
        "the test table, the claim quote, the public notes and the locked Members-block heading. "
        "litmustrade keeps the exact rules in its paid report; every page shows "
        "\"The exact entry, stop-loss, exit and filters behind every number on this page\" behind a Members lock. "
        "We did not buy or access the paid report, and no number is guessed."
    )
    lines.append("")
    lines.append(
        f"**Runnable as litmustrade states them: {audit['runnable_litmustrade']} of {audit['total']}.** "
        f"Not runnable as stated by litmustrade's free pages: {audit['total'] - audit['runnable_litmustrade']}. "
        "Every test is missing at least the exact exit and stop-loss; most are also missing the exact entry trigger. "
        "The creators' own free statements are checked in the next section."
    )
    lines.append("")
    statement_rows: list[list[str]] = []
    for row in audit["tests"]:
        channel_text = "<br>".join(f"{c['name']} (`{c['slug']}`)" for c in row["channels"])
        statement_rows.append(
            [
                str(row["index"]),
                row["test"],
                channel_text,
                row["asset"],
                row["market"],
                row["timeframe"],
                row["period"],
                row["entry"],
                row["exit"],
                row["stop"],
                row["numbers"],
                row["status"],
                row["missing"],
            ]
        )
    lines.append(
        _table(
            statement_rows,
            [
                "#",
                "Test (litmustrade)",
                "Channel(s)",
                "Asset",
                "Market",
                "Timeframe",
                "Period",
                "Entry as stated",
                "Exit as stated",
                "Stop as stated",
                "Numbers stated",
                "Status",
                "Missing",
            ],
        )
    )
    lines.append("")
    lines.append(f"## {CREATOR_HEADING}")
    lines.append("")
    lines.append(
        f"**Creator states the rule fully for free: {audit['runnable']} of {audit['total']}.** "
        f"Not runnable from the creator's free source: {audit['not_stated']}. "
        f"Of the {audit['runnable']} fully stated rules, {audit['specs_written']} got our claim and rule card, "
        f"{audit['specs_blocked']} specs are blocked on an engine block and {audit['specs_run']} ran."
    )
    lines.append("")
    lines.append("Rules the creator states fully for free (claim, rule card and spec status in our repo):")
    lines.append("")
    creator_rows: list[list[str]] = []
    for row in audit["tests"]:
        if row["creator_status"] != "runnable":
            continue
        cf = row["creator_free"]
        channel_text = "<br>".join(f"{c['name']} (`{c['slug']}`)" for c in row["channels"])
        spec_text = "run" if row["spec_status"] == "run" else f"{row['spec_status']}: {row['spec_blocker']}"
        creator_rows.append(
            [
                str(row["index"]),
                row["test"],
                channel_text,
                f"[{cf['source_title']}]({cf['source_url']})",
                cf["entry"],
                cf["exit"],
                cf["stop"],
                cf["numbers"],
                f"`{cf['claim_id']}`",
                spec_text,
                "not runnable (spec blocked)" if row["spec_status"] == "blocked" else row["comparison"],
            ]
        )
    lines.append(
        _table(
            creator_rows,
            [
                "#",
                "Test (litmustrade)",
                "Channel(s)",
                "Creator source (free)",
                "Entry (creator)",
                "Exit (creator)",
                "Stop (creator)",
                "Filters and numbers (creator)",
                "Our claim",
                "Our spec",
                "Comparison",
            ],
        )
    )
    lines.append("")
    lines.append("Rules the creator does not state fully for free (no claim, no spec):")
    lines.append("")
    missing_rows: list[list[str]] = []
    for row in audit["tests"]:
        if row["creator_status"] == "runnable":
            continue
        cf = row["creator_free"]
        channel_text = "<br>".join(f"{c['name']} (`{c['slug']}`)" for c in row["channels"])
        missing_rows.append(
            [
                str(row["index"]),
                row["test"],
                channel_text,
                f"[{cf['source_title']}]({cf['source_url']})",
                f"Entry: {cf['entry']} Exit: {cf['exit']} Stop: {cf['stop']} Filters: {cf['filters']} Numbers: {cf['numbers']}",
                cf["missing"],
            ]
        )
    lines.append(
        _table(
            missing_rows,
            [
                "#",
                "Test (litmustrade)",
                "Channel(s)",
                "Creator source (free)",
                "What the creator states for free",
                "Missing (exact item)",
            ],
        )
    )
    lines.append("")
    lines.append(f"## {COMPARISON_HEADING}")
    lines.append("")
    lines.append(
        f"**Compared: {audit['compared']} of {audit['total']} — agree {audit['agree']}, disagree {audit['disagree']}, "
        f"too few trades {audit['too_few_trades']}, different data {audit['different_data']}, not runnable {audit['not_runnable']}.** "
        f"The creators state {audit['runnable']} of the 25 rules fully for free; {audit['specs_run']} of those ran through "
        f"the normal batch runner at 5 bp and 2 bp ({audit['specs_blocked']} specs remain blocked on an engine block). "
        "A rule agrees when our 5 bp profit factor is above 1 with at least 20 trades and litmustrade's after-cost "
        "result is positive, disagrees when the signs differ, and has too few trades below 20 trades. The other 17 "
        "tests have no complete free creator statement (exact missing item in the table)."
    )
    lines.append("")
    stored_series = (
        "SPY daily, QQQ daily and BTC-USD daily; plus TQQQ daily, BTC-USD 4-hour and "
        "NIFTY 50 1-minute added 2026-12-31"
    )
    if audit["our_data_missing"]:
        lines.append(
            f"Our data: {audit['total'] - audit['our_data_missing']} of {audit['total']} tests use a series we store "
            f"({stored_series}); {audit['our_data_missing']} use a series we do not store "
            f"({', '.join(audit['our_data_missing_labels'])}). Even if litmustrade stated those rules, those tests "
            "could not be compared on our data without a new data pull."
        )
    else:
        lines.append(
            f"Our data: all {audit['total']} of {audit['total']} tests use a series we store "
            f"({stored_series}). Even if litmustrade stated those rules, the tests would still need the "
            "exact entry, exit and stop rules (paid report only) before they could be run."
        )
    lines.append("")
    comparison_rows: list[list[str]] = []
    for row in audit["tests"]:
        channel_text = "<br>".join(f"{c['name']} (`{c['slug']}`)" for c in row["channels"])
        their = row["their"]
        our = row["our"] or {}
        comparison_rows.append(
            [
                str(row["index"]),
                row["test"],
                channel_text,
                _pct(their["win_rate"]),
                their["after_costs"],
                row.get("creator_number_note") or "—",
                "—" if our.get("trades") is None else str(our["trades"]),
                "—" if our.get("win_rate") is None else _pct(our["win_rate"]),
                "—" if our.get("profit_factor_5bp") is None else _fmt_pf(our["profit_factor_5bp"]),
                "—" if our.get("return_5bp") is None else f"{our['return_5bp']:.2f}%",
                "—" if our.get("profit_factor_2bp") is None else _fmt_pf(our["profit_factor_2bp"]),
                "—" if our.get("return_2bp") is None else f"{our['return_2bp']:.2f}%",
                f"{row['our_data']} ({row['our_data_label']})",
                row["comparison"],
                row["comparison_reason"],
            ]
        )
    lines.append(
        _table(
            comparison_rows,
            [
                "#",
                "Test",
                "Channel(s)",
                "Their win rate",
                "Their after-cost result (as stated)",
                "Creator's own number (why not comparable)",
                "Our trades",
                "Our win rate",
                "Our PF 5 bp",
                "Our return 5 bp",
                "Our PF 2 bp",
                "Our return 2 bp",
                "Our data",
                "Comparison",
                "Comparison reason",
            ],
        )
    )
    lines.append("")
    lines.append(
        "Comparison rule: agree = our 5 bp profit factor above 1 with at least 20 trades when litmustrade reports a "
        "positive after-cost result (or the reverse for a losing result); disagree = the signs differ; too few trades = "
        "fewer than 20 trades. 17 tests have no complete free creator statement (each row names the exact missing item), "
        "so they are not runnable without the paid litmustrade report (not accessed: no paid spend)."
    )
    lines.append("")
    return "\n".join(lines)


def build_proof_sections(ch_df: pd.DataFrame, te_df: pd.DataFrame) -> str:
    audit = build_audit(ch_df, te_df)
    return render_sections(audit)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate statements and cached quotes; exit 1 on problems")
    parser.add_argument("--json", action="store_true", help="print the audit JSON")
    args = parser.parse_args()

    ch_df = pd.read_parquet(SNAPSHOT_DIR / "channels.parquet")
    te_df = pd.read_parquet(SNAPSHOT_DIR / "tests.parquet")
    problems = validate_statements(ch_df, te_df)
    problems.extend(quote_problems())
    if args.check and problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 1
    if problems:
        raise SystemExit("error: " + "; ".join(problems))
    audit = build_audit(ch_df, te_df)
    if args.json:
        print(json.dumps(audit, ensure_ascii=False, indent=2))
    else:
        summary = {
            key: audit[key]
            for key in (
                "snapshot_date",
                "total",
                "runnable_litmustrade",
                "runnable",
                "not_stated",
                "specs_written",
                "specs_blocked",
                "specs_run",
                "compared",
                "agree",
                "disagree",
                "too_few_trades",
                "different_data",
                "not_runnable",
                "our_data_missing",
                "our_data_missing_labels",
            )
        }
        summary["top3_5bp"] = audit["top3_5bp"]
        summary["top3_2bp"] = audit["top3_2bp"]
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
