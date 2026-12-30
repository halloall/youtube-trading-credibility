"""Recompute a stratified sample of 20 stored forward calls from daily Parquet bars."""

from __future__ import annotations

import json
import math
import random
from bisect import bisect_right
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261230
SAMPLE_SIZE = 20
TOL = 1e-12
HORIZON_DAYS = 5
BENCHMARKS = {"stocks": "SPY", "fx": "SPY", "crypto": "BTC-USD"}


def _utc_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).date()


def _load_claims(root: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    path = root / "data" / "claims" / "index.jsonl"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                if row.get("claim_id"):
                    out[str(row["claim_id"])] = row
    return out


def _load_video_dates(root: Path) -> dict[str, date]:
    dates: dict[str, date] = {}
    catalog = root / "data" / "youtube" / "catalog.jsonl"
    if catalog.is_file():
        for line in catalog.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            when = None
            for key in ("published_at", "upload_date", "publish_date", "published_date"):
                when = _utc_date(row.get(key))
                if when is not None:
                    break
            if when is not None:
                for key in ("video_id", "source_id", "id"):
                    if row.get(key):
                        dates.setdefault(str(row[key]), when)
    fallback = root / "data" / "forward" / "video_dates.json"
    if fallback.is_file():
        doc = json.loads(fallback.read_text(encoding="utf-8"))
        for video_id, value in doc.items():
            when = _utc_date(value.get("published_at") if isinstance(value, dict) else value)
            if when is None and isinstance(value, dict):
                when = _utc_date(value.get("date"))
            if when is not None:
                dates.setdefault(str(video_id), when)
    return dates


def _load_post_dates(root: Path) -> dict[str, date]:
    dates: dict[str, date] = {}
    blog = root / "data" / "blog" / "index.jsonl"
    if blog.is_file():
        for line in blog.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            when = _utc_date(row.get("published_at"))
            if when is None:
                continue
            for key in ("item_id", "post_id", "source_id", "id"):
                if row.get(key):
                    dates.setdefault(str(row[key]), when)
    return dates


def sample_forward_calls(calls: list[dict[str, Any]], seed: int = SEED, per_channel: int = 2) -> list[dict[str, Any]]:
    """Deterministic stratified sample: two 1-week scored calls per channel."""
    by_channel: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for call in calls:
        horizon = (call.get("horizons") or {}).get("1w") or {}
        if horizon.get("status") == "scored":
            by_channel[str(call.get("channel"))].append(call)
    rng = random.Random(seed)
    sample: list[dict[str, Any]] = []
    used: set[str] = set()
    for channel in sorted(by_channel):
        pool = sorted(by_channel[channel], key=lambda c: str(c.get("call_id")))
        rng.shuffle(pool)
        for call in pool[:per_channel]:
            sample.append(call)
            used.add(str(call.get("call_id")))
    if len(sample) < SAMPLE_SIZE:
        remainder = sorted(
            (
                call
                for call in calls
                if ((call.get("horizons") or {}).get("1w") or {}).get("status") == "scored"
                and str(call.get("call_id")) not in used
            ),
            key=lambda c: str(c.get("call_id")),
        )
        rng.shuffle(remainder)
        sample.extend(remainder[: SAMPLE_SIZE - len(sample)])
    return sample[:SAMPLE_SIZE]


def _load_daily(root: Path, ticker: str, cache: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if ticker in cache:
        return cache[ticker]
    path = root / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
    doc: dict[str, Any] = {"exists": path.is_file(), "rows": [], "by_date": {}}
    if path.is_file():
        frame = pd.read_parquet(path, columns=["date", "open", "close"])
        frame = frame.copy()
        frame["date"] = pd.to_datetime(frame["date"]).dt.date
        frame = frame.sort_values("date").drop_duplicates("date", keep="last")
        dates: list[date] = []
        opens: list[float] = []
        closes: list[float] = []
        by_date: dict[date, tuple[float, float]] = {}
        for row in frame.itertuples(index=False):
            o, c = float(row.open), float(row.close)
            if math.isfinite(o) and math.isfinite(c):
                dates.append(row.date)
                opens.append(o)
                closes.append(c)
                by_date[row.date] = (o, c)
        doc = {"exists": True, "dates": tuple(dates), "opens": tuple(opens), "closes": tuple(closes), "by_date": by_date}
    cache[ticker] = doc
    return doc


def _source_date_check(
    call: dict[str, Any],
    claim: dict[str, Any] | None,
    video_dates: dict[str, date],
    post_dates: dict[str, date],
) -> dict[str, Any]:
    source = call.get("date_source")
    call_date = _utc_date(call.get("call_date"))
    expected: date | None = None
    if source == "claim":
        expected = _utc_date((claim or {}).get("published_at"))
    elif source == "video":
        sid = str(call.get("source_id") or (claim or {}).get("source_id") or "")
        expected = video_dates.get(sid)
    elif source == "post":
        sid = str(call.get("source_id") or (claim or {}).get("source_id") or "")
        expected = post_dates.get(sid)
    if expected is None:
        return {"source": source, "expected_date": None, "status": "unverified"}
    return {
        "source": source,
        "expected_date": expected.isoformat(),
        "status": "match" if expected == call_date else "mismatch",
    }


def run_forward_audit(root: Path = ROOT, seed: int = SEED, sample_size: int = SAMPLE_SIZE) -> dict[str, Any]:
    calls = json.loads((root / "data" / "forward" / "calls.json").read_text(encoding="utf-8"))
    claims = _load_claims(root)
    video_dates = _load_video_dates(root)
    post_dates = _load_post_dates(root)
    sample = sample_forward_calls(calls, seed=seed, per_channel=2)
    if sample_size != 20:
        sample = sample[:sample_size]

    cache: dict[str, dict[str, Any]] = {}
    rows: list[dict[str, Any]] = []
    numeric_checked = 0
    numeric_matched = 0
    max_abs_diff = 0.0
    mismatched_calls = 0

    for call in sample:
        claim_id = str(call.get("claim_id"))
        claim = claims.get(claim_id)
        asset = str(call.get("asset"))
        direction = str(call.get("direction")).lower()
        call_date = _utc_date(call.get("call_date"))
        stored_h = (call.get("horizons") or {}).get("1w") or {}
        date_check = _source_date_check(call, claim, video_dates, post_dates)
        claim_exists = claim is not None
        direction_ok = claim_exists and str(claim.get("direction") or "").lower() == direction
        claimed_assets = list((claim or {}).get("assets") or [])
        asset_ok = (root / "data" / "daily" / f"ticker={asset}" / "part.parquet").is_file()
        call_id_ok = str(call.get("call_id")) == f"{claim_id}:{asset}"
        asset_resolution = "literal" if asset in claimed_assets else ("mapped" if claimed_assets else "empty_claim_assets")

        bars = _load_daily(root, asset, cache)
        mismatches: list[str] = []
        if not claim_exists:
            mismatches.append("claim_missing")
        if not direction_ok:
            mismatches.append("direction_mismatch")
        if not asset_ok:
            mismatches.append("asset_file_missing")
        if not call_id_ok:
            mismatches.append("call_id_asset_mismatch")
        if date_check["status"] == "mismatch":
            mismatches.append("claim_date_mismatch")

        audit_vals: dict[str, Any] = {}
        stored_vals: dict[str, Any] = {
            "entry_date": call.get("entry_date"),
            "entry_price": call.get("entry_price"),
            "user_direction": direction,
            "exit_date": stored_h.get("exit_date"),
            "exit_price": stored_h.get("exit_price"),
            "raw_return": stored_h.get("raw_return"),
            "benchmark_entry_price": stored_h.get("benchmark_entry_price"),
            "benchmark_exit_price": stored_h.get("benchmark_exit_price"),
            "benchmark_return": stored_h.get("benchmark_return"),
            "excess_return": stored_h.get("excess_return"),
            "directional_return": stored_h.get("directional_return"),
            "right": stored_h.get("right"),
        }
        price_rows: list[dict[str, Any]] = []
        if "dates" not in bars:
            mismatches.append("asset_rows_missing")
        elif call_date is None:
            mismatches.append("call_date_invalid")
        else:
            entry_idx = bisect_right(bars["dates"], call_date)
            if entry_idx >= len(bars["dates"]):
                mismatches.append("no_next_bar")
            else:
                entry_date = bars["dates"][entry_idx]
                entry_price = bars["opens"][entry_idx]
                exit_idx = entry_idx + HORIZON_DAYS - 1
                exit_idx = min(exit_idx, len(bars["dates"]) - 1)
                exit_date = bars["dates"][exit_idx]
                exit_price = bars["closes"][exit_idx]
                raw_return = exit_price / entry_price - 1.0 if entry_price else None
                benchmark = "BTC-USD" if asset.upper().endswith("-USD") else "SPY"
                bench_bars = _load_daily(root, benchmark, cache)
                bench_entry = bench_bars["by_date"].get(entry_date) if "by_date" in bench_bars else None
                bench_exit = bench_bars["by_date"].get(exit_date) if "by_date" in bench_bars else None
                benchmark_entry_price = bench_entry[0] if bench_entry else None
                benchmark_exit_price = bench_exit[1] if bench_exit else None
                benchmark_return = (
                    benchmark_exit_price / benchmark_entry_price - 1.0
                    if benchmark_entry_price and benchmark_exit_price is not None
                    else None
                )
                excess_return = raw_return - benchmark_return if raw_return is not None and benchmark_return is not None else None
                directional_return = raw_return * (1.0 if direction == "long" else -1.0) if raw_return is not None else None
                right = directional_return > 0 if directional_return is not None else None
                audit_vals = {
                    "entry_date": entry_date.isoformat(),
                    "entry_price": entry_price,
                    "user_direction": direction,
                    "exit_date": exit_date.isoformat(),
                    "exit_price": exit_price,
                    "raw_return": raw_return,
                    "benchmark_entry_price": benchmark_entry_price,
                    "benchmark_exit_price": benchmark_exit_price,
                    "benchmark_return": benchmark_return,
                    "excess_return": excess_return,
                    "directional_return": directional_return,
                    "right": right,
                }
                price_rows = [
                    {
                        "date": bars["dates"][j].isoformat(),
                        "open": bars["opens"][j],
                        "close": bars["closes"][j],
                    }
                    for j in range(entry_idx, exit_idx + 1)
                ]

        field_diffs: dict[str, Any] = {}
        for key, stored in stored_vals.items():
            audit = audit_vals.get(key)
            if isinstance(stored, bool) or isinstance(audit, bool) or stored is None or audit is None:
                same = stored == audit
                field_diffs[key] = 0.0 if same else f"{audit!r} vs {stored!r}"
                if key in ("entry_date", "exit_date", "right"):
                    if not same:
                        mismatches.append(f"{key}_mismatch")
            elif isinstance(stored, (int, float)) and isinstance(audit, (int, float)):
                numeric_checked += 1
                diff = abs(float(audit) - float(stored))
                max_abs_diff = max(max_abs_diff, diff)
                if diff <= TOL:
                    numeric_matched += 1
                else:
                    mismatches.append(f"{key}_mismatch")
                field_diffs[key] = float(audit) - float(stored)
            else:
                same = str(audit) == str(stored)
                if not same:
                    mismatches.append(f"{key}_mismatch")
                field_diffs[key] = 0.0 if same else f"{audit!r} vs {stored!r}"
        if stored_h.get("status") != "scored":
            mismatches.append(f"1w_status_{stored_h.get('status')}")
        if mismatches:
            mismatched_calls += 1
        rows.append(
            {
                "call_id": call.get("call_id"),
                "claim_id": claim_id,
                "channel": call.get("channel"),
                "call_date": call.get("call_date"),
                "date_source": call.get("date_source"),
                "date_check": date_check,
                "asset": asset,
                "benchmark": "BTC-USD" if asset.upper().endswith("-USD") else "SPY",
                "direction": direction,
                "claim_exists": claim_exists,
                "direction_ok": direction_ok,
                "asset_file_exists": asset_ok,
                "call_id_ok": call_id_ok,
                "claimed_assets": claimed_assets,
                "asset_resolution": asset_resolution,
                "stored_1w_status": stored_h.get("status"),
                "trading_days": stored_h.get("trading_days"),
                "price_rows": price_rows,
                "published": stored_vals,
                "audit": audit_vals,
                "difference": field_diffs,
                "mismatches": mismatches,
            }
        )

    return {
        "method": {
            "seed": seed,
            "sample_size": len(rows),
            "sampling": "deterministic seeded random: two 1-week scored calls per channel (10 channels)",
            "horizon": {"key": "1w", "trading_days": HORIZON_DAYS},
            "entry": "open of first stored daily bar strictly after call date",
            "exit": "close of 5th stored daily bar after call date",
            "benchmark": BENCHMARKS,
            "fees": "none, matching docs/forward-returns.md",
            "tolerance": TOL,
        },
        "totals": {
            "calls_checked": len(rows),
            "calls_with_mismatch": mismatched_calls,
            "calls_matched": len(rows) - mismatched_calls,
            "numeric_values_checked": numeric_checked,
            "numeric_values_matched": numeric_matched,
            "max_abs_difference": max_abs_diff,
            "date_checks_matched": sum(1 for r in rows if r["date_check"]["status"] == "match"),
            "date_checks_unverified": sum(1 for r in rows if r["date_check"]["status"] == "unverified"),
            "date_checks_mismatched": sum(1 for r in rows if r["date_check"]["status"] == "mismatch"),
            "direction_checks_matched": sum(1 for r in rows if r["direction_ok"]),
            "asset_checks_matched": sum(1 for r in rows if r["asset_file_exists"] and r["call_id_ok"]),
        },
        "calls": rows,
    }


def main() -> int:
    result = run_forward_audit()
    print(json.dumps(result["totals"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
