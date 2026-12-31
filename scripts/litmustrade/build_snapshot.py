#!/usr/bin/env python3
"""Build the litmustrade.live snapshot (Parquet + README) and our cross-check doc.

Reads the raw HTML cache written by scripts/litmustrade/crawl.py, parses every
/c/<slug>/ page, writes data/litmustrade/{channels,tests}.parquet with zstd 17,
data/litmustrade/README.md and docs/litmustrade-cross-check.md.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from litmustrade_parse import VERDICTS, index_slugs, parse_channel, parse_index  # noqa: E402
from next_to_test import load_ours, match_ours, norm_handle, norm_name, select_next  # noqa: E402
from proof_audit import build_proof_sections  # noqa: E402

DEFAULT_CACHE = REPO_ROOT / "data" / "_cache" / "litmustrade"
SNAPSHOT_DIR = REPO_ROOT / "data" / "litmustrade"
DOC_PATH = REPO_ROOT / "docs" / "litmustrade-cross-check.md"


def load_our_channels() -> list[dict[str, str]]:
    ours = load_ours()
    seen: dict[tuple[str, str, str], dict] = {}
    for mapping in (ours["by_handle"], ours["by_name"]):
        for row in mapping.values():
            key = (row.get("status", ""), row.get("name", ""), row.get("handle", ""))
            seen.setdefault(key, row)
    return list(seen.values())


def build_frames(cache_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, str, dict]:
    index_path = cache_dir / "index.html"
    page_html = index_path.read_text(encoding="utf-8")
    index_rows = parse_index(page_html)
    order = {v: i for i, v in enumerate(VERDICTS)}
    index_rows.sort(key=lambda r: order.get(r["overall_verdict"], len(VERDICTS)))
    by_slug = {r["slug"]: r for r in index_rows}

    log_path = cache_dir / "fetch_log.json"
    fetch_log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {}
    dates = [entry.get("fetched_at", "")[:10] for entry in fetch_log.values() if entry.get("status") == 200]
    dates.append(datetime.fromtimestamp(index_path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%d"))
    date_fetched = max(d for d in dates if d)

    channels: list[dict] = []
    tests: list[dict] = []
    missing_pages: list[str] = []
    for slug in [r["slug"] for r in index_rows]:
        page_path = cache_dir / f"{slug}.html"
        if not page_path.exists():
            missing_pages.append(slug)
            row = {**by_slug[slug]}
            row.setdefault("handle", None)
            row["date_fetched"] = date_fetched
            channels.append(row)
            continue
        parsed = parse_channel(page_path.read_text(encoding="utf-8"), slug, by_slug[slug])
        meta = fetch_log.get(slug, {})
        parsed["date_fetched"] = (meta.get("fetched_at") or f"{date_fetched}T00:00:00Z")[:10]
        for key in ("index_trades", "index_wins_pct", "index_r", "search_query"):
            parsed.pop(key, None)
        channels.append(parsed)
        tests.extend(parsed.pop("tests"))

    channel_cols = [
        "channel_name", "slug", "handle", "subscribers", "videos_read", "overall_verdict",
        "strategy_label", "main_test_market", "trades", "claimed_win_rate", "measured_win_rate",
        "after_costs", "versions_profitable", "shared_test_note", "date_fetched",
    ]
    test_cols = [
        "channel_slug", "claim_quote", "market", "timeframe", "years", "trades",
        "claimed_win_rate", "measured_win_rate", "verdict", "strategy", "after_costs",
        "versions_profitable", "market_raw",
    ]
    ch_df = pd.DataFrame(channels).reindex(columns=channel_cols)
    te_df = pd.DataFrame(tests).reindex(columns=test_cols)
    extra = {"missing_pages": missing_pages, "fetch_log": fetch_log, "index_rows": index_rows}
    return ch_df, te_df, date_fetched, extra


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pandas(df, preserve_index=False)
    pq.write_table(table, path, compression="zstd", compression_level=17)


def fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and pd.isna(value):
        return ""
    text = str(value).replace("|", "\\|")
    return "" if text == "nan" else text


def pct(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return f"{value:g}%"


def versions_ratio(text: str | None) -> float:
    if not text:
        return -1.0
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)", str(text))
    if not m or int(m.group(2)) == 0:
        return -1.0
    return int(m.group(1)) / int(m.group(2))


def markdown_table(rows: list[list[str]], headers: list[str]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for r in rows:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


def build_cross_check(ch_df: pd.DataFrame, te_df: pd.DataFrame, date_fetched: str) -> str:
    ours = load_our_channels()
    by_handle = {norm_handle(o["handle"]): o for o in ours if o["handle"]}
    by_name = {norm_name(o["name"]): o for o in ours if o["name"]}

    matches: list[dict] = []
    for _, row in ch_df.iterrows():
        hit = by_handle.get(norm_handle(row["handle"])) or by_name.get(norm_name(row["channel_name"]))
        matches.append(hit or {"status": "not in our lists", "name": row["channel_name"], "handle": row["handle"] or ""})
    ch_df = ch_df.copy()
    ch_df["our_status"] = [m["status"] for m in matches]
    ch_df["our_name"] = [m["name"] for m in matches]

    counts = Counter(ch_df["our_status"])
    total = len(ch_df)
    verdict_counts = Counter(ch_df["overall_verdict"])
    tests_count = len(te_df)
    tracked = ch_df[ch_df["our_status"] == "tracked"]
    cand = ch_df[ch_df["our_status"] == "candidate"]
    untracked = ch_df[ch_df["our_status"] == "not in our lists"]
    next_test = select_next(ch_df, te_df)

    # Market mix from test rows (facts from the pages).
    market_counts = Counter(
        str(m).strip().lower() for m in te_df["market"].dropna()
    )
    market_groups = Counter()
    for m, c in market_counts.items():
        if "stock" in m:
            market_groups["Stock baskets"] += c
        elif "nifty" in m:
            market_groups["India indexes"] += c
        elif any(k in m for k in ("s&p", "nasdaq", "russell", "spy", "qqq", "tqqq")):
            market_groups["US indexes"] += c
        elif "gold" in m and "rotation" not in m:
            market_groups["Gold"] += c
        elif any(k in m for k in ("bitcoin", "btc", "eth", "bnb", "dogecoin", "solana", "xrp", "coin")):
            market_groups["Bitcoin/crypto"] += c
        elif any(k in m for k in ("eur", "usd", "gbp", "jpy", "aud", "nzd", "chf", "cad", "fx", "forex")):
            market_groups["Forex"] += c
        else:
            market_groups["Other mixes/indexes (for example DAX, ETF mixes)"] += c

    hand_check = [
        ("The Rumers", "tracked", "Didn't hold up"),
        ("The Inner Circle Trader", "tracked", "Didn't hold up"),
        ("Trade with Pat", "tracked", "Didn't hold up"),
        ("Swing Trading and Coffee", "tracked", "Weak edge"),
        ("Financial Wisdom", "tracked", "Weak edge"),
        ("Data Trader", "tracked", "Weak edge"),
        ("Simple Swing Trading", "tracked", "Breakeven"),
        ("The Trading Channel", "candidate (skipped list)", "Weak edge"),
    ]
    hand_rows = []
    for our_name, our_status, hand_verdict in hand_check:
        hit = ch_df[ch_df["our_name"] == our_name]
        if hit.empty:
            hand_rows.append([our_name, our_status, hand_verdict, "not found", "", "MISMATCH"])
            continue
        r = hit.iloc[0]
        ok = r["overall_verdict"] == hand_verdict
        hand_rows.append([
            our_name, our_status, hand_verdict, str(r["channel_name"]), str(r["slug"]),
            ("match" if ok else "MISMATCH") + f" ({r['overall_verdict']})",
        ])
    tracked_proof = sorted(set(tracked[tracked["overall_verdict"] == "Proof"]["our_name"]))
    cand_proof = sorted(set(cand[cand["overall_verdict"] == "Proof"]["our_name"]))

    lines: list[str] = []
    lines.append("# litmustrade.live snapshot and cross-check")
    lines.append("")
    lines.append(f"Snapshot date: {date_fetched}. Source: public free pages of https://litmustrade.live/c/ and https://litmustrade.live/c/<slug>/ (plain curl/requests, no login, no paid access). Raw HTML is cached outside git in `data/_cache/litmustrade/`. Facts come from the page text only; a missing value stays blank.")
    lines.append("")
    lines.append("## Counts in the snapshot")
    lines.append("")
    lines.append(f"- Channels: **{total}** — " + ", ".join(f"{v} {verdict_counts.get(v, 0)}" for v in VERDICTS) + ".")
    lines.append(f"- Test rows (from the 'Every test we ran' table on each channel page): **{tests_count}**.")
    lines.append(f"- Channels with a parsed channel page: **{int((~ch_df['overall_verdict'].isna()).sum())}**.")
    lines.append("")
    lines.append("## Cross-check against our lists")
    lines.append("")
    lines.append("Match rule: litmustrade handle (case-insensitive) or channel name against `data/youtube/channels.yaml` (tracked) and `data/youtube/candidates.yaml` (candidate). Litmus Trade names can differ from ours; ICT on litmustrade is `@InnerCircleTrader`, our The Inner Circle Trader.")
    lines.append("")
    lines.append(markdown_table([
        ["tracked (`data/youtube/channels.yaml`)", str(counts.get("tracked", 0))],
        ["candidate (`data/youtube/candidates.yaml` candidates)", str(counts.get("candidate", 0))],
        ["skipped (`data/youtube/candidates.yaml` skipped list)", str(counts.get("skipped", 0))],
        ["written source (`data/youtube/sources.yaml`, `written_only: true`)", str(counts.get("written source", 0))],
        ["not in our lists", str(counts.get("not in our lists", 0))],
        ["total", str(total)],
    ], ["Group", "Channels on litmustrade"]))
    lines.append("")
    lines.append("The Trading Channel is your candidate, but in `data/youtube/candidates.yaml` it sits in the `skipped:` list (reason: inactive since 2024), not in the `candidates:` list. It is counted under skipped.")
    lines.append("")
    lines.append("### Our channels on litmustrade")
    lines.append("")
    ours_rows = []
    for _, r in ch_df[ch_df["our_status"].isin(["tracked", "candidate", "skipped"])].iterrows():
        ours_rows.append([
            fmt(r["our_name"]), f"`{r['slug']}`", fmt(r["channel_name"]), fmt(r["overall_verdict"]),
            fmt(r["strategy_label"]), fmt(r["main_test_market"]), fmt(r["trades"]),
            pct(r["measured_win_rate"]), fmt(r["versions_profitable"]), fmt(r["shared_test_note"]),
        ])
    lines.append(markdown_table(ours_rows, ["Our channel", "Slug", "Litmus name", "Verdict", "Strategy label", "Main test", "Trades", "Measured win", "Versions profitable", "Shared-test note"]))
    lines.append("")
    lines.append("### Hand-check verification")
    lines.append("")
    lines.append("Your quick hand check, checked against the parsed snapshot:")
    lines.append("")
    lines.append(markdown_table(hand_rows, ["Our channel", "Our list", "Hand-check verdict", "Litmus name", "Slug", "Result"]))
    lines.append("")
    if tracked_proof:
        lines.append("Tracked channels that are Proof: " + ", ".join(tracked_proof) + ".")
    else:
        lines.append("**None of our tracked channels (`channels.yaml`) is Proof on litmustrade.**")
    lines.append("")
    if cand_proof:
        lines.append(f"Candidates (`candidates.yaml`) that are Proof: {len(cand_proof)} channels. All of them were added from litmustrade in the next-to-test pass; none is in `channels.yaml`.")
    lines.append("")
    lines.append("Note: Quantified Strategies is Proof on litmustrade. It is not in `channels.yaml` or `candidates.yaml`; we cover it as a written source in `data/youtube/sources.yaml` and `config/claims_sources.yaml`. It is shown in the next-to-test table as a written source and not added as a candidate.")
    lines.append("")

    lines.append("## Next to test (Proof first, then Weak edge)")
    lines.append("")
    lines.append("Selection: all 30 Proof channels plus the first 15 ranked Weak edge rows that are not tracked. That is " + f"**{next_test['channels']} channels = {next_test['unique_tests']} unique tests** (Proof: {next_test['channels_by_verdict'].get('Proof', 0)} channels, {next_test['unique_by_verdict'].get('Proof', 0)} unique tests; Weak edge: {next_test['channels_by_verdict'].get('Weak edge', 0)} channels, {next_test['unique_by_verdict'].get('Weak edge', 0)} unique tests).")
    lines.append("")
    lines.append("Order: unique tests first, then shared-test groups; inside each block, Proof before Weak edge, then more trades on the main test, then higher share of profitable versions, then higher measured win rate. This is a reading order, not a verdict of ours.")
    lines.append("")
    lines.append("Shared tests: one row per test. A group of channels with the same litmustrade test values is one rule, so we test it once. Channels are still listed one by one, and each added candidate row repeats the shared-test note. The groups are: Turtle / Donchian (4 Proof channels, 1 test), Ichimoku (2 Proof channels, 1 test) and Double 7s (2 Proof channels, 1 test; litmustrade prints no shared note for this pair, but the test numbers are identical on both pages).")
    lines.append("")
    lines.append("Our lists: 44 of the 45 channels were added to `data/youtube/candidates.yaml` with `source: litmustrade` (29 Proof + 15 Weak edge). Quantified Strategies (Proof) was not added because we already cover it as a written source. None of the 45 is in `channels.yaml` (tracked list); the 7 channels we already track are listed under Our channels on litmustrade. The Trading Channel stays in the `skipped:` list (inactive since 2024).")
    lines.append("")

    def status_label(member: dict) -> str:
        status = member["our"]["status"]
        if status == "candidate":
            return "candidate (added from litmustrade)" if member["our"].get("litmustrade_slug") else "candidate (already in our list)"
        if status == "written source":
            return "written source (already ours, not added)"
        return status

    next_rows = []
    for i, g in enumerate(next_test["groups"], 1):
        member_cells = []
        tests_cells = []
        status_cells = []
        for m in g["members"]:
            member_cells.append(f"{fmt(m['channel_name'])} (`{m['slug']}`, @{fmt(m['handle'])})")
            tests_cells.append(str(m["tests"]))
            status_cells.append(status_label(m))
        next_rows.append([
            str(i), fmt(g["verdict"]), fmt(g["strategy"]), fmt(g["market"]), fmt(g["trades"]),
            pct(g["measured_win_rate"]), fmt(g["versions_profitable"]),
            "<br>".join(member_cells), "<br>".join(tests_cells),
            "shared test group" if g["shared"] else "unique test", "<br>".join(status_cells),
        ])
    lines.append(markdown_table(next_rows, ["#", "Verdict", "Strategy", "Main test market", "Trades", "Measured win", "Versions profitable", "Channel(s) on litmustrade", "Tests on page", "Test scope", "Our status"]))
    lines.append("")
    lines.append(build_proof_sections(ch_df, te_df))

    def channel_table(df: pd.DataFrame) -> str:
        rows = []
        for _, r in df.iterrows():
            rows.append([
                fmt(r["channel_name"]), f"`{r['slug']}`", fmt(r["handle"]), fmt(r["subscribers"]),
                fmt(r["strategy_label"]), fmt(r["main_test_market"]), fmt(r["trades"]),
                pct(r["claimed_win_rate"]), pct(r["measured_win_rate"]), fmt(r["versions_profitable"]),
                fmt(r["shared_test_note"]),
            ])
        return markdown_table(rows, ["Channel", "Slug", "Handle", "Subscribers", "Strategy label", "Main test", "Trades", "Claimed win", "Measured win", "Versions profitable", "Shared-test note"])

    proof_untracked = untracked[untracked["overall_verdict"] == "Proof"]
    weak_untracked = untracked[untracked["overall_verdict"] == "Weak edge"]
    lines.append(f"## Proof channels not in our lists ({len(proof_untracked)})")
    lines.append("")
    lines.append(channel_table(proof_untracked) if len(proof_untracked) else "None. All 30 Proof channels are now candidates, a skipped entry or a written source.")
    lines.append("")
    lines.append(f"## Weak edge channels not in our lists ({len(weak_untracked)})")
    lines.append("")
    lines.append(channel_table(weak_untracked))
    lines.append("")
    lines.append("## Honest limits")
    lines.append("")
    lines.append("- **Verdicts are theirs, not ours.** We copy their labels (Proof, Weak edge, Breakeven, Didn't hold up, Too few trades) from the public pages. They are a starting point for which channels to test next, not a score for our site.")
    lines.append("- **Their rules are locked.** The free pages show the claim quote, markets, trades, win rates, after-cost result, versions profitable and verdict. The exact entry, exit, stop and filter settings are behind their paid Pro plan. We did not buy or touch any paid plan, so we cannot check how they coded a rule.")
    lines.append("- **Their markets:** the test rows in our snapshot cover " + ", ".join(f"{k} ({v} rows)" for k, v in market_groups.most_common()) + ". Their markets are forex, gold, bitcoin and US indexes; the pages also test India indexes (Nifty 50, Bank Nifty) and stock baskets, and many channels are tested on gold, BTC or short windows (for example 6 or 12 months), not only on US stock indexes.")
    lines.append("- **Their costs and method:** their pages state a flat cost per trade (for example 0.04% round trip on SPY/QQQ), nearby-version checks and a random-entry control. We did not change any of our thresholds, caps, costs or scoring, and their cost model differs from ours.")
    lines.append("- **Coverage is one rule per channel in most cases.** Their pages say how many videos they read (for example '10 of 786 videos read'); the verdict is for the tested rule, not for the whole channel. Some tests are shared with other channels (" + str(int(ch_df["shared_test_note"].notna().sum())) + " channels carry a shared-test note); a shared test is not an independent check of that channel.")
    lines.append("- **Snapshot, not live.** Numbers are as fetched on " + date_fetched + " and can change on their site. Missing numbers are left blank wherever a page did not state them.")
    lines.append("")
    return "\n".join(lines)


def build_readme(ch_df: pd.DataFrame, te_df: pd.DataFrame, date_fetched: str, missing_pages: list[str]) -> str:
    vc = Counter(ch_df["overall_verdict"])
    lines = [
        "# litmustrade.live snapshot",
        "",
        f"Fetched: {date_fetched} (UTC) from the public free pages of https://litmustrade.live/c/ and https://litmustrade.live/c/<slug>/ (no login, no paid access).",
        "",
        "Files:",
        "",
        "- `channels.parquet` — one row per channel listed on `/c/`.",
        "- `tests.parquet` — one row per test in the 'Every test we ran' table on each channel page.",
        "",
        "Counts:",
        "",
        f"- Channels: **{len(ch_df)}** — " + ", ".join(f"{v} {vc.get(v, 0)}" for v in VERDICTS) + ".",
        f"- Test rows: **{len(te_df)}**.",
        f"- Channels with a cached page: **{ch_df['slug'].nunique() - len(missing_pages)}**; missing pages: {len(missing_pages)}." + (f" ({', '.join(missing_pages)})" if missing_pages else ""),
        "",
        "Columns (`channels.parquet`): `channel_name`, `slug`, `handle`, `subscribers` (as shown, for example `2.2M`), `videos_read`, `overall_verdict`, `strategy_label`, `main_test_market`, `trades`, `claimed_win_rate` (percent, blank when the page gives no claim), `measured_win_rate` (percent), `after_costs` (as shown), `versions_profitable` (as shown, for example `72 / 72`), `shared_test_note`, `date_fetched`.",
        "",
        "Columns (`tests.parquet`): `channel_slug`, `claim_quote`, `market`, `timeframe` (only when the page states it, for example `daily`; blank otherwise), `years` (period text as shown, for example `1993-2026`, `12 months`, `11 years, 2015-2026`), `trades`, `claimed_win_rate`, `measured_win_rate`, `verdict`, `strategy`, `after_costs`, `versions_profitable`, `market_raw` (the market cell text).",
        "",
        "Rules: facts come from the page text only. A missing number stays blank (null); it is never guessed. Free pages show verdicts, trades, claimed vs measured win rate and versions profitable; the exact rules are behind their paid Pro plan (not accessed).",
        "",
        "Rebuild: `.venv/bin/python scripts/litmustrade/crawl.py` (polite, cached raw HTML in `data/_cache/litmustrade/`, outside git) then `.venv/bin/python scripts/litmustrade/build_snapshot.py`.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache-dir", type=Path, default=DEFAULT_CACHE)
    ap.add_argument("--out-dir", type=Path, default=SNAPSHOT_DIR)
    ap.add_argument("--doc", type=Path, default=DOC_PATH)
    args = ap.parse_args()

    ch_df, te_df, date_fetched, extra = build_frames(args.cache_dir)
    write_parquet(ch_df, args.out_dir / "channels.parquet")
    write_parquet(te_df, args.out_dir / "tests.parquet")
    (args.out_dir / "README.md").write_text(build_readme(ch_df, te_df, date_fetched, extra["missing_pages"]), encoding="utf-8")
    doc_path = args.doc
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text(build_cross_check(ch_df, te_df, date_fetched), encoding="utf-8")
    print(json.dumps({
        "channels": len(ch_df),
        "tests": len(te_df),
        "verdicts": Counter(ch_df["overall_verdict"]),
        "missing_pages": extra["missing_pages"],
        "date_fetched": date_fetched,
    }, indent=1, default=str))


if __name__ == "__main__":
    main()
