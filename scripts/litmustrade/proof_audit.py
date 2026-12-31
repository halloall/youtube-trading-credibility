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
COMPARISON_HEADING = "Proof tests: our result against litmustrade"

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
                "our": None,
                "comparison": "not runnable",
            }
        )
    runnable = [r for r in records if r["status"] != NOT_RUNNABLE]
    compared = [r for r in records if r["comparison"] in ("agree", "disagree")]
    data_missing = [r for r in records if r["our_data"] != "stored"]
    return {
        "snapshot_date": str(yaml.safe_load(STATEMENTS_PATH.read_text(encoding="utf-8")).get("snapshot_date") or ""),
        "total": len(records),
        "runnable": len(runnable),
        "compared": len(compared),
        "agree": sum(1 for r in records if r["comparison"] == "agree"),
        "disagree": sum(1 for r in records if r["comparison"] == "disagree"),
        "different_data": sum(1 for r in records if r["comparison"] == "different data"),
        "not_runnable": sum(1 for r in records if r["comparison"] == "not runnable"),
        "our_data_missing": len(data_missing),
        "our_data_missing_labels": sorted({r["our_data_label"] for r in data_missing}),
        "top3_5bp": [],
        "top3_2bp": [],
        "tests": records,
    }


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
        f"**Runnable as stated: {audit['runnable']} of {audit['total']}.** "
        f"Not runnable as stated: {audit['total'] - audit['runnable']}. "
        "Every test is missing at least the exact exit and stop-loss; most are also missing the exact entry trigger. "
        "No claim, spec or rule card was added, and the normal claims batch runner has nothing new to test."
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
    lines.append(f"## {COMPARISON_HEADING}")
    lines.append("")
    lines.append(
        f"**Compared: {audit['compared']} of {audit['total']} — agree {audit['agree']}, disagree {audit['disagree']}, "
        f"different data {audit['different_data']}, not runnable {audit['not_runnable']}.** "
        "We could not compare any Proof test because litmustrade does not state the entry, exit and stop rules "
        "on its free pages (paid report only) and we did not guess them. No spec ran, so there are no trades, "
        "win rate, profit factor or return at 5 bp or 2 bp, no agree/disagree count and no top three by our profit factor."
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
                "—" if our.get("trades") is None else str(our["trades"]),
                "—" if our.get("win_rate") is None else _pct(our["win_rate"]),
                "—" if our.get("profit_factor_5bp") is None else f"{our['profit_factor_5bp']:.2f}",
                "—" if our.get("return_5bp") is None else f"{our['return_5bp']:.2f}%",
                "—" if our.get("profit_factor_2bp") is None else f"{our['profit_factor_2bp']:.2f}",
                "—" if our.get("return_2bp") is None else f"{our['return_2bp']:.2f}%",
                f"{row['our_data']} ({row['our_data_label']})",
                row["comparison"],
                row["missing"],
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
                "Our trades",
                "Our win rate",
                "Our PF 5 bp",
                "Our return 5 bp",
                "Our PF 2 bp",
                "Our return 2 bp",
                "Our data",
                "Comparison",
                "Why not compared",
            ],
        )
    )
    lines.append("")
    lines.append(
        "Tests we could not compare: all 25. Each row says what is missing; in every case the exact entry, exit and "
        "stop settings sit in litmustrade's paid report. If Just wants a true comparison, the options are a paid "
        "report (not done: no paid spend), or a public rule statement from the creator's own video or post that we "
        "can quote and test as our own claim."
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
        summary = {key: audit[key] for key in ("snapshot_date", "total", "runnable", "compared", "agree", "disagree", "different_data", "not_runnable", "our_data_missing", "our_data_missing_labels")}
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
