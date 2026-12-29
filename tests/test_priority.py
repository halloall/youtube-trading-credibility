"""Offline tests for test priority and cross-video backtest dedup behavior."""

from __future__ import annotations

import json
from pathlib import Path

from backtest.priority import build_queue
from claims.cluster import idea_key_id, select_top_clusters


def _claim_row(
    cid: str,
    *,
    channel: str = "Black Channel",
    channel_id: str = "UCblack",
    channel_slug: str = "black-channel",
    entry_value: float = 25,
    stop_text: str = "stop below signal low",
    target_value: float = 2.0,
    source_id: str = "vid-test",
) -> dict:
    return {
        "claim_id": cid,
        "channel": channel,
        "channel_id": channel_id,
        "channel_slug": channel_slug,
        "source_type": "video",
        "source_id": source_id,
        "source_url": f"https://www.youtube.com/watch?v={source_id}",
        "published_at": "2026-12-01T00:00:00Z",
        "testability": "testable",
        "quoted_text": "quote " + cid,
        "rules_normalised": {
            "asset": "BTC",
            "timeframe": "1h",
            "direction": "long",
            "entry_blocks": [
                {
                    "block": "indicator_condition",
                    "indicator": "ADX",
                    "operator": "above",
                    "period": 14,
                    "value": entry_value,
                    "text": f"ADX above {entry_value}",
                }
            ],
            "stop_rule": {
                "block": "price_level",
                "indicator": "low",
                "operator": "below",
                "text": stop_text,
            },
            "target_rule": {
                "block": "r_multiple",
                "value": target_value,
                "unit": "r",
                "fraction": 1.0,
                "text": f"take profit at {target_value}R",
            },
        },
    }


def _cluster(cid: str, rep: dict, *, slug: str = "black-channel", latest: str = "2026-12-04") -> dict:
    rn = rep["rules_normalised"]
    return {
        "cluster_id": "cl_" + cid[:10],
        "channel": rep["channel"],
        "channel_slug": slug,
        "channel_id": rep["channel_id"],
        "representative_claim_id": cid,
        "repeat_count": 1,
        "member_claim_ids": [cid],
        "idea_key": idea_key_id(rep),
        "source_videos": [rep["source_url"]],
        "source_video_count": 1,
        "latest_date": latest,
        "date": latest,
        "asset": rn["asset"],
        "timeframe": rn["timeframe"],
        "direction": rn["direction"],
        "rule_text": "ADX above 25",
        "completeness": 10,
        "quote_length": 10,
        "representative": rep,
    }


def _write_root(tmp_path: Path) -> tuple[Path, dict, dict, dict]:
    root = tmp_path / "repo"
    for path in (
        root / "data" / "scorecards",
        root / "data" / "claims",
        root / "specs",
    ):
        path.mkdir(parents=True, exist_ok=True)
    tested = _claim_row("aaaaaaaaaaaaaaaa", source_id="vid-tested")
    repeat = _claim_row("bbbbbbbbbbbbbbbb", source_id="vid-repeat")
    new = _claim_row("cccccccccccccccc", entry_value=30, source_id="vid-new")
    with (root / "data" / "claims" / "index.jsonl").open("w", encoding="utf-8") as fh:
        for row in (tested, repeat, new):
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    (root / "specs" / "aaaaaaaaaaaaaaaa.yaml").write_text("claim_id: aaaaaaaaaaaaaaaa\n", encoding="utf-8")
    index = {
        "channels": [
            {
                "name": "Black Channel",
                "channel_id": "UCblack",
                "band": "black",
                "tested_claims": 1,
                "total_trades": 100,
            }
        ]
    }
    (root / "data" / "scorecards" / "index.json").write_text(json.dumps(index), encoding="utf-8")
    forward = {
        "channels": [
            {
                "name": "Black Channel",
                "channel_id": "UCblack",
                "horizons": {
                    "1w": {"n": 30, "hit_rate": 0.4, "mean_excess_return": -0.1, "band": "black"},
                    "1m": {"n": 0, "band": "gray"},
                    "1q": {"n": 0, "band": "gray"},
                    "1y": {"n": 0, "band": "gray"},
                },
            }
        ]
    }
    (root / "data" / "scorecards" / "forward_bands.json").write_text(json.dumps(forward), encoding="utf-8")
    repeat_cluster = _cluster("bbbbbbbbbbbbbbbb", repeat)
    new_cluster = _cluster("cccccccccccccccc", new)
    # A third cluster collapsed with the already tested claim.
    tested_cluster = _cluster("aaaaaaaaaaaaaaaa", tested, latest="2026-12-02")
    doc = {"clusters": [repeat_cluster, new_cluster, tested_cluster]}
    (root / "data" / "claims" / "clusters.json").write_text(json.dumps(doc), encoding="utf-8")
    return root, doc, repeat_cluster, new_cluster


def test_black_band_repeat_cluster_held_back_while_new_idea_allowed(tmp_path: Path):
    root, doc, repeat_cluster, new_cluster = _write_root(tmp_path)
    queue = build_queue(root, doc)
    assert queue["skipped_black_band_repeat"] == 1  # repeat idea only; tested cluster is already covered
    assert repeat_cluster["cluster_id"] in queue["excluded_cluster_ids"]
    assert new_cluster["cluster_id"] not in queue["excluded_cluster_ids"]
    assert queue["priority_by_cluster"].get(new_cluster["cluster_id"]) == 2
    assert queue["channels"][0]["waiting"] == 1
    assert queue["channels"][0]["held_back_black_repeat"] == 1
    assert queue["channels"][0]["already_tested_clusters"] == 1
    assert queue["channels"][0]["credible"] is False
    assert queue["non_credible_channels"] == ["Black Channel"]
    assert queue["batch_cap"] == 40


def test_select_top_clusters_uses_priority_tiers():
    def fake(cid: str, repeat: int) -> dict:
        return {
            "cluster_id": cid,
            "channel_slug": "chan",
            "repeat_count": repeat,
            "completeness": 5,
            "quote_length": 5,
            "representative_claim_id": cid,
            "representative": {
                "rules_normalised": {
                    "entry_blocks": [{"block": "indicator_condition", "indicator": "ADX", "operator": "above", "value": 25}],
                    "stop_rule": {"block": "price_level"},
                    "target_rule": {"block": "r_multiple", "value": 2},
                }
            },
        }

    clusters = {"clusters": [fake("low", 10), fake("front", 1), fake("middle", 5)]}
    priority = {"low": 2, "front": 0, "middle": 1}
    selected = select_top_clusters(clusters, per_channel=8, overall=20, priority=priority)
    assert [c["cluster_id"] for c in selected] == ["front", "middle", "low"]


def test_forward_scoring_stays_per_call_not_collapsed_across_videos(tmp_path: Path):
    # The existing forward dedup test covers same-video repeats; this checks
    # that the backtest cluster window never changes the forward dedup rule.
    from forward.scorer import dedup_calls

    calls = [
        {"claim_id": "c1", "channel": "Chan", "channel_id": "UC1", "source_type": "video", "source_id": "v1", "asset": "BTC-USD", "direction": "long", "call_date": "2026-12-01", "repeat_count": 1},
        {"claim_id": "c2", "channel": "Chan", "channel_id": "UC1", "source_type": "video", "source_id": "v2", "asset": "BTC-USD", "direction": "long", "call_date": "2026-12-04", "repeat_count": 1},
    ]
    claims = {
        "c1": {"entry_rule": "ADX above 25", "exit_rule": "TP 2R", "stop_rule": "low", "target_rule": "2R", "risk_rule": ""},
        "c2": {"entry_rule": "ADX above 25", "exit_rule": "TP 2R", "stop_rule": "low", "target_rule": "2R", "risk_rule": ""},
    }
    kept, stats = dedup_calls(calls, claims)
    assert len(kept) == 2
    assert stats["removed"] == 0


def test_make_specs_reports_and_skips_black_band_repeats(tmp_path: Path):
    import importlib.util

    root_dir = Path(__file__).resolve().parents[1]
    path = root_dir / "scripts" / "backtest" / "make_specs.py"
    spec = importlib.util.spec_from_file_location("make_specs_priority_test", path)
    assert spec and spec.loader
    make_specs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make_specs)

    root, _doc, repeat_cluster, new_cluster = _write_root(tmp_path)
    summary = make_specs.make_specs(
        root=root,
        clusters_path=root / "data" / "claims" / "clusters.json",
        specs_dir=root / "specs",
    )
    assert summary["skipped_black_band_repeat"] == 1
    assert summary["created"] == 1
    assert summary["specs"][0]["claim_id"] == new_cluster["representative_claim_id"]
    assert (root / "specs" / f"{new_cluster['representative_claim_id']}.yaml").is_file()
    assert not (root / "specs" / f"{repeat_cluster['representative_claim_id']}.yaml").exists()
    assert "skipped_black_band_repeat" in summary


def test_credible_creator_uncapped_and_repeats_not_held(tmp_path: Path):
    root, doc, repeat_cluster, new_cluster = _write_root(tmp_path)
    # Make the black creator credible through a red forward band at one horizon.
    forward_path = root / "data" / "scorecards" / "forward_bands.json"
    forward = json.loads(forward_path.read_text(encoding="utf-8"))
    forward["channels"][0]["horizons"]["1w"]["band"] = "red"
    forward_path.write_text(json.dumps(forward), encoding="utf-8")
    queue = build_queue(root, doc)
    assert queue["skipped_black_band_repeat"] == 0
    assert queue["channels"][0]["credible"] is True
    assert queue["channels"][0]["per_channel_cap"] is None
    assert queue["credible_channels"] == ["Black Channel"]
    assert repeat_cluster["cluster_id"] not in queue["excluded_cluster_ids"]
    assert queue["priority_by_cluster"].get(repeat_cluster["cluster_id"]) == 0
    assert new_cluster["cluster_id"] not in queue["excluded_cluster_ids"]


def test_select_top_clusters_uncapped_credible_and_batch_cap():
    from backtest.priority import BATCH_CAP, NON_CREDIBLE_PER_CHANNEL_CAP

    assert BATCH_CAP == 40
    assert NON_CREDIBLE_PER_CHANNEL_CAP == 8

    def fake(cid: str, slug: str, repeat: int) -> dict:
        return {
            "cluster_id": cid,
            "channel_slug": slug,
            "repeat_count": repeat,
            "completeness": 5,
            "quote_length": 5,
            "representative_claim_id": cid,
            "representative": {
                "rules_normalised": {
                    "entry_blocks": [{"block": "indicator_condition", "indicator": "ADX", "operator": "above", "value": 25}],
                    "stop_rule": {"block": "price_level"},
                    "target_rule": {"block": "r_multiple", "value": 2},
                }
            },
        }

    clusters = {"clusters": [fake(f"cred{i:02d}", "credible", 20 - i) for i in range(12)] + [fake(f"non{i:02d}", "noncredible", 100 - i) for i in range(12)]}
    selected = select_top_clusters(clusters, per_channel=8, overall=40, uncapped_channels={"credible"})
    credible = [c for c in selected if c["channel_slug"] == "credible"]
    non_credible = [c for c in selected if c["channel_slug"] == "noncredible"]
    assert len(credible) == 12  # credible creator has no per-channel cap
    assert len(non_credible) == 8  # non-credible creator keeps the 8-rule cap
    assert len(selected) == 20  # total is below the 40 batch cap here
