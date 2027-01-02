"""YouTube channel RSS feeds: fetch and parse the latest 15 uploads (free, no key)."""

from __future__ import annotations

import os
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

from .constants import (
    DESCRIPTION_MAX_CHARS,
    MIHOMO_PROXY_ENV,
    RSS_RETRIES,
    RSS_TIMEOUT_SECONDS,
    USER_AGENT,
    YOUTUBE_RSS_URL,
    YOUTUBE_WATCH_URL,
)
from .util import to_utc_iso, truncate_description

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def _channel_id_from_url(url: str | None) -> str | None:
    if not url:
        return None
    marker = "/channel/"
    if marker in url:
        tail = url.split(marker, 1)[1]
        cid = tail.split("/", 1)[0].split("?", 1)[0].strip()
        return cid or None
    return None


def parse_rss(xml_text: str | bytes, fallback_channel_id: str | None = None) -> list[dict]:
    """Parse a YouTube Atom feed into a list of video metadata rows (newest first).

    YouTube's feed-level <yt:channelId> drops the leading "C" of channel ids, so the
    entry-level <yt:channelId> (or the registry id) is used instead.
    """
    if isinstance(xml_text, bytes):
        xml_text = xml_text.decode("utf-8", errors="replace")
    xml_text = xml_text.lstrip("\ufeff").strip()
    if not xml_text:
        return []
    root = ET.fromstring(xml_text)

    feed_title = (root.findtext("a:title", default="", namespaces=NS) or "").strip()
    alternate = root.find("a:link[@rel='alternate']", NS)
    feed_channel_id = _channel_id_from_url(alternate.get("href") if alternate is not None else None)

    rows: list[dict] = []
    seen: set[str] = set()
    for entry in root.findall("a:entry", NS):
        video_id = (entry.findtext("yt:videoId", default="", namespaces=NS) or "").strip()
        if not video_id or video_id in seen:
            continue
        seen.add(video_id)
        channel_id = (
            (entry.findtext("yt:channelId", default="", namespaces=NS) or "").strip()
            or fallback_channel_id
            or feed_channel_id
            or ""
        )
        title = (
            entry.findtext("a:title", default="", namespaces=NS)
            or entry.findtext("media:group/media:title", default="", namespaces=NS)
            or ""
        ).strip()
        published = entry.findtext("a:published", default="", namespaces=NS) or ""
        author_el = entry.find("a:author/a:name", NS)
        channel_name = (author_el.text if author_el is not None and author_el.text else feed_title).strip()
        link_el = entry.find("a:link[@rel='alternate']", NS)
        url = (link_el.get("href") if link_el is not None else None) or YOUTUBE_WATCH_URL.format(video_id=video_id)
        description_raw = entry.findtext("media:group/media:description", default="", namespaces=NS) or ""
        stats = entry.find("media:group/media:community/media:statistics", NS)
        views: int | None = None
        if stats is not None and stats.get("views"):
            try:
                views = int(stats.get("views", ""))
            except ValueError:
                views = None
        rows.append(
            {
                "video_id": video_id,
                "channel_id": channel_id,
                "channel_name": channel_name,
                "title": title,
                "published_at": to_utc_iso(published),
                "url": url,
                "description": truncate_description(description_raw, DESCRIPTION_MAX_CHARS),
                "views": views,
            }
        )
    return rows


def _rss_urlopen(req: urllib.request.Request, *, timeout: float):
    """Open the RSS request through the free mihomo proxy when the workflow provides one."""
    proxy = os.environ.get(MIHOMO_PROXY_ENV, "").strip().split(",", 1)[0].strip()
    if not proxy:
        return urllib.request.urlopen(req, timeout=timeout)
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": proxy, "https": proxy})
    )
    return opener.open(req, timeout=timeout)


def fetch_rss_xml(
    channel_id: str,
    *,
    timeout: float = RSS_TIMEOUT_SECONDS,
    retries: int = RSS_RETRIES,
    backoff: float = 3.0,
) -> str:
    """Download the RSS feed for one channel. Retries transient HTTP/network errors."""
    url = YOUTUBE_RSS_URL.format(channel_id=channel_id)
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/atom+xml, application/xml, text/xml, */*"})
            with _rss_urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            last_error = exc
            # 404/410 will not get better with retries.
            if exc.code in (400, 401, 403, 404, 410):
                break
        except Exception as exc:  # noqa: BLE001 - network errors are retried
            last_error = exc
        if attempt < retries:
            time.sleep(backoff * (2**attempt))
    raise RuntimeError(f"RSS fetch failed for {channel_id}: {last_error}")


def fetch_channel_rss(channel_id: str, **kwargs: Any) -> list[dict]:
    """Fetch and parse the RSS feed for one channel."""
    return parse_rss(fetch_rss_xml(channel_id, **kwargs), fallback_channel_id=channel_id)
