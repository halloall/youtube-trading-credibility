"""Offline tests for the incremental backtest batch runner and index writer."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pyarrow.parquet as pq

from backtest.incremental import (
    RESULTS_INDEX_COLUMNS,
    RESULTS_INDEX_REL,
    STATE_REL,
    load_state,
    run_incremental_batch,
    select_new_clusters,
    write_results_index,
)
from claims.cluster import idea_key_id


def _rules(
    *,
    asset: str | None = "BTC",
    entry_value: float = 25,
    with_action: bool = True,
) -> dict:
    return {
        "asset": asset,
        "timeframe": "1d",
        "direction": "long",
        "entry_blocks": [
            {
                "block": "indicator_condition",
                "indicator": "ADX",
                "operator": "above",
                "period": 14,
                "value": entry_value,
                "text": f"ADX above {entry_value}" if with_action else f"ADX above {entry_value}",
            }
        ],
        "stop_rule": {
            "block": "price_level",
            "indicator": "low",
            "operator": "below",
            "text": "stop below signal low",
        },
        "target_rule": {
            "block": "r_multiple",
            "value": 2.0,
            "unit": "r",
            "fraction": 1.0,
            "text": "take profit at 2R",
        },
    }


def _claim(cid: str, channel: str, channel_id: str, slug: str, rules: dict) -> dict:
    return {
        "claim_id": cid,
        "channel": channel,
        "channel_id": channel_id,
        "channel_slug": slug,
        "source_type": "video",
        "source_id": "vid-" + cid[:6],
        "source_url": f"https://www.youtube.com/watch?v=vid-{cid[:6]}",
        "published_at": "2026-12-01T00:00:00Z",
        "testability": "testable",
        "quoted_text": "quote " + cid,
        "rules_normalised": rules,
    }


def _cluster(
    cid: str,
    *,
    channel: str = "Black Channel",
    channel_id: str = "UCblack",
    slug: str = "black-channel",
    rules: dict | None = None,
    cluster_id: str | None = None,
    extra_members: list[str] | None = None,
) -> dict:
    rep_claim = cid
    rules = rules or _rules()
    rep = _claim(rep_claim, channel, channel_id, slug, rules)
    members = sorted({cid, *(extra_members or [])})
    return {
        "cluster_id": cluster_id or ("cl_" + cid[:10]),
        "channel": channel,
        "channel_slug": slug,
        "channel_id": channel_id,
        "representative_claim_id": cid,
        "repeat_count": len(members),
        "member_claim_ids": members,
        "idea_key": idea_key_id(rep),
        "source_videos": [rep["source_url"]],
        "source_video_count": 1,
        "latest_date": "2026-12-04",
        "date": "2026-12-04",
        "asset": rules.get("asset"),
        "timeframe": rules.get("timeframe"),
        "direction": rules.get("direction"),
        "rule_text": "ADX above threshold",
        "completeness": 10,
        "quote_length": 10,
        "representative": rep,
    }


def _base_root(tmp_path: Path, clusters: list[dict], *, channels: list[dict] | None = None) -> Path:
    root = tmp_path / "repo"
    for path in (
        root / "data" / "claims",
        root / "data" / "scorecards",
        root / "data" / "backtest",
        root / "specs",
        root / "docs" / "strategies",
    ):
        path.mkdir(parents=True, exist_ok=True)
    (root / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD").mkdir(parents=True, exist_ok=True)
    (root / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet").write_bytes(b"")
    (root / "data" / "claims" / "clusters.json").write_text(
        json.dumps({"clusters": clusters}), encoding="utf-8"
    )
    (root / "data" / "claims" / "index.jsonl").write_text("", encoding="utf-8")
    score_index = {"channels": channels or []}
    (root / "data" / "scorecards" / "index.json").write_text(
        json.dumps(score_index), encoding="utf-8"
    )
    (root / "data" / "scorecards" / "forward_bands.json").write_text(
        json.dumps({"channels": []}), encoding="utf-8"
    )
    return root


def _fake_execute_factory(calls: list[str] | None = None, *, trades: int = 30):
    calls = calls if calls is not None else []

    def execute(spec_path: Path, root: Path, random_runs: int, seed: int) -> dict:
        import yaml

        spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        cid = spec["claim_id"]
        calls.append(cid)
        result = {
            "claim_id": cid,
            "cost_bps_side": 5.0,
            "low_cost_bps_side": 2.0,
            "cost_scenarios": {
                "2": {
                    "cost_bps_side": 2.0,
                    "metrics": {
                        "trades": trades,
                        "profit_factor": 2.0,
                        "total_return": 0.5,
                        "max_drawdown": 0.1,
                    },
                    "random_control": {"total_return": {"percentile": 0.9}},
                    "walk_forward": {
                        "in_sample": {"metrics": {"trades": 20, "total_return": 0.2}},
                        "out_of_sample": {"metrics": {"trades": 10, "total_return": 0.3}},
                    },
                }
            },
            "meta": {
                "claim_id": cid,
                "channel": spec.get("channel"),
                "generated_at": "2026-12-30T00:00:00+00:00",
            },
            "metrics": {
                "trades": trades,
                "win_rate": 0.5,
                "profit_factor": 1.8,
                "total_return": 0.4,
                "max_drawdown": 0.15,
                "signals_total": 40,
                "skipped_invalid_stop": 1,
                "skipped_invalid_target": 0,
                "skipped_stop_too_wide": 0,
            },
            "benchmark": {"total_return": 0.1, "max_drawdown": 0.2},
            "random_control": {"runs": 200, "total_return": {"percentile": 0.8, "median": 0.0}},
            "walk_forward": {
                "in_sample": {"metrics": {"trades": 20, "total_return": 0.2}},
                "out_of_sample": {"metrics": {"trades": 10, "total_return": 0.18}},
            },
            "yearly": {},
            "trades": [],
        }
        out = root / "data" / "backtest" / f"{cid}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result), encoding="utf-8")
        return result

    return execute


def test_select_new_clusters_keeps_batch_and_credible_caps(tmp_path: Path):
    cred_rules = _rules(entry_value=30)
    black_rules = _rules(entry_value=25)
    clusters = [
        _cluster(f"c{i:015x}", channel="Credible Channel", channel_id="UCcred", slug="credible", rules=cred_rules)
        for i in range(45)
    ] + [
        _cluster(f"b{i:015x}", channel="Black Channel", channel_id="UCblack", slug="black-channel", rules=black_rules)
        for i in range(12)
    ]
    channels = [
        {
            "name": "Credible Channel",
            "channel_id": "UCcred",
            "channel_slug": "credible",
            "band": "black",
            "tested_claims": 1,
        },
        {
            "name": "Black Channel",
            "channel_id": "UCblack",
            "channel_slug": "black-channel",
            "band": "black",
            "tested_claims": 3,
        },
    ]
    root = _base_root(tmp_path, clusters, channels=channels)
    forward = {
        "channels": [
            {
                "name": "Credible Channel",
                "channel_id": "UCcred",
                "horizons": {"1w": {"n": 30, "band": "red"}},
            }
        ]
    }
    (root / "data" / "scorecards" / "forward_bands.json").write_text(
        json.dumps(forward), encoding="utf-8"
    )
    selected, meta = select_new_clusters(root)
    assert meta["batch_cap"] == 40
    assert meta["non_credible_per_channel_cap"] == 8
    assert len(selected) == 40
    assert {c["channel_slug"] for c in selected} == {"credible"}

    black_root = _base_root(tmp_path / "black", clusters[:0] + clusters[45:], channels=[channels[1]])
    selected_black, _ = select_new_clusters(black_root)
    assert len(selected_black) == 8
    assert {c["channel_slug"] for c in selected_black} == {"black-channel"}


def test_select_new_clusters_skips_claim_recorded_in_state_even_if_cluster_changes(tmp_path: Path):
    clusters = [
        _cluster(f"a{i:015x}", rules=_rules(entry_value=20 + i)) for i in range(8)
    ]
    channels = [
        {"name": "Black Channel", "channel_id": "UCblack", "channel_slug": "black-channel", "band": "black", "tested_claims": 3}
    ]
    root = _base_root(tmp_path, clusters, channels=channels)
    first_selected, _ = select_new_clusters(root)
    assert len(first_selected) == 8
    tested_id = first_selected[0]["representative_claim_id"]
    # Same claim id in a changed cluster id must still be skipped.
    changed = [dict(c) for c in clusters]
    for cluster in changed:
        if cluster["representative_claim_id"] == tested_id:
            cluster["cluster_id"] = "cl_changed_members"
            cluster["member_claim_ids"] = sorted(set(cluster["member_claim_ids"]) | {"ffffffffffffffff"})
    (root / "data" / "claims" / "clusters.json").write_text(json.dumps({"clusters": changed}), encoding="utf-8")
    state = {
        "claims": {tested_id: {"cluster_id": "cl_old", "tested": True, "status": "done"}},
        "clusters": {},
    }
    selected, _ = select_new_clusters(root, state)
    assert len(selected) == 7
    assert tested_id not in {c["representative_claim_id"] for c in selected}


def test_incremental_runner_builds_specs_runs_ready_and_rerun_is_noop(tmp_path: Path):
    ready = _cluster("aaaaaaaaaaaaaaaa", rules=_rules())
    blocked = _cluster("bbbbbbbbbbbbbbbb", rules=_rules(asset=None))
    channels = [
        {"name": "Black Channel", "channel_id": "UCblack", "channel_slug": "black-channel", "band": "black", "tested_claims": 3}
    ]
    root = _base_root(tmp_path, [ready, blocked], channels=channels)
    calls: list[str] = []
    first = run_incremental_batch(
        root,
        max_wall_minutes=25,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
        update_scorecards=False,
    )
    assert first["no_op"] is False
    assert first["clusters_picked"] == 2
    assert first["claims_picked"] == 2
    assert first["specs_created"] == 2
    assert first["specs_blocked"] == 1
    assert first["specs_ran"] == 1
    assert first["ran_claim_ids"] == ["aaaaaaaaaaaaaaaa"]
    assert calls == ["aaaaaaaaaaaaaaaa"]
    assert first["results_index_rows"] == 2
    assert first["summary_counts"]["done"] == 1
    assert first["summary_counts"]["blocked"] == 1
    assert (root / STATE_REL).is_file()
    assert (root / RESULTS_INDEX_REL).is_file()
    state = load_state(root)
    assert state["claims"]["aaaaaaaaaaaaaaaa"]["tested"] is True
    assert state["claims"]["aaaaaaaaaaaaaaaa"]["status"] == "done"
    assert state["claims"]["bbbbbbbbbbbbbbbb"]["tested"] is False
    assert state["claims"]["bbbbbbbbbbbbbbbb"]["status"] == "blocked"
    assert state["clusters"]["cl_aaaaaaaaaa"]["tested"] is True

    table = pq.read_table(root / RESULTS_INDEX_REL)
    assert table.column_names == list(RESULTS_INDEX_COLUMNS)
    rows = {row["claim_id"]: row for row in table.to_pylist()}
    assert rows["aaaaaaaaaaaaaaaa"]["run_status"] == "done"
    assert rows["aaaaaaaaaaaaaaaa"]["cluster_id"] == "cl_aaaaaaaaaa"
    assert rows["aaaaaaaaaaaaaaaa"]["spec_path"] == "specs/aaaaaaaaaaaaaaaa.yaml"
    assert rows["aaaaaaaaaaaaaaaa"]["trades"] == 30
    assert rows["aaaaaaaaaaaaaaaa"]["profit_factor_5bp"] == 1.8
    assert rows["aaaaaaaaaaaaaaaa"]["profit_factor_2bp"] == 2.0
    assert rows["aaaaaaaaaaaaaaaa"]["total_return_5bp"] == 0.4
    assert rows["aaaaaaaaaaaaaaaa"]["total_return_2bp"] == 0.5
    assert rows["bbbbbbbbbbbbbbbb"]["run_status"] == "blocked"
    assert rows["bbbbbbbbbbbbbbbb"]["trades"] is None
    metadata = pq.ParquetFile(root / RESULTS_INDEX_REL).metadata
    assert metadata.row_group(0).column(0).compression == "ZSTD"

    before = {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in (STATE_REL, RESULTS_INDEX_REL, "data/backtest/summary.json")
    }
    second = run_incremental_batch(
        root,
        max_wall_minutes=25,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
        update_scorecards=False,
    )
    assert second["no_op"] is True
    assert second["clusters_picked"] == 0
    assert second["specs_created"] == 0
    assert second["specs_ran"] == 0
    assert second["results_index_rows"] == 2
    assert calls == ["aaaaaaaaaaaaaaaa"]
    after = {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in (STATE_REL, RESULTS_INDEX_REL, "data/backtest/summary.json")
    }
    assert before == after


def test_incremental_runner_wall_cap_defers_rest_to_next_batch(tmp_path: Path):
    first_cluster = _cluster("aaaaaaaaaaaaaaaa", rules=_rules(entry_value=25))
    second_cluster = _cluster("cccccccccccccccc", rules=_rules(entry_value=30))
    channels = [
        {"name": "Black Channel", "channel_id": "UCblack", "channel_slug": "black-channel", "band": "black", "tested_claims": 3}
    ]
    root = _base_root(tmp_path, [first_cluster, second_cluster], channels=channels)
    ticks = iter([0.0, 1.0, 120.0, 120.0])
    calls: list[str] = []
    capped = run_incremental_batch(
        root,
        max_wall_minutes=1.0,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
        monotonic_fn=lambda: next(ticks),
        update_scorecards=False,
    )
    assert capped["specs_created"] == 2
    assert capped["specs_ran"] == 1
    assert capped["ran_claim_ids"] == ["aaaaaaaaaaaaaaaa"]
    assert capped["deferred_claim_ids"] == ["cccccccccccccccc"]
    assert calls == ["aaaaaaaaaaaaaaaa"]
    state = load_state(root)
    assert state["claims"]["cccccccccccccccc"]["status"] == "not_run"
    assert state["claims"]["cccccccccccccccc"]["tested"] is False
    assert capped["summary_counts"]["done"] == 1
    assert capped["summary_counts"]["not_run"] == 1
    assert capped["results_index_rows"] == 2
    statuses = {
        row["claim_id"]: row["run_status"]
        for row in pq.read_table(root / RESULTS_INDEX_REL).to_pylist()
    }
    assert statuses == {
        "aaaaaaaaaaaaaaaa": "done",
        "cccccccccccccccc": "not_run",
    }

    resumed = run_incremental_batch(
        root,
        max_wall_minutes=25,
        random_runs=2,
        seed=1,
        execute=_fake_execute_factory(calls),
        update_scorecards=False,
    )
    assert resumed["no_op"] is False
    assert resumed["selection_deferred_for_pending"] is True
    assert resumed["clusters_picked"] == 0
    assert resumed["specs_created"] == 0
    assert resumed["specs_ran"] == 1
    assert resumed["ran_claim_ids"] == ["cccccccccccccccc"]
    assert calls == ["aaaaaaaaaaaaaaaa", "cccccccccccccccc"]
    assert resumed["summary_counts"]["done"] == 2
    assert resumed["results_index_rows"] == 2


def test_results_index_writer_schema_and_cost_columns(tmp_path: Path):
    clusters = _cluster("aaaaaaaaaaaaaaaa")
    summary = {
        "specs": [
            {
                "claim_id": "aaaaaaaaaaaaaaaa",
                "channel": "Black Channel",
                "spec_path": "specs/aaaaaaaaaaaaaaaa.yaml",
                "status": "done",
                "trades": 30,
                "win_rate": 0.5,
                "profit_factor": 1.8,
                "total_return": 0.4,
                "max_drawdown": 0.15,
                "random_control_percentile": 0.8,
                "in_sample_return": 0.2,
                "out_of_sample_return": 0.18,
                "low_cost_trades": 30,
                "low_cost_profit_factor": 2.0,
                "low_cost_total_return": 0.5,
                "low_cost_max_drawdown": 0.1,
                "low_cost_random_control_percentile": 0.9,
                "low_cost_in_sample_return": 0.25,
                "low_cost_out_of_sample_return": 0.3,
                "generated_at": "2026-12-30T00:00:00+00:00",
            },
            {
                "claim_id": "bbbbbbbbbbbbbbbb",
                "channel": "Black Channel",
                "spec_path": "specs/bbbbbbbbbbbbbbbb.yaml",
                "status": "no_signal",
                "trades": 0,
                "win_rate": None,
                "profit_factor": None,
                "total_return": 0.0,
                "max_drawdown": 0.0,
                "low_cost_trades": None,
                "generated_at": None,
            },
            {
                "claim_id": "cccccccccccccccc",
                "channel": "Black Channel",
                "spec_path": "specs/cccccccccccccccc.yaml",
                "status": "blocked",
                "trades": None,
                "generated_at": None,
            },
        ]
    }
    root = tmp_path / "repo"
    (root / "data" / "claims").mkdir(parents=True)
    (root / "data" / "claims" / "clusters.json").write_text(
        json.dumps({"clusters": [clusters]}), encoding="utf-8"
    )
    info = write_results_index(root, summary=summary, clusters_doc={"clusters": [clusters]})
    assert info["rows"] == 3
    assert info["compression"] == "zstd:17"
    out = root / RESULTS_INDEX_REL
    assert out.is_file()
    assert out.stat().st_size < 20_000
    table = pq.read_table(out)
    assert table.column_names == list(RESULTS_INDEX_COLUMNS)
    rows = {row["claim_id"]: row for row in table.to_pylist()}
    done = rows["aaaaaaaaaaaaaaaa"]
    assert done["cluster_id"] == "cl_aaaaaaaaaa"
    assert done["trades"] == 30
    assert done["trades_2bp"] == 30
    assert done["profit_factor_5bp"] == 1.8
    assert done["profit_factor_2bp"] == 2.0
    assert done["total_return_5bp"] == 0.4
    assert done["total_return_2bp"] == 0.5
    assert done["max_drawdown_5bp"] == 0.15
    assert done["max_drawdown_2bp"] == 0.1
    assert done["random_control_percentile_2bp"] == 0.9
    assert rows["bbbbbbbbbbbbbbbb"]["run_status"] == "no_signal"
    assert rows["bbbbbbbbbbbbbbbb"]["profit_factor_5bp"] is None
    assert rows["cccccccccccccccc"]["run_status"] == "blocked"
    assert rows["cccccccccccccccc"]["cluster_id"] is None
    assert pq.ParquetFile(out).metadata.row_group(0).column(0).compression == "ZSTD"
