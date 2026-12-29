"""Tests for claim clustering, top-cluster selection, and automatic specs."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from claims.cluster import (
    build_clusters,
    render_clusters_markdown,
    select_top_clusters,
    similarity_reason,
)

ROOT = Path(__file__).resolve().parents[2]


def _load_make_specs():
    path = ROOT / "scripts" / "backtest" / "make_specs.py"
    spec = importlib.util.spec_from_file_location("make_specs", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


make_specs = _load_make_specs()


def _claim(
    cid: str,
    *,
    channel_slug: str = "chan-a",
    asset: str | None = "BTC",
    timeframe: str | None = "1h",
    direction: str | None = "long",
    entry_blocks: list[dict] | None = None,
    stop_rule: dict | None = None,
    target_rule: dict | None = None,
    quoted_text: str = "quote",
) -> dict:
    return {
        "claim_id": cid,
        "channel": "Test Channel",
        "channel_id": "UCtest",
        "channel_slug": channel_slug,
        "title": "test",
        "source_url": "https://example.com/v",
        "testability": "testable",
        "quoted_text": quoted_text,
        "rules_normalised": {
            "asset": asset,
            "timeframe": timeframe,
            "direction": direction,
            "entry_blocks": entry_blocks,
            "stop_rule": stop_rule,
            "target_rule": target_rule,
        },
    }


def _entry_adx(**overrides) -> dict:
    block = {
        "block": "indicator_condition",
        "indicator": "ADX",
        "operator": "above",
        "period": 14,
        "value": 25,
        "text": "ADX above 25",
    }
    block.update(overrides)
    return block


def _stop_low(**overrides) -> dict:
    block = {
        "block": "price_level",
        "indicator": "low",
        "operator": "below",
        "text": "stop below signal low",
    }
    block.update(overrides)
    return block


def _target_2r(**overrides) -> dict:
    block = {
        "block": "r_multiple",
        "value": 2.0,
        "unit": "r",
        "fraction": 1.0,
        "text": "take profit at 2R",
    }
    block.update(overrides)
    return block


def _cluster(rep: dict, *, repeat: int = 1, slug: str = "chan-a") -> dict:
    return {
        "cluster_id": "cl_" + rep["claim_id"][:10],
        "channel": rep.get("channel", "Test Channel"),
        "channel_slug": slug,
        "channel_id": "UCtest",
        "representative_claim_id": rep["claim_id"],
        "repeat_count": repeat,
        "asset": rep["rules_normalised"]["asset"],
        "timeframe": rep["rules_normalised"]["timeframe"],
        "direction": rep["rules_normalised"]["direction"],
        "completeness": 10,
        "quote_length": len(rep.get("quoted_text", "")),
        "representative": rep,
    }


def test_similarity_requires_same_context_and_rule_overlap():
    a = _claim("aaaaaaaaaaaaaaaa", entry_blocks=[_entry_adx()], stop_rule=_stop_low(), target_rule=_target_2r())
    b = _claim("bbbbbbbbbbbbbbbb", entry_blocks=[_entry_adx()], stop_rule=_stop_low(), target_rule=_target_2r(), quoted_text="other")
    c = _claim("cccccccccccccccc", asset="QQQ", entry_blocks=[_entry_adx()], stop_rule=_stop_low(), target_rule=_target_2r())
    assert similarity_reason(a, b) == "fields"
    clusters = build_clusters([a, b, c])
    assert len(clusters) == 2
    sizes = sorted(c["repeat_count"] for c in clusters)
    assert sizes == [1, 2]


def test_cluster_representative_prefers_completeness_then_or_quote_length():
    short = _claim(
        "aaaaaaaaaaaaaaaa",
        entry_blocks=[_entry_adx()],
        stop_rule=_stop_low(),
        target_rule=_target_2r(),
        quoted_text="short quote",
    )
    long = _claim(
        "bbbbbbbbbbbbbbbb",
        entry_blocks=[_entry_adx()]
        + [{"block": "indicator_condition", "indicator": "ADX", "operator": "above", "period": 14, "value": 25, "text": "ADX above 25"}],
        stop_rule=_stop_low(),
        target_rule=_target_2r(),
        quoted_text="a much longer quoted passage",
    )
    clusters = build_clusters([short, long])
    assert len(clusters) == 1
    cluster = clusters[0]
    assert cluster["repeat_count"] == 2
    assert cluster["representative_claim_id"] == long["claim_id"]
    md = render_clusters_markdown(
        {"generated_at": "2026-12-29T00:00:00+00:00", "testable_claims": 2, "cluster_count": 1, "clusters": clusters, "by_channel": {}}
    )
    assert "## Test Channel (chan-a) - 1 clusters" in md
    assert cluster["cluster_id"] in md


def test_select_top_clusters_caps_and_skips_null_rules():
    clusters = []
    for i in range(12):
        rep = _claim(
            f"{i:016x}",
            channel_slug="chan-a",
            entry_blocks=[_entry_adx(value=20 + i)],
            stop_rule=_stop_low(),
            target_rule=_target_2r(),
        )
        clusters.append(_cluster(rep, repeat=12 - i, slug="chan-a"))
    for i in range(12, 24):
        rep = _claim(
            f"{i:016x}",
            channel_slug="chan-b",
            entry_blocks=[_entry_adx(value=20 + i)],
            stop_rule=_stop_low(),
            target_rule=_target_2r(),
        )
        clusters.append(_cluster(rep, repeat=50 - i, slug="chan-b"))
    # Incomplete cluster with the highest repeat count must be skipped.
    incomplete = _claim(
        "ffffffffffffffff",
        channel_slug="chan-a",
        entry_blocks=[_entry_adx()],
        stop_rule=None,
        target_rule=_target_2r(),
    )
    clusters.append(_cluster(incomplete, repeat=999, slug="chan-a"))

    selected = select_top_clusters({"clusters": clusters}, per_channel=8, overall=20)
    assert len(selected) == 16  # 8 per channel, only 16 eligible capped slots
    assert sum(1 for c in selected if c["channel_slug"] == "chan-a") == 8
    assert sum(1 for c in selected if c["channel_slug"] == "chan-b") == 8
    assert all(c["repeat_count"] < 999 for c in selected)


def test_generate_ready_spec_from_supported_rule():
    rep = _claim("abababababababab", entry_blocks=[_entry_adx()], stop_rule=_stop_low(), target_rule=_target_2r())
    spec = make_specs.generate_spec(_cluster(rep, repeat=3), root=ROOT)
    assert spec["status"] == "ready"
    assert spec["asset"] == "BTC-USD"
    assert spec["venue"] == "binance_btc"
    assert spec["entry"][0]["block"] == "adx"
    assert spec["entry"][0]["value"] == 25
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert spec["target"]["block"] == "r_ladder"
    assert spec["target"]["legs"] == [{"r_multiple": 2.0, "fraction": 1.0}]


def test_full_spec_from_written_source_keeps_post_provenance():
    rep = _claim(
        "abababababababab",
        asset="MSFT",
        timeframe="daily",
        entry_blocks=[_entry_adx()],
        stop_rule=_stop_low(),
        target_rule=_target_2r(),
    )
    rep.update(
        {
            "channel": "Quantified Strategies",
            "channel_id": "web-quantifiedstrategies",
            "source_type": "blog",
            "source_url": "https://quantifiedstrategies.substack.com/p/pullback-rule",
            "published_at": "2026-12-22T10:21:05Z",
        }
    )
    cluster = _cluster(rep, repeat=1, slug="quantified-strategies")
    cluster["channel"] = "Quantified Strategies"
    cluster["channel_id"] = "web-quantifiedstrategies"
    spec = make_specs.generate_spec(cluster, root=ROOT)
    assert spec["status"] == "ready"
    assert spec["channel"] == "Quantified Strategies"
    assert spec["asset"] == "MSFT"
    assert spec["venue"] == "yahoo"
    assert spec["timeframe"] == "1d"
    assert spec["entry"][0]["block"] == "adx"
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert spec["target"]["block"] == "r_ladder"
    assert spec["source_type"] == "blog"
    assert spec["source_url"] == "https://quantifiedstrategies.substack.com/p/pullback-rule"
    assert spec["published_at"] == "2026-12-22T10:21:05Z"


def test_make_specs_channel_filter_selects_only_requested_slug(tmp_path: Path):
    rep_a = _claim("abababababababab", channel_slug="quantified-strategies", asset="SPY", timeframe="daily", entry_blocks=[_entry_adx()], stop_rule=_stop_low(), target_rule=_target_2r())
    rep_b = _claim("cdcdcdcdcdcdcdcd", channel_slug="speculation-lab", asset="BTC", timeframe="1h", entry_blocks=[_entry_adx()], stop_rule=_stop_low(), target_rule=_target_2r())
    doc = {
        "clusters": [
            _cluster(rep_a, slug="quantified-strategies"),
            _cluster(rep_b, slug="speculation-lab"),
        ]
    }
    clusters_path = tmp_path / "clusters.json"
    clusters_path.write_text(json.dumps(doc), encoding="utf-8")
    summary = make_specs.make_specs(
        root=tmp_path,
        clusters_path=clusters_path,
        specs_dir=tmp_path / "specs",
        channel_filter="quantified-strategies",
    )
    assert summary["selected"] == 1
    assert summary["created"] == 1
    assert summary["specs"][0]["claim_id"] == "abababababababab"
    assert not (tmp_path / "specs" / "cdcdcdcdcdcdcdcd.yaml").exists()


def test_missing_thresholds_and_partial_targets_are_blocked_not_guessed():
    rep = _claim(
        "cdcdcdcdcdcdcdcd",
        entry_blocks=[_entry_adx(value=None)],
        stop_rule=_stop_low(),
        target_rule=_target_2r(),
    )
    spec = make_specs.generate_spec(_cluster(rep), root=ROOT)
    assert spec["status"] == "blocked"
    assert spec["blocker"] == "rule"
    assert "threshold" in spec["blocked_reason"]

    rep2 = _claim(
        "efefefefefefefef",
        entry_blocks=[_entry_adx()],
        stop_rule=_stop_low(),
        target_rule=_target_2r(fraction=0.5),
    )
    spec2 = make_specs.generate_spec(_cluster(rep2), root=ROOT)
    assert spec2["status"] == "blocked"
    assert spec2["blocker"] == "rule"
    assert "Partial R target" in spec2["blocked_reason"]


def test_unsupported_indicator_is_blocked_with_indicator_name():
    rep = _claim(
        "1111111111111111",
        entry_blocks=[
            {"block": "indicator_condition", "indicator": "VWAP", "operator": "above", "value": None, "text": "price holds VWAP"}
        ],
        stop_rule=_stop_low(),
        target_rule=_target_2r(),
    )
    spec = make_specs.generate_spec(_cluster(rep), root=ROOT)
    assert spec["status"] == "blocked"
    assert spec["blocker"] == "indicator"
    assert spec["indicator"] == "VWAP"
    assert "VWAP" in spec["blocked_reason"]


def test_direction_inferred_and_vague_fields_use_documented_plain_defaults():
    rep = _claim(
        "3333333333333333",
        direction=None,
        entry_blocks=[
            {
                "block": "breakout",
                "indicator": "price",
                "operator": "breaks_below",
                "period": None,
                "value": None,
                "text": "跌破前低支撑做空",
            }
        ],
        stop_rule={"block": "price_level", "indicator": "high", "operator": "above", "value": None, "text": "止损放在前高上方"},
        target_rule={"block": "price_level", "indicator": "low", "operator": "below", "value": None, "text": "目标前低"},
    )
    spec = make_specs.generate_spec(_cluster(rep), root=ROOT)
    assert spec["status"] == "ready"
    assert spec["side"] == "short"
    assert spec["direction_source"] == "inferred"
    assert spec["rule_source"] == "mixed"
    assert spec["entry"][0]["block"] == "breakout"
    assert spec["entry"][0]["level"] == "low"
    assert spec["entry"][0]["lookback"] == 20
    assert "Plain default" in spec["entry"][0]["basis"]
    assert spec["stop"]["block"] == "signal_bar_extreme"
    assert "Plain default" in spec["stop"]["basis"]
    assert spec["target"]["block"] == "r_ladder"
    assert spec["target"]["legs"] == [{"r_multiple": 2.0, "fraction": 1.0}]
    assert "Plain default" in spec["target"]["basis"]


def test_uninferable_direction_stays_blocked():
    rep = _claim(
        "4444444444444444",
        direction=None,
        entry_blocks=[
            {"block": "price_action", "indicator": "level", "operator": "above", "text": "价格突破区间"},
            {"block": "price_action", "indicator": "level", "operator": "below", "text": "价格跌破区间"},
        ],
        stop_rule=_stop_low(),
        target_rule=_target_2r(),
    )
    spec = make_specs.generate_spec(_cluster(rep), root=ROOT)
    assert spec["status"] == "blocked"
    assert spec["blocker"] == "rule"
    assert "Direction" in spec["blocked_reason"]


def test_missing_market_data_is_blocked_as_data():
    rep = _claim(
        "2222222222222222",
        asset="ZZZZ",
        timeframe="daily",
        entry_blocks=[_entry_adx()],
        stop_rule=_stop_low(),
        target_rule=_target_2r(),
    )
    spec = make_specs.generate_spec(_cluster(rep), root=ROOT)
    assert spec["status"] == "blocked"
    assert spec["blocker"] == "data"
    assert spec["needed_data"]


def test_make_specs_writes_files_and_skips_existing(tmp_path: Path):
    rep = _claim("abababababababab", entry_blocks=[_entry_adx()], stop_rule=_stop_low(), target_rule=_target_2r())
    doc = {"clusters": [_cluster(rep, repeat=5)]}
    clusters_path = tmp_path / "clusters.json"
    clusters_path.write_text(json.dumps(doc), encoding="utf-8")
    data_file = tmp_path / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet"
    data_file.parent.mkdir(parents=True)
    data_file.write_bytes(b"placeholder")
    specs_dir = tmp_path / "specs"
    specs_dir.mkdir()
    existing = specs_dir / "abababababababab.yaml"
    existing.write_text("# keep me\nclaim_id: abababababababab\n", encoding="utf-8")

    first = make_specs.make_specs(root=tmp_path, clusters_path=clusters_path, specs_dir=specs_dir)
    assert first["selected"] == 1
    assert first["created"] == 0
    assert first["existing_claim_ids"] == ["abababababababab"]
    assert existing.read_text(encoding="utf-8") == "# keep me\nclaim_id: abababababababab\n"

    existing.unlink()
    second = make_specs.make_specs(root=tmp_path, clusters_path=clusters_path, specs_dir=specs_dir)
    assert second["created"] == 1
    assert second["ready"] == 1
    text = (specs_dir / "abababababababab.yaml").read_text(encoding="utf-8")
    assert "status: ready" in text
    assert "block: adx" in text


# ---------------------------------------------------------------------------
# Cross-video idea dedup (rolling window)
# ---------------------------------------------------------------------------

def _dated_claim(
    cid: str,
    *,
    published_at: str,
    source_id: str,
    source_url: str,
    stop_value: float = 2.0,
    asset: str = "BTC",
    direction: str = "long",
    channel_slug: str = "chan-a",
) -> dict:
    claim = _claim(
        cid,
        channel_slug=channel_slug,
        asset=asset,
        timeframe="1h",
        direction=direction,
        entry_blocks=[_entry_adx()],
        stop_rule=_stop_low(),
        target_rule=_target_2r(value=stop_value),
        quoted_text="same idea quote " + cid,
    )
    claim["published_at"] = published_at
    claim["source_id"] = source_id
    claim["source_url"] = source_url
    return claim


def test_same_idea_in_two_videos_3_days_apart_collapses_to_one_cluster():
    a = _dated_claim(
        "a1a1a1a1a1a1a1a1",
        published_at="2026-12-01T10:00:00Z",
        source_id="vid-a",
        source_url="https://www.youtube.com/watch?v=vid-a",
    )
    b = _dated_claim(
        "b2b2b2b2b2b2b2b2",
        published_at="2026-12-04T10:00:00Z",
        source_id="vid-b",
        source_url="https://www.youtube.com/watch?v=vid-b",
    )
    clusters = build_clusters([a, b])
    assert len(clusters) == 1
    cluster = clusters[0]
    assert cluster["repeat_count"] == 2
    assert cluster["source_video_count"] == 2
    assert len(cluster["source_videos"]) == 2
    # Newest claim date is kept.
    assert cluster["latest_date"] == "2026-12-04"
    assert cluster["date"] == "2026-12-04"


def test_same_idea_30_days_later_is_a_new_cluster():
    a = _dated_claim(
        "a1a1a1a1a1a1a1a1",
        published_at="2026-12-01T10:00:00Z",
        source_id="vid-a",
        source_url="https://www.youtube.com/watch?v=vid-a",
    )
    later = _dated_claim(
        "c3c3c3c3c3c3c3c3",
        published_at="2026-12-31T10:00:00Z",
        source_id="vid-c",
        source_url="https://www.youtube.com/watch?v=vid-c",
    )
    clusters = build_clusters([a, later])
    assert len(clusters) == 2
    assert sorted(c["repeat_count"] for c in clusters) == [1, 1]
    assert sorted(c["latest_date"] for c in clusters) == ["2026-12-01", "2026-12-31"]


def test_different_stop_value_across_videos_does_not_collapse():
    a = _dated_claim(
        "a1a1a1a1a1a1a1a1",
        published_at="2026-12-01T10:00:00Z",
        source_id="vid-a",
        source_url="https://www.youtube.com/watch?v=vid-a",
        stop_value=2.0,
    )
    b = _dated_claim(
        "b2b2b2b2b2b2b2b2",
        published_at="2026-12-02T10:00:00Z",
        source_id="vid-b",
        source_url="https://www.youtube.com/watch?v=vid-b",
        stop_value=3.0,
    )
    clusters = build_clusters([a, b])
    assert len(clusters) == 2
