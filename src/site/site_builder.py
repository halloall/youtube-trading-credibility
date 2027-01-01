"""Build the static public site from generated scorecards and backtest data.

The site is generated only. Inputs are read from the repo; the output is
written to site/ and must not be edited by hand. No JavaScript framework,
external fonts, trackers or third-party assets are used.
"""

from __future__ import annotations

import csv
import hashlib
import html
import importlib.util
import json
import math
import re
import shutil
from pathlib import Path
from typing import Any

import yaml

from forward.audit import build_forward_audit
from scoring.creator_ranking import build_creator_ranking, label_agreement
from scoring.evidence_gaps import (
    EVIDENCE_GAPS_TITLE,
    TARGET_COUNTED_RULES,
    build_evidence_gaps,
)
from scoring.forward_bands import (
    FORWARD_MIN_HIT_RATE,
    FORWARD_MIN_MEAN_EXCESS_RETURN,
    FORWARD_MIN_SCORED_CALLS,
    band_for_horizon,
)

BAND_ORDER = ("red", "black", "gray")
CREATOR_BAND_ORDER = ("red", "gray", "black")
PART1_TITLE = "Creators: who to follow"
PART2_TITLE = "Strategies and ideas: what tested well"
RANKING_TITLE = "Creators: ranked by evidence"
FORWARD_AUDIT_TITLE = "Forward calls: did they come true"
PART1_FILE = "creators.html"
PART2_FILE = "strategies.html"
RANKING_FILE = "creators/ranking.html"
FORWARD_AUDIT_FILE = "creators/forward-audit.html"
EVIDENCE_GAPS_FILE = "creators/evidence-gaps.html"
LITMUS_TITLE = "Do our results match litmustrade"
LITMUS_FILE = "strategies/litmus-cross-check.html"
WHAT_SURVIVES_TITLE = "What survives at both cost levels"
WHAT_SURVIVES_FILE = "strategies/what-survives.html"
# Fallback family names from the engine entry block when config/strategy_families.yaml is absent.
FAMILY_LABELS = {
    "ma_cross": "Moving-average cross",
    "price_vs_ma": "Price vs moving average",
    "rsi_threshold": "RSI threshold",
    "rsi_cross": "RSI cross",
    "price_action": "Price action",
    "macd_cross": "MACD cross",
    "macd_triple_divergence": "MACD divergence",
    "pullback": "Pullback",
    "pullback_depth": "Pullback depth",
    "breakout": "Breakout",
    "opening_range_breakout": "Opening range breakout",
    "bollinger_breakout": "Bollinger breakout",
    "keltner_breakout": "Keltner breakout",
    "qullamaggie_breakout": "Qullamaggie breakout",
    "calendar_entry": "Calendar or seasonal",
    "pair_flip": "Pairs or pair flip",
    "outside_bar": "Outside bar",
    "linreg_hook": "Linear-regression hook",
    "trendline": "Trendline",
    "range_band_ibs": "Range and IBS",
    "sequential_legs": "Sequential legs",
    "momentum_cross": "Momentum cross",
    "williams_r": "Williams %R",
    "demarker": "DeMarker",
    "futures_expiration_entry": "Futures expiration or event",
    "always": "Always in the market",
    "vix_term_entry": "VIX term structure",
    "ema_vs_past": "EMA vs past price",
    "rolling_vwap_discount": "VWAP discount",
    "session_vwap_reversion": "Session VWAP reversion",
    "session_vwap_exit": "Session VWAP exit",
    "last_hour_extreme_entry": "Last-hour extreme",
    "consecutive_lower_closes": "Consecutive lower closes",
    "close_above_prev_close": "Higher close than prior close",
    "choppiness": "Choppiness Index",
    "body_multiple": "Large-body bar",
    "close_beyond_prev_extreme": "Close beyond prior extreme",
}

# Exact wording used on the home page, channel rows and channel pages.
BAND_WORDING = {
    "red": "Red = good, recommended creators.",
    "black": "Black = not recommended.",
    "gray": "Gray = too little data, so no verdict.",
}

SMALL_SAMPLE_CLAIMS = 5
DISCLAIMER = "No result is investment advice."
FORWARD_SEPARATE_NOTE = (
    "The backtest band and the forward band are separate evidence; "
    "a red forward band on a gray backtest channel is not a recommendation."
)
NO_TESTED_RULE_SENTENCE = (
    "No rule has been tested yet for this channel, so there is no backtest score. "
    "The channel is gray because there is no tested rule card yet. "
    "Gray with no tested rule is an honest result, not a missing page."
)


class SiteBuildError(RuntimeError):
    """Raised when the site cannot be built or verified."""


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def pick(*values: Any) -> Any:
    for value in values:
        if value is not None:
            return value
    return None


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def fmt_score(value: Any) -> str:
    number = _number(value)
    return "—" if number is None else f"{number:.2f}"


def fmt_int(value: Any) -> str:
    number = _number(value)
    return "—" if number is None else str(int(number))


def fmt_win_rate(value: Any) -> str:
    number = _number(value)
    return "—" if number is None else f"{number * 100:.1f}%"


def fmt_pct(value: Any, digits: int = 2) -> str:
    number = _number(value)
    return "—" if number is None else f"{number * 100:.{digits}f}%"


def fmt_signed_pct(value: Any, digits: int = 2) -> str:
    number = _number(value)
    if number is None:
        return "—"
    if number == 0:
        return f"{0:.{digits}f}%"
    return f"{number * 100:+.{digits}f}%"


def fmt_percentile(value: Any) -> str:
    number = _number(value)
    return "—" if number is None else f"{number * 100:.1f}%"


def fmt_pf(value: Any) -> str:
    number = _number(value)
    if number is None:
        return "—"
    if math.isinf(number):
        return "inf"
    return f"{number:.2f}"


def band_of(channel: dict[str, Any]) -> str:
    band = str(channel.get("band") or "gray").strip().lower()
    return band if band in BAND_WORDING else "gray"


def band_badge(band: str) -> str:
    band = str(band or "gray").strip().lower()
    if band not in BAND_WORDING:
        band = "gray"
    return f'<span class="badge badge-{band}">{esc(band)}</span>'


def default_badge() -> str:
    return '<span class="badge badge-default">default interpretation</span>'


def forward_band_cell(row: Any) -> str:
    result = band_for_horizon(row)
    html = band_badge(result["band"])
    if result["band"] == "gray":
        html += (
            f'<br><span class="muted">n={result["n"]} &lt; '
            f"{FORWARD_MIN_SCORED_CALLS}</span>"
        )
    return html


def _backtest_band_lookup(index: dict[str, Any] | None) -> tuple[dict[str, str], dict[str, str]]:
    by_id: dict[str, str] = {}
    by_name: dict[str, str] = {}
    if not isinstance(index, dict):
        return by_id, by_name
    for channel in index.get("channels") or []:
        if not isinstance(channel, dict):
            continue
        band = band_of(channel)
        channel_id = str(channel.get("channel_id") or "")
        name = str(channel.get("name") or "")
        if channel_id:
            by_id[channel_id] = band
        if name:
            by_name[name] = band
    return by_id, by_name


def _backtest_band_for(
    channel: dict[str, Any],
    by_id: dict[str, str],
    by_name: dict[str, str],
) -> str:
    channel_id = str(channel.get("channel_id") or "")
    if channel_id and channel_id in by_id:
        return by_id[channel_id]
    name = str(channel.get("name") or "")
    return by_name.get(name, "gray")


def _load_yaml_channels(path: Path, require_tracked: bool = False) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return []
    out: list[dict[str, str]] = []
    for item in data.get("channels") or []:
        if not isinstance(item, dict):
            continue
        if require_tracked and not item.get("tracked"):
            continue
        name = str(item.get("name") or "").strip()
        channel_id = str(item.get("channel_id") or item.get("id") or "").strip()
        if name or channel_id:
            out.append({"name": name or channel_id, "channel_id": channel_id})
    return out


def _load_claim_channels(root: Path) -> list[dict[str, Any]]:
    """Return channels that have extracted claims, with claim counts."""
    path = root / "data" / "claims" / "index.jsonl"
    counts: dict[tuple[str, str], dict[str, Any]] = {}
    if not path.is_file():
        return []
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(item, dict):
                    continue
                name = str(item.get("channel") or "").strip()
                channel_id = str(item.get("channel_id") or "").strip()
                if not name and not channel_id:
                    continue
                key = (channel_id, name)
                entry = counts.setdefault(
                    key, {"name": name or channel_id, "channel_id": channel_id, "claims": 0}
                )
                entry["claims"] += 1
    except OSError:
        return []
    return list(counts.values())


def collect_extra_channel_pages(
    root: Path,
    index: dict[str, Any],
    forward: dict[str, Any] | None,
    audit_channels: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return tracked, forward and claims channels that have no scorecard page."""
    existing = index.get("channels") or []
    seen_ids = {str(c.get("channel_id")).strip() for c in existing if c.get("channel_id")}
    seen_names = {str(c.get("name")).strip() for c in existing if c.get("name")}

    candidates: list[dict[str, Any]] = []
    candidates.extend(_load_yaml_channels(root / "data" / "youtube" / "channels.yaml"))
    candidates.extend(_load_yaml_channels(root / "data" / "youtube" / "sources.yaml", True))
    if isinstance(forward, dict):
        for item in forward.get("channels") or []:
            if isinstance(item, dict):
                candidates.append(
                    {
                        "name": str(item.get("name") or "").strip(),
                        "channel_id": str(item.get("channel_id") or "").strip(),
                    }
                )
    for item in audit_channels or []:
        if isinstance(item, dict):
            candidates.append(
                {
                    "name": str(item.get("name") or item.get("channel") or "").strip(),
                    "channel_id": str(item.get("channel_id") or "").strip(),
                }
            )
    claim_channels = _load_claim_channels(root)
    candidates.extend(claim_channels)

    claims_by_id: dict[str, int] = {}
    claims_by_name: dict[str, int] = {}
    for item in claim_channels:
        count = int(item.get("claims") or 0)
        cid = str(item.get("channel_id") or "").strip()
        name = str(item.get("name") or "").strip()
        if cid:
            claims_by_id[cid] = claims_by_id.get(cid, 0) + count
        if name:
            claims_by_name[name] = claims_by_name.get(name, 0) + count

    extras: list[dict[str, Any]] = []
    extra_ids: set[str] = set()
    extra_names: set[str] = set()
    for candidate in candidates:
        channel_id = str(candidate.get("channel_id") or "").strip()
        name = str(candidate.get("name") or "").strip()
        if not name and not channel_id:
            continue
        if channel_id and (channel_id in seen_ids or channel_id in extra_ids):
            continue
        if name and (name in seen_names or name in extra_names):
            continue
        if channel_id and not name:
            name = channel_id
        if name and not channel_id:
            channel_id = ""
        claims_count = 0
        if channel_id:
            claims_count = claims_by_id.get(channel_id, 0)
        if not claims_count and name:
            claims_count = claims_by_name.get(name, 0)
        extras.append(
            {
                "name": name,
                "channel_id": channel_id,
                "tested_claims": 0,
                "total_trades": 0,
                "score": None,
                "band": "gray",
                "reason": NO_TESTED_RULE_SENTENCE,
                "winning_claims": 0,
                "duplicate_penalty": 0.0,
                "claims": [],
                "blocked_claims": [],
                "no_signal_claims": [],
                "claims_count": claims_count,
            }
        )
        if channel_id:
            extra_ids.add(channel_id)
        if name:
            extra_names.add(name)
    return extras


def _forward_channel_link(channel: dict[str, Any], index: dict[str, Any] | None) -> str | None:
    if isinstance(index, dict):
        channel_id = str(channel.get("channel_id") or "").strip()
        name = str(channel.get("name") or "").strip()
        for item in index.get("channels") or []:
            if not isinstance(item, dict):
                continue
            if channel_id and str(item.get("channel_id") or "").strip() == channel_id:
                return channel_filename(item)
            if name and str(item.get("name") or "").strip() == name:
                return channel_filename(item)
    try:
        return channel_filename(channel)
    except SiteBuildError:
        return None


def _find_forward_channel(forward: dict[str, Any] | None, channel: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(forward, dict):
        return None
    channel_id = str(channel.get("channel_id") or "")
    name = str(channel.get("name") or "")
    for item in forward.get("channels") or []:
        if not isinstance(item, dict):
            continue
        if channel_id and str(item.get("channel_id") or "") == channel_id:
            return item
    for item in forward.get("channels") or []:
        if isinstance(item, dict) and name and str(item.get("name") or "") == name:
            return item
    return None


# ---------------------------------------------------------------------------
# Input loading
# ---------------------------------------------------------------------------

def load_inputs(root: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, str], dict[str, Any]]:
    index_path = root / "data" / "scorecards" / "index.json"
    if not index_path.is_file():
        raise SiteBuildError(f"missing scorecard index: {index_path}")
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SiteBuildError(f"invalid scorecard index JSON: {exc}") from exc
    if not isinstance(index, dict) or not isinstance(index.get("channels"), list):
        raise SiteBuildError("scorecard index must contain a channels list")

    summary_path = root / "data" / "backtest" / "summary.json"
    summary: dict[str, Any] = {"specs": []}
    if summary_path.is_file():
        try:
            loaded = json.loads(summary_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                summary = loaded
        except json.JSONDecodeError as exc:
            raise SiteBuildError(f"invalid backtest summary JSON: {exc}") from exc

    specs: dict[str, Any] = {}
    specs_dir = root / "specs"
    if specs_dir.is_dir():
        for path in sorted(specs_dir.glob("*.yaml")):
            try:
                data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError as exc:
                raise SiteBuildError(f"invalid spec YAML {path}: {exc}") from exc
            if isinstance(data, dict):
                specs[path.stem] = data

    cards: dict[str, str] = {}
    cards_dir = root / "docs" / "strategies"
    if cards_dir.is_dir():
        for path in sorted(cards_dir.glob("*.md")):
            if path.stem == "index":
                continue
            cards[path.stem] = path.read_text(encoding="utf-8")

    scoring_path = root / "docs" / "scoring.md"
    scoring_md = ""
    if scoring_path.is_file():
        scoring_md = scoring_path.read_text(encoding="utf-8")
    else:
        scoring_md = (
            "# Scoring rules\n\n"
            "Thresholds: black below 40; red at least 65 with at least 2 winning claims.\n\n"
            "Gray is the default when a channel has fewer than 3 tested claims or fewer than 100 total trades.\n\n"
            "Duplicate-rule penalty: 5 points per repeat, capped at 20 points.\n\n"
            "Multiple-testing correction: p_adj = max(0, 1 - N * (1 - p)).\n\n"
            "Costs: 0.05% fee per side, 1 tick adverse slippage per fill, 1% risk per trade, 1x cap.\n\n"
            f"{DISCLAIMER}\n"
        )
    forward_summary: dict[str, Any] | None = None
    forward_path = root / "data" / "forward" / "summary.json"
    if forward_path.is_file():
        try:
            loaded_forward = json.loads(forward_path.read_text(encoding="utf-8"))
            if isinstance(loaded_forward, dict):
                forward_summary = loaded_forward
        except json.JSONDecodeError as exc:
            raise SiteBuildError(f"invalid forward summary JSON: {exc}") from exc
    clusters_doc: dict[str, Any] | None = None
    clusters_path = root / "data" / "claims" / "clusters.json"
    if clusters_path.is_file():
        try:
            loaded_clusters = json.loads(clusters_path.read_text(encoding="utf-8"))
            if isinstance(loaded_clusters, dict):
                clusters_doc = loaded_clusters
        except json.JSONDecodeError:
            clusters_doc = None
    return index, summary, specs, cards, {
        "scoring_md": scoring_md,
        "forward_summary": forward_summary,
        "clusters": clusters_doc,
    }


# ---------------------------------------------------------------------------
# Minimal safe Markdown renderer (no external dependency, no raw HTML)
# ---------------------------------------------------------------------------

def _table_split(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_table_sep(line: str) -> bool:
    stripped = line.strip()
    if "-" not in stripped:
        return False
    cells = _table_split(stripped)
    return bool(cells) and all(re.fullmatch(r":?-{2,}:?", cell.replace(" ", "")) for cell in cells)


def _is_table_start(lines: list[str], i: int) -> bool:
    return "|" in lines[i] and i + 1 < len(lines) and _is_table_sep(lines[i + 1])


def _inline(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)

    def link_replace(match: re.Match[str]) -> str:
        label = match.group(1)
        url = html.unescape(match.group(2))
        return f'<a href="{html.escape(url, quote=True)}">{label}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_replace, text)
    return text


def _fix_card_markdown_links(
    html_text: str,
    cards: dict[str, str],
    summary_by_id: dict[str, Any],
    specs: dict[str, Any],
    root: Path,
) -> str:
    """Point card-to-card links at generated pages and drop dead card links.

    Links to an existing rule card use its generated ``<stem>.html`` page. Links
    to a claim or spec page that is not generated, to a sibling file that is
    not published on the site (for example a JSON result), or to a repository
    file that is missing are removed while their label text is kept.
    """
    claim_ids = set(summary_by_id) | set(specs)

    def replace(match: re.Match[str]) -> str:
        url = html.unescape(match.group(1))
        label = match.group(2)
        if not url or url.startswith(("http://", "https://", "mailto:", "#", "/")):
            return match.group(0)
        path = url.split("#", 1)[0].split("?", 1)[0]
        if path.endswith(".md"):
            stem_candidate = Path(path).stem
            if stem_candidate in cards:
                return f'<a href="{html.escape(stem_candidate + ".html", quote=True)}">{label}</a>'
            return label
        if path.startswith("../claims/"):
            target = Path(path).name
            if target.endswith(".html") and target[:-5] in claim_ids:
                return match.group(0)
            return label
        if path.startswith("../specs/"):
            target = Path(path).name
            if target.endswith(".html") and target[:-5] in specs:
                return match.group(0)
            return label
        if "/" not in path:
            target = Path(path).name
            if target.endswith(".html") and target[:-5] in cards:
                return match.group(0)
            return label
        if path.startswith("../../"):
            target = (root / "docs" / "strategies" / path).resolve()
            if target.exists():
                return match.group(0)
            return label
        return match.group(0)

    return re.sub(r'<a href="([^"]+)">(.*?)</a>', replace, html_text, flags=re.DOTALL)


def render_markdown(markdown_text: str) -> str:
    lines = markdown_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        if line.lstrip().startswith("```"):
            i += 1
            code: list[str] = []
            while i < len(lines) and not lines[i].lstrip().startswith("```"):
                code.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{_inline(heading.group(2).strip())}</h{level}>")
            i += 1
            continue

        if _is_table_start(lines, i):
            headers = _table_split(line)
            aligns = []
            for cell in _table_split(lines[i + 1]):
                compact = cell.replace(" ", "")
                aligns.append("num" if compact.endswith(":") else "")
            aligns += [""] * (len(headers) - len(aligns))
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                rows.append(_table_split(lines[i]))
                i += 1
            table = ['<div class="table-wrap"><table><thead><tr>']
            for idx, header in enumerate(headers):
                cls = f' class="{aligns[idx]}"' if aligns[idx] else ""
                table.append(f"<th{cls}>{_inline(header)}</th>")
            table.append("</tr></thead><tbody>")
            for row in rows:
                table.append("<tr>")
                for idx in range(len(headers)):
                    cell = row[idx] if idx < len(row) else ""
                    cls = f' class="{aligns[idx]}"' if aligns[idx] else ""
                    table.append(f"<td{cls}>{_inline(cell)}</td>")
                table.append("</tr>")
            table.append("</tbody></table></div>")
            out.append("".join(table))
            continue

        bullet = re.match(r"^\s*[-*+]\s+(.*)$", line)
        if bullet:
            items: list[str] = []
            while i < len(lines):
                match = re.match(r"^\s*[-*+]\s+(.*)$", lines[i])
                if not match:
                    break
                items.append(_inline(match.group(1).strip()))
                i += 1
            out.append("<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>")
            continue

        numbered = re.match(r"^\s*\d+\.\s+(.*)$", line)
        if numbered:
            items = []
            while i < len(lines):
                match = re.match(r"^\s*\d+\.\s+(.*)$", lines[i])
                if not match:
                    break
                items.append(_inline(match.group(1).strip()))
                i += 1
            out.append("<ol>" + "".join(f"<li>{item}</li>" for item in items) + "</ol>")
            continue

        if line.lstrip().startswith(">"):
            quote_lines = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                quote_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + _inline(" ".join(quote_lines)) + "</blockquote>")
            continue

        paragraph = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip():
            nxt = lines[i]
            if (
                nxt.lstrip().startswith("```")
                or re.match(r"^#{1,6}\s+", nxt)
                or re.match(r"^\s*[-*+]\s+", nxt)
                or re.match(r"^\s*\d+\.\s+", nxt)
                or nxt.lstrip().startswith(">")
                or _is_table_start(lines, i)
            ):
                break
            paragraph.append(nxt.strip())
            i += 1
        out.append("<p>" + _inline(" ".join(paragraph)) + "</p>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Shared page parts
# ---------------------------------------------------------------------------

def total_tested_claims(index: dict[str, Any]) -> int:
    total = 0
    for channel in index.get("channels") or []:
        try:
            total += int(channel.get("tested_claims") or 0)
        except (TypeError, ValueError):
            pass
    return total


def render_banner(index: dict[str, Any]) -> str:
    computed = index.get("computed_on") or "unknown"
    total = total_tested_claims(index)
    return (
        f'<div class="banner" role="status" data-computed-on="{esc(computed)}" '
        f'data-tested-claims="{total}">'
        f"Scorecard computed on <strong>{esc(computed)}</strong> · "
        f"<strong>{total}</strong> claims tested in total</div>"
    )


def render_page(
    *,
    title: str,
    body: str,
    index: dict[str, Any],
    prefix: str = "",
) -> str:
    home_href = f"{prefix}index.html"
    methods_href = f"{prefix}methods.html"
    creators_href = f"{prefix}{PART1_FILE}"
    strategies_href = f"{prefix}{PART2_FILE}"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
<header class="site-header">
<a class="brand" href="{home_href}">Red and black list</a>
<nav aria-label="Site"><a href="{home_href}">Home</a><a href="{creators_href}">Creators</a><a href="{strategies_href}">Strategies and ideas</a><a href="{methods_href}">Methods</a></nav>
</header>
{render_banner(index)}
<main>
{body}
</main>
<footer>Generated from the repository scorecards and backtest results. {DISCLAIMER}</footer>
</body>
</html>
"""


def channel_filename(channel: dict[str, Any]) -> str:
    raw = str(channel.get("channel_id") or "").strip()
    if not raw:
        raw = str(channel.get("name") or "").strip()
    if not raw:
        raise SiteBuildError(f"channel has no channel_id or name: {channel!r}")
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-._")
    if not base:
        base = "channel-" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]
    return f"{base}.html"


def render_channel_row(channel: dict[str, Any]) -> str:
    band = band_of(channel)
    filename = channel_filename(channel)
    name = channel.get("name") or channel.get("channel_id") or "Unknown channel"
    tested = channel.get("tested_claims")
    try:
        tested_count = int(tested or 0)
    except (TypeError, ValueError):
        tested_count = 0
    parts = [
        f'<article class="channel-row" data-channel-id="{esc(channel.get("channel_id"))}" data-band="{band}">',
        '<div class="channel-head">',
        f'<h3><a href="channels/{esc(filename)}">{esc(name)}</a></h3>',
        f'<span class="badge badge-{band}">{esc(band)}</span>',
        "</div>",
        f'<p class="band-wording">{esc(BAND_WORDING[band])}</p>',
        '<dl class="stats">',
        f'<div><dt>Score (5 bp headline)</dt><dd>{esc(fmt_score(channel.get("score")))}</dd></div>',
        f'<div><dt>Band (5 bp headline)</dt><dd>{band_badge(band)}</dd></div>',
        f'<div><dt>Score (2 bp)</dt><dd>{esc(fmt_score(channel.get("score_2bp", channel.get("score"))))}</dd></div>',
        f'<div><dt>Band (2 bp)</dt><dd>{band_badge(str(channel.get("band_2bp") or band))}</dd></div>',
        f'<div><dt>Tested claims</dt><dd>{esc(tested if tested is not None else "—")}</dd></div>',
        f'<div><dt>Total trades</dt><dd>{esc(fmt_int(channel.get("total_trades")))}</dd></div>',
        "</dl>",
        f'<p class="reason"><strong>Band reason (5 bp headline):</strong> {esc(channel.get("reason") or "No reason recorded.")}</p>',
        f'<p class="reason"><strong>Band reason (2 bp optimistic):</strong> {esc(channel.get("reason_2bp") or channel.get("reason") or "No reason recorded.")}</p>',
    ]
    if tested_count < SMALL_SAMPLE_CLAIMS:
        parts.append(
            '<p class="small-sample">Fewer than 5 tested claims: this band rests on '
            f"{tested_count} tested claim{'s' if tested_count != 1 else ''}.</p>"
        )
    parts.append(
        f'<p><a class="row-link" href="channels/{esc(filename)}">Open channel page →</a></p>'
    )
    parts.append("</article>")
    return "\n".join(parts)


def render_forward_section(forward: dict[str, Any] | None, index: dict[str, Any] | None = None) -> str:
    if not isinstance(forward, dict):
        return ""
    channels = forward.get("channels") or []
    if not channels:
        return ""
    threshold = int(forward.get("minimum_calls_for_confidence") or 30)
    backtest_by_id, backtest_by_name = _backtest_band_lookup(index)
    price_through = forward.get("price_data_through") or "unknown"
    horizons = forward.get("horizons") or [
        {"key": "1w", "label": "1 week", "trading_days": 5},
        {"key": "1m", "label": "1 month", "trading_days": 21},
        {"key": "1q", "label": "1 quarter", "trading_days": 63},
        {"key": "1y", "label": "1 year", "trading_days": 252},
    ]
    input_counts = forward.get("input_counts") or {}
    missing_date = input_counts.get("directional_missing_source_date")
    exclusion_note = ""
    if missing_date is not None:
        exclusion_note = (
            f" Input: {esc(input_counts.get('eligible_calls', 0))} eligible calls from "
            f"{esc(input_counts.get('eligible_claims', 0))} claims; "
            f"{esc(missing_date)} directional claims with a stored asset but no date source stay excluded (`none`)."
        )
    split = forward.get("date_source_split") or {}
    split_note = ""
    if split:
        split_note = (
            " Date source split: "
            f"claim={esc(split.get('claim', 0))}, video={esc(split.get('video', 0))}, "
            f"post={esc(split.get('post', 0))}, none={esc(split.get('none', 0))} "
            "(claim/video/post are calls; none is excluded claims)."
        )
    excluded = forward.get("excluded") or {}
    by_reason = excluded.get("by_reason") or {}
    reason_note = ""
    if by_reason:
        reason_note = (
            " Still out of scoring: no asset="
            + esc(by_reason.get("no_asset", 0))
            + ", no date="
            + esc(by_reason.get("no_date", 0))
            + ", unknown ticker="
            + esc(by_reason.get("unknown_ticker", 0))
            + ". Ambiguous asset text is left empty and counted in no asset"
            + (
                f" ({esc(excluded.get('ambiguous_claims', 0))} ambiguous claims)."
                if excluded.get("ambiguous_claims")
                else "."
            )
        )
    dedup = forward.get("dedup") or {}
    dedup_note = ""
    if dedup:
        dedup_note = (
            " Scoring deduplication keeps one call per idea per video or post (same channel, "
            "source, asset, direction and normalised rule text) and keeps the repeat count: "
            f"{esc(dedup.get('removed', 0))} repeat calls removed, "
            f"{esc(dedup.get('remaining', 0))} calls remain"
            f" (from {esc(dedup.get('calls_before', 0))})."
        )
    parts = [
        '<section class="forward-returns" id="forward-returns">',
        "<h2>Forward returns after calls</h2>",
        "<p>Generated from dated long and short calls, judged against SPY for stocks/ETFs and FX "
        "and BTC-USD for crypto. Entry is the next daily open after the call date. Price data through "
        f"<strong>{esc(price_through)}</strong>. <strong>No fees or slippage are applied.</strong> "
        "Each number shows its sample size (n). A horizon with fewer than "
        f"<strong>{threshold}</strong> scored calls is too small to trust and is marked."
        f"{exclusion_note}{split_note}</p>",
        "<p>Call date source: <strong>claim</strong> = date stated in the claim, "
        "<strong>video</strong> = upload date of the source video in the channel catalog, "
        "<strong>post</strong> = date of the blog or Telegram post. "
        "<strong>A call on an old video is scored from the video's date, so a 2023 claim is "
        "measured in 2023, not today.</strong> Claims with no date source stay excluded "
        "(<code>none</code>).</p>",
        "<p>Asset text is mapped to stored daily tickers through "
        "<code>config/asset_aliases.yaml</code> (common names, tickers with or without $, "
        "index names, crypto, gold and oil, Simplified and Traditional Chinese names). "
        "Ambiguous claim text stays empty with a recorded reason; no ticker is guessed."
        f"{reason_note}{dedup_note}</p>",
        "<p><strong>A forward hit rate is a separate track record. It does not move a channel's "
        "red/black/gray band on its own.</strong> The backtest band comes from the rule backtests "
        "only. The forward band at each horizon is separate evidence: gray when there are fewer "
        f"than {FORWARD_MIN_SCORED_CALLS} scored calls, red when the mean excess return is above "
        f"{FORWARD_MIN_MEAN_EXCESS_RETURN:g} and the hit rate is at least "
        f"{FORWARD_MIN_HIT_RATE * 100:.0f}%, black otherwise. "
        f"{esc(FORWARD_SEPARATE_NOTE)} Thin rows (fewer than "
        f"{threshold} scored calls at a horizon) are marked and are not evidence of skill.</p>",
    ]
    outcomes = forward.get("horizon_outcomes") or {}
    if outcomes:
        parts.append('<div class="table-wrap"><table class="forward-outcomes">')
        parts.append(
            "<thead><tr><th>Horizon</th><th>Scored calls</th><th>Out total</th>"
            "<th>No asset</th><th>No date</th><th>Unknown ticker</th>"
            "<th>No price on that date</th></tr></thead><tbody>"
        )
        for horizon in horizons:
            key = str(horizon.get("key") or "")
            label = str(horizon.get("label") or key)
            trading_days = horizon.get("trading_days")
            row = outcomes.get(key) or {}
            reasons = row.get("out_by_reason") or {}
            parts.append(
                "<tr>"
                f"<td>{esc(label)} ({esc(trading_days)} trading days)</td>"
                f"<td>{esc(row.get('scored', 0))}</td>"
                f"<td>{esc(row.get('out_total', 0))}</td>"
                f"<td>{esc(reasons.get('no_asset', 0))}</td>"
                f"<td>{esc(reasons.get('no_date', 0))}</td>"
                f"<td>{esc(reasons.get('unknown_ticker', 0))}</td>"
                f"<td>{esc(reasons.get('no_price_on_date', 0))}</td>"
                "</tr>"
            )
        parts.append("</tbody></table></div>")
    for channel in channels:
        ch_horizons = channel.get("horizons") or {}
        backtest_band = _backtest_band_for(channel, backtest_by_id, backtest_by_name)
        forward_name = str(channel.get("name") or "Unknown channel")
        forward_href = _forward_channel_link(channel, index)
        name_html = (
            f'<a href="channels/{esc(forward_href)}">{esc(forward_name)}</a>'
            if forward_href
            else esc(forward_name)
        )
        parts.append('<article class="forward-channel">')
        parts.append(
            f"<h3>{name_html}</h3>"
            f'<p class="muted">Total calls: {esc(fmt_int(channel.get("calls")))} · '
            f"Backtest band: {band_badge(backtest_band)}</p>"
        )
        parts.append('<div class="table-wrap"><table>')
        parts.append(
            "<thead><tr><th>Horizon</th><th>Sample size</th>"
            "<th>Hit rate (sample size)</th><th>Average excess return (sample size)</th>"
            "<th>Median excess return (sample size)</th>"
            "<th>Forward band</th><th>Backtest band</th>"
            "<th>Confidence note</th></tr></thead><tbody>"
        )
        for horizon in horizons:
            key = str(horizon.get("key") or "")
            label = str(horizon.get("label") or key)
            trading_days = horizon.get("trading_days")
            row = ch_horizons.get(key) or {}
            try:
                n = int(row.get("n") if row.get("n") is not None else row.get("scored_calls") or 0)
            except (TypeError, ValueError):
                n = 0
            hit = row.get("hit_rate")
            avg = row.get("average_excess_return")
            med = row.get("median_excess_return")
            hit_text = f"{fmt_pct(hit, 1)} (n={n})" if hit is not None else f"— (n={n})"
            avg_text = f"{fmt_signed_pct(avg)} (n={n})" if avg is not None else f"— (n={n})"
            med_text = f"{fmt_signed_pct(med)} (n={n})" if med is not None else f"— (n={n})"
            small = bool(row.get("small_sample")) or n < threshold
            note = str(row.get("confidence_note") or "")
            open_calls = row.get("open_calls", 0)
            no_next_bar_calls = row.get("no_next_bar_calls", 0)
            if open_calls:
                note = (note + " " if note else "") + f"Open calls: {open_calls}."
            if no_next_bar_calls:
                note = (note + " " if note else "") + f"No next bar: {no_next_bar_calls}."
            note_html = esc(note)
            if small:
                note_html = (
                    f'<span class="small-sample">Too small to trust: n={n} &lt; {threshold}.</span> '
                    + note_html
                )
            parts.append("<tr>")
            parts.append(f"<td>{esc(label)} ({esc(trading_days)} trading days)</td>")
            parts.append(f"<td>n={n}</td>")
            parts.append(f"<td>{esc(hit_text)}</td>")
            parts.append(f"<td>{esc(avg_text)}</td>")
            parts.append(f"<td>{esc(med_text)}</td>")
            parts.append(f"<td>{forward_band_cell(row)}</td>")
            parts.append(f"<td>{band_badge(backtest_band)}</td>")
            parts.append(f"<td>{note_html}</td>")
            parts.append("</tr>")
        parts.append("</tbody></table></div></article>")
    parts.append("</section>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Two-part split helpers: families, numbers, creator links
# ---------------------------------------------------------------------------

def _fmt_param(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "/".join(_fmt_param(item) for item in value)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _blocks(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def load_family_plugins(root: Path) -> dict[str, Any]:
    """Read optional config/strategy_families.yaml when present (read-only plug point).

    Accepted shapes: a top-level ``families`` list or mapping, each entry with a
    ``name`` and optional ``claims``/``claim_ids``/``members`` (claim ids) or
    ``blocks``/``entry_blocks`` (engine entry block names). Entries with an
    ``id`` also become family pages: ``families`` keeps id, name, kind, rule,
    members, status counts and variables, and ``by_claim`` maps each member
    spec id to its family entry. When the file is absent, Part 2 falls back to
    the engine entry block of each spec and no family pages are built.
    """
    plugins: dict[str, Any] = {"claims": {}, "blocks": {}, "families": [], "by_claim": {}}
    path = root / "config" / "strategy_families.yaml"
    if not path.is_file():
        return plugins
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        return plugins
    families = data.get("families") if isinstance(data, dict) else data
    if isinstance(families, dict):
        items = []
        for key, value in families.items():
            item = dict(value) if isinstance(value, dict) else {}
            item.setdefault("name", key)
            items.append(item)
    elif isinstance(families, list):
        items = [item for item in families if isinstance(item, dict)]
    else:
        return plugins
    for item in items:
        name = str(item.get("name") or item.get("label") or item.get("id") or "").strip()
        if not name:
            continue
        member_ids: list[str] = []
        for key in ("claim_ids", "claims", "members"):
            values = item.get(key) or []
            if isinstance(values, dict):
                values = list(values)
            for cid in values:
                if isinstance(cid, str):
                    plugins["claims"][cid] = name
                    if cid not in member_ids:
                        member_ids.append(cid)
        for key in ("blocks", "entry_blocks", "block"):
            values = item.get(key) or []
            if isinstance(values, str):
                values = [values]
            for block in values:
                if isinstance(block, str):
                    plugins["blocks"][block] = name
        fid = str(item.get("id") or "").strip()
        if not fid:
            continue
        variables: list[dict[str, Any]] = []
        raw_vars = item.get("variables") or []
        if isinstance(raw_vars, list):
            for var in raw_vars:
                if not isinstance(var, dict) or var.get("name") is None:
                    continue
                raw_values = var.get("values")
                raw_members = var.get("members")
                variables.append(
                    {
                        "name": str(var.get("name")),
                        "default": var.get("default"),
                        "values": list(raw_values) if isinstance(raw_values, list) else [],
                        "members": raw_members if isinstance(raw_members, dict) else {},
                    }
                )
        raw_counts = item.get("status_counts")
        entry = {
            "id": fid,
            "name": name,
            "kind": str(item.get("kind") or "rule").strip() or "rule",
            "rule": str(item.get("rule") or "").strip(),
            "members": member_ids,
            "status_counts": raw_counts if isinstance(raw_counts, dict) else {},
            "variables": variables,
        }
        plugins["families"].append(entry)
        for cid in member_ids:
            plugins["by_claim"][cid] = entry
    return plugins


def family_for(claim_id: str, spec: dict[str, Any], plugins: dict[str, dict[str, str]]) -> str:
    if claim_id and claim_id in plugins.get("claims", {}):
        return plugins["claims"][claim_id]
    entry_blocks = _blocks(spec.get("entry"))
    primary = str(entry_blocks[0].get("block") or "") if entry_blocks else ""
    if primary and primary in plugins.get("blocks", {}):
        return plugins["blocks"][primary]
    if primary in FAMILY_LABELS:
        return FAMILY_LABELS[primary]
    if primary:
        return str(primary).replace("_", " ").strip().capitalize()
    return "Other or mixed"


def engine_blocks_text(spec: dict[str, Any]) -> str:
    bits = []
    for key in ("entry", "exit", "stop", "target"):
        names = [str(block.get("block") or "").strip() for block in _blocks(spec.get(key))]
        names = [name for name in names if name]
        if names:
            bits.append(f"{key}: " + ", ".join(names))
    return "; ".join(bits)


def strategy_numbers_html(spec: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in ("entry", "exit", "stop", "target"):
        for block in _blocks(spec.get(key)):
            params = [
                f"{name}={_fmt_param(value)}"
                for name, value in sorted(block.items())
                if name not in {"block", "basis"} and value is not None
            ]
            if params:
                parts.append(
                    f"<code>{esc(key)}.{esc(block.get('block'))}</code>: "
                    + ", ".join(f"<code>{esc(param)}</code>" for param in params)
                )
    defaults = spec.get("defaults") or {}
    if isinstance(defaults, dict) and defaults:
        items = [f"{key}={_fmt_param(defaults[key])}" for key in sorted(defaults)]
        parts.append("defaults: " + ", ".join(f"<code>{esc(item)}</code>" for item in items))
    if not parts:
        return '<span class="muted">No tunable numbers in this spec.</span>'
    return "<br>".join(parts)


def strategy_rule_line(card_text: str, title: Any) -> str:
    for line in (card_text or "").splitlines():
        if line.startswith("- **Rule (one line):**"):
            return line.split(":**", 1)[1].strip()
    return str(title or "")


def channel_lookup(channels: list[dict[str, Any]], extra_channels: list[dict[str, Any]]) -> dict[tuple[str, str], tuple[str, str]]:
    lookup: dict[tuple[str, str], tuple[str, str]] = {}
    for channel in list(channels) + list(extra_channels):
        try:
            filename = channel_filename(channel)
        except SiteBuildError:
            continue
        name = str(channel.get("name") or channel.get("channel_id") or "Unknown channel")
        channel_id = str(channel.get("channel_id") or "").strip()
        if channel_id:
            lookup[("id", channel_id)] = (name, filename)
        if channel.get("name"):
            lookup[("name", str(channel["name"]).strip())] = (name, filename)
    return lookup


def channel_link_html(
    lookup: dict[tuple[str, str], tuple[str, str]],
    prefix: str,
    *,
    channel_id: Any = None,
    channel_name: Any = None,
) -> str:
    for key in (("id", str(channel_id or "").strip()), ("name", str(channel_name or "").strip())):
        if key[1] and key in lookup:
            name, filename = lookup[key]
            return f'<a href="{prefix}channels/{esc(filename)}">{esc(name)}</a>'
    return esc(channel_name or channel_id or "—")


STRENGTH_WORDING = (
    "Evidence strength is the claim score from 0 to 100 (higher is better): profit factor 25%, "
    "total return 20%, max drawdown 15%, adjusted matched-exit percentile 25% "
    "(percentile vs random entries with the same exits), out-of-sample return 15%. "
    "The legacy random-control percentile is kept in the scorecard JSON. "
    "A strategy is counted when it has at least 20 trades and is not a later duplicate "
    "of the same test set; only counted strategies feed the creator label."
)
FAMILY_PLUG_NOTE = (
    "Family names come from <code>config/strategy_families.yaml</code> when that file exists. "
    "Until then, each strategy is grouped by its engine block fields (the first entry block)."
)


def _strength_word(score: float | None) -> str:
    if score is None:
        return "no score"
    if score >= 65:
        return "strong evidence"
    if score >= 40:
        return "mixed evidence"
    return "weak evidence"


def _claim_status_note(claim: dict[str, Any]) -> str:
    if claim.get("counted") is False:
        reason = str(claim.get("excluded_reason") or "excluded")
        if reason == "duplicate":
            duplicate_of = claim.get("duplicate_of")
            return f"not counted (duplicate of {duplicate_of})" if duplicate_of else "not counted (duplicate)"
        if reason == "fewer_than_20_trades":
            return "not counted (fewer than 20 trades)"
        return f"not counted ({reason})"
    return "counted"


def _claim_outcome_note(claim: dict[str, Any]) -> str:
    win5 = bool(claim.get("winning"))
    win2 = bool(claim.get("winning_2bp", win5))
    if win5 and win2:
        return "positive at 5 bp and 2 bp"
    if win2:
        return "positive only at 2 bp"
    if win5:
        return "positive only at 5 bp"
    return "not positive at either cost level"


def collect_strategy_rows(
    index: dict[str, Any],
    summary_by_id: dict[str, Any],
    specs: dict[str, Any],
    cards: dict[str, str],
    plugins: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for channel in index.get("channels") or []:
        try:
            filename = channel_filename(channel)
        except SiteBuildError:
            filename = ""
        channel_key = str(channel.get("channel_id") or channel.get("name") or "").strip()
        for claim in channel.get("claims") or []:
            if not isinstance(claim, dict):
                continue
            claim_id = str(claim.get("claim_id") or "")
            if not claim_id:
                continue
            spec = specs.get(claim_id) or {}
            meta = summary_by_id.get(claim_id) or {}
            title = pick(claim.get("title"), meta.get("title"), spec.get("title"), claim_id)
            rows.append(
                {
                    "claim_id": claim_id,
                    "title": str(title),
                    "asset": pick(claim.get("asset"), spec.get("asset"), "—"),
                    "timeframe": pick(claim.get("timeframe"), spec.get("timeframe"), "—"),
                    "score": _number(claim.get("score")),
                    "adjusted_percentile": _number(claim.get("adjusted_percentile")) or 0.0,
                    "profit_factor_5bp": pick(claim.get("profit_factor"), meta.get("profit_factor")),
                    "profit_factor_2bp": pick(
                        claim.get("profit_factor_2bp"),
                        meta.get("low_cost_profit_factor"),
                        claim.get("profit_factor"),
                        meta.get("profit_factor"),
                    ),
                    "total_return_5bp": pick(claim.get("total_return"), meta.get("total_return")),
                    "total_return_2bp": pick(
                        claim.get("total_return_2bp"),
                        meta.get("low_cost_total_return"),
                        claim.get("total_return"),
                        meta.get("total_return"),
                    ),
                    "trades": pick(claim.get("trades"), meta.get("trades")),
                    "claim": claim,
                    "creator_name": str(channel.get("name") or channel.get("channel_id") or "Unknown channel"),
                    "creator_key": channel_key,
                    "creator_file": filename,
                    "family": family_for(claim_id, spec, plugins),
                    "rule_line": strategy_rule_line(cards.get(claim_id) or "", title),
                    "numbers_html": strategy_numbers_html(spec),
                    "engine_blocks": engine_blocks_text(spec),
                }
            )
    rows.sort(
        key=lambda row: (
            -(row["score"] if row["score"] is not None else -1.0),
            -row["adjusted_percentile"],
            -(_number(row["profit_factor_5bp"]) or 0.0),
            -(_number(row["total_return_5bp"]) or 0.0),
            row["claim_id"],
        )
    )
    return rows


def _group_strategy_rows(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["creator_key"], []).append(row)
    return grouped


def _forward_mini_table(forward: dict[str, Any] | None, channel: dict[str, Any]) -> str:
    forward_channel = _find_forward_channel(forward, channel)
    if not isinstance(forward, dict) or forward_channel is None:
        return '<p class="muted">No forward record yet.</p>'
    horizons = forward.get("horizons") or [
        {"key": "1w", "label": "1 week", "trading_days": 5},
        {"key": "1m", "label": "1 month", "trading_days": 21},
        {"key": "1q", "label": "1 quarter", "trading_days": 63},
        {"key": "1y", "label": "1 year", "trading_days": 252},
    ]
    parts = [
        '<div class="table-wrap"><table class="forward-mini"><thead><tr>'
        '<th>Forward record</th><th>Forward band</th><th class="num">Hit rate (n)</th>'
        '<th class="num">Mean excess (n)</th></tr></thead><tbody>'
    ]
    for horizon in horizons:
        key = str(horizon.get("key") or "")
        label = str(horizon.get("label") or key)
        row = (forward_channel.get("horizons") or {}).get(key) or {}
        result = band_for_horizon(row)
        n = result["n"]
        hit = result["hit_rate"]
        mean = result["mean_excess_return"]
        hit_text = f"{fmt_pct(hit, 1)} (n={n})" if hit is not None else f"— (n={n})"
        mean_text = f"{fmt_signed_pct(mean)} (n={n})" if mean is not None else f"— (n={n})"
        parts.append(
            f"<tr><td>{esc(label)}</td><td>{forward_band_cell(row)}</td>"
            f'<td class="num">{esc(hit_text)}</td><td class="num">{esc(mean_text)}</td></tr>'
        )
    parts.append("</tbody></table></div>")
    return "".join(parts)


def render_creator_card(
    channel: dict[str, Any],
    forward: dict[str, Any] | None,
    rows: list[dict[str, Any]],
) -> str:
    band = band_of(channel)
    try:
        filename = channel_filename(channel)
    except SiteBuildError:
        filename = ""
    name = channel.get("name") or channel.get("channel_id") or "Unknown channel"
    page_href = f"channels/{esc(filename)}" if filename else "#"
    parts = [
        f'<article class="channel-row creator-row" data-channel-id="{esc(channel.get("channel_id"))}" data-band="{band}">',
        '<div class="channel-head">',
        f'<h3><a href="{page_href}">{esc(name)}</a></h3>',
        band_badge(band),
        "</div>",
        f'<p class="band-wording">{esc(BAND_WORDING[band])}</p>',
        '<dl class="stats">',
        f'<div><dt>Label (5 bp)</dt><dd>{band_badge(band)}</dd></div>',
        f'<div><dt>Score (5 bp)</dt><dd>{esc(fmt_score(channel.get("score")))}</dd></div>',
        f'<div><dt>Tested claims</dt><dd>{esc(fmt_int(channel.get("tested_claims") or 0))}</dd></div>',
        f'<div><dt>Total trades</dt><dd>{esc(fmt_int(channel.get("total_trades") or 0))}</dd></div>',
        "</dl>",
        f'<p class="reason"><strong>Band reason (5 bp headline):</strong> '
        f'{esc(channel.get("reason") or "No reason recorded.")}</p>',
    ]
    try:
        tested_count = int(channel.get("tested_claims") or 0)
    except (TypeError, ValueError):
        tested_count = 0
    if tested_count < SMALL_SAMPLE_CLAIMS:
        parts.append(
            '<p class="small-sample">Fewer than 5 tested claims: this band rests on '
            f"{tested_count} tested claim{'s' if tested_count != 1 else ''}.</p>"
        )
    parts += [
        "<h4>Forward record (1 week, 1 month, 1 quarter, 1 year)</h4>",
        _forward_mini_table(forward, channel),
        "<h4>Strategies tested because of this creator</h4>",
    ]
    if rows:
        items = []
        for row in rows[:6]:
            counted = "" if row["claim"].get("counted", True) else ' <span class="muted">(not counted)</span>'
            items.append(
                f'<li><a href="strategies/{esc(row["claim_id"])}.html">{esc(row["title"])}</a> '
                f'<span class="muted">— {esc(row["asset"])} {esc(row["timeframe"])}, '
                f'PF {esc(fmt_pf(row["profit_factor_5bp"]))} (5 bp) / {esc(fmt_pf(row["profit_factor_2bp"]))} (2 bp), '
                f'score {esc(fmt_score(row["score"]))}</span>{counted}</li>'
            )
        parts.append("<ul>" + "".join(items) + "</ul>")
        if len(rows) > 6:
            parts.append(
                f'<p class="muted">… and {len(rows) - 6} more on the '
                f'<a href="{page_href}">creator page</a>.</p>'
            )
    else:
        parts.append('<p class="empty">No tested strategy yet.</p>')
    parts.append(f'<p><a class="row-link" href="{page_href}">Open creator page →</a></p>')
    parts.append("</article>")
    return "\n".join(parts)


def render_home(
    index: dict[str, Any],
    counts: dict[str, int],
    forward: dict[str, Any] | None = None,
) -> str:
    parts = [
        "<h1>Red and black list</h1>",
        '<p class="muted">Two separate parts. Pick one.</p>',
        '<div class="two-parts">',
        '<section class="part-entry" id="part-1">',
        f'<h2><a href="{PART1_FILE}">{esc(PART1_TITLE)}</a></h2>',
        '<p class="part-number">Part 1: the YouTuber</p>',
        "<p>The channel label (red, black or gray), the forward record at 1 week, 1 month, "
        "1 quarter and 1 year, how many claims were tested, and the strategies tested because of them.</p>",
        f'<p><a class="row-link" href="{RANKING_FILE}">Creators: ranked by evidence →</a></p>',
        f'<p><a class="row-link" href="{PART1_FILE}">Open Part 1: creators →</a></p>',
        "</section>",
        '<section class="part-entry" id="part-2">',
        f'<h2><a href="{PART2_FILE}">{esc(PART2_TITLE)}</a></h2>',
        '<p class="part-number">Part 2: the strategy and the idea</p>',
        "<p>The rule, its family, the numbers that can be changed and the values used, the result at "
        "5 bp and 2 bp per side, the trade count, and the creators who said it.</p>",
        f'<p><a class="row-link" href="{PART2_FILE}">Open Part 2: strategies →</a></p>',
        "</section>",
        "</div>",
        f'<p class="muted">Published: {counts["channels"]} channels, '
        f'{counts["tested_claims"]} tested claims, {counts["total_trades"]} total trades, '
        f'{counts["rule_cards"]} rule cards.</p>',
    ]
    return "\n".join(parts)


def render_creators_page(
    index: dict[str, Any],
    extra_channels: list[dict[str, Any]],
    forward: dict[str, Any] | None,
    counts: dict[str, int],
    strategy_rows: list[dict[str, Any]],
) -> str:
    grouped = _group_strategy_rows(strategy_rows)
    all_channels = list(index.get("channels") or []) + list(extra_channels)
    parts = [
        '<p class="back"><a href="index.html">← Home</a></p>',
        f"<h1>{esc(PART1_TITLE)}</h1>",
        "<p>Part 1: the YouTuber. One card per creator. Order: red first, then gray, then black. "
        "Each card shows the channel label, the forward record at 1 week, 1 month, 1 quarter and 1 year, "
        "the number of tested claims, and a short list of the strategies tested because of this creator. "
        "Each strategy links to its strategy page.</p>",
        f'<p><a class="row-link" href="{RANKING_FILE}">{esc(RANKING_TITLE)} →</a> '
        "<span class=\"muted\">Every channel ordered by one evidence score, with its sample sizes, the method and the fixed weights.</span></p>",
        f'<p><a class="row-link" href="{FORWARD_AUDIT_FILE}">{esc(FORWARD_AUDIT_TITLE)} →</a> '
        "<span class=\"muted\">Call-by-call audit of stored forward calls against stored daily prices, with per-channel hit rates, median returns and 20 example calls.</span></p>",
        f'<p><a class="row-link" href="{EVIDENCE_GAPS_FILE}">{esc(EVIDENCE_GAPS_TITLE)} →</a> '
        "<span class=\"muted\">Read-only evidence-gap report: counts for every tracked channel, blocked reasons, distance to 3 counted rules and the ranked work list.</span></p>",
        f'<p class="muted">{esc(FORWARD_SEPARATE_NOTE)} A forward band is gray when there are fewer than '
        f"{FORWARD_MIN_SCORED_CALLS} scored calls at that horizon.</p>",
    ]
    for band in CREATOR_BAND_ORDER:
        band_channels = [ch for ch in all_channels if band_of(ch) == band]
        parts.append(f'<section class="band band-{band}" id="band-{band}">')
        parts.append(f"<h2>{band.capitalize()} list</h2>")
        parts.append(f'<p class="band-definition">{esc(BAND_WORDING[band])}</p>')
        if not band_channels:
            parts.append('<p class="empty">No channels in this band yet.</p>')
        for channel in band_channels:
            key = str(channel.get("channel_id") or channel.get("name") or "").strip()
            parts.append(render_creator_card(channel, forward, grouped.get(key, [])))
        parts.append("</section>")
    forward_html = render_forward_section(forward, index)
    if forward_html:
        parts.append(forward_html)
    parts.append(
        f'<p class="muted">Part 1: this index plus {counts["channels"]} creator pages. '
        f'Published: {counts["channels"]} channels, {counts["tested_claims"]} tested claims.</p>'
    )
    return "\n".join(parts)


def _ranking_hit_cell(rate: Any, n: Any) -> str:
    count = fmt_int(n)
    if _number(rate) is None:
        return f"— (n={esc(count)})"
    return f"{esc(fmt_pct(rate))} (n={esc(count)})"


def _ranking_row_html(row: dict[str, Any], show_main_rank: bool) -> str:
    channel_name = str(row.get("channel") or row.get("channel_id") or "Unknown channel")
    try:
        filename = channel_filename(row)
        creator_html = f'<a href="../channels/{esc(filename)}">{esc(channel_name)}</a>'
    except SiteBuildError:
        creator_html = esc(channel_name)
    band = str(row.get("current_band") or "gray")
    band_2bp = str(row.get("current_band_2bp") or band)
    label_html = band_badge(band)
    if band_2bp != band:
        label_html += f'<br><span class="muted">2 bp: {esc(band_2bp)}</span>'
    sample_flag = str(row.get("sample_flag") or "ok")
    if sample_flag == "ok":
        sample_html = "<span class=\"muted\">ok</span>"
    else:
        sample_html = f'<span class="muted small-sample">small: {esc(sample_flag)}</span>'
    testable = int(row.get("claims_testable") or 0)
    stored = int(row.get("claims_with_stored_data") or 0)
    share_tested_html = (
        esc(fmt_pct(row.get("share_tested"))) if testable > 0 else "—"
    )
    coverage_html = (
        f"{esc(fmt_int(stored))} / {esc(fmt_int(testable))} "
        f"({esc(fmt_pct(row.get('data_coverage_share'))) if testable > 0 else '—'})"
    )
    main_rank = row.get("rank")
    rank_html = esc(fmt_int(main_rank)) if show_main_rank and main_rank is not None else "—"
    rule_word = "rule" if int(row.get("counted_rules") or 0) == 1 else "rules"
    shrink = float(row.get("backtest_shrink") or 0.0)
    components = (
        f"{float(row.get('backtest_quality_score') or 0):.1f} / "
        f"{float(row.get('forward_record_score') or 0):.1f} / "
        f"{float(row.get('claim_volume_score') or 0):.1f} / "
        f"{float(row.get('data_coverage_score') or 0):.1f}"
    )
    return (
        "<tr>"
        f'<td class="num">{rank_html}</td>'
        f'<td class="num">{esc(fmt_int(row.get("evidence_only_rank")))}</td>'
        f"<td>{creator_html}</td>"
        f"<td>{label_html}</td>"
        f'<td class="num"><strong>{esc(fmt_score(row.get("evidence_score")))}</strong><br>'
        f'<span class="muted">n: {esc(fmt_int(row.get("counted_rules")))} {rule_word} · '
        f'{esc(fmt_int(row.get("counted_trades")))} trades · '
        f'{esc(fmt_int(row.get("forward_calls_total")))} calls</span></td>'
        f'<td class="num">{shrink:.2f}</td>'
        f"<td>{sample_html}</td>"
        f'<td class="num">{esc(fmt_int(row.get("counted_rules")))}</td>'
        f'<td class="num"><strong>{esc(fmt_pct(row.get("share_pf_gt1_both")))}</strong></td>'
        f'<td class="num">{esc(fmt_pf(row.get("median_pf_5bp")))}</td>'
        f'<td class="num">{esc(fmt_pf(row.get("median_pf_2bp")))}</td>'
        f'<td class="num">{esc(fmt_pct(row.get("share_pf_gt1_5bp")))} / '
        f'{esc(fmt_pct(row.get("share_pf_gt1_2bp")))}</td>'
        f'<td class="num">{esc(fmt_int(row.get("counted_trades")))}</td>'
        f'<td class="num">{esc(fmt_int(row.get("forward_calls_total")))}</td>'
        f'<td class="num">{_ranking_hit_cell(row.get("forward_1w_hit_rate"), row.get("forward_1w_n"))}</td>'
        f'<td class="num">{_ranking_hit_cell(row.get("forward_1m_hit_rate"), row.get("forward_1m_n"))}</td>'
        f'<td class="num">{_ranking_hit_cell(row.get("forward_1q_hit_rate"), row.get("forward_1q_n"))}</td>'
        f'<td class="num">{_ranking_hit_cell(row.get("forward_1y_hit_rate"), row.get("forward_1y_n"))}</td>'
        f'<td class="num">{esc(fmt_int(row.get("claims_extracted")))}</td>'
        f'<td class="num">{esc(fmt_int(row.get("claims_testable")))}</td>'
        f'<td class="num">{share_tested_html}</td>'
        f'<td class="num">{coverage_html}</td>'
        f"<td>{esc(components)}</td>"
        "</tr>"
    )


def _ranking_table_header(rank_heading: str) -> str:
    return (
        '<div class="table-wrap"><table class="ranking-table"><thead><tr>'
        f'<th>{esc(rank_heading)}</th><th class="num">Evidence only</th><th>Creator</th>'
        '<th>Current label</th><th>Evidence score</th><th class="num">Backtest shrink</th>'
        '<th>Sample</th><th class="num">Counted rules</th>'
        '<th class="num">PF &gt;1 at both 5 &amp; 2 bp</th>'
        '<th class="num">Median PF 5 bp</th><th class="num">Median PF 2 bp</th>'
        '<th class="num">PF &gt;1 (5 bp / 2 bp)</th>'
        '<th class="num">Counted trades</th><th class="num">Forward calls</th>'
        '<th class="num">1w hit (n)</th><th class="num">1m hit (n)</th>'
        '<th class="num">1q hit (n)</th><th class="num">1y hit (n)</th>'
        '<th class="num">Claims extracted</th><th class="num">Testable claims</th>'
        '<th class="num">Share tested</th><th class="num">Could run on stored series</th>'
        '<th>Components (BT / Fwd / Claims / Coverage)</th>'
        "</tr></thead><tbody>"
    )


def render_ranking_page(
    rows: list[dict[str, Any]],
    agreement: dict[str, Any],
) -> str:
    top_counts = agreement.get("top10_label_counts") or {}
    label_counts = agreement.get("label_counts") or {}
    main_counts = agreement.get("main_label_counts") or {}
    too_counts = agreement.get("too_little_label_counts") or {}
    pairs = agreement.get("gray_black_pairs") or 0
    gray_above = agreement.get("gray_above_black_pairs") or 0
    rate = agreement.get("gray_above_black_rate")
    rate_text = fmt_pct(rate, 1) if rate is not None else "—"
    verdict_rho = agreement.get("label_verdict_spearman")
    counted_n = agreement.get("counted_rule_channels") or 0
    main_counted = agreement.get("counted_rule_channels_in_main") or 0
    too_count = agreement.get("too_little_count") or 0
    main_count = agreement.get("main_count") or 0
    by_evidence = sorted(rows, key=lambda r: int(r.get("evidence_only_rank") or 0))
    main_rows = sorted(
        [r for r in rows if r.get("evidence_gate") == "main"],
        key=lambda r: int(r.get("rank") or 0),
    )
    too_rows = [r for r in by_evidence if r.get("evidence_gate") == "too_little"]
    top10 = by_evidence[:10]
    top10_gray = [
        f"{r.get('channel')} (#{r.get('evidence_only_rank')})"
        for r in top10
        if r.get("current_band") == "gray"
    ]
    top10_black = [
        f"{r.get('channel')} (#{r.get('evidence_only_rank')})"
        for r in top10
        if r.get("current_band") == "black"
    ]
    main_black = [
        f"{r.get('channel')} (#{r.get('rank')})"
        for r in main_rows
        if r.get("current_band") == "black"
    ]
    too_rule_rows = [
        r for r in rows
        if r.get("evidence_gate") == "too_little" and int(r.get("counted_rules") or 0) > 0
    ]
    too_rule_names = [
        f"{r.get('channel')} ({r.get('counted_rules')} rule)"
        for r in too_rule_rows
    ]
    gray_above_notes: list[str] = []
    black_rows = [r for r in rows if r.get("current_band") == "black"]
    gray_rows = [r for r in rows if r.get("current_band") == "gray"]
    for black_row in sorted(black_rows, key=lambda r: int(r.get("evidence_only_rank") or 0)):
        b_rank = int(black_row.get("evidence_only_rank") or 0)
        grays_above = [
            f"{g.get('channel')} (#{g.get('evidence_only_rank')})"
            for g in sorted(gray_rows, key=lambda r: int(r.get("evidence_only_rank") or 0))
            if int(g.get("evidence_only_rank") or 0) < b_rank
        ]
        if grays_above:
            gray_above_notes.append(
                f"{black_row.get('channel')} (black, evidence #{b_rank}) is below "
                f"{', '.join(grays_above)}"
            )
    parts = [
        '<p class="back"><a href="../creators.html">← Creators: who to follow</a></p>',
        f"<h1>{esc(RANKING_TITLE)}</h1>",
        '<p><a class="row-link" href="forward-audit.html">Forward calls: did they come true →</a> '
        '<span class="muted">Call-by-call audit of stored forward calls against stored daily prices.</span></p>',
        '<p><a class="row-link" href="evidence-gaps.html">What would change the list →</a> '
        '<span class="muted">Read-only evidence-gap report: counts for every tracked channel, blocked reasons, distance to 3 counted rules and the ranked work list.</span></p>',
        "<p>Every Part 1 channel is shown, split by an evidence gate. A channel enters the main ranked "
        "list only when it has at least 3 counted tested rules. Channels with fewer than 3 stay visible "
        "in the separate <strong>Too little evidence</strong> table and do not get a main rank. The current "
        "red / gray / black label stays beside every channel and is unchanged. The score combines backtest "
        "skill, forward calls, claim volume and stored-data coverage; consistency is the heaviest part.</p>",
        '<h2>Method</h2>',
        "<p>Inputs are read-only: <code>data/scorecards/index.json</code>, "
        "<code>data/backtest/summary.json</code>, <code>data/forward/summary.json</code>, "
        "<code>data/claims/index.jsonl</code> and the tracked channel lists. Counted rules and counted trades "
        "come from the scorecard. Consistency is the share of counted rules with profit factor above 1.0 "
        "at BOTH 5 bp and 2 bp. Median profit factor is also reported at both 5 bp (headline) and 2 bp "
        "(optimistic). Forward hit rates come from the stored forward summary for 1 week, 1 month, 1 quarter "
        "and 1 year. Claims are matched by channel id or channel name; testable means "
        "<code>testability: testable</code>; share tested is counted tested rules divided by testable claims. "
        "Data coverage counts the testable claims that actually ran on a stored series (backtest status "
        "done or no signal); claims blocked for missing data are shown separately.</p>",
        '<h2>Weights</h2>',
        '<div class="table-wrap"><table><thead><tr><th>Component</th><th class="num">Weight</th>'
        "<th>Inside the component</th></tr></thead><tbody>",
        '<tr><td>Backtest quality</td><td class="num">60%</td><td><strong>Consistency: share of counted '
        "rules with PF &gt; 1.0 at BOTH 5 bp and 2 bp 50% (30% of final score)</strong>; median PF at "
        "5 bp 30% (18% of final score); median PF at 2 bp 20% (12% of final score). PF at or below 1.0 "
        "scores 0; PF at or above 2.0 scores 100.</td></tr>",
        '<tr><td>Forward record</td><td class="num">20%</td><td>Equal average of the horizon hit rates with '
        "scored calls (1w, 1m, 1q, 1y), scored above the 50% coin flip: 50% scores 0, 100% scores 100.</td></tr>",
        '<tr><td>Claim volume</td><td class="num">10%</td><td>Extracted claims (3.33%; 100+ claims fills '
        "the part), testable claims (3.33%; 20+ testable fills the part), share tested (3.33%). Set to "
        "0.0 unless the channel passes the 3-rule gate and at least half its counted rules have PF &gt; 1.0 "
        "at 5 bp; claim volume cannot lift a channel whose rules mostly fail at 5 bp.</td></tr>",
        '<tr><td>Data coverage</td><td class="num">10%</td><td>Testable claims that could run on stored series '
        "(done or no signal) divided by testable claims, with the small-sample factor below.</td></tr>",
        "</tbody></table></div>",
        "<p class=\"muted\">Weights add to 100%. Ties break on skill first: higher share PF &gt; 1 at both "
        "5 and 2 bp, higher 5 bp share, higher median PF 5 bp, higher forward hit rate, then smaller channel "
        "id and channel name.</p>",
        '<h2>Evidence gate and sample-size caveat</h2>',
        "<p><strong>The evidence gate needs 3 counted tested rules.</strong> A channel with 0, 1 or 2 "
        "counted tested rules stays out of the main ranked list and appears in the Too little evidence table "
        "below. No channel is dropped: all "
        f"{len(rows)} channels are shown.</p>",
        "<p><strong>Small samples are shrunk and marked, and the shrink factor is shown.</strong> "
        "Backtest quality is multiplied by <code>min(1, counted rules / 5) ** 2</code> (quadratic ramp: "
        "1 rule = 0.04, 3 rules = 0.36, 4 rules = 0.64, 5 or more rules = 1.00). Forward record is "
        "multiplied by <code>min(1, total forward calls / 30)</code>; data coverage is multiplied by "
        "<code>min(1, testable claims / 5)</code>. A channel with fewer than 5 counted tested rules or fewer "
        "than 30 total forward calls is marked as a small sample in the tables.</p>",
        "<p>These are ranking safeguards only. The red / gray / black labels, the existing scorecard "
        "thresholds, fees, costs, caps and the multiple-testing N are not changed. The rank is not a label "
        "and not investment advice.</p>",
        '<h2>Agreement with current labels</h2>',
        "<ul>",
        f"<li>Current labels unchanged: red {esc(label_counts.get('red', 0))}, gray "
        f"{esc(label_counts.get('gray', 0))}, black {esc(label_counts.get('black', 0))}.</li>",
        f"<li>Main ranked list: {esc(main_count)} channels (red {esc(main_counts.get('red', 0))}, gray "
        f"{esc(main_counts.get('gray', 0))}, black {esc(main_counts.get('black', 0))}). Too little evidence: "
        f"{esc(too_count)} channels (red {esc(too_counts.get('red', 0))}, gray {esc(too_counts.get('gray', 0))}, "
        f"black {esc(too_counts.get('black', 0))}).</li>",
        f"<li>Evidence-only top 10 (labels ignored): black {esc(top_counts.get('black', 0))}, gray "
        f"{esc(top_counts.get('gray', 0))}, red {esc(top_counts.get('red', 0))}.</li>",
        f"<li>Channels with counted tested rules: {esc(counted_n)} total; {esc(main_counted)} in the main "
        f"list and {esc(agreement.get('too_little_rule_channels') or 0)} of them in Too little evidence.</li>",
        f"<li>In Evidence-only order, a gray channel ranks above a black channel in {esc(gray_above)} of "
        f"{esc(pairs)} gray-black pairs ({esc(rate_text)}).</li>",
        f"<li>Spearman rank correlation between the evidence score and label verdict (red +1, gray 0, "
        f"black -1): {esc(fmt_score(verdict_rho))}. A negative value means the score order does not reproduce "
        "the black / not-recommended ordering.</li>",
        "</ul>",
        "<p><strong>Where the Evidence-only order disagrees with the labels, named plainly:</strong> "
        f"black channels in the Evidence-only top 10: {esc(', '.join(top10_black) or 'none')}; gray channels "
        f"in that top 10: {esc(', '.join(top10_gray) or 'none')}. "
        f"In the main list, black channels are: {esc(', '.join(main_black) or 'none')}; "
        f"the gate keeps {esc(', '.join(too_rule_names) or 'no rule channels')} out of the main list. "
        + (
            "In Evidence-only order, " + "; ".join(gray_above_notes) + ". "
            if gray_above_notes
            else "No gray channel ranks above a black channel in Evidence-only order. "
        )
        + "The black label stays not recommended; the main list still contains black channels because "
        "they are the only channels with at least 3 counted tested rules in this data. "
        "Labels are not changed.</p>",
        '<h2>Main ranked list (at least 3 counted tested rules)</h2>',
        '<p class="muted">Rank is the main list position. <strong>Evidence only</strong> is the position '
        "among all channels by the evidence score alone if labels and the evidence gate are ignored. "
        "The current label is shown beside every row and is unchanged.</p>",
        _ranking_table_header("Rank"),
    ]
    for row in main_rows:
        parts.append(_ranking_row_html(row, True))
    parts.append("</tbody></table></div>")
    parts.append('<h2>Numbers behind the top 10 (Evidence only)</h2>')
    parts.append(
        '<p class="muted">One short line per channel in the top 10 by Evidence only. The main list '
        f"has {esc(main_count)} channels because of the 3-rule gate; rows marked too little evidence come "
        "from the separate table below.</p>"
    )
    parts.append('<ul class="ranking-lines">')
    for row in top10:
        gate = "main" if row.get("evidence_gate") == "main" else "too little evidence"
        gate_text = (
            f"main #{row.get('rank')}" if gate == "main" else "too little evidence"
        )
        band = str(row.get("current_band") or "gray")
        rules = int(row.get("counted_rules") or 0)
        if rules > 0:
            top_rule_word = "rule" if rules == 1 else "rules"
            detail = (
                f"{esc(fmt_int(rules))} {top_rule_word}; {esc(fmt_pct(row.get('share_pf_gt1_both')))} PF &gt;1 at both "
                f"5 &amp; 2 bp; median PF {esc(fmt_pf(row.get('median_pf_5bp')))} at 5 bp and "
                f"{esc(fmt_pf(row.get('median_pf_2bp')))} at 2 bp; shrink "
                f"{float(row.get('backtest_shrink') or 0):.2f}; forward "
                f"{float(row.get('forward_record_score') or 0):.1f}; claims "
                f"{float(row.get('claim_volume_score') or 0):.1f}; coverage "
                f"{float(row.get('data_coverage_score') or 0):.1f}"
            )
        else:
            detail = (
                "0 rules; forward "
                f"{float(row.get('forward_record_score') or 0):.1f}; claims "
                f"{float(row.get('claim_volume_score') or 0):.1f}; coverage "
                f"{float(row.get('data_coverage_score') or 0):.1f}; no tested skill evidence"
            )
        parts.append(
            f"<li><strong>Ev. #{esc(fmt_int(row.get('evidence_only_rank')))} "
            f"({esc(gate_text)}), {esc(row.get('channel'))} ({esc(band)}, score "
            f"{esc(fmt_score(row.get('evidence_score')))}):</strong> {detail}.</li>"
        )
    parts.append("</ul>")
    parts.append('<h2>Too little evidence (fewer than 3 counted tested rules)</h2>')
    parts.append(
        '<p class="muted">These channels stay visible here. They have no main rank because they have '
        "fewer than 3 counted tested rules. Evidence only and every raw component are still shown.</p>"
    )
    parts.append(_ranking_table_header("Rank"))
    for row in too_rows:
        parts.append(_ranking_row_html(row, False))
    parts.append("</tbody></table></div>")
    parts.append(
        '<p class="muted">Ranking built from stored data only. No result is investment advice.</p>'
    )
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Forward-call audit page (Part 1)
# ---------------------------------------------------------------------------

def _short_text(value: Any, limit: int = 180) -> str:
    text = str(value or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _audit_channel_href(name: str, channel_id: str) -> str:
    try:
        return f"../channels/{channel_filename({'name': name, 'channel_id': channel_id})}"
    except SiteBuildError:
        return ""


def _audit_channel_link(
    name: str,
    channel_id: str,
    lookup: dict[tuple[str, str], tuple[str, str]] | None = None,
) -> str:
    if lookup is not None:
        if not channel_id and not name:
            return esc(name)
        return channel_link_html(lookup, "../", channel_id=channel_id, channel_name=name)
    if not channel_id:
        return esc(name)
    href = _audit_channel_href(name, channel_id)
    if href:
        return f'<a href="{esc(href)}">{esc(name)}</a>'
    return esc(name)


def _audit_rate_cell(horizon: dict[str, Any]) -> str:
    n = int(horizon.get("n") or 0)
    if n == 0 or horizon.get("hit_rate") is None:
        return "— (n=0)"
    return f"{esc(fmt_pct(horizon.get('hit_rate'), 1))} (n={esc(fmt_int(n))})"


def _audit_median_cell(horizon: dict[str, Any]) -> str:
    n = int(horizon.get("n") or 0)
    value = horizon.get("median_realised_return")
    if n == 0 or value is None:
        return "— (n=0)"
    return f"{esc(fmt_signed_pct(value, 2))} (n={esc(fmt_int(n))})"


def _audit_no_data_cell(no_data: int, calls: int) -> str:
    if calls <= 0:
        return "— (0/0)"
    share = no_data / calls
    return f"{esc(fmt_pct(share, 1))} ({esc(fmt_int(no_data))}/{esc(fmt_int(calls))})"


def _audit_channel_row_html(
    channel: dict[str, Any],
    horizon_meta: list[dict[str, Any]],
    lookup: dict[tuple[str, str], tuple[str, str]] | None = None,
) -> str:
    calls = int(channel.get("calls") or 0)
    cells = [
        _audit_channel_link(
            str(channel.get("channel") or ""),
            str(channel.get("channel_id") or ""),
            lookup,
        ),
        esc(fmt_int(calls)),
    ]
    for meta in horizon_meta:
        key = str(meta.get("key") or "")
        horizon = (channel.get("horizons") or {}).get(key) or {}
        cells.extend(
            [
                _audit_rate_cell(horizon),
                _audit_median_cell(horizon),
                _audit_no_data_cell(int(horizon.get("no_data") or 0), calls),
            ]
        )
    cells.append(
        _audit_no_data_cell(
            int(channel.get("calls_with_no_stored_data") or 0), calls
        )
    )
    return "<tr>" + "".join(f'<td class="num">{cell}</td>' if index >= 1 else f"<td>{cell}</td>" for index, cell in enumerate(cells)) + "</tr>"


def _audit_example_cell(row: dict[str, Any], key: str) -> str:
    if row.get(f"data_available_{key}") == "yes":
        return (
            f"{esc(fmt_signed_pct(row.get(f'realised_return_{key}'), 2))} "
            f"({esc(row.get(f'hit_{key}') or '—')})"
        )
    status = str(row.get(f"status_{key}") or "no data")
    return f'<span class="muted">— ({esc(status)})</span>'


def _audit_available_cell(row: dict[str, Any], horizon_meta: list[dict[str, Any]]) -> str:
    available = [str(m.get("key")) for m in horizon_meta if row.get(f"data_available_{m.get('key')}") == "yes"]
    if available:
        return esc(", ".join(available))
    statuses = sorted(
        {
            str(row.get(f"status_{m.get('key')}") or "no data")
            for m in horizon_meta
        }
    )
    return esc("none (" + ", ".join(statuses) + ")")


def _audit_source_cell(row: dict[str, Any]) -> str:
    url = str(row.get("source_url") or "").strip()
    title = _short_text(row.get("video_title") or row.get("video") or "Source", 90)
    if url:
        main = f'<a href="{esc(url)}">{esc(title)}</a>'
    else:
        main = esc(title)
    source_type = str(row.get("source_type") or "").strip()
    video = str(row.get("video") or "").strip()
    meta_bits = [bit for bit in (source_type, video) if bit]
    if meta_bits:
        main += f'<br><span class="muted">{esc(": ".join(meta_bits))}</span>'
    return main


def _audit_rate_with_n(horizon: dict[str, Any]) -> str:
    n = int(horizon.get("n") or 0)
    hits = int(horizon.get("hits") or 0)
    if n == 0 or horizon.get("hit_rate") is None:
        return "— (n=0)"
    return f"{esc(fmt_pct(horizon.get('hit_rate'), 1))} (n={esc(fmt_int(n))}; {esc(fmt_int(hits))} hits)"


def _litmus_pf(value: Any) -> str:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "—"
    if 0 < num < 0.01:
        return f"{num:.4f}"
    return f"{num:.2f}"


def _litmus_ret(value: Any) -> str:
    try:
        return f"{float(value):+.2f}%"
    except (TypeError, ValueError):
        return "—"


def render_litmus_cross_check_page(rows: list[dict[str, str]], sample: dict[str, Any]) -> str:
    total = len(rows)
    evaluated = int(sample.get("sample_size_evaluated") or len(sample.get("tests") or []))
    a5 = sum(1 for row in rows if row.get("agree_5bp") == "agree")
    a2 = sum(1 for row in rows if row.get("agree_2bp") == "agree")
    pct5 = 100.0 * a5 / total if total else 0.0
    pct2 = 100.0 * a2 / total if total else 0.0
    disagree = [row for row in rows if not (row.get("agree_5bp") == "agree" and row.get("agree_2bp") == "agree")]
    cause_by_claim = {
        "f2f52b2c779f8afa": "costs",
        "be9d4d7f6dda0615": "costs",
        "f63879c3060fa6dc": "entry/exit timing and stop handling",
    }
    causes = {
        "costs": sum(1 for row in disagree if cause_by_claim.get(row.get("our_claim_id")) == "costs"),
        "entry/exit timing and stop handling": sum(1 for row in disagree if cause_by_claim.get(row.get("our_claim_id")) == "entry/exit timing and stop handling"),
    }
    parts = [
        '<p class="back"><a href="../strategies.html">← Back to Strategies and ideas</a></p>',
        f"<h1>{esc(LITMUS_TITLE)}</h1>",
        "<p><strong>This is a comparison of two engines, not proof that either engine is right.</strong> "
        "litmustrade keeps the exact rules behind its numbers in a paid report; we did not access it. Each rule here comes from "
        "a creator's free public statement, and every source and missing piece is recorded in the sample list.</p>",
        f"<p class=\"family-summary\"><strong>Sample:</strong> {evaluated} candidate tests/rules evaluated; "
        f"<strong>{total}</strong> runnable tests run at 5 bp and 2 bp per side through the normal batch runner. "
        f"The other {max(0, evaluated - total)} are recorded as not runnable with the exact missing piece.</p>",
        f"<p class=\"family-summary\"><strong>Agree rate:</strong> at 5 bp per side, <strong>{a5} of {total} ({pct5:.1f}%)</strong> agree; "
        f"at 2 bp per side, <strong>{a2} of {total} ({pct2:.1f}%)</strong> agree. A test agrees when our profit factor is above 1 "
        "with at least 20 trades and litmustrade reports a positive after-cost result.</p>",
        "<p class=\"muted\">Universe, timeframe, stored data, sizing and the 5 bp / 2 bp cost settings are unchanged; no label, "
        "threshold, fee, cost, cap or multiple-testing N was changed.</p>",
        "<h2>Every disagreeing rule and the reason</h2>",
    ]
    if disagree:
        parts.append('<div class="table-wrap"><table class="strategy-table"><thead><tr>'
                     '<th>Creator</th><th>Rule</th><th>Market</th><th>Our claim</th><th>Their result</th>'
                     '<th class="num">Trades</th><th class="num">PF 5 bp</th><th class="num">Return 5 bp</th>'
                     '<th class="num">PF 2 bp</th><th class="num">Return 2 bp</th><th>Comparison</th><th>Reason</th>'
                     '</tr></thead><tbody>')
        for row in disagree:
            parts.append(
                "<tr>"
                f"<td>{esc(row.get('creator'))}</td><td>{esc(row.get('rule'))}</td><td>{esc(row.get('market'))}</td>"
                f"<td>{esc(row.get('our_claim_id'))}</td><td>{esc(row.get('their_reported_result'))}</td>"
                f"<td class=\"num\">{esc(row.get('our_trades'))}</td>"
                f"<td class=\"num\">{esc(_litmus_pf(row.get('our_pf_5bp')))}</td>"
                f"<td class=\"num\">{esc(_litmus_ret(row.get('our_total_return_5bp')))}</td>"
                f"<td class=\"num\">{esc(_litmus_pf(row.get('our_pf_2bp')))}</td>"
                f"<td class=\"num\">{esc(_litmus_ret(row.get('our_total_return_2bp')))}</td>"
                f"<td>{esc(row.get('comparison'))}</td><td>{esc(row.get('reason'))}</td>"
                "</tr>"
            )
        parts.append("</tbody></table></div>")
    else:
        parts.append("<p>No disagreements.</p>")
    parts.append("<h2>Findings: causes of disagreement</h2>")
    parts.append(
        "<ul>"
        f"<li><strong>Costs / tick size — {causes['costs']} disagreements.</strong> Pursuit of Edge TQQQ is a split-adjusted "
        "TQQQ cost/tick-size artifact at 0.01 tick (PF 0.0037 at 5 bp, 0.0047 at 2 bp); the cost settings were left unchanged for Just. "
        "Jonee de Leon's S&amp;P 500 test is cost-sensitive: PF 0.90 at 5 bp and 1.05 at 2 bp, so it agrees at 2 bp.</li>"
        f"<li><strong>Entry/exit timing and stop handling — {causes['entry/exit timing and stop handling']} disagreement.</strong> "
        "Jonee de Leon on Nasdaq 100 is PF 0.82 at 5 bp and 0.93 at 2 bp with negative total return against litmustrade's "
        "+281% compounded; the trailing-stop and close-below-10-EMA exit handling is the likely gap.</li>"
        "<li><strong>Data source — 0 sole-cause disagreements (1 overlap).</strong> SPY and QQQ use the same stored Yahoo daily "
        "bars as v1; the only data-source artifact is the split-adjusted TQQQ series in the cost item above.</li>"
        "<li><strong>Universe — 0 sole-cause disagreements.</strong> All 7 added QQQ market variants apply the same rule as their "
        "base; 6 of 7 agree at 5 bp, and the Jonee QQQ miss is counted under exit/stop handling.</li>"
        "<li><strong>Position sizing — 0 disagreements.</strong> Every run keeps the repo's fixed-risk 1% equity, no-leverage "
        "sizing. litmustrade reports sum of trades, compounded or R multiples, so the comparison uses the profit-factor sign.</li>"
        f"<li><strong>Incomplete statement — 0 disagreements; {max(0, evaluated - total)} candidates not run.</strong> "
        "An incomplete rule is not run, so it cannot disagree; its exact missing piece is in the sample list and the full write-up.</li>"
        "</ul>"
    )
    parts.append(
        "<p>Control pair: StatOasis <code>Above SMA200</code> and LiberatedStockTrader's 200-day rule produce identical results "
        "in our engine on SPY (114 trades, PF 2.78) and QQQ (88 trades, PF 4.74), while litmustrade's two versions report different "
        "trade counts (127/111 vs 111/87). That points to entry/exit timing, universe and provider data differences between the "
        "two engines, not to one magic indicator.</p>"
    )
    parts.append("<h2>All runnable tests</h2>")
    parts.append('<div class="table-wrap"><table class="strategy-table"><thead><tr>'
                 '<th>Creator</th><th>Rule</th><th>Market</th><th class="num">Trades</th>'
                 '<th class="num">PF 5 bp / return</th><th class="num">PF 2 bp / return</th>'
                 '<th>Theirs</th><th>5 bp</th><th>2 bp</th></tr></thead><tbody>')
    for row in rows:
        parts.append(
            "<tr>"
            f"<td>{esc(row.get('creator'))}</td><td>{esc(row.get('rule'))}</td><td>{esc(row.get('market'))}</td>"
            f"<td class=\"num\">{esc(row.get('our_trades'))}</td>"
            f"<td class=\"num\">{esc(_litmus_pf(row.get('our_pf_5bp')))} / {esc(_litmus_ret(row.get('our_total_return_5bp')))}</td>"
            f"<td class=\"num\">{esc(_litmus_pf(row.get('our_pf_2bp')))} / {esc(_litmus_ret(row.get('our_total_return_2bp')))}</td>"
            f"<td>{esc(row.get('their_reported_result'))}</td><td>{esc(row.get('agree_5bp'))}</td><td>{esc(row.get('agree_2bp'))}</td>"
            "</tr>"
        )
    parts.append("</tbody></table></div>")
    parts.append(
        "<p><strong>Still not runnable from the 17 v1 Proof rules: 17 of 17.</strong> Their single missing pieces are listed "
        "in <code>docs/litmustrade-cross-check-v2.md</code>, with the full sample sources in "
        "<code>data/litmustrade/cross_check_v2_sample.yaml</code> and the results in <code>data/litmustrade/cross_check_v2.csv</code>.</p>"
    )
    parts.append(
        "<p><strong>This is a comparison of two engines, not proof that either engine is right.</strong> Agreement on a rule's "
        "sign is evidence that the two implementations broadly agree; disagreement locates a rule, a cost assumption or an "
        "execution detail to inspect.</p>"
    )
    return "\n".join(parts)


def render_forward_audit_page(
    audit: dict[str, Any],
    lookup: dict[tuple[str, str], tuple[str, str]] | None = None,
) -> str:
    summary = audit.get("summary") or {}
    channels = summary.get("channels") or []
    horizon_meta = summary.get("horizons") or [
        {"key": "1w", "label": "1 week", "trading_days": 5},
        {"key": "1m", "label": "1 month", "trading_days": 21},
        {"key": "1q", "label": "1 quarter", "trading_days": 63},
        {"key": "1y", "label": "1 year", "trading_days": 252},
    ]
    totals = summary.get("totals") or {}
    calls = int(summary.get("calls_audited") or 0)
    no_stored = int(summary.get("calls_with_no_stored_data") or 0)
    through = str(summary.get("price_data_through") or "unknown")
    parts = [
        '<p class="back"><a href="../creators.html">← Creators: who to follow</a></p>',
        f"<h1>{esc(FORWARD_AUDIT_TITLE)}</h1>",
        f"<p>Every stored forward call is recomputed from the stored daily price bars: "
        f"<strong>{esc(fmt_int(calls))}</strong> calls audited; <strong>{esc(fmt_int(no_stored))}</strong> "
        "calls have no stored data at any horizon. Price data through "
        f"<strong>{esc(through)}</strong>. This page is a separate audit beside the existing forward "
        "bands; it does not change any label, band, threshold or cost.</p>",
        "<p><strong>Definition (the same one the existing forward bands use):</strong> entry is the "
        "<strong>open</strong> of the first stored daily bar strictly after the call date. The horizon "
        "exits at the <strong>close</strong> of the 5th (1 week), 21st (1 month), 63rd (1 quarter) or "
        "252nd (1 year) trading bar after the call date. Realised return = exit close / entry open - 1, "
        "the raw price move of the named ticker. A call is a <strong>hit</strong> when its directional "
        "return is above 0 (raw return for a long call, negative raw return for a short call); otherwise "
        "it is a <strong>miss</strong>. The full definition is in <code>docs/forward-returns.md</code> "
        "and <code>docs/forward-audit.md</code>.</p>",
        '<p class="muted">No fees or slippage are applied to forward returns. The 5 bp and 2 bp cost '
        "levels apply only to the backtests and are not part of this forward audit; the existing 5 bp "
        "and 2 bp backtest numbers are unchanged.</p>",
        '<h2>Per-channel audit</h2>',
        '<p class="muted">Calls = stored deduplicated forward calls. Hit rate = hits divided by scored '
        "calls at that horizon. Median realised return = median raw price move of the ticker at that "
        "horizon (not sign-flipped for a short). No data = calls without a scored result at that "
        "horizon. Calls with no stored data = calls with no scored result at any of the four horizons. "
        "Open (exit after the newest stored bar), no_next_bar, missing price and missing benchmark count "
        "as no stored data.</p>",
        '<div class="table-wrap"><table><thead><tr>',
        '<th rowspan="2">Channel</th><th rowspan="2" class="num">Calls</th>',
    ]
    for meta in horizon_meta:
        label = str(meta.get("label") or meta.get("key") or "")
        days = meta.get("trading_days")
        day_text = f" ({esc(fmt_int(days))} trading days)" if days is not None else ""
        parts.append(f'<th colspan="3">{esc(label)}{day_text}</th>')
    parts.append('<th rowspan="2" class="num">Calls with no stored data</th>')
    parts.append("</tr><tr>")
    for _meta in horizon_meta:
        parts.append(
            '<th class="num">Hit rate</th><th class="num">Median realised return</th>'
            '<th class="num">No data</th>'
        )
    parts.append("</tr></thead><tbody>")
    if channels:
        for channel in channels:
            parts.append(_audit_channel_row_html(channel, horizon_meta, lookup))
        total_row = {
            "channel": "All channels",
            "channel_id": "",
            "calls": totals.get("calls", calls),
            "calls_with_no_stored_data": totals.get("calls_with_no_stored_data", no_stored),
            "horizons": totals.get("horizons") or {},
        }
        total_html = _audit_channel_row_html(total_row, horizon_meta, lookup)
        total_html = total_html.replace(
            f"<td>{esc('All channels')}</td>",
            f"<td><strong>{esc('All channels')}</strong></td>",
            1,
        )
        parts.append(total_html)
    else:
        parts.append('<tr><td colspan="14">No stored forward calls found.</td></tr>')
    parts.append("</tbody></table></div>")

    examples = summary.get("examples") or []
    channel_ids = {
        str(channel.get("channel") or ""): str(channel.get("channel_id") or "")
        for channel in channels
    }
    parts.extend(
        [
            "<h2>20 example calls checked</h2>",
            f"<p>{esc(summary.get('example_rule') or 'Examples of the biggest right and biggest wrong calls at 1 week.')}</p>",
            '<p class="muted">Each row shows the realised raw return and hit/miss at all four horizons. '
            "A dash with a status means there was no stored data for that horizon. Every channel name links "
            "to its channel page.</p>",
            '<div class="table-wrap"><table><thead><tr>',
            "<th>Example</th><th>Channel</th><th>Video / source</th><th>Call date</th><th>Ticker</th>"
            "<th>Direction</th><th>Target or claim text</th>"
            + "".join(
                f'<th class="num">{esc(str(meta.get("label") or meta.get("key")))} return (hit/miss)</th>'
                for meta in horizon_meta
            )
            + "<th>Data available</th>",
            "</tr></thead><tbody>",
        ]
    )
    if examples:
        for example in examples:
            group = str(example.get("example_group") or "example").capitalize()
            rank = example.get("example_rank") or ""
            channel_name = str(example.get("channel") or "")
            channel_id = channel_ids.get(channel_name) or str(example.get("channel_id") or "")
            cells = [
                f"{esc(group)} #{esc(rank)}",
                _audit_channel_link(channel_name, channel_id, lookup),
                _audit_source_cell(example),
                esc(example.get("call_date") or ""),
                esc(example.get("ticker") or ""),
                esc(example.get("direction") or ""),
                esc(_short_text(example.get("target_or_claim_text"), 180)),
            ]
            cells.extend(
                _audit_example_cell(example, str(meta.get("key"))) for meta in horizon_meta
            )
            cells.append(_audit_available_cell(example, horizon_meta))
            parts.append(
                "<tr>"
                + "".join(
                    f'<td class="num">{cell}</td>' if index in (3, 4, 5) or 7 <= index < 7 + len(horizon_meta) else f"<td>{cell}</td>"
                    for index, cell in enumerate(cells)
                )
                + "</tr>"
            )
    else:
        parts.append('<tr><td colspan="13">No scored 1-week calls to show as examples.</td></tr>')
    parts.append("</tbody></table></div>")

    findings = summary.get("findings") or {}
    beat = findings.get("coin_flip_beat") or []
    not_beat = findings.get("coin_flip_not_beat") or []
    no_1w = findings.get("no_1w_data") or []
    contradictions = findings.get("contradictions") or []

    def say_channels(items: list[dict[str, Any]], horizon_key: str = "1w") -> str:
        if not items:
            return "None."
        rendered = []
        for channel in items:
            horizon = (channel.get("horizons") or {}).get(horizon_key) or {}
            text = f"<strong>{esc(channel.get('channel'))}</strong>: {_audit_rate_with_n(horizon)}"
            if int(horizon.get("n") or 0) < 30:
                text += " — thin sample (n &lt; 30)"
            rendered.append(text)
        return "; ".join(rendered) + "."

    pooled_bits = []
    for meta in horizon_meta:
        key = str(meta.get("key") or "")
        stats = (totals.get("horizons") or {}).get(key) or {}
        pooled_bits.append(
            f"{esc(str(meta.get('label') or key))}: {_audit_rate_with_n(stats)}"
        )
    no_1w_parts = []
    for channel in no_1w:
        count = int(channel.get("calls") or 0)
        word = "call" if count == 1 else "calls"
        no_1w_parts.append(
            f"<strong>{esc(channel.get('channel'))}</strong> "
            f"({esc(fmt_int(count))} {word}, 0 scored at 1 week)"
        )
    no_1w_text = "; ".join(no_1w_parts) + "." if no_1w_parts else "None."
    parts.extend(
        [
            "<h2>Findings</h2>",
            f"<p class=\"muted\">{esc(findings.get('coin_flip_rule') or '')} "
            f"{esc(findings.get('contradiction_rule') or '')} The existing confidence minimum "
            "is 30 scored calls at a horizon; a smaller sample is marked thin and is only the "
            "number observed. Channels without a 1-year scored call are not compared.</p>",
            f"<p><strong>Pooled across all audited calls:</strong> {'; '.join(pooled_bits)}.</p>",
            "<h3>1 week against a coin flip</h3>",
            f"<p><strong>Beat a coin flip at 1 week (hit rate above 50%):</strong> {say_channels(beat)}</p>",
            f"<p><strong>Did not beat a coin flip at 1 week (hit rate 50% or below):</strong> {say_channels(not_beat)}</p>",
            f"<p><strong>No scored 1-week call:</strong> {no_1w_text}</p>",
            "<h3>1 year against 1 week</h3>",
        ]
    )
    if contradictions:
        parts.append("<ul>")
        for item in contradictions:
            week = item.get("week") or {}
            year = item.get("year") or {}
            thin_bits = []
            if int(week.get("n") or 0) < 30:
                thin_bits.append(f"1 week n={fmt_int(week.get('n'))} &lt; 30")
            if int(year.get("n") or 0) < 30:
                thin_bits.append(f"1 year n={fmt_int(year.get('n'))} &lt; 30")
            thin_note = (
                f" Thin sample: {', '.join(thin_bits)}." if thin_bits else ""
            )
            parts.append(
                f"<li><strong>{esc(item.get('channel'))}</strong>: 1 week {_audit_rate_with_n(week)} "
                f"vs 1 year {_audit_rate_with_n(year)}.{thin_note}</li>"
            )
        parts.append("</ul>")
    else:
        parts.append("<p>None.</p>")
    parts.append(f'<p class="muted">Audit built from stored data only. {esc(DISCLAIMER)}</p>')
    return "\n".join(parts)


def family_filename(family_id: str) -> str:
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", str(family_id).strip()).strip("-._")
    if not base:
        base = "family-" + hashlib.sha1(str(family_id).encode("utf-8")).hexdigest()[:10]
    return f"{base}.html"


def render_strategies_page(
    counts: dict[str, int],
    strategy_rows: list[dict[str, Any]],
    family_plugins: dict[str, Any] | None = None,
    litmus_available: bool = False,
    what_survives_count: int | None = None,
) -> str:
    family_ids: dict[str, str] = {}
    for family in (family_plugins or {}).get("families") or []:
        if family.get("name") and family.get("id"):
            family_ids.setdefault(str(family["name"]), str(family["id"]))
    families_count = len((family_plugins or {}).get("families") or [])
    if not families_count:
        families_count = len({row["family"] for row in strategy_rows})
    family_word = "family" if families_count == 1 else "families"
    parts = [
        '<p class="back"><a href="index.html">← Home</a></p>',
        f"<h1>{esc(PART2_TITLE)}</h1>",
        "<p>Part 2: the strategy and the idea. One row per tested strategy, ordered by evidence strength, "
        "best first. Each row shows the rule, its family, the numbers that can be changed and the values "
        "used, the result at 5 bp and 2 bp per side, the trade count, and the creator names that said it "
        "(each links to the creator page).</p>",
        f'<p class="family-summary"><strong>The site tests {len(strategy_rows)} different rules '
        f'grouped into {families_count} {family_word}.</strong></p>',
        (
            f'<p class="row-link"><a href="{LITMUS_FILE}">{esc(LITMUS_TITLE)} →</a> '
            "A wider cross-check of 21 free-stated rules against litmustrade, with every disagreeing rule and its reason.</p>"
            if litmus_available else ""
        ),
        (
            f'<p class="row-link"><a href="{WHAT_SURVIVES_FILE}">{esc(WHAT_SURVIVES_TITLE)} →</a> '
            f"All {what_survives_count} counted rules grouped by timeframe, asset class, direction, holding time "
            "and stop type, with the traits that separate the rules that pass from the rules that fail.</p>"
            if what_survives_count else ""
        ),
        f'<p class="muted">{STRENGTH_WORDING}</p>',
        f'<p class="muted">{FAMILY_PLUG_NOTE}</p>',
        '<div class="table-wrap"><table class="strategy-table">',
        "<thead><tr><th>#</th><th>Strategy</th><th>Family</th><th>What the rule is</th>"
        "<th>Numbers that can be changed (value used)</th><th class=\"num\">Trades</th>"
        "<th class=\"num\">5 bp result (PF / return)</th><th class=\"num\">2 bp result (PF / return)</th>"
        "<th>Evidence score</th><th>What the number means</th><th>Creator</th></tr></thead><tbody>",
    ]
    for rank, row in enumerate(strategy_rows, start=1):
        score = row["score"]
        meaning = (
            f"{_strength_word(score).capitalize()}: score {fmt_score(score)} of 100, "
            f"{_claim_status_note(row['claim'])}, {_claim_outcome_note(row['claim'])}."
        )
        if row["creator_file"]:
            creator = f'<a href="channels/{esc(row["creator_file"])}">{esc(row["creator_name"])}</a>'
        else:
            creator = esc(row["creator_name"])
        rule = esc(row["rule_line"])
        if len(rule) > 420:
            rule = rule[:417].rstrip() + "…"
        parts.append(
            "<tr>"
            f'<td class="num">{rank}</td>'
            f'<td><a href="strategies/{esc(row["claim_id"])}.html">{esc(row["title"])}</a>'
            f'<br><span class="muted">{esc(row["asset"])} {esc(row["timeframe"])} · {esc(row["claim_id"])}</span></td>'
            f'<td>{esc(row["family"])}</td>'
            f'<td>{rule}</td>'
            f'<td>{row["numbers_html"]}</td>'
            f'<td class="num">{esc(fmt_int(row["trades"]))}</td>'
            f'<td class="num">{esc(fmt_pf(row["profit_factor_5bp"]))} / {esc(fmt_signed_pct(row["total_return_5bp"]))}</td>'
            f'<td class="num">{esc(fmt_pf(row["profit_factor_2bp"]))} / {esc(fmt_signed_pct(row["total_return_2bp"]))}</td>'
            f'<td class="num">{esc(fmt_score(score))}</td>'
            f'<td>{esc(meaning)}</td>'
            f'<td>{creator}</td>'
            "</tr>"
        )
    parts.append("</tbody></table></div>")

    families: dict[str, list[dict[str, Any]]] = {}
    for row in strategy_rows:
        families.setdefault(row["family"], []).append(row)
    ordered = sorted(
        families.items(),
        key=lambda item: (-(item[1][0]["score"] if item[1][0]["score"] is not None else -1.0), item[0]),
    )
    parts.append("<h2>Strategies by family</h2>")
    parts.append(
        '<p class="muted">Families are ordered by their best evidence score; strategies in each family '
        "keep the same best-first order. " + FAMILY_PLUG_NOTE + "</p>"
    )
    for family, items in ordered:
        fid = family_ids.get(family)
        if fid:
            name_html = f'<a href="strategies/families/{esc(family_filename(fid))}">{esc(family)}</a>'
            parts.append(f'<section class="family-block"><h3>{name_html} ({len(items)})</h3>')
        else:
            parts.append(f'<section class="family-block"><h3>{esc(family)} ({len(items)})</h3>')
        parts.append(
            f'<p class="muted">Best evidence score: {esc(fmt_score(items[0]["score"]))} · '
            f'engine blocks (best row): {esc(items[0]["engine_blocks"])}</p>'
        )
        parts.append("<ul>")
        for item in items:
            parts.append(
                f'<li><a href="strategies/{esc(item["claim_id"])}.html">{esc(item["title"])}</a> '
                f'<span class="muted">— score {esc(fmt_score(item["score"]))}, '
                f'{esc(_claim_status_note(item["claim"]))}</span></li>'
            )
        parts.append("</ul></section>")
    parts.append(
        f'<p class="muted">Part 2: this index, {len(strategy_rows)} tested strategy pages, '
        f'and {counts["rule_cards"]} rule cards in total.</p>'
    )
    return "\n".join(parts)


def _var_key(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)


def _var_label(value: Any) -> str:
    if value is None:
        return "not set"
    return _fmt_param(value)


def _member_page_link(spec_id: str, cards: dict[str, str]) -> str:
    if spec_id in cards:
        return f'../{esc(spec_id)}.html'
    return f'../../specs/{esc(spec_id)}.html'


def collect_family_member_rows(
    family: dict[str, Any],
    strategy_by_id: dict[str, dict[str, Any]],
    summary_by_id: dict[str, Any],
    specs: dict[str, Any],
    cards: dict[str, str],
    lookup: dict[tuple[str, str], tuple[str, str]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw_id in family.get("members") or []:
        spec_id = str(raw_id)
        summary = summary_by_id.get(spec_id) or {}
        spec = specs.get(spec_id) or {}
        done = strategy_by_id.get(spec_id)
        status = str(summary.get("status") or spec.get("status") or "").strip().lower()
        if status == "ready":
            status = "done"
        if not status:
            status = "blocked" if (spec.get("blocked_reason") or spec.get("blocker")) else "unknown"
        title = str(pick(done.get("title") if done else None, summary.get("title"), spec.get("title"), spec_id))
        asset = pick(done.get("asset") if done else None, summary.get("asset"), spec.get("asset"), "—")
        timeframe = pick(done.get("timeframe") if done else None, summary.get("timeframe"), spec.get("timeframe"), "—")
        creator_name = pick(done.get("creator_name") if done else None, spec.get("channel"), summary.get("channel"), "—")
        creator_id = pick(spec.get("channel_id"), summary.get("channel_id"))
        if creator_name not in ("—", None) or creator_id:
            creator_html = channel_link_html(lookup, "../../", channel_id=creator_id, channel_name=creator_name)
        else:
            creator_html = "—"
        score: float | None = None
        pf5 = pf2 = ret5 = ret2 = None
        trades: Any = summary.get("trades")
        if status == "done" and done is not None:
            score = done["score"]
            pf5 = done["profit_factor_5bp"]
            pf2 = done["profit_factor_2bp"]
            ret5 = done["total_return_5bp"]
            ret2 = done["total_return_2bp"]
            trades = done["trades"]
        elif status == "done":
            pf5 = summary.get("profit_factor")
            ret5 = summary.get("total_return")
            pf2 = pick(summary.get("low_cost_profit_factor"), pf5)
            ret2 = pick(summary.get("low_cost_total_return"), ret5)
        rows.append(
            {
                "claim_id": spec_id,
                "title": title,
                "asset": str(asset),
                "timeframe": str(timeframe),
                "status": status,
                "score": score,
                "trades": trades,
                "profit_factor_5bp": pf5,
                "profit_factor_2bp": pf2,
                "total_return_5bp": ret5,
                "total_return_2bp": ret2,
                "creator_html": creator_html,
                "has_card": spec_id in cards,
            }
        )
    order = {"done": 0, "no_signal": 1, "unknown": 2, "blocked": 3}
    rows.sort(
        key=lambda row: (
            order.get(row["status"], 2),
            -(row["score"] if row["score"] is not None else -1.0),
            row["claim_id"],
        )
    )
    return rows


def _family_variables_table(family: dict[str, Any], cards: dict[str, str]) -> str:
    variables = family.get("variables") or []
    if not variables:
        return '<p class="muted">No changeable numbers are recorded for this family.</p>'
    parts = [
        '<div class="table-wrap"><table class="family-vars"><thead><tr>'
        "<th>Number that can be changed</th><th>Value used</th>"
        "<th>Other values seen in the family</th><th>Member specs that use each value</th>"
        "</tr></thead><tbody>"
    ]
    for var in variables:
        name = str(var.get("name") or "")
        default = var.get("default")
        values = var.get("values") or []
        members = var.get("members") or {}
        samples: dict[str, Any] = {}
        order: list[str] = []

        def add_value(value: Any) -> str:
            key = _var_key(value)
            if key not in samples:
                samples[key] = value
                order.append(key)
            return key

        default_key = add_value(default)
        for value in values:
            add_value(value)
        groups: dict[str, list[str]] = {key: [] for key in order}
        for spec_id, value in members.items():
            key = add_value(value)
            groups.setdefault(key, []).append(str(spec_id))
        others = [samples[key] for key in order if key != default_key]
        if others:
            others_html = ", ".join(f"<code>{esc(_var_label(value))}</code>" for value in others)
        else:
            others_html = '<span class="muted">None: all members use the same value.</span>'
        group_bits: list[str] = []
        for key in order:
            ids = groups.get(key) or []
            if not ids:
                continue
            links = ", ".join(
                f'<a href="{_member_page_link(spec_id, cards)}">{esc(spec_id)}</a>'
                for spec_id in sorted(ids)
            )
            group_bits.append(f"<div><code>{esc(_var_label(samples[key]))}</code>: {links}</div>")
        members_html = "".join(group_bits) or '<span class="muted">No member uses this number.</span>'
        parts.append(
            "<tr>"
            f"<td><code>{esc(name)}</code></td>"
            f"<td><code>{esc(_var_label(default))}</code></td>"
            f"<td>{others_html}</td>"
            f"<td>{members_html}</td>"
            "</tr>"
        )
    parts.append("</tbody></table></div>")
    return "".join(parts)


def render_family_page(
    family: dict[str, Any],
    member_rows: list[dict[str, Any]],
    cards: dict[str, str],
) -> str:
    fid = str(family.get("id") or "")
    name = str(family.get("name") or fid)
    rule = str(family.get("rule") or "").strip() or "The rule is shown in the member strategies below."
    status_counts = {"done": 0, "no_signal": 0, "blocked": 0}
    for row in member_rows:
        if row["status"] in status_counts:
            status_counts[row["status"]] += 1
    kind = str(family.get("kind") or "rule")
    kind_text = "Blocked family" if kind == "blocked" else "Rule family"
    parts = [
        '<p class="back"><a href="../../strategies.html">← Back to Strategies and ideas</a></p>',
        f"<h1>{esc(name)}</h1>",
        f'<p class="family-rule">{esc(rule)}</p>',
        '<dl class="stats family-stats">',
        f'<div><dt>Family id</dt><dd><code>{esc(fid)}</code></dd></div>',
        f'<div><dt>Kind</dt><dd>{esc(kind_text)}</dd></div>',
        f'<div><dt>Members</dt><dd>{len(member_rows)}</dd></div>',
        f'<div><dt>Done</dt><dd>{status_counts["done"]}</dd></div>',
        f'<div><dt>No signal</dt><dd>{status_counts["no_signal"]}</dd></div>',
        f'<div><dt>Blocked</dt><dd>{status_counts["blocked"]}</dd></div>',
        "</dl>",
        "<h2>Numbers that can be changed</h2>",
        '<p class="muted">One row per number that can be changed. “Value used” is the value most '
        "members use (the default). The other columns show the other values seen in this family and "
        "the member specs that use each value. Each member spec links to its strategy page, or to its "
        "spec page when it has no rule card.</p>",
        _family_variables_table(family, cards),
        "<h2>Member specs and results</h2>",
        '<p class="muted">Members with a result come first, best evidence score first. Results are '
        "shown at 5 bp and 2 bp per side as profit factor / total return. Blocked and no-signal "
        "members have no result.</p>",
    ]
    if not member_rows:
        parts.append('<p class="empty">No member specs are recorded for this family.</p>')
    else:
        parts.append(
            '<div class="table-wrap"><table class="family-members"><thead><tr>'
            "<th>Member strategy</th><th>Status</th><th class=\"num\">Trades</th>"
            "<th class=\"num\">5 bp result (PF / return)</th>"
            "<th class=\"num\">2 bp result (PF / return)</th>"
            "<th class=\"num\">Evidence score</th><th>Creator</th>"
            "</tr></thead><tbody>"
        )
        status_words = {"done": "Done", "no_signal": "No signal", "blocked": "Blocked"}
        for row in member_rows:
            link = _member_page_link(row["claim_id"], cards)
            status_text = status_words.get(row["status"], str(row["status"]).capitalize())
            if row["status"] == "done":
                result5 = f'{esc(fmt_pf(row["profit_factor_5bp"]))} / {esc(fmt_signed_pct(row["total_return_5bp"]))}'
                result2 = f'{esc(fmt_pf(row["profit_factor_2bp"]))} / {esc(fmt_signed_pct(row["total_return_2bp"]))}'
                trades_text = esc(fmt_int(row["trades"])) if row["trades"] is not None else "—"
                score_text = esc(fmt_score(row["score"])) if row["score"] is not None else "—"
            else:
                result5 = result2 = score_text = "—"
                trades_text = esc(fmt_int(row["trades"])) if row["trades"] is not None else "—"
            parts.append(
                "<tr>"
                f'<td><a href="{link}">{esc(row["title"])}</a>'
                f'<br><span class="muted">{esc(row["claim_id"])} · {esc(row["asset"])} {esc(row["timeframe"])}</span></td>'
                f"<td>{esc(status_text)}</td>"
                f'<td class="num">{trades_text}</td>'
                f'<td class="num">{result5}</td>'
                f'<td class="num">{result2}</td>'
                f'<td class="num">{score_text}</td>'
                f'<td>{row["creator_html"]}</td>'
                "</tr>"
            )
        parts.append("</tbody></table></div>")
    parts.append('<p class="back"><a href="../../strategies.html">← Back to Strategies and ideas</a></p>')
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Channel pages
# ---------------------------------------------------------------------------

def _card_link(claim_id: str, cards: dict[str, str], prefix: str = "../") -> str:
    if claim_id in cards:
        return f'<a href="{prefix}strategies/{esc(claim_id)}.html">Rule card</a>'
    return '<span class="muted">No rule card</span>'


def cluster_info_map(clusters_doc: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Map each claim id to its cluster's source-video info."""
    out: dict[str, dict[str, Any]] = {}
    if not isinstance(clusters_doc, dict):
        return out
    for cluster in clusters_doc.get("clusters") or []:
        if not isinstance(cluster, dict):
            continue
        count = cluster.get("source_video_count")
        if count is None:
            count = len(cluster.get("source_videos") or [])
        info = {
            "repeat_count": int(cluster.get("repeat_count") or 0),
            "source_video_count": int(count or 0),
            "latest_date": cluster.get("latest_date") or cluster.get("date"),
        }
        ids = [cluster.get("representative_claim_id")] + list(cluster.get("member_claim_ids") or [])
        for cid in ids:
            if cid:
                out[str(cid)] = info
    return out


def cluster_note(info: dict[str, Any] | None) -> str:
    """Short sentence: one rule, said in N videos."""
    if not info:
        return ""
    count = int(info.get("source_video_count") or 0)
    if count <= 0:
        count = 1
    return f"1 rule, said in {count} video{'s' if count != 1 else ''}"


def claim_result_text(claim: dict[str, Any]) -> str:
    excluded = claim.get("excluded_reason")
    if claim.get("counted") is False or excluded:
        reason = excluded or "excluded"
        if reason == "duplicate":
            duplicate_of = claim.get("duplicate_of")
            suffix = f" of {duplicate_of}" if duplicate_of else ""
            return f"Failed / excluded: duplicate{suffix}"
        if reason == "fewer_than_20_trades":
            return "Failed / excluded: fewer than 20 trades"
        if reason == "missing_spec":
            return "Failed / excluded: missing spec"
        return f"Failed / excluded: {reason}"
    if claim.get("winning") is False:
        return "Counted; failed (total return is not above 0)"
    return "Counted; winning rule"


def _render_forward_track_section(
    channel: dict[str, Any],
    band: str,
    forward: dict[str, Any],
    total_calls: int | None = None,
) -> str:
    parts: list[str] = []
    forward_channel = _find_forward_channel(forward, channel)
    horizons = forward.get("horizons") or [
        {"key": "1w", "label": "1 week", "trading_days": 5},
        {"key": "1m", "label": "1 month", "trading_days": 21},
        {"key": "1q", "label": "1 quarter", "trading_days": 63},
        {"key": "1y", "label": "1 year", "trading_days": 252},
    ]
    parts.append('<section class="forward-returns" id="forward-track-record">')
    parts.append("<h2>Forward track record (separate evidence)</h2>")
    if total_calls is not None:
        parts.append(f'<p class="muted">Total forward calls: {esc(fmt_int(total_calls))}</p>')
    parts.append(
        f'<p class="muted">{esc(FORWARD_SEPARATE_NOTE)} Forward band: gray when there are '
        f"fewer than {FORWARD_MIN_SCORED_CALLS} scored calls, red when the mean excess return "
        f"is above {FORWARD_MIN_MEAN_EXCESS_RETURN:g} and the hit rate is at least "
        f"{FORWARD_MIN_HIT_RATE * 100:.0f}%, black otherwise.</p>"
    )
    if forward_channel is None:
        parts.append('<p class="empty">No forward track record for this channel yet.</p>')
    else:
        ch_horizons = forward_channel.get("horizons") or {}
        parts.append('<div class="table-wrap"><table class="forward-bands">')
        parts.append(
            "<thead><tr><th>Horizon</th><th class=\"num\">Sample size (n)</th>"
            "<th class=\"num\">Hit rate</th><th class=\"num\">Mean excess return</th>"
            "<th>Forward band</th><th>Backtest band</th></tr></thead><tbody>"
        )
        for horizon in horizons:
            key = str(horizon.get("key") or "")
            label = str(horizon.get("label") or key)
            trading_days = horizon.get("trading_days")
            row = ch_horizons.get(key) or {}
            result = band_for_horizon(row)
            parts.append(
                "<tr>"
                f"<td>{esc(label)} ({esc(trading_days)} trading days)</td>"
                f'<td class="num">n={result["n"]}</td>'
                f'<td class="num">{esc(fmt_pct(result["hit_rate"], 1))}</td>'
                f'<td class="num">{esc(fmt_signed_pct(result["mean_excess_return"]))}</td>'
                f"<td>{forward_band_cell(row)}</td>"
                f"<td>{band_badge(band)}</td>"
                "</tr>"
            )
        parts.append("</tbody></table></div>")
    parts.append("</section>")
    return "\n".join(parts)


def render_untested_channel_page(
    channel: dict[str, Any],
    forward: dict[str, Any] | None = None,
    claims_count: int = 0,
) -> str:
    name = channel.get("name") or channel.get("channel_id") or "Unknown channel"
    forward_channel = _find_forward_channel(forward, channel)
    total_calls = 0
    if isinstance(forward_channel, dict):
        try:
            total_calls = int(forward_channel.get("calls") or 0)
        except (TypeError, ValueError):
            total_calls = 0
    parts = [
        '<p class="back"><a href="../creators.html">← Back to Creators: who to follow</a></p>',
        f"<h1>{esc(name)}</h1>",
        f'<p><span class="badge badge-gray">gray</span></p>',
        f'<p class="band-wording">{esc(BAND_WORDING["gray"])}</p>',
        f'<p class="reason"><strong>No tested rule yet:</strong> {esc(NO_TESTED_RULE_SENTENCE)}</p>',
        '<dl class="stats">',
        '<div><dt>Score</dt><dd>—</dd></div>',
        '<div><dt>Tested claims</dt><dd>0</dd></div>',
        '<div><dt>Total trades</dt><dd>0</dd></div>',
        f'<div><dt>Extracted claims</dt><dd>{esc(fmt_int(claims_count))}</dd></div>',
        f'<div><dt>Forward calls</dt><dd>{esc(fmt_int(total_calls))}</dd></div>',
        "</dl>",
    ]
    if isinstance(forward, dict):
        parts.append(_render_forward_track_section(channel, "gray", forward, total_calls))
    else:
        parts.append('<p class="empty">No forward track record for this channel yet.</p>')
    return "\n".join(parts)


def render_channel_page(
    channel: dict[str, Any],
    index: dict[str, Any],
    summary_by_id: dict[str, Any],
    specs: dict[str, Any],
    cards: dict[str, str],
    forward: dict[str, Any] | None = None,
    cluster_map: dict[str, dict[str, Any]] | None = None,
) -> str:
    band = band_of(channel)
    name = channel.get("name") or channel.get("channel_id") or "Unknown channel"
    tested = channel.get("tested_claims")
    try:
        tested_count = int(tested or 0)
    except (TypeError, ValueError):
        tested_count = 0
    claims = channel.get("claims") or []
    parts = [
        '<p class="back"><a href="../creators.html">← Back to Creators: who to follow</a></p>',
        f"<h1>{esc(name)}</h1>",
        f'<p><span class="badge badge-{band}">{esc(band)}</span></p>',
        f'<p class="band-wording">{esc(BAND_WORDING[band])}</p>',
        '<dl class="stats">',
        f'<div><dt>Score (5 bp headline)</dt><dd>{esc(fmt_score(channel.get("score")))}</dd></div>',
        f'<div><dt>Band (5 bp headline)</dt><dd>{band_badge(band)}</dd></div>',
        f'<div><dt>Score (2 bp)</dt><dd>{esc(fmt_score(channel.get("score_2bp", channel.get("score"))))}</dd></div>',
        f'<div><dt>Band (2 bp)</dt><dd>{band_badge(str(channel.get("band_2bp") or band))}</dd></div>',
        f'<div><dt>Tested claims</dt><dd>{esc(tested if tested is not None else "—")}</dd></div>',
        f'<div><dt>Total trades</dt><dd>{esc(fmt_int(channel.get("total_trades")))}</dd></div>',
        f'<div><dt>Winning claims</dt><dd>{esc(fmt_int(channel.get("winning_claims")))}</dd></div>',
        "</dl>",
        f'<p class="reason"><strong>Band reason (5 bp headline):</strong> {esc(channel.get("reason") or "No reason recorded.")}</p>',
        f'<p class="reason"><strong>Band reason (2 bp optimistic):</strong> {esc(channel.get("reason_2bp") or channel.get("reason") or "No reason recorded.")}</p>',
        f'<p class="defaults-note">Default interpretations: {esc(fmt_int(channel.get("defaults_used", 0)))} of {tested_count} tested claims use defaults.</p>',
    ]
    if tested_count < SMALL_SAMPLE_CLAIMS:
        parts.append(
            '<p class="small-sample">Fewer than 5 tested claims: this band rests on '
            f"{tested_count} tested claim{'s' if tested_count != 1 else ''}.</p>"
        )

    if isinstance(forward, dict):
        parts.append(_render_forward_track_section(channel, band, forward))

    parts.append('<h2>Strategies tested because of this creator</h2>')
    if not claims:
        parts.append('<p class="empty">No tested rules yet.</p>')
    else:
        parts.append('<div class="table-wrap"><table>')
        parts.append(
            "<thead><tr>"
            "<th>Rule</th><th>Asset</th><th>Timeframe</th><th class=\"num\">Trades</th>"
            "<th class=\"num\">Win rate</th><th class=\"num\">Profit factor</th>"
            "<th class=\"num\">Return</th><th class=\"num\">Max drawdown</th>"
            "<th class=\"num\">Legacy random percentile</th>"
            "<th class=\"num\">Matched-exit percentile (scored)</th>"
            "<th class=\"num\">Score (5 bp)</th><th class=\"num\">Return (2 bp)</th>"
            "<th class=\"num\">Profit factor (2 bp)</th>"
            "<th class=\"num\">Legacy random percentile (2 bp)</th>"
            "<th class=\"num\">Matched-exit percentile (2 bp, scored)</th>"
            "<th class=\"num\">Score (2 bp)</th><th>Rule source</th>"
            "<th>Result / why it failed</th><th>Rule card</th>"
            "</tr></thead><tbody>"
        )
        for claim in claims:
            claim_id = str(claim.get("claim_id") or "")
            summary_row = summary_by_id.get(claim_id, {})
            spec = specs.get(claim_id, {})
            title = pick(claim.get("title"), summary_row.get("title"), spec.get("title"), claim_id)
            asset = pick(claim.get("asset"), summary_row.get("asset"), spec.get("asset"), "—")
            timeframe = pick(claim.get("timeframe"), summary_row.get("timeframe"), spec.get("timeframe"), "—")
            trades = pick(claim.get("trades"), summary_row.get("trades"))
            win_rate = pick(summary_row.get("win_rate"), claim.get("win_rate"))
            profit_factor = pick(claim.get("profit_factor"), summary_row.get("profit_factor"))
            total_return = pick(claim.get("total_return"), summary_row.get("total_return"))
            max_drawdown = pick(claim.get("max_drawdown"), summary_row.get("max_drawdown"))
            percentile = pick(
                claim.get("random_control_percentile"),
                summary_row.get("random_control_percentile"),
            )
            matched_percentile = pick(
                claim.get("matched_exit_random_control_percentile"),
                summary_row.get("matched_exit_random_control_percentile"),
                percentile,
            )
            score_5bp = pick(claim.get("score"), summary_row.get("claim_score"))
            total_return_2bp = pick(
                claim.get("total_return_2bp"),
                summary_row.get("low_cost_total_return"),
                total_return,
            )
            profit_factor_2bp = pick(
                claim.get("profit_factor_2bp"),
                summary_row.get("low_cost_profit_factor"),
                profit_factor,
            )
            percentile_2bp = pick(
                claim.get("random_control_percentile_2bp"),
                summary_row.get("low_cost_random_control_percentile"),
                percentile,
            )
            matched_percentile_2bp = pick(
                claim.get("matched_exit_random_control_percentile_2bp"),
                summary_row.get("low_cost_matched_exit_random_control_percentile"),
                claim.get("matched_exit_random_control_percentile"),
                summary_row.get("matched_exit_random_control_percentile"),
                percentile_2bp,
            )
            score_2bp = pick(claim.get("score_2bp"), score_5bp)
            rule_source = pick(
                claim.get("rule_source"),
                summary_row.get("rule_source"),
                spec.get("rule_source"),
                "—",
            )
            is_default = claim.get("interpretation") == "default" or spec.get("interpretation") == "default"
            row_badge = f" {default_badge()}" if is_default else ""
            parts.append("<tr>")
            info = (cluster_map or {}).get(claim_id)
            if info is None and claim_id in specs:
                info = {"source_video_count": 1}
            note = cluster_note(info)
            note_html = f'<br><span class="muted">{esc(note)}</span>' if note else ""
            parts.append(
                f'<td><a href="../strategies/{esc(claim_id)}.html">{esc(title)}</a>'
                f'<br><span class="muted">{esc(claim_id)}</span>{row_badge}{note_html}</td>'
            )
            parts.append(f"<td>{esc(asset)}</td>")
            parts.append(f"<td>{esc(timeframe)}</td>")
            parts.append(f'<td class="num">{esc(fmt_int(trades))}</td>')
            parts.append(f'<td class="num">{esc(fmt_win_rate(win_rate))}</td>')
            parts.append(f'<td class="num">{esc(fmt_pf(profit_factor))}</td>')
            parts.append(f'<td class="num">{esc(fmt_pct(total_return))}</td>')
            parts.append(f'<td class="num">{esc(fmt_pct(max_drawdown))}</td>')
            parts.append(f'<td class="num">{esc(fmt_percentile(percentile))}</td>')
            parts.append(f'<td class="num">{esc(fmt_percentile(matched_percentile))}</td>')
            parts.append(f'<td class="num">{esc(fmt_score(score_5bp))}</td>')
            parts.append(f'<td class="num">{esc(fmt_pct(total_return_2bp))}</td>')
            parts.append(f'<td class="num">{esc(fmt_pf(profit_factor_2bp))}</td>')
            parts.append(f'<td class="num">{esc(fmt_percentile(percentile_2bp))}</td>')
            parts.append(f'<td class="num">{esc(fmt_percentile(matched_percentile_2bp))}</td>')
            parts.append(f'<td class="num">{esc(fmt_score(score_2bp))}</td>')
            parts.append(f"<td>{esc(rule_source)}</td>")
            parts.append(f"<td>{esc(claim_result_text(claim))}</td>")
            parts.append(f"<td>{_card_link(claim_id, cards)}</td>")
            parts.append("</tr>")
        parts.append("</tbody></table></div>")

    no_signal_ids = channel.get("no_signal_claims") or []
    if no_signal_ids:
        parts.append("<h2>No-signal rules (not scored)</h2>")
        parts.append('<p class="muted">These specs were run but produced no valid trade signal, so they are not in the score.</p>')
        parts.append('<div class="table-wrap"><table>')
        parts.append(
            "<thead><tr><th>Rule</th><th>Asset</th><th>Timeframe</th>"
            "<th class=\"num\">Signals</th><th class=\"num\">Rejected signals</th>"
            "<th>Rule source</th><th>Why there is no signal</th><th>Rule card</th></tr></thead><tbody>"
        )
        for claim_id in no_signal_ids:
            claim_id = str(claim_id)
            row = summary_by_id.get(claim_id, {})
            spec = specs.get(claim_id, {})
            title = pick(row.get("title"), spec.get("title"), claim_id)
            asset = pick(row.get("asset"), spec.get("asset"), "—")
            timeframe = pick(row.get("timeframe"), spec.get("timeframe"), "—")
            signals = pick(row.get("signal_count"), spec.get("signal_count"))
            rejected = pick(row.get("signals_rejected"), spec.get("signals_rejected"))
            rule_source = pick(row.get("rule_source"), spec.get("rule_source"), "—")
            try:
                signal_count = int(signals) if signals is not None else None
                rejected_count = int(rejected) if rejected is not None else None
            except (TypeError, ValueError):
                signal_count = rejected_count = None
            if signal_count == 0:
                why = "No entry signal was generated after applying the rule filters."
            elif rejected_count and signal_count and rejected_count >= signal_count:
                why = (
                    f"{signal_count} signal{'s' if signal_count != 1 else ''} generated, "
                    f"but {rejected_count} rejected before a valid trade."
                )
            elif signal_count is not None:
                why = f"{signal_count} signal{'s' if signal_count != 1 else ''} generated, but no valid trade was opened."
            else:
                why = "No valid trade signal."
            row_badge = f" {default_badge()}" if spec.get("interpretation") == "default" else ""
            parts.append(
                "<tr>"
                f"<td>{esc(title)}<br><span class=\"muted\">{esc(claim_id)}</span>{row_badge}</td>"
                f"<td>{esc(asset)}</td><td>{esc(timeframe)}</td>"
                f'<td class="num">{esc(fmt_int(signals))}</td>'
                f'<td class="num">{esc(fmt_int(rejected))}</td>'
                f"<td>{esc(rule_source)}</td><td>{esc(why)}</td>"
                f"<td>{_card_link(claim_id, cards)}</td>"
                "</tr>"
            )
        parts.append("</tbody></table></div>")

    blocked_ids = channel.get("blocked_claims") or []
    if blocked_ids:
        parts.append("<h2>Blocked rules (not tested)</h2>")
        parts.append('<p class="muted">These rules are blocked, so they are not tested and not scored.</p>')
        parts.append('<div class="table-wrap"><table>')
        parts.append(
            "<thead><tr><th>Rule</th><th>Asset</th><th>Timeframe</th><th>Rule source</th>"
            "<th>Blocker</th><th>Why it is blocked</th><th>Needed data</th><th>Rule card</th></tr></thead><tbody>"
        )
        for claim_id in blocked_ids:
            claim_id = str(claim_id)
            row = summary_by_id.get(claim_id, {})
            spec = specs.get(claim_id, {})
            title = pick(row.get("title"), spec.get("title"), claim_id)
            asset = pick(row.get("asset"), spec.get("asset"), "—")
            timeframe = pick(row.get("timeframe"), spec.get("timeframe"), "—")
            rule_source = pick(row.get("rule_source"), spec.get("rule_source"), "—")
            blocker = pick(row.get("blocker"), spec.get("blocker"), "—")
            blocked_reason = pick(row.get("blocked_reason"), spec.get("blocked_reason"), "—")
            needed = pick(row.get("needed_data"), spec.get("needed_data"))
            if isinstance(needed, (list, tuple)):
                needed_text = "; ".join(str(item) for item in needed)
            elif needed is None:
                needed_text = "—"
            else:
                needed_text = str(needed)
            parts.append(
                "<tr>"
                f"<td>{esc(title)}<br><span class=\"muted\">{esc(claim_id)}</span></td>"
                f"<td>{esc(asset)}</td><td>{esc(timeframe)}</td>"
                f"<td>{esc(rule_source)}</td><td>{esc(blocker)}</td>"
                f"<td>{esc(blocked_reason)}</td><td>{esc(needed_text)}</td>"
                f"<td>{_card_link(claim_id, cards)}</td>"
                "</tr>"
            )
        parts.append("</tbody></table></div>")

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Claim and spec pages
# ---------------------------------------------------------------------------

def render_claim_page(
    claim_id: str,
    row: dict[str, Any],
    spec: dict[str, Any],
    cards: dict[str, str],
    channel_lookup_map: dict[tuple[str, str], tuple[str, str]] | None = None,
) -> str:
    title = pick(row.get("title"), spec.get("title"), claim_id)
    status = pick(row.get("status"), spec.get("status"), "—")
    channel_html = channel_link_html(
        channel_lookup_map or {},
        "../",
        channel_id=pick(row.get("channel_id"), spec.get("channel_id")),
        channel_name=pick(row.get("channel"), spec.get("channel"), "—"),
    )
    parts = [
        '<p class="back"><a href="../strategies.html">← Back to Strategies and ideas</a></p>',
        f"<h1>Claim {esc(claim_id)} — {esc(title)}</h1>",
        '<dl class="stats">',
        f'<div><dt>Claim ID</dt><dd>{esc(claim_id)}</dd></div>',
        f'<div><dt>Channel</dt><dd>{channel_html}</dd></div>',
        f'<div><dt>Status</dt><dd>{esc(status)}</dd></div>',
        f'<div><dt>Asset</dt><dd>{esc(pick(row.get("asset"), spec.get("asset"), "—"))}</dd></div>',
        f'<div><dt>Timeframe</dt><dd>{esc(pick(row.get("timeframe"), spec.get("timeframe"), "—"))}</dd></div>',
        f'<div><dt>Rule source</dt><dd>{esc(pick(row.get("rule_source"), spec.get("rule_source"), "—"))}</dd></div>',
        f'<div><dt>Trades</dt><dd>{esc(fmt_int(pick(row.get("trades"), spec.get("trades"))))}</dd></div>',
        f'<div><dt>Profit factor (5 bp)</dt><dd>{esc(fmt_pf(pick(row.get("profit_factor"), spec.get("profit_factor"))))}</dd></div>',
        f'<div><dt>Profit factor (2 bp)</dt><dd>{esc(fmt_pf(pick(row.get("low_cost_profit_factor"), spec.get("profit_factor_2bp"))))}</dd></div>',
        "</dl>",
        f'<p><strong>Spec page:</strong> <a href="../specs/{esc(claim_id)}.html">{esc(claim_id)} spec</a></p>',
        f'<p><strong>Rule card:</strong> {_card_link(claim_id, cards)}</p>',
    ]
    source_url = pick(row.get("source_url"), spec.get("source_url"))
    if source_url:
        parts.append(f'<p><strong>Source:</strong> <a href="{esc(source_url)}">{esc(source_url)}</a></p>')
    quote = pick(row.get("claim_quote"), spec.get("claim_quote"))
    if quote:
        parts.append(f"<blockquote>{esc(quote)}</blockquote>")
    return "\n".join(parts)


def render_spec_page(
    claim_id: str,
    row: dict[str, Any],
    spec: dict[str, Any],
    cards: dict[str, str],
    channel_lookup_map: dict[tuple[str, str], tuple[str, str]] | None = None,
) -> str:
    title = pick(row.get("title"), spec.get("title"), claim_id)
    status = pick(row.get("status"), spec.get("status"), "—")
    spec_text = yaml.safe_dump(spec, allow_unicode=True, sort_keys=False) if spec else "not found"
    channel_html = channel_link_html(
        channel_lookup_map or {},
        "../",
        channel_id=pick(row.get("channel_id"), spec.get("channel_id")),
        channel_name=pick(row.get("channel"), spec.get("channel"), "—"),
    )
    parts = [
        '<p class="back"><a href="../strategies.html">← Back to Strategies and ideas</a></p>',
        f"<h1>Spec {esc(claim_id)} — {esc(title)}</h1>",
        '<dl class="stats">',
        f'<div><dt>Spec ID</dt><dd>{esc(claim_id)}</dd></div>',
        f'<div><dt>Channel</dt><dd>{channel_html}</dd></div>',
        f'<div><dt>Status</dt><dd>{esc(status)}</dd></div>',
        f'<div><dt>Asset</dt><dd>{esc(pick(row.get("asset"), spec.get("asset"), "—"))}</dd></div>',
        f'<div><dt>Timeframe</dt><dd>{esc(pick(row.get("timeframe"), spec.get("timeframe"), "—"))}</dd></div>',
        "</dl>",
        f'<p><strong>Claim page:</strong> <a href="../claims/{esc(claim_id)}.html">{esc(claim_id)} claim</a></p>',
        f'<p><strong>Rule card:</strong> {_card_link(claim_id, cards)}</p>',
        "<h2>Spec file</h2>",
        f"<pre><code>{esc(spec_text)}</code></pre>",
    ]
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Methods page
# ---------------------------------------------------------------------------

def render_methods(index: dict[str, Any], scoring_md: str) -> str:
    thresholds = index.get("thresholds") or {}
    red = thresholds.get("red_score", 65.0)
    black = thresholds.get("black_score", 40.0)
    min_claims = index.get("min_claims", 3)
    min_trades = index.get("min_trades", 100)
    min_winning = thresholds.get("min_winning_claims_red", 2)
    dup = thresholds.get("duplicate_penalty", 5.0)
    dup_cap = thresholds.get("max_duplicate_penalty", 20.0)
    attempts = index.get("multiple_testing_attempts", "N")
    parts = [
        '<p class="back"><a href="index.html">← Back to the red and black list</a></p>',
        "<h1>Methods</h1>",
        '<p>This page is rendered from <code>docs/scoring.md</code>. The scorecard numbers are generated; '
        "nothing on this site is a hand-picked list.</p>",
        '<section class="methods-summary">',
        "<h2>Rules at a glance</h2>",
        "<ul>",
        f"<li><strong>Black threshold:</strong> score below {esc(black)}.</li>",
        f"<li><strong>Red threshold:</strong> score at least {esc(red)} with at least {esc(min_winning)} counted winning claims (one winning claim never makes a channel red).</li>",
        f"<li><strong>Gray default:</strong> fewer than {esc(min_claims)} tested claims or fewer than {esc(min_trades)} total trades stays gray; a score between the thresholds or fewer than {esc(min_winning)} winning claims is also gray.</li>",
        f"<li><strong>Duplicate penalty:</strong> {esc(dup)} points per extra repeat of the same rule from the same video, capped at {esc(dup_cap)} points per channel.</li>",
        f"<li><strong>Multiple-testing correction:</strong> N = {esc(attempts)} backtest attempts; adjusted percentile p_adj = max(0, 1 - N * (1 - p)) where p is the matched-exit percentile (percentile vs random entries with the same exits). The legacy random percentile is kept in the scorecard JSON as the old control.</li>",
        "<li><strong>Costs:</strong> 0.05% fee per side, 1 tick of adverse slippage per fill, 1% equity risk per trade, notional capped at 1x equity.</li>",
        "<li><strong>Two cost levels:</strong> headline = 5 bp commission/fee per side plus 1 tick adverse slippage per fill; optimistic = 2 bp per side plus the same 1 tick slippage (round-trip fee 4 bp). A rule that only works at 2 bp is not a good rule. Headline stays the published number.</li>",
        "<li><strong>Every tracked channel has a page:</strong> a channel with no tested rule is gray and says so plainly; gray with no tested rule is an honest result, not a missing page.</li>",
        f"<li><strong>Disclaimer:</strong> {esc(DISCLAIMER)}</li>",
        "</ul>",
        "</section>",
        render_markdown(scoring_md),
    ]
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Build and verification
# ---------------------------------------------------------------------------

def write_channel_page(path: Path, page_html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page_html, encoding="utf-8")


def verify_channel_pages(
    index: dict[str, Any],
    site_dir: Path,
    extra_channels: list[dict[str, Any]] | None = None,
) -> None:
    """Fail loudly when any scorecard or tracked channel has no generated page."""
    missing: list[str] = []
    to_check = list(index.get("channels") or []) + list(extra_channels or [])
    for channel in to_check:
        name = channel.get("name") or "Unknown channel"
        channel_id = channel.get("channel_id") or "no channel id"
        try:
            filename = channel_filename(channel)
        except SiteBuildError as exc:
            missing.append(f"{name} ({channel_id}): {exc}")
            continue
        page_path = Path(site_dir) / "channels" / filename
        if not page_path.is_file() or page_path.stat().st_size == 0:
            missing.append(f"{name} ({channel_id}) -> channels/{filename}")
    if missing:
        raise SiteBuildError("missing channel page for: " + "; ".join(missing))


def _render_evidence_gap_fill_section(report: dict[str, Any]) -> list[str]:
    """Render the one-field fill before/after tables when the pass report exists."""
    gap = report.get("gap_fill") or {}
    if not isinstance(gap, dict) or not gap.get("before") or not gap.get("after"):
        return []
    summary = report.get("summary") or {}
    before = gap.get("before") or {}
    after = gap.get("after") or {}
    became = int(after.get("became_testable") or 0)
    after_total = int(summary.get("testable_claims") or 0)
    before_total = after_total - became
    current_testable = {
        str(row.get("channel") or ""): int(row.get("testable_claims") or 0)
        for row in report.get("channels") or []
    }
    gap_channel_names = {
        str(item.get("channel") or "") for item in gap.get("per_channel") or []
    }
    current_one_field_14 = sum(
        int(row.get("one_field_short_claims") or 0)
        for row in report.get("channels") or []
        if str(row.get("channel") or "") in gap_channel_names
    )
    unfilled_target = int(before.get("one_field_short_claims") or 0) - int(
        after.get("filled_claims") or 0
    )
    newer_near_complete = max(0, current_one_field_14 - unfilled_target)
    parts: list[str] = [
        "<h2>One-field gap fill pass (2026-12-31)</h2>",
        "<p>Deterministic fill of the one missing field in the <strong>674</strong> one-field-short "
        "claims of the 14 Too-little channels, using stored text only. Every fill keeps its exact "
        "quote, character span and span source in <code>field_sources[field]</code>; claim IDs stay "
        "unchanged. No rule card, spec, backtest, fetch or threshold change was made. Full "
        "per-claim evidence is in <code>data/claims/gap_fill_report.json</code>.</p>",
        '<div class="table-wrap"><table><thead><tr><th>Missing field group (schema names)</th>'
        '<th class="num">Before</th><th class="num">Filled</th><th class="num">Became testable</th>'
        '<th class="num">Stayed incomplete</th></tr></thead><tbody>',
    ]
    became_by_group = after.get("became_testable_by_group") or {}
    for item in gap.get("groups") or []:
        group = str(item.get("group") or "")
        parts.append(
            "<tr>"
            f"<td>{esc(group)}</td>"
            f'<td class="num">{esc(item.get("before") or 0)}</td>'
            f'<td class="num">{esc(item.get("filled") or 0)}</td>'
            f'<td class="num">{esc(became_by_group.get(group, 0))}</td>'
            f'<td class="num">{esc(item.get("stayed_incomplete") or 0)}</td>'
            "</tr>"
        )
    filled_claims = int(after.get("filled_claims") or 0)
    parts.append(
        "<tr><td><strong>Total</strong></td>"
        f'<td class="num"><strong>{esc(before.get("one_field_short_claims") or 0)}</strong></td>'
        f'<td class="num"><strong>{esc(filled_claims)}</strong></td>'
        f'<td class="num"><strong>{esc(became)}</strong></td>'
        f'<td class="num"><strong>{esc(after.get("stayed_incomplete") or 0)}</strong></td></tr>'
        "</tbody></table></div>"
    )
    parts.append(
        f"<p><strong>Testable claims (all tracked channels): {esc(before_total)} -&gt; "
        f"{esc(after_total)}</strong> (+{esc(became)}); extracted claims stay "
        f"<strong>{esc(summary.get('extracted_claims', 0))}</strong>. Pass baseline before the "
        "concurrent 2026-12-31 daily extract was 821 testable; this pass made 7 testable "
        "(821 -&gt; 828). The current-main comparison above includes the daily extract and "
        "litmustrade cross-check already merged on main; the same "
        f"+{esc(became)} fills give {esc(before_total)} -&gt; {esc(after_total)}. "
        f"One-field-short claims in these 14 channels: <strong>{esc(before.get('one_field_short_claims') or 0)}</strong> "
        f"targeted at pass start, {esc(unfilled_target)} unfilled targets left; current main shows "
        f"<strong>{esc(current_one_field_14)}</strong> ({esc(unfilled_target)} unfilled targets + "
        f"{esc(newer_near_complete)} newer near-complete claims added by the concurrent daily extract).</p>"
    )
    parts.extend(
        [
            '<div class="table-wrap"><table><thead><tr><th>Channel</th>'
            '<th class="num">Before one-field-short</th><th class="num">Filled</th>'
            '<th class="num">Became testable</th><th class="num">Before testable</th>'
            '<th class="num">After testable</th><th class="num">Stayed incomplete</th>'
            "</tr></thead><tbody>",
        ]
    )
    for item in gap.get("per_channel") or []:
        channel_name = str(item.get("channel") or "")
        gained = int(item.get("gained_testable") or 0)
        after_ch = current_testable.get(channel_name, int(item.get("after_testable") or 0))
        before_ch = after_ch - gained
        parts.append(
            "<tr>"
            f"<td>{esc(channel_name)}</td>"
            f'<td class="num">{esc(item.get("before_one_field_short") or 0)}</td>'
            f'<td class="num">{esc(item.get("filled_claims") or 0)}</td>'
            f'<td class="num">{esc(gained)}</td>'
            f'<td class="num">{esc(before_ch)}</td>'
            f'<td class="num">{esc(after_ch)}</td>'
            f'<td class="num">{esc(item.get("stayed_incomplete") or 0)}</td>'
            "</tr>"
        )
    parts.append("</tbody></table></div>")
    stayed_reasons = gap.get("stayed_incomplete_reasons") or {}
    top_reasons = sorted(
        stayed_reasons.items(), key=lambda item: (-int(item[1]), str(item[0]))
    )[:5]
    other = sum(int(value) for _key, value in stayed_reasons.items()) - sum(
        int(value) for _key, value in top_reasons
    )
    parts.extend(
        [
            '<div class="table-wrap"><table><thead><tr><th>Stayed incomplete reason (top 5)</th>'
            '<th class="num">Claims</th></tr></thead><tbody>',
        ]
    )
    for reason, count in top_reasons:
        parts.append(
            f"<tr><td>{esc(reason)}</td><td class=\"num\">{esc(count)}</td></tr>"
        )
    if other:
        parts.append(
            "<tr><td>Other reasons (full list in report JSON)</td>"
            f'<td class="num">{esc(other)}</td></tr>'
        )
    parts.append(
        "<tr><td><strong>Total stayed incomplete</strong></td>"
        f'<td class="num"><strong>{esc(after.get("stayed_incomplete") or 0)}</strong></td></tr>'
        "</tbody></table></div>"
    )
    parts.append(
        "<p class=\"muted\">Unfilled rule reasons (615 claims with no safe fill): "
        "<code>no_timeframe_stated</code> 234, <code>no_asset_stated</code> 225, "
        "<code>no_exit_or_stop_stated</code> 142, <code>ambiguous_timeframe</code> 12, "
        "<code>ambiguous_asset</code> 2. The <code>exit_rule, stop_rule, target_rule</code> group "
        "has 0 fills: no claim-local quote/context sentence gives one plausible explicit exit or stop.</p>"
    )
    return parts


def _render_engine_block_pass_section(report: dict[str, Any]) -> list[str]:
    engine_pass = report.get("engine_block_pass") or {}
    if not engine_pass:
        return []
    res5 = (engine_pass.get("new_results") or {}).get("5bp") or {}
    res2 = (engine_pass.get("new_results") or {}).get("2bp") or {}
    gained = "; ".join(
        f"{item.get('channel')} ({item.get('counted_before')} -> {item.get('counted_after')} counted rules, +{item.get('gained')})"
        for item in engine_pass.get("channels_gained_counted_rules") or []
    ) or "none"
    held = "; ".join(
        f"{item.get('claim_id')} ({item.get('channel')}): {item.get('needed')}"
        for item in engine_pass.get("block_added_but_still_blocked") or []
    ) or "none"
    return [
        "<h2>Missing engine-block pass (2026-12-31)</h2>",
        f"<p>Of the {esc(engine_pass.get('specs_in_group_before', 0))} specs in the missing engine-block "
        f"group, {esc(engine_pass.get('specs_now_runnable', 0))} specs are now runnable and ran at 5 bp and "
        f"2 bp ({esc(engine_pass.get('specs_run_done', 0))} done), producing "
        f"{esc(engine_pass.get('new_counted_results', 0))} new counted results at both cost levels. "
        f"Channels that gained a counted rule: <strong>{esc(gained)}</strong>.</p>",
        f"<p>The Choppiness Index block now exists but {esc(held)} stays blocked. "
        f"{esc(engine_pass.get('specs_still_blocked_in_group', 0))} specs in "
        f"{esc(engine_pass.get('remaining_groups', 0))} groups remain blocked because they need a value, "
        "definition or pattern the stored creator text does not state; the needs are listed in "
        "<code>docs/backtest-methods.md</code>. No parameter was guessed and no label, threshold, fee, "
        "cost, cap or multiple-testing N formula was changed.</p>",
        '<div class="table-wrap"><table><thead><tr><th>New results</th><th class="num">5 bp</th>'
        '<th class="num">2 bp</th></tr></thead><tbody>',
        f"<tr><td>Specs done</td><td class=\"num\">{esc(res5.get('done_specs', 0))}</td><td class=\"num\">{esc(res2.get('done_specs', 0))}</td></tr>",
        f"<tr><td>New counted rules</td><td class=\"num\">{esc(res5.get('counted_rules', 0))}</td><td class=\"num\">{esc(res2.get('counted_rules', 0))}</td></tr>",
        f"<tr><td>Trades across new counted rules</td><td class=\"num\">{esc(res5.get('counted_rule_trades', 0))}</td><td class=\"num\">{esc(res2.get('counted_rule_trades', 0))}</td></tr>",
        f"<tr><td>New counted rules with PF &gt; 1</td><td class=\"num\">{esc(res5.get('counted_rules_pf_gt1', 0))} of {esc(res5.get('counted_rules', 0))}</td><td class=\"num\">{esc(res2.get('counted_rules_pf_gt1', 0))} of {esc(res2.get('counted_rules', 0))}</td></tr>",
        f"<tr><td>Median PF of new counted rules</td><td class=\"num\">{float(res5.get('counted_median_pf') or 0):.4f}</td><td class=\"num\">{float(res2.get('counted_median_pf') or 0):.4f}</td></tr>",
        f"<tr><td>Trades across all 11 new specs</td><td class=\"num\">{esc(res5.get('all_spec_trades', 0))}</td><td class=\"num\">{esc(res2.get('all_spec_trades', 0))}</td></tr>",
        "</tbody></table></div>",
    ]


def _render_claim_pool_pass_section(report: dict[str, Any]) -> list[str]:
    claim_pool = report.get("claim_pool_pass") or {}
    if not claim_pool:
        return []
    by_channel = claim_pool.get("by_channel") or {}
    reasons = claim_pool.get("left_out_reasons") or []
    res5 = (claim_pool.get("new_results") or {}).get("5bp") or {}
    res2 = (claim_pool.get("new_results") or {}).get("2bp") or {}
    order_text = "; ".join(
        f"{item.get('channel')} ({item.get('no_card_or_spec', 0)} claims; {item.get('why')})"
        for item in claim_pool.get("order") or []
    )
    gained = "; ".join(
        f"{item.get('channel')} ({item.get('counted_before')} -&gt; {item.get('counted_after')} counted rules, +{item.get('gained')})"
        for item in claim_pool.get("channels_gained_counted_rules") or []
    ) or "none"
    reached = ", ".join(claim_pool.get("channels_reached_three_counted_rules") or []) or "none"
    one_short = claim_pool.get("one_rule_short_channels") or []
    two_short = claim_pool.get("two_rules_short_channels") or []
    parts = [
        "<h2>Claim-pool pass (2026-12-31)</h2>",
        f"<p>Screened the {esc(claim_pool.get('no_card_or_spec_before', 0))} testable claims with no rule card "
        f"or spec against stored claim text only (testable total {esc(claim_pool.get('testable_claims_total', 0))}). "
        f"{esc(claim_pool.get('complete_runnable_claims', 0))} stated a complete executable rule, became "
        f"{esc(claim_pool.get('specs_built', 0))} spec, and ran through the normal claims batch runner at 5 bp and "
        f"2 bp; {esc(claim_pool.get('left_out_total', 0))} claims were left out. No parameter was guessed.</p>",
        f"<p><strong>Work order:</strong> {esc(order_text)}.</p>",
        '<div class="table-wrap"><table><thead><tr><th>Testable claims with no card/spec, by channel</th>'
        '<th class="num">Claims</th></tr></thead><tbody>',
    ]
    for channel in sorted(by_channel, key=lambda key: (-int(by_channel[key]), str(key))):
        parts.append(
            f"<tr><td>{esc(channel)}</td><td class=\"num\">{esc(by_channel[channel])}</td></tr>"
        )
    parts.append(
        f"<tr><td><strong>Total</strong></td><td class=\"num\"><strong>{esc(claim_pool.get('no_card_or_spec_before', 0))}</strong></td></tr>"
        "</tbody></table></div>"
    )
    parts.extend(
        [
            '<div class="table-wrap"><table><thead><tr><th>Left-out reason</th>'
            '<th class="num">Claims</th></tr></thead><tbody>',
        ]
    )
    for item in reasons:
        parts.append(
            f"<tr><td>{esc(item.get('reason'))}</td><td class=\"num\">{esc(item.get('claims', 0))}</td></tr>"
        )
    parts.append(
        f"<tr><td><strong>Total left out</strong></td><td class=\"num\"><strong>{esc(claim_pool.get('left_out_total', 0))}</strong></td></tr>"
        "</tbody></table></div>"
    )
    parts.append(
        f"<p>Only <strong>{esc(', '.join(claim_pool.get('complete_rule_claim_ids') or []) or 'none')}</strong> "
        "(投机实验室 BTC-USD 1d short; entry <code>prev_close_break</code>, exit "
        "<code>prev_close_exit(lookback=1)</code>, stop and target <code>none</code>) became a spec. "
        f"It produced <strong>{esc(res5.get('counted_rules', 0))} new counted rule</strong> at both cost "
        f"levels. Channel gain: <strong>{gained}</strong>. Channels that reached 3 counted rules: "
        f"<strong>{esc(reached)}</strong>. Gate distance is unchanged: <strong>{esc(len(one_short))}</strong> "
        f"channels are 1 counted rule short and <strong>{esc(len(two_short))}</strong> are 2 short.</p>"
    )
    parts.extend(
        [
            '<div class="table-wrap"><table><thead><tr><th>New results</th><th class="num">5 bp</th>'
            '<th class="num">2 bp</th></tr></thead><tbody>',
            f"<tr><td>Specs done</td><td class=\"num\">{esc(res5.get('done_specs', 0))}</td><td class=\"num\">{esc(res2.get('done_specs', 0))}</td></tr>",
            f"<tr><td>New counted rules</td><td class=\"num\">{esc(res5.get('counted_rules', 0))}</td><td class=\"num\">{esc(res2.get('counted_rules', 0))}</td></tr>",
            f"<tr><td>Trades</td><td class=\"num\">{esc(res5.get('trades', 0))}</td><td class=\"num\">{esc(res2.get('trades', 0))}</td></tr>",
            f"<tr><td>Profit factor</td><td class=\"num\">{float(res5.get('profit_factor') or 0):.4f}</td><td class=\"num\">{float(res2.get('profit_factor') or 0):.4f}</td></tr>",
            f"<tr><td>Total return</td><td class=\"num\">{float(res5.get('total_return') or 0) * 100:.2f}%</td><td class=\"num\">{float(res2.get('total_return') or 0) * 100:.2f}%</td></tr>",
            f"<tr><td>Average return per trade</td><td class=\"num\">{float(res5.get('avg_return_per_trade') or 0) * 100:.2f}%</td><td class=\"num\">{float(res2.get('avg_return_per_trade') or 0) * 100:.2f}%</td></tr>",
            f"<tr><td>Max drawdown</td><td class=\"num\">{float(res5.get('max_drawdown') or 0) * 100:.2f}%</td><td class=\"num\">{float(res2.get('max_drawdown') or 0) * 100:.2f}%</td></tr>",
            "</tbody></table></div>",
            '<p class="muted">No label, verdict threshold, band definition, fee, cost, cap or multiple-testing N '
            "was changed; <code>data/claims/</code> and <code>src/claims/</code> were not edited and no price "
            "data was re-fetched.</p>",
        ]
    )
    return parts


def render_evidence_gaps_page(report: dict[str, Any]) -> str:
    """Render the read-only evidence-gap page from stored files (tables only)."""
    summary = report.get("summary") or {}
    channels = report.get("channels") or []
    groups = report.get("blocked_reasons") or []
    work_list = report.get("work_list") or []
    one_short = summary.get("one_rule_short_channels") or []
    two_short = summary.get("two_rules_short_channels") or []
    parts = [
        '<p class="back"><a href="../creators.html">← Creators: who to follow</a></p>',
        f"<h1>{esc(EVIDENCE_GAPS_TITLE)}</h1>",
        "<p>Read-only evidence-gap report for Part 1. It shows where the next counted tested "
        "rules can come from. Every number is read from stored files: claims, specs, backtest "
        "summary, rule cards, scorecards, source manifests and claims config. No pipeline edit, "
        "no new backtest, no new data fetch and no label, threshold, fee, cost, cap or N change.</p>",
        '<p class="muted">Source document: <code>docs/evidence-gaps.md</code>. Built from '
        '<code>data/claims/index.jsonl</code>, <code>specs/</code> + <code>data/backtest/summary.json</code>, '
        '<code>docs/strategies/*.md</code>, <code>data/scorecards/</code>, <code>data/youtube/</code> and '
        '<code>config/claims_sources.yaml</code>.</p>',
        "<h2>Summary</h2>",
        '<div class="table-wrap"><table><thead><tr><th>Measure</th><th class="num">Value</th></tr></thead><tbody>',
        f"<tr><td>Tracked channels (canonical, merged aliases)</td><td class=\"num\">{esc(summary.get('tracked_channels', 0))}</td></tr>",
        f"<tr><td>Main list channels</td><td class=\"num\">{esc(summary.get('main_channels', 0))}</td></tr>",
        f"<tr><td>Main list channels with black label</td><td class=\"num\">{esc(summary.get('main_black_channels', 0))}</td></tr>",
        f"<tr><td>Too little evidence channels</td><td class=\"num\">{esc(summary.get('too_little_channels', 0))}</td></tr>",
        f"<tr><td>Extracted claims (tracked channels)</td><td class=\"num\">{esc(summary.get('extracted_claims', 0))}</td></tr>",
        f"<tr><td>Testable claims extracted</td><td class=\"num\">{esc(summary.get('testable_claims', 0))}</td></tr>",
        f"<tr><td>Claims with a rule card</td><td class=\"num\">{esc(summary.get('rule_cards', 0))}</td></tr>",
        f"<tr><td>Rule cards that produced a counted tested result</td><td class=\"num\">{esc(summary.get('counted_rules', 0))}</td></tr>",
        f"<tr><td>Blocked rule cards (markdown cards)</td><td class=\"num\">{esc(summary.get('blocked_rule_cards', 0))}</td></tr>",
        f"<tr><td>Blocked specs (all blocked rule units)</td><td class=\"num\">{esc(summary.get('blocked_specs', 0))}</td></tr>",
        f"<tr><td>Blocked specs without a markdown card page</td><td class=\"num\">{esc(summary.get('blocked_specs_without_card', 0))}</td></tr>",
        f"<tr><td>Channels with 2 counted rules (1 rule short of 3)</td><td class=\"num\">{len(one_short)}</td></tr>",
        f"<tr><td>Channels with 1 counted rule (2 rules short)</td><td class=\"num\">{len(two_short)}</td></tr>",
        f"<tr><td>Channels with 0 counted rules (3 rules short)</td><td class=\"num\">{esc(len(summary.get('three_rules_short_channels') or []))}</td></tr>",
        "</tbody></table></div>",
        '<div class="table-wrap"><table><thead><tr><th>Question</th><th>Answer from the files</th></tr></thead><tbody>',
        f"<tr><td>How many channels are 1 step from 3 counted rules?</td><td><strong>{len(one_short)}</strong>"
        + (
            ": " + esc(", ".join(one_short))
            if one_short
            else ". Closest are "
            + esc(str(len(two_short)))
            + " channels with 1 counted rule: "
            + esc(", ".join(two_short))
            + "."
        )
        + "</td></tr>",
        f"<tr><td>Can any Too little evidence channel reach 3 from an existing engine exit or stored series alone?</td><td><strong>No.</strong> Every Too little evidence channel needs at least one new creator statement; existing engine blocks and stored series only lower the work after that.</td></tr>",
        "<tr><td>What changes no rule?</td><td>No label, threshold, fee, cost, cap or multiple-testing N is changed. Read-only report and page.</td></tr>",
        "</tbody></table></div>",
        *_render_claim_pool_pass_section(report),
        *_render_evidence_gap_fill_section(report),
        *_render_engine_block_pass_section(report),
        "<h2>Every tracked channel</h2>",
        '<p class="muted">A rule card is a markdown page in <code>docs/strategies/</code> with a matching spec. '
        "Counted tested results are the scorecard counted rules. Blocked rule cards count markdown cards whose spec "
        "is blocked; blocked specs also include blocked specs with no card page yet. Distance is max(0, 3 - counted). "
        f"The source list has {esc(summary.get('source_tracked_channels', 0))} tracked rows and the ranking has "
        f"{esc(summary.get('tracked_channels', 0))} rows; the {esc(summary.get('source_or_rank_name_labels', 0))} name labels "
        "include an alias (<code>投机实验室 (Speculation Lab)</code> = <code>投机实验室</code>, same channel id; "
        "<code>老冯交易 | Laofeng Trading</code> = <code>Laofeng Trading</code>; <code>罗尼交易指南</code> has two id strings). "
        "Aliases are merged; no channel is dropped.</p>",
        '<div class="table-wrap"><table><thead><tr><th>Channel</th><th>Gate</th><th>Label</th>'
        '<th class="num">Extracted claims</th><th class="num">Testable claims</th><th class="num">Claims with rule card</th>'
        '<th class="num">Counted tested results</th><th class="num">Blocked rule cards</th><th class="num">Blocked specs</th>'
        '<th class="num">One field short</th></tr></thead><tbody>',
    ]
    if not channels:
        parts.append('<tr><td colspan="10">No tracked channel ranking data found.</td></tr>')
    for row in channels:
        parts.append(
            "<tr>"
            f"<td>{esc(row['channel'])}</td>"
            f"<td>{esc('Main' if row['gate'] == 'main' else 'Too little evidence')}</td>"
            f"<td>{esc(row['band'])}</td>"
            f'<td class="num">{esc(row["extracted_claims"])}</td>'
            f'<td class="num">{esc(row["testable_claims"])}</td>'
            f'<td class="num">{esc(row["claims_with_card"])}</td>'
            f'<td class="num">{esc(row["counted_rules"])}</td>'
            f'<td class="num">{esc(row["cards_blocked"])}</td>'
            f'<td class="num">{esc(row["blocked_specs"])}</td>'
            f'<td class="num">{esc(row["one_field_short_claims"])}</td>'
            "</tr>"
        )
    if channels:
        parts.append(
            "<tr><td><strong>Total</strong></td><td></td><td></td>"
            f'<td class="num"><strong>{esc(summary.get("extracted_claims", 0))}</strong></td>'
            f'<td class="num"><strong>{esc(summary.get("testable_claims", 0))}</strong></td>'
            f'<td class="num"><strong>{esc(summary.get("rule_cards", 0))}</strong></td>'
            f'<td class="num"><strong>{esc(summary.get("counted_rules", 0))}</strong></td>'
            f'<td class="num"><strong>{esc(summary.get("blocked_rule_cards", 0))}</strong></td>'
            f'<td class="num"><strong>{esc(summary.get("blocked_specs", 0))}</strong></td>'
            f'<td class="num"><strong>{esc(sum(int(row["one_field_short_claims"]) for row in channels))}</strong></td></tr>'
        )
    parts.append("</tbody></table></div>")
    parts.append(
        f'<p class="muted">Tracked specs: {esc(summary.get("specs_total", 0))} total = '
        f'{esc(summary.get("done_specs", 0))} done ({esc(summary.get("counted_rules", 0))} counted tested results), '
        f'{esc(summary.get("no_signal_specs", 0))} no signal and {esc(summary.get("blocked_specs", 0))} blocked. '
        f'Blocked rule cards: {esc(summary.get("blocked_rule_cards", 0))}; blocked specs without a card page: '
        f'{esc(summary.get("blocked_specs_without_card", 0))}.</p>'
    )

    parts.extend(
        [
            "<h2>Blocked rule cards by reason</h2>",
            '<p class="muted">Reason groups use the headings and review wording already in '
            '<code>docs/backtest-status.md</code>. The count includes every blocked spec on a tracked channel; '
            "the card column is the subset with a markdown rule card page.</p>",
            '<div class="table-wrap"><table><thead><tr><th>Reason group</th>'
            '<th class="num">Blocked specs</th><th class="num">Blocked rule cards</th><th>Channels</th>'
            "</tr></thead><tbody>",
        ]
    )
    for entry in groups:
        channel_counts = entry.get("channel_counts") or {}
        channels_text = "; ".join(
            f"{name} ({count})"
            for name, count in sorted(channel_counts.items(), key=lambda item: (-item[1], item[0]))
        )
        parts.append(
            "<tr>"
            f"<td>{esc(entry['reason'])}</td>"
            f'<td class="num">{esc(entry["specs"])}</td>'
            f'<td class="num">{esc(entry["cards"])}</td>'
            f"<td>{esc(channels_text)}</td>"
            "</tr>"
        )
    parts.append(
        "<tr><td><strong>Total</strong></td>"
        f'<td class="num"><strong>{esc(summary.get("blocked_specs", 0))}</strong></td>'
        f'<td class="num"><strong>{esc(summary.get("blocked_rule_cards", 0))}</strong></td><td></td></tr>'
        "</tbody></table></div>"
    )

    parts.extend(
        [
            "<h2>Too little evidence: distance to 3 counted rules and cheapest step</h2>",
            '<p class="muted">Every Too little evidence channel needs at least one new creator statement. '
            "Existing engine exits and stored series lower the work after that statement. "
            "Owner decision is marked only where the channel has paid/login-only sources and scan:false.</p>",
            '<div class="table-wrap"><table><thead><tr><th>Channel</th>'
            '<th class="num">Counted</th><th class="num">Distance</th><th class="num">Testable claims</th>'
            '<th class="num">Blocked specs</th><th>Cheapest step</th><th>Detail</th><th>Owner decision</th>'
            "</tr></thead><tbody>",
        ]
    )
    for row in channels:
        if row["gate"] != "too_little":
            continue
        parts.append(
            "<tr>"
            f"<td>{esc(row['channel'])}</td>"
            f'<td class="num">{esc(row["counted_rules"])}</td>'
            f'<td class="num">{esc(row["distance"])}</td>'
            f'<td class="num">{esc(row["testable_claims"])}</td>'
            f'<td class="num">{esc(row["blocked_specs"])}</td>'
            f"<td>{esc(row['cheapest_step'])}</td>"
            f"<td>{esc(row['step_detail'])}</td>"
            f"<td>{'Yes: paid/login source' if row['owner_decision'] else 'No'}</td>"
            "</tr>"
        )
    if not any(row["gate"] == "too_little" for row in channels):
        parts.append('<tr><td colspan="8">No Too little evidence rows found.</td></tr>')
    parts.append("</tbody></table></div>")

    parts.extend(
        [
            "<h2>Ranked work list</h2>",
            '<p class="muted">Ten steps ordered by number of channels moved, then by smaller work. '
            "Each row names the channels it would move closer, the files or data it needs and the detail.</p>",
            '<div class="table-wrap"><table><thead><tr><th class="num">Rank</th><th>Step</th>'
            '<th>Channels moved</th><th class="num">Count</th><th>Files / data needed</th><th>Detail</th>'
            "</tr></thead><tbody>",
        ]
    )
    if not work_list:
        parts.append('<tr><td colspan="6">No work list found.</td></tr>')
    for item in work_list:
        parts.append(
            "<tr>"
            f'<td class="num">{esc(item["rank"])}</td>'
            f"<td>{esc(item['step'])}</td>"
            f"<td>{esc(', '.join(item['channels']))}</td>"
            f'<td class="num">{esc(item["channel_count"])}</td>'
            f"<td>{esc('; '.join(item['files_data']))}</td>"
            f"<td>{esc(item['detail'])}</td>"
            "</tr>"
        )
    parts.append("</tbody></table></div>")

    owner_names = ", ".join(item["channel"] for item in (report.get("owner_decisions") or []))
    parts.extend(
        [
            "<h2>What is needed from Just</h2>",
            '<div class="table-wrap"><table><thead><tr><th>Decision</th><th>Detail</th></tr></thead><tbody>',
            f"<tr><td>Enable claim scan?</td><td>Decide whether the {esc(summary.get('scan_false_channels', 0))} stored-text channels with "
            f"<code>scan: false</code> should have claim scanning enabled ({esc(summary.get('owner_decision_channels', 0))} are paid/login-only; "
            f"{esc(summary.get('free_text_scan_false_channels', 0))} have free stored text).</td></tr>",
            "<tr><td>Use paid/login-only sources?</td><td>Decide whether to use paid/login-only sources for "
            f"{esc(owner_names or 'none')}, or keep them unranked.</td></tr>",
            "<tr><td>Approve future free series?</td><td>If creator statements name 5m MRVL, NQ 15m or EUR/AUD daily, "
            "approve the future free data fetch for those series. None was fetched in this read-only piece.</td></tr>",
            "<tr><td>Change any rule setting?</td><td>No. No label, score threshold, fee, cost, cap or multiple-testing N change is requested.</td></tr>",
            "</tbody></table></div>",
            "<h2>Method and limits</h2>",
            '<div class="table-wrap"><table><thead><tr><th>Topic</th><th>Note</th></tr></thead><tbody>',
            "<tr><td>Read-only pipeline</td><td>No edit to <code>src/backtest/</code>, <code>specs/</code>, "
            "<code>docs/strategies/</code>, <code>docs/claims/</code>, <code>data/litmustrade/</code>, "
            "<code>config/strategy_families.yaml</code>, <code>src/families/</code>, <code>src/marketdb/</code>, "
            "<code>data/daily/</code> or <code>data/intraday/</code>.</td></tr>",
            "<tr><td>No new test or fetch</td><td>No new rule tested, no paid spend, no login and no new data fetch.</td></tr>",
            "<tr><td>Claim matching</td><td>Same channel match as the creator ranking: channel id or exact channel name, "
            "deduped by <code>claim_id</code>.</td></tr>",
            "<tr><td>Rule cards and blocked specs</td><td>Cards are <code>docs/strategies/*.md</code> excluding "
            "<code>index.md</code> and legacy pages without a spec; blocked specs come from "
            "<code>data/backtest/summary.json</code>.</td></tr>",
            f"<tr><td>Unchanged gate</td><td>The {esc(TARGET_COUNTED_RULES)} counted tested rule gate, labels, costs, caps and N are unchanged.</td></tr>",
            "</tbody></table></div>",
        ]
    )
    return "\n".join(parts)


def load_what_survives(root_path: Path) -> tuple[str, int] | None:
    """Render the what-survives body with the shared generator; None when data is absent."""
    script = Path(__file__).resolve().parents[2] / "scripts" / "build_what_survives.py"
    if not script.is_file():
        return None
    spec = importlib.util.spec_from_file_location("build_what_survives", script)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    data = module.load_dataset(root_path)
    if data is None:
        return None
    return module.render_body(data), len(data["rows"])


def build_site(root: str | Path | None = None, output_dir: str | Path | None = None) -> dict[str, int]:
    root_path = Path(root).resolve() if root is not None else Path(__file__).resolve().parents[2]
    out_dir = Path(output_dir).resolve() if output_dir is not None else root_path / "site"
    index, summary, specs, cards, docs = load_inputs(root_path)
    summary_by_id = {
        str(row.get("claim_id")): row
        for row in (summary.get("specs") or [])
        if isinstance(row, dict) and row.get("claim_id")
    }
    channels = index.get("channels") or []
    forward_summary = docs.get("forward_summary")
    audit_dataset = build_forward_audit(root_path)
    evidence_report = build_evidence_gaps(root_path)
    audit_summary = audit_dataset.get("summary") or {}
    audit_channels = [
        {"name": channel.get("channel"), "channel_id": channel.get("channel_id")}
        for channel in (audit_summary.get("channels") or [])
        if isinstance(channel, dict)
    ]
    extra_channels = collect_extra_channel_pages(
        root_path, index, forward_summary, audit_channels
    )
    cluster_map = cluster_info_map(docs.get("clusters"))
    channel_lookup_map = channel_lookup(channels, extra_channels)
    family_plugins = load_family_plugins(root_path)
    strategy_rows = collect_strategy_rows(index, summary_by_id, specs, cards, family_plugins)
    what_survives = load_what_survives(root_path)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "channels").mkdir(parents=True, exist_ok=True)
    (out_dir / "strategies").mkdir(parents=True, exist_ok=True)
    (out_dir / "claims").mkdir(parents=True, exist_ok=True)
    (out_dir / "specs").mkdir(parents=True, exist_ok=True)
    (out_dir / "creators").mkdir(parents=True, exist_ok=True)

    style_source = Path(__file__).with_name("style.css")
    if not style_source.is_file():
        raise SiteBuildError(f"missing site stylesheet: {style_source}")
    shutil.copyfile(style_source, out_dir / "style.css")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    pages = 0
    counts = {
        "channels": len(channels) + len(extra_channels),
        "tested_claims": total_tested_claims(index),
        "total_trades": sum(int(ch.get("total_trades") or 0) for ch in channels),
        "tested_rule_rows": sum(len(ch.get("claims") or []) for ch in channels),
        "rule_cards": len(cards),
        "family_pages": len(family_plugins.get("families") or []),
        "part1_pages": 4 + len(channels) + len(extra_channels),
        "part2_pages": 2 + len(cards) + len(family_plugins.get("families") or []) + (1 if what_survives else 0),
        "pages": 0,
    }
    ranking_rows = build_creator_ranking(root_path)
    ranking_agreement = label_agreement(ranking_rows)

    home_html = render_page(
        title="Red and black list",
        body=render_home(index, counts, docs.get("forward_summary")),
        index=index,
    )
    (out_dir / "index.html").write_text(home_html, encoding="utf-8")
    pages += 1

    creators_html = render_page(
        title=f"{PART1_TITLE} — Red and black list",
        body=render_creators_page(
            index,
            extra_channels,
            docs.get("forward_summary"),
            counts,
            strategy_rows,
        ),
        index=index,
    )
    (out_dir / PART1_FILE).write_text(creators_html, encoding="utf-8")
    pages += 1

    ranking_html = render_page(
        title=f"{RANKING_TITLE} — Red and black list",
        body=render_ranking_page(ranking_rows, ranking_agreement),
        index=index,
        prefix="../",
    )
    (out_dir / "creators" / "ranking.html").write_text(ranking_html, encoding="utf-8")
    pages += 1

    audit_html = render_page(
        title=f"{FORWARD_AUDIT_TITLE} — Red and black list",
        body=render_forward_audit_page(audit_dataset, channel_lookup_map),
        index=index,
        prefix="../",
    )
    (out_dir / FORWARD_AUDIT_FILE).write_text(audit_html, encoding="utf-8")
    pages += 1

    evidence_html = render_page(
        title=f"{EVIDENCE_GAPS_TITLE} — Red and black list",
        body=render_evidence_gaps_page(evidence_report),
        index=index,
        prefix="../",
    )
    (out_dir / EVIDENCE_GAPS_FILE).write_text(evidence_html, encoding="utf-8")
    pages += 1

    litmus_rows: list[dict[str, str]] = []
    litmus_sample: dict[str, Any] = {}
    litmus_csv = root_path / "data" / "litmustrade" / "cross_check_v2.csv"
    litmus_sample_path = root_path / "data" / "litmustrade" / "cross_check_v2_sample.yaml"
    if litmus_csv.is_file():
        with litmus_csv.open(newline="", encoding="utf-8") as handle:
            litmus_rows = list(csv.DictReader(handle))
        if litmus_sample_path.is_file():
            litmus_sample = yaml.safe_load(litmus_sample_path.read_text(encoding="utf-8")) or {}
    strategies_html = render_page(
        title=f"{PART2_TITLE} — Red and black list",
        body=render_strategies_page(
            counts,
            strategy_rows,
            family_plugins,
            litmus_available=bool(litmus_rows),
            what_survives_count=what_survives[1] if what_survives else None,
        ),
        index=index,
    )
    (out_dir / PART2_FILE).write_text(strategies_html, encoding="utf-8")
    pages += 1
    if litmus_rows:
        litmus_html = render_page(
            title=f"{LITMUS_TITLE} — Red and black list",
            body=render_litmus_cross_check_page(litmus_rows, litmus_sample),
            index=index,
            prefix="../",
        )
        (out_dir / LITMUS_FILE).write_text(litmus_html, encoding="utf-8")
        pages += 1
    if what_survives:
        what_html = render_page(
            title=f"{WHAT_SURVIVES_TITLE} — Red and black list",
            body=what_survives[0],
            index=index,
            prefix="../",
        )
        (out_dir / WHAT_SURVIVES_FILE).write_text(what_html, encoding="utf-8")
        pages += 1

    family_entries = family_plugins.get("families") or []
    if family_entries:
        strategy_by_id = {row["claim_id"]: row for row in strategy_rows}
        (out_dir / "strategies" / "families").mkdir(parents=True, exist_ok=True)
        for family in family_entries:
            member_rows = collect_family_member_rows(
                family, strategy_by_id, summary_by_id, specs, cards, channel_lookup_map
            )
            family_html = render_page(
                title=f"{family.get('name') or family.get('id')} — family — Red and black list",
                body=render_family_page(family, member_rows, cards),
                index=index,
                prefix="../../",
            )
            (out_dir / "strategies" / "families" / family_filename(str(family["id"]))).write_text(
                family_html, encoding="utf-8"
            )
            pages += 1

    methods_html = render_page(
        title="Methods — Red and black list",
        body=render_methods(index, docs["scoring_md"]),
        index=index,
    )
    (out_dir / "methods.html").write_text(methods_html, encoding="utf-8")
    pages += 1

    for channel in channels:
        filename = channel_filename(channel)
        page_path = out_dir / "channels" / filename
        page_html = render_page(
            title=f"{channel.get('name') or channel.get('channel_id') or 'Channel'} — Red and black list",
            body=render_channel_page(
                channel,
                index,
                summary_by_id,
                specs,
                cards,
                docs.get("forward_summary"),
                cluster_map,
            ),
            index=index,
            prefix="../",
        )
        write_channel_page(page_path, page_html)
        pages += 1

    for channel in extra_channels:
        filename = channel_filename(channel)
        page_path = out_dir / "channels" / filename
        page_html = render_page(
            title=f"{channel.get('name') or channel.get('channel_id') or 'Channel'} — Red and black list",
            body=render_untested_channel_page(
                channel, forward_summary, int(channel.get("claims_count") or 0)
            ),
            index=index,
            prefix="../",
        )
        write_channel_page(page_path, page_html)
        pages += 1

    defaults_by_channel = {
        str(ch.get("name") or ""): (
            int(ch.get("defaults_used") or 0),
            int(ch.get("tested_claims") or 0),
        )
        for ch in channels
    }
    for stem in sorted(cards):
        card_html = _fix_card_markdown_links(
            render_markdown(cards[stem]), cards, summary_by_id, specs, root_path
        )
        card_spec = specs.get(stem) or {}
        is_default = card_spec.get("interpretation") == "default"
        card_parts = [
            '<p class="back"><a href="../strategies.html">← Back to Strategies and ideas</a></p>',
        ]
        card_links: list[str] = []
        if stem in summary_by_id or stem in specs:
            card_links.append(f'<a href="../claims/{esc(stem)}.html">Claim page</a>')
        if stem in specs:
            card_links.append(f'<a href="../specs/{esc(stem)}.html">Spec page</a>')
        if card_links:
            card_parts.append('<p class="card-links">' + " · ".join(card_links) + "</p>")
        card_row = summary_by_id.get(stem) or {}
        card_channel_name = card_spec.get("channel") or card_row.get("channel")
        card_channel_id = card_spec.get("channel_id") or card_row.get("channel_id")
        if card_channel_name or card_channel_id:
            card_parts.append(
                '<p class="creator-link"><strong>Creator who said it:</strong> '
                + channel_link_html(
                    channel_lookup_map,
                    "../",
                    channel_id=card_channel_id,
                    channel_name=card_channel_name,
                )
                + "</p>"
            )
        card_parts.append(
            f'<p class="family-link"><strong>Family:</strong> {esc(family_for(stem, card_spec, family_plugins))}</p>'
        )
        if card_spec:
            card_parts.append(
                '<p class="numbers-used"><strong>Numbers that can be changed (value used):</strong><br>'
                + strategy_numbers_html(card_spec)
                + "</p>"
            )
        if card_row.get("status") == "done":
            card_parts.append(
                '<p class="costs-note"><strong>Cost check:</strong> '
                f"5 bp headline: return {esc(fmt_pct(card_row.get('total_return')))}, "
                f"profit factor {esc(fmt_pf(card_row.get('profit_factor')))}, "
                f"matched-exit percentile {esc(fmt_percentile(card_row.get('matched_exit_random_control_percentile', card_row.get('random_control_percentile'))))} "
                "(scored: percentile vs random entries with the same exits; "
                f"legacy random percentile {esc(fmt_percentile(card_row.get('random_control_percentile')))}) · "
                f"2 bp optimistic: return {esc(fmt_pct(card_row.get('low_cost_total_return', card_row.get('total_return'))))}, "
                f"profit factor {esc(fmt_pf(card_row.get('low_cost_profit_factor', card_row.get('profit_factor'))))}, "
                f"matched-exit percentile {esc(fmt_percentile(card_row.get('low_cost_matched_exit_random_control_percentile', card_row.get('matched_exit_random_control_percentile', card_row.get('low_cost_random_control_percentile', card_row.get('random_control_percentile'))))))} "
                "(scored; "
                f"legacy random percentile {esc(fmt_percentile(card_row.get('low_cost_random_control_percentile', card_row.get('random_control_percentile'))))}. "
                "A rule that only works at 2 bp is not a good rule.</p>"
            )
        if is_default:
            card_parts.append(f'<p>{default_badge()}</p>')
        card_channel = card_spec.get("channel") or (summary_by_id.get(stem) or {}).get("channel")
        channel_counts = defaults_by_channel.get(str(card_channel or ""))
        if channel_counts is not None:
            card_parts.append(
                '<p class="defaults-note">Default interpretations: '
                f"{channel_counts[0]} of {channel_counts[1]} tested claims on this channel use defaults.</p>"
            )
        card_cluster_note = cluster_note(cluster_map.get(stem) or {"source_video_count": 1})
        if card_cluster_note:
            card_parts.append(f'<p class="cluster-note">{esc(card_cluster_note)}.</p>')
        card_parts.append(card_html)
        page_html = render_page(
            title=f"Rule card {stem} — Red and black list",
            body="\n".join(card_parts),
            index=index,
            prefix="../",
        )
        (out_dir / "strategies" / f"{stem}.html").write_text(page_html, encoding="utf-8")
        pages += 1

    cards_index_path = root_path / "docs" / "strategies" / "index.md"
    if cards_index_path.is_file():
        index_md = re.sub(
            r"\]\(([^)]+)\.md\)",
            r"](\1.html)",
            cards_index_path.read_text(encoding="utf-8"),
        )
        index_html = render_page(
            title="Rule cards — Red and black list",
            body='<p class="back"><a href="../index.html">← Back to the red and black list</a></p>\n'
            + render_markdown(index_md),
            index=index,
            prefix="../",
        )
        (out_dir / "strategies" / "index.html").write_text(index_html, encoding="utf-8")
        pages += 1

    all_ids = sorted(set(summary_by_id) | set(specs))
    for claim_id in all_ids:
        row = summary_by_id.get(claim_id) or {}
        spec = specs.get(claim_id) or {}
        channel_name = pick(row.get("channel"), spec.get("channel"), "Claim")
        claim_html = render_page(
            title=f"Claim {claim_id} — {channel_name} — Red and black list",
            body=render_claim_page(claim_id, row, spec, cards, channel_lookup_map),
            index=index,
            prefix="../",
        )
        (out_dir / "claims" / f"{claim_id}.html").write_text(claim_html, encoding="utf-8")
        pages += 1
        spec_html = render_page(
            title=f"Spec {claim_id} — {channel_name} — Red and black list",
            body=render_spec_page(claim_id, row, spec, cards, channel_lookup_map),
            index=index,
            prefix="../",
        )
        (out_dir / "specs" / f"{claim_id}.html").write_text(spec_html, encoding="utf-8")
        pages += 1

    counts["pages"] = pages
    verify_channel_pages(index, out_dir, extra_channels)
    return counts
