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


_PROXY_UNSET = object()


def _rss_proxy_urls() -> list[str]:
    """Return the configured mihomo proxy URLs in order (comma-separated env value)."""
    raw = os.environ.get(MIHOMO_PROXY_ENV, "")
    urls: list[str] = []
    for item in raw.split(","):
        proxy = item.strip()
        if proxy and proxy not in urls:
            urls.append(proxy)
    return urls


def _rss_routes() -> list[tuple[str, str | None]]:
    """RSS route candidates: each configured proxy in order, then a direct attempt."""
    routes: list[tuple[str, str | None]] = [(f"proxy:{proxy}", proxy) for proxy in _rss_proxy_urls()]
    routes.append(("direct", None))
    return routes


def _rss_urlopen(
    req: urllib.request.Request,
    *,
    timeout: float,
    proxy: str | None | object = _PROXY_UNSET,
    use_proxy: bool = True,
):
    """Open the RSS request through a mihomo proxy, or directly when requested.

    With no ``proxy`` argument, the first configured mihomo proxy is used (or a
    direct open when no proxy is configured).  Pass ``use_proxy=False`` for an
    explicit direct attempt, or ``proxy=<url>`` to target one configured proxy.
    """
    if use_proxy:
        if proxy is _PROXY_UNSET:
            proxies = _rss_proxy_urls()
            proxy = proxies[0] if proxies else None
        if proxy:
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({"http": proxy, "https": proxy})
            )
            return opener.open(req, timeout=timeout)
    return urllib.request.urlopen(req, timeout=timeout)


def fetch_rss_xml(
    channel_id: str,
    *,
    timeout: float = RSS_TIMEOUT_SECONDS,
    retries: int = RSS_RETRIES,
    backoff: float = 3.0,
) -> str:
    """Download the RSS feed for one channel with proxy rotation, direct fallback and backoff.

    Each round tries every configured proxy URL in order, then a direct attempt.
    Transient HTTP/network errors are retried with exponential backoff between
    rounds; fatal HTTP 400/401/403/404/410 responses stop immediately.  If all
    routes fail the raised error names the channel, routes tried and last error.
    """
    url = YOUTUBE_RSS_URL.format(channel_id=channel_id)
    routes = _rss_routes()
    last_error: Exception | None = None
    tried: list[str] = []
    for round_index in range(retries + 1):
        fatal = False
        for label, proxy in routes:
            if label not in tried:
                tried.append(label)
            try:
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": USER_AGENT,
                        "Accept": "application/atom+xml, application/xml, text/xml, */*",
                    },
                )
                if label == "direct":
                    resp_cm = _rss_urlopen(req, timeout=timeout, use_proxy=False)
                else:
                    resp_cm = _rss_urlopen(req, timeout=timeout, proxy=proxy)
                with resp_cm as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as exc:
                last_error = exc
                # 400/401/403/404/410 responses will not get better with retries.
                if exc.code in (400, 401, 403, 404, 410):
                    fatal = True
                    break
            except Exception as exc:  # noqa: BLE001 - network errors are retried
                last_error = exc
        if fatal:
            break
        if round_index < retries:
            time.sleep(backoff * (2**round_index))
    raise RuntimeError(
        f"RSS fetch failed for {channel_id} after routes [{', '.join(tried)}]: {last_error}"
    )


def fetch_channel_rss(channel_id: str, **kwargs: Any) -> list[dict]:
    """Fetch and parse the RSS feed for one channel."""
    return parse_rss(fetch_rss_xml(channel_id, **kwargs), fallback_channel_id=channel_id)
