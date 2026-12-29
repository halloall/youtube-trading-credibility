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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from youtube.util import atomic_write_json, atomic_write_text, read_jsonl

DEFAULT_SHINGLE_SIZE = 3
DEFAULT_SHINGLE_JACCARD = 0.55
DEFAULT_FIELD_OVERLAP = 0.5
DEFAULT_PER_CHANNEL_CAP = 8
DEFAULT_OVERALL_CAP = 20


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
) -> list[dict[str, Any]]:
    """Group testable claims into clusters (per channel)."""
    by_channel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for claim in claims:
        if str(claim.get("testability") or "") == "testable":
            by_channel[str(claim.get("channel_slug") or "unknown")].append(claim)

    clusters: list[dict[str, Any]] = []
    for slug in sorted(by_channel):
        channel_claims = by_channel[slug]
        # First split by required context: asset, timeframe, direction.
        by_context: dict[tuple[Any, Any, Any], list[dict[str, Any]]] = defaultdict(list)
        for claim in channel_claims:
            rn = claim.get("rules_normalised") or {}
            by_context[(rn.get("asset"), rn.get("timeframe"), rn.get("direction"))].append(claim)
        channel_clusters: list[dict[str, Any]] = []
        for context_key, group in by_context.items():
            dsu = _DSU(len(group))
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    if similarity_reason(
                        group[i],
                        group[j],
                        shingle_k=shingle_k,
                        jaccard_threshold=jaccard_threshold,
                        field_threshold=field_threshold,
                    ):
                        dsu.union(i, j)
            grouped: dict[int, list[dict[str, Any]]] = defaultdict(list)
            for idx, claim in enumerate(group):
                grouped[dsu.find(idx)].append(claim)
            for members in grouped.values():
                ordered = sorted(members, key=representative_sort_key)
                rep = ordered[0]
                rn = rep.get("rules_normalised") or {}
                member_ids = sorted(str(m.get("claim_id") or "") for m in members)
                channel_clusters.append(
                    {
                        "cluster_id": _cluster_id(slug, member_ids),
                        "channel": rep.get("channel") or "",
                        "channel_slug": slug,
                        "channel_id": rep.get("channel_id") or "",
                        "representative_claim_id": rep.get("claim_id") or "",
                        "repeat_count": len(members),
                        "member_claim_ids": member_ids,
                        "asset": rn.get("asset"),
                        "timeframe": rn.get("timeframe"),
                        "direction": rn.get("direction"),
                        "rule_text": rule_text(rep),
                        "completeness": completeness_score(rep),
                        "quote_length": len(str(rep.get("quoted_text") or "")),
                        "representative": rep,
                    }
                )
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
        lines.append("| cluster_id | repeat_count | representative | asset | timeframe | direction | rule |")
        lines.append("| --- | ---: | --- | --- | --- | --- | --- |")
        for c in rows:
            lines.append(
                "| {cid} | {n} | {rep} | {asset} | {tf} | {direction} | {rule} |".format(
                    cid=c.get("cluster_id") or "",
                    n=c.get("repeat_count") or 0,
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

    clusters = build_clusters(
        claims,
        shingle_k=shingle_k,
        jaccard_threshold=jaccard_threshold,
        field_threshold=field_threshold,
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
            },
        )
        entry["clusters"] += 1
        if int(cluster.get("repeat_count") or 0) > 1:
            entry["repeated_clusters"] += 1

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
        },
        "representative_selection": "completeness of rules_normalised desc, quote length desc, claim_id asc",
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
) -> list[dict[str, Any]]:
    """Pick top clusters by repeat_count, skipping incomplete rules and capping."""
    items = clusters.get("clusters", []) if isinstance(clusters, dict) else clusters
    eligible = [c for c in items if cluster_has_required_parts(c)]
    per_channel_taken: dict[str, int] = defaultdict(int)
    selected: list[dict[str, Any]] = []
    for cluster in sorted(eligible, key=cluster_sort_key):
        slug = str(cluster.get("channel_slug") or "unknown")
        if per_channel_taken[slug] >= int(per_channel):
            continue
        if len(selected) >= int(overall):
            break
        per_channel_taken[slug] += 1
        selected.append(cluster)
    return selected
