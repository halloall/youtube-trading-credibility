"""Creator discovery parsers: YouTube search/channel pages, RSS, blogs and X links.

This module only uses plain HTML and public RSS (no Apify, no Supadata, no keys).
The owner's browser reads X; this module only collects X links from creator bios.
"""

from __future__ import annotations

import html as html_lib
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from typing import Any, Callable, Iterable

from .rss import parse_rss
from .util import parse_utc

HONEST_USER_AGENT = "youtube-credibility-bot/1.0 (+https://github.com/halloall/youtube-trading-credibility)"

# YouTube robots.txt disallows /results and /feeds/videos.xml for bots. Discovery only uses
# allowed pages: channel home, /videos, watch pages (related recommendations),
# per-channel /search (not /results) and free blog/Substack feeds (robots-checked).
YOUTUBE_CHANNEL_SEARCH_URL = "https://www.youtube.com/channel/{channel_id}/search?query={query}"
YOUTUBE_CHANNEL_VIDEOS_URL = "https://www.youtube.com/channel/{channel_id}/videos"
YOUTUBE_WATCH_URL = "https://www.youtube.com/watch?v={video_id}"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/{channel_id}"
# Kept for older report files; these paths are robots-disallowed and not fetched.
YOUTUBE_RSS_FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
YOUTUBE_RESULTS_URL = "https://www.youtube.com/results?search_query={query}"

# Search/match terms in English and Chinese for rule-based trading content.
DISCOVERY_TERMS: tuple[str, ...] = (
    "trading strategy rules",
    "trading strategy backtest",
    "entry and exit rules trading",
    "moving average cross strategy",
    "RSI trading strategy",
    "breakout trading strategy",
    "opening range breakout",
    "monthly seasonality stocks",
    "stock picking rules",
    "swing trading strategy",
    "day trading strategy",
    "交易规则 入场 止损",
    "策略 回测",
    "均线 金叉 死叉 策略",
    "RSI 指标 策略",
    "突破 策略 回测",
    "开盘区间 突破",
    "月度季节性 策略",
    "选股 规则",
    "美股 交易策略",
    "量化交易 策略",
)

# Entry phrases for the cheap rule signal (title or description of a recent upload).
ENTRY_PHRASES: tuple[str, ...] = (
    "buy when",
    "sell when",
    "buy at",
    "sell at",
    "buy signal",
    "sell signal",
    "entry",
    "enter long",
    "enter short",
    "long setup",
    "short setup",
    "stop loss",
    "take profit",
    "price target",
    "target price",
    "breakout",
    "breakdown",
    "backtest",
    "买入",
    "卖出",
    "入场",
    "进场",
    "做多",
    "做空",
    "止损",
    "止盈",
    "目标价",
    "突破",
    "回调",
    "抄底",
    "逃顶",
    "金叉",
    "死叉",
    "均线",
    "回测",
)

_VIDEO_WORDS = r"videos?|vidéos?|vídeos?|视频|視頻|影片|動画|ビデオ"
_SUB_WORDS = r"subscribers?|abonnés?|abonnenten?|suscriptores?|订阅者|訂閱者|粉丝|粉絲"
_VIDEO_COUNT_RE = re.compile(
    rf"([\d][\d\s.,]*\s*(?:[kKmMbB]|thousand|mille|万|萬|千)?)\s*(?:个|個|本|条|條)?\s*(?:{_VIDEO_WORDS})",
    re.I,
)
_SUB_COUNT_RE = re.compile(
    rf"([\d][\d\s.,]*\s*(?:[kKmMbB]|thousand|mille|万|萬|千)?)\s*(?:{_SUB_WORDS})",
    re.I,
)
_URL_RE = re.compile(r"https?://[^\s<>\"'\]\[)]+", re.I)
_SOCIAL_HOSTS = (
    "youtube.com",
    "youtu.be",
    "ytimg.com",
    "google.com",
    "gstatic.com",
    "facebook.com",
    "instagram.com",
    "tiktok.com",
    "x.com",
    "twitter.com",
    "discord.gg",
    "discord.com",
    "twitch.tv",
    "linkedin.com",
    "telegram.me",
)
_X_HOSTS = ("x.com", "twitter.com")


# --------------------------------------------------------------------------- JSON in HTML pages


def extract_json_variable(html_text: str, variable: str) -> dict | None:
    """Read ``var <variable> = {...};`` from a YouTube HTML page (brace-balanced JSON)."""
    if not html_text:
        return None
    marker = f"var {variable}"
    index = html_text.find(marker)
    if index < 0:
        marker = f'window["{variable}"]'
        index = html_text.find(marker)
    if index < 0:
        return None
    brace = html_text.find("{", index)
    if brace < 0:
        return None
    try:
        value, _end = json.JSONDecoder().raw_decode(html_text[brace:])
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _walk(obj: Any, key: str) -> Iterable[dict]:
    if isinstance(obj, dict):
        value = obj.get(key)
        if isinstance(value, dict):
            yield value
        for item in obj.values():
            yield from _walk(item, key)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk(item, key)


def _text(value: Any) -> str:
    """Read simpleText / runs / content text from a YouTube renderer field."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return " ".join(part for part in (_text(v) for v in value) if part).strip()
    if isinstance(value, dict):
        if isinstance(value.get("simpleText"), str):
            return value["simpleText"].strip()
        if isinstance(value.get("content"), str):
            return value["content"].strip()
        if isinstance(value.get("runs"), list):
            return "".join(str(run.get("text") or "") for run in value["runs"] if isinstance(run, dict)).strip()
        if isinstance(value.get("accessibility"), dict):
            return _text(value["accessibility"])
        if isinstance(value.get("accessibilityData"), dict):
            return str(value["accessibilityData"].get("label") or "").strip()
    return ""


def _browse_endpoint(renderer: dict) -> tuple[str, str]:
    """Return (channel_id, handle_or_url) from a renderer navigation endpoint."""
    endpoint = renderer.get("navigationEndpoint")
    if not isinstance(endpoint, dict):
        endpoint = renderer.get("channelNavigationEndpoint")
    if not isinstance(endpoint, dict):
        runs = renderer.get("runs")
        if isinstance(runs, list) and runs and isinstance(runs[0], dict):
            endpoint = runs[0].get("navigationEndpoint")
    if not isinstance(endpoint, dict):
        endpoint = {}
    browse = endpoint.get("browseEndpoint") if isinstance(endpoint.get("browseEndpoint"), dict) else {}
    channel_id = str(renderer.get("channelId") or browse.get("browseId") or "").strip()
    canonical = str(browse.get("canonicalBaseUrl") or "").strip()
    if not canonical:
        meta = ((endpoint.get("commandMetadata") or {}).get("webCommandMetadata") or {}) if isinstance(endpoint, dict) else {}
        canonical = str(meta.get("url") or "").strip()
    if canonical.startswith("/@"):
        handle = canonical.split("/", 2)[1] if len(canonical.split("/")) > 1 else canonical
    elif canonical.startswith("@"):
        handle = canonical
    else:
        handle = ""
    return channel_id, handle


def _runs_text(value: Any) -> str:
    if isinstance(value, dict):
        return _text(value)
    return _text(value)


# --------------------------------------------------------------------------- rough counts


def parse_rough_count(text: str) -> int | None:
    """Turn '396', '1.2K', '1,2 k', '1 234' into a rough integer."""
    raw = str(text or "").strip()
    if not raw:
        return None
    match = re.search(r"(\d[\d\s.,]*)\s*(thousand|mille|万|萬|千|[kKmMbB])?", raw)
    if not match:
        return None
    number = match.group(1).strip()
    suffix = (match.group(2) or "").strip().lower()
    multiplier = 1
    if suffix in ("k", "thousand", "mille", "千"):
        multiplier = 1_000
    elif suffix in ("m", "million"):
        multiplier = 1_000_000
    elif suffix in ("b", "billion"):
        multiplier = 1_000_000_000
    elif suffix in ("万", "萬"):
        multiplier = 10_000
    # Decide decimal separator: a single '.' or ',' followed by 1-2 digits is a decimal.
    cleaned = number.replace("\u202f", "").replace("\xa0", "").replace(" ", "")
    if "," in cleaned and "." in cleaned:
        decimal_sep = "." if cleaned.rfind(".") > cleaned.rfind(",") else ","
        thousands_sep = "," if decimal_sep == "." else "."
        cleaned = cleaned.replace(thousands_sep, "").replace(decimal_sep, ".")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts[-1]) in (1, 2):
            cleaned = cleaned.replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif cleaned.count(".") > 1:
        cleaned = cleaned.replace(".", "")
    try:
        value = float(cleaned)
    except ValueError:
        return None
    return int(round(value * multiplier))


def _counts_from_texts(texts: Iterable[str]) -> tuple[int | None, int | None]:
    uploads: int | None = None
    subscribers: int | None = None
    for text in texts:
        if not text:
            continue
        if uploads is None:
            match = _VIDEO_COUNT_RE.search(text)
            if match:
                uploads = parse_rough_count(match.group(1))
        if subscribers is None:
            match = _SUB_COUNT_RE.search(text)
            if match:
                subscribers = parse_rough_count(match.group(1))
    return uploads, subscribers


# --------------------------------------------------------------------------- YouTube parsers


def parse_channel_search(html_text: str) -> list[dict]:
    """Channel search results (`/results?...&sp=...` channel filter)."""
    data = extract_json_variable(html_text, "ytInitialData")
    if not data:
        return []
    results: list[dict] = []
    seen: set[str] = set()
    for index, renderer in enumerate(_walk(data, "channelRenderer")):
        channel_id, handle = _browse_endpoint(renderer)
        if not channel_id or channel_id in seen:
            continue
        seen.add(channel_id)
        name = _text(renderer.get("title"))
        description = _runs_text(renderer.get("descriptionSnippet"))
        count_texts = [
            _text(renderer.get("videoCountText")),
            _text(renderer.get("subscriberCountText")),
            _text(renderer.get("descriptionSnippet")),
        ]
        uploads, subscribers = _counts_from_texts(count_texts)
        handle_text = _text(renderer.get("subscriberCountText"))
        if not handle and handle_text.startswith("@"):
            handle = handle_text.split()[0]
        results.append(
            {
                "channel_id": channel_id,
                "name": name or handle or channel_id,
                "handle": handle,
                "link": YOUTUBE_CHANNEL_URL.format(channel_id=channel_id),
                "description": description,
                "upload_count": uploads,
                "subscribers": subscribers,
                "position": index + 1,
            }
        )
    return results


def parse_video_search(html_text: str) -> list[dict]:
    """Top video search results; each row carries its channel (a candidate source)."""
    data = extract_json_variable(html_text, "ytInitialData")
    if not data:
        return []
    results: list[dict] = []
    seen: set[str] = set()
    for index, renderer in enumerate(_walk(data, "videoRenderer")):
        video_id = str(renderer.get("videoId") or "").strip()
        if not video_id or video_id in seen:
            continue
        seen.add(video_id)
        channel_id, handle = _browse_endpoint(renderer.get("ownerText") or renderer.get("longBylineText") or {})
        channel_name = _runs_text(renderer.get("ownerText") or renderer.get("longBylineText"))
        snippets = renderer.get("detailedMetadataSnippets") or []
        description = ""
        if isinstance(snippets, list) and snippets:
            first = snippets[0] if isinstance(snippets[0], dict) else {}
            description = _runs_text(first.get("snippetText"))
        results.append(
            {
                "video_id": video_id,
                "title": _text(renderer.get("title")),
                "link": f"https://www.youtube.com/watch?v={video_id}",
                "channel_id": channel_id,
                "channel_name": channel_name,
                "channel_handle": handle,
                "channel_link": YOUTUBE_CHANNEL_URL.format(channel_id=channel_id) if channel_id else "",
                "published_text": _text(renderer.get("publishedTimeText")),
                "length_text": _text(renderer.get("lengthText")),
                "description": description,
                "position": index + 1,
            }
        )
    return results


def parse_channel_page(html_text: str) -> dict:
    """Channel home page: name, description, upload count, related channels and bio links."""
    data = extract_json_variable(html_text, "ytInitialData")
    if not data:
        return {"name": "", "description": "", "upload_count": None, "related": [], "links": [], "handle": ""}
    meta = ((data.get("metadata") or {}).get("channelMetadataRenderer") or {}) if isinstance(data.get("metadata"), dict) else {}
    name = str(meta.get("title") or "").strip()
    description = str(meta.get("description") or "").strip()
    channel_id = str(meta.get("externalId") or "").strip()
    vanity = str(meta.get("vanityChannelUrl") or "").strip()
    handle = ""
    parsed = urllib.parse.urlsplit(vanity)
    if parsed.path.startswith("/@"):
        handle = parsed.path.split("/", 2)[1]
    # Counts appear in header metadata accessibility labels and content rows.
    header = data.get("header")
    header_text = json.dumps(header, ensure_ascii=False)
    labels = [
        _text({"simpleText": m.group(1)})
        for m in re.finditer(r'"accessibilityLabel"\s*:\s*"([^"]+)"', header_text)
    ]
    contents = [
        m.group(1)
        for m in re.finditer(r'"content"\s*:\s*"([^"]{1,80})"', header_text)
    ]
    uploads, subscribers = _counts_from_texts([*labels, *contents])
    related: list[dict] = []
    seen: set[str] = set()
    for renderer_key in ("gridChannelRenderer", "channelRenderer"):
        for renderer in _walk(data, renderer_key):
            rel_id, rel_handle = _browse_endpoint(renderer)
            if not rel_id or rel_id == channel_id or rel_id in seen:
                continue
            seen.add(rel_id)
            rel_uploads, _rel_subs = _counts_from_texts(
                [
                    _text(renderer.get("videoCountText")),
                    _text(renderer.get("subscriberCountText")),
                ]
            )
            related.append(
                {
                    "channel_id": rel_id,
                    "name": _text(renderer.get("title")) or rel_handle or rel_id,
                    "handle": rel_handle,
                    "link": YOUTUBE_CHANNEL_URL.format(channel_id=rel_id),
                    "upload_count": rel_uploads,
                }
            )
    links = extract_links(description)
    for url in _x_links_in_html(html_text):
        if url not in links:
            links.append(url)
    return {
        "name": name,
        "channel_id": channel_id,
        "handle": handle,
        "description": description,
        "upload_count": uploads,
        "subscribers": subscribers,
        "related": related,
        "links": links,
    }


def extract_links(text: str) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()
    for match in _URL_RE.finditer(str(text or "")):
        url = match.group(0).rstrip(".,;:!?)\"'")
        if url not in seen:
            seen.add(url)
            links.append(url)
    return links


_X_RESERVED = {
    "i", "intent", "share", "home", "search", "explore", "login", "signup",
    "settings", "messages", "notifications", "hashtag", "account", "privacy", "tos",
}


def _x_links_in_html(html_text: str) -> list[str]:
    """X/Twitter profile links in page text (creator bios and descriptions), not YouTube UI links."""
    found: list[str] = []
    seen: set[str] = set()
    for match in re.finditer(r"https?://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,30})", str(html_text or "")):
        handle = match.group(1)
        if handle.lower() in _X_RESERVED or handle.lower() in seen:
            continue
        seen.add(handle.lower())
        found.append(match.group(0).replace("http://", "https://"))
    return found


def parse_watch_captions(html_text: str) -> bool | None:
    """True/False when the watch page exposes caption tracks; None when login/bot blocked."""
    player = extract_json_variable(html_text, "ytInitialPlayerResponse")
    if not player:
        return None
    status = ((player.get("playabilityStatus") or {}).get("status") or "").upper()
    if status and status != "OK":
        return None
    tracklist = ((player.get("captions") or {}).get("playerCaptionsTracklistRenderer") or {})
    tracks = tracklist.get("captionTracks") if isinstance(tracklist, dict) else None
    if isinstance(tracks, list):
        return len(tracks) > 0
    details = player.get("videoDetails") or {}
    if isinstance(details, dict) and details.get("videoId"):
        return False
    return None


# --------------------------------------------------------------------------- videos / watch / channel search


def _iter_renderers(html_text: str, key: str) -> Iterable[dict]:
    """Yield brace-balanced JSON objects for repeated `"<key>": {` blocks in a page."""
    marker = f'"{key}":'
    index = 0
    decoder = json.JSONDecoder()
    while True:
        found = html_text.find(marker, index)
        if found < 0:
            return
        brace = html_text.find("{", found + len(marker))
        if brace < 0:
            return
        try:
            value, end = decoder.raw_decode(html_text[brace:])
        except ValueError:
            index = brace + 1
            continue
        index = brace + end
        if isinstance(value, dict):
            yield value


def _find_key(obj: Any, key: str) -> Any:
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for value in obj.values():
            found = _find_key(value, key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_key(item, key)
            if found is not None:
                return found
    return None


_REL_AGE_RE = re.compile(
    r"(\d+)\s*(second|minute|hour|day|week|month|year)s?\s+ago|"
    r"(\d+)\s*(秒|分钟|分钟|小时|天|周|个月|月|年)前",
    re.I,
)
_AGE_DAYS = {
    "second": 1 / 86400,
    "minute": 1 / 1440,
    "hour": 1 / 24,
    "day": 1,
    "week": 7,
    "month": 30.44,
    "year": 365.25,
    "秒": 1 / 86400,
    "分钟": 1 / 1440,
    "小时": 1 / 24,
    "天": 1,
    "周": 7,
    "个月": 30.44,
    "月": 30.44,
    "年": 365.25,
}


def parse_relative_age_days(text: str) -> float | None:
    """Parse '3d ago', '2mo ago', '1年前' and similar YouTube age labels."""
    raw = str(text or "").strip()
    if not raw:
        return None
    compact = raw.lower()
    match = re.search(r"(\d+)\s*([smhdw])\s*ago\b", compact)
    if match:
        unit = {"s": 1 / 86400, "m": 1 / 1440, "h": 1 / 24, "d": 1, "w": 7}[match.group(2)]
        return int(match.group(1)) * unit
    match = re.search(r"(\d+)\s*(mo|yr|y)\s*ago\b", compact)
    if match:
        unit = 30.44 if match.group(2) == "mo" else 365.25
        return int(match.group(1)) * unit
    match = _REL_AGE_RE.search(raw)
    if not match:
        return None
    if match.group(1):
        return int(match.group(1)) * _AGE_DAYS.get(match.group(2).lower(), 0)
    return int(match.group(3)) * _AGE_DAYS.get(match.group(4), 0)


def parse_channel_videos(html_text: str) -> list[dict]:
    """Recent uploads from a channel /videos page: video_id, title, age text, views."""
    rows: list[dict] = []
    seen: set[str] = set()
    for renderer in _iter_renderers(html_text, "lockupViewModel"):
        blob = json.dumps(renderer, ensure_ascii=False)
        vid = re.search(r"i\.ytimg\.com/vi/([A-Za-z0-9_-]{11})", blob)
        if not vid:
            continue
        video_id = vid.group(1)
        if video_id in seen:
            continue
        meta = _find_key(renderer, "lockupMetadataViewModel") or {}
        title = _text(meta.get("title")) if isinstance(meta, dict) else ""
        if not title and isinstance(meta, dict):
            title = _text(meta.get("title")) if isinstance(meta.get("title"), str) else ""
        if not title:
            title_obj = meta.get("title") if isinstance(meta, dict) else None
            if isinstance(title_obj, dict):
                title = str(title_obj.get("content") or "").strip()
        texts: list[str] = []
        meta_block = _find_key(meta, "contentMetadataViewModel") or {}
        for row in (meta_block.get("metadataRows") if isinstance(meta_block, dict) else []) or []:
            for part in (row.get("metadataParts") if isinstance(row, dict) else []) or []:
                value = part.get("text") if isinstance(part, dict) else None
                content = value.get("content") if isinstance(value, dict) else value
                if content:
                    texts.append(str(content))
        age_text = next(
            (
                t
                for t in texts
                if parse_relative_age_days(t) is not None
                or any(word in t.lower() for word in ("ago", "premiere", "upcoming", "scheduled", "streamed"))
                or any(word in t for word in ("前", "首播", "直播", "预定"))
            ),
            "",
        )
        views_text = next((t for t in texts if re.fullmatch(r"[\d.,]+\s*[KMB]?", t)), "")
        seen.add(video_id)
        rows.append(
            {
                "video_id": video_id,
                "title": title,
                "url": YOUTUBE_WATCH_URL.format(video_id=video_id),
                "age_text": age_text,
                "age_days": parse_relative_age_days(age_text),
                "views_text": views_text,
                "upcoming": any(word in age_text.lower() for word in ("premiere", "upcoming", "scheduled"))
                or any(word in age_text for word in ("首播", "预定")),
            }
        )
    return rows


def parse_watch_related(html_text: str) -> list[dict]:
    """Related channels from watch-page recommendation cards (allowed by robots.txt)."""
    found: list[dict] = []
    seen: set[str] = set()
    for renderer in _iter_renderers(html_text, "lockupViewModel"):
        browse = None
        for candidate in _walk(renderer, "browseEndpoint"):
            if str(candidate.get("browseId") or "").startswith("UC"):
                browse = candidate
                break
        if not browse:
            continue
        channel_id = str(browse.get("browseId") or "").strip()
        if not channel_id or channel_id in seen:
            continue
        canonical = str(browse.get("canonicalBaseUrl") or "").strip()
        handle = canonical.split("/", 2)[1] if canonical.startswith("/@") else ""
        name = ""
        blob = json.dumps(renderer, ensure_ascii=False)
        label = re.search(r'"a11yLabel"\s*:\s*"Go to channel ([^"]+)"', blob)
        if label:
            name = label.group(1).strip()
        meta = _find_key(renderer, "lockupMetadataViewModel") or {}
        video_title = ""
        if isinstance(meta, dict):
            title_obj = meta.get("title")
            if isinstance(title_obj, dict):
                video_title = str(title_obj.get("content") or "").strip()
        seen.add(channel_id)
        found.append(
            {
                "channel_id": channel_id,
                "name": name or handle or channel_id,
                "handle": handle,
                "link": YOUTUBE_CHANNEL_URL.format(channel_id=channel_id),
                "video_title": video_title,
            }
        )
    return found


def parse_channel_search_videos(html_text: str) -> list[dict]:
    """Videos returned by a per-channel /search?query= page (not /results)."""
    data = extract_json_variable(html_text, "ytInitialData")
    if not data:
        return []
    rows: list[dict] = []
    seen: set[str] = set()
    for renderer in _walk(data, "videoRenderer"):
        video_id = str(renderer.get("videoId") or "").strip()
        if not video_id or video_id in seen:
            continue
        seen.add(video_id)
        snippets = renderer.get("detailedMetadataSnippets") or []
        description = ""
        if isinstance(snippets, list) and snippets and isinstance(snippets[0], dict):
            description = _runs_text(snippets[0].get("snippetText"))
        rows.append(
            {
                "video_id": video_id,
                "title": _text(renderer.get("title")),
                "description": description,
                "published_text": _text(renderer.get("publishedTimeText")),
                "url": YOUTUBE_WATCH_URL.format(video_id=video_id),
            }
        )
    return rows


# --------------------------------------------------------------------------- feed excerpts / rule evidence


def _feed_local(tag: str) -> str:
    return str(tag).rsplit("}", 1)[-1].lower()


def _strip_html(text: str) -> str:
    cleaned = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", str(text or ""))
    cleaned = re.sub(r"(?s)<[^>]+>", " ", cleaned)
    return re.sub(r"\s+", " ", html_lib.unescape(cleaned)).strip()


def parse_feed_items(xml_text: str, base_url: str = "") -> list[dict]:
    """RSS/Atom items with a short excerpt (description/summary/content) for evidence."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(xml_text or ""))
    try:
        root = ET.fromstring(cleaned.encode("utf-8"))
    except ET.ParseError:
        match = re.search(r"<(rss|feed)\b", cleaned)
        if not match:
            return []
        try:
            root = ET.fromstring(cleaned[match.start():].encode("utf-8"))
        except ET.ParseError:
            return []
    items: list[dict] = []
    for el in root.iter():
        if _feed_local(el.tag) not in ("item", "entry"):
            continue
        title = ""
        link = ""
        date_raw = ""
        excerpt = ""
        for child in el:
            tag = _feed_local(child.tag)
            if tag == "title" and not title:
                title = _strip_html(child.text or "")
            elif tag == "link":
                href = (child.get("href") or "").strip()
                if href or (child.text or "").strip():
                    link = href or (child.text or "").strip()
            elif tag in ("pubdate", "published", "updated", "date") and not date_raw:
                date_raw = (child.text or "").strip()
            elif tag in ("description", "summary", "content", "encoded") and len(excerpt) < 400:
                candidate = _strip_html("".join(child.itertext()) or child.text or "")
                if len(candidate) > len(excerpt):
                    excerpt = candidate[:800]
        if not link and el.get("id", "").startswith("http"):
            link = el.get("id", "")
        if not link:
            continue
        url = urllib.parse.urljoin(base_url, link)
        from .util import to_utc_iso

        published = to_utc_iso(date_raw) if date_raw and "T" in date_raw else None
        items.append({"title": title, "url": url, "published_at": published, "excerpt": excerpt})
    return items


_ASSET_RE = re.compile(
    r"(?i)(?:"
    r"\b(?:SPY|QQQ|IWM|DIA|NDX|VIX|BTC(?:-USD)?|ETH(?:-USD)?|SOL(?:-USD)?|XAUUSD|GLD|USO|TLT|AAPL|TSLA|NVDA|MSFT|AMZN|GOOGL?|META|AMD|COIN|MSTR|EURUSD|USDJPY|DXY|ES|NQ|YM|GC|CL)\b|"
    r"S&?P\s*500|Nasdaq(?:\s*100)?|Dow Jones|Russell\s*2000|Bitcoin|Ethereum|gold|silver|crude oil|\boil\b|"
    r"treasur(?:y|ies)|\bbonds?\b|forex|\bUS stocks?\b|\bstocks?\b|\bETFs?\b|equit(?:y|ies)|futures|"
    r"标普|纳斯达克|纳指|道琼斯|道指|罗素|比特币|以太坊|黄金|白银|原油|美债|美元|美股|港股|A股|恒指|恒生|日经|外汇|期货|个股|股票|商品|"
    r"加密货币|币圈|指数)"
)
_TIMEFRAME_RE = re.compile(
    r"(?i)(?:"
    r"\b\d+\s*-?\s*(?:m|min|mins|minute|minutes|h|hr|hrs|hour|hours)\b|"
    r"\b(?:1m|5m|15m|30m|1h|4h|1d|1w|m15|h1|h4|d1|w1|daily|weekly|monthly|intraday|swing(?: trading)?|position trading|day trading|short[- ]term|long[- ]term|overnight|seasonality)\b|"
    r"分钟|小时|日线|周线|月线|日K|周K|月K|短线|波段|日内|长线|中线|隔夜|季节性|月度|每月|每天|每周)"
)
_ENTRY_RE = re.compile(
    r"(?i)(?:"
    r"buy when|sell when|buy at|sell at|buy signal|sell signal|enter long|enter short|entry (?:rule|signal|trigger|price|level|condition)|"
    r"entry when|enter when|when .{0,40}(?:crosses?|breaks?|closes? (?:above|below)|reaches)|"
    r"cross(?:es)? (?:above|below)|breaks? (?:above|below)|breakout (?:strategy|setup|entry|system|rule|trading)|breakdown (?:strategy|setup)|opening range|long setup|short setup|"
    r"going long|going short|buy on|sell on|pullback buy|RSI (?:below|above|under|over|[<>])|moving average cross|\bma cross\b|"
    r"(?:golden|death) cross (?:strategy|signal|setup)|买入信号|卖出信号|买入条件|卖出条件|入场信号|入场条件|买入时机|买点|卖点|入场|进场|做多|做空|开多|开空|"
    r"(?:金叉|死叉)(?:策略|信号|买入|卖出|战法|系统)|突破策略|突破买入|突破进场|回踩买入|回调买入|建仓|加仓|抄底信号)"
)
_EXIT_RE = re.compile(
    r"(?i)(?:"
    r"stop[- ]?loss|stop at|stop is|stop below|stop above|stops? out|trailing stop|take[- ]?profit|profit target|盈亏比|"
    r"exit (?:rule|when|at|signal|condition|strategy)|exit when|sell when|sell at|close (?:the )?position|close when|hold \d+ (?:days|bars|weeks)|"
    r"止损|止盈|出场|离场|平仓|减仓|清仓|止盈位|止损位|保本|跟踪止损|移动止损|持有\d+|卖出条件|退出条件)"
)


_RULE_CONTEXT_RE = re.compile(
    r"(?i)(?:strateg\w*|\brules?\b|\bsetups?\b|\bsystems?\b|\bmodels?\b|backtest|\bentry\b|\bexit\b|stop[- ]?loss|"
    r"\bsignals?\b|how (?:to|i|we)|\bguide\b|\bmethod\b|\bconditions?\b|\bplan\b|"
    r"策略|系統|系统|規則|规则|條件|条件|教學|教学|回测|回測|復盤|复盘|方法|战法|戰法|步驟|步骤|技巧|教程|法)"
)


def _quote_around(text: str, match: re.Match, limit: int = 220) -> str:
    start = max(0, match.start() - 80)
    end = min(len(text), match.end() + 110)
    quote = text[start:end].strip()
    if len(quote) > limit:
        quote = quote[: limit - 1].rstrip() + "…"
    return quote


def screen_rule_evidence(
    *,
    description: str = "",
    channel_url: str = "",
    videos: Iterable[dict] = (),
    blog_items: Iterable[dict] = (),
) -> dict:
    """Score free text for asset, timeframe, entry and exit/stop (0..4) with quotes and links."""
    sources: list[dict] = []
    if description:
        sources.append({"text": description, "url": channel_url, "source": "channel_description", "title": "channel description"})
    for video in videos or []:
        title = str(video.get("title") or "").strip()
        text = " ".join(part for part in (title, str(video.get("description") or "").strip()) if part)
        if text:
            sources.append(
                {
                    "text": text,
                    "url": video.get("url") or (YOUTUBE_WATCH_URL.format(video_id=video["video_id"]) if video.get("video_id") else channel_url),
                    "source": "video_title",
                    "title": title or "recent video",
                    "date": video.get("published_text") or video.get("age_text") or "",
                }
            )
    for item in blog_items or []:
        title = str(item.get("title") or "").strip()
        excerpt = str(item.get("excerpt") or "").strip()
        text = " ".join(part for part in (title, excerpt) if part)
        if text:
            sources.append(
                {
                    "text": text,
                    "url": item.get("url") or "",
                    "source": "blog_post",
                    "title": title or "blog post",
                    "date": item.get("published_at") or "",
                }
            )
    checks = (("asset", _ASSET_RE), ("timeframe", _TIMEFRAME_RE), ("entry", _ENTRY_RE), ("exit_or_stop", _EXIT_RE))
    evidence: list[dict] = []
    components: dict[str, bool] = {}
    for component, pattern in checks:
        hit = None
        for source in sources:
            if component != "asset" and not _RULE_CONTEXT_RE.search(source["text"]):
                continue
            match = pattern.search(source["text"])
            if match:
                in_title = bool(pattern.search(source["title"]) or "")
                hit = {
                    "component": component,
                    "quote": _quote_around(source["text"], match),
                    "url": source["url"],
                    "source": source["source"] if in_title or source["source"] == "channel_description" else "video_description",
                    "title": source["title"],
                }
                if source.get("date"):
                    hit["date"] = source["date"]
                break
        components[component] = bool(hit)
        if hit:
            evidence.append(hit)
    return {"rule_score": len(evidence), "rule_evidence": evidence, "rule_components": components}


# --------------------------------------------------------------------------- RSS / language / rule signal

_TRADITIONAL_CHARS = set("財富鏈投資網與這個們為說時會後學點買賣漲跌線圖進場選單發現節目錄製開關閉")
_SIMPLIFIED_CHARS = set("财富链投资网与这个们为说时会后学点买卖涨跌线图进场选单发现节目录制开关闭")


def detect_language(*texts: str) -> str:
    """Rough language tag from recent titles/descriptions: en, zh-Hans, zh-Hant, ja or other."""
    blob = " ".join(str(t or "") for t in texts)
    if not blob.strip():
        return "other"
    if any("\u3040" <= ch <= "\u30ff" for ch in blob):
        return "ja"
    cjk = sum(1 for ch in blob if "\u4e00" <= ch <= "\u9fff")
    latin = sum(1 for ch in blob if ch.isascii() and ch.isalpha())
    if cjk == 0:
        return "en" if latin > 0 else "other"
    if latin > cjk * 4:
        return "en"
    traditional = sum(1 for ch in blob if ch in _TRADITIONAL_CHARS)
    simplified = sum(1 for ch in blob if ch in _SIMPLIFIED_CHARS)
    if traditional > simplified:
        return "zh-Hant"
    return "zh-Hans"


def find_rule_signal(videos: Iterable[dict]) -> dict:
    """Cheap rule signal: an entry phrase in a recent title or description."""
    for video in videos:
        blob = f"{video.get('title') or ''}\n{video.get('description') or ''}".lower()
        for phrase in ENTRY_PHRASES:
            if phrase.lower() in blob:
                return {
                    "exists": True,
                    "phrase": phrase,
                    "title": str(video.get("title") or ""),
                }
    return {"exists": False, "phrase": None, "title": None}


def analyze_feed(rows: list[dict], *, channel_name: str = "", now: datetime | None = None) -> dict:
    """Last upload, language and rule signal from RSS rows (newest first)."""
    dates = [parse_utc(str(row.get("published_at") or "")) for row in rows]
    dates = [moment for moment in dates if moment is not None]
    last_upload = max(dates).astimezone(timezone.utc).strftime("%Y-%m-%d") if dates else None
    recent = rows[:10]
    language = detect_language(channel_name, *[str(row.get("title") or "") for row in recent[:5]])
    signal = find_rule_signal(recent)
    return {"last_upload": last_upload, "language": language, "rule_signal": signal["exists"], **{
        "rule_phrase": signal["phrase"],
        "rule_signal_title": signal["title"],
    }}


def parse_channel_rss(xml_text: str, channel_id: str | None = None) -> list[dict]:
    return parse_rss(xml_text, fallback_channel_id=channel_id)


# --------------------------------------------------------------------------- blogs / Substacks


def _baseline_url(url: str) -> urllib.parse.SplitResult:
    return urllib.parse.urlsplit(url)


def written_source_candidates(links: Iterable[str], handle: str = "") -> list[str]:
    """Feed URLs worth probing for written versions (Substack first, then /feed, /rss)."""
    urls: list[str] = []
    seen: set[str] = set()

    def add(url: str) -> None:
        if url and url not in seen:
            seen.add(url)
            urls.append(url)

    for link in links or []:
        parts = _baseline_url(str(link))
        host = (parts.hostname or "").lower()
        if not host:
            continue
        if any(host == x or host.endswith("." + x) for x in _SOCIAL_HOSTS):
            continue
        scheme = parts.scheme or "https"
        if host.endswith("substack.com"):
            add(f"https://{host}/feed")
            continue
        if host.startswith("www."):
            root_host = host
        else:
            root_host = host
        add(f"{scheme}://{root_host}/feed")
        add(f"{scheme}://{root_host}/rss")
        add(f"{scheme}://{root_host}/feed.xml")
    clean_handle = re.sub(r"[^a-z0-9-]", "", str(handle or "").lower().lstrip("@"))
    if clean_handle and len(clean_handle) >= 4:
        add(f"https://{clean_handle}.substack.com/feed")
    return urls


def discover_written_sources(
    links: Iterable[str],
    *,
    handle: str = "",
    fetcher: Any,
    parse_feed_fn: Callable[[str, str], list[dict]] | None = None,
    max_probes: int = 6,
) -> dict:
    """Probe public feed URLs for a new channel (same free sources as the blog pass).

    ``fetcher`` needs a ``fetch(url)`` method that raises on failure (PoliteFetcher).
    Returns found sources plus counts; paid/login sources are never fetched here.
    """
    if parse_feed_fn is None:
        from blog.extract import parse_feed as parse_feed_fn  # type: ignore[no-redef]
    candidates = written_source_candidates(links, handle)[: max(0, int(max_probes))]
    found: list[dict] = []
    probes = 0
    errors = 0
    for url in candidates:
        probes += 1
        try:
            text = fetcher.fetch(url)
        except Exception:  # noqa: BLE001 - blocked/missing feed is a normal discovery result
            errors += 1
            continue
        head = str(text or "").lstrip()[:200].lower()
        if "<rss" not in head and "<feed" not in head and "<?xml" not in head:
            continue
        items = parse_feed_fn(text, url) or []
        if not items:
            continue
        dates = [item.get("published_at") for item in items if item.get("published_at")]
        found.append(
            {
                "type": "rss",
                "base_url": url,
                "free": "free",
                "fetchable": True,
                "posts_seen": len(items),
                "latest_post_at": max(dates) if dates else None,
                "latest_post_title": items[0].get("title") or "",
                "note": "Public RSS/Substack feed found from the channel bio links.",
            }
        )
    return {"sources": found, "probes": probes, "errors": errors, "candidates": candidates}


def x_accounts_from_links(name: str, links: Iterable[str], *, source: str = "") -> list[dict]:
    """X/Twitter accounts worth a look in the owner's browser (never fetched here)."""
    accounts: list[dict] = []
    seen: set[str] = set()
    for link in links or []:
        parts = urllib.parse.urlsplit(str(link))
        host = (parts.hostname or "").lower()
        host = host[4:] if host.startswith("www.") else host
        if host not in _X_HOSTS:
            continue
        handle = (parts.path or "").strip("/").split("/")[0]
        if not handle or handle.lower() in seen or handle.lower() in _X_RESERVED:
            continue
        seen.add(handle.lower())
        accounts.append(
            {
                "creator": name,
                "handle": f"@{handle}",
                "link": f"https://x.com/{handle}",
                "source": source or "bio_link",
                "note": "Check in the owner's browser; the cloud runner cannot read X.",
            }
        )
    return accounts


# --------------------------------------------------------------------------- ranking


def _date_of(value: str | None) -> date | None:
    if not value:
        return None
    moment = parse_utc(str(value))
    return moment.date() if moment is not None else None


def score_candidate(candidate: dict, *, today: date | None = None) -> int:
    """Rank signal: cheap rule phrase, recent uploads, size, captions, language, written source."""
    today = today or datetime.now(timezone.utc).date()
    score = 0
    if candidate.get("rule_signal"):
        score += 35
    if candidate.get("rule_score") is not None:
        score += int(candidate.get("rule_score") or 0) * 10
    last = _date_of(candidate.get("last_upload"))
    if last is not None:
        days = (today - last).days
        if 0 <= days <= 60:
            score += 30
        elif 0 <= days <= 180:
            score += 18
        elif 0 <= days <= 365:
            score += 8
        elif days > 365:
            score -= 10
    uploads = candidate.get("upload_count")
    if isinstance(uploads, (int, float)):
        if 50 <= uploads <= 800:
            score += 12
        elif 20 <= uploads < 50 or 800 < uploads <= 1500:
            score += 8
        elif uploads >= 5:
            score += 4
    captions = candidate.get("captions")
    if captions is True:
        score += 10
    elif captions is None:
        score += 3
    else:
        score -= 5
    if candidate.get("lang") in ("en", "zh-Hans", "zh-Hant"):
        score += 6
    written = candidate.get("written_sources") or candidate.get("blog") or []
    if written:
        score += 12
    source = str(candidate.get("source") or "")
    if source.startswith("related"):
        score += 8
    elif source.startswith("youtube_channel_search"):
        score += 6
    elif source.startswith("youtube_video_search"):
        score += 4
    elif source.startswith("blog"):
        score += 5
    hits = int(candidate.get("search_hits") or 0)
    if hits > 1:
        score += min(10, hits - 1)
    if candidate.get("x_accounts"):
        score += 2
    return score


def rank_candidates(candidates: Iterable[dict], *, today: date | None = None) -> list[dict]:
    ranked: list[dict] = []
    for candidate in candidates:
        row = dict(candidate)
        row["score"] = score_candidate(row, today=today)
        ranked.append(row)
    ranked.sort(key=lambda row: (-int(row.get("score") or 0), str(row.get("name") or "").casefold()))
    for index, row in enumerate(ranked, start=1):
        row["rank"] = index
    return ranked


def candidate_yaml_entry(candidate: dict, *, discovered_at: str | None = None) -> dict:
    """Compact candidates.yaml row with the required fields and a source field."""
    entry: dict[str, Any] = {
        "name": candidate.get("name") or "",
        "id": candidate.get("channel_id") or candidate.get("id") or "",
        "handle": candidate.get("handle") or "",
        "link": candidate.get("link") or "",
        "lang": candidate.get("lang") or "",
        "kind": candidate.get("kind") or "",
        "upload_count": candidate.get("upload_count"),
        "last_upload": candidate.get("last_upload"),
        "captions": candidate.get("captions"),
        "rule_signal": bool(candidate.get("rule_signal")),
        "rule_phrase": candidate.get("rule_phrase"),
        "score": candidate.get("score"),
        "source": candidate.get("source") or "",
    }
    if candidate.get("related_to"):
        entry["related_to"] = candidate["related_to"]
    if candidate.get("written_sources"):
        entry["written_sources"] = [
            {
                "type": src.get("type"),
                "url": src.get("base_url") or src.get("url"),
                "free": src.get("free"),
                "posts_seen": src.get("posts_seen"),
            }
            for src in candidate["written_sources"]
        ]
    if candidate.get("x_accounts"):
        entry["x_accounts"] = [acc.get("link") for acc in candidate["x_accounts"] if acc.get("link")]
    if candidate.get("search_terms"):
        entry["search_terms"] = list(candidate["search_terms"])[:3]
    if candidate.get("rule_score") is not None:
        entry["rule_score"] = int(candidate.get("rule_score") or 0)
    if candidate.get("rule_evidence") is not None:
        entry["rule_evidence"] = list(candidate.get("rule_evidence") or [])
    if candidate.get("last_checked"):
        entry["last_checked"] = candidate["last_checked"]
    if candidate.get("videos_last_12mo") is not None:
        entry["videos_last_12mo"] = candidate["videos_last_12mo"]
    if discovered_at:
        entry["discovered_at"] = discovered_at
    return entry


def merge_candidate_rows(
    existing_candidates: Iterable[dict],
    new_candidates: Iterable[dict],
    *,
    known_ids: Iterable[str] = (),
    known_names: Iterable[str] = (),
) -> tuple[list[dict], list[dict]]:
    """Append new candidates to the existing list, skipping tracked/known ids and names.

    Never promotes a channel into channels.yaml; this only writes candidates.
    """
    rows = [dict(row) for row in existing_candidates if isinstance(row, dict)]
    skip_ids = {str(row.get("id") or "").strip() for row in rows if row.get("id")}
    skip_ids.update(str(item or "").strip() for item in known_ids if item)
    skip_names = {str(row.get("name") or "").strip().casefold() for row in rows if row.get("name")}
    skip_names.update(str(item or "").strip().casefold() for item in known_names if item)
    added: list[dict] = []
    for candidate in new_candidates:
        entry = dict(candidate)
        cid = str(entry.get("id") or "").strip()
        name = str(entry.get("name") or "").strip()
        if (cid and cid in skip_ids) or (name and name.casefold() in skip_names):
            continue
        rows.append(entry)
        added.append(entry)
        if cid:
            skip_ids.add(cid)
        if name:
            skip_names.add(name.casefold())
    return rows, added
