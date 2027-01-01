"""Extract articles, feeds, HTML indexes, sitemaps and Telegram previews."""

from __future__ import annotations

import html as html_lib
import json
import re
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

from lxml import html as lxml_html

from youtube.util import to_utc_iso

# Boilerplate lines that are not main article text.
_BOILERPLATE = re.compile(
    r"(?i)^(subscribe|sign up|sign in|log in|share this|follow us|related|read more|"
    r"cookie|we use cookies|all rights reserved|copyright|advertisement|"
    r"关注我们|订阅|扫码|加微信|免责声明|风险提示|分享到|上一篇|下一篇)"
)

_DROP_TAGS = (
    "script", "style", "noscript", "nav", "header", "footer", "aside", "form",
    "iframe", "svg", "button", "select", "input", "textarea", "canvas",
)


def _clean_ws(text: str) -> str:
    text = unicodedata.normalize("NFC", text or "")
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _meta(tree, **attrs) -> str:
    """Find a meta tag by property/name and return content."""
    for key, value in attrs.items():
        attr = {"property" if key == "property" else "name": value}
        for el in tree.xpath("//meta"):
            if el.get("property") == value or el.get("name") == value:
                content = (el.get("content") or "").strip()
                if content:
                    return content
    return ""


def _json_ld_date(tree) -> str | None:
    for el in tree.xpath('//script[@type="application/ld+json"]'):
        raw = el.text or ""
        m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', raw)
        if m:
            return m.group(1)
    return None


def extract_published_date(tree) -> str | None:
    candidates: list[str] = []
    for value in (
        _meta(tree, property="article:published_time"),
        _meta(tree, property="og:published_time"),
        _meta(tree, name="date"),
        _meta(tree, name="pubdate"),
        _meta(tree, name="publish-date"),
        _meta(tree, name="DC.date.issued"),
    ):
        if value:
            candidates.append(value)
    for el in tree.xpath("//time[@datetime]"):
        candidates.append(el.get("datetime") or "")
    for el in tree.xpath('//*[@itemprop="datePublished"]'):
        candidates.append(el.get("content") or el.get("datetime") or (el.text_content() or ""))
    ld = _json_ld_date(tree)
    if ld:
        candidates.append(ld)
    for value in candidates:
        iso = _parse_date(value)
        if iso:
            return iso
    return None


def _parse_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    iso = to_utc_iso(value)
    if iso:
        return iso
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%Y年%m月%d日",
        "%d %B %Y",
        "%B %d, %Y",
    ):
        try:
            dt = datetime.strptime(value[: len("2026-12-29 12:00:00")], fmt)
            return to_utc_iso(dt.replace(tzinfo=timezone.utc))
        except ValueError:
            continue
    # Fall back to the first YYYY-MM-DD we can find.
    m = re.search(r"(20\d{2})[-/年](\d{1,2})[-/月](\d{1,2})", value)
    if m:
        try:
            dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc)
            return to_utc_iso(dt)
        except ValueError:
            return None
    return None


def _title(tree) -> str:
    for value in (
        _meta(tree, property="og:title"),
        _meta(tree, name="twitter:title"),
    ):
        if value:
            return _clean_ws(value)
    h1 = tree.xpath("//h1")
    if h1:
        text = _clean_ws(h1[0].text_content())
        if text:
            return text
    title_el = tree.xpath("//title")
    if title_el:
        return _clean_ws(title_el[0].text_content())
    return ""


def _link_density(el) -> float:
    total = len(_clean_ws(el.text_content()))
    if total == 0:
        return 0.0
    link_text = sum(len(_clean_ws(a.text_content())) for a in el.xpath(".//a"))
    return min(1.0, link_text / total)


def _score_container(el) -> float:
    paragraphs = el.xpath(".//p")
    text_len = sum(len(_clean_ws(p.text_content())) for p in paragraphs)
    heading_len = sum(len(_clean_ws(h.text_content())) for h in el.xpath(".//h2|.//h3"))
    if text_len == 0:
        text_len = len(_clean_ws(el.text_content()))
    density = _link_density(el)
    return (text_len + 0.5 * heading_len) * (1.0 - 0.85 * density) + 25 * len(paragraphs)


def _main_container(tree):
    selectors = [
        '//*[@itemprop="articleBody"]',
        '//*[contains(@class, "mt-rich-text-display-container")]',
        "//article",
        "//main",
        '//*[contains(concat(" ", normalize-space(@class), " "), " itemFullText ")]',
        '//*[contains(@class, "entry-content")]',
        '//*[contains(@class, "post-content")]',
        '//*[contains(@class, "article-content")]',
        '//*[contains(@class, "article-body")]',
        '//*[contains(@class, "articleBody")]',
        '//*[contains(@class, "post-body")]',
        '//*[contains(@class, "content-body")]',
        '//div[contains(@class, "content")]',
        '//section[contains(@class, "content")]',
    ]
    candidates = []
    for sel in selectors:
        for el in tree.xpath(sel):
            if el not in candidates:
                candidates.append(el)
    if not candidates:
        body = tree.xpath("//body")
        return body[0] if body else tree
    best = max(candidates, key=_score_container)
    if _score_container(best) < 120:
        body = tree.xpath("//body")
        return body[0] if body else tree
    return best


def _blocks_to_text(container) -> str:
    blocks: list[str] = []
    seen: set[str] = set()
    # Slate rich-text editors (e.g. 美投 /tofu transcripts) store paragraphs as
    # divs/h1s marked data-slate-node="element" with spans inside, not <p> tags.
    slate_nodes = [
        node
        for node in container.xpath('.//*[@data-slate-node="element"]')
        if not node.xpath('ancestor::*[@data-slate-node="element"]')
    ]
    nodes = slate_nodes or container.xpath(".//h2|.//h3|.//h4|.//p|.//li|.//blockquote")
    if not nodes:
        nodes = [container]
    for node in nodes:
        # Skip <li> that wraps <p> children (already captured by the <p>).
        if node.tag == "li" and node.xpath(".//p"):
            continue
        text = _blocks_text(node)
        if not text:
            continue
        if len(text) < 2:
            continue
        if _BOILERPLATE.search(text):
            continue
        # Drop tiny link-only fragments (menus, "Read more", tag links).
        if len(text) < 80 and _link_density(node) > 0.6:
            continue
        if text in seen:
            continue
        seen.add(text)
        blocks.append(text)
    return "\n\n".join(blocks).strip()


def _blocks_text(node) -> str:
    if node.tag in ("p", "li", "blockquote", "h2", "h3", "h4"):
        raw = lxml_html.tostring(node, encoding="unicode", method="html")
        raw = re.sub(r"(?i)<br\s*/?>", "\n", raw)
        raw = re.sub(r"(?s)<[^>]+>", "", raw)
        return _clean_ws(html_lib.unescape(raw))
    return _clean_ws(node.text_content())


def is_paywalled(html_text: str) -> bool:
    """True when page metadata marks the post as paid/subscriber-only."""
    if not html_text:
        return False
    return bool(
        re.search(
            r'"isAccessibleForFree"\s*:\s*false\b|'
            r'"audience"\s*:\s*"only_paid"|'
            r'<meta[^>]+(?:name|property)=["\'](?:article:content_tier|content_tier)["\'][^>]*'
            r'content=["\'](?:locked|paid)["\']',
            html_text,
            re.I,
        )
    )


def _find_dict_key(obj, key: str):
    if isinstance(obj, dict):
        if isinstance(obj.get(key), dict):
            return obj[key]
        for value in obj.values():
            found = _find_dict_key(value, key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = _find_dict_key(value, key)
            if found is not None:
                return found
    return None


def _extract_tradingview_idea(html_text: str, url: str) -> dict | None:
    """Read the clean idea text from TradingView's embedded ssrIdeaData JSON."""
    if "tradingview.com/chart/" not in (url or "").lower():
        return None
    try:
        tree = lxml_html.fromstring(html_text)
    except (ValueError, lxml_html.etree.ParserError):
        return None
    idea = None
    for script in tree.xpath("//script"):
        raw = script.text or ""
        if "ssrIdeaData" not in raw:
            continue
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            continue
        found = _find_dict_key(data, "ssrIdeaData")
        if found is not None:
            idea = found
            break
    if not isinstance(idea, dict):
        return None
    text = _clean_ws(str(idea.get("description") or ""))
    if not text:
        return None
    title = _clean_ws(str(idea.get("name") or "")) or _title(tree)
    published_at = _parse_date(str(idea.get("created_at") or "")) or extract_published_date(tree)
    return {
        "title": title,
        "published_at": published_at,
        "url": url,
        "text": text,
        "char_count": len(text),
    }


def extract_article(html_text: str, url: str = "") -> dict:
    """Readability-style main text extraction: title, date, URL and clean text."""
    if not html_text or not html_text.strip():
        return {"title": "", "published_at": None, "url": url, "text": "", "char_count": 0}
    tradingview = _extract_tradingview_idea(html_text, url)
    if tradingview is not None:
        return tradingview
    try:
        tree = lxml_html.fromstring(html_text)
    except (ValueError, lxml_html.etree.ParserError):
        return {"title": "", "published_at": None, "url": url, "text": "", "char_count": 0}
    title = _title(tree)
    published_at = extract_published_date(tree)
    for tag in _DROP_TAGS:
        for el in tree.xpath(f"//{tag}"):
            el.drop_tree()
    for comment in tree.xpath("//comment()"):
        parent = comment.getparent()
        if parent is not None:
            parent.remove(comment)
    container = _main_container(tree)
    text = _blocks_to_text(container)
    if len(text) < 80:
        body = tree.xpath("//body")
        if body:
            fallback = _clean_ws(body[0].text_content())
            if len(fallback) > len(text):
                text = fallback
    return {
        "title": title,
        "published_at": published_at,
        "url": url,
        "text": text,
        "char_count": len(text),
    }


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(el, names: tuple[str, ...]) -> str:
    for child in el:
        if _local(child.tag) in names:
            if child.text and child.text.strip():
                return child.text.strip()
            # Atom <link href="..."/>
            href = child.get("href")
            if href:
                return href.strip()
    return ""


def parse_feed(xml_text: str, base_url: str = "") -> list[dict]:
    """Parse RSS 2.0 or Atom into [{title, url, published_at}]."""
    if not xml_text:
        return []
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", xml_text)
    try:
        root = ET.fromstring(cleaned.encode("utf-8"))
    except ET.ParseError:
        # Try to start at the first RSS/feed tag.
        m = re.search(r"<(rss|feed)\b", cleaned)
        if not m:
            return []
        try:
            root = ET.fromstring(cleaned[m.start():].encode("utf-8"))
        except ET.ParseError:
            return []
    items: list[dict] = []
    for el in root.iter():
        if _local(el.tag) not in ("item", "entry"):
            continue
        title = _clean_ws(_child_text(el, ("title",)))
        link = _child_text(el, ("link",))
        if not link:
            for child in el:
                if _local(child.tag) == "link" and child.get("rel", "alternate") == "alternate":
                    link = (child.get("href") or "").strip()
                    break
        if not link:
            guid = _child_text(el, ("guid", "id"))
            if guid.startswith("http"):
                link = guid
        date_raw = _child_text(el, ("pubdate", "published", "updated", "date"))
        published_at = _parse_feed_date(date_raw)
        if not link:
            continue
        url = urllib.parse.urljoin(base_url, link)
        items.append({"title": title, "url": url, "published_at": published_at})
    return items


def _parse_feed_date(value: str) -> str | None:
    if not value:
        return None
    value = value.strip()
    iso = to_utc_iso(value) if "T" in value else None
    if iso:
        return iso
    # RFC 822: "Mon, 28 Dec 2026 16:00:00 +0000"
    from email.utils import parsedate_to_datetime

    try:
        dt = parsedate_to_datetime(value)
        if dt is not None:
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return to_utc_iso(dt.astimezone(timezone.utc))
    except (TypeError, ValueError, IndexError):
        pass
    return _parse_date(value)


def _same_host(url: str, base_url: str) -> bool:
    if not base_url:
        return True
    a = (urllib.parse.urlsplit(url).hostname or "").lower()
    b = (urllib.parse.urlsplit(base_url).hostname or "").lower()
    a = a[4:] if a.startswith("www.") else a
    b = b[4:] if b.startswith("www.") else b
    return a == b


def _looks_like_index(url: str) -> bool:
    path = urllib.parse.urlsplit(url).path.lower().rstrip("/")
    if not path:
        return True
    bad_endings = (
        "/blog", "/articles", "/news", "/analysis", "/category", "/tag", "/author",
        "/feed", "/rss", "/about", "/contact", "/login", "/register", "/privacy",
        "/terms", "/wp-admin", "/wp-login.php",
    )
    if any(path.endswith(b) or f"{b}/" == path + "/" for b in bad_endings):
        return True
    if "/category/" in path or "/tag/" in path or "/author/" in path or "/page/" in path:
        return True
    return False


def parse_html_index(
    html_text: str,
    base_url: str,
    link_pattern: str | None = None,
    link_xpath: str | None = None,
) -> list[dict]:
    """Find article links on an HTML index page, in page order (deduped)."""
    if not html_text:
        return []
    try:
        tree = lxml_html.fromstring(html_text)
    except (ValueError, lxml_html.etree.ParserError):
        return []
    found: list[dict] = []
    seen: set[str] = set()
    pattern = re.compile(link_pattern) if link_pattern else None
    anchors = tree.xpath(link_xpath) if link_xpath else tree.xpath("//a[@href]")
    for a in anchors:
        if a.tag != "a":
            continue
        href = (a.get("href") or "").strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        url = urllib.parse.urljoin(base_url, href)
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https"):
            continue
        url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))
        if not _same_host(url, base_url):
            continue
        if pattern is not None:
            if not pattern.search(url) and not pattern.search(href):
                continue
        else:
            path = urllib.parse.urlsplit(url).path.lower()
            if not any(seg in path for seg in ("/blog/", "/analysis/", "/articles/", "/article/", "/post/", "/news/")):
                continue
            if _looks_like_index(url):
                continue
        if url in seen or url.rstrip("/") == base_url.rstrip("/"):
            continue
        seen.add(url)
        title = _clean_ws(a.text_content())
        found.append({"title": title, "url": url, "published_at": None})
    return found


def parse_sitemap(xml_text: str, base_url: str = "", link_pattern: str | None = None) -> list[dict]:
    """Parse a <urlset> or <sitemapindex> sitemap into [{title, url, published_at}]."""
    if not xml_text:
        return []
    cleaned = re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f]",
        "",
        xml_text.lstrip("\ufeff \t\r\n"),
    )
    try:
        root = ET.fromstring(cleaned.encode("utf-8"))
    except ET.ParseError:
        return []
    pattern = re.compile(link_pattern) if link_pattern else None
    items: list[dict] = []
    for el in root.iter():
        if _local(el.tag) != "url":
            continue
        loc = ""
        lastmod = ""
        for child in el:
            if _local(child.tag) == "loc":
                loc = (child.text or "").strip()
            elif _local(child.tag) == "lastmod":
                lastmod = (child.text or "").strip()
        if not loc:
            continue
        if pattern is not None and not pattern.search(loc):
            continue
        items.append({"title": "", "url": loc, "published_at": _parse_date(lastmod)})
    return items


def parse_telegram_preview(html_text: str, channel: str) -> list[dict]:
    """Parse t.me/s/<channel> public preview messages into post rows."""
    if not html_text:
        return []
    try:
        tree = lxml_html.fromstring(html_text)
    except (ValueError, lxml_html.etree.ParserError):
        return []
    channel = channel.strip().lstrip("@")
    items: list[dict] = []
    seen: set[str] = set()
    for wrap in tree.xpath('//div[contains(@class, "tgme_widget_message")]'):
        post_attr = wrap.get("data-post")
        if not post_attr or "/" not in post_attr:
            continue
        if post_attr in seen:
            continue
        text_nodes = wrap.xpath('.//*[contains(@class, "tgme_widget_message_text")]')
        if not text_nodes:
            continue
        node = text_nodes[0]
        raw = lxml_html.tostring(node, encoding="unicode", method="html")
        raw = re.sub(r"(?i)<br\s*/?>", "\n", raw)
        raw = re.sub(r"(?s)<[^>]+>", "", raw)
        text = _clean_ws(html_lib.unescape(raw))
        # Skip short link-only posts (e.g. a bare youtu.be link with no text).
        if len(text) < 40:
            continue
        time_nodes = wrap.xpath(".//time[@datetime]")
        published_at = to_utc_iso(time_nodes[0].get("datetime")) if time_nodes else None
        post_id = post_attr.split("/", 1)[1]
        url = f"https://t.me/{channel}/{post_id}"
        seen.add(post_attr)
        title = next((line.strip() for line in text.splitlines() if line.strip()), text)[:120]
        items.append(
            {
                "title": title,
                "url": url,
                "published_at": published_at,
                "text": text,
                "item_id": f"{channel}_{post_id}",
            }
        )
    return items
