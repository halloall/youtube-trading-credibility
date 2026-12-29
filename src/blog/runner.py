"""Blog fetch runner: sources -> listings -> article extraction -> JSON + index."""

from __future__ import annotations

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
from .sources import BlogChannel, BlogSource, load_sources, select_channels
from .storage import BLOG_FIELDS, index_ids, item_id_for_url, save_item
from youtube.util import atomic_write_json, utcnow_iso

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
    return None


def _sort_items(items: list[dict]) -> list[dict]:
    # Newest first; undated items keep their order after dated items.
    indexed = list(enumerate(items))
    indexed.sort(key=lambda pair: (pair[1].get("published_at") or "", -pair[0]), reverse=True)
    return [item for _, item in indexed]


def _listing(source: BlogSource, fetcher, channel: BlogChannel) -> list[dict]:
    try:
        listing_html = fetcher.fetch(source.base_url)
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
        return parse_sitemap(listing_html, sitemap_url, r"/p/[^/]+$")
    if source.type == "rss":
        return parse_feed(listing_html, source.base_url)
    if source.type == "sitemap":
        return parse_sitemap(listing_html, source.base_url, source.link_pattern)
    if source.type == "html_index":
        return parse_html_index(listing_html, source.base_url, source.link_pattern)
    if source.type == "telegram":
        channel_handle = urllib.parse.urlsplit(source.base_url).path.rstrip("/").split("/")[-1]
        return parse_telegram_preview(listing_html, channel_handle)
    return []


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
        "language": channel.lang or None,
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
) -> dict:
    """Fetch one source; returns stats {stored, existing, errors, items}."""
    stats = {"type": source.type, "base_url": source.base_url, "stored": 0, "existing": 0, "errors": 0, "skipped_paid": 0}
    items = _sort_items(_listing(source, fetcher, channel))
    processed = 0
    for item in items:
        if max_items > 0 and processed >= max_items:
            break
        url = item.get("url") or ""
        if not url:
            continue
        item_id = item.get("item_id") or item_id_for_url(url)
        if item_id in known_ids:
            stats["existing"] += 1
            processed += 1
            continue
        try:
            if source.type == "telegram":
                text = str(item.get("text") or "")
                title = str(item.get("title") or "")
                published_at = item.get("published_at")
            else:
                page = fetcher.fetch(url)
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
) -> dict:
    """Fetch all free public sources; record paid/login/blocked sources as skipped."""
    data_dir = Path(data_dir)
    fetched_at = now or utcnow_iso()
    if fetcher is None:
        fetcher = PoliteFetcher(data_dir / "blog" / "_cache")
    channels = select_channels(
        load_sources(sources_file), channel_spec, include_candidates=include_candidates
    )
    known_ids = index_ids(data_dir)
    skipped: list[dict] = []
    per_channel: dict[str, dict] = {}
    totals = {"stored": 0, "existing": 0, "errors": 0, "skipped_paid": 0, "sources_fetched": 0, "sources_skipped": 0}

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
            totals["sources_fetched"] += 1
        per_channel[channel.slug] = entry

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
        },
    }
    atomic_write_json(data_dir / "blog" / "skipped.json", {"updated_at": fetched_at, "skipped": skipped})
    atomic_write_json(data_dir / "blog" / "manifest.json", summary)
    return summary
