#!/usr/bin/env python3
"""Shared helpers: litmustrade shared-test groups and the "next to test" list.

Reads only the committed snapshot (data/litmustrade/*.parquet) and our
data/youtube lists. No network calls.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
CHANNELS_PATH = REPO_ROOT / "data" / "youtube" / "channels.yaml"
CANDIDATES_PATH = REPO_ROOT / "data" / "youtube" / "candidates.yaml"
SOURCES_PATH = REPO_ROOT / "data" / "youtube" / "sources.yaml"

# Channels in the Proof list (all 30) plus this many top Weak edge rows.
WEAK_EDGE_ROWS = 15

# Channels with the same values here are the same test on litmustrade.
TEST_KEY = [
    "strategy_label",
    "main_test_market",
    "trades",
    "measured_win_rate",
    "versions_profitable",
    "overall_verdict",
]


def norm_handle(value: str | None) -> str:
    return (value or "").strip().lstrip("@").strip().lower()


def norm_name(value: str | None) -> str:
    text = (value or "").lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9\u00c0-\uffff]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def versions_ratio(text: str | None) -> float:
    if not text:
        return -1.0
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)", str(text))
    if not m or int(m.group(2)) == 0:
        return -1.0
    return int(m.group(1)) / int(m.group(2))


def load_ours() -> dict[str, dict]:
    """Our rows keyed by handle and by normalized name.

    Status is one of: tracked, candidate, skipped, written source.
    """
    by_handle: dict[str, dict] = {}
    by_name: dict[str, dict] = {}

    def add(row: dict) -> None:
        h = norm_handle(row.get("handle"))
        n = norm_name(row.get("name"))
        if h and h not in by_handle:
            by_handle[h] = row
        if n and n not in by_name:
            by_name[n] = row

    channels = yaml.safe_load(CHANNELS_PATH.read_text(encoding="utf-8")) or {}
    for item in channels.get("channels", []) or []:
        add({"status": "tracked", "name": item.get("name", ""), "handle": item.get("handle") or "", "id": item.get("id") or "", "source": "channels.yaml"})
    cand = yaml.safe_load(CANDIDATES_PATH.read_text(encoding="utf-8")) or {}
    for item in cand.get("candidates", []) or []:
        add({
            "status": "candidate",
            "name": item.get("name", ""),
            "handle": item.get("handle") or "",
            "id": item.get("id") or "",
            "source": item.get("source") or "",
            "litmustrade_slug": item.get("litmustrade_slug") or "",
            "note": item.get("note") or "",
        })
    for item in cand.get("skipped", []) or []:
        add({
            "status": "skipped",
            "name": item.get("name", ""),
            "handle": item.get("handle") or "",
            "id": item.get("id") or "",
            "source": "skipped list",
            "reason": item.get("reason") or "",
        })
    sources = yaml.safe_load(SOURCES_PATH.read_text(encoding="utf-8")) or {}
    for item in sources.get("channels", []) or []:
        if isinstance(item, dict) and item.get("written_only"):
            add({"status": "written source", "name": item.get("name", ""), "handle": "", "id": "", "source": "data/youtube/sources.yaml"})
    return {"by_handle": by_handle, "by_name": by_name}


def match_ours(row: pd.Series, ours: dict[str, dict]) -> dict:
    hit = ours["by_handle"].get(norm_handle(row["handle"])) or ours["by_name"].get(norm_name(row["channel_name"]))
    if hit:
        return hit
    return {"status": "not in our lists", "name": row["channel_name"], "handle": row["handle"] or "", "id": "", "source": ""}


def test_counts(te_df: pd.DataFrame) -> dict[str, int]:
    return {str(slug): int(n) for slug, n in te_df.groupby("channel_slug").size().items()}


def shared_groups(ch_df: pd.DataFrame) -> dict[str, list[str]]:
    """Map slug to the slugs of its shared-test group (group size > 1 only)."""
    groups: dict[str, list[str]] = {}
    for _, group in ch_df.groupby(TEST_KEY, dropna=False):
        if len(group) > 1:
            slugs = list(group["slug"])
            for slug in slugs:
                groups[slug] = slugs
    return groups


def _sort_pool(df: pd.DataFrame, groups: dict[str, list[str]]) -> pd.DataFrame:
    pool = df.copy()
    shared_note = pool["shared_test_note"].notna() if "shared_test_note" in pool else False
    pool["shared"] = pool["slug"].map(lambda s: s in groups) | shared_note
    pool["vratio"] = pool["versions_profitable"].map(versions_ratio)
    return pool.sort_values(
        ["shared", "trades", "vratio", "measured_win_rate"],
        ascending=[True, False, False, False],
        na_position="last",
    )


def select_next(ch_df: pd.DataFrame, te_df: pd.DataFrame) -> dict:
    """Return the ordered next-to-test groups and counts.

    All Proof channels (30) plus the ranked first 15 Weak edge rows.
    Groups are ordered unique test first, then verdict (Proof before Weak edge).
    """
    ours = load_ours()
    groups = shared_groups(ch_df)
    counts = test_counts(te_df)

    rows = []
    for _, row in ch_df.iterrows():
        item = row.to_dict()
        item["our"] = match_ours(row, ours)
        item["tests"] = counts.get(str(row["slug"]), 0)
        rows.append(item)

    by_verdict: dict[str, list[dict]] = {"Proof": [], "Weak edge": []}
    for item in rows:
        status = item["our"]["status"]
        if status in ("tracked", "skipped"):
            continue
        if item["overall_verdict"] == "Proof":
            by_verdict["Proof"].append(item)
        elif item["overall_verdict"] == "Weak edge":
            # Weak edge rows that were already our candidates (any source) are
            # not in the litmustrade-driven priority list.
            if status == "candidate" and not item["our"].get("litmustrade_slug"):
                continue
            by_verdict["Weak edge"].append(item)

    proof_df = _sort_pool(pd.DataFrame(by_verdict["Proof"]), groups)
    weak_df = _sort_pool(pd.DataFrame(by_verdict["Weak edge"]), groups).head(WEAK_EDGE_ROWS)
    selected = pd.concat([proof_df, weak_df], ignore_index=True)
    selected_by_slug = {item["slug"]: item for item in selected.to_dict("records")}

    # Build one record per unique test group, keeping the best-ranked member first.
    seen: set[str] = set()
    grouped: list[dict] = []
    for item in selected.to_dict("records"):
        slug = item["slug"]
        if slug in seen:
            continue
        members = [selected_by_slug[s] for s in groups.get(slug, [slug]) if s in selected_by_slug]
        for m in members:
            seen.add(m["slug"])
        grouped.append({
            "shared": len(members) > 1,
            "verdict": item["overall_verdict"],
            "strategy": item["strategy_label"],
            "market": item["main_test_market"],
            "trades": item["trades"],
            "measured_win_rate": item["measured_win_rate"],
            "versions_profitable": item["versions_profitable"],
            "members": members,
        })

    # Order: unique tests first (Proof, then Weak edge), then shared groups
    # (Proof, then Weak edge). Inside each block keep the ranked order.
    def block_key(g: dict) -> tuple[int, int]:
        return (0 if not g["shared"] else 1, 0 if g["verdict"] == "Proof" else 1)

    unique_order = [g for g in sorted(grouped, key=block_key) if not g["shared"]]
    shared_order = [g for g in sorted(grouped, key=block_key) if g["shared"]]
    ordered = unique_order + shared_order

    channel_count = len(selected)
    return {
        "groups": ordered,
        "channels": channel_count,
        "unique_tests": len(ordered),
        "channels_by_verdict": Counter(item["overall_verdict"] for item in selected.to_dict("records")),
        "unique_by_verdict": Counter(g["verdict"] for g in ordered),
        "tests_per_group": {
            "Proof": sum(1 for g in ordered if g["verdict"] == "Proof"),
            "Weak edge": sum(1 for g in ordered if g["verdict"] == "Weak edge"),
        },
    }


def candidate_note(item: dict, shared_members: list[dict]) -> str:
    verdict = item["overall_verdict"]
    tests = int(item["tests"])
    label = "test" if tests == 1 else "tests"
    if len(shared_members) > 1:
        others = [m["channel_name"] for m in shared_members if m["slug"] != item["slug"]]
        n = len(others)
        pronoun = "1 other channel" if n == 1 else f"{n} other channels"
        return (
            f"litmustrade: {verdict}; {tests} {label}; shared test "
            f"({item['strategy_label']}, {len(shared_members)} channels, one shared rule with {pronoun})"
        )
    return f"litmustrade: {verdict}; {tests} {label}; unique test"


def build_rows(ch_df: pd.DataFrame, te_df: pd.DataFrame) -> list[dict]:
    """Candidate rows to add for the next-to-test channels not yet in our lists."""
    result = select_next(ch_df, te_df)
    rows: list[dict] = []
    for group in result["groups"]:
        for member in group["members"]:
            if member["our"]["status"] != "not in our lists":
                continue
            handle = str(member["handle"] or "").strip().lstrip("@")
            rows.append({
                "name": member["channel_name"],
                "handle": f"@{handle}" if handle else "",
                "link": f"https://www.youtube.com/@{handle}" if handle else "",
                "source": "litmustrade",
                "litmustrade_slug": member["slug"],
                "note": candidate_note(member, group["members"]),
            })
    return rows
