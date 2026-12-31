#!/usr/bin/env python3
"""Build one small index of free source evidence for paid/login-only channels.

The index covers the five paid/login-only target channels and the three
scan:false channels that already have free stored text. It records item kinds
so a later claim pass can find them:

- x_post_to_fetch_in_browser: X profile URL to open in the owner's browser
- x_post: public X post captured in the owner's browser (first screen only)
- x_profile_status: suspended X profile and its status (no post rows)
- web_post_fetched: newly fetched public web post in the existing blog store
- thumbnail: public YouTube thumbnail URL and video id (no image download)
- transcript_line: stored transcript line with a timestamp and rule/chart cue

No network calls. No paid access, login or X scraping. Output is deterministic.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Any

import yaml

TARGET_CHANNELS = [
    "XTrader猫姐美股",
    "Money or Life 美股频道",
    "美投讲美股",
    "StockTalkwithJay美股",
    "牛顿师兄",
]
SCAN_FALSE_CHANNELS = [
    "Brooks Trading Course",
    "ARK Invest",
    "美股投资网",
]
ALL_CHANNELS = TARGET_CHANNELS + SCAN_FALSE_CHANNELS
TARGET_GROUP = "paid_or_login_target"
SCAN_FALSE_GROUP = "scan_false_free_text"

DEFAULT_DATA_DIR = "data"
DEFAULT_OUT = "data/youtube/free_source_index.jsonl"
DEFAULT_MAX_TRANSCRIPT_LINES = 300

# Chart / rule-text cues in stored transcripts. A match is only a pointer; the
# stored line is copied verbatim and no claim or number is extracted here.
CN_CUES = re.compile(
    r"图表|截图|看图|图里|图中|下图|上图|这张图|走势图|K线|k线|均线|指标|策略|规则|"
    r"入场|进场|止损|止盈|目标位|形态|趋势线|箱体|信号|做多|做空|突破|颈线|支撑位|"
    r"压力位|第一目标|第二目标|止盈位|止损位|仓位"
)
EN_CUES = re.compile(
    r"\b(charts?|screenshots?|on the screen|figure|rules?|strateg(?:y|ies)|entry|entries|"
    r"stop[ -]?loss|price target|patterns?|trendlines?|support|resistance|breakouts?|"
    r"indicators?|moving averages?|setups?|signals?|candlesticks?|rsi|macd|ema|sma|vwap)\b",
    re.I,
)
X_URL_RE = re.compile(r"https?://(?:www\.)?(?:x|twitter)\.com/[A-Za-z0-9_]+", re.I)
HANDLE_RE = re.compile(r"(?<![A-Za-z0-9_])@([A-Za-z0-9_]{2,30})")


def _rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _jsonl_lines(path: Path):
    if not path.is_file():
        return
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield line_no, json.loads(line)
            except ValueError:
                continue


def _channel_map(data_dir: Path) -> dict[str, dict[str, Any]]:
    path = data_dir / "youtube" / "channels.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(c["name"]): c for c in raw.get("channels", []) if c.get("name")}


def _group(name: str) -> str:
    return TARGET_GROUP if name in TARGET_CHANNELS else SCAN_FALSE_GROUP


def _cue_terms(text: str) -> list[str]:
    terms: list[str] = []
    for match in CN_CUES.finditer(text or ""):
        term = match.group(0)
        if term not in terms:
            terms.append(term)
    for match in EN_CUES.finditer(text or ""):
        term = match.group(1).lower()
        if term not in terms:
            terms.append(term)
    return terms


def _format_ts(seconds: Any) -> str:
    try:
        value = float(seconds)
    except (TypeError, ValueError):
        value = 0.0
    total = max(0, int(value))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def _x_account_entries(data_dir: Path) -> list[dict[str, Any]]:
    path = data_dir / "youtube" / "x_accounts.yaml"
    if not path.is_file():
        return []
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r"^-\s+creator:\s*(.+?)\s*$", line)
        if m:
            current = {
                "creator": m.group(1).strip().strip('"').strip("'"),
                "handle": None,
                "link": None,
                "handle_line": None,
                "link_line": None,
            }
            entries.append(current)
            continue
        if current is None:
            continue
        m = re.match(r"^\s+handle:\s*(.+?)\s*$", line)
        if m:
            current["handle"] = m.group(1).strip().strip('"').strip("'")
            current["handle_line"] = line_no
        m = re.match(r"^\s+link:\s*(.+?)\s*$", line)
        if m:
            current["link"] = m.group(1).strip().strip('"').strip("'")
            current["link_line"] = line_no
    return [e for e in entries if e.get("creator") in ALL_CHANNELS and e.get("link")]


def _x_profiles(data_dir: Path, channels: dict[str, dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    missing: list[str] = []
    accounts = _x_account_entries(data_dir)
    by_creator: dict[str, list[dict[str, Any]]] = {}
    for entry in accounts:
        by_creator.setdefault(entry["creator"], []).append(entry)

    catalog_path = data_dir / "youtube" / "catalog.jsonl"
    apify_path = data_dir / "youtube" / "apify_cache.jsonl"
    sources_path = data_dir / "youtube" / "sources.yaml"
    sources_lines = sources_path.read_text(encoding="utf-8").splitlines() if sources_path.is_file() else []

    def _find_x_in_jsonl(path: Path, channel_name: str) -> tuple[str, int] | None:
        for line_no, row in _jsonl_lines(path):
            meta = row.get("meta") if isinstance(row.get("meta"), dict) else row
            if meta.get("channel_name") != channel_name:
                continue
            description = meta.get("description") or ""
            if X_URL_RE.search(description):
                return _rel(path), line_no
        return None

    def _find_handle_in_sources(channel_name: str) -> tuple[str, int, str] | None:
        in_block = False
        for line_no, line in enumerate(sources_lines, 1):
            if re.match(r"^\s*-\s+name:\s*", line):
                if in_block:
                    break
                in_block = re.match(r"^\s*-\s+name:\s*(.+?)\s*$", line).group(1).strip().strip('"').strip("'") == channel_name
                continue
            if in_block:
                match = HANDLE_RE.search(line)
                if match:
                    return _rel(sources_path), line_no, "@" + match.group(1)
        return None

    for name in ALL_CHANNELS:
        channel = channels.get(name, {})
        channel_id = channel.get("id") or channel.get("channel_id") or ""
        found = by_creator.get(name, [])
        if found:
            for entry in found:
                rows.append(
                    {
                        "item_kind": "x_post_to_fetch_in_browser",
                        "channel_name": name,
                        "channel_id": channel_id,
                        "channel_group": _group(name),
                        "handle": entry["handle"],
                        "profile_url": entry["link"],
                        "status": "owner_browser_required",
                        "source_file": _rel(data_dir / "youtube" / "x_accounts.yaml"),
                        "source_line": entry["link_line"],
                        "source_basis": "x_accounts_yaml",
                        "note": "Open this X profile in the owner's browser without login. GitHub Actions and the cloud runner cannot read X. Do not scrape X from the runner.",
                    }
                )
            continue
        # No x_accounts entry: look in stored descriptions, then in the
        # sources.yaml registry note. Never guess a handle.
        hit = _find_x_in_jsonl(catalog_path, name) or _find_x_in_jsonl(apify_path, name)
        if hit:
            file_name, line_no = hit
            description = ""
            for lno, row in _jsonl_lines(Path(file_name)):
                if lno == line_no:
                    meta = row.get("meta") if isinstance(row.get("meta"), dict) else row
                    description = meta.get("description") or ""
                    break
            url_match = X_URL_RE.search(description)
            url = url_match.group(0) if url_match else ""
            handle = "@" + url.rstrip("/").split("/")[-1] if url else None
            rows.append(
                {
                    "item_kind": "x_post_to_fetch_in_browser",
                    "channel_name": name,
                    "channel_id": channel_id,
                    "channel_group": _group(name),
                    "handle": handle,
                    "profile_url": url,
                    "status": "owner_browser_required",
                    "source_file": file_name,
                    "source_line": line_no,
                    "source_basis": "stored_description",
                    "note": "Found in a stored video description. Open this X profile in the owner's browser without login. GitHub Actions and the cloud runner cannot read X. Do not scrape X from the runner.",
                }
            )
            continue
        note_hit = _find_handle_in_sources(name)
        if note_hit:
            file_name, line_no, handle = note_hit
            rows.append(
                {
                    "item_kind": "x_post_to_fetch_in_browser",
                    "channel_name": name,
                    "channel_id": channel_id,
                    "channel_group": _group(name),
                    "handle": handle,
                    "profile_url": f"https://x.com/{handle.lstrip('@')}",
                    "status": "owner_browser_required",
                    "source_file": file_name,
                    "source_line": line_no,
                    "source_basis": "sources_yaml_note",
                    "note": "Handle is named only in the sources.yaml registry note, not in x_accounts.yaml or a stored description. Verify the profile in the owner's browser without login. GitHub Actions and the cloud runner cannot read X. Do not scrape X from the runner.",
                }
            )
            continue
        missing.append(name)
    return rows, missing


def _x_capture_rows(
    data_dir: Path, channels: dict[str, dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """Read every public X capture file in data/youtube/x_posts/.

    One row per post becomes ``x_post``. One row per suspended handle becomes
    ``x_profile_status`` and no post rows. Missing optional fields use safe
    defaults and never crash the build. No network is used.
    """
    capture_dir = data_dir / "youtube" / "x_posts"
    post_rows: list[dict[str, Any]] = []
    status_rows: list[dict[str, Any]] = []
    files_read = 0
    profiles_read = 0
    posts_read = 0
    if not capture_dir.is_dir():
        return post_rows, status_rows, {
            "capture_files": 0,
            "profiles": 0,
            "posts_read": 0,
        }
    for path in sorted(p for p in capture_dir.iterdir() if p.is_file()):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(payload, dict):
            continue
        files_read += 1
        source_file = _rel(path)
        collected_at = payload.get("collected_at")
        lines = path.read_text(encoding="utf-8").splitlines()

        def _line_of(marker: str) -> int | None:
            if not marker:
                return None
            for line_no, line in enumerate(lines, 1):
                if marker in line:
                    return line_no
            return None

        profiles = payload.get("profiles") or []
        if not isinstance(profiles, list):
            profiles = []
        for profile in profiles:
            if not isinstance(profile, dict):
                continue
            profiles_read += 1
            handle = str(profile.get("handle") or "").strip().lstrip("@")
            channel_name = str(profile.get("channel") or profile.get("profile_name") or handle or "unknown")
            channel = channels.get(channel_name, {})
            channel_id = str(channel.get("id") or channel.get("channel_id") or "")
            status = str(profile.get("status") or "ok").strip().lower() or "ok"
            if status == "suspended":
                status_rows.append(
                    {
                        "item_kind": "x_profile_status",
                        "channel_name": channel_name,
                        "channel_id": channel_id,
                        "channel_group": _group(channel_name),
                        "handle": handle,
                        "profile_url": f"https://x.com/{handle}" if handle else "",
                        "status": "suspended",
                        "note": str(profile.get("note") or "X says account suspended. No posts readable."),
                        "collected_at": collected_at,
                        "capture_file": source_file,
                        "capture_line": _line_of(f'"handle": "{handle}"') if handle else None,
                    }
                )
                continue
            posts = profile.get("posts") or []
            if not isinstance(posts, list):
                posts = []
            for post in posts:
                if not isinstance(post, dict):
                    continue
                post_id = str(post.get("id") or "").strip()
                if not post_id or not handle:
                    continue
                post_kind = str(post.get("kind") or "post").strip() or "post"
                post_rows.append(
                    {
                        "item_kind": "x_post",
                        "channel_name": channel_name,
                        "channel_id": channel_id,
                        "channel_group": _group(channel_name),
                        "handle": handle,
                        "post_id": post_id,
                        "status_url": f"https://x.com/{handle}/status/{post_id}",
                        "post_kind": post_kind,
                        "text": str(post.get("text") or ""),
                        "collected_at": collected_at,
                        "capture_file": source_file,
                        "capture_line": _line_of(f'"id": "{post_id}"'),
                    }
                )
                posts_read += 1
    return post_rows, status_rows, {
        "capture_files": files_read,
        "profiles": profiles_read,
        "posts_read": posts_read,
    }


def _web_post_rows(data_dir: Path) -> list[dict[str, Any]]:
    """Newly fetched public /whisper/ articles for 美投讲美股 in the blog store."""
    index_path = data_dir / "blog" / "index.jsonl"
    rows: list[dict[str, Any]] = []
    for line_no, item in _jsonl_lines(index_path):
        if item.get("channel_name") != "美投讲美股":
            continue
        url = str(item.get("url") or "")
        if not re.search(r"/whisper/[^/]+/[^/]+$", url):
            continue
        slug = item.get("channel_slug") or "meitou"
        item_id = item.get("item_id") or ""
        rows.append(
            {
                "item_kind": "web_post_fetched",
                "channel_name": "美投讲美股",
                "channel_id": item.get("channel_id") or "",
                "channel_group": TARGET_GROUP,
                "item_id": item_id,
                "title": item.get("title") or "",
                "published_at": item.get("published_at"),
                "url": url,
                "source_type": item.get("source_type") or "sitemap",
                "source_url": item.get("source_url") or "",
                "language": item.get("language") or "zh-Hans",
                "match": item.get("match") or "different_content",
                "char_count": item.get("char_count"),
                "stored_path": f"data/blog/{slug}/{item_id}.json",
                "status": "stored",
                "source_file": _rel(index_path),
                "source_line": line_no,
            }
        )
    rows.sort(key=lambda r: (r["channel_name"], r["published_at"] or "", r["item_id"]), reverse=True)
    return rows


def _catalog_rows(data_dir: Path) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int]]:
    path = data_dir / "youtube" / "catalog.jsonl"
    by_channel: dict[str, list[dict[str, Any]]] = OrderedDict((n, []) for n in ALL_CHANNELS)
    line_by_video: dict[str, int] = {}
    for line_no, row in _jsonl_lines(path):
        name = row.get("channel_name")
        if name in by_channel:
            item = dict(row)
            item["_catalog_line"] = line_no
            by_channel[name].append(item)
            if row.get("video_id"):
                line_by_video[str(row["video_id"])] = line_no
    return by_channel, line_by_video


def _thumbnail_rows(by_channel: dict[str, list[dict[str, Any]]], data_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    catalog_file = _rel(data_dir / "youtube" / "catalog.jsonl")
    for name in ALL_CHANNELS:
        items = sorted(by_channel.get(name, []), key=lambda r: (r.get("published_at") or "", r.get("video_id") or ""), reverse=True)
        for item in items:
            video_id = item.get("video_id")
            if not video_id:
                continue
            rows.append(
                {
                    "item_kind": "thumbnail",
                    "channel_name": name,
                    "channel_id": item.get("channel_id") or "",
                    "channel_group": _group(name),
                    "video_id": video_id,
                    "title": item.get("title") or "",
                    "published_at": item.get("published_at"),
                    "video_url": item.get("url") or f"https://www.youtube.com/watch?v={video_id}",
                    "thumbnail_url": f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg",
                    "transcript_status": item.get("transcript_status"),
                    "has_transcript": item.get("transcript_status") == "ok",
                    "status": "url_only_no_download",
                    "source_file": catalog_file,
                    "source_line": item.get("_catalog_line"),
                }
            )
    return rows


def _transcript_rows(
    data_dir: Path,
    channels: dict[str, dict[str, Any]],
    max_lines: int,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, int]]]:
    rows: list[dict[str, Any]] = []
    stats: dict[str, dict[str, int]] = {}
    for name in ALL_CHANNELS:
        cid = channels.get(name, {}).get("id") or ""
        tdir = data_dir / "youtube" / "transcripts" / cid
        videos: list[tuple[dict[str, Any], Path, int]] = []
        for path in sorted(tdir.glob("*.jsonl")) if tdir.is_dir() else []:
            for line_no, row in _jsonl_lines(path):
                videos.append((row, path, line_no))
        videos.sort(key=lambda t: (t[0].get("published_at") or "", t[0].get("video_id") or ""), reverse=True)
        matched_total = 0
        kept = 0
        video_count = len(videos)
        for row, path, line_no in videos:
            for seg_index, seg in enumerate(row.get("segments") or []):
                text = (seg.get("text") or "").strip()
                if not text:
                    continue
                terms = _cue_terms(text)
                if not terms:
                    continue
                matched_total += 1
                if kept >= max_lines:
                    continue
                start = seg.get("start")
                end = seg.get("end")
                video_id = row.get("video_id") or ""
                rows.append(
                    {
                        "item_kind": "transcript_line",
                        "channel_name": name,
                        "channel_id": cid,
                        "channel_group": _group(name),
                        "video_id": video_id,
                        "video_title": row.get("title") or "",
                        "video_url": row.get("url") or f"https://www.youtube.com/watch?v={video_id}",
                        "published_at": row.get("published_at"),
                        "start_seconds": start,
                        "end_seconds": end,
                        "timestamp": _format_ts(start),
                        "text": text,
                        "cue_terms": terms,
                        "status": "stored_transcript",
                        "source_file": _rel(path),
                        "source_line": line_no,
                        "segment_index": seg_index,
                    }
                )
                kept += 1
        stats[name] = {
            "transcript_videos": video_count,
            "matched_lines": matched_total,
            "indexed_lines": kept,
        }
    return rows, stats


def build_index(
    data_dir: Path,
    max_transcript_lines_per_channel: int = DEFAULT_MAX_TRANSCRIPT_LINES,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    channels = _channel_map(data_dir)
    x_rows, x_missing = _x_profiles(data_dir, channels)
    x_post_rows, x_status_rows, x_capture_stats = _x_capture_rows(data_dir, channels)
    web_rows = _web_post_rows(data_dir)
    by_channel, _ = _catalog_rows(data_dir)
    thumbnail_rows = _thumbnail_rows(by_channel, data_dir)
    transcript_rows, transcript_stats = _transcript_rows(data_dir, channels, max_transcript_lines_per_channel)

    rows = x_rows + x_post_rows + x_status_rows + web_rows + thumbnail_rows + transcript_rows

    per_channel: list[dict[str, Any]] = []
    for name in ALL_CHANNELS:
        channel = channels.get(name, {})
        per_channel.append(
            {
                "channel_name": name,
                "channel_id": channel.get("id") or "",
                "channel_group": _group(name),
                "x_profiles": sum(1 for r in x_rows if r["channel_name"] == name),
                "x_posts": sum(1 for r in x_post_rows if r["channel_name"] == name),
                "x_profile_status": sum(1 for r in x_status_rows if r["channel_name"] == name),
                "web_posts_fetched": sum(1 for r in web_rows if r["channel_name"] == name),
                "thumbnails": sum(1 for r in thumbnail_rows if r["channel_name"] == name),
                "catalog_videos": len(by_channel.get(name, [])),
                **transcript_stats.get(name, {"transcript_videos": 0, "matched_lines": 0, "indexed_lines": 0}),
            }
        )
    by_kind: dict[str, int] = OrderedDict(
        (kind, sum(1 for r in rows if r["item_kind"] == kind))
        for kind in [
            "x_post_to_fetch_in_browser",
            "x_post",
            "x_profile_status",
            "web_post_fetched",
            "thumbnail",
            "transcript_line",
        ]
    )
    summary = {
        "channels": per_channel,
        "rows_by_kind": by_kind,
        "total_rows": len(rows),
        "x_profiles_missing_in_repo": x_missing,
        "x_capture": x_capture_stats,
        "max_transcript_lines_per_channel": max_transcript_lines_per_channel,
        "notes": [
            "No X scraping: x_post_to_fetch_in_browser rows are owner-browser requests only.",
            "x_post and x_profile_status rows come from public X captures read in the owner's browser without login; only the first screen is captured.",
            "No thumbnail image was downloaded; thumbnails are public URL pointers only.",
            "transcript_line rows are verbatim stored segments with a timestamp; they are not claims.",
            "web_post_fetched rows are new public /whisper/ articles in the existing data/blog/meitou store.",
        ],
    }
    return rows, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the free source index for paid/login-only channels")
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--max-transcript-lines-per-channel", type=int, default=DEFAULT_MAX_TRANSCRIPT_LINES)
    parser.add_argument("--check", action="store_true", help="check that the output file matches; do not write")
    parser.add_argument("--summary-out", default="", help="optional path to write the JSON summary")
    args = parser.parse_args(argv)

    data_dir = Path(args.data_dir)
    rows, summary = build_index(data_dir, int(args.max_transcript_lines_per_channel))
    text = "".join(json.dumps(r, ensure_ascii=False, sort_keys=False) + "\n" for r in rows)
    out = Path(args.out)
    if args.check:
        existing = out.read_text(encoding="utf-8") if out.is_file() else ""
        if existing != text:
            print(f"out of date: {out}", file=sys.stderr)
            return 1
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    if args.summary_out:
        summary_path = Path(args.summary_out)
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
