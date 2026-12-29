"""Match stored blog posts to the YouTube video on the same topic (offline).

The matcher links every stored blog/Telegram post in ``data/blog/`` to at most
one YouTube video in ``data/youtube/`` (catalog + stored transcripts) of the
same channel or the same creator. It uses only rule text, extracted tickers,
titles and dates: no LLM, no API key, no network.

A pair is kept only when all of these hold (the stated confidence rule):

1. same creator (same channel id, or the same normalised channel name);
2. ``score >= 0.45`` where
   ``score = 0.35 * text_sim + 0.40 * title_sim + 0.15 * asset_sim + 0.10 * date_sim``;
3. ``title_sim >= 0.50`` (token Jaccard of normalised titles);
4. ``text_sim >= 0.15`` (rule text overlap: 3-token shingle containment of
   the shorter text, or 0.6 x content-token coverage of the shorter text).

Links are one-to-one: the best pair is assigned first, so a post and a video
are used at most once. Each pair records the evidence that matched and which
side is the fuller version (``preferred_source`` = ``post``, ``video`` or
``equal`` with a reason from length and rule completeness). Neither stored
text is changed.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from youtube.util import atomic_write_json, atomic_write_text, read_jsonl

from .extractor import (
    PROSE_ENTRY_RE,
    PROSE_EXIT_RE,
    STOP_RE,
    TARGET_RE,
    detect_assets,
    detect_direction,
    detect_timeframe,
)

DEFAULT_SCORE_THRESHOLD = 0.45
DEFAULT_TITLE_MIN = 0.50
DEFAULT_TEXT_MIN = 0.15
DEFAULT_DATE_WINDOW_DAYS = 14
SHINGLE_SIZE = 3
# A post is "fuller" when it is at least this much longer, or when it states
# strictly more rule parts and is not much shorter.
LENGTH_RATIO = 1.10
SHORT_SLACK = 0.90

WEIGHTS = {"text": 0.35, "title": 0.40, "assets": 0.15, "date": 0.10}

CONFIDENCE_RULE = (
    "same creator (channel id or normalised channel name) AND score >= 0.45 "
    "(0.35*text_sim + 0.40*title_sim + 0.15*asset_sim + 0.10*date_sim), "
    "with title_sim >= 0.50 and text_sim >= 0.15"
)

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "by",
    "from", "at", "as", "is", "are", "was", "were", "be", "been", "being",
    "this", "that", "these", "those", "it", "its", "you", "your", "we", "our",
    "they", "their", "he", "she", "his", "her", "not", "no", "but", "if", "then",
    "than", "so", "about", "into", "over", "after", "before", "between", "under",
    "more", "most", "other", "some", "any", "can", "could", "will", "would",
    "should", "may", "might", "do", "does", "did", "have", "has", "had", "just",
    "like", "get", "got", "also", "very", "much", "many", "out", "up", "down",
    "one", "two", "three", "new", "using", "use", "used", "how", "what", "when",
    "where", "which", "who", "why", "all", "each", "per", "via", "vs",
}

_MONTHS = (
    "january|february|march|april|may|june|july|august|september|october|"
    "november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
)
_DATE_IN_TITLE_RE = re.compile(r"-\s*(?:" + _MONTHS + r")\s+\d{1,2},?\s+\d{4}", re.I)
_NUMERIC_DATE_RE = re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")
_HASHTAG_RE = re.compile(r"#\S+")


def _norm(value: Any) -> str:
    return unicodedata.normalize("NFKC", str(value or "")).lower()


def _norm_channel_name(value: Any) -> str:
    name = _norm(value)
    name = re.sub(r"\([^)]*\)", " ", name)
    return " ".join(name.split())


def _norm_title(value: Any, channel_names: tuple[str, ...] = ()) -> str:
    """Drop channel suffixes, dates and hashtags so titles compare by content."""
    title = _norm(value)
    title = _DATE_IN_TITLE_RE.sub(" ", title)
    title = _NUMERIC_DATE_RE.sub(" ", title)
    title = _HASHTAG_RE.sub(" ", title)
    title = re.split(r"\s[|｜]\s", title)[0]
    for name in channel_names:
        clean = _norm_channel_name(name)
        if clean:
            title = title.replace(clean, " ")
    title = re.sub(r"\s+-\s+$", " ", title)
    return title


def content_tokens(text: Any) -> list[str]:
    """English words (no stopwords, no bare numbers) plus CJK bigrams."""
    value = _norm(text)
    out = [
        word
        for word in re.findall(r"[a-z][a-z0-9]+", value)
        if word not in STOPWORDS
    ]
    for run in re.findall(r"[\u4e00-\u9fff]+", value):
        if len(run) == 1:
            out.append(run)
        else:
            out.extend(run[i:i + 2] for i in range(len(run) - 1))
    return out


def shingles(text: Any, k: int = SHINGLE_SIZE) -> set[tuple[str, ...]]:
    toks = content_tokens(text)
    if len(toks) < k:
        return {(t,) for t in toks}
    return {tuple(toks[i:i + k]) for i in range(len(toks) - k + 1)}


def jaccard(a: set[Any], b: set[Any]) -> float:
    if not a or not b:
        return 0.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def containment(a: set[Any], b: set[Any]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def parse_datetime(value: Any) -> datetime | None:
    if value is None or value == "":
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def rule_completeness(text: str) -> dict[str, Any]:
    """Cheap rule completeness score from the existing extractor vocabulary."""
    assets, _ = detect_assets(text or "")
    parts = {
        "asset": bool(assets),
        "timeframe": bool(detect_timeframe(text or "")),
        "direction": bool(detect_direction(text or "")),
        "entry": bool(PROSE_ENTRY_RE.search(text or "")),
        "exit": bool(PROSE_EXIT_RE.search(text or "")),
        "stop": bool(STOP_RE.search(text or "")),
        "target": bool(TARGET_RE.search(text or "")),
    }
    return {"parts": parts, "count": sum(1 for v in parts.values() if v), "total": len(parts)}


def _load_videos(data_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Videos with stored transcript text, grouped by channel id."""
    catalog = data_dir / "youtube" / "catalog.jsonl"
    transcripts: dict[str, dict[str, Any]] = {}
    transcripts_dir = data_dir / "youtube" / "transcripts"
    if transcripts_dir.is_dir():
        for path in sorted(transcripts_dir.glob("*/*.jsonl")):
            for row in read_jsonl(path):
                if row.get("text") and row.get("video_id"):
                    transcripts[str(row["video_id"])] = row

    by_channel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen: set[str] = set()
    if catalog.is_file():
        for row in read_jsonl(catalog):
            video_id = str(row.get("video_id") or "")
            if not video_id:
                continue
            seen.add(video_id)
            transcript = transcripts.get(video_id)
            if transcript is None:
                continue
            channel_id = str(row.get("channel_id") or transcript.get("channel_id") or "")
            by_channel[channel_id].append(
                {
                    "video_id": video_id,
                    "channel_id": channel_id,
                    "channel_name": str(row.get("channel_name") or transcript.get("channel_name") or ""),
                    "title": str(row.get("title") or transcript.get("title") or ""),
                    "published_at": row.get("published_at") or transcript.get("published_at"),
                    "url": row.get("url") or transcript.get("url") or "",
                    "text": str(transcript.get("text") or ""),
                    "partial": bool(transcript.get("partial")),
                }
            )
    return by_channel


def _load_posts(data_dir: Path) -> list[dict[str, Any]]:
    """Stored blog/Telegram posts, one record per JSON file under data/blog."""
    blog_dir = data_dir / "blog"
    posts: list[dict[str, Any]] = []
    if not blog_dir.is_dir():
        return posts
    for path in sorted(blog_dir.glob("*/*.json")):
        if path.parent.name in {"parquet", "review"}:
            continue
        try:
            row = read_jsonl_line(path)
        except (OSError, ValueError):
            continue
        if not row or not row.get("item_id"):
            continue
        posts.append(
            {
                "post_id": str(row.get("item_id")),
                "channel_id": str(row.get("channel_id") or ""),
                "channel_name": str(row.get("channel_name") or ""),
                "channel_slug": str(row.get("channel_slug") or path.parent.name),
                "title": str(row.get("title") or ""),
                "published_at": row.get("published_at"),
                "url": str(row.get("url") or ""),
                "text": str(row.get("text") or ""),
                "char_count": int(row.get("char_count") or len(str(row.get("text") or ""))),
                "source_type": str(row.get("source_type") or ""),
            }
        )
    return posts


def read_jsonl_line(path: Path) -> dict[str, Any]:
    import json

    obj = json.loads(path.read_text(encoding="utf-8"))
    return obj if isinstance(obj, dict) else {}


def _preference(
    post_chars: int,
    video_chars: int,
    post_comp: dict[str, Any],
    video_comp: dict[str, Any],
    video_partial: bool,
) -> tuple[str, str]:
    """Pick the fuller side from text length and rule completeness."""
    if post_chars == video_chars and post_comp["count"] == video_comp["count"]:
        preferred = "equal"
    elif post_chars >= video_chars * LENGTH_RATIO or (
        post_comp["count"] > video_comp["count"] and post_chars >= video_chars * SHORT_SLACK
    ):
        preferred = "post"
    elif video_chars >= post_chars * LENGTH_RATIO or (
        video_comp["count"] > post_comp["count"] and video_chars >= post_chars * SHORT_SLACK
    ):
        preferred = "video"
    else:
        preferred = "equal"
    ratio = post_chars / video_chars if video_chars else 0.0
    reason = (
        f"post {post_chars} chars vs video {video_chars} chars (post {ratio:.2f}x); "
        f"rule parts post {post_comp['count']}/{post_comp['total']} vs "
        f"video {video_comp['count']}/{video_comp['total']}; "
        f"video transcript partial={str(video_partial).lower()}"
    )
    return preferred, reason


def _post_features(post: dict[str, Any]) -> dict[str, Any]:
    channel_name = post.get("channel_name") or ""
    names = (channel_name,) if channel_name else ()
    title = str(post.get("title") or "")
    text = str(post.get("text") or "")
    assets, _ = detect_assets(f"{title} {text}")
    return {
        "title_tokens": set(content_tokens(_norm_title(title, names))),
        "shingles": shingles(text + " " + title),
        "tokens": set(content_tokens(text)),
        "assets": set(assets),
        "dt": parse_datetime(post.get("published_at")),
    }


def _video_features(video: dict[str, Any]) -> dict[str, Any]:
    channel_name = video.get("channel_name") or ""
    names = (channel_name,) if channel_name else ()
    title = str(video.get("title") or "")
    text = str(video.get("text") or "")
    assets, _ = detect_assets(f"{title} {text}")
    return {
        "title_tokens": set(content_tokens(_norm_title(title, names))),
        "shingles": shingles(text + " " + title),
        "tokens": set(content_tokens(text)),
        "assets": set(assets),
        "dt": parse_datetime(video.get("published_at")),
    }


def _score_features(
    post: dict[str, Any],
    video: dict[str, Any],
    pf: dict[str, Any],
    vf: dict[str, Any],
    *,
    date_window_days: int = DEFAULT_DATE_WINDOW_DAYS,
) -> dict[str, Any]:
    title_sim = jaccard(pf["title_tokens"], vf["title_tokens"])
    shingle_sim = containment(pf["shingles"], vf["shingles"])
    token_cov = containment(pf["tokens"], vf["tokens"])
    text_sim = max(shingle_sim, 0.6 * token_cov)

    post_assets, video_assets = pf["assets"], vf["assets"]
    shared_assets = sorted(post_assets & video_assets)
    asset_sim = jaccard(post_assets, video_assets) if (post_assets and video_assets) else 0.0

    post_dt, video_dt = pf["dt"], vf["dt"]
    gap_days: int | None = None
    date_sim = 0.0
    if post_dt is not None and video_dt is not None:
        gap_days = abs((post_dt.date() - video_dt.date()).days)
        date_sim = max(0.0, 1.0 - gap_days / max(1, int(date_window_days)))

    score = (
        WEIGHTS["text"] * text_sim
        + WEIGHTS["title"] * title_sim
        + WEIGHTS["assets"] * asset_sim
        + WEIGHTS["date"] * date_sim
    )
    evidence = {
        "same_channel_id": bool(post.get("channel_id"))
        and post.get("channel_id") == video.get("channel_id"),
        "same_channel_name": _norm_channel_name(post.get("channel_name"))
        == _norm_channel_name(video.get("channel_name"))
        and bool(_norm_channel_name(post.get("channel_name"))),
        "title_similarity": round(title_sim, 4),
        "text_similarity": round(text_sim, 4),
        "shingle_containment": round(shingle_sim, 4),
        "token_coverage": round(token_cov, 4),
        "shared_assets": shared_assets,
        "asset_similarity": round(asset_sim, 4),
        "date_gap_days": gap_days,
        "date_similarity": round(date_sim, 4),
    }
    return {"score": round(score, 4), "evidence": evidence}


def score_pair(
    post: dict[str, Any],
    video: dict[str, Any],
    *,
    date_window_days: int = DEFAULT_DATE_WINDOW_DAYS,
) -> dict[str, Any]:
    """Score one post/video pair and return its score and evidence."""
    return _score_features(
        post,
        video,
        _post_features(post),
        _video_features(video),
        date_window_days=date_window_days,
    )


def pair_is_confident(
    score: float,
    evidence: dict[str, Any],
    *,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
    title_min: float = DEFAULT_TITLE_MIN,
    text_min: float = DEFAULT_TEXT_MIN,
) -> bool:
    """The stated confidence rule (see module docstring)."""
    same_creator = bool(evidence.get("same_channel_id") or evidence.get("same_channel_name"))
    return (
        same_creator
        and score >= score_threshold
        and float(evidence.get("title_similarity") or 0.0) >= title_min
        and float(evidence.get("text_similarity") or 0.0) >= text_min
    )


def match_posts_to_videos(
    posts: list[dict[str, Any]],
    videos_by_channel: dict[str, list[dict[str, Any]]],
    *,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
    title_min: float = DEFAULT_TITLE_MIN,
    text_min: float = DEFAULT_TEXT_MIN,
    date_window_days: int = DEFAULT_DATE_WINDOW_DAYS,
) -> list[dict[str, Any]]:
    """Return one-to-one post/video links that pass the confidence rule."""
    # Creator lookup: channel id first, then normalised channel name.
    by_name: dict[str, list[dict[str, Any]]] = defaultdict(list)
    video_features: dict[int, dict[str, Any]] = {}
    for videos in videos_by_channel.values():
        for video in videos:
            video_features[id(video)] = _video_features(video)
            key = _norm_channel_name(video.get("channel_name"))
            if key:
                by_name[key].append(video)

    scored: list[dict[str, Any]] = []
    for post in posts:
        if not post.get("text"):
            continue
        candidates = videos_by_channel.get(post.get("channel_id") or "", [])
        creator_match = "channel_id" if candidates else ""
        if not candidates:
            key = _norm_channel_name(post.get("channel_name"))
            candidates = by_name.get(key, [])
            creator_match = "channel_name" if candidates else ""
        if not candidates:
            continue
        pf = _post_features(post)
        for video in candidates:
            result = _score_features(
                post,
                video,
                pf,
                video_features[id(video)],
                date_window_days=date_window_days,
            )
            evidence = dict(result["evidence"])
            evidence["creator_match"] = creator_match
            score = float(result["score"])
            if pair_is_confident(
                score,
                evidence,
                score_threshold=score_threshold,
                title_min=title_min,
                text_min=text_min,
            ):
                scored.append(
                    {
                        "post": post,
                        "video": video,
                        "score": score,
                        "evidence": evidence,
                    }
                )

    # Greedy one-to-one assignment: highest score first.
    scored.sort(
        key=lambda item: (
            -item["score"],
            str(item["post"].get("post_id")),
            str(item["video"].get("video_id")),
        )
    )
    used_posts: set[str] = set()
    used_videos: set[str] = set()
    matches: list[dict[str, Any]] = []
    for item in scored:
        post, video = item["post"], item["video"]
        post_id, video_id = post["post_id"], video["video_id"]
        if post_id in used_posts or video_id in used_videos:
            continue
        used_posts.add(post_id)
        used_videos.add(video_id)
        post_text = post.get("text") or ""
        video_text = video.get("text") or ""
        post_comp = rule_completeness(post_text)
        video_comp = rule_completeness(video_text)
        preferred, reason = _preference(
            len(post_text),
            len(video_text),
            post_comp,
            video_comp,
            bool(video.get("partial")),
        )
        matches.append(
            {
                "post_id": post_id,
                "post_url": post.get("url") or "",
                "post_title": post.get("title") or "",
                "post_date": post.get("published_at"),
                "post_chars": len(post_text),
                "post_rule_parts": post_comp["count"],
                "channel": post.get("channel_name") or "",
                "channel_id": post.get("channel_id") or "",
                "channel_slug": post.get("channel_slug") or "",
                "video_id": video_id,
                "video_url": video.get("url") or "",
                "video_title": video.get("title") or "",
                "video_date": video.get("published_at"),
                "video_chars": len(video_text),
                "video_rule_parts": video_comp["count"],
                "video_partial": bool(video.get("partial")),
                "score": round(float(item["score"]), 4),
                "evidence": item["evidence"],
                "preferred_source": preferred,
                "preferred_reason": reason,
            }
        )
    matches.sort(key=lambda m: (m["channel_slug"], -m["score"], m["post_id"]))
    return matches


def _testable_sources(data_dir: Path) -> tuple[set[str], set[str]]:
    """Source ids with at least one stored testable claim: (posts, videos)."""
    posts: set[str] = set()
    videos: set[str] = set()
    for row in read_jsonl(data_dir / "claims" / "index.jsonl") if (data_dir / "claims" / "index.jsonl").is_file() else []:
        if str(row.get("testability") or "") != "testable":
            continue
        source_id = str(row.get("source_id") or "")
        if str(row.get("source_type") or "") == "video":
            videos.add(source_id)
        elif source_id:
            posts.add(source_id)
    return posts, videos


def render_matches_markdown(doc: dict[str, Any]) -> str:
    counts = doc.get("counts") or {}
    lines: list[str] = [
        "# Blog-to-video matches",
        "",
        f"Generated: {doc.get('generated_at') or ''}",
        "",
        f"Confidence rule: {doc.get('rule') or ''}.",
        "",
        "| count | value |",
        "| --- | ---: |",
        f"| Posts checked | {counts.get('posts_checked', 0)} |",
        f"| Posts whose creator has stored videos with text | {counts.get('posts_with_creator_videos', 0)} |",
        f"| Videos with transcript text | {counts.get('videos_with_text', 0)} |",
        f"| Matched pairs | {counts.get('pairs_matched', 0)} |",
        f"| Pairs with a testable claim on both sides | {counts.get('pairs_with_both_testable_claims', 0)} |",
        "",
    ]
    by_channel = doc.get("by_channel") or {}
    if by_channel:
        lines.extend(
            [
                "## By channel",
                "",
                "| channel | slug | posts checked | matched pairs | post preferred | video preferred | equal |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for slug in sorted(by_channel):
            row = by_channel[slug]
            lines.append(
                "| {channel} | {slug} | {checked} | {matched} | {post} | {video} | {equal} |".format(
                    channel=row.get("channel") or slug,
                    slug=slug,
                    checked=row.get("posts_checked", 0),
                    matched=row.get("matched_pairs", 0),
                    post=row.get("preferred_post", 0),
                    video=row.get("preferred_video", 0),
                    equal=row.get("preferred_equal", 0),
                )
            )
        lines.append("")
    matches = doc.get("matches") or []
    if matches:
        lines.extend(
            [
                "## Matched pairs",
                "",
                "| channel | post_id | video_id | score | title | text | shared assets | date gap | preferred | reason |",
                "| --- | --- | --- | ---: | ---: | ---: | --- | ---: | --- | --- |",
            ]
        )
        for m in matches:
            ev = m.get("evidence") or {}
            assets = ", ".join(ev.get("shared_assets") or []) or "-"
            gap = ev.get("date_gap_days")
            lines.append(
                "| {channel} | {post} | {video} | {score} | {title} | {text} | {assets} | {gap} | {pref} | {reason} |".format(
                    channel=m.get("channel") or m.get("channel_slug") or "",
                    post=m.get("post_id") or "",
                    video=m.get("video_id") or "",
                    score=m.get("score") or 0,
                    title=ev.get("title_similarity") or 0,
                    text=ev.get("text_similarity") or 0,
                    assets=assets.replace("|", "/"),
                    gap="-" if gap is None else gap,
                    pref=m.get("preferred_source") or "",
                    reason=" ".join(str(m.get("preferred_reason") or "").split()).replace("|", "/"),
                )
            )
        lines.append("")
    else:
        lines.extend(["No pairs passed the confidence rule.", ""])
    return "\n".join(lines).rstrip() + "\n"


def run_matching(
    data_dir: str | Path = "data",
    *,
    now: str | None = None,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
    title_min: float = DEFAULT_TITLE_MIN,
    text_min: float = DEFAULT_TEXT_MIN,
    date_window_days: int = DEFAULT_DATE_WINDOW_DAYS,
) -> dict[str, Any]:
    """Match stored posts to videos and write data/claims/blog_video_matches.json/.md."""
    data_dir = Path(data_dir)
    posts = _load_posts(data_dir)
    videos_by_channel = _load_videos(data_dir)
    video_count = sum(len(v) for v in videos_by_channel.values())
    matches = match_posts_to_videos(
        posts,
        videos_by_channel,
        score_threshold=score_threshold,
        title_min=title_min,
        text_min=text_min,
        date_window_days=date_window_days,
    )

    with_videos = 0
    for post in posts:
        if post.get("text") and (
            videos_by_channel.get(post.get("channel_id") or "")
            or any(
                _norm_channel_name(v.get("channel_name")) == _norm_channel_name(post.get("channel_name"))
                for videos in videos_by_channel.values()
                for v in videos
            )
        ):
            with_videos += 1

    testable_posts, testable_videos = _testable_sources(data_dir)
    both_testable = sum(
        1
        for m in matches
        if m["post_id"] in testable_posts and m["video_id"] in testable_videos
    )

    by_channel: dict[str, dict[str, Any]] = {}
    for post in posts:
        slug = post.get("channel_slug") or "unknown"
        entry = by_channel.setdefault(
            slug,
            {
                "channel": post.get("channel_name") or slug,
                "posts_checked": 0,
                "matched_pairs": 0,
                "preferred_post": 0,
                "preferred_video": 0,
                "preferred_equal": 0,
            },
        )
        entry["posts_checked"] += 1
    for m in matches:
        slug = m.get("channel_slug") or "unknown"
        entry = by_channel.setdefault(
            slug,
            {
                "channel": m.get("channel") or slug,
                "posts_checked": 0,
                "matched_pairs": 0,
                "preferred_post": 0,
                "preferred_video": 0,
                "preferred_equal": 0,
            },
        )
        entry["matched_pairs"] += 1
        entry["preferred_" + str(m.get("preferred_source") or "equal")] += 1

    generated_at = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    doc = {
        "generated_at": generated_at,
        "source": "data/blog/ + data/youtube/ (catalog and transcripts)",
        "rule": CONFIDENCE_RULE,
        "thresholds": {
            "score": float(score_threshold),
            "title_similarity_min": float(title_min),
            "text_similarity_min": float(text_min),
            "date_window_days": int(date_window_days),
            "weights": dict(WEIGHTS),
            "length_ratio_for_fuller_text": LENGTH_RATIO,
            "shingle_size": SHINGLE_SIZE,
        },
        "counts": {
            "posts_checked": len(posts),
            "posts_with_text": sum(1 for p in posts if p.get("text")),
            "posts_with_creator_videos": with_videos,
            "videos_with_text": video_count,
            "pairs_matched": len(matches),
            "pairs_with_both_testable_claims": both_testable,
        },
        "by_channel": dict(sorted(by_channel.items())),
        "matches": matches,
    }
    out_dir = data_dir / "claims"
    atomic_write_json(out_dir / "blog_video_matches.json", doc)
    atomic_write_text(out_dir / "blog_video_matches.md", render_matches_markdown(doc))
    return doc
