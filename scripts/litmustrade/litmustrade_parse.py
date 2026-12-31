#!/usr/bin/env python3
"""Parse litmustrade.live public free pages (index /c/ and channel /c/<slug>/).

Facts come from the page text only. A missing number stays None; it is never guessed.
"""

from __future__ import annotations

import html as html_lib
import re
from typing import Any

VERDICTS = ["Proof", "Weak edge", "Breakeven", "Didn't hold up", "Too few trades"]
TIMEFRAME_RE = re.compile(
    r"\b(daily|weekly|monthly|\d+\s?-\s?(?:minutes?|mins?|min|hours?|h|m|d)|\d+\s?(?:minutes?|mins?|min|hours?|m|h|d))\b",
    re.I,
)
YEAR_RE = re.compile(r"^\d{4}\s?[-–]\s?\d{2,4}$")
DURATION_RE = re.compile(r"^\d+\s+(?:months?|years?|weeks?)$", re.I)


def _clean(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    text = html_lib.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _dash_none(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    return None if text in {"", "—", "–", "-", "n/a", "N/A"} else text


def _norm_timeframe(token: str) -> str:
    t = re.sub(r"\s+", "", token.lower())
    for word, short in (("minutes", "m"), ("minute", "m"), ("mins", "m"), ("min", "m"), ("hours", "h"), ("hour", "h")):
        t = t.replace(word, short)
    return re.sub(r"(\d)-", r"\1", t)


def _num(text: str | None) -> int | None:
    if not text:
        return None
    m = re.search(r"-?\d[\d,]*", text.replace("−", "-"))
    if not m:
        return None
    return int(m.group(0).replace(",", ""))


def _pct(text: str | None) -> float | None:
    if not text:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    return float(m.group(1)) if m else None


def index_slugs(page_html: str) -> list[str]:
    """Return the channel slugs in the order of the /c/ page."""
    return [row["slug"] for row in parse_index(page_html)]


def parse_index(page_html: str) -> list[dict[str, Any]]:
    """Parse /c/ into one row per channel, with the verdict from its h2 section."""
    rows: list[dict[str, Any]] = []
    # Split on the section headings: <h2 id="proof"><span class="hpill">Proof</span> ...
    parts = re.split(r'<h2 id="[^"]+"><span class="hpill">([^<]+)</span>', page_html)
    if len(parts) < 3:
        raise ValueError("index page: no verdict sections found")
    for i in range(1, len(parts), 2):
        verdict = html_lib.unescape(parts[i]).strip()
        body = parts[i + 1]
        for inner in re.findall(r'<li data-q="(.*?)">(.*?)</li>', body, re.S):
            query, li = inner
            m = re.search(r'<b>(.*?)</b>', li, re.S)
            href = re.search(r'(?:data-h|href)="([^"]+)"', li)
            if not m or not href:
                continue
            slug = href.group(1).strip("/").split("/")[-1]
            hs = re.search(r'<span class="hs">(.*?)</span>\s*(?:<small>|<i|<span class="sep")', li, re.S)
            if not hs:
                hs = re.search(r'<span class="hs">(.*?)</span>', li, re.S)
            label = ""
            if hs:
                label = _clean(hs.group(1)).lstrip("·").strip()
            small = re.search(r"<small>(.*?)</small>", li, re.S)
            small_text = _clean(small.group(1)) if small else ""
            trades = wins = r_mult = None
            shared_note = None
            for part in [p.strip() for p in small_text.split("·") if p.strip()]:
                if part.lower().endswith("trades"):
                    trades = _num(part)
                elif part.lower().endswith("wins"):
                    wins = _pct(part)
                elif part.startswith(("+", "−", "-")) and part.endswith("R"):
                    r_mult = part.replace("−", "-")
                elif "shared" in part.lower():
                    shared_note = part
            rows.append(
                {
                    "channel_name": _clean(m.group(1)),
                    "slug": slug,
                    "overall_verdict": verdict,
                    "strategy_label": label,
                    "index_trades": trades,
                    "index_wins_pct": wins,
                    "index_r": r_mult,
                    "shared_test_note": shared_note,
                    "search_query": html_lib.unescape(query),
                }
            )
    return rows


def _is_period(tok: str) -> bool:
    if YEAR_RE.match(tok) or DURATION_RE.match(tok):
        return True
    if re.fullmatch(r"(?:19|20)\d{2}", tok):
        return True
    return bool(re.fullmatch(r"(?:[A-Z][a-z]{2,8}\s+)?(?:19|20)\d{2}\s*[-–]\s*(?:[A-Z][a-z]{2,8}\s+)?(?:19|20)\d{2}", tok))


def split_market(raw: str) -> tuple[str, str | None, str | None]:
    """Split a market cell like 'Nasdaq 100 (QQQ daily, 1999-2026)' into market, timeframe, years.

    'Gold (12 months)' -> ('Gold', None, '12 months'). Only stated parts are returned.
    """
    raw = _clean(raw)
    base = raw
    groups = list(re.finditer(r"\(([^()]*)\)", raw))
    inner = ""
    if groups:
        last = groups[-1]
        inner = last.group(1).strip()
        base = (raw[: last.start()] + " " + raw[last.end() :]).strip()

    timeframe = None
    m = TIMEFRAME_RE.search(base)
    if m:
        timeframe = _norm_timeframe(m.group(1))
    base = TIMEFRAME_RE.sub(" ", base)

    years_parts: list[str] = []
    if inner:
        for tok in [t.strip() for t in inner.split(",") if t.strip()]:
            tm = TIMEFRAME_RE.search(tok)
            if tm:
                timeframe = timeframe or _norm_timeframe(tm.group(1))
            leftover = TIMEFRAME_RE.sub("", tok).strip(" ,-")
            if not leftover:
                continue
            if _is_period(tok) or _is_period(leftover):
                years_parts.append(tok)
    # A period written in the market text itself, for example 'Bitcoin 2017-2026 (weekly buys)'.
    bm = re.search(r"\b((?:19|20)\d{2}\s?[-–]\s?\d{2,4})\b", base)
    if bm:
        if not years_parts:
            years_parts.append(bm.group(1))
        base = base[: bm.start()] + " " + base[bm.end() :]

    market = re.sub(r"[()+]", " ", base)
    market = re.sub(r"\s+", " ", market).strip(" ,-")
    years = ", ".join(years_parts) if years_parts else None
    return market, timeframe, years


def parse_channel(page_html: str, slug: str, index_row: dict[str, Any] | None = None) -> dict[str, Any]:
    """Parse one /c/<slug>/ page into channel facts plus its test rows."""
    out: dict[str, Any] = {
        "slug": slug,
        "channel_name": index_row["channel_name"] if index_row else None,
        "handle": None,
        "subscribers": None,
        "videos_read": None,
        "overall_verdict": None,
        "strategy_label": index_row["strategy_label"] if index_row else None,
        "claim_quote": None,
        "main_test_market": None,
        "trades": None,
        "claimed_win_rate": None,
        "measured_win_rate": None,
        "after_costs": None,
        "versions_profitable": None,
        "shared_test_note": index_row.get("shared_test_note") if index_row else None,
    }

    meta = re.search(r'<p class="meta">(.*?)</p>', page_html, re.S)
    if meta:
        meta_text = _clean(meta.group(1))
        hm = re.search(r"@(\S+)", meta_text)
        out["handle"] = hm.group(1) if hm else None
        sm = re.search(r"([\d.,]+\s?[KMB]?)\s+subscribers?", meta_text, re.I)
        out["subscribers"] = sm.group(1).replace(" ", "") if sm else None
        vm = re.search(r"(\d+\s+of\s+[\d,]+\s+videos?|\d+\s+videos?)\s+read", meta_text)
        out["videos_read"] = vm.group(1) if vm else None

    verdict = re.search(r'<div class="verdict"><span class="pill">(.*?)</span>', page_html, re.S)
    if verdict:
        out["overall_verdict"] = _clean(verdict.group(1))

    # Channel name comes from the index; fall back to the breadcrumb/JSON-LD title if absent.
    if not out["channel_name"]:
        crumb = re.search(r'<div class="mono crumb">.*?·.*?·\s*([^<]+)</div>', page_html, re.S)
        if crumb:
            out["channel_name"] = _clean(crumb.group(1))

    claim = re.search(r"<p><b>The claim:?</b>(.*?)</p>", page_html, re.S)
    if claim:
        quote = _clean(claim.group(1))
        for a, b in (("“", "”"), ('"', '"'), ("‘", "’")):
            if quote.startswith(a) and quote.endswith(b):
                quote = quote[len(a) : -len(b)].strip()
                break
        out["claim_quote"] = quote or None

    main = re.search(r"Main test:\s*(.*?)</p>", page_html, re.S)
    if main:
        main_text = _clean(main.group(1))
        main_text = re.sub(r"\.?\s*Every test is in the table below\.?\s*$", "", main_text).strip()
        out["main_test_market"] = main_text or None

    kn = re.search(r'<div class="kn">(.*?)</div><p', page_html, re.S)
    if kn:
        for block in re.findall(r"<div>(.*?)</div>", kn.group(1), re.S):
            label = _clean(re.search(r"<span>(.*?)</span>", block, re.S).group(1)) if re.search(r"<span>", block) else ""
            strong = re.search(r"<strong[^>]*>(.*?)</strong>", block, re.S)
            value = _clean(strong.group(1)) if strong else None
            small = re.search(r"<small>(.*?)</small>", block, re.S)
            small_text = _clean(small.group(1)) if small else None
            key = label.lower()
            if key == "trades":
                out["trades"] = _num(value)
            elif key == "win rate":
                out["measured_win_rate"] = _pct(value)
                if small_text:
                    out["claimed_win_rate"] = _pct(small_text)
            elif key == "after costs":
                out["after_costs"] = _dash_none(value)
            elif key == "versions profitable":
                out["versions_profitable"] = value

    tests: list[dict[str, Any]] = []
    table = None
    marker = page_html.find("Every test we ran")
    if marker != -1:
        tm = re.search(r"<table.*?</table>", page_html[marker:], re.S)
        if tm:
            table = tm.group(0)
    if table:
        headers = [_clean(h).lower() for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S)]
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.S):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
            if not cells:
                continue
            if len(cells) != len(headers):
                raise ValueError(f"{slug}: test row has {len(cells)} cells, header has {len(headers)}")
            row = {headers[i]: cells[i] for i in range(len(headers))}
            market_raw = _clean(row.get("market", ""))
            market, timeframe, years = split_market(market_raw)
            win_text = _clean(row.get("win rate", ""))
            cm = re.search(r"\(claimed\s+(\d+(?:\.\d+)?)\s*%\)", win_text)
            measured = _pct(win_text)
            tests.append(
                {
                    "channel_slug": slug,
                    "strategy": _clean(row.get("strategy", "")),
                    "claim_quote": out["claim_quote"],
                    "market": market,
                    "market_raw": market_raw,
                    "timeframe": timeframe,
                    "years": years,
                    "trades": _num(_clean(row.get("trades", ""))),
                    "claimed_win_rate": float(cm.group(1)) if cm else None,
                    "measured_win_rate": measured,
                    "after_costs": _dash_none(_clean(row.get("after costs", ""))),
                    "versions_profitable": _dash_none(_clean(row.get("versions profitable", ""))),
                    "verdict": _clean(row.get("verdict", "")) or None,
                }
            )
    out["tests"] = tests
    return out
