"""Cluster testable claims by similarity to remove duplicate rule windows.

Clusters are built per channel. Two claims can join the same cluster only when
they share asset, timeframe and direction, and either:

- their normalised rule fields (entry blocks, stop rule, target rule) overlap
  substantially, or
- their rule text has a high shingle Jaccard similarity (cheap, no extra
  dependency).

Each cluster has one representative claim: the member with the most complete
``rules_normalised`` object, then the longest quote, then the lowest claim_id
for a stable tie-break. ``repeat_count`` is the number of claims in the cluster.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from youtube.util import atomic_write_json, atomic_write_text, read_jsonl

DEFAULT_SHINGLE_SIZE = 3
DEFAULT_SHINGLE_JACCARD = 0.55
DEFAULT_FIELD_OVERLAP = 0.5
DEFAULT_PER_CHANNEL_CAP = 8
DEFAULT_OVERALL_CAP = 40
# Cross-video idea dedup window for backtesting clusters. 14 days covers a
# burst of videos on the same setup; the same idea 30 days later is a new
# cluster. Claims without a stored date stay in the same idea cluster because
# no date is guessed.
DEFAULT_IDEA_WINDOW_DAYS = 14
# Matched blog post and video (data/claims/blog_video_matches.json) may join
# one cluster with a looser rule-text shingle threshold, because the matcher
# already proved they are the same topic and the same normalised idea.
MATCH_LINK_JACCARD = 0.35


def _norm(value: Any) -> str:
    return unicodedata.normalize("NFKC", str(value or "")).lower()


def tokens(text: Any) -> list[str]:
    """Cheap mixed English/Chinese tokens: words, numbers, single CJK chars."""
    return re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]", _norm(text))


def shingles(text: Any, k: int = DEFAULT_SHINGLE_SIZE) -> set[tuple[str, ...]]:
    toks = tokens(text)
    if not toks:
        return set()
    if len(toks) < k:
        return {(t,) for t in toks}
    return {tuple(toks[i:i + k]) for i in range(len(toks) - k + 1)}


def jaccard(a: set[Any], b: set[Any]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 1.0
    return len(a & b) / len(union)


def rule_text(claim: dict[str, Any]) -> str:
    """Rule text used for shingle similarity."""
    rn = claim.get("rules_normalised") or {}
    parts: list[str] = []
    for block in rn.get("entry_blocks") or []:
        if isinstance(block, dict) and block.get("text"):
            parts.append(str(block["text"]))
    for key in ("stop_rule", "target_rule"):
        part = rn.get(key)
        if isinstance(part, dict) and part.get("text"):
            parts.append(str(part["text"]))
    if not parts:
        for key in ("entry_rule", "stop_rule", "target_rule", "exit_rule"):
            if claim.get(key):
                parts.append(str(claim[key]))
    return " ".join(parts)


def _normalise_idea_text(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).lower()
    return re.sub(r"[\s\W_]+", "", text, flags=re.UNICODE)


def _normalised_block(block: Any) -> dict[str, str] | None:
    if not isinstance(block, dict):
        return None
    out: dict[str, str] = {}
    for key in (
        "block",
        "indicator",
        "operator",
        "period",
        "value",
        "unit",
        "fraction",
        "fast",
        "slow",
        "signal",
        "direction",
        "pattern",
        "level",
        "lookback",
        "mode",
        "relation",
        "target",
    ):
        value = block.get(key)
        if value is not None and value != "":
            out[key] = _norm(value).strip()
    if block.get("text"):
        out["text"] = _normalise_idea_text(block.get("text"))
    return out


def idea_key(claim: dict[str, Any]) -> tuple[str, ...]:
    """Normalised idea identity: channel, asset, side, rule text, stop/exit values."""
    rn = claim.get("rules_normalised") or {}
    rule_parts: list[str] = []
    for block in rn.get("entry_blocks") or []:
        if isinstance(block, dict):
            text = _normalise_idea_text(block.get("text"))
            values = json.dumps(_normalised_block(block), sort_keys=True, ensure_ascii=False)
            rule_parts.append(text + " " + values)
    if not rule_parts:
        for key in ("entry_rule", "exit_rule"):
            if claim.get(key):
                rule_parts.append(_normalise_idea_text(claim.get(key)))
    rule_norm = _normalise_idea_text(" ".join(rule_parts)) or _normalise_idea_text(rule_text(claim))
    stop_norm = json.dumps(_normalised_block(rn.get("stop_rule")), sort_keys=True, ensure_ascii=False)
    exit_norm = json.dumps(_normalised_block(rn.get("target_rule")), sort_keys=True, ensure_ascii=False)
    exit_text = _normalise_idea_text(claim.get("exit_rule"))
    channel = str(
        claim.get("channel_slug")
        or claim.get("channel_id")
        or claim.get("channel")
        or ""
    )
    return (
        channel,
        str(rn.get("asset") or ""),
        str(rn.get("direction") or ""),
        rule_norm,
        stop_norm,
        exit_norm + "|" + exit_text,
    )


def idea_key_id(claim: dict[str, Any]) -> str:
    payload = json.dumps(list(idea_key(claim)), ensure_ascii=False, separators=(",", ":"))
    return "idea_" + hashlib.sha1(payload.encode("utf-8")).hexdigest()[:12]


def source_video_key(claim: dict[str, Any]) -> str:
    return str(
        claim.get("source_url")
        or claim.get("source_id")
        or claim.get("claim_id")
        or ""
    )


def _parse_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).date()
    if isinstance(value, date):
        return value
    if isinstance(value, dict):
        for key in ("published_at", "date", "upload_date", "post_date"):
            parsed = _parse_date(value.get(key))
            if parsed is not None:
                return parsed
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).date()
    except ValueError:
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None


def claim_date(claim: dict[str, Any], date_lookup: dict[str, date] | None = None) -> date | None:
    for key in ("published_at", "published_date", "post_date", "date"):
        parsed = _parse_date(claim.get(key))
        if parsed is not None:
            return parsed
    if date_lookup:
        for key in ("source_id", "video_id", "post_id", "source_url"):
            value = claim.get(key)
            if value and str(value) in date_lookup:
                return date_lookup[str(value)]
    return None


def load_date_lookup(data_dir: str | Path) -> dict[str, date]:
    """Load stored source dates for window checks; never guesses a date."""
    data_dir = Path(data_dir)
    lookup: dict[str, date] = {}

    def add(keys: tuple[Any, ...], value: Any) -> None:
        parsed = _parse_date(value)
        if parsed is None:
            return
        for key in keys:
            if key:
                lookup.setdefault(str(key), parsed)

    video_dates = data_dir / "forward" / "video_dates.json"
    if video_dates.is_file():
        try:
            raw = json.loads(video_dates.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {}
        if isinstance(raw, dict):
            for key, value in raw.items():
                add((key,), value)

    catalog = data_dir / "youtube" / "catalog.jsonl"
    if catalog.is_file():
        for line in catalog.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                add((row.get("video_id"), row.get("id"), row.get("url")), row.get("published_at"))

    blog_index = data_dir / "blog" / "index.jsonl"
    if blog_index.is_file():
        for line in blog_index.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                add(
                    (row.get("item_id"), row.get("source_id"), row.get("url")),
                    row.get("published_at") or row.get("date"),
                )
    return lookup


def load_match_links(data_dir: str | Path) -> list[dict[str, Any]]:
    """Load blog-to-video match links written by claims.matching (may be empty)."""
    path = Path(data_dir) / "claims" / "blog_video_matches.json"
    if not path.is_file():
        return []
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    matches = doc.get("matches") if isinstance(doc, dict) else None
    if not isinstance(matches, list):
        return []
    return [m for m in matches if isinstance(m, dict) and m.get("post_id") and m.get("video_id")]


def _link_lookup(match_links: list[dict[str, Any]] | None) -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
    """Map source ids/urls to a link id, and link id to its preference record."""
    lookup: dict[str, str] = {}
    prefs: dict[str, dict[str, Any]] = {}
    for m in match_links or []:
        post_id, video_id = str(m.get("post_id") or ""), str(m.get("video_id") or "")
        if not post_id or not video_id:
            continue
        link_id = f"link:{post_id}:{video_id}"
        for key in (post_id, m.get("post_url"), video_id, m.get("video_url")):
            if key:
                lookup.setdefault(str(key), link_id)
        prefs[link_id] = {
            "link_id": link_id,
            "post_id": post_id,
            "post_url": m.get("post_url") or "",
            "video_id": video_id,
            "video_url": m.get("video_url") or "",
            "preferred_source": str(m.get("preferred_source") or "equal"),
            "preferred_reason": str(m.get("preferred_reason") or ""),
            "score": m.get("score"),
        }
    return lookup, prefs


def _claim_link_id(claim: dict[str, Any], lookup: dict[str, str]) -> str | None:
    for key in ("source_id", "source_url", "video_id", "post_id"):
        value = claim.get(key)
        if value and str(value) in lookup:
            return lookup[str(value)]
    return None


def _claim_side(claim: dict[str, Any], pref: dict[str, Any]) -> str | None:
    """Return 'post' or 'video' when the claim is one side of a match link."""
    keys = {str(claim.get(k)) for k in ("source_id", "source_url", "video_id", "post_id") if claim.get(k)}
    if keys & {pref.get("post_id"), pref.get("post_url")}:
        return "post"
    if keys & {pref.get("video_id"), pref.get("video_url")}:
        return "video"
    return None


def _block_fields(block: dict[str, Any] | None, prefix: str) -> set[str]:
    if not isinstance(block, dict):
        return set()
    keys = ("block", "indicator", "operator", "period", "value", "unit", "fraction")
    out: set[str] = set()
    for key in keys:
        value = block.get(key)
        if value is not None and value != "":
            out.add(f"{prefix}.{key}={_norm(value)}")
    return out


def rule_field_tokens(claim: dict[str, Any]) -> set[str]:
    """Normalised rule fields as comparable key=value tokens."""
    rn = claim.get("rules_normalised") or {}
    out: set[str] = set()
    for block in rn.get("entry_blocks") or []:
        if isinstance(block, dict):
            out |= _block_fields(block, "entry")
    if isinstance(rn.get("stop_rule"), dict):
        out |= _block_fields(rn["stop_rule"], "stop")
    if isinstance(rn.get("target_rule"), dict):
        out |= _block_fields(rn["target_rule"], "target")
    return out


_SPECIFIC_FIELD_KEYS = {
    "entry.indicator",
    "entry.operator",
    "entry.period",
    "entry.value",
    "stop.indicator",
    "stop.operator",
    "stop.period",
    "stop.value",
    "stop.unit",
    "target.indicator",
    "target.operator",
    "target.period",
    "target.value",
    "target.unit",
    "target.fraction",
}


def field_overlap(a: dict[str, Any], b: dict[str, Any], threshold: float = DEFAULT_FIELD_OVERLAP) -> bool:
    """True when normalised rule fields overlap substantially and specifically."""
    sa, sb = rule_field_tokens(a), rule_field_tokens(b)
    if not sa or not sb:
        return False
    inter = sa & sb
    if not inter:
        return False
    if not any(tok.split("=", 1)[0] in _SPECIFIC_FIELD_KEYS for tok in inter):
        return False
    return len(inter) / max(1, min(len(sa), len(sb))) >= threshold


def similarity_reason(
    a: dict[str, Any],
    b: dict[str, Any],
    *,
    shingle_k: int = DEFAULT_SHINGLE_SIZE,
    jaccard_threshold: float = DEFAULT_SHINGLE_JACCARD,
    field_threshold: float = DEFAULT_FIELD_OVERLAP,
) -> str | None:
    """Return why two same-context claims should cluster, or None."""
    if field_overlap(a, b, threshold=field_threshold):
        return "fields"
    sa = shingles(rule_text(a), shingle_k)
    sb = shingles(rule_text(b), shingle_k)
    if jaccard(sa, sb) >= jaccard_threshold:
        return "shingles"
    return None


def completeness_score(claim: dict[str, Any]) -> int:
    """Count populated normalised rule values (more complete = higher)."""
    rn = claim.get("rules_normalised") or {}
    score = 0
    for key in ("asset", "timeframe", "direction"):
        if rn.get(key) not in (None, ""):
            score += 1
    for block in rn.get("entry_blocks") or []:
        if isinstance(block, dict):
            score += 1 + sum(1 for v in block.values() if v not in (None, ""))
    for key in ("stop_rule", "target_rule"):
        block = rn.get(key)
        if isinstance(block, dict):
            score += 1 + sum(1 for v in block.values() if v not in (None, ""))
    return score


def representative_sort_key(claim: dict[str, Any]) -> tuple[Any, ...]:
    return (
        -completeness_score(claim),
        -len(str(claim.get("quoted_text") or "")),
        str(claim.get("claim_id") or ""),
    )


class _DSU:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _cluster_id(channel_slug: str, member_ids: list[str]) -> str:
    payload = f"{channel_slug}|" + "|".join(sorted(member_ids))
    return "cl_" + hashlib.sha1(payload.encode("utf-8")).hexdigest()[:12]


def build_clusters(
    claims: list[dict[str, Any]],
    *,
    shingle_k: int = DEFAULT_SHINGLE_SIZE,
    jaccard_threshold: float = DEFAULT_SHINGLE_JACCARD,
    field_threshold: float = DEFAULT_FIELD_OVERLAP,
    idea_window_days: int = DEFAULT_IDEA_WINDOW_DAYS,
    date_lookup: dict[str, date] | None = None,
    match_links: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Group testable claims into clusters (per channel).

    Cross-source claims join a cluster only when they have the same normalised
    idea (channel, asset, side, normalised rule text, stop/exit values) and
    their dates are inside the rolling ``idea_window_days`` window. A blog
    post claim and its matched video claim (``match_links``) may join with a
    looser rule-text threshold (``MATCH_LINK_JACCARD``).
    """
    link_lookup, link_prefs = _link_lookup(match_links)
    by_channel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for claim in claims:
        if str(claim.get("testability") or "") == "testable":
            by_channel[str(claim.get("channel_slug") or "unknown")].append(claim)

    clusters: list[dict[str, Any]] = []
    window = int(idea_window_days)
    for slug in sorted(by_channel):
        channel_claims = by_channel[slug]
        claim_dates = {id(c): claim_date(c, date_lookup) for c in channel_claims}
        claim_sources = {id(c): source_video_key(c) for c in channel_claims}
        claim_ideas = {id(c): idea_key(c) for c in channel_claims}
        claim_links = {id(c): _claim_link_id(c, link_lookup) for c in channel_claims}
        # First split by required context: asset, timeframe, direction.
        by_context: dict[tuple[Any, Any, Any], list[dict[str, Any]]] = defaultdict(list)
        for claim in channel_claims:
            rn = claim.get("rules_normalised") or {}
            by_context[(rn.get("asset"), rn.get("timeframe"), rn.get("direction"))].append(claim)
        channel_clusters: list[dict[str, Any]] = []
        for context_key, group in by_context.items():
            ordered_claims = sorted(
                group,
                key=lambda c: (
                    (0, claim_dates[id(c)].isoformat()) if claim_dates[id(c)] else (1, ""),
                    str(c.get("claim_id") or ""),
                ),
            )
            groups: list[dict[str, Any]] = []
            for claim in ordered_claims:
                claim_dt = claim_dates[id(claim)]
                claim_source = claim_sources[id(claim)]
                placed = False
                for cluster_group in groups:
                    members = cluster_group["members"]
                    newest = cluster_group["newest"]
                    if claim_dt is not None and newest is not None:
                        if abs((claim_dt - newest).days) > window:
                            continue
                    same_source = any(claim_sources[id(m)] == claim_source for m in members)
                    same_idea = any(claim_ideas[id(m)] == claim_ideas[id(claim)] for m in members)
                    claim_link = claim_links[id(claim)]
                    same_link = claim_link is not None and any(
                        claim_links[id(m)] == claim_link for m in members
                    )
                    if not (same_source or same_idea or same_link):
                        continue
                    link_jaccard = min(jaccard_threshold, MATCH_LINK_JACCARD)
                    if not any(
                        similarity_reason(
                            claim,
                            member,
                            shingle_k=shingle_k,
                            jaccard_threshold=(
                                link_jaccard
                                if claim_links[id(member)] is not None
                                and claim_links[id(member)] == claim_link
                                else jaccard_threshold
                            ),
                            field_threshold=field_threshold,
                        )
                        for member in members
                    ):
                        continue
                    members.append(claim)
                    if claim_dt is not None and (newest is None or claim_dt > newest):
                        cluster_group["newest"] = claim_dt
                    placed = True
                    break
                if not placed:
                    groups.append({"members": [claim], "newest": claim_dt})
            for cluster_group in groups:
                members = cluster_group["members"]
                member_link_ids = sorted(
                    {claim_links[id(m)] for m in members if claim_links[id(m)] is not None}
                )
                linked_prefs = []
                for lid in member_link_ids:
                    pref = link_prefs.get(lid)
                    if not pref:
                        continue
                    sides = {_claim_side(m, pref) for m in members}
                    if "post" in sides and "video" in sides:
                        linked_prefs.append(pref)

                def member_sort_key(member: dict[str, Any]) -> tuple[Any, ...]:
                    # A fuller side (preferred_source post|video) leads, so the
                    # cluster representative and rule card use the fuller text.
                    rank = 0
                    for pref in linked_prefs:
                        preferred = pref.get("preferred_source")
                        if preferred in ("post", "video") and _claim_side(member, pref) == preferred:
                            rank = -1
                            break
                    return (rank, *representative_sort_key(member))

                ordered = sorted(members, key=member_sort_key)
                rep = ordered[0]
                rn = rep.get("rules_normalised") or {}
                member_ids = sorted(str(m.get("claim_id") or "") for m in members)
                member_dates = [claim_dates[id(m)] for m in members if claim_dates[id(m)] is not None]
                latest = max(member_dates) if member_dates else None
                newest_claim = rep
                if member_dates:
                    newest_claim = sorted(
                        [m for m in members if claim_dates[id(m)] is not None],
                        key=lambda m: (claim_dates[id(m)], str(m.get("claim_id") or "")),
                    )[-1]
                source_videos = sorted({claim_sources[id(m)] for m in members if claim_sources[id(m)]})
                cluster_record = {
                        "cluster_id": _cluster_id(slug, member_ids),
                        "channel": rep.get("channel") or "",
                        "channel_slug": slug,
                        "channel_id": rep.get("channel_id") or "",
                        "representative_claim_id": rep.get("claim_id") or "",
                        "repeat_count": len(members),
                        "member_claim_ids": member_ids,
                        "idea_key": idea_key_id(rep),
                        "latest_date": latest.isoformat() if latest else None,
                        "date": latest.isoformat() if latest else None,
                        "newest_claim_id": newest_claim.get("claim_id") or "",
                        "source_videos": source_videos,
                        "source_video_count": len(source_videos),
                        "asset": rn.get("asset"),
                        "timeframe": rn.get("timeframe"),
                        "direction": rn.get("direction"),
                        "rule_text": rule_text(rep),
                        "completeness": completeness_score(rep),
                        "quote_length": len(str(rep.get("quoted_text") or "")),
                        "representative": rep,
                    }
                if linked_prefs:
                    first = linked_prefs[0]
                    cluster_record["source_types"] = sorted(
                        {str(m.get("source_type") or "unknown") for m in members}
                    )
                    cluster_record["preferred_source"] = first.get("preferred_source")
                    cluster_record["preferred_reason"] = first.get("preferred_reason")
                    cluster_record["cross_source_links"] = [
                        {
                            "post_id": pref.get("post_id"),
                            "video_id": pref.get("video_id"),
                            "preferred_source": pref.get("preferred_source"),
                            "score": pref.get("score"),
                        }
                        for pref in linked_prefs
                    ]
                channel_clusters.append(cluster_record)
        channel_clusters.sort(
            key=lambda c: (
                -int(c["repeat_count"]),
                -int(c["completeness"]),
                -int(c["quote_length"]),
                str(c["representative_claim_id"]),
            )
        )
        clusters.extend(channel_clusters)
    return clusters


def _one_line(value: Any, limit: int = 180) -> str:
    text = " ".join(str(value or "").split()).replace("|", "/")
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text or "-"


def render_clusters_markdown(doc: dict[str, Any]) -> str:
    lines: list[str] = [
        "# Testable claim clusters",
        "",
        f"Generated: {doc.get('generated_at') or ''}",
        f"Testable claims: {doc.get('testable_claims', 0)}; clusters: {doc.get('cluster_count', 0)}.",
        "",
        "Clusters are grouped by channel. `repeat_count` is the number of testable claims in the cluster.",
        "Cross-video idea dedup collapses the same normalised idea inside the rolling window; `latest_date` is the newest claim date and `source_video_count` counts distinct source videos or posts.",
        "Matched blog post and video links from `data/claims/blog_video_matches.json` may join one cluster; such clusters record `preferred_source` (post, video or equal).",
        "Representative = most complete `rules_normalised`, then longest quote.",
        "",
    ]
    clusters = doc.get("clusters") or []
    by_channel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for cluster in clusters:
        by_channel[str(cluster.get("channel_slug") or "unknown")].append(cluster)
    channel_meta = doc.get("by_channel") or {}
    for slug in sorted(by_channel):
        rows = by_channel[slug]
        meta = channel_meta.get(slug) or {}
        name = meta.get("channel") or rows[0].get("channel") or slug
        lines.append(f"## {name} ({slug}) - {len(rows)} clusters")
        lines.append("")
        lines.append("| cluster_id | repeat_count | source_video_count | latest_date | representative | asset | timeframe | direction | rule |")
        lines.append("| --- | ---: | ---: | --- | --- | --- | --- | --- | --- |")
        for c in rows:
            lines.append(
                "| {cid} | {n} | {videos} | {date} | {rep} | {asset} | {tf} | {direction} | {rule} |".format(
                    cid=c.get("cluster_id") or "",
                    n=c.get("repeat_count") or 0,
                    videos=c.get("source_video_count") or 0,
                    date=c.get("latest_date") or "-",
                    rep=c.get("representative_claim_id") or "",
                    asset=_one_line(c.get("asset"), 40),
                    tf=_one_line(c.get("timeframe"), 40),
                    direction=_one_line(c.get("direction"), 40),
                    rule=_one_line(c.get("rule_text"), 240),
                )
            )
        lines.append("")
    if not clusters:
        lines.append("No testable claims to cluster.")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def run_cluster(
    data_dir: str | Path = "data",
    *,
    now: str | None = None,
    shingle_k: int = DEFAULT_SHINGLE_SIZE,
    jaccard_threshold: float = DEFAULT_SHINGLE_JACCARD,
    field_threshold: float = DEFAULT_FIELD_OVERLAP,
    idea_window_days: int = DEFAULT_IDEA_WINDOW_DAYS,
) -> dict[str, Any]:
    """Cluster stored testable claims and write clusters.json and clusters.md."""
    data_dir = Path(data_dir)
    claims_dir = data_dir / "claims"
    index_rows = read_jsonl(claims_dir / "index.jsonl")
    claims: list[dict[str, Any]] = []
    for row in index_rows:
        if str(row.get("testability") or "") != "testable":
            continue
        slug = str(row.get("channel_slug") or "unknown")
        claim_path = claims_dir / slug / f"{row.get('claim_id')}.json"
        claim: dict[str, Any] | None = None
        if claim_path.exists():
            try:
                claim = json.loads(claim_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                claim = None
        if claim is None:
            claim = dict(row)
        claim.setdefault("channel_slug", slug)
        claims.append(claim)

    date_lookup = load_date_lookup(data_dir)
    match_links = load_match_links(data_dir)
    clusters = build_clusters(
        claims,
        shingle_k=shingle_k,
        jaccard_threshold=jaccard_threshold,
        field_threshold=field_threshold,
        idea_window_days=idea_window_days,
        date_lookup=date_lookup,
        match_links=match_links,
    )
    by_channel: dict[str, dict[str, Any]] = {}
    for claim in claims:
        slug = str(claim.get("channel_slug") or "unknown")
        entry = by_channel.setdefault(
            slug,
            {
                "channel": claim.get("channel") or "",
                "channel_id": claim.get("channel_id") or "",
                "testable_claims": 0,
                "clusters": 0,
                "repeated_clusters": 0,
                "multi_video_clusters": 0,
                "cross_source_clusters": 0,
            },
        )
        entry["testable_claims"] += 1
    for cluster in clusters:
        slug = str(cluster.get("channel_slug") or "unknown")
        entry = by_channel.setdefault(
            slug,
            {
                "channel": cluster.get("channel") or "",
                "channel_id": cluster.get("channel_id") or "",
                "testable_claims": 0,
                "clusters": 0,
                "repeated_clusters": 0,
                "multi_video_clusters": 0,
                "cross_source_clusters": 0,
            },
        )
        entry.setdefault("multi_video_clusters", 0)
        entry.setdefault("cross_source_clusters", 0)
        entry["clusters"] += 1
        if int(cluster.get("repeat_count") or 0) > 1:
            entry["repeated_clusters"] += 1
        if int(cluster.get("source_video_count") or 0) > 1:
            entry["multi_video_clusters"] += 1
        if cluster.get("cross_source_links"):
            entry["cross_source_clusters"] += 1

    generated_at = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    doc = {
        "generated_at": generated_at,
        "source": "data/claims/index.jsonl",
        "testable_claims": len(claims),
        "cluster_count": len(clusters),
        "thresholds": {
            "shingle_size": int(shingle_k),
            "shingle_jaccard": float(jaccard_threshold),
            "field_overlap": float(field_threshold),
            "idea_window_days": int(idea_window_days),
        },
        "idea_dedup": {
            "window_days": int(idea_window_days),
            "rule": (
                "Same channel, asset, side, normalised rule text and stop/exit values "
                "collapse into one backtest cluster inside the rolling window; "
                "the newest claim date is kept, repeat_count and source_videos are stored. "
                "Forward scoring stays per call and per video or post."
            ),
        },
        "blog_video_matches": {
            "matches_loaded": len(match_links),
            "collapsed_clusters": sum(1 for c in clusters if c.get("cross_source_links")),
            "by_channel": {
                slug: entry.get("cross_source_clusters", 0)
                for slug, entry in sorted(by_channel.items())
                if entry.get("cross_source_clusters")
            },
            "rule": (
                "A blog post claim and its matched video claim (data/claims/blog_video_matches.json) "
                "in the same channel and inside the idea window collapse when they state the same "
                "normalised idea; the matched pair uses a looser rule-text threshold and stores "
                "preferred_source with the fullest side leading the cluster."
            ),
        },
        "representative_selection": (
            "fuller side of a matched post/video pair first, then completeness of rules_normalised desc, "
            "quote length desc, claim_id asc"
        ),
        "by_channel": dict(sorted(by_channel.items())),
        "clusters": clusters,
    }
    atomic_write_json(claims_dir / "clusters.json", doc)
    atomic_write_text(claims_dir / "clusters.md", render_clusters_markdown(doc))
    return doc


def cluster_has_required_parts(cluster: dict[str, Any]) -> bool:
    """Skip clusters whose representative still has a null entry, stop or target.

    Written blog rules can be testable with entry + exit (target_rule holds
    either a target or an exit condition); they do not need a separate stop.
    """
    rep = cluster.get("representative") or cluster
    rn = rep.get("rules_normalised") or {}
    is_blog = str(rep.get("source_type") or "") == "blog"
    has_stop = bool(rn.get("stop_rule")) or is_blog
    return bool(rn.get("entry_blocks")) and has_stop and bool(rn.get("target_rule"))


def cluster_sort_key(cluster: dict[str, Any]) -> tuple[Any, ...]:
    return (
        -int(cluster.get("repeat_count") or 0),
        -int(cluster.get("completeness") or 0),
        -int(cluster.get("quote_length") or 0),
        str(cluster.get("channel_slug") or ""),
        str(cluster.get("representative_claim_id") or ""),
    )


def select_top_clusters(
    clusters: list[dict[str, Any]] | dict[str, Any],
    *,
    per_channel: int = DEFAULT_PER_CHANNEL_CAP,
    overall: int = DEFAULT_OVERALL_CAP,
    priority: dict[str, int] | None = None,
    excluded: set[str] | None = None,
    uncapped_channels: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Pick top clusters by priority (when given) and repeat_count, skipping incomplete rules and capping.

    Channels in ``uncapped_channels`` (credible creators) have no per-channel
    cap; all channels still share the overall batch cap.
    """
    items = clusters.get("clusters", []) if isinstance(clusters, dict) else clusters
    excluded_ids = {str(item) for item in (excluded or set())}
    eligible = [
        c
        for c in items
        if cluster_has_required_parts(c) and str(c.get("cluster_id") or "") not in excluded_ids
    ]

    def sort_key(cluster: dict[str, Any]) -> tuple[Any, ...]:
        base = cluster_sort_key(cluster)
        if priority is None:
            return base
        tier = int(priority.get(str(cluster.get("cluster_id") or ""), 9))
        return (tier, *base)

    uncapped = {str(s) for s in (uncapped_channels or set())}
    per_channel_taken: dict[str, int] = defaultdict(int)
    selected: list[dict[str, Any]] = []
    for cluster in sorted(eligible, key=sort_key):
        slug = str(cluster.get("channel_slug") or "unknown")
        if slug not in uncapped and per_channel_taken[slug] >= int(per_channel):
            continue
        if len(selected) >= int(overall):
            break
        per_channel_taken[slug] += 1
        selected.append(cluster)
    return selected
