"""Test-priority order for backtest clusters.

This module only changes which clusters get a spec next. It never changes the
scoring thresholds, the 8-per-channel cap, or how a result is scored.
Rules are documented in docs/scoring.md.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from claims.cluster import cluster_has_required_parts, idea_key_id

PRIORITY_TIERS = {
    0: "front: forward band red at any horizon, or backtest band red or gray with tested claims",
    1: "next: creator has no verdict yet (no tested claims / no scorecard row)",
    2: "last: backtest band black",
}

NON_CREDIBLE_PER_CHANNEL_CAP = 8
BATCH_CAP = 40
OWNER_POLICY_QUOTE = (
    'Owner rule: "If a youtuber is credible, do test them all. '
    'If a YouTuber is non-credible, you can just ignore some claims and only test a few you feel useful."'
)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_claims_index(root: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    path = root / "data" / "claims" / "index.jsonl"
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("claim_id"):
            out[str(row["claim_id"])] = row
    return out


def _channel_lookup(channels: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    for channel in channels:
        if not isinstance(channel, dict):
            continue
        if channel.get("channel_id"):
            lookup[str(channel["channel_id"])] = channel
            lookup["id:" + str(channel["channel_id"])] = channel
        if channel.get("name"):
            lookup["name:" + str(channel["name"]).casefold()] = channel
    return lookup


def _find_channel(lookup: dict[str, dict[str, Any]], cluster: dict[str, Any]) -> dict[str, Any]:
    rep = cluster.get("representative") or {}
    for key in (
        cluster.get("channel_id"),
        rep.get("channel_id"),
    ):
        if key and str(key) in lookup:
            return lookup[str(key)]
    for key in (
        cluster.get("channel"),
        rep.get("channel"),
    ):
        if key and ("name:" + str(key).casefold()) in lookup:
            return lookup["name:" + str(key).casefold()]
    return {}


def _spec_ids(root: Path, specs_dir: Path | None = None, spec_ids: set[str] | None = None) -> set[str]:
    ids: set[str] = set(spec_ids or set())
    directory = specs_dir if specs_dir is not None else root / "specs"
    if directory.is_dir():
        ids.update(path.stem for path in directory.glob("*.yaml"))
    summary = _read_json(root / "data" / "backtest" / "summary.json")
    for row in summary.get("specs") or []:
        if isinstance(row, dict) and row.get("claim_id"):
            ids.add(str(row["claim_id"]))
        if isinstance(row, dict) and row.get("blocked"):
            pass
    for row in summary.get("blocked") or []:
        if isinstance(row, dict) and row.get("claim_id"):
            ids.add(str(row["claim_id"]))
    return ids


def build_queue(
    root: str | Path = ".",
    clusters_doc: dict[str, Any] | None = None,
    *,
    specs_dir: str | Path | None = None,
    spec_ids: set[str] | None = None,
) -> dict[str, Any]:
    root = Path(root)
    if clusters_doc is None:
        clusters_doc = _read_json(root / "data" / "claims" / "clusters.json")
    clusters = list(clusters_doc.get("clusters") or [])
    score_index = _read_json(root / "data" / "scorecards" / "index.json")
    forward_doc = _read_json(root / "data" / "scorecards" / "forward_bands.json")
    claims_index = _read_claims_index(root)
    existing_specs = _spec_ids(root, Path(specs_dir) if specs_dir else None, spec_ids)

    score_lookup = _channel_lookup(list(score_index.get("channels") or []))
    forward_lookup = _channel_lookup(list(forward_doc.get("channels") or []))

    tested_idea_keys: set[str] = set()
    for cid in existing_specs:
        row = claims_index.get(cid)
        if row:
            tested_idea_keys.add(idea_key_id(row))

    records: list[dict[str, Any]] = []
    priority_by_cluster: dict[str, int] = {}
    excluded_cluster_ids: set[str] = set()
    channel_rows: dict[str, dict[str, Any]] = {}

    for cluster in clusters:
        slug = str(cluster.get("channel_slug") or "unknown")
        rep = cluster.get("representative") or {}
        name = str(cluster.get("channel") or rep.get("channel") or slug)
        score_channel = _find_channel(score_lookup, cluster)
        forward_channel = _find_channel(forward_lookup, cluster)
        band = str(score_channel.get("band") or "gray")
        tested_claims = int(score_channel.get("tested_claims") or 0)
        has_scorecard = bool(score_channel)
        forward_horizons = forward_channel.get("horizons") or {}
        forward_red = any(
            isinstance(row, dict) and str(row.get("band") or "") == "red"
            for row in forward_horizons.values()
        )
        if forward_red or band == "red" or (band == "gray" and has_scorecard and tested_claims > 0):
            tier = 0
        elif band == "black":
            tier = 2
        else:
            tier = 1

        # Owner rule: a credible creator (forward band red at any horizon, or
        # gray/red backtest band) gets all complete clusters tested and no
        # per-channel cap. A black creator without a red forward band is
        # non-credible: cap 8 new ideas per channel and keep repeats held back.
        credible = bool(forward_red or band in ("gray", "red"))

        idea_id = str(cluster.get("idea_key") or idea_key_id(rep))
        member_ids = {str(cid) for cid in (cluster.get("member_claim_ids") or [])}
        if cluster.get("representative_claim_id"):
            member_ids.add(str(cluster["representative_claim_id"]))
        has_existing_spec = bool(member_ids & existing_specs)
        matches_tested = idea_id in tested_idea_keys
        eligible = cluster_has_required_parts(cluster)

        if not eligible:
            status = "incomplete"
        elif not credible and matches_tested and not has_existing_spec:
            status = "held_back_black_repeat"
        elif has_existing_spec:
            status = "already_tested_cluster"
        else:
            status = "waiting"

        cluster_id = str(cluster.get("cluster_id") or "")
        if status == "held_back_black_repeat":
            excluded_cluster_ids.add(cluster_id)
        elif status == "already_tested_cluster":
            excluded_cluster_ids.add(cluster_id)
        elif status == "waiting":
            priority_by_cluster[cluster_id] = tier

        row = channel_rows.setdefault(
            slug,
            {
                "channel": name,
                "channel_slug": slug,
                "channel_id": str(cluster.get("channel_id") or rep.get("channel_id") or ""),
                "backtest_band": band if has_scorecard else "none",
                "tested_claims": tested_claims,
                "forward_red_any_horizon": forward_red,
                "credible": credible,
                "per_channel_cap": None if credible else NON_CREDIBLE_PER_CHANNEL_CAP,
                "priority_tier": tier,
                "priority_label": PRIORITY_TIERS.get(tier, ""),
                "clusters_total": 0,
                "clusters_eligible": 0,
                "waiting": 0,
                "held_back_black_repeat": 0,
                "already_tested_clusters": 0,
                "incomplete_clusters": 0,
            },
        )
        row["clusters_total"] += 1
        if eligible:
            row["clusters_eligible"] += 1
        row["forward_red_any_horizon"] = row["forward_red_any_horizon"] or forward_red
        row["priority_tier"] = min(int(row["priority_tier"]), tier)
        row["priority_label"] = PRIORITY_TIERS.get(int(row["priority_tier"]), "")
        if status == "waiting":
            row["waiting"] += 1
        elif status == "held_back_black_repeat":
            row["held_back_black_repeat"] += 1
        elif status == "already_tested_cluster":
            row["already_tested_clusters"] += 1
        elif status == "incomplete":
            row["incomplete_clusters"] += 1

        records.append(
            {
                "cluster_id": cluster_id,
                "channel": name,
                "channel_slug": slug,
                "asset": cluster.get("asset"),
                "timeframe": cluster.get("timeframe"),
                "direction": cluster.get("direction"),
                "representative_claim_id": cluster.get("representative_claim_id"),
                "repeat_count": cluster.get("repeat_count"),
                "source_video_count": cluster.get("source_video_count"),
                "latest_date": cluster.get("latest_date") or cluster.get("date"),
                "idea_key": idea_id,
                "backtest_band": band if has_scorecard else "none",
                "forward_red_any_horizon": forward_red,
                "credible": credible,
                "priority_tier": tier,
                "matches_tested_idea": matches_tested,
                "has_existing_spec": has_existing_spec,
                "eligible": eligible,
                "status": status,
            }
        )

    # Include scorecard creators with zero clusters in the report.
    for key, channel in score_lookup.items():
        if key.startswith("id:"):
            continue
        name = str(channel.get("name") or "")
        if not name:
            continue
        slug = str(channel.get("channel_slug") or name)
        score_channel_id = str(channel.get("channel_id") or "")
        if any(
            row["channel"] == name
            or (score_channel_id and row.get("channel_id") == score_channel_id)
            for row in channel_rows.values()
        ):
            continue
        band = str(channel.get("band") or "gray")
        forward_channel = _find_channel(forward_lookup, {"channel": name, "channel_id": channel.get("channel_id")})
        forward_red = any(
            isinstance(row, dict) and str(row.get("band") or "") == "red"
            for row in (forward_channel.get("horizons") or {}).values()
        )
        if forward_red or band == "red" or (band == "gray" and int(channel.get("tested_claims") or 0) > 0):
            tier = 0
        elif band == "black":
            tier = 2
        else:
            tier = 1
        credible = bool(forward_red or band in ("gray", "red"))
        channel_rows[slug] = {
            "channel": name,
            "channel_slug": slug,
            "channel_id": str(channel.get("channel_id") or ""),
            "backtest_band": band,
            "tested_claims": int(channel.get("tested_claims") or 0),
            "forward_red_any_horizon": forward_red,
            "credible": credible,
            "per_channel_cap": None if credible else NON_CREDIBLE_PER_CHANNEL_CAP,
            "priority_tier": tier,
            "priority_label": PRIORITY_TIERS.get(tier, ""),
            "clusters_total": 0,
            "clusters_eligible": 0,
            "waiting": 0,
            "held_back_black_repeat": 0,
            "already_tested_clusters": 0,
            "incomplete_clusters": 0,
        }

    held_back = sum(1 for r in records if r["status"] == "held_back_black_repeat")
    already_tested = sum(1 for r in records if r["status"] == "already_tested_cluster")
    waiting = sum(1 for r in records if r["status"] == "waiting")
    incomplete = sum(1 for r in records if r["status"] == "incomplete")
    rows_sorted = sorted(
        channel_rows.values(),
        key=lambda r: (
            int(r["priority_tier"]),
            r["channel_slug"],
        ),
    )
    front = [r["channel"] for r in rows_sorted if int(r["priority_tier"]) == 0 and int(r["waiting"]) > 0]
    credible_channels = [r["channel"] for r in rows_sorted if bool(r.get("credible"))]
    non_credible_channels = [r["channel"] for r in rows_sorted if not bool(r.get("credible"))]
    credible_slugs = [r["channel_slug"] for r in rows_sorted if bool(r.get("credible"))]
    non_credible_slugs = [r["channel_slug"] for r in rows_sorted if not bool(r.get("credible"))]
    doc = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "data/claims/clusters.json",
        "window_days": int(
            (clusters_doc.get("thresholds") or {}).get("idea_window_days")
            or (clusters_doc.get("idea_dedup") or {}).get("window_days")
            or 14
        ),
        "tiers": {str(k): v for k, v in PRIORITY_TIERS.items()},
        "clusters_total": len(clusters),
        "clusters_eligible": sum(1 for r in records if r["eligible"]),
        "clusters_waiting": waiting,
        "skipped_black_band_repeat": held_back,
        "already_tested_clusters": already_tested,
        "incomplete_clusters": incomplete,
        "front_creators": front,
        "credible_channels": credible_channels,
        "non_credible_channels": non_credible_channels,
        "credible_channel_slugs": credible_slugs,
        "non_credible_channel_slugs": non_credible_slugs,
        "non_credible_per_channel_cap": NON_CREDIBLE_PER_CHANNEL_CAP,
        "batch_cap": BATCH_CAP,
        "owner_policy_quote": OWNER_POLICY_QUOTE,
        "channels": rows_sorted,
        "priority_by_cluster": priority_by_cluster,
        "excluded_cluster_ids": sorted(excluded_cluster_ids),
        "clusters": records,
    }
    return doc


def render_queue_markdown(doc: dict[str, Any]) -> str:
    lines = [
        "# Test priority queue",
        "",
        f"Generated: {doc.get('generated_at')} from `{doc.get('source')}`. Generated file: do not edit by hand.",
        "",
        f"Cross-video idea window: **{doc.get('window_days')} days**. "
        "The priority order only changes which cluster gets a spec next. "
        "It never changes the scoring thresholds or how a result is scored. "
        f"Credible creators have no per-channel cap; non-credible creators keep an {doc.get('non_credible_per_channel_cap', NON_CREDIBLE_PER_CHANNEL_CAP)}-rule cap; the batch cap is {doc.get('batch_cap', BATCH_CAP)} new specs per run.",
        "",
        "## Owner rule",
        "",
        f"> {doc.get('owner_policy_quote') or OWNER_POLICY_QUOTE}",
        "",
        "- **Credible creators** (forward band red at any horizon, or gray/red backtest band): no per-channel cap. Test every complete cluster that is not already tested and not held back.",
        "- **Non-credible creators** (black backtest band and no red forward band): keep the 8 tested-rule cap per channel, new ideas only, and keep black-band repeats held back.",
        "- A black creator can earn more tests if its forward band turns red: it then counts as credible and gets all its complete clusters tested.",
        f"- Batch cap: **{doc.get('batch_cap', BATCH_CAP)}** new specs per run (one job per workflow, under the 8-job Actions limit).",
        "",
        "### Credible creators",
        "",
    ]
    credible = doc.get("credible_channels") or []
    if credible:
        for name in credible:
            lines.append(f"- {name}")
    else:
        lines.append("- None")
    lines.extend(["", "### Non-credible creators", ""])
    non_credible = doc.get("non_credible_channels") or []
    if non_credible:
        for name in non_credible:
            lines.append(f"- {name}")
    else:
        lines.append("- None")
    lines.extend(
        [
        "",
        "## Priority order",
        "",
        f"1. **Front ({doc['tiers']['0']}):** creators whose forward band is red at any horizon, "
        "or whose backtest band is red or gray with an existing scorecard row.",
        "2. **Next:** creators with no verdict yet (no scorecard row or zero tested claims and not forward-red).",
        "3. **Last:** creators whose backtest band is black. A black-band creator gets a spec only for "
        "a new idea; a cluster whose idea repeats an already tested rule is held back.",
        "",
        "## Totals",
        "",
        f"- Clusters total: {doc.get('clusters_total')}",
        f"- Clusters eligible (complete rule): {doc.get('clusters_eligible')}",
        f"- Clusters waiting for a spec: {doc.get('clusters_waiting')}",
        f"- Clusters already covered by an existing spec (same cluster): {doc.get('already_tested_clusters')}",
        f"- **Specs skipped because the creator has a black band and the idea repeats:** {doc.get('skipped_black_band_repeat')}",
        f"- Incomplete clusters (not eligible): {doc.get('incomplete_clusters')}",
        "",
        "## Creators that move to the front",
        "",
        ]
    )
    front = doc.get("front_creators") or []
    if front:
        for name in front:
            lines.append(f"- {name}")
    else:
        lines.append("- None")
    lines.extend(
        [
            "",
            "Skipped now because the creator has a black band and the idea repeats: "
            f"**{doc.get('skipped_black_band_repeat')}**.",
            "",
            "## Queue per creator",
            "",
            "| Creator | Credible? | Backtest band | Tested claims | Forward red? | Tier | Clusters | Eligible | Waiting | Held back (black repeat) | Already tested cluster | Incomplete |",
            "| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in doc.get("channels") or []:
        lines.append(
            "| {name} | {cred} | {band} | {tested} | {fwd} | {tier} | {total} | {eligible} | {waiting} | {held} | {done} | {inc} |".format(
                name=row.get("channel") or "",
                cred="yes" if row.get("credible") else "no",
                band=row.get("backtest_band") or "",
                tested=row.get("tested_claims") or 0,
                fwd="yes" if row.get("forward_red_any_horizon") else "no",
                tier=row.get("priority_tier") if row.get("clusters_total") else "-",
                total=row.get("clusters_total") or 0,
                eligible=row.get("clusters_eligible") or 0,
                waiting=row.get("waiting") or 0,
                held=row.get("held_back_black_repeat") or 0,
                done=row.get("already_tested_clusters") or 0,
                inc=row.get("incomplete_clusters") or 0,
            )
        )
    lines.extend(
        [
            "",
            "## Open question",
            "",
            "The cross-video idea match still uses the exact normalized rule text. Paraphrases of the same rule from one creator therefore count as separate ideas and separate clusters. We keep this exact match for now; loosening it is an open question for a later change, not part of this pass.",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"
