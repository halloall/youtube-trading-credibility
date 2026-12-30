#!/usr/bin/env python3
"""Discover new trading creators from plain YouTube HTML and free blog/Substack feeds.

No Apify runs, no Supadata credits, no TubeAlfred and no paid API calls are used.
The fetcher honors robots.txt and sends an honest bot User-Agent. YouTube robots.txt
disallows /results and /feeds/videos.xml, so discovery uses allowed pages only:
channel home, channel /videos, per-channel /search, watch-page recommendations,
and robots-checked blog/Substack feeds. X is only written as a list for the owner.

Examples:
  uv run python scripts/youtube/discover.py --update-candidates --top 20
  uv run python scripts/youtube/discover.py --out-json data/youtube/discovery.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from blog.extract import parse_feed  # noqa: E402
from blog.http import FetchError, PoliteFetcher  # noqa: E402
from youtube.channels import load_channels  # noqa: E402
from youtube.constants import default_data_dir  # noqa: E402
from youtube.discovery import (  # noqa: E402
    DISCOVERY_TERMS,
    HONEST_USER_AGENT,
    YOUTUBE_CHANNEL_SEARCH_URL,
    YOUTUBE_CHANNEL_URL,
    YOUTUBE_CHANNEL_VIDEOS_URL,
    YOUTUBE_WATCH_URL,
    candidate_yaml_entry,
    discover_written_sources,
    extract_links,
    merge_candidate_rows,
    parse_channel_page,
    parse_channel_search_videos,
    parse_channel_videos,
    parse_feed_items,
    parse_watch_related,
    rank_candidates,
    screen_rule_evidence,
    x_accounts_from_links,
)
from youtube.util import atomic_write_json, atomic_write_text, utcnow, utcnow_iso  # noqa: E402

# Expanded English and Chinese search terms (strategy rules, backtest, entry/exit,
# MA cross, RSI, breakout, opening range, monthly seasonality, stock picking rules).
CHANNEL_SEARCH_TERMS = list(DISCOVERY_TERMS)
SOURCE_PRIORITY = {"related": 0, "youtube_channel_search": 1, "youtube_video_search": 2, "blog": 3}

CANDIDATES_HEADER = (
    "# Candidate channels from discovery (related channels, free blog/Substack feeds, channel pages).\n"
    "# Status: candidate only. The owner decides whether to promote any channel into channels.yaml.\n"
    "# rule_score = 0..4: asset, timeframe, entry, exit/stop found in free text; rule_evidence has quotes + links.\n"
)


class RobotsDisallowed(FetchError):
    """robots.txt disallows this URL for the honest bot user agent."""


class DiscoveryFetcher:
    """Polite HTML fetcher for YouTube pages (robots-aware, 1 request/sec/host, honest bot UA)."""

    def __init__(
        self,
        cache_dir: str | Path | None = None,
        *,
        min_interval: float = 1.2,
        timeout: float = 25.0,
        user_agent: str = HONEST_USER_AGENT,
    ) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.min_interval = float(min_interval)
        self.timeout = float(timeout)
        self.user_agent = user_agent
        self._last: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self.network_requests = 0
        self.cache_hits = 0
        self.skipped_robots = 0
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, url: str) -> Path | None:
        if not self.cache_dir:
            return None
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.txt"

    def _raw_get(self, url: str, limit: int = 6_000_000) -> tuple[int, str]:
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        last = self._last.get(host)
        if last is not None and self.min_interval > 0:
            wait = self.min_interval - (time.monotonic() - last)
            if wait > 0:
                time.sleep(wait)
        self._last[host] = time.monotonic()
        self.network_requests += 1
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return int(response.status), response.read(limit).decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            return int(exc.code), ""
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise FetchError(f"{url}: {exc}") from exc

    def allowed(self, url: str) -> bool:
        parts = urllib.parse.urlsplit(url)
        host = (parts.hostname or "").lower()
        if not host:
            return False
        if host not in self._robots:
            scheme = parts.scheme or "https"
            robots_url = f"{scheme}://{host}/robots.txt"
            parser = urllib.robotparser.RobotFileParser(robots_url)
            try:
                status, body = self._raw_get(robots_url, limit=200_000)
            except FetchError:
                self._robots[host] = None
                return True
            if status in (401, 403):
                parser.disallow_all = True
                parser.parse(["User-agent: *", "Disallow: /"])
            elif status >= 400:
                parser.allow_all = True
            else:
                parser.parse(body.splitlines())
            self._robots[host] = parser
        parser = self._robots[host]
        if parser is None:
            return True
        return parser.can_fetch(self.user_agent, url)

    def fetch(self, url: str, *, use_cache: bool = True) -> str:
        cache_path = self._cache_path(url)
        if use_cache and cache_path is not None and cache_path.exists():
            self.cache_hits += 1
            return cache_path.read_text(encoding="utf-8", errors="replace")
        if not self.allowed(url):
            self.skipped_robots += 1
            raise RobotsDisallowed(f"robots.txt disallows {url}")
        status, body = self._raw_get(url)
        if status >= 400:
            raise FetchError(f"HTTP {status} for {url}")
        if cache_path is not None:
            cache_path.write_text(body, encoding="utf-8")
        return body


def _source_kind(source: str) -> str:
    return str(source or "").split(":", 1)[0]


def _pick_source(current: str, new: str) -> str:
    if not current:
        return new
    return new if SOURCE_PRIORITY.get(_source_kind(new), 9) < SOURCE_PRIORITY.get(_source_kind(current), 9) else current


def _add_candidate(
    candidates: dict[str, dict],
    *,
    channel_id: str,
    name: str,
    link: str,
    handle: str = "",
    source: str,
    query: str = "",
    position: int = 0,
    description: str = "",
    upload_count: int | None = None,
    related_to: str | None = None,
) -> None:
    if not channel_id:
        return
    row = candidates.get(channel_id)
    if row is None:
        row = {
            "channel_id": channel_id,
            "name": name or handle or channel_id,
            "handle": handle,
            "link": link or YOUTUBE_CHANNEL_URL.format(channel_id=channel_id),
            "description": description,
            "upload_count": upload_count,
            "lang": "",
            "kind": "",
            "last_upload": None,
            "captions": None,
            "rule_signal": False,
            "rule_phrase": None,
            "source": source,
            "related_to": related_to,
            "search_hits": 0,
            "search_terms": [],
            "best_position": position or 999,
        }
        candidates[channel_id] = row
    row["search_hits"] = int(row.get("search_hits") or 0) + 1
    if query and query not in row["search_terms"] and len(row["search_terms"]) < 5:
        row["search_terms"].append(query)
    if position and position < int(row.get("best_position") or 999):
        row["best_position"] = position
    row["source"] = _pick_source(str(row.get("source") or ""), source)
    if related_to and not row.get("related_to"):
        row["related_to"] = related_to
    if upload_count is not None and row.get("upload_count") is None:
        row["upload_count"] = upload_count
    if description and not row.get("description"):
        row["description"] = description
    if handle and not row.get("handle"):
        row["handle"] = handle
    if name and (not row.get("name") or row.get("name") == channel_id):
        row["name"] = name


def _ledger_balances(data_dir: Path) -> dict:
    def _read(name: str) -> dict:
        path = data_dir / name
        if not path.exists():
            return {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return raw if isinstance(raw, dict) else {}

    apify = _read("apify_usage.json")
    supadata = _read("supadata_usage.json")
    tubealfred = _read("tubealfred_usage.json")
    webdl = _read("webdl_usage.json")

    def _month_total(usage: dict, key: str) -> int:
        totals = usage.get("totals") if isinstance(usage.get("totals"), dict) else {}
        if usage is webdl:
            totals = totals or {}
        return int(totals.get(key) or 0)

    return {
        "apify": {
            "runs_used": _month_total(apify, "runs"),
            "monthly_cap": int(apify.get("monthly_cap") or 1800),
            "spent_this_piece": 0,
        },
        "supadata": {
            "credits_used": _month_total(supadata, "credits_spent"),
            "monthly_cap": int(supadata.get("monthly_cap") or 100),
            "spent_this_piece": 0,
        },
        "tubealfred": {
            "credits_used": _month_total(tubealfred, "credits_spent"),
            "monthly_cap": int(tubealfred.get("monthly_cap") or 50),
            "spent_this_piece": 0,
        },
        "savenow_webdl": {
            "requests_used": _month_total(webdl, "requests"),
            "monthly_cap": int(webdl.get("monthly_cap") or 500),
            "spent_this_piece": 0,
        },
    }


def _load_existing_candidates(data_dir: Path) -> tuple[list[dict], list[dict]]:
    path = data_dir / "candidates.yaml"
    if not path.exists():
        return [], []
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError):
        return [], []
    if not isinstance(raw, dict):
        return [], []
    return [row for row in (raw.get("candidates") or []) if isinstance(row, dict)], [
        row for row in (raw.get("skipped") or []) if isinstance(row, dict)
    ]


def discover(
    data_dir: Path,
    *,
    fetcher: DiscoveryFetcher,
    blog_fetcher: object | None = None,
    today: date | None = None,
    max_enrich: int = 60,
    max_blog: int = 40,
    max_caption_checks: int = 0,
    max_watch: int = 80,
    max_related: int = 120,
    max_related_depth: int = 2,
    max_channel_searches: int = 30,
    log=print,
) -> dict:
    today = today or utcnow().date()
    channels_file = data_dir / "channels.yaml"
    tracked = load_channels(channels_file)
    tracked_ids = {ch.id for ch in tracked}
    existing_rows, _skipped_rows = _load_existing_candidates(data_dir)
    candidates: dict[str, dict] = {}
    tracked_links: dict[str, list[str]] = {}
    fetch_errors: list[str] = []
    profiles: dict[str, dict] = {}
    blog_items: dict[str, list[dict]] = {}
    written_sources: dict[str, list[dict]] = {}
    robots_skips: list[str] = []

    def get_html(url: str, label: str) -> str | None:
        try:
            return fetcher.fetch(url)
        except RobotsDisallowed as exc:
            robots_skips.append(str(exc))
            return None
        except FetchError as exc:
            fetch_errors.append(f"{label}: {exc}")
            return None

    def load_profile(channel_id: str, name: str = "", handle: str = "") -> dict:
        profile = profiles.get(channel_id)
        if profile is not None:
            return profile
        channel_url = YOUTUBE_CHANNEL_URL.format(channel_id=channel_id)
        page = {}
        html = get_html(channel_url, f"channel {channel_id}")
        if html:
            page = parse_channel_page(html)
        videos: list[dict] = []
        videos_html = get_html(YOUTUBE_CHANNEL_VIDEOS_URL.format(channel_id=channel_id), f"videos {channel_id}")
        if videos_html:
            videos = parse_channel_videos(videos_html)
        profile = {
            "channel_id": channel_id,
            "name": page.get("name") or name,
            "handle": page.get("handle") or handle,
            "channel_url": channel_url,
            "description": page.get("description") or "",
            "upload_count": page.get("upload_count"),
            "subscribers": page.get("subscribers"),
            "links": (page.get("links") or []) or extract_links(page.get("description") or ""),
            "videos": videos,
            "related": page.get("related") or [],
        }
        profiles[channel_id] = profile
        return profile

    # 1. Related channels from watch-page recommendations of tracked channels and candidates.
    seed_rows: list[dict] = []
    seen_seed: set[str] = set()
    for ch in tracked:
        if ch.id in seen_seed:
            continue
        seen_seed.add(ch.id)
        seed_rows.append({"channel_id": ch.id, "name": ch.name, "handle": ch.handle, "source": f"tracked:{ch.name}"})
    for row in existing_rows:
        cid = str(row.get("id") or row.get("channel_id") or "").strip()
        if not cid or cid in seen_seed or cid in tracked_ids or not cid.startswith("UC"):
            continue
        seen_seed.add(cid)
        seed_rows.append(
            {
                "channel_id": cid,
                "name": str(row.get("name") or ""),
                "handle": str(row.get("handle") or ""),
                "source": str(row.get("source") or "candidate"),
            }
        )

    watch_used = 0
    trading_hint = re.compile(
        r"(?i)(trad(?:e|er|ing)|stock|invest|market|financ|quant|forex|option|future|crypto|bitcoin|etf|"
        r"swing|day ?trad|nasdaq|s&p|dow|gold|silver|oil|bond|yield|portfolio|chart|price action|"
        r"美股|交易|投資|投资|財經|财经|股票|期權|期权|期貨|期货|量化|加密|黃金|黄金|基金|市場|市场|策略|選股|选股|均線|均线)"
    )

    def collect_related(channel_id: str, name: str, *, depth_hit: bool = False) -> int:
        nonlocal watch_used
        profile = profiles.get(channel_id)
        if not profile:
            return 0
        if watch_used >= max(0, int(max_watch)):
            return 0
        latest = next((v for v in profile.get("videos") or [] if v.get("video_id") and not v.get("upcoming")), None)
        if not latest:
            return 0
        watch_used += 1
        html = get_html(YOUTUBE_WATCH_URL.format(video_id=latest["video_id"]), f"watch {latest['video_id']}")
        if not html:
            return 0
        related = parse_watch_related(html)
        added = 0
        for rel in related:
            if rel["channel_id"] in tracked_ids or rel["channel_id"] == channel_id:
                continue
            hint_text = f"{rel.get('name') or ''} {rel.get('video_title') or ''} {rel.get('handle') or ''}"
            if not trading_hint.search(hint_text):
                continue
            _add_candidate(
                candidates,
                channel_id=rel["channel_id"],
                name=rel.get("name") or "",
                link=rel.get("link") or "",
                handle=rel.get("handle") or "",
                source=f"related:{name}",
                related_to=name,
            )
            added += 1
        profile["related_watch_added"] = added
        return added

    for index, seed in enumerate(seed_rows):
        profile = load_profile(seed["channel_id"], seed["name"], seed["handle"])
        if seed["source"].startswith("tracked:"):
            tracked_links[seed["name"]] = profile.get("links") or []
        if index < max_watch:
            collect_related(seed["channel_id"], profile.get("name") or seed["name"])
        if profile.get("related"):
            for rel in profile["related"]:
                if rel["channel_id"] in tracked_ids:
                    continue
                _add_candidate(
                    candidates,
                    channel_id=rel["channel_id"],
                    name=rel.get("name") or "",
                    link=rel.get("link") or "",
                    handle=rel.get("handle") or "",
                    source=f"related:{seed['name']}",
                    related_to=seed["name"],
                    upload_count=rel.get("upload_count"),
                )
    log(f"[discover] seeds {len(seed_rows)}; related channels found {len(candidates)}")

    # 2. Enrich top related channels with channel page + recent /videos list.
    def enrich_order(row: dict) -> tuple:
        return (-int(row.get("search_hits") or 0), int(row.get("best_position") or 999), str(row.get("name") or ""))

    pool = sorted(candidates.values(), key=enrich_order)[: max(0, int(max_enrich))]
    for row in pool:
        profile = load_profile(row["channel_id"], row.get("name") or "", row.get("handle") or "")
        if profile.get("name"):
            row["name"] = profile["name"]
        if profile.get("handle") and not row.get("handle"):
            row["handle"] = profile["handle"]
        if profile.get("description"):
            row["description"] = profile["description"]
        if profile.get("upload_count") is not None:
            row["upload_count"] = profile["upload_count"]
        row["links"] = profile.get("links") or extract_links(row.get("description") or "")
        row["videos"] = profile.get("videos") or []

    # 3. Second hop: watch recommendations from the best new channels (optional).
    if int(max_related_depth) >= 2 and int(max_watch) > watch_used:
        hop_order = sorted(pool, key=enrich_order)
        for row in hop_order:
            if len(candidates) >= max(0, int(max_related)) + len(seed_rows):
                break
            if watch_used >= int(max_watch):
                break
            collect_related(row["channel_id"], row.get("name") or row["channel_id"])
    log(f"[discover] enriched {len(pool)}; watch pages {watch_used}; candidates {len(candidates)}")

    # 4. Free blog/Substack feeds from bio links (robots-checked by PoliteFetcher).
    blog_targets: list[dict] = []
    for seed in seed_rows:
        blog_targets.append({"channel_id": seed["channel_id"], "name": seed["name"], "handle": seed["handle"], "links": (profiles.get(seed["channel_id"]) or {}).get("links") or []})
    for row in sorted(pool, key=enrich_order):
        blog_targets.append({"channel_id": row["channel_id"], "name": row.get("name") or "", "handle": row.get("handle") or "", "links": row.get("links") or []})
    seen_blog: set[str] = set()
    blog_count = 0
    if blog_fetcher is not None:
        for target in blog_targets:
            cid = target["channel_id"]
            if cid in seen_blog:
                continue
            seen_blog.add(cid)
            if blog_count >= max(0, int(max_blog)):
                break
            links = target.get("links") or []
            if not links:
                continue
            blog_count += 1
            try:
                found = discover_written_sources(
                    links,
                    handle=target.get("handle") or "",
                    fetcher=blog_fetcher,
                    parse_feed_fn=parse_feed,
                    max_probes=8,
                )
            except Exception as exc:  # noqa: BLE001
                fetch_errors.append(f"blog {cid}: {exc}")
                found = {"sources": [], "probes": 0, "errors": 0}
            sources = found.get("sources") or []
            if not sources:
                continue
            items_all: list[dict] = []
            for source in sources:
                url = source.get("base_url") or ""
                try:
                    xml = blog_fetcher.fetch(url)
                except Exception as exc:  # noqa: BLE001 - robots/paywall/login are normal
                    fetch_errors.append(f"feed {url}: {exc}")
                    continue
                items = parse_feed_items(xml, url)
                source["latest_item_title"] = items[0].get("title") if items else ""
                source["items_seen_with_text"] = len(items)
                items_all.extend(items[:20])
            written_sources[cid] = sources
            if items_all:
                blog_items[cid] = items_all[:25]

    # 5. Apply expanded search terms with per-channel search pages for channels with weak
    #    evidence so far (allowed by robots; global /results is disallowed).
    search_requests = 0
    screened_pool: list[dict] = []
    for seed in seed_rows:
        profile = profiles.get(seed["channel_id"]) or {}
        row = next((r for r in existing_rows if str(r.get("id") or row_id(r)) == seed["channel_id"]), None)
        screened_pool.append(
            {
                "channel_id": seed["channel_id"],
                "name": profile.get("name") or seed["name"] or (row or {}).get("name") or "",
                "handle": profile.get("handle") or seed["handle"] or "",
                "link": YOUTUBE_CHANNEL_URL.format(channel_id=seed["channel_id"]),
                "lang": (row or {}).get("lang") or "",
                "kind": (row or {}).get("kind") or "",
                "source": (row or {}).get("source") or seed["source"],
                "description": profile.get("description") or "",
                "upload_count": profile.get("upload_count"),
                "links": profile.get("links") or [],
                "videos": list(profile.get("videos") or []),
                "existing": row is not None,
                "channel_search_terms": [],
            }
        )
    seen_screened = {row["channel_id"] for row in screened_pool}
    for row in pool:
        if row["channel_id"] in seen_screened:
            continue
        seen_screened.add(row["channel_id"])
        screened_pool.append(
            {
                "channel_id": row["channel_id"],
                "name": row.get("name") or "",
                "handle": row.get("handle") or "",
                "link": row.get("link") or YOUTUBE_CHANNEL_URL.format(channel_id=row["channel_id"]),
                "lang": row.get("lang") or "",
                "kind": row.get("kind") or "",
                "source": row.get("source") or "",
                "description": row.get("description") or "",
                "upload_count": row.get("upload_count"),
                "links": row.get("links") or [],
                "videos": list(row.get("videos") or []),
                "existing": False,
                "channel_search_terms": [],
            }
        )

    for row in screened_pool:
        cid = row["channel_id"]
        preliminary = screen_rule_evidence(
            description=row.get("description") or "",
            channel_url=row.get("link") or "",
            videos=row.get("videos") or [],
            blog_items=blog_items.get(cid) or [],
        )
        if preliminary["rule_score"] >= 2 or search_requests >= max(0, int(max_channel_searches)):
            continue
        for term in DISCOVERY_TERMS:
            if search_requests >= max(0, int(max_channel_searches)):
                break
            if term in row["channel_search_terms"]:
                continue
            url = YOUTUBE_CHANNEL_SEARCH_URL.format(channel_id=cid, query=urllib.parse.quote_plus(term))
            html = get_html(url, f"channel search {cid}")
            search_requests += 1
            row["channel_search_terms"].append(term)
            if not html:
                continue
            found = parse_channel_search_videos(html)
            if found:
                row["videos"].extend(found[:10])
            if found and len(found) >= 2:
                break

    # 6. Screen every seed and new candidate for rule evidence and count recent uploads.
    report_rows: list[dict] = []
    last_checked = today.isoformat()
    for row in screened_pool:
        cid = row["channel_id"]
        screened = screen_rule_evidence(
            description=row.get("description") or "",
            channel_url=row.get("link") or "",
            videos=row.get("videos") or [],
            blog_items=blog_items.get(cid) or [],
        )
        videos = row.get("videos") or []
        recent = [v for v in videos if not v.get("upcoming") and (v.get("age_days") is None or float(v.get("age_days")) <= 365.25)]
        capped = len(videos) >= 30 and len(recent) == len([v for v in videos if not v.get("upcoming")])
        ages = [float(v["age_days"]) for v in videos if v.get("age_days") is not None and not v.get("upcoming")]
        last_upload = (today - timedelta(days=min(ages))).isoformat() if ages else row.get("last_upload")
        row.update(
            {
                "description": row.get("description") or "",
                "links": row.get("links") or [],
                "videos": videos,
                "video_count_seen": len(videos),
                "videos_last_12mo": len(recent),
                "videos_last_12mo_capped": capped,
                "last_upload": last_upload,
                "rule_score": screened["rule_score"],
                "rule_evidence": screened["rule_evidence"],
                "rule_components": screened["rule_components"],
                "rule_signal": bool(screened["rule_evidence"]),
                "rule_phrase": (screened["rule_evidence"][-1]["component"] if screened["rule_evidence"] else None),
                "last_checked": last_checked,
                "lang": row.get("lang") or "other",
                "kind": row.get("kind") or "",
                "captions": None,
            }
        )
        if cid in written_sources:
            row["written_sources"] = written_sources[cid]
        x_accounts = x_accounts_from_links(row.get("name") or "", row.get("links") or [], source="channel_bio")
        if x_accounts:
            row["x_accounts"] = x_accounts
        report_rows.append(row)

    ranked = rank_candidates(report_rows, today=today)

    # 7. X list for the owner's browser: tracked bio links + sources.yaml X entries + creators.
    x_accounts: list[dict] = []
    seen_x: set[str] = set()

    def add_x(account: dict) -> None:
        key = str(account.get("link") or "").lower()
        if key and key not in seen_x:
            seen_x.add(key)
            x_accounts.append(account)

    for ch in tracked:
        for account in x_accounts_from_links(ch.name, tracked_links.get(ch.name) or [], source="tracked_bio"):
            add_x(account)
    sources_file = data_dir / "sources.yaml"
    if sources_file.exists():
        try:
            raw_sources = yaml.safe_load(sources_file.read_text(encoding="utf-8")) or {}
        except (OSError, ValueError):
            raw_sources = {}
        for item in raw_sources.get("channels") or []:
            if not isinstance(item, dict):
                continue
            for src in item.get("sources") or []:
                if isinstance(src, dict) and str(src.get("type") or "") == "x" and src.get("base_url"):
                    for account in x_accounts_from_links(
                        str(item.get("name") or ""),
                        [str(src.get("base_url"))],
                        source="sources.yaml",
                    ):
                        add_x(account)
    for row in ranked:
        for account in row.get("x_accounts") or []:
            add_x(account)

    # Keep the report compact: drop raw video lists, keep counts and evidence.
    report_candidates: list[dict] = []
    for row in ranked:
        item = {k: v for k, v in row.items() if k not in ("videos", "links", "report_links")}
        item["links"] = row.get("links") or []
        item["video_titles"] = [
            {"title": v.get("title"), "url": v.get("url"), "age": v.get("age_text")}
            for v in (row.get("videos") or [])[:12]
        ]
        report_candidates.append(item)

    return {
        "generated_at": utcnow_iso(),
        "today": today.isoformat(),
        "terms": {
            "channel_search": CHANNEL_SEARCH_TERMS,
            "channel_search_pages_used": search_requests,
            "youtube_global_search": "skipped: youtube.com/robots.txt disallows /results for bots",
            "youtube_rss": "skipped: youtube.com/robots.txt disallows /feeds/videos.xml for bots",
        },
        "stats": {
            "tracked_channels": len(tracked),
            "channels_collected": len(candidates),
            "channels_enriched": len(pool),
            "channels_screened": len(report_candidates),
            "watch_pages": watch_used,
            "blog_channels_probed": blog_count,
            "blog_feeds_found": sum(len(v) for v in written_sources.values()),
            "channel_search_pages": search_requests,
            "fetch_errors": len(fetch_errors),
            "robots_skipped": fetcher.skipped_robots,
            "network_requests": getattr(fetcher, "network_requests", 0),
            "cache_hits": getattr(fetcher, "cache_hits", 0),
            "blog_network_requests": getattr(blog_fetcher, "network_requests", 0) if blog_fetcher is not None else 0,
        },
        "fetch_errors": fetch_errors[:80],
        "robots_skips": robots_skips[:20],
        "candidates": report_candidates,
        "x_accounts": x_accounts,
        "budgets": _ledger_balances(data_dir),
    }


def row_id(row: dict) -> str:
    return str(row.get("id") or row.get("channel_id") or "").strip()


def _write_candidates_yaml(path: Path, candidates_rows: list[dict], skipped_rows: list[dict]) -> None:
    payload = {"candidates": candidates_rows, "skipped": skipped_rows or []}
    body = yaml.safe_dump(payload, allow_unicode=True, sort_keys=False, default_flow_style=False)
    atomic_write_text(path, CANDIDATES_HEADER + body)


def _write_x_yaml(path: Path, accounts: list[dict], generated_at: str) -> None:
    header = (
        "# X accounts worth checking, taken from creator bios and data/youtube/sources.yaml.\n"
        "# The cloud runner cannot read X; the owner reads these in their own browser.\n"
        f"# Generated by scripts/youtube/discover.py at {generated_at} (no X requests made).\n"
    )
    body = yaml.safe_dump({"accounts": accounts}, allow_unicode=True, sort_keys=False)
    atomic_write_text(path, header + body)


def _update_candidate_row(existing: dict, found: dict) -> dict:
    """Merge fresh screening fields into an existing candidate row; keep its own fields."""
    row = dict(existing)
    row.setdefault("id", found.get("id") or found.get("channel_id") or "")
    for key in ("handle", "link", "lang", "kind"):
        if not row.get(key) and found.get(key):
            row[key] = found[key]
    if not row.get("source") and found.get("source"):
        row["source"] = found["source"]
    if found.get("name") and (not row.get("name") or row.get("name") == row.get("id")):
        row["name"] = found["name"]
    if found.get("upload_count") is not None:
        row["upload_count"] = found["upload_count"]
    if found.get("last_upload") and (not row.get("latest_upload") or str(found["last_upload"]) >= str(row.get("latest_upload"))):
        row["latest_upload"] = found["last_upload"]
    if found.get("written_sources"):
        row["written_sources"] = [
            {
                "type": src.get("type"),
                "url": src.get("base_url") or src.get("url"),
                "free": src.get("free"),
                "posts_seen": src.get("posts_seen"),
            }
            for src in found["written_sources"]
        ]
    if found.get("x_accounts"):
        row["x_accounts"] = [acc.get("link") for acc in found["x_accounts"] if acc.get("link")]
    row["rule_signal"] = bool(found.get("rule_signal"))
    row["rule_phrase"] = found.get("rule_phrase")
    row["rule_score"] = int(found.get("rule_score") or 0)
    row["rule_evidence"] = list(found.get("rule_evidence") or [])
    row["last_checked"] = found.get("last_checked")
    row["videos_last_12mo"] = found.get("videos_last_12mo")
    if found.get("videos_last_12mo_capped"):
        row["videos_last_12mo_capped"] = True
    row["score"] = found.get("score")
    if found.get("search_terms"):
        terms = list(row.get("search_terms") or [])
        for term in found["search_terms"]:
            if term not in terms and len(terms) < 5:
                terms.append(term)
        row["search_terms"] = terms
    # Keep the YAML order stable and readable.
    order = [
        "name", "id", "handle", "link", "lang", "kind", "upload_count", "latest_upload",
        "last_upload", "videos_last_12mo", "videos_last_12mo_capped", "captions",
        "rule_signal", "rule_phrase", "rule_score", "rule_evidence", "last_checked",
        "score", "source", "related_to", "written_sources", "x_accounts", "search_terms",
        "discovered_at",
    ]
    ordered = {key: row[key] for key in order if key in row}
    for key, value in row.items():
        if key not in ordered:
            ordered[key] = value
    return ordered


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Discover and screen trading creators (free HTML/blogs only, robots-aware)")
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    parser.add_argument("--out-json", default="", help="Write the full discovery report JSON here (default: <data-dir>/discovery.json)")
    parser.add_argument("--update-candidates", action="store_true", help="Screen all candidates and merge top new ones into data/youtube/candidates.yaml")
    parser.add_argument("--top", type=int, default=25, help="How many new screened candidates to append to candidates.yaml (best rule evidence first)")
    parser.add_argument("--max-enrich", type=int, default=60, help="How many related channels to enrich with channel page and /videos")
    parser.add_argument("--max-blog", type=int, default=40, help="How many channels to probe for blog/Substack feeds")
    parser.add_argument("--max-watch", type=int, default=80, help="How many watch pages to read for related channels")
    parser.add_argument("--max-related", type=int, default=120, help="Cap on additional related channels collected")
    parser.add_argument("--max-related-depth", type=int, default=2, help="Related-channel hops (1 or 2)")
    parser.add_argument("--max-channel-searches", type=int, default=30, help="Per-channel /search pages used for weak-evidence channels")
    parser.add_argument("--max-caption-checks", type=int, default=0, help="Unused (captions are checked on watch pages when visited)")
    parser.add_argument("--today", default="", help="Override the screening date (YYYY-MM-DD)")
    parser.add_argument("--cache-dir", default="", help="Optional HTML cache directory (not committed)")
    parser.add_argument("--min-interval", type=float, default=1.2, help="Seconds between requests to one host")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    data_dir = Path(args.data_dir) if args.data_dir else default_data_dir()
    today = datetime.strptime(args.today, "%Y-%m-%d").date() if args.today else utcnow().date()
    fetcher = DiscoveryFetcher(args.cache_dir or None, min_interval=args.min_interval)
    blog_cache = Path(args.cache_dir) / "blog" if args.cache_dir else data_dir.parent / "blog" / "_cache"
    blog_fetcher = PoliteFetcher(blog_cache, min_interval=1.0, cache_ttl_seconds=6 * 3600)
    report = discover(
        data_dir,
        fetcher=fetcher,
        blog_fetcher=blog_fetcher,
        today=today,
        max_enrich=args.max_enrich,
        max_blog=args.max_blog,
        max_caption_checks=args.max_caption_checks,
        max_watch=args.max_watch,
        max_related=args.max_related,
        max_related_depth=args.max_related_depth,
        max_channel_searches=args.max_channel_searches,
        log=lambda msg: print(msg, flush=True),
    )

    out_json = Path(args.out_json) if args.out_json else data_dir / "discovery.json"
    atomic_write_json(out_json, report, indent=2)
    x_yaml = data_dir / "x_accounts.yaml"
    _write_x_yaml(x_yaml, report["x_accounts"], report["generated_at"])

    added: list[dict] = []
    updated = 0
    if args.update_candidates:
        candidates_file = data_dir / "candidates.yaml"
        existing_rows, skipped_rows = _load_existing_candidates(data_dir)
        tracked = load_channels(data_dir / "channels.yaml")
        known_ids = [ch.id for ch in tracked]
        known_names = [ch.name for ch in tracked]
        sources_path = data_dir / "sources.yaml"
        if sources_path.exists():
            try:
                raw_sources = yaml.safe_load(sources_path.read_text(encoding="utf-8")) or {}
            except (OSError, ValueError):
                raw_sources = {}
            for item in raw_sources.get("channels") or []:
                if not isinstance(item, dict):
                    continue
                if item.get("name"):
                    known_names.append(str(item["name"]))
                if item.get("channel_id"):
                    known_ids.append(str(item["channel_id"]))
        found_by_id = {str(row.get("channel_id") or ""): row for row in report["candidates"]}
        found_by_name = {str(row.get("name") or "").casefold(): row for row in report["candidates"]}
        merged_existing: list[dict] = []
        used_ids: set[str] = set()
        for existing in existing_rows:
            eid = row_id(existing)
            found = found_by_id.get(eid) or found_by_name.get(str(existing.get("name") or "").casefold())
            if found is not None:
                merged_existing.append(_update_candidate_row(existing, found))
                used_ids.add(str(found.get("channel_id") or ""))
                updated += 1
            else:
                merged_existing.append(existing)
        # Append new ranked candidates that are not tracked and not already present.
        new_pool = [
            row
            for row in report["candidates"]
            if str(row.get("channel_id") or "") not in used_ids
            and str(row.get("channel_id") or "") not in known_ids
            and str(row.get("name") or "").casefold() not in {str(n).casefold() for n in known_names}
        ]
        new_pool = [row for row in new_pool if int(row.get("rule_score") or 0) >= 1 or row.get("rule_signal")]
        new_pool.sort(key=lambda row: (-int(row.get("rule_score") or 0), -int(row.get("score") or 0), str(row.get("name") or "").casefold()))
        new_rows = [
            candidate_yaml_entry(row, discovered_at=report["generated_at"][:10])
            for row in new_pool[: max(0, int(args.top))]
        ]
        merged, added = merge_candidate_rows(
            merged_existing,
            new_rows,
            known_ids=known_ids,
            known_names=known_names,
        )
        _write_candidates_yaml(candidates_file, merged, skipped_rows)

    top = report["candidates"][:10]
    ranked_by_rule = sorted(
        report["candidates"],
        key=lambda row: (-int(row.get("rule_score") or 0), -int(row.get("score") or 0), str(row.get("name") or "").casefold()),
    )
    print(
        json.dumps(
            {
                "out_json": str(out_json),
                "candidates_yaml_added": len(added),
                "candidates_yaml_updated": updated,
                "candidates_total": len(report["candidates"]),
                "x_accounts": len(report["x_accounts"]),
                "top_rule_score": [
                    {
                        "name": row.get("name"),
                        "channel_id": row.get("channel_id"),
                        "rule_score": row.get("rule_score"),
                        "videos_last_12mo": row.get("videos_last_12mo"),
                        "link": row.get("link"),
                        "score": row.get("score"),
                    }
                    for row in ranked_by_rule[:15]
                ],
                "top10": [
                    {
                        "rank": row.get("rank"),
                        "name": row.get("name"),
                        "link": row.get("link"),
                        "source": row.get("source"),
                        "score": row.get("score"),
                        "rule_score": row.get("rule_score"),
                    }
                    for row in top
                ],
                "budgets": report["budgets"],
                "stats": report["stats"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
