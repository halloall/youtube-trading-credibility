#!/usr/bin/env python3
"""Discover new trading creators from plain YouTube HTML/RSS, blogs and bio X links.

No Apify runs and no Supadata credits are used: YouTube search/channel pages and
YouTube RSS are plain HTML/XML; blogs use the existing free blog fetcher; X is
only written as a list of accounts for the owner's browser.

Examples:
  uv run python scripts/youtube/discover.py --update-candidates --top 20
  uv run python scripts/youtube/discover.py --out-json data/youtube/discovery.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from blog.extract import parse_feed  # noqa: E402
from blog.http import FetchError, PoliteFetcher  # noqa: E402
from youtube.channels import load_channels  # noqa: E402
from youtube.constants import default_data_dir  # noqa: E402
from youtube.discovery import (  # noqa: E402
    HONEST_USER_AGENT,
    YOUTUBE_CHANNEL_SEARCH_URL,
    YOUTUBE_CHANNEL_URL,
    YOUTUBE_RSS_FEED_URL,
    YOUTUBE_VIDEO_SEARCH_URL,
    analyze_feed,
    candidate_yaml_entry,
    discover_written_sources,
    extract_links,
    merge_candidate_rows,
    parse_channel_page,
    parse_channel_rss,
    parse_channel_search,
    parse_video_search,
    parse_watch_captions,
    rank_candidates,
    x_accounts_from_links,
)
from youtube.util import atomic_write_json, atomic_write_text, utcnow, utcnow_iso  # noqa: E402

# Top search terms: trading strategy terms in English and Chinese.
CHANNEL_SEARCH_TERMS = (
    "trading strategy backtest",
    "day trading strategy",
    "price action trading",
    "swing trading strategy",
    "quantitative trading strategy",
    "美股 交易策略",
    "交易策略 回测",
    "量化交易 策略",
    "期货 交易策略",
)
VIDEO_SEARCH_TERMS = (
    "trading strategy backtest",
    "price action strategy",
    "swing trading strategy",
    "day trading strategy",
    "美股 交易策略",
    "交易策略 回测",
    "量化交易 策略",
    "期货 交易策略",
)
SOURCE_PRIORITY = {"related": 0, "youtube_channel_search": 1, "youtube_video_search": 2, "blog": 3}

CANDIDATES_HEADER = (
    "# Candidate channels from discovery (YouTube search, related channels, RSS, bio links).\n"
    "# Status: candidate only. The owner decides whether to promote any channel into channels.yaml.\n"
)


class DiscoveryFetcher:
    """Small polite HTML fetcher for YouTube pages (1 request/sec/host, honest bot UA)."""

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
        self.network_requests = 0
        self.cache_hits = 0
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_path(self, url: str) -> Path | None:
        if not self.cache_dir:
            return None
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.txt"

    def fetch(self, url: str, *, use_cache: bool = True) -> str:
        cache_path = self._cache_path(url)
        if use_cache and cache_path is not None and cache_path.exists():
            self.cache_hits += 1
            return cache_path.read_text(encoding="utf-8", errors="replace")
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
                body = response.read(6_000_000).decode("utf-8", errors="replace")
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            raise FetchError(f"{url}: {exc}") from exc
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


def discover(
    data_dir: Path,
    *,
    fetcher: DiscoveryFetcher,
    blog_fetcher: object | None = None,
    today: date | None = None,
    max_enrich: int = 36,
    max_blog: int = 12,
    max_caption_checks: int = 15,
    log=print,
) -> dict:
    channels_file = data_dir / "channels.yaml"
    tracked = load_channels(channels_file)
    tracked_ids = {ch.id for ch in tracked}
    tracked_names = {ch.name for ch in tracked}
    candidates: dict[str, dict] = {}
    tracked_links: dict[str, list[str]] = {}
    fetch_errors: list[str] = []

    # 1. Related channels from current tracked channel pages.
    for ch in tracked:
        try:
            html = fetcher.fetch(YOUTUBE_CHANNEL_URL.format(channel_id=ch.id))
        except FetchError as exc:
            fetch_errors.append(str(exc))
            log(f"[discover] channel page failed for {ch.name}: {exc}")
            continue
        parsed = parse_channel_page(html)
        tracked_links[ch.name] = parsed.get("links") or []
        for rel in parsed.get("related") or []:
            if rel["channel_id"] in tracked_ids:
                continue
            _add_candidate(
                candidates,
                channel_id=rel["channel_id"],
                name=rel.get("name") or "",
                link=rel.get("link") or "",
                handle=rel.get("handle") or "",
                source=f"related:{ch.name}",
                related_to=ch.name,
                upload_count=rel.get("upload_count"),
            )
        log(f"[discover] related {ch.name}: {len(parsed.get('related') or [])}")

    # 2. Channel search (strategy terms + tracked channel names to find similar channels).
    channel_queries = list(CHANNEL_SEARCH_TERMS) + [ch.name for ch in tracked]
    for query in channel_queries:
        url = YOUTUBE_CHANNEL_SEARCH_URL.format(query=urllib.parse.quote_plus(query))
        try:
            rows = parse_channel_search(fetcher.fetch(url))
        except FetchError as exc:
            fetch_errors.append(str(exc))
            continue
        for row in rows[:10]:
            if row["channel_id"] in tracked_ids:
                continue
            _add_candidate(
                candidates,
                channel_id=row["channel_id"],
                name=row.get("name") or "",
                link=row.get("link") or "",
                handle=row.get("handle") or "",
                source=f"youtube_channel_search:{query}",
                query=query,
                position=row.get("position") or 10,
                description=row.get("description") or "",
                upload_count=row.get("upload_count"),
            )
        log(f"[discover] channel search {query!r}: {len(rows)} results")

    # 3. Top video search results for trading strategy terms (EN + ZH).
    for query in VIDEO_SEARCH_TERMS:
        url = YOUTUBE_VIDEO_SEARCH_URL.format(query=urllib.parse.quote_plus(query))
        try:
            rows = parse_video_search(fetcher.fetch(url))
        except FetchError as exc:
            fetch_errors.append(str(exc))
            continue
        for row in rows[:5]:
            if not row.get("channel_id") or row["channel_id"] in tracked_ids:
                continue
            _add_candidate(
                candidates,
                channel_id=row["channel_id"],
                name=row.get("channel_name") or "",
                link=row.get("channel_link") or "",
                handle=row.get("channel_handle") or "",
                source=f"youtube_video_search:{query}",
                query=query,
                position=row.get("position") or 5,
                description=row.get("description") or "",
            )
        log(f"[discover] video search {query!r}: {len(rows)} results")

    log(f"[discover] {len(candidates)} unique new channels collected; enriching top {max_enrich}")

    # 4. Enrich the best pool with RSS (last upload, language, rule signal) and channel page
    #    (rough upload count, bio links).  Pre-rank by hits / position / related source.
    pool = sorted(
        candidates.values(),
        key=lambda row: (
            SOURCE_PRIORITY.get(_source_kind(row.get("source") or ""), 9),
            -int(row.get("search_hits") or 0),
            int(row.get("best_position") or 999),
        ),
    )[: max(0, int(max_enrich))]

    enriched: list[dict] = []
    for row in pool:
        channel_id = row["channel_id"]
        feed_url = YOUTUBE_RSS_FEED_URL.format(channel_id=channel_id)
        try:
            rss_rows = parse_channel_rss(fetcher.fetch(feed_url), channel_id=channel_id)
        except Exception as exc:  # noqa: BLE001 - feed errors are normal for some channels
            rss_rows = []
            fetch_errors.append(f"rss {channel_id}: {exc}")
        if rss_rows:
            feed = analyze_feed(rss_rows, channel_name=row.get("name") or "")
            row["last_upload"] = feed["last_upload"]
            row["lang"] = feed["language"]
            row["rule_signal"] = feed["rule_signal"]
            row["rule_phrase"] = feed.get("rule_phrase")
            row["rule_signal_title"] = feed.get("rule_signal_title")
            row["latest_video_id"] = rss_rows[0].get("video_id")
            if not row.get("description"):
                row["description"] = rss_rows[0].get("description") or ""
        try:
            page = parse_channel_page(fetcher.fetch(YOUTUBE_CHANNEL_URL.format(channel_id=channel_id)))
        except Exception as exc:  # noqa: BLE001
            page = {}
            fetch_errors.append(f"channel {channel_id}: {exc}")
        if page:
            if page.get("upload_count") is not None:
                row["upload_count"] = page["upload_count"]
            if page.get("name"):
                row["name"] = page["name"]
            if page.get("handle") and not row.get("handle"):
                row["handle"] = page["handle"]
            links = page.get("links") or extract_links(page.get("description") or "")
            row["links"] = links
            if page.get("description") and not row.get("description"):
                row["description"] = page["description"]
        row.setdefault("links", extract_links(row.get("description") or ""))
        if not row.get("lang"):
            row["lang"] = "other"
        enriched.append(row)

    # 5. Rank once, then check captions (plain watch HTML; None when login/bot blocked)
    #    and free written sources (RSS/Substack) for the top ones.
    ranked = rank_candidates(enriched, today=today)

    for row in ranked[: max(0, int(max_caption_checks))]:
        video_id = row.get("latest_video_id")
        if not video_id:
            row["captions"] = None
            continue
        try:
            html = fetcher.fetch(f"https://www.youtube.com/watch?v={video_id}")
            row["captions"] = parse_watch_captions(html)
        except Exception as exc:  # noqa: BLE001
            row["captions"] = None
            fetch_errors.append(f"watch {video_id}: {exc}")

    if blog_fetcher is not None:
        for row in ranked[: max(0, int(max_blog))]:
            try:
                found = discover_written_sources(
                    row.get("links") or [],
                    handle=row.get("handle") or "",
                    fetcher=blog_fetcher,
                    parse_feed_fn=parse_feed,
                    max_probes=6,
                )
            except Exception as exc:  # noqa: BLE001
                fetch_errors.append(f"blog {row.get('channel_id')}: {exc}")
                found = {"sources": [], "probes": 0, "errors": 0}
            row["written_sources"] = found.get("sources") or []
            row["blog_probes"] = found.get("probes") or 0

    for row in ranked:
        links = list(row.get("links") or [])
        for source in row.get("written_sources") or []:
            links.append(source.get("base_url") or "")
        row["x_accounts"] = x_accounts_from_links(
            row.get("name") or "",
            links,
            source="channel_bio",
        )

    # 6. X list for the owner's browser: tracked bio links + sources.yaml X entries + new creators.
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

    ranked = rank_candidates(ranked, today=today)
    return {
        "generated_at": utcnow_iso(),
        "today": (today or utcnow().date()).isoformat(),
        "terms": {"channel_search": channel_queries, "video_search": list(VIDEO_SEARCH_TERMS)},
        "stats": {
            "tracked_channels": len(tracked),
            "channels_collected": len(candidates),
            "channels_enriched": len(ranked),
            "fetch_errors": len(fetch_errors),
            "network_requests": getattr(fetcher, "network_requests", 0),
            "cache_hits": getattr(fetcher, "cache_hits", 0),
            "blog_network_requests": getattr(blog_fetcher, "network_requests", 0) if blog_fetcher is not None else 0,
        },
        "fetch_errors": fetch_errors[:40],
        "candidates": ranked,
        "x_accounts": x_accounts,
        "budgets": _ledger_balances(data_dir),
    }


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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Discover new YouTube trading creators (free HTML/RSS only)")
    parser.add_argument("--data-dir", default=None, help="Data directory (default: data/youtube)")
    parser.add_argument("--out-json", default="", help="Write the full discovery report JSON here (default: <data-dir>/discovery.json)")
    parser.add_argument("--update-candidates", action="store_true", help="Merge the top candidates into data/youtube/candidates.yaml")
    parser.add_argument("--top", type=int, default=20, help="How many ranked candidates to write into candidates.yaml")
    parser.add_argument("--max-enrich", type=int, default=36, help="How many channels to enrich with RSS/channel page")
    parser.add_argument("--max-blog", type=int, default=12, help="How many top channels to probe for written sources")
    parser.add_argument("--max-caption-checks", type=int, default=15, help="How many top channels to check for captions")
    parser.add_argument("--today", default="", help="Override the ranking date (YYYY-MM-DD)")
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
        log=lambda msg: print(msg, flush=True),
    )

    out_json = Path(args.out_json) if args.out_json else data_dir / "discovery.json"
    atomic_write_json(out_json, report, indent=2)
    x_yaml = data_dir / "x_accounts.yaml"
    _write_x_yaml(x_yaml, report["x_accounts"], report["generated_at"])

    added: list[dict] = []
    if args.update_candidates:
        candidates_file = data_dir / "candidates.yaml"
        raw = yaml.safe_load(candidates_file.read_text(encoding="utf-8")) if candidates_file.exists() else {}
        raw = raw if isinstance(raw, dict) else {}
        existing_rows = raw.get("candidates") or []
        skipped_rows = raw.get("skipped") or []
        tracked = load_channels(data_dir / "channels.yaml")
        known_ids = [ch.id for ch in tracked]
        known_names = [ch.name for ch in tracked]
        # Written-only tracked creators live in sources.yaml with web-* ids; do not list them
        # again as new YouTube candidates.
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
        new_rows = [
            candidate_yaml_entry(row, discovered_at=report["generated_at"][:10])
            for row in report["candidates"][: max(0, int(args.top))]
        ]
        merged, added = merge_candidate_rows(
            existing_rows,
            new_rows,
            known_ids=known_ids,
            known_names=known_names,
        )
        _write_candidates_yaml(candidates_file, merged, skipped_rows)

    top = report["candidates"][:10]
    print(
        json.dumps(
            {
                "out_json": str(out_json),
                "candidates_yaml_added": len(added),
                "candidates_total": len(report["candidates"]),
                "x_accounts": len(report["x_accounts"]),
                "top10": [
                    {
                        "rank": row.get("rank"),
                        "name": row.get("name"),
                        "link": row.get("link"),
                        "source": row.get("source"),
                        "score": row.get("score"),
                        "lang": row.get("lang"),
                        "upload_count": row.get("upload_count"),
                        "last_upload": row.get("last_upload"),
                        "captions": row.get("captions"),
                        "rule_signal": row.get("rule_signal"),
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
