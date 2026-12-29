"""Creator discovery parsers: YouTube search/channel pages, RSS, blogs and X links.

This module only uses plain HTML and public RSS (no Apify, no Supadata, no keys).
The owner's browser reads X; this module only collects X links from creator bios.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from datetime import date, datetime, timezone
from typing import Any, Callable, Iterable

from .rss import parse_rss
from .util import parse_utc

HONEST_USER_AGENT = "youtube-credibility-bot/1.0 (+https://github.com/halloall/youtube-trading-credibility)"

YOUTUBE_CHANNEL_SEARCH_URL = "https://www.youtube.com/results?search_query={query}&sp=EgIQAg%253D%253D"
YOUTUBE_VIDEO_SEARCH_URL = "https://www.youtube.com/results?search_query={query}"
YOUTUBE_CHANNEL_URL = "https://www.youtube.com/channel/{channel_id}"
YOUTUBE_RSS_FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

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
