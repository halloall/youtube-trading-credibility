"""Call-by-call audit of stored forward calls against stored daily prices.

The audit recomputes every stored forward call from the read-only daily price
files using the same entry, exit, return and hit definition as the forward
return scorer (``docs/forward-returns.md``). It never edits the stored calls,
the forward summary, the forward bands or any backtest value.
"""

from __future__ import annotations

import csv
import json
import math
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from forward.scorer import (
    HORIZONS,
    _claim_with_source_text,
    benchmark_for_ticker,
    load_daily_bars,
    score_call,
    utc_date,
)

AUDIT_CSV_RELATIVE = Path("data") / "forward" / "call_audit.csv"
EXAMPLE_SIDE_LIMIT = 10

BASE_AUDIT_COLUMNS = [
    "call_id",
    "claim_id",
    "channel",
    "channel_id",
    "source_type",
    "video",
    "video_title",
    "source_url",
    "call_date",
    "date_source",
    "ticker",
    "direction",
    "target_or_claim_text",
    "entry_date",
    "entry_price",
    "benchmark",
    "repeat_count",
]

HORIZON_AUDIT_FIELDS = (
    "status",
    "data_available",
    "realised_return",
    "directional_return",
    "excess_return",
    "hit",
    "exit_date",
    "exit_price",
)

AUDIT_COLUMNS = list(BASE_AUDIT_COLUMNS)
for _key, _label, _days in HORIZONS:
    AUDIT_COLUMNS.extend(f"{field}_{_key}" for field in HORIZON_AUDIT_FIELDS)


def _clean_text(value: Any) -> str:
    text = str(value or "").strip()
    return re.sub(r"\s+", " ", text)


def _finite_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _load_claims_index(root: Path) -> dict[str, dict[str, Any]]:
    path = root / "data" / "claims" / "index.jsonl"
    claims: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return claims
    try:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(row, dict) and row.get("claim_id"):
                    claims[str(row["claim_id"])] = row
    except OSError:
        return claims
    return claims


def claim_target_or_text(
    root: Path,
    claim: dict[str, Any] | None,
    call: dict[str, Any] | None = None,
) -> str:
    """Return the target text, or the claim text when no target is stored.

    Priority: stored ``target_rule``; else the claim's stored ``quoted_text``
    (from the per-claim JSON when the index row omits it); else
    ``entry_rule``; else the call/source title.
    """
    claim = claim or {}
    call = call or {}
    target = _clean_text(claim.get("target_rule"))
    if target:
        return target
    full = _claim_with_source_text(root, claim) if claim else claim
    quoted = _clean_text(full.get("quoted_text"))
    if quoted:
        return quoted
    entry_rule = _clean_text(claim.get("entry_rule"))
    if entry_rule:
        return entry_rule
    return _clean_text(call.get("title") or claim.get("title"))


def _empty_horizons(status: str = "no_next_bar") -> dict[str, dict[str, Any]]:
    return {
        key: {"trading_days": days, "status": status}
        for key, _label, days in HORIZONS
    }


def audit_calls(root: str | Path = ".") -> tuple[list[dict[str, Any]], str | None]:
    """Recompute every stored forward call from stored daily price files.

    Returns the per-call rows and the newest daily date used (ISO date or
    None). The stored call metadata is read from ``data/forward/calls.json``.
    The stored horizon values are not copied: every horizon is recomputed with
    ``forward.scorer.score_call`` and the stored daily bars.
    """
    root_path = Path(root).resolve()
    calls_path = root_path / "data" / "forward" / "calls.json"
    if not calls_path.is_file():
        return [], None
    try:
        stored_calls = json.loads(calls_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return [], None
    if not isinstance(stored_calls, list):
        return [], None

    claims = _load_claims_index(root_path)
    prices: dict[str, Any] = {}
    latest_date = None
    text_cache: dict[str, str] = {}
    rows: list[dict[str, Any]] = []

    def get_bars(ticker: str) -> Any:
        nonlocal latest_date
        if not ticker:
            return None
        if ticker not in prices:
            bars = load_daily_bars(root_path, ticker)
            prices[ticker] = bars
            if bars and bars.dates:
                if latest_date is None or bars.dates[-1] > latest_date:
                    latest_date = bars.dates[-1]
        return prices[ticker]

    for stored in stored_calls:
        if not isinstance(stored, dict):
            continue
        claim_id = str(stored.get("claim_id") or "")
        ticker = str(stored.get("asset") or "").strip()
        direction = str(stored.get("direction") or "").strip().lower()
        call_date = utc_date(stored.get("call_date"))
        claim = claims.get(claim_id) or {}
        if claim_id not in text_cache:
            text_cache[claim_id] = claim_target_or_text(root_path, claim, stored)
        target_text = text_cache[claim_id]

        if ticker:
            get_bars(ticker)
            get_bars(benchmark_for_ticker(ticker))

        claim_like = {
            "claim_id": claim_id,
            "channel": stored.get("channel"),
            "channel_id": stored.get("channel_id"),
            "title": stored.get("title"),
            "source_type": stored.get("source_type"),
            "source_id": stored.get("source_id"),
            "source_url": stored.get("source_url"),
            "direction": direction,
            "assets": [ticker] if ticker else [],
        }
        if call_date is None:
            fresh: dict[str, Any] = {
                "call_id": f"{claim_id}:{ticker}",
                "entry_date": None,
                "entry_price": None,
                "benchmark": benchmark_for_ticker(ticker) if ticker else "",
                "horizons": _empty_horizons("no_call_date"),
            }
        else:
            fresh = score_call(
                claim_like,
                ticker,
                call_date,
                str(stored.get("date_source") or "claim"),
                prices,
            )

        row: dict[str, Any] = {
            "call_id": str(stored.get("call_id") or fresh.get("call_id") or f"{claim_id}:{ticker}"),
            "claim_id": claim_id,
            "channel": str(stored.get("channel") or ""),
            "channel_id": str(stored.get("channel_id") or ""),
            "source_type": str(stored.get("source_type") or ""),
            "video": str(stored.get("source_id") or ""),
            "video_title": _clean_text(stored.get("title")),
            "source_url": str(stored.get("source_url") or ""),
            "call_date": call_date.isoformat() if call_date else str(stored.get("call_date") or ""),
            "date_source": str(stored.get("date_source") or ""),
            "ticker": ticker,
            "direction": direction,
            "target_or_claim_text": target_text,
            "entry_date": fresh.get("entry_date") or "",
            "entry_price": fresh.get("entry_price"),
            "benchmark": fresh.get("benchmark") or (benchmark_for_ticker(ticker) if ticker else ""),
            "repeat_count": stored.get("repeat_count", 1),
        }
        for key, _label, _days in HORIZONS:
            horizon = (fresh.get("horizons") or {}).get(key) or {}
            status = str(horizon.get("status") or "missing")
            available = status == "scored"
            raw = _finite_float(horizon.get("raw_return"))
            directional = _finite_float(horizon.get("directional_return")) if available else None
            excess = _finite_float(horizon.get("excess_return")) if available else None
            hit = ""
            if available and horizon.get("right") is not None:
                hit = "hit" if bool(horizon.get("right")) else "miss"
            row[f"status_{key}"] = status
            row[f"data_available_{key}"] = "yes" if available else "no"
            row[f"realised_return_{key}"] = raw if available else None
            row[f"directional_return_{key}"] = directional
            row[f"excess_return_{key}"] = excess
            row[f"hit_{key}"] = hit
            row[f"exit_date_{key}"] = str(horizon.get("exit_date") or "")
            row[f"exit_price_{key}"] = horizon.get("exit_price")
        rows.append(row)

    return rows, latest_date.isoformat() if latest_date is not None else None


def write_call_audit_csv(rows: list[dict[str, Any]], path: str | Path) -> Path:
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=AUDIT_COLUMNS,
            extrasaction="ignore",
            lineterminator="\n",
        )
        writer.writeheader()
        for row in rows:
            written: dict[str, Any] = {}
            for column in AUDIT_COLUMNS:
                value = row.get(column)
                if value is None:
                    written[column] = ""
                elif isinstance(value, float):
                    written[column] = "" if not math.isfinite(value) else value
                else:
                    written[column] = value
            writer.writerow(written)
    return out_path


def _horizon_summary(channel_rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    scored = [row for row in channel_rows if row.get(f"data_available_{key}") == "yes"]
    returns = [
        value
        for value in (_finite_float(row.get(f"realised_return_{key}")) for row in scored)
        if value is not None
    ]
    directional = [
        value
        for value in (_finite_float(row.get(f"directional_return_{key}")) for row in scored)
        if value is not None
    ]
    hit_rows = [
        row for row in scored if str(row.get(f"hit_{key}") or "") in ("hit", "miss")
    ]
    hits = sum(1 for row in hit_rows if row.get(f"hit_{key}") == "hit")
    n = len(scored)
    no_data = len(channel_rows) - n
    return {
        "n": n,
        "scored_calls": n,
        "hits": hits,
        "misses": len(hit_rows) - hits,
        "hit_rate": (hits / len(hit_rows)) if hit_rows else None,
        "median_realised_return": statistics.median(returns) if returns else None,
        "median_directional_return": statistics.median(directional) if directional else None,
        "no_data": no_data,
        "no_data_share": (no_data / len(channel_rows)) if channel_rows else 0.0,
        "status_counts": dict(sorted(Counter(str(row.get(f"status_{key}") or "") for row in channel_rows).items())),
    }


def summarize_audit(
    rows: list[dict[str, Any]],
    price_data_through: str | None = None,
) -> dict[str, Any]:
    """Build per-channel statistics, findings and 20 example calls."""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row.get("channel") or "Unknown"), []).append(row)

    channels: list[dict[str, Any]] = []
    for channel in sorted(grouped):
        channel_rows = grouped[channel]
        id_counts = Counter(
            str(row.get("channel_id") or "")
            for row in channel_rows
            if row.get("channel_id")
        )
        channel_id = ""
        if id_counts:
            channel_id = sorted(id_counts.items(), key=lambda item: (-item[1], item[0]))[0][0]
        fully_unavailable = sum(
            1
            for row in channel_rows
            if all(row.get(f"data_available_{key}") != "yes" for key, _l, _d in HORIZONS)
        )
        channel_row = {
            "channel": channel,
            "channel_id": channel_id,
            "calls": len(channel_rows),
            "calls_with_no_stored_data": fully_unavailable,
            "no_stored_data_share": (
                fully_unavailable / len(channel_rows) if channel_rows else 0.0
            ),
            "horizons": {
                key: _horizon_summary(channel_rows, key)
                for key, _label, _days in HORIZONS
            },
        }
        channels.append(channel_row)

    totals = {
        "calls": len(rows),
        "calls_with_no_stored_data": sum(
            1
            for row in rows
            if all(row.get(f"data_available_{key}") != "yes" for key, _l, _d in HORIZONS)
        ),
        "horizons": {
            key: _horizon_summary(rows, key) for key, _label, _days in HORIZONS
        },
    }
    totals["no_stored_data_share"] = (
        totals["calls_with_no_stored_data"] / totals["calls"] if totals["calls"] else 0.0
    )

    # Examples: 10 biggest right and 10 biggest wrong by 1-week directional
    # return. Directional return is positive for a right call and negative for
    # a wrong call, whichever direction the call named.
    scored_1w: list[tuple[float, dict[str, Any]]] = []
    for row in rows:
        if row.get("data_available_1w") != "yes":
            continue
        directional = _finite_float(row.get("directional_return_1w"))
        if directional is not None:
            scored_1w.append((directional, row))
    rights = sorted(
        ((value, row) for value, row in scored_1w if value > 0),
        key=lambda item: (-item[0], str(item[1].get("call_id") or "")),
    )
    wrongs = sorted(
        ((value, row) for value, row in scored_1w if value <= 0),
        key=lambda item: (item[0], str(item[1].get("call_id") or "")),
    )
    examples: list[dict[str, Any]] = []
    for group, selected in (
        ("biggest right", rights[:EXAMPLE_SIDE_LIMIT]),
        ("biggest wrong", wrongs[:EXAMPLE_SIDE_LIMIT]),
    ):
        for rank, (_value, row) in enumerate(selected, start=1):
            example = dict(row)
            example["example_group"] = group
            example["example_rank"] = rank
            examples.append(example)

    beat: list[dict[str, Any]] = []
    not_beat: list[dict[str, Any]] = []
    no_1w: list[dict[str, Any]] = []
    for channel in channels:
        horizon = channel["horizons"]["1w"]
        if horizon["n"] == 0:
            no_1w.append(channel)
        elif horizon["hit_rate"] is not None and horizon["hit_rate"] > 0.5:
            beat.append(channel)
        else:
            not_beat.append(channel)
    beat.sort(
        key=lambda row: (
            -(row["horizons"]["1w"]["hit_rate"] or 0.0),
            -row["horizons"]["1w"]["n"],
            row["channel"],
        )
    )
    not_beat.sort(
        key=lambda row: (
            row["horizons"]["1w"]["hit_rate"] if row["horizons"]["1w"]["hit_rate"] is not None else 1.0,
            -row["horizons"]["1w"]["n"],
            row["channel"],
        )
    )
    no_1w.sort(key=lambda row: row["channel"])

    contradictions: list[dict[str, Any]] = []
    for channel in channels:
        week = channel["horizons"]["1w"]
        year = channel["horizons"]["1y"]
        if not (week["n"] > 0 and year["n"] > 0):
            continue
        week_rate = week["hit_rate"]
        year_rate = year["hit_rate"]
        if week_rate is None or year_rate is None:
            continue
        if (week_rate > 0.5 and year_rate <= 0.5) or (
            week_rate <= 0.5 and year_rate > 0.5
        ):
            contradictions.append(
                {
                    "channel": channel["channel"],
                    "channel_id": channel["channel_id"],
                    "week": week,
                    "year": year,
                }
            )
    contradictions.sort(key=lambda row: row["channel"])

    return {
        "source": "data/forward/calls.json",
        "price_data_through": price_data_through,
        "calls_audited": len(rows),
        "calls_with_no_stored_data": totals["calls_with_no_stored_data"],
        "horizons": [
            {"key": key, "label": label, "trading_days": days}
            for key, label, days in HORIZONS
        ],
        "columns": AUDIT_COLUMNS,
        "fees_applied": False,
        "fees_note": (
            "No fees or slippage are applied to forward returns. The 5 bp and 2 bp "
            "cost levels apply only to the backtests and are not part of this forward audit."
        ),
        "channels": channels,
        "totals": totals,
        "examples": examples,
        "example_rule": (
            "10 calls with the largest positive and 10 with the largest negative "
            "directional return at 1 week (5 trading days). Directional return is "
            "the raw return for a long call and minus the raw return for a short call."
        ),
        "findings": {
            "coin_flip_rule": (
                "Beat a coin flip = 1-week hit rate strictly above 50%. A hit rate "
                "of exactly 50% does not beat a coin flip."
            ),
            "contradiction_rule": (
                "Contradiction = both 1-week and 1-year have at least one scored "
                "call and their hit rates fall on opposite sides of 50% (above "
                "versus 50% or below)."
            ),
            "coin_flip_beat": beat,
            "coin_flip_not_beat": not_beat,
            "no_1w_data": no_1w,
            "contradictions": contradictions,
        },
    }


def build_forward_audit(root: str | Path = ".") -> dict[str, Any]:
    """Return the audit rows and summary without writing files."""
    rows, through = audit_calls(root)
    return {"rows": rows, "summary": summarize_audit(rows, through)}


def write_call_audit(root: str | Path = ".") -> tuple[Path, dict[str, Any]]:
    """Recompute the audit, write ``data/forward/call_audit.csv`` and return it."""
    root_path = Path(root).resolve()
    rows, through = audit_calls(root_path)
    out_path = write_call_audit_csv(rows, root_path / AUDIT_CSV_RELATIVE)
    return out_path, summarize_audit(rows, through)
