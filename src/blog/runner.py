"""Blog fetch runner: sources -> listings -> article extraction -> JSON + index."""

from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

from .extract import (
    extract_article,
    is_paywalled,
    parse_feed,
    parse_html_index,
    parse_sitemap,
    parse_telegram_preview,
)
from .http import FetchError, PoliteFetcher
from .sources import BlogChannel, BlogSource, load_sources, load_extra_sources, select_channels
from .storage import BLOG_FIELDS, index_ids, item_id_for_url, save_item
from youtube.util import atomic_write_json, months_ago, parse_utc, to_utc_iso, utcnow_iso

FETCH_TYPES = {"rss", "sitemap", "html_index", "telegram"}


def _skip_reason(source: BlogSource) -> str | None:
    if source.type not in FETCH_TYPES and source.type != "none":
        if source.type == "x":
            return "login wall (X requires login)"
        if source.type == "patreon":
            return "paid / members only"
        return f"unsupported source type: {source.type}"
    if source.type == "none":
        return "no written source"
    if source.free == "paid":
        return "paid source"
    if source.free == "login":
        return "login-only source"
    if source.free != "free":
        return f"not free ({source.free})"
    if not source.fetchable:
        return source.note or "not fetchable (blocked or no article index)"
    if not source.base_url:
        return "missing base_url"
    if source.reader and source.reader not in {"wayback"}:
        return f"unsupported reader: {source.reader}"
    return None


def _sort_items(items: list[dict]) -> list[dict]:
    # Newest first; undated items keep their order after dated items.
    indexed = list(enumerate(items))
    indexed.sort(key=lambda pair: (pair[1].get("published_at") or "", -pair[0]), reverse=True)
    return [item for _, item in indexed]


def _substack_archive_items(fetcher, base_url: str) -> list[dict] | None:
    """All public Substack archive posts via the public archive API.

    Uses audience metadata to mark paid/members-only posts so they can be
    skipped and counted as skipped_paid without fetching their pages. Returns
    None when the API is unavailable/not allowed so existing RSS tests and
    fallbacks keep working. Only called when the host is a substack.com site.
    """
    allowed = getattr(fetcher, "allowed", None)
    if not callable(allowed):
        return None
    parts = urllib.parse.urlsplit(base_url)
    host = (parts.hostname or "").lower()
    if not host.endswith(".substack.com"):
        return None
    api_base = f"{parts.scheme or 'https'}://{host}/api/v1/archive?sort=new&limit=25"
    if not allowed(api_base):
        return None
    items: list[dict] = []
    seen_urls: set[str] = set()
    cursor: str | None = None
    seen_cursors: set[str] = set()
    for _page in range(200):
        url = api_base + (f"&cursor={urllib.parse.quote(cursor, safe='')}" if cursor else "")
        try:
            payload = fetcher.fetch(url)
        except FetchError:
            return None if not items else items
        try:
            data = json.loads(payload)
        except ValueError:
            return None if not items else items
        posts = data.get("posts") if isinstance(data, dict) else data
        if not isinstance(posts, list):
            return None if not items else items
        for post in posts:
            if not isinstance(post, dict):
                continue
            link = str(post.get("canonical_url") or "").split("?", 1)[0].strip()
            if not link or link.rstrip("/") in seen_urls:
                continue
            seen_urls.add(link.rstrip("/"))
            audience = str(post.get("audience") or "everyone").strip().lower()
            items.append(
                {
                    "title": str(post.get("title") or ""),
                    "url": link,
                    "published_at": post.get("post_date"),
                    "paid": audience != "everyone",
                }
            )
        next_cursor = data.get("nextCursor") if isinstance(data, dict) else None
        if not next_cursor or not posts or str(next_cursor) in seen_cursors:
            break
        seen_cursors.add(str(next_cursor))
        cursor = str(next_cursor)
    return items or None


def _substack_sitemap_items(fetcher, base_url: str) -> list[dict]:
    """Older Substack posts from the public /sitemap.xml, if robots allows it."""
    allowed = getattr(fetcher, "allowed", None)
    if not callable(allowed):
        return []
    parts = urllib.parse.urlsplit(base_url)
    sitemap_url = f"{parts.scheme}://{parts.netloc}/sitemap.xml"
    try:
        if not allowed(sitemap_url):
            return []
        listing = fetcher.fetch(sitemap_url)
    except FetchError:
        return []
    return parse_sitemap(listing, sitemap_url, r"/p/[^/]+$")


def _filter_items(items: list[dict], pattern: str | None) -> list[dict]:
    if not pattern:
        return items
    regex = re.compile(pattern)
    return [item for item in items if regex.search(str(item.get("url") or ""))]


def _listing(source: BlogSource, fetcher, channel: BlogChannel) -> tuple[list[dict], list[str]]:
    if source.type == "rss":
        archive_items = _substack_archive_items(fetcher, source.base_url)
        if archive_items:
            return _filter_items(archive_items, source.link_pattern), ["substack_archive"]
    listing_url = source.listing_url or source.base_url
    try:
        listing_html = fetcher.fetch(listing_url)
    except FetchError:
        # Substack publishers expose the same public posts in sitemap.xml
        # (declared in robots.txt). If the RSS path is blocked but the
        # sitemap is allowed by robots.txt, use that route once; never retry
        # in a loop and never skip a robots.txt disallow.
        if source.type != "rss":
            raise
        parts = urllib.parse.urlsplit(source.base_url)
        sitemap_url = f"{parts.scheme}://{parts.netloc}/sitemap.xml"
        if not fetcher.allowed(sitemap_url):
            raise
        listing_html = fetcher.fetch(sitemap_url)
        return _filter_items(
            parse_sitemap(listing_html, sitemap_url, r"/p/[^/]+$"),
            source.link_pattern,
        ), ["sitemap"]
    if source.type == "rss":
        items = parse_feed(listing_html, source.base_url)
        listing_sources = ["rss_feed"]
        extra = _substack_sitemap_items(fetcher, source.base_url)
        if extra:
            seen = {item["url"].rstrip("/") for item in items}
            merged = False
            for item in extra:
                url_key = item["url"].rstrip("/")
                if url_key in seen:
                    continue
                seen.add(url_key)
                items.append(item)
                merged = True
            if merged:
                listing_sources.append("sitemap")
        return _filter_items(items, source.link_pattern), listing_sources
    if source.type == "sitemap":
        return parse_sitemap(listing_html, source.base_url, source.link_pattern), ["sitemap"]
    if source.type == "html_index":
        return parse_html_index(
            listing_html,
            source.base_url,
            source.link_pattern,
            source.link_xpath or None,
        ), ["html_index"]
    if source.type == "telegram":
        channel_handle = urllib.parse.urlsplit(source.base_url).path.rstrip("/").split("/")[-1]
        return parse_telegram_preview(listing_html, channel_handle), ["telegram"]
    return [], []


def _wayback_page(url: str, fetcher) -> str:
    """Fetch the newest public Wayback snapshot for an article URL."""
    allowed = getattr(fetcher, "allowed", None)
    if callable(allowed) and not allowed(url):
        raise FetchError(f"robots.txt disallows {url}")
    api_url = "https://archive.org/wayback/available?url=" + urllib.parse.quote(url, safe="")
    try:
        payload = fetcher.fetch(api_url)
    except FetchError as exc:
        raise FetchError(f"Wayback availability failed for {url}: {exc}") from exc
    try:
        data = json.loads(payload)
    except ValueError as exc:
        raise FetchError(f"bad Wayback availability response for {url}") from exc
    closest = None
    if isinstance(data, dict):
        snapshots = data.get("archived_snapshots")
        if isinstance(snapshots, dict):
            closest = snapshots.get("closest")
    if not isinstance(closest, dict) or not closest.get("timestamp"):
        raise FetchError(f"no Wayback snapshot for {url}")
    timestamp = str(closest["timestamp"])
    snapshot_url = f"https://web.archive.org/web/{timestamp}id_/{url}"
    return fetcher.fetch(snapshot_url)


def _article_page(url: str, source: BlogSource, fetcher) -> str:
    if source.reader == "wayback":
        return _wayback_page(url, fetcher)
    return fetcher.fetch(url)


def _row(
    *,
    channel: BlogChannel,
    source: BlogSource,
    item: dict,
    title: str,
    published_at: str | None,
    url: str,
    text: str,
    fetched_at: str,
) -> dict:
    return {
        "item_id": item.get("item_id") or item_id_for_url(url),
        "channel_id": channel.channel_id,
        "channel_name": channel.name,
        "channel_slug": channel.slug,
        "title": title,
        "published_at": published_at,
        "url": url,
        "source_type": source.type,
        "source_url": source.base_url,
        "language": source.language or channel.lang or None,
        "match": source.match,
        "fetched_at": fetched_at,
        "char_count": len(text),
        "text": text,
    }


def fetch_source(
    channel: BlogChannel,
    source: BlogSource,
    fetcher,
    *,
    max_items: int,
    data_dir: Path,
    known_ids: set[str],
    fetched_at: str,
    cutoff: str | None = None,
) -> dict:
    """Fetch one source; returns stats {stored, existing, errors, items}."""
    items, listing_sources = _listing(source, fetcher, channel)
    stats = {
        "type": source.type,
        "base_url": source.base_url,
        "listing_sources": listing_sources,
        "stored": 0,
        "existing": 0,
        "errors": 0,
        "skipped_paid": 0,
        "skipped_old": 0,
    }
    items = _sort_items(items)
    processed = 0
    limit = max_items if source.max_items is None else source.max_items
    for item in items:
        if limit > 0 and processed >= limit:
            break
        url = item.get("url") or ""
        if not url:
            continue
        item_id = item.get("item_id") or item_id_for_url(url)
        if item_id in known_ids:
            stats["existing"] += 1
            processed += 1
            continue
        if item.get("paid"):
            # Archive metadata marks members-only posts; skip before fetching
            # and record them with the existing skipped_paid counter.
            stats["skipped_paid"] += 1
            processed += 1
            continue
        listing_date = item.get("published_at")
        if cutoff and listing_date and listing_date < cutoff:
            stats["skipped_old"] += 1
            processed += 1
            continue
        try:
            if source.type == "telegram":
                text = str(item.get("text") or "")
                title = str(item.get("title") or "")
                published_at = item.get("published_at")
            else:
                page = _article_page(url, source, fetcher)
                if is_paywalled(page):
                    stats["skipped_paid"] += 1
                    processed += 1
                    continue
                article = extract_article(page, url)
                text = str(article.get("text") or "")
                title = str(article.get("title") or item.get("title") or "")
                published_at = article.get("published_at") or item.get("published_at")
        except FetchError as exc:
            stats["errors"] += 1
            stats.setdefault("error_details", []).append(f"{url}: {exc}")
            processed += 1
            continue
        if not text or len(text) < 40:
            stats["errors"] += 1
            processed += 1
            continue
        if cutoff and published_at and published_at < cutoff:
            stats["skipped_old"] += 1
            processed += 1
            continue
        row = _row(
            channel=channel,
            source=source,
            item={**item, "item_id": item_id},
            title=title,
            published_at=published_at,
            url=url,
            text=text,
            fetched_at=fetched_at,
        )
        save_item(data_dir, {k: row.get(k) for k in BLOG_FIELDS})
        known_ids.add(item_id)
        stats["stored"] += 1
        processed += 1
    return stats


def run_fetch(
    *,
    sources_file: str | Path = "data/youtube/sources.yaml",
    data_dir: str | Path = "data",
    channel_spec: str = "all",
    max_items: int = 10,
    include_candidates: bool = False,
    fetcher=None,
    now: str | None = None,
    months: int = 0,
) -> dict:
    """Fetch all free public sources; record paid/login/blocked sources as skipped."""
    data_dir = Path(data_dir)
    fetched_at = now or utcnow_iso()
    cutoff: str | None = None
    if months and int(months) > 0:
        moment = parse_utc(fetched_at)
        if moment is not None:
            cutoff = to_utc_iso(months_ago(moment, int(months)))
    if fetcher is None:
        fetcher = PoliteFetcher(data_dir / "blog" / "_cache")
    channels = select_channels(
        load_extra_sources(load_sources(sources_file)),
        channel_spec,
        include_candidates=include_candidates,
    )
    known_ids = index_ids(data_dir)
    skipped: list[dict] = []
    per_channel: dict[str, dict] = {}
    totals = {"stored": 0, "existing": 0, "errors": 0, "skipped_paid": 0, "skipped_old": 0, "sources_fetched": 0, "sources_skipped": 0}

    for channel in channels:
        entry = {
            "name": channel.name,
            "channel_id": channel.channel_id,
            "slug": channel.slug,
            "sources": [],
        }
        for source in channel.sources:
            reason = _skip_reason(source)
            if reason is not None:
                record = {
                    "channel_id": channel.channel_id,
                    "channel_name": channel.name,
                    "channel_slug": channel.slug,
                    "type": source.type,
                    "base_url": source.base_url,
                    "free": source.free,
                    "match": source.match,
                    "reason": reason,
                }
                skipped.append(record)
                entry["sources"].append({"type": source.type, "base_url": source.base_url, "skipped": reason})
                totals["sources_skipped"] += 1
                continue
            try:
                stats = fetch_source(
                    channel,
                    source,
                    fetcher,
                    max_items=max_items,
                    data_dir=data_dir,
                    known_ids=known_ids,
                    fetched_at=fetched_at,
                    cutoff=cutoff,
                )
            except FetchError as exc:
                reason = f"fetch failed: {exc}"
                record = {
                    "channel_id": channel.channel_id,
                    "channel_name": channel.name,
                    "channel_slug": channel.slug,
                    "type": source.type,
                    "base_url": source.base_url,
                    "free": source.free,
                    "match": source.match,
                    "reason": reason,
                }
                skipped.append(record)
                entry["sources"].append({"type": source.type, "base_url": source.base_url, "skipped": reason})
                totals["sources_skipped"] += 1
                continue
            entry["sources"].append(stats)
            totals["stored"] += stats["stored"]
            totals["existing"] += stats["existing"]
            totals["errors"] += stats["errors"]
            totals["skipped_paid"] += stats.get("skipped_paid", 0)
            totals["skipped_old"] += stats.get("skipped_old", 0)
            totals["sources_fetched"] += 1
        per_channel[channel.slug] = entry

    manifest_path = data_dir / "blog" / "manifest.json"
    is_all = not channel_spec or str(channel_spec).strip().casefold() in ("", "all")
    if not is_all and manifest_path.is_file():
        try:
            previous = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = {}
        if isinstance(previous, dict):
            prev_channels = previous.get("channels")
            if isinstance(prev_channels, dict):
                merged_channels = dict(prev_channels)
                merged_channels.update(per_channel)
                per_channel = merged_channels
            prev_skipped = previous.get("skipped")
            if isinstance(prev_skipped, list):
                selected_ids = {ch.channel_id for ch in channels}
                merged_skipped = [
                    row
                    for row in prev_skipped
                    if not isinstance(row, dict) or row.get("channel_id") not in selected_ids
                ]
                merged_skipped.extend(skipped)
                skipped = merged_skipped
            totals = {
                "stored": 0,
                "existing": 0,
                "errors": 0,
                "skipped_paid": 0,
                "skipped_old": 0,
                "sources_fetched": 0,
                "sources_skipped": 0,
            }
            for channel_entry in per_channel.values():
                for source_entry in channel_entry.get("sources") or []:
                    if "skipped" in source_entry:
                        totals["sources_skipped"] += 1
                        continue
                    totals["sources_fetched"] += 1
                    totals["stored"] += int(source_entry.get("stored", 0))
                    totals["existing"] += int(source_entry.get("existing", 0))
                    totals["errors"] += int(source_entry.get("errors", 0))
                    totals["skipped_paid"] += int(source_entry.get("skipped_paid", 0))
                    totals["skipped_old"] += int(source_entry.get("skipped_old", 0))

    summary = {
        "updated_at": fetched_at,
        "totals": totals,
        "channels": per_channel,
        "skipped": skipped,
        "last_run": {
            "at": fetched_at,
            "channel": channel_spec,
            "max_items": max_items,
            "include_candidates": include_candidates,
            "months": months,
        },
    }
    atomic_write_json(data_dir / "blog" / "skipped.json", {"updated_at": fetched_at, "skipped": skipped})
    atomic_write_json(manifest_path, summary)
    return summary
