"""Offline tests for blog-to-video matching and link-aware cluster merge."""

from __future__ import annotations

import json
from pathlib import Path

from claims.cluster import build_clusters, run_cluster, similarity_reason
from claims.matching import (
    _preference,
    match_posts_to_videos,
    run_matching,
    rule_completeness,
    score_pair,
)

POST_TEXT = (
    "On the daily chart, buy BTC when price breaks above the 20 day high and the trend filter is "
    "positive. Exit after five trading days when price closes below the ten day moving average. "
    "Use a stop below the 20 day low and size the position at 1% risk per trade."
)


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def _make_data(tmp_path: Path) -> Path:
    data = tmp_path / "data"
    blog_dir = data / "blog" / "test-channel"
    blog_dir.mkdir(parents=True)
    (blog_dir / "post1.json").write_text(
        json.dumps(
            {
                "item_id": "post1",
                "channel_id": "UC1",
                "channel_name": "Test Channel",
                "channel_slug": "test-channel",
                "title": "Bitcoin Weekly Breakout Setup | Test Channel",
                "published_at": "2026-12-27T09:30:00Z",
                "url": "https://example.com/post1",
                "source_type": "rss",
                "char_count": len(POST_TEXT),
                "text": POST_TEXT,
            }
        ),
        encoding="utf-8",
    )
    other_dir = data / "blog" / "other-channel"
    other_dir.mkdir(parents=True)
    (other_dir / "post2.json").write_text(
        json.dumps(
            {
                "item_id": "post2",
                "channel_id": "UC2",
                "channel_name": "Other Channel",
                "channel_slug": "other-channel",
                "title": "Tesla Earnings Recap | Other Channel",
                "published_at": "2026-12-20T09:00:00Z",
                "url": "https://example.com/post2",
                "source_type": "rss",
                "char_count": 60,
                "text": "This note only lists upcoming webinars and discount codes for the course.",
            }
        ),
        encoding="utf-8",
    )
    short_post_dir = data / "blog" / "short-channel"
    short_post_dir.mkdir(parents=True)
    (short_post_dir / "post3.json").write_text(
        json.dumps(
            {
                "item_id": "post3",
                "channel_id": "UC3",
                "channel_name": "Short Channel",
                "channel_slug": "short-channel",
                "title": "Bitcoin Weekly Breakout Setup | Short Channel",
                "published_at": "2026-12-27T09:30:00Z",
                "url": "https://example.com/post3",
                "source_type": "rss",
                "char_count": 50,
                "text": "Discount codes for the annual webinar series are posted in the description below and members get extra lessons.",
            }
        ),
        encoding="utf-8",
    )
    video_text = POST_TEXT.replace(" Use a stop below the 20 day low and size the position at 1% risk per trade.", "")
    _write_jsonl(
        data / "youtube" / "catalog.jsonl",
        [
            {
                "video_id": "vid1",
                "channel_id": "UC1",
                "channel_name": "Test Channel",
                "title": "Bitcoin Weekly Breakout Setup - December 27, 2026",
                "published_at": "2026-12-27T09:15:00Z",
                "url": "https://www.youtube.com/watch?v=vid1",
            },
            {
                "video_id": "vid2",
                "channel_id": "UC1",
                "channel_name": "Test Channel",
                "title": "Gold Bears Control the Sideways Market - December 20, 2026",
                "published_at": "2026-12-20T09:15:00Z",
                "url": "https://www.youtube.com/watch?v=vid2",
            },
            {
                "video_id": "vid3",
                "channel_id": "UC2",
                "channel_name": "Other Channel",
                "title": "Bitcoin Weekly Breakout Setup - December 27, 2026",
                "published_at": "2026-12-27T09:15:00Z",
                "url": "https://www.youtube.com/watch?v=vid3",
            },
            {
                "video_id": "vid4",
                "channel_id": "UC3",
                "channel_name": "Short Channel",
                "title": "Bitcoin Weekly Breakout Setup - December 27, 2026",
                "published_at": "2026-12-27T09:15:00Z",
                "url": "https://www.youtube.com/watch?v=vid4",
            },
            {
                "video_id": "vid5",
                "channel_id": "UC2",
                "channel_name": "Other Channel",
                "title": "Tesla Earnings Recap - December 20, 2026",
                "published_at": "2026-12-20T09:15:00Z",
                "url": "https://www.youtube.com/watch?v=vid5",
            },
        ],
    )
    _write_jsonl(
        data / "youtube" / "transcripts" / "UC1" / "2026-12.jsonl",
        [
            {"video_id": "vid1", "channel_id": "UC1", "channel_name": "Test Channel",
             "title": "Bitcoin Weekly Breakout Setup - December 27, 2026", "text": video_text, "partial": False},
            {"video_id": "vid2", "channel_id": "UC1", "channel_name": "Test Channel",
             "title": "Gold Bears Control the Sideways Market - December 20, 2026",
             "text": "Gold traded in a sideways range all day and sellers controlled the market at the highs.", "partial": False},
        ],
    )
    _write_jsonl(
        data / "youtube" / "transcripts" / "UC2" / "2026-12.jsonl",
        [
            {"video_id": "vid3", "channel_id": "UC2", "channel_name": "Other Channel",
             "title": "Bitcoin Weekly Breakout Setup - December 27, 2026", "text": POST_TEXT, "partial": False},
            {"video_id": "vid5", "channel_id": "UC2", "channel_name": "Other Channel",
             "title": "Tesla Earnings Recap - December 20, 2026",
             "text": "Tesla reported quarterly delivery numbers and revenue figures, while analysts discussed margins.", "partial": False},
        ],
    )
    _write_jsonl(
        data / "youtube" / "transcripts" / "UC3" / "2026-12.jsonl",
        [{"video_id": "vid4", "channel_id": "UC3", "channel_name": "Short Channel",
          "title": "Bitcoin Weekly Breakout Setup - December 27, 2026", "text": POST_TEXT, "partial": False}],
    )
    return data


def test_matches_same_creator_and_ignores_other_channels(tmp_path: Path):
    data = _make_data(tmp_path)
    doc = run_matching(data, now="2026-12-29T00:00:00+00:00")
    assert doc["counts"]["posts_checked"] == 3
    assert doc["counts"]["pairs_matched"] == 1
    match = doc["matches"][0]
    assert match["post_id"] == "post1"
    assert match["video_id"] == "vid1"
    assert match["evidence"]["same_channel_id"] is True
    assert match["evidence"]["title_similarity"] == 1.0
    assert match["evidence"]["shared_assets"] == ["BTC"]
    assert match["evidence"]["date_gap_days"] == 0
    assert match["score"] >= 0.45
    # The same title/text in another channel is not linked.
    assert all(m["video_id"] != "vid3" for m in doc["matches"])
    # A title-only match with unrelated text is below the rule.
    match_ids = {(m["post_id"], m["video_id"]) for m in doc["matches"]}
    assert ("post2", "vid5") not in match_ids
    assert ("post3", "vid4") not in match_ids
    # Output files exist and stored inputs are unchanged.
    assert (data / "claims" / "blog_video_matches.json").is_file()
    md = (data / "claims" / "blog_video_matches.md").read_text(encoding="utf-8")
    assert "Bitcoin Weekly Breakout Setup" in md or "post1" in md
    assert json.loads((data / "blog" / "test-channel" / "post1.json").read_text())["text"] == POST_TEXT


def test_one_video_per_post_and_confidence_rule_fields():
    post = {
        "post_id": "p1", "channel_id": "UC1", "channel_name": "Chan", "channel_slug": "chan",
        "title": "Bitcoin Weekly Breakout Setup | Chan", "published_at": "2026-12-27T09:30:00Z",
        "url": "https://example.com/p1", "text": POST_TEXT,
    }
    videos = {
        "UC1": [
            {"video_id": "v1", "channel_id": "UC1", "channel_name": "Chan",
             "title": "Bitcoin Weekly Breakout Setup - December 27, 2026",
             "published_at": "2026-12-27T09:15:00Z", "url": "https://youtu.be/v1", "text": POST_TEXT},
            {"video_id": "v2", "channel_id": "UC1", "channel_name": "Chan",
             "title": "Bitcoin Weekly Breakout Setup - December 28, 2026",
             "published_at": "2026-12-28T09:15:00Z", "url": "https://youtu.be/v2", "text": POST_TEXT},
        ]
    }
    matches = match_posts_to_videos([post, dict(post, post_id="p2")], videos)
    assert len(matches) == 2
    # One video is used once: the two matched posts take different videos.
    assert len({m["video_id"] for m in matches}) == 2
    pair = score_pair(post, videos["UC1"][0])
    assert set(pair["evidence"]) >= {
        "same_channel_id", "same_channel_name", "title_similarity", "text_similarity",
        "shingle_containment", "token_coverage", "shared_assets", "asset_similarity",
        "date_gap_days", "date_similarity",
    }


def test_preferred_source_from_length_and_rule_completeness():
    fuller = POST_TEXT
    shorter = "Buy BTC on the daily chart when price breaks the 20 day high."
    assert rule_completeness(fuller)["count"] > rule_completeness(shorter)["count"]
    post_comp, short_comp = rule_completeness(fuller), rule_completeness(shorter)
    preferred, reason = _preference(len(fuller), len(shorter), post_comp, short_comp, False)
    assert preferred == "post"
    assert "chars" in reason and "rule parts" in reason
    preferred, _ = _preference(len(shorter), len(fuller), short_comp, post_comp, False)
    assert preferred == "video"
    preferred, _ = _preference(100, 100, post_comp, post_comp, False)
    assert preferred == "equal"


# ---------------------------------------------------------------------------
# Link-aware dedup merge in cluster.py
# ---------------------------------------------------------------------------

def _claim(
    cid: str,
    *,
    source_type: str,
    source_id: str,
    source_url: str,
    published_at: str,
    entry_block: dict,
    extra_complete: bool = False,
) -> dict:
    return {
        "claim_id": cid,
        "channel": "Test Channel",
        "channel_id": "UC1",
        "channel_slug": "test-channel",
        "source_type": source_type,
        "source_id": source_id,
        "source_url": source_url,
        "published_at": published_at,
        "title": "fixture",
        "testability": "testable",
        "quoted_text": ("quote " + cid) * (20 if extra_complete else 1),
        "rules_normalised": {
            "asset": "SPY",
            "timeframe": "daily",
            "direction": "long",
            "entry_blocks": [entry_block],
            "stop_rule": {"block": "price_level", "indicator": "low", "operator": "below", "text": "stop below the 20 day low"},
            "target_rule": {"block": "time_exit", "value": 5, "unit": "days", "text": "exit after five trading days"},
        },
    }


def _pair_claims(*, video_date: str = "2026-12-04T10:00:00Z") -> tuple[dict, dict]:
    shared = (
        "buy SPY on the daily chart when the 20 day high is broken and the trend filter is positive "
        "and the relative strength line is near its high"
    )
    post_entry = {
        "block": "breakout", "indicator": "price", "operator": "breaks_above", "period": 20,
        "text": shared + " while volume is rising",
    }
    video_entry = {
        "block": "crossover", "indicator": "MA", "operator": "crosses_above", "period": 50, "value": 200,
        "text": shared + " while momentum is strong",
    }
    post = _claim(
        "a1a1a1a1a1a1a1a1", source_type="blog", source_id="post1",
        source_url="https://example.com/post1", published_at="2026-12-01T10:00:00Z",
        entry_block=post_entry, extra_complete=False,
    )
    post["rules_normalised"]["stop_rule"] = {
        "block": "price_level", "indicator": "low", "operator": "below", "text": "stop below the 20 day low",
    }
    post["rules_normalised"]["target_rule"] = {
        "block": "time_exit", "value": 5, "unit": "days",
        "text": "exit after five trading days when price closes below the ten day moving average",
    }
    video = _claim(
        "b2b2b2b2b2b2b2b2", source_type="video", source_id="vid1",
        source_url="https://www.youtube.com/watch?v=vid1", published_at=video_date,
        entry_block=video_entry, extra_complete=True,
    )
    video["rules_normalised"]["stop_rule"] = {
        "block": "percent", "value": 2, "unit": "pct", "text": "stop two percent below entry",
    }
    video["rules_normalised"]["target_rule"] = {
        "block": "time_exit", "value": 5, "unit": "days",
        "text": "exit after ten trading days when the close falls below the 10 day low",
    }
    return post, video


def test_matched_post_and_video_claims_collapse_into_one_cluster():
    post, video = _pair_claims()
    # The two rule texts are the same idea but below the default threshold.
    assert similarity_reason(post, video) is None
    assert similarity_reason(post, video, jaccard_threshold=0.35) is not None

    without_links = build_clusters([post, video])
    assert len(without_links) == 2

    link = {
        "post_id": "post1",
        "post_url": "https://example.com/post1",
        "video_id": "vid1",
        "video_url": "https://www.youtube.com/watch?v=vid1",
        "preferred_source": "post",
        "preferred_reason": "post 900 chars vs video 500 chars; rule parts post 7/7 vs video 6/7",
        "score": 0.8,
    }
    clusters = build_clusters([post, video], match_links=[link])
    assert len(clusters) == 1
    cluster = clusters[0]
    assert cluster["repeat_count"] == 2
    assert cluster["source_video_count"] == 2
    assert cluster["latest_date"] == "2026-12-04"
    assert cluster["preferred_source"] == "post"
    assert cluster["cross_source_links"][0]["post_id"] == "post1"
    assert cluster["cross_source_links"][0]["video_id"] == "vid1"
    # The preferred (post) side leads even though the video claim is more complete.
    assert cluster["representative_claim_id"] == post["claim_id"]
    assert cluster["source_types"] == ["blog", "video"]

    video_first = dict(link, preferred_source="video")
    clusters_v = build_clusters([post, video], match_links=[video_first])
    assert clusters_v[0]["representative_claim_id"] == video["claim_id"]
    assert clusters_v[0]["preferred_source"] == "video"


def test_matched_pair_outside_14_day_window_does_not_collapse():
    post, video = _pair_claims(video_date="2026-12-31T10:00:00Z")
    link = {
        "post_id": "post1", "post_url": "https://example.com/post1",
        "video_id": "vid1", "video_url": "https://www.youtube.com/watch?v=vid1",
        "preferred_source": "post", "preferred_reason": "fixture", "score": 0.8,
    }
    clusters = build_clusters([post, video], match_links=[link])
    assert len(clusters) == 2
    assert all(not c.get("cross_source_links") for c in clusters)


def test_unlinked_sources_still_need_the_default_threshold():
    post, video = _pair_claims()
    unrelated_link = {
        "post_id": "other-post", "video_id": "other-video",
        "preferred_source": "post", "preferred_reason": "fixture", "score": 0.8,
    }
    clusters = build_clusters([post, video], match_links=[unrelated_link])
    assert len(clusters) == 2


def test_run_cluster_reads_match_links_and_reports_collapsed(tmp_path: Path):
    data = _make_data(tmp_path)
    post, video = _pair_claims()
    claims_dir = data / "claims"
    (claims_dir / "test-channel").mkdir(parents=True)
    for claim in (post, video):
        (claims_dir / "test-channel" / f"{claim['claim_id']}.json").write_text(
            json.dumps(claim, ensure_ascii=False), encoding="utf-8"
        )
    _write_jsonl(
        claims_dir / "index.jsonl",
        [dict(c, channel_slug="test-channel") for c in (post, video)],
    )
    doc = run_matching(data, now="2026-12-29T00:00:00+00:00")
    # Point the matched video id at the claim fixture video id.
    matches_doc = json.loads((claims_dir / "blog_video_matches.json").read_text(encoding="utf-8"))
    matches_doc["matches"].append(
        {
            "post_id": "post1", "post_url": "https://example.com/post1",
            "video_id": "vid1", "video_url": "",
            "preferred_source": "post", "preferred_reason": "fixture reason", "score": 0.8,
        }
    )
    (claims_dir / "blog_video_matches.json").write_text(json.dumps(matches_doc), encoding="utf-8")

    result = run_cluster(data, now="2026-12-29T00:00:00+00:00")
    assert result["testable_claims"] == 2  # the post claim and the video claim
    cluster = result["clusters"][0]
    assert cluster["repeat_count"] == 2
    assert cluster["preferred_source"] == "post"
    assert result["blog_video_matches"]["matches_loaded"] >= 2
    assert result["blog_video_matches"]["collapsed_clusters"] == 1
    assert result["blog_video_matches"]["by_channel"]["test-channel"] == 1
    assert result["by_channel"]["test-channel"]["cross_source_clusters"] == 1
    assert doc["counts"]["pairs_matched"] == 1
