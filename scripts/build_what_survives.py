#!/usr/bin/env python3
"""Rebuild data/backtest/what_survives.csv and the what-survives site page.

Read-only pass over the counted rules in data/scorecards/index.json, their
specs in specs/<claim_id>.yaml and their stored trades in
data/backtest/<claim_id>.json. No network, no new backtest and no new claim
test. The same renderer is used by src/site/site_builder.py so a full site
rebuild keeps the page and the strategies index link.

Usage:
    python scripts/build_what_survives.py            # write CSV and page
    python scripts/build_what_survives.py --check    # compare, write nothing
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from typing import Any, Callable, Iterable

import yaml

ROOT_DEFAULT = Path(__file__).resolve().parents[1]
CSV_REL = Path("data/backtest/what_survives.csv")
PAGE_REL = Path("site/strategies/what-survives.html")
WHAT_SURVIVES_TITLE = "What survives at both cost levels"
WHAT_SURVIVES_HEADING = "What survives at both cost levels"
LINK_TEXT = "What survives at both cost levels →"
LINK_NOTE = (
    "All {n} counted rules grouped by timeframe, asset class, direction, holding time "
    "and stop type, with the traits that separate the rules that pass from the rules that fail."
)
PAGE_TITLE = f"{WHAT_SURVIVES_TITLE} — Red and black list"
BACK_LINK = '<p class="back"><a href="../strategies.html">← Back to Strategies and ideas</a></p>'

CSV_COLUMNS = [
    "claim_id",
    "channel",
    "rule_name",
    "asset",
    "asset_class",
    "timeframe",
    "timeframe_group",
    "direction",
    "trades",
    "profit_factor_5bp",
    "total_return_5bp_pct",
    "profit_factor_2bp",
    "total_return_2bp_pct",
    "median_holding_bars",
    "stop_type",
    "passes_5bp",
    "passes_2bp",
    "passes_both_costs",
]

TIMEFRAME_GROUPS = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "1h": "1h",
    "4h": "4h",
    "1d": "daily",
    "weekly": "weekly",
    "monthly": "monthly",
}
TIMEFRAME_ORDER = [
    ("1m", "1m"),
    ("5m", "5m"),
    ("15m", "15m"),
    ("1h", "1h"),
    ("4h", "4h"),
    ("daily (1d)", "1d"),
    ("weekly", "weekly"),
    ("monthly", "monthly"),
]

ASSET_CLASS = {
    "SPY": "index ETF",
    "QQQ": "index ETF",
    "IWM": "index ETF",
    "TLT": "index ETF",
    "TQQQ": "index ETF",
    "VIXY": "index ETF",
    "SPY/TLT": "index ETF",
    "TLT/SPY": "index ETF",
    "AAPL": "single stock",
    "AMD": "single stock",
    "MLM": "single stock",
    "MSFT": "single stock",
    "TSLA": "single stock",
    "ES": "single stock",
    "ES=F": "futures",
    "BTC-USD": "crypto",
    "XRP": "crypto",
    "CL": "futures",
    "CL=F": "futures",
    "YM=F": "futures",
    "USO": "futures",
    "GLD": "metals",
    "EURUSD": "FX",
}
ASSET_CLASS_ORDER = ["index ETF", "single stock", "crypto", "futures", "metals", "FX"]
DIRECTION_ORDER = ["long", "short", "both"]
HOLDING_BINS = [
    ("1-2 bars", lambda m: m <= 2),
    ("3-5 bars", lambda m: 2 < m <= 5),
    ("6-10 bars", lambda m: 5 < m <= 10),
    ("11-20 bars", lambda m: 10 < m <= 20),
    (">20 bars", lambda m: m > 20),
]
STOP_LABEL = {
    "none": "no price stop",
    "pair_none": "no price stop",
    "sequence_none": "no price stop",
    "signal_bar_extreme": "signal_bar_extreme",
    "signal_bar_extreme_atr": "signal_bar_extreme + ATR",
    "entry_minus_atr": "entry minus ATR",
    "prev_bar_extreme_atr": "previous-bar extreme + ATR",
    "parabolic_sar": "Parabolic SAR",
    "swing_trail": "swing trail",
}
STOP_ORDER = [
    "no price stop",
    "signal_bar_extreme",
    "signal_bar_extreme + ATR",
    "entry minus ATR",
    "previous-bar extreme + ATR",
    "Parabolic SAR",
    "swing trail",
]
NO_STOP_RAW = ("none", "pair_none", "sequence_none")
BONFERRONI_TESTS = 21
PERMUTATION_DRAWS = 4000
PERMUTATION_SEED = 2

WORD_NUMBERS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
    11: "eleven",
    12: "twelve",
}


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def fint(value: Any) -> str:
    return f"{int(value):,}"


def fpf(value: Any) -> str:
    return "—" if value is None else f"{float(value):.2f}"


def fret(value: Any) -> str:
    return "—" if value is None else f"{float(value) * 100:+.2f}%"


def fmed(value: Any) -> str:
    if value is None:
        return "—"
    text = f"{float(value):.1f}"
    return text[:-2] if text.endswith(".0") else text


def fpct(value: Any, digits: int = 1) -> str:
    return "—" if value is None else f"{float(value) * 100:.{digits}f}%"


def fp(value: float) -> str:
    if value < 0.0001:
        return "<0.0001"
    return f"{value:.4f}"


def fpp(value: float) -> str:
    return f"{value * 100:+.1f} pp"


def word(n: int) -> str:
    return WORD_NUMBERS.get(n, str(n))


def join_words(items: list[str], last: str = "and") -> str:
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} {last} {items[1]}"
    return ", ".join(items[:-1]) + f" {last} " + items[-1]


def channel_filename(channel: dict[str, Any]) -> str:
    raw = str(channel.get("channel_id") or "").strip()
    if not raw:
        raw = str(channel.get("name") or "").strip()
    if not raw:
        raw = "channel"
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-._")
    if not base:
        base = "channel-" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]
    return f"{base}.html"


# ---------------------------------------------------------------------------
# Statistics helpers
# ---------------------------------------------------------------------------


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact test p value for a 2x2 table."""
    n = a + b + c + d
    if n == 0:
        return 1.0
    r1 = a + b
    r2 = c + d
    c1 = a + c
    denom = math.comb(n, c1)
    if denom == 0:
        return 1.0

    def prob(x: int) -> float:
        return math.comb(r1, x) * math.comb(r2, c1 - x) / denom

    observed = prob(a)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    total = sum(prob(x) for x in range(lo, hi + 1) if prob(x) <= observed * (1 + 1e-12))
    return min(1.0, total)


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def share_text(k: int, n: int) -> str:
    return f"{k}/{n} ({fpct(k / n if n else 0.0)})"


def share_ci_text(k: int, n: int) -> str:
    if n == 0:
        return "0/0"
    interval = wilson_interval(k, n)
    assert interval is not None
    lo, hi = interval
    return f"{k}/{n} ({fpct(k / n)}, 95% CI {lo * 100:.1f}–{hi * 100:.1f}%)"


def permutation_p(values_a: list[float], values_b: list[float]) -> float:
    if not values_a or not values_b:
        return 1.0
    observed = abs(median(values_a) - median(values_b))
    combined = list(values_a) + list(values_b)
    rng = random.Random(PERMUTATION_SEED)
    hits = 0
    n_a = len(values_a)
    for _ in range(PERMUTATION_DRAWS):
        rng.shuffle(combined)
        if abs(median(combined[:n_a]) - median(combined[n_a:])) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (PERMUTATION_DRAWS + 1)


# ---------------------------------------------------------------------------
# Load and compute
# ---------------------------------------------------------------------------


def _median_of(values: Iterable[float]) -> float:
    items = sorted(float(v) for v in values if v is not None)
    if not items:
        return 0.0
    return float(median(items))


def _stop_block(spec: dict[str, Any]) -> str:
    stop = spec.get("stop")
    if isinstance(stop, dict):
        block = stop.get("block")
        if block:
            return str(block)
        blocks = stop.get("blocks")
        if isinstance(blocks, list) and blocks:
            return "+".join(str(b.get("block") if isinstance(b, dict) else b) for b in blocks)
        return "none"
    if isinstance(stop, str) and stop.strip():
        return stop.strip()
    return "none"


def load_dataset(root: str | Path | None = None) -> dict[str, Any] | None:
    """Load counted rules and compute all rows. Returns None when inputs are absent."""
    root_path = Path(root).resolve() if root is not None else ROOT_DEFAULT
    index_path = root_path / "data" / "scorecards" / "index.json"
    if not index_path.is_file():
        return None
    index = json.loads(index_path.read_text(encoding="utf-8"))
    counted: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for channel in index.get("channels") or []:
        for claim in channel.get("claims") or []:
            if claim.get("counted"):
                counted.append((claim, channel))
    if not counted:
        return None

    rows: list[dict[str, Any]] = []
    for claim, channel in counted:
        claim_id = str(claim.get("claim_id"))
        spec_path = root_path / "specs" / f"{claim_id}.yaml"
        result_path = root_path / "data" / "backtest" / f"{claim_id}.json"
        if not spec_path.is_file() or not result_path.is_file():
            return None
        if "total_return_2bp" not in claim or "profit_factor_2bp" not in claim:
            return None
        spec = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
        result = json.loads(result_path.read_text(encoding="utf-8"))
        trades = result.get("trades") or []
        bars = [t.get("bars_held") for t in trades if t.get("bars_held") is not None]
        hours = [t.get("hold_hours") for t in trades if t.get("hold_hours") is not None]
        median_bars = _median_of(bars)
        median_hours = _median_of(hours)
        asset = str(claim.get("asset") or spec.get("asset") or "")
        timeframe = str(claim.get("timeframe") or spec.get("timeframe") or "")
        stop_raw = _stop_block(spec)
        stop_label = STOP_LABEL.get(stop_raw, stop_raw)
        ret5 = float(claim.get("total_return") or 0.0)
        ret2 = float(claim.get("total_return_2bp") or 0.0)
        pf5 = float(claim.get("profit_factor") or 0.0)
        pf2 = float(claim.get("profit_factor_2bp") or 0.0)
        passes_5bp = ret5 > 0
        passes_2bp = ret2 > 0
        rows.append(
            {
                "claim_id": claim_id,
                "channel": str(channel.get("name") or ""),
                "channel_id": channel.get("channel_id"),
                "channel_file": channel_filename(channel),
                "title": str(claim.get("title") or spec.get("title") or claim_id),
                "asset": asset,
                "asset_class": ASSET_CLASS.get(asset, "other"),
                "timeframe": timeframe,
                "timeframe_group": TIMEFRAME_GROUPS.get(timeframe, timeframe),
                "direction": str(spec.get("side") or "long"),
                "trades": int(claim.get("trades") or 0),
                "pf5": pf5,
                "ret5": ret5,
                "pf2": pf2,
                "ret2": ret2,
                "median_bars": median_bars,
                "median_hours": median_hours,
                "stop_raw": stop_raw,
                "stop_type": stop_label,
                "passes_5bp": passes_5bp,
                "passes_2bp": passes_2bp,
                "passes_both": passes_5bp and passes_2bp,
                "rule_source": str(claim.get("rule_source") or ""),
                "interpretation": str(claim.get("interpretation") or ""),
                "raw_percentile": claim.get(
                    "matched_exit_random_control_percentile",
                    claim.get("random_control_percentile"),
                ),
                "legacy_percentile": claim.get("random_control_percentile"),
                "adjusted_percentile": float(claim.get("adjusted_percentile") or 0.0),
                "out_of_sample_return": float(claim.get("out_of_sample_return") or 0.0),
            }
        )

    return {
        "root": root_path,
        "index": index,
        "rows": rows,
        "computed_on": str(index.get("computed_on") or "unknown"),
        "n_attempts": int(index.get("multiple_testing_attempts") or 0),
    }


def _group_stats(rows: list[dict[str, Any]], label: str, short: str, dim: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(items)
    passed = sum(1 for r in items if r["passes_both"])
    return {
        "dim": dim,
        "label": label,
        "short": short,
        "n": n,
        "trades": sum(r["trades"] for r in items),
        "med5": median([r["pf5"] for r in items]) if items else None,
        "med2": median([r["pf2"] for r in items]) if items else None,
        "pass": passed,
        "share": (passed / n) if n else None,
    }


def sample_label(n: int) -> str:
    if n == 0:
        return "no counted rules"
    if n < 20:
        return "too small"
    if n < 40:
        return "small"
    return "larger sample"


def build_groups(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    groups["timeframe"] = [
        _group_stats(rows, label, label, "timeframe", [r for r in rows if r["timeframe"] == raw])
        for label, raw in TIMEFRAME_ORDER
    ]
    groups["asset_class"] = [
        _group_stats(rows, label, label, "asset class", [r for r in rows if r["asset_class"] == label])
        for label in ASSET_CLASS_ORDER
    ]
    groups["direction"] = [
        _group_stats(rows, label, label, "direction", [r for r in rows if r["direction"] == label])
        for label in DIRECTION_ORDER
    ]
    groups["holding"] = [
        _group_stats(rows, label, label, "holding time", [r for r in rows if pred(r["median_bars"])])
        for label, pred in HOLDING_BINS
    ]
    groups["stop"] = [
        _group_stats(rows, label, label, "stop type", [r for r in rows if r["stop_type"] == label])
        for label in STOP_ORDER
    ]
    return groups


TraitPredicate = Callable[[dict[str, Any]], bool]


def trait_test(rows: list[dict[str, Any]], label: str, predicate: TraitPredicate) -> dict[str, Any]:
    yes = [r for r in rows if predicate(r)]
    no = [r for r in rows if not predicate(r)]
    a = sum(1 for r in yes if r["passes_both"])
    c = sum(1 for r in no if r["passes_both"])
    p_value = fisher_two_sided(a, len(yes) - a, c, len(no) - c)
    rate_yes = a / len(yes) if yes else 0.0
    rate_no = c / len(no) if no else 0.0
    return {
        "label": label,
        "a": a,
        "n_yes": len(yes),
        "c": c,
        "n_no": len(no),
        "p": p_value,
        "diff": rate_yes - rate_no,
    }


def is_no_price_stop(r: dict[str, Any]) -> bool:
    return r["stop_type"] == "no price stop"


def is_signal_bar_extreme(r: dict[str, Any]) -> bool:
    return r["stop_type"] == "signal_bar_extreme"


def is_intraday(r: dict[str, Any]) -> bool:
    return r["timeframe_group"] in ("5m", "15m", "1h", "4h")


def is_other_stops(r: dict[str, Any]) -> bool:
    return r["stop_type"] not in ("no price stop", "signal_bar_extreme")


def build_traits(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    clear_and_suggestive = [
        trait_test(rows, "No price stop vs rest", is_no_price_stop),
        trait_test(rows, "signal_bar_extreme stop vs rest", is_signal_bar_extreme),
        trait_test(rows, "200 or more trades vs rest", lambda r: r["trades"] >= 200),
        trait_test(rows, "400 or more trades vs rest", lambda r: r["trades"] >= 400),
        trait_test(rows, "Fewer than 100 trades vs rest", lambda r: r["trades"] < 100),
        trait_test(rows, "Median hold 24 hours or more vs rest", lambda r: r["median_hours"] >= 24),
        trait_test(rows, "Intraday 5m-4h vs rest", is_intraday),
        trait_test(rows, "Quoted rule source vs mixed", lambda r: r["rule_source"] == "quoted"),
        trait_test(rows, "Literal vs default interpretation", lambda r: r["interpretation"] == "literal"),
        trait_test(rows, "Median hold at most 3 bars vs rest", lambda r: r["median_bars"] <= 3),
        trait_test(rows, "PF gain 0.2 or more from 5 to 2 bp vs rest", lambda r: (r["pf2"] - r["pf5"]) >= 0.2),
    ]
    noise = [
        trait_test(rows, "Long vs rest", lambda r: r["direction"] == "long"),
        trait_test(rows, "Short vs rest", lambda r: r["direction"] == "short"),
        trait_test(rows, "Both sides vs rest", lambda r: r["direction"] == "both"),
        trait_test(rows, "Index ETF vs rest", lambda r: r["asset_class"] == "index ETF"),
        trait_test(rows, "Crypto vs rest", lambda r: r["asset_class"] == "crypto"),
        trait_test(rows, "Single stock vs rest", lambda r: r["asset_class"] == "single stock"),
        trait_test(rows, "Metals vs rest", lambda r: r["asset_class"] == "metals"),
        trait_test(rows, "Daily vs rest", lambda r: r["timeframe_group"] == "daily"),
        trait_test(rows, "Other stop types vs rest", is_other_stops),
        trait_test(rows, "More than 10 bars vs rest", lambda r: r["median_bars"] > 10),
    ]
    cut = 0.05 / BONFERRONI_TESTS
    clear = [t for t in clear_and_suggestive if t["p"] < cut]
    suggestive = [t for t in clear_and_suggestive if cut <= t["p"] < 0.05]
    return {
        "clear": clear,
        "suggestive": suggestive,
        "noise": noise,
        "all": clear_and_suggestive,
        "cut": cut,
    }  # type: ignore[dict-item]


def build_daily_tests(rows: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    daily = [r for r in rows if r["timeframe_group"] == "daily"]
    return [
        ("signal_bar_extreme vs other stops", trait_test(daily, "", is_signal_bar_extreme)),
        ("no price stop vs price stop", trait_test(daily, "", is_no_price_stop)),
        ("fewer than 100 trades vs 100 or more", trait_test(daily, "", lambda r: r["trades"] < 100)),
        ("median hold 3 bars or more vs 2 bars or less", trait_test(daily, "", lambda r: r["median_bars"] >= 3)),
        ("literal vs default interpretation", trait_test(daily, "", lambda r: r["interpretation"] == "literal")),
        ("quoted vs mixed rule source", trait_test(daily, "", lambda r: r["rule_source"] == "quoted")),
    ]


def result_signature(r: dict[str, Any]) -> tuple[Any, ...]:
    return (r["asset"], r["timeframe"], r["direction"], r["trades"], round(r["pf5"], 6), round(r["ret5"], 6))


def distinct_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        grouped[result_signature(r)].append(r)
    repeats = {k: v for k, v in grouped.items() if len(v) > 1}
    distinct_pass = sum(1 for g in grouped.values() if g[0]["passes_both"])
    return {
        "distinct": len(grouped),
        "distinct_pass": distinct_pass,
        "repeats": repeats,
        "repeat_rows": sum(len(g) for g in repeats.values()),
        "repeat_groups": len(repeats),
    }


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------


def table(headers: list[tuple[str, bool]], rows: list[list[str]]) -> str:
    parts = ['<div class="table-wrap"><table class="strategy-table">']
    head = "".join(f'<th class="num">{h}</th>' if num else f"<th>{h}</th>" for h, num in headers)
    parts.append(f"<thead><tr>{head}</tr></thead><tbody>")
    for row in rows:
        cells = "".join(
            f'<td class="num">{value}</td>' if num else f"<td>{value}</td>"
            for (_, num), value in zip(headers, row)
        )
        parts.append(f"<tr>{cells}</tr>")
    parts.append("</tbody></table></div>")
    return "\n".join(parts)


GROUP_HEADERS = [
    ("Group", False),
    ("Rules", True),
    ("Trades", True),
    ("Median PF 5 bp", True),
    ("Median PF 2 bp", True),
    ("Pass both", True),
    ("Pass both share", True),
    ("Sample", False),
]


def group_table(group_rows: list[dict[str, Any]]) -> str:
    body = []
    for g in group_rows:
        body.append(
            [
                esc(g["label"]),
                str(g["n"]),
                fint(g["trades"]),
                fpf(g["med5"]),
                fpf(g["med2"]),
                f"{g['pass']}/{g['n']}" if g["n"] else "0",
                fpct(g["share"]) if g["n"] else "—",
                sample_label(g["n"]) if g["n"] else "no counted rules",
            ]
        )
    return table(GROUP_HEADERS, body)


def best_worst_rows(group_rows: list[dict[str, Any]]) -> list[list[str]]:
    rows = []
    for g in group_rows:
        rows.append(
            [
                f"{g['dim']}: {esc(g['label'])}",
                str(g["n"]),
                fint(g["trades"]),
                fpf(g["med5"]),
                fpf(g["med2"]),
                f"{g['pass']}/{g['n']} ({fpct(g['share'])})",
                sample_label(g["n"]),
            ]
        )
    return rows


def trait_table_rows(tests: list[dict[str, Any]]) -> list[list[str]]:
    rows = []
    for t in tests:
        rows.append(
            [
                esc(t["label"]),
                share_ci_text(t["a"], t["n_yes"]),
                share_ci_text(t["c"], t["n_no"]),
                fpp(t["diff"]),
                fp(t["p"]),
            ]
        )
    return rows


def _small_group_text(g: dict[str, Any]) -> str:
    short = g["short"]
    if g["dim"] == "holding time":
        name = short.replace("-", "–")
        if name.endswith("s"):
            name = name[:-1]
        name += " group"
    else:
        name = short + " group"
    return f"{name} (n={g['n']})"


def render_body(data: dict[str, Any]) -> str:
    rows: list[dict[str, Any]] = data["rows"]
    computed_on = data["computed_on"]
    n_attempts = data["n_attempts"]
    n = len(rows)
    total_trades = sum(r["trades"] for r in rows)
    channels = {r["channel"] for r in rows}
    n_channels = len(channels)
    pass5 = sum(1 for r in rows if r["passes_5bp"])
    pass2 = sum(1 for r in rows if r["passes_2bp"])
    both = sum(1 for r in rows if r["passes_both"])
    only2 = pass2 - both
    fail_both = sum(1 for r in rows if not r["passes_5bp"] and not r["passes_2bp"])
    diff_groups = build_groups(rows)
    traits = build_traits(rows)
    daily_tests = build_daily_tests(rows)
    distinct = distinct_summary(rows)
    passers_index_order = [r for r in rows if r["passes_both"]]
    passers = sorted(passers_index_order, key=lambda r: -r["pf5"])
    failures = [r for r in rows if not r["passes_both"]]

    lines: list[str] = []
    lines.append(BACK_LINK)
    lines.append(f"<h1>{esc(WHAT_SURVIVES_HEADING)}</h1>")
    lines.append(
        "<p><strong>A pass is a factual test of a public claim on stored history, not a recommendation.</strong> "
        "It does not predict future returns and it does not tell you whether to trade.</p>"
    )
    lines.append(
        f"<p>This page reads the <strong>{n} counted rules</strong> in the scorecard computed on {esc(computed_on)} "
        f"(<strong>{fint(total_trades)} trades</strong>, <strong>{n_channels} channels</strong>) and asks which rules "
        "make money after costs and which rule traits separate the rules that pass from the rules that fail. "
        "It uses only stored results: no new backtest, no new claim test, no spec or rule change.</p>"
    )
    lines.append(
        '<p class="family-summary"><strong>Every rule is tested at 5 bp and 2 bp per side</strong> '
        "(0.05% and 0.02% commission/fee per side) plus one tick of adverse slippage per fill. The 5 bp result "
        "stays the headline number. A rule passes at a cost level when its total return is above zero; this is "
        "the scorecard's <code>winning</code> flag, and in this set it is the same as profit factor above 1.</p>"
    )
    lines.append(
        '<p class="muted">Counted rule = a done backtest with at least 20 trades that is not a later duplicate '
        f"by the scorecard duplicate rule. The multiple-testing N stays <strong>{n_attempts}</strong> because "
        "this pass tests nothing new.</p>"
    )
    lines.append("")

    # Headline
    adj_rows = [r for r in rows if r["adjusted_percentile"] > 0]
    adj_pass = sum(1 for r in adj_rows if r["passes_both"])
    lines.append("<h2>Headline</h2>")
    lines.append("")
    headline_rows = [
        ["Counted rules", str(n), "100.0%"],
        ["Pass at 5 bp per side", str(pass5), fpct(pass5 / n if n else None)],
        ["Pass at 2 bp per side", str(pass2), fpct(pass2 / n if n else None)],
        ["Pass at both cost levels", str(both), fpct(both / n if n else None)],
        ["Pass only at 2 bp per side", str(only2), fpct(only2 / n if n else None)],
        ["Fail at both cost levels", str(fail_both), fpct(fail_both / n if n else None)],
        [
            "Distinct results (repeated rows grouped)",
            str(distinct["distinct"]),
            f"{distinct['distinct_pass']} pass both ({fpct(distinct['distinct_pass'] / distinct['distinct'] if distinct['distinct'] else None)})",
        ],
        [
            f"Adjusted matched-exit percentile above 0 at N = {n_attempts}",
            str(len(adj_rows)),
            f"{adj_pass} pass both",
        ],
    ]
    lines.append(
        table(
            [("Measure", False), ("Rules", True), ("Share of 127 / note", False)],
            headline_rows,
        ).replace("Share of 127 / note", f"Share of {n} / note", 1)
    )
    flip = sum(1 for r in rows if r["passes_5bp"] and not r["passes_2bp"])
    flip_text = "No rule flips the other way." if flip == 0 else f"{flip} rule{'s' if flip != 1 else ''} flip the other way."
    lines.append(
        f"<p>Lower costs help, as expected: all {pass5} rules that pass at 5 bp also pass at 2 bp, and "
        f"{only2} more rules ({fpct(only2 / n if n else None)}) flip from a loss to a profit when the fee drops "
        f"from 5 bp to 2 bp per side. {flip_text}</p>"
    )
    lines.append(
        f"<p>The full table of all {n} counted rules is <code>data/backtest/what_survives.csv</code>: claim id, "
        "channel, rule name, asset, asset class, timeframe, direction, trades, profit factor and total return at "
        "5 bp and 2 bp, median holding bars, stop type, and whether the rule passes at 5 bp, at 2 bp and at both "
        "cost levels. The CSV is sorted by channel, then by profit factor at 5 bp from high to low.</p>"
    )
    channel_counts = Counter(r["channel"] for r in rows)
    top_channels = channel_counts.most_common(2)
    top_total = sum(c for _, c in top_channels)
    if len(top_channels) == 2:
        channel_sentence = (
            f"{word(2).capitalize()} channels own {top_total} of the {n} rules ({fpct(top_total / n)}): "
            f"{esc(top_channels[0][0])} ({top_channels[0][1]} rules) and {esc(top_channels[1][0])} "
            f"({top_channels[1][1]} rules)."
        )
    else:
        channel_sentence = ""
    sources = Counter(r["rule_source"] for r in rows)
    mixed = sources.get("mixed", 0)
    quoted = sources.get("quoted", 0)
    lines.append(
        f'<p class="muted">{channel_sentence} {mixed} rules are <code>mixed</code> (a creator quote plus our '
        f"reading or a documented default) and {quoted} are <code>quoted</code>. The rules are not independent "
        "tests of one idea. Read the group numbers as a description of what happened in these tests, not as a "
        "law about markets.</p>"
    )
    lines.append("")

    # Groups
    lines.append("<h2>Groups</h2>")
    lines.append(
        "<p>Each table gives the number of rules and trades, the median profit factor at both cost levels, and the "
        "share of rules that pass at both costs. <strong>Sample-size rule used on this page:</strong> fewer than "
        "20 rules = <em>too small to claim anything</em>; 20–39 rules = <em>small</em>; 40 or more = "
        "<em>larger sample</em>.</p>"
    )
    lines.append("")
    tf = {g["short"]: g for g in diff_groups["timeframe"]}
    lines.append("<h3>By timeframe</h3>")
    lines.append(group_table(diff_groups["timeframe"]))

    def _has_phrase(g: dict[str, Any]) -> str:
        return f"{g['n']} rule{'s' if g['n'] != 1 else ''}"

    tf_parts = []
    if tf["1m"]["n"] == 0:
        tf_parts.append("No counted rule uses 1m.")
    tf_sentence = (
        f"The 5m group has {_has_phrase(tf['5m'])} and {tf['5m']['pass']} pass; "
        f"the 15m group has {_has_phrase(tf['15m'])} and {tf['15m']['pass']} pass; "
        f"1h has {_has_phrase(tf['1h'])} and {tf['1h']['pass']} pass; "
        f"4h has {_has_phrase(tf['4h'])} and {tf['4h']['pass']} pass; "
        f"weekly has {_has_phrase(tf['weekly'])} and monthly has {_has_phrase(tf['monthly'])}, "
        f"all {tf['weekly']['pass'] + tf['monthly']['pass']} pass."
    )
    small_tf = [tf[k] for k in ("5m", "15m", "1h", "4h", "weekly", "monthly") if tf[k]["n"] < 20]
    tf_tail = " All of these groups are too small to claim anything." if len(small_tf) == 6 else ""
    lines.append(f'<p class="muted">{" ".join(tf_parts)} {tf_sentence}{tf_tail}</p>')

    asset = {g["short"]: g for g in diff_groups["asset_class"]}
    lines.append("<h3>By asset class</h3>")
    lines.append(group_table(diff_groups["asset_class"]))
    asset_small = [g for g in diff_groups["asset_class"] if g["short"] in ("single stock", "futures", "metals") and 0 < g["n"] < 20]
    asset_small_names = join_words([g["short"] for g in asset_small])
    if asset_small_names:
        asset_small_names = asset_small_names[0].upper() + asset_small_names[1:]
    asset_small_text = (
        f" {asset_small_names} have fewer than 20 rules and are too small to claim anything."
        if asset_small
        else ""
    )
    lines.append(
        '<p class="muted">Asset-class map used here: SPY, QQQ, IWM, TLT, TQQQ, VIXY, SPY/TLT and TLT/SPY = '
        "index ETF; AAPL, AMD, MLM, MSFT, TSLA and ES = single stock; BTC-USD and XRP = crypto; CL (WTI futures) "
        "and USO (crude-oil ETF) = futures; GLD (gold ETF) = metals; no counted rule uses EURUSD, so FX has 0 "
        "rules. <strong>ES is the stored Eversource Energy stock series in the spec asset field, not S&amp;P 500 "
        f"futures.</strong>{asset_small_text}</p>"
    )

    direction = {g["short"]: g for g in diff_groups["direction"]}
    lines.append("<h3>By direction</h3>")
    lines.append(group_table(diff_groups["direction"]))
    direction_tests = [t for t in traits["noise"] if t["label"] in ("Long vs rest", "Short vs rest", "Both sides vs rest")]
    direction_p = [t["p"] for t in direction_tests]
    p_lo = min(direction_p) if direction_p else 0.0
    p_hi = max(direction_p) if direction_p else 0.0
    lines.append(
        f'<p class="muted">Short ({direction["short"]["n"]} rules) and both sides ({direction["both"]["n"]} rules) '
        "are too small to claim anything. The difference between long, short and both is inside the noise "
        f"(Fisher p from {p_lo:.2f} to {p_hi:.2f}).</p>"
    )

    holding = {g["short"]: g for g in diff_groups["holding"]}
    hold24 = [r for r in rows if r["median_hours"] >= 24]
    hold_lt = [r for r in rows if r["median_hours"] < 24]
    hold24_pass = sum(1 for r in hold24 if r["passes_both"])
    hold_lt_pass = sum(1 for r in hold_lt if r["passes_both"])
    lines.append("<h3>By holding time</h3>")
    lines.append(group_table(diff_groups["holding"]))
    lines.append(
        '<p class="muted">Holding time is the median of <code>bars_held</code> over all trades of each rule '
        "(from <code>data/backtest/&lt;claim_id&gt;.json</code>), then the rule is put in one bin. Bars differ "
        "in length across timeframes, so the same table also uses hours: "
        f"{len(hold24)} rules have a median hold of 24 hours or more and {hold24_pass} of them pass both costs "
        f"({fpct(hold24_pass / len(hold24) if hold24 else None)}); {len(hold_lt)} rules hold for less than 24 "
        f"hours and {hold_lt_pass} pass ({fpct(hold_lt_pass / len(hold_lt) if hold_lt else None)}). The 11–20 bar "
        f"({holding['11-20 bars']['n']} rules) and more than 20 bar ({holding['>20 bars']['n']} rules) bins are "
        "too small to claim anything.</p>"
    )

    stops = {g["short"]: g for g in diff_groups["stop"]}
    raw_counts = Counter(r["stop_raw"] for r in rows)
    stop_small = [
        g
        for g in diff_groups["stop"]
        if g["short"] not in ("no price stop", "signal_bar_extreme", "signal_bar_extreme + ATR") and 0 < g["n"] < 20
    ]
    stop_small_parts = []
    for i, g in enumerate(stop_small):
        label = esc(g["short"])
        if i == 0 and label:
            label = label[0].upper() + label[1:]
        stop_small_parts.append(f"{label} ({g['n']} rules)" if i == 0 else f"{label} ({g['n']})")
    lines.append("<h3>By stop type</h3>")
    lines.append(group_table(diff_groups["stop"]))
    lines.append(
        '<p class="muted">Stop type is the block name in the spec <code>stop</code> field. <code>none</code> '
        f"({raw_counts.get('none', 0)} rules), <code>pair_none</code> ({raw_counts.get('pair_none', 0)}) and "
        f"<code>sequence_none</code> ({raw_counts.get('sequence_none', 0)}) are grouped as no price stop. "
        f"{join_words(stop_small_parts)} are too small to claim anything.</p>"
    )

    # Best and worst groups
    all_groups = [g for key in ("timeframe", "asset_class", "direction", "holding", "stop") for g in diff_groups[key]]
    eligible = [g for g in all_groups if g["n"] >= 10]
    eligible_sorted = sorted(eligible, key=lambda g: (-g["share"], -g["med5"]))
    best3 = eligible_sorted[:3]
    worst3 = sorted(eligible, key=lambda g: (g["share"], g["med5"]))[:3]
    lines.append("<h2>Best and worst groups</h2>")
    lines.append(
        "<p>Groups from the five tables with at least 10 rules, ranked by the share that passes at both cost "
        "levels (ties: median profit factor at 5 bp). Groups with fewer than 20 rules are marked too small.</p>"
    )
    bw_headers = [
        ("Group", False),
        ("Rules", True),
        ("Trades", True),
        ("Median PF 5 bp", True),
        ("Median PF 2 bp", True),
        ("Pass both", True),
        ("Sample", False),
    ]
    lines.append("<h3>Best 3</h3>")
    lines.append(table(bw_headers, best_worst_rows(best3)))
    lines.append("<h3>Worst 3</h3>")
    lines.append(table(bw_headers, best_worst_rows(worst3)))
    big = [g for g in all_groups if g["n"] >= 20]
    big_best = sorted(big, key=lambda g: (-g["share"], -g["med5"]))[:3]
    big_worst = sorted(big, key=lambda g: (g["share"], g["med5"]))[:3]

    def _bw_name(g: dict[str, Any]) -> str:
        return f"{g['short']} ({fpct(g['share'])}, n={g['n']})"

    small_bw = [g for g in best3 + worst3 if g["n"] < 20]
    small_bw_labels = [_small_group_text(g) for g in small_bw]
    if len(small_bw_labels) > 2:
        small_bw_text = (
            small_bw_labels[0]
            + "".join(", the " + item for item in small_bw_labels[1:-1])
            + " and the "
            + small_bw_labels[-1]
        )
    else:
        small_bw_text = join_words(small_bw_labels)
    small_bw_sentence = (
        f" The {small_bw_text} in the tables above are small samples."
        if small_bw
        else ""
    )
    def _bw_name_list(groups_in: list[dict[str, Any]]) -> str:
        return ", ".join(_bw_name(g) for g in groups_in)

    lines.append(
        '<p class="muted">If only groups with at least 20 rules count, the best are '
        f"{_bw_name_list(big_best)}; the worst are {_bw_name_list(big_worst)}."
        f"{small_bw_sentence}</p>"
    )

    # Traits
    clear = traits["clear"]
    suggestive = traits["suggestive"]
    cut = traits["cut"]
    lines.append("<h2>Traits that separate the survivors from the failures</h2>")
    lines.append(
        f"<p>We compared the share that pass at both cost levels for {BONFERRONI_TESTS} rule traits (tables below). "
        "Each comparison uses a two-sided Fisher exact test on the 2×2 table of pass/fail and a Wilson 95% "
        "confidence interval on each share. With 21 comparisons, a p value of 0.05 is expected about once by "
        f'chance alone, so the clear threshold here is <strong>0.05 / 21 = {cut:.4f}</strong>. "Suggestive" means '
        'p is below 0.05 but above that threshold. "Inside the noise" means p is 0.05 or higher, or the sample '
        "is too small to claim anything.</p>"
    )
    lines.append(f"<h3>Clear differences (p below {cut:.4f})</h3>")
    lines.append("")
    trait_headers = [
        ("Trait", False),
        ("Pass both when trait is present", False),
        ("Pass both when trait is absent", False),
        ("Difference", True),
        ("Fisher p", True),
    ]
    lines.append(table(trait_headers, trait_table_rows(clear)))
    daily_or_slower = [r for r in passers if r["timeframe_group"] in ("daily", "weekly", "monthly")]
    slower_counts = Counter(r["timeframe_group"] for r in daily_or_slower)
    slower_bits = []
    for group in ("daily", "monthly", "weekly"):
        if slower_counts.get(group):
            slower_bits.append(f"{slower_counts[group]} {group}")
    intraday_pass = Counter(r["timeframe"] for r in passers if is_intraday(r))
    intraday_bits = [f"{tf_raw} adds {count}" for tf_raw, count in (("4h", intraday_pass.get("4h", 0)), ("1h", intraday_pass.get("1h", 0))) if count]
    no_pass_tfs = [raw for raw in ("5m", "15m", "1m") if not any(r["passes_both"] and r["timeframe"] == raw for r in rows)]
    no_pass_text = ""
    if no_pass_tfs:
        no_pass_text = f" No counted rule on {join_words(no_pass_tfs, last='or')} passes."
    perm_trades = permutation_p([r["trades"] for r in passers], [r["trades"] for r in failures])
    perm_hours = permutation_p([r["median_hours"] for r in passers], [r["median_hours"] for r in failures])
    all_tests = {t["label"]: t for t in traits["all"] + traits["noise"]}
    sigbar = all_tests["signal_bar_extreme stop vs rest"]
    nostop = all_tests["No price stop vs rest"]
    intraday_piece = f"; {join_words(intraday_bits)}" if intraday_bits else ""
    lines.append(
        f"<p>In plain words: the passers are mostly <strong>daily or slower rules</strong> "
        f"({len(daily_or_slower)} of {both}, {fpct(len(daily_or_slower) / both if both else None)}): "
        f"{join_words(slower_bits)}{intraday_piece}."
        f"{no_pass_text} Across rules, passers have a median of {fint(median([r['trades'] for r in passers]))} "
        f"trades against {fint(median([r['trades'] for r in failures]))} for failures (4,000-draw permutation "
        f"p={perm_trades:.4f}) and a median holding time of {fmed(median([r['median_hours'] for r in passers]))} "
        f"hours against {fmed(median([r['median_hours'] for r in failures]))} hours (p={perm_hours:.4f}). The "
        f"signal_bar_extreme stop (a stop at the signal bar high for shorts or low for longs) is the clearest "
        f"failure marker: {sigbar['a']} of {sigbar['n_yes']} pass ({fpct(sigbar['a'] / sigbar['n_yes'])})"
        f", against {sigbar['c']} of {sigbar['n_no']} ({fpct(sigbar['c'] / sigbar['n_no'])}) for all other stops; "
        f"no price stop has the highest pass share, {nostop['a']} of {nostop['n_yes']} "
        f"({fpct(nostop['a'] / nostop['n_yes'])}).</p>"
    )
    lines.append("<h3>Suggestive only (0.05 or lower, but not below the multiple-testing threshold)</h3>")
    lines.append(table(trait_headers, trait_table_rows(suggestive)))
    lines.append(
        '<p class="muted">The profit-factor gain from 5 bp to 2 bp is a mechanical consequence of a higher profit '
        "factor (a larger absolute fee saving), not an independent rule trait. The 3-bar holding split is the "
        "same dimension as the 24-hour split above; the hours split is the clearer one because it does not "
        "depend on bar length.</p>"
    )
    lines.append("<h3>Inside the noise</h3>")
    lines.append("<ul>")
    lines.append(
        f"<li><strong>Direction:</strong> long {share_text(direction['long']['pass'], direction['long']['n'])}, "
        f"short {share_text(direction['short']['pass'], direction['short']['n'])}, both sides "
        f"{share_text(direction['both']['pass'], direction['both']['n'])}; Fisher p {p_lo:.2f} to {p_hi:.2f}. "
        "Short and both are small samples.</li>"
    )
    asset_tests = all_tests
    etf_test = asset_tests["Index ETF vs rest"]
    crypto_test = asset_tests["Crypto vs rest"]
    lines.append(
        f"<li><strong>Asset class:</strong> index ETF {share_text(etf_test['a'], etf_test['n_yes'])} against all "
        f"other classes {share_text(etf_test['c'], etf_test['n_no'])}, p={etf_test['p']:.2f}; crypto "
        f"{share_text(crypto_test['a'], crypto_test['n_yes'])} against the rest "
        f"{share_text(crypto_test['c'], crypto_test['n_no'])}, p={crypto_test['p']:.2f}. Single stock "
        f"({asset['single stock']['pass']}/{asset['single stock']['n']}), futures "
        f"({asset['futures']['pass']}/{asset['futures']['n']}) and metals "
        f"({asset['metals']['pass']}/{asset['metals']['n']}) are too small to claim anything.</li>"
    )
    daily_test = asset_tests["Daily vs rest"]
    intraday_test = asset_tests["Intraday 5m-4h vs rest"]
    intraday_suffix = "this is suggestive only." if intraday_test["p"] < 0.05 else "this is inside the noise."
    lines.append(
        f"<li><strong>Daily against all other timeframes:</strong> {share_text(daily_test['a'], daily_test['n_yes'])} "
        f"against {share_text(daily_test['c'], daily_test['n_no'])}, p={daily_test['p']:.2f}. The intraday 5m–4h "
        f"group is {share_text(intraday_test['a'], intraday_test['n_yes'])} against "
        f"{share_text(intraday_test['c'], intraday_test['n_no'])}, p={intraday_test['p']:.4f}; {intraday_suffix}</li>"
    )
    other_test = asset_tests["Other stop types vs rest"]
    other_groups = [g for g in diff_groups["stop"] if g["short"] not in ("no price stop", "signal_bar_extreme")]
    other_prose_groups = [
        g
        for g in diff_groups["stop"]
        if g["short"] not in ("no price stop", "signal_bar_extreme", "signal_bar_extreme + ATR") and g["n"] > 0
    ]
    other_labels = join_words([g["short"] for g in other_prose_groups])
    other_sizes = [g["n"] for g in other_prose_groups]
    lines.append(
        f"<li><strong>Other stop types:</strong> {other_labels} together are "
        f"{share_text(other_test['a'], other_test['n_yes'])} against {share_text(other_test['c'], other_test['n_no'])}, "
        f"p={other_test['p']:.2f}; each type alone has {min(other_sizes) if other_sizes else 0} or "
        f"{max(other_sizes) if other_sizes else 0} rules and is too small.</li>"
    )
    long_test = asset_tests["More than 10 bars vs rest"]
    lines.append(
        f"<li><strong>Long holds:</strong> more than 10 bars is {share_text(long_test['a'], long_test['n_yes'])} "
        f"against {share_text(long_test['c'], long_test['n_no'])}, p={long_test['p']:.2f}. The 11–20 bar "
        f"({holding['11-20 bars']['pass']}/{holding['11-20 bars']['n']}) and more than 20 bar "
        f"({holding['>20 bars']['pass']}/{holding['>20 bars']['n']}) bins are too small.</li>"
    )
    small_tfs = [tf[raw] for _, raw in TIMEFRAME_ORDER if raw in tf and 0 < tf[raw]["n"] < 20]
    small_tf_bits = [f"{esc(g['short'])} ({g['pass']}/{g['n']})" for g in small_tfs]
    lines.append(
        f"<li><strong>Small timeframes:</strong> {join_words(small_tf_bits)} are all under 20 rules and are too "
        "small to claim anything.</li>"
    )
    lines.append("</ul>")

    # Daily rules only and stop type x trade count
    daily_rows = [r for r in rows if r["timeframe_group"] == "daily"]
    lines.append("<h2>Daily rules only and stop type × trade count</h2>")
    lines.append(
        "<p>Timeframe, trade count and stop type overlap: intraday rules trade much more often. To see whether the "
        f"pattern holds inside one timeframe, here are the same splits on the {len(daily_rows)} daily rules only:</p>"
    )
    daily_headers = [
        (f"Daily rules only (n = {len(daily_rows)})", False),
        ("Pass both: first group", False),
        ("Pass both: second group", False),
        ("Difference", True),
        ("Fisher p", True),
    ]
    daily_table_rows = []
    for label, t in daily_tests:
        daily_table_rows.append(
            [
                esc(label),
                share_text(t["a"], t["n_yes"]),
                share_text(t["c"], t["n_no"]),
                fpp(t["diff"]),
                fp(t["p"]),
            ]
        )
    lines.append(table(daily_headers, daily_table_rows))
    dt = {label: t for label, t in daily_tests}
    t_sig = dt["signal_bar_extreme vs other stops"]
    t_nostop = dt["no price stop vs price stop"]
    t_lt100 = dt["fewer than 100 trades vs 100 or more"]
    t_hold = dt["median hold 3 bars or more vs 2 bars or less"]
    t_lit = dt["literal vs default interpretation"]
    t_quote = dt["quoted vs mixed rule source"]

    def _cell(n: int, total: int, rate: float) -> str:
        return f"{n} of {total} pass ({fpct(rate)})"

    def p_eq(value: float) -> str:
        text = fp(value)
        return "p&lt;0.0001" if text.startswith("<") else f"p={text}"

    def _stop_trade_group(label: str, trade_label: str, predicate: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
        items = [r for r in rows if predicate(r)]
        passed = sum(1 for r in items if r["passes_both"])
        return {
            "label": label,
            "trade_label": trade_label,
            "n": len(items),
            "pass": passed,
            "share": (passed / len(items)) if items else 0.0,
        }

    nostop_lt100 = _stop_trade_group("no price stop", "<100", lambda r: is_no_price_stop(r) and r["trades"] < 100)
    nostop_ge100 = _stop_trade_group("no price stop", ">=100", lambda r: is_no_price_stop(r) and r["trades"] >= 100)
    price_lt100 = _stop_trade_group("price stop", "<100", lambda r: not is_no_price_stop(r) and r["trades"] < 100)
    price_ge100 = _stop_trade_group("price stop", ">=100", lambda r: not is_no_price_stop(r) and r["trades"] >= 100)

    lines.append(
        '<p class="muted">Inside daily rules, signal_bar_extreme '
        f"({p_eq(t_sig['p'])}), fewer than 100 trades "
        f"({p_eq(t_lt100['p'])}) and median hold of 3 bars or more ({p_eq(t_hold['p'])}) stay clear; no price "
        f"stop vs price stop ({p_eq(t_nostop['p'])}) and literal vs default ({p_eq(t_lit['p'])}) are weaker, and "
        f"quoted vs mixed is {p_eq(t_quote['p'])}. These six daily-only checks are separate from the 21 tests above. "
        f"The table below crosses stop type with trade count for all {n} rules: the large failing cell is "
        "<strong>a price stop with 100 or more trades: "
        f"{_cell(price_ge100['pass'], price_ge100['n'], price_ge100['share'])}</strong>. A price stop with fewer "
        f"than 100 trades passes {_cell(price_lt100['pass'], price_lt100['n'], price_lt100['share']).replace(' pass (', ' (')}, "
        f"no price stop with 100 or more passes {_cell(nostop_ge100['pass'], nostop_ge100['n'], nostop_ge100['share']).replace(' pass (', ' (')}, "
        f"and no price stop with fewer than 100 trades passes {nostop_lt100['pass']} of {nostop_lt100['n']} "
        f"({sample_label(nostop_lt100['n'])}).</p>"
    )
    stop_x_rows = []
    for g in (nostop_lt100, nostop_ge100, price_lt100, price_ge100):
        stop_x_rows.append(
            [
                g["label"],
                esc(g["trade_label"]),
                str(g["n"]),
                str(g["pass"]),
                fpct(g["share"]),
                sample_label(g["n"]),
            ]
        )
    lines.append(
        table(
            [
                ("Stop type", False),
                ("Trades", False),
                ("Rules", True),
                ("Pass both", True),
                ("Share", True),
                ("Sample", False),
            ],
            stop_x_rows,
        )
    )

    # Multiple testing
    lines.append("<h2>What survives the multiple-testing rule</h2>")
    threshold = 1 - 1 / n_attempts if n_attempts else 0.0
    lines.append(
        '<p>The repo\'s scorecard multiple-testing correction is <code>adjusted percentile = max(0, 1 − N × '
        f"(1 − raw percentile))</code>, with N = {n_attempts} done specs that have a matched-exit percentile "
        f"(percentile vs random entries with the same exits). A rule keeps an adjusted percentile above zero only when its raw "
        f"matched-exit percentile is at least 1 − 1/{n_attempts} (about {threshold:.4f}). The legacy random percentile is kept in the scorecard JSON.</p>"
    )
    lines.append("<ul>")
    adj_values = Counter(f"{r['adjusted_percentile']:.2f}" for r in adj_rows)
    adj_bits = join_words([f"{count} at {value}" for value, count in sorted(adj_values.items(), key=lambda kv: (-float(kv[0]), kv[0]))])
    adj_zero = sum(1 for r in rows if r["adjusted_percentile"] <= 0)
    failing_adj = [r for r in adj_rows if not r["passes_both"]]
    failing_text = ""
    if len(failing_adj) == 1:
        f = failing_adj[0]
        failing_text = (
            f" The one that fails is {esc(f['channel'])} {esc(f['asset'])} {esc(f['timeframe'])} "
            f"({fint(f['trades'])} trades, profit factor {fpf(f['pf5'])}, total return "
            f"−{abs(f['ret5']) * 100:.1f}%; raw matched-exit percentile {float(f['raw_percentile'] or 0):.3f})."
        )
    one_groups = [g for g in distinct["repeats"].values() if len(g) == 3 and all(r["asset"] == "SPY" and r["adjusted_percentile"] == 1.0 for r in g)]
    ones_total = sum(1 for r in rows if round(r["adjusted_percentile"], 2) == 1.0)
    three_text = ""
    if one_groups and len(one_groups[0]) == 3:
        three_text = (
            f" {word(len(one_groups[0])).capitalize()} of the {word(ones_total)} rules at 1.00 are the same SPY "
            "result repeated in three articles."
        )
    lines.append(
        f"<li><strong>{len(adj_rows)} of {n} rules keep an adjusted percentile above zero:</strong> {adj_bits}. "
        f"{adj_zero} rules are at 0. <strong>{adj_pass} of the {len(adj_rows)} pass both cost levels.</strong>"
        f"{failing_text}{three_text}</li>"
    )
    rep = distinct["repeats"]
    rep_examples = ""
    if rep:
        group_three = next((g for g in rep.values() if len(g) == 3), None)
        group_200 = next(
            (
                g
                for g in rep.values()
                if len(g) == 2
                and all(r["asset"] == "SPY" and "200-Day" in r["title"] for r in g)
            ),
            None,
        )
        examples = []
        if group_three:
            g0 = group_three[0]
            examples.append(
                f"{word(len(group_three))} {esc(g0['asset'])} {esc(g0['timeframe'])} rules with "
                f"{fint(g0['trades'])} trades and profit factor {fpf(g0['pf5'])}"
            )
        if group_200:
            g0 = group_200[0]
            examples.append(
                f"{word(len(group_200))} {esc(g0['asset'])} 200-day rules with {fint(g0['trades'])} trades "
                f"and profit factor {fpf(g0['pf5'])}"
            )
        if len(examples) == 2:
            rep_examples = f" (for example {examples[0]}, and {examples[1]})"
        elif examples:
            rep_examples = f" (for example {examples[0]})"
        else:
            rep_examples = ""
    if rep:
        rep_text = (
            f"the {n} counted rows contain {distinct['distinct']} distinct results. {distinct['repeat_rows']} rows "
            f"in {distinct['repeat_groups']} groups repeat the exact trades, profit factor and total return of "
            f"another counted rule from a different source article{rep_examples}. They stay counted because the "
            "scorecard duplicate rule only removes the same source article plus the same test set. "
        )
    else:
        rep_text = f"the {n} counted rows contain {distinct['distinct']} distinct results. "
    lines.append(
        f"<li><strong>Repeated results:</strong> {rep_text}<strong>{distinct['distinct_pass']} of "
        f"{distinct['distinct']} distinct results ({fpct(distinct['distinct_pass'] / distinct['distinct'] if distinct['distinct'] else None)}) "
        f"pass both cost levels.</strong> Full counts stay {both} of {n} counted rows.</li>"
    )
    oos_pass = sum(1 for r in passers if r["out_of_sample_return"] > 0)
    oos_fail = sum(1 for r in failures if r["out_of_sample_return"] > 0)
    raw_hi = [r for r in rows if float(r["raw_percentile"] or 0) >= 0.95]
    raw_hi_pass = sum(1 for r in raw_hi if r["passes_both"])
    n_fail = len(failures)
    lines.append(
        "<li><strong>Consistency checks (not rule traits):</strong> "
        f"{oos_pass} of {both} passers ({fpct(oos_pass / both if both else None)}) have a positive out-of-sample "
        f"return, against {oos_fail} of {n_fail} failures ({fpct(oos_fail / n_fail if n_fail else None)}). "
        f"{raw_hi_pass} of {len(raw_hi)} rules with a raw matched-exit percentile (percentile vs random entries with the same exits) of 0.95 or more pass both. "
        "Both are stored result fields, not extra tests.</li>"
    )
    lines.append("</ul>")
    lines.append("")

    # Passers table
    lines.append(f"<h2>Rules that pass at both cost levels ({len(passers)})</h2>")
    lines.append(
        "<p>Every counted rule that passes at 5 bp and at 2 bp per side, sorted by profit factor at 5 bp from high "
        "to low. Total return is over each rule's full stored test window, not annualized. Channel names link to "
        "the Part 1 channel page and rule names link to the Part 2 strategy page. The full "
        f"{n}-rule table is in <code>data/backtest/what_survives.csv</code>.</p>"
    )
    passer_rows = []
    for r in passers:
        passer_rows.append(
            [
                f'<a href="../channels/{esc(r["channel_file"])}">{esc(r["channel"])}</a>',
                f'<a href="{esc(r["claim_id"])}.html">{esc(r["title"])}</a>',
                esc(r["asset"]),
                esc(r["timeframe"]),
                esc(r["direction"]),
                fint(r["trades"]),
                fpf(r["pf5"]),
                fret(r["ret5"]),
                fpf(r["pf2"]),
                fret(r["ret2"]),
                fmed(r["median_bars"]),
                esc(r["stop_raw"]),
            ]
        )
    lines.append(
        table(
            [
                ("Channel", False),
                ("Rule", False),
                ("Asset", False),
                ("Timeframe", False),
                ("Direction", False),
                ("Trades", True),
                ("PF 5 bp", True),
                ("Total return 5 bp", True),
                ("PF 2 bp", True),
                ("Total return 2 bp", True),
                ("Median hold (bars)", True),
                ("Stop type", False),
            ],
            passer_rows,
        )
    )
    lines.append(
        '<p class="muted">Source files: <code>data/backtest/what_survives.csv</code>, '
        "<code>data/scorecards/index.json</code>, <code>specs/&lt;claim_id&gt;.yaml</code> and "
        "<code>data/backtest/&lt;claim_id&gt;.json</code>. Method: <code>docs/backtest-methods.md</code>, "
        'section "What survives at both cost levels". '
        f"Computed on {esc(computed_on)}. No new backtest; multiple-testing N stays {n_attempts}; no label, "
        "threshold, band, fee, cost or cap changed.</p>"
    )
    lines.append(BACK_LINK)
    return "\n".join(lines)


def render_csv(data: dict[str, Any]) -> str:
    rows = sorted(data["rows"], key=lambda r: (r["channel"], -r["pf5"]))
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    for r in rows:
        writer.writerow(
            [
                r["claim_id"],
                r["channel"],
                r["title"],
                r["asset"],
                r["asset_class"],
                r["timeframe"],
                r["timeframe_group"],
                r["direction"],
                r["trades"],
                f"{r['pf5']:.4f}",
                f"{r['ret5'] * 100:.4f}",
                f"{r['pf2']:.4f}",
                f"{r['ret2'] * 100:.4f}",
                f"{r['median_bars']:.2f}",
                r["stop_raw"],
                "true" if r["passes_5bp"] else "false",
                "true" if r["passes_2bp"] else "false",
                "true" if r["passes_both"] else "false",
            ]
        )
    return buffer.getvalue()


def render_full_page(root: str | Path | None, data: dict[str, Any] | None = None) -> str:
    """Render the complete HTML page with the site header, banner and footer."""
    root_path = Path(root).resolve() if root is not None else ROOT_DEFAULT
    if data is None:
        data = load_dataset(root_path)
        if data is None:
            raise FileNotFoundError("missing counted rules, specs or backtest results")
    repo_root = Path(__file__).resolve().parents[1]
    src_root = repo_root / "src"
    src_site = src_root / "site"
    for path in (str(src_root), str(src_site)):
        if path not in sys.path:
            sys.path.insert(0, path)
    import site_builder  # type: ignore

    index = data["index"]
    return site_builder.render_page(
        title=PAGE_TITLE,
        body=render_body(data),
        index=index,
        prefix="../",
    )


def render_page_body(root: str | Path | None = None) -> str | None:
    """Body HTML for the site builder; None when counted data is not available."""
    data = load_dataset(root)
    if data is None:
        return None
    return render_body(data)


def build(root: str | Path | None = None, *, write: bool = True) -> dict[str, Any]:
    root_path = Path(root).resolve() if root is not None else ROOT_DEFAULT
    data = load_dataset(root_path)
    if data is None:
        raise FileNotFoundError("missing counted rules, specs or backtest results")
    csv_text = render_csv(data)
    page_html = render_full_page(root_path, data)
    csv_path = root_path / CSV_REL
    page_path = root_path / PAGE_REL
    if write:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        page_path.parent.mkdir(parents=True, exist_ok=True)
        csv_path.write_text(csv_text, encoding="utf-8", newline="")
        page_path.write_text(page_html, encoding="utf-8")
    rows = data["rows"]
    return {
        "rows": len(rows),
        "pass_5bp": sum(1 for r in rows if r["passes_5bp"]),
        "pass_2bp": sum(1 for r in rows if r["passes_2bp"]),
        "pass_both": sum(1 for r in rows if r["passes_both"]),
        "distinct": distinct_summary(rows)["distinct"],
        "distinct_pass": distinct_summary(rows)["distinct_pass"],
        "csv_text": csv_text,
        "page_html": page_html,
        "csv_path": csv_path,
        "page_path": page_path,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the what-survives CSV and site page.")
    parser.add_argument("--root", default=str(ROOT_DEFAULT), help="Repo root (default: repo root)")
    parser.add_argument("--check", action="store_true", help="Compare outputs with the committed files; write nothing")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        result = build(root, write=not args.check)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.check:
        problems = []
        for key, path_key in (("csv_text", "csv_path"), ("page_html", "page_path")):
            path = result[path_key]
            current = None
            if path.is_file():
                with path.open(encoding="utf-8", newline="") as handle:
                    current = handle.read()
            if current != result[key]:
                problems.append(str(path))
        if problems:
            print("stale: " + ", ".join(problems), file=sys.stderr)
            return 1
        print(
            f"what-survives OK: {result['rows']} rules, pass 5 bp {result['pass_5bp']}, "
            f"pass 2 bp {result['pass_2bp']}, pass both {result['pass_both']}, "
            f"distinct {result['distinct']} ({result['distinct_pass']} pass both)"
        )
        return 0
    print(
        f"wrote {CSV_REL} and {PAGE_REL}: {result['rows']} rules, pass both {result['pass_both']} of "
        f"{result['rows']}, distinct {result['distinct']} ({result['distinct_pass']} pass both)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
