"""Forward-return scoring for dated, directional channel calls.

A call is a claim with direction long or short, a stored daily asset, and a
source date (claim published_at, YouTube catalog video date, or blog post date).
The call is entered at the next daily open after the call date and measured at
the close of the 5th, 21st, 63rd and 252nd trading bar after the call date.
No fees or slippage are applied here.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import statistics
import unicodedata
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from forward.aliases import (
    AssetAliases,
    ClaimAssetResolution,
    canonical_ticker,
    load_asset_aliases,
)

HORIZONS: tuple[tuple[str, str, int], ...] = (
    ("1w", "1 week", 5),
    ("1m", "1 month", 21),
    ("1q", "1 quarter", 63),
    ("1y", "1 year", 252),
)
MIN_CALLS_FOR_CONFIDENCE = 30
BENCHMARKS = {"stocks": "SPY", "fx": "SPY", "crypto": "BTC-USD"}
FEES_NOTE = "No fees or slippage are applied to forward returns."
EXCLUSION_REASONS = ("no_asset", "no_date", "unknown_ticker", "no_price_on_date")


class ForwardError(RuntimeError):
    """Raised when forward scoring inputs are missing or invalid."""


@dataclass(frozen=True)
class DailyBars:
    dates: tuple[date, ...]
    opens: tuple[float, ...]
    closes: tuple[float, ...]
    by_date: dict[date, tuple[float, float]]


def utc_date(value: Any) -> date | None:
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
    if len(text) == 8 and text.isdigit():
        try:
            return datetime.strptime(text, "%Y%m%d").date()
        except ValueError:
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


def benchmark_for_ticker(ticker: str) -> str:
    return "BTC-USD" if ticker.upper().endswith("-USD") else "SPY"


def _normalise_idea_text(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value or "")).lower()
    return re.sub(r"[\s\W_]+", "", text, flags=re.UNICODE)


def dedup_calls(
    calls: list[dict[str, Any]], claims_by_id: dict[str, dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Keep one call per idea per source video/post and keep the repeat count.

    The same idea in one video or post is one call. Repeat wording of the same
    asset, direction and normalised rule text inside the same source is merged.
    The same idea in another video or post stays a separate call.
    """
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    order: list[tuple[Any, ...]] = []
    for call in calls:
        claim = claims_by_id.get(str(call.get("claim_id") or "")) or {}
        source_key = (
            call.get("source_id")
            or call.get("source_url")
            or call.get("claim_id")
        )
        key = (
            call.get("channel_id") or call.get("channel"),
            call.get("source_type"),
            source_key,
            call.get("asset"),
            call.get("direction"),
            _normalise_idea_text(claim.get("entry_rule")),
            _normalise_idea_text(claim.get("exit_rule")),
            _normalise_idea_text(claim.get("stop_rule")),
            _normalise_idea_text(claim.get("target_rule")),
            _normalise_idea_text(claim.get("risk_rule")),
        )
        if key not in grouped:
            grouped[key] = []
            order.append(key)
        grouped[key].append(call)

    kept: list[dict[str, Any]] = []
    removed = 0
    removed_by_channel: Counter[str] = Counter()
    remaining_by_channel: Counter[str] = Counter()
    for key in order:
        group = grouped[key]
        representative = sorted(
            group,
            key=lambda row: (
                str(row.get("call_date") or ""),
                str(row.get("claim_id") or ""),
                str(row.get("asset") or ""),
            ),
        )[0]
        merged = dict(representative)
        merged["repeat_count"] = len(group)
        merged["repeat_claim_ids"] = sorted(
            str(row.get("claim_id") or "") for row in group
        )
        kept.append(merged)
        channel = str(representative.get("channel") or "Unknown")
        remaining_by_channel[channel] += 1
        if len(group) > 1:
            removed += len(group) - 1
            removed_by_channel[channel] += len(group) - 1
    stats = {
        "rule": (
            "One call per channel, source video or post, asset, direction and "
            "normalised rule text (entry, exit, stop, target, risk). "
            "repeat_count keeps how many repeats were merged."
        ),
        "removed": removed,
        "remaining": len(kept),
        "calls_before": len(calls),
        "removed_by_channel": dict(sorted(removed_by_channel.items())),
        "remaining_by_channel": dict(sorted(remaining_by_channel.items())),
    }
    return kept, stats


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def load_claims(root: Path) -> list[dict[str, Any]]:
    path = root / "data" / "claims" / "index.jsonl"
    if not path.is_file():
        raise ForwardError(f"missing claims index: {path}")
    return _read_jsonl(path)


def _read_json_table(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    if path.suffix == ".jsonl":
        return _read_jsonl(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    if isinstance(data, dict):
        for key in ("rows", "items", "data"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            return [value for value in data.values() if isinstance(value, dict)]
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    return []


def _first_source_date(row: dict[str, Any]) -> date | None:
    """Return the first valid upload/post date from known source fields."""
    for key in (
        "published_at",
        "upload_date",
        "publish_date",
        "published_date",
        "publishedAt",
        "uploadDate",
        "datePublished",
        "post_date",
        "date",
    ):
        if row.get(key):
            when = utc_date(row.get(key))
            if when is not None:
                return when
    return None


def _add_source_dates(table: dict[str, date], row: dict[str, Any]) -> None:
    when = _first_source_date(row)
    if when is None:
        return
    for key in ("video_id", "source_id", "item_id", "post_id", "message_id", "id"):
        value = row.get(key)
        if value:
            table[str(value)] = when
    url = row.get("url") or row.get("source_url")
    if url:
        table.setdefault(str(url), when)


def load_catalog_dates(root: Path) -> tuple[dict[str, date], dict[str, date]]:
    """Load video upload dates and blog/Telegram post dates.

    Video dates come from data/youtube/catalog.jsonl (or catalog.json and any
    channel catalog). Post dates come from the blog index and any blog post
    files. Only dates stored in those files are used; no date is guessed.
    """
    video_dates: dict[str, date] = {}
    youtube_dir = root / "data" / "youtube"
    if youtube_dir.is_dir():
        files: set[Path] = set(youtube_dir.rglob("*catalog*.json*"))
        channel_dir = youtube_dir / "channels"
        if channel_dir.is_dir():
            files.update(channel_dir.rglob("*.json*"))
        for path in sorted(files):
            for row in _read_json_table(path):
                _add_source_dates(video_dates, row)

    # Watch-page fallback dates for catalog rows that have no published_at.
    forward_video_dates = root / "data" / "forward" / "video_dates.json"
    if forward_video_dates.is_file():
        try:
            raw = json.loads(forward_video_dates.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw = {}
        if isinstance(raw, dict):
            for video_id, value in raw.items():
                if isinstance(value, dict):
                    when = _first_source_date(value)
                else:
                    when = utc_date(value)
                if when is not None:
                    video_dates.setdefault(str(video_id), when)

    blog_dates: dict[str, date] = {}
    blog_dir = root / "data" / "blog"
    if blog_dir.is_dir():
        files = {
            path
            for path in blog_dir.rglob("*.json*")
            if path.is_file() and path.suffix in (".json", ".jsonl")
        }
        for path in sorted(files):
            for row in _read_json_table(path):
                _add_source_dates(blog_dates, row)
    return video_dates, blog_dates


def available_daily_tickers(root: Path) -> set[str]:
    daily_dir = root / "data" / "daily"
    if not daily_dir.is_dir():
        return set()
    tickers: set[str] = set()
    for path in daily_dir.glob("ticker=*"):
        if (path / "part.parquet").is_file():
            tickers.add(path.name.split("=", 1)[1])
    return tickers


def resolve_call_date(
    claim: dict[str, Any],
    video_dates: dict[str, date],
    post_dates: dict[str, date],
) -> tuple[date | None, str]:
    """Resolve the call date and its source: claim, video, post, or none."""
    for field in ("published_at", "published_date", "post_date", "date"):
        own = utc_date(claim.get(field))
        if own is not None:
            return own, "claim"

    source_ids = [
        str(claim.get(field))
        for field in ("source_id", "video_id", "post_id", "message_id", "source_url")
        if claim.get(field)
    ]

    def lookup(table: dict[str, date]) -> date | None:
        for value in source_ids:
            if value in table:
                return table[value]
        return None

    source_type = str(claim.get("source_type") or "").lower()
    if source_type in ("video", "youtube"):
        when = lookup(video_dates)
        if when is not None:
            return when, "video"
    elif source_type in ("blog", "telegram", "post", "article", "rss", "html_index"):
        when = lookup(post_dates)
        if when is not None:
            return when, "post"
    else:
        when = lookup(video_dates)
        if when is not None:
            return when, "video"
        when = lookup(post_dates)
        if when is not None:
            return when, "post"
    return None, "none"


def load_daily_bars(root: Path, ticker: str) -> DailyBars | None:
    path = root / "data" / "daily" / f"ticker={ticker}" / "part.parquet"
    if not path.is_file():
        return None
    frame = pd.read_parquet(path, columns=["date", "open", "close"])
    if frame.empty:
        return None
    frame = frame.copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.date
    frame = frame.sort_values("date").drop_duplicates("date", keep="last")
    dates: list[date] = []
    opens: list[float] = []
    closes: list[float] = []
    by_date: dict[date, tuple[float, float]] = {}
    for row in frame.itertuples(index=False):
        when = row.date
        open_price = float(row.open)
        close_price = float(row.close)
        if not (math.isfinite(open_price) and math.isfinite(close_price)):
            continue
        dates.append(when)
        opens.append(open_price)
        closes.append(close_price)
        by_date[when] = (open_price, close_price)
    if not dates:
        return None
    return DailyBars(tuple(dates), tuple(opens), tuple(closes), by_date)


def _horizon_numbers(
    *,
    raw_return: float,
    benchmark_return: float,
    direction: str,
) -> dict[str, Any]:
    sign = 1.0 if direction == "long" else -1.0
    directional_return = raw_return * sign
    return {
        "raw_return": raw_return,
        "benchmark_return": benchmark_return,
        "excess_return": raw_return - benchmark_return,
        "directional_return": directional_return,
        "right": directional_return > 0,
    }


def score_call(
    claim: dict[str, Any],
    ticker: str,
    call_date: date,
    date_source: str,
    prices: dict[str, DailyBars | None],
) -> dict[str, Any]:
    direction = str(claim.get("direction") or "").lower()
    benchmark = benchmark_for_ticker(ticker)
    bars = prices.get(ticker)
    bench = prices.get(benchmark)
    call: dict[str, Any] = {
        "call_id": f"{claim.get('claim_id')}:{ticker}",
        "claim_id": claim.get("claim_id"),
        "channel": claim.get("channel"),
        "channel_id": claim.get("channel_id"),
        "title": claim.get("title"),
        "source_type": claim.get("source_type"),
        "source_id": claim.get("source_id"),
        "source_url": claim.get("source_url"),
        "direction": direction,
        "asset": ticker,
        "claimed_assets": list(claim.get("assets") or []),
        "benchmark": benchmark,
        "call_date": call_date.isoformat(),
        "date_source": date_source,
        "entry_date": None,
        "entry_price": None,
        "status": "no_next_bar",
        "horizons": {},
    }
    if bars is None:
        for key, _label, trading_days in HORIZONS:
            call["horizons"][key] = {"trading_days": trading_days, "status": "no_next_bar"}
        return call

    entry_idx = bisect_right(bars.dates, call_date)
    if entry_idx >= len(bars.dates):
        for key, _label, trading_days in HORIZONS:
            call["horizons"][key] = {"trading_days": trading_days, "status": "no_next_bar"}
        return call

    entry_date = bars.dates[entry_idx]
    entry_price = bars.opens[entry_idx]
    call["entry_date"] = entry_date.isoformat()
    call["entry_price"] = entry_price

    horizon_statuses: list[str] = []
    for key, _label, trading_days in HORIZONS:
        exit_idx = entry_idx + trading_days - 1
        if exit_idx >= len(bars.dates):
            call["horizons"][key] = {
                "trading_days": trading_days,
                "status": "open",
            }
            horizon_statuses.append("open")
            continue
        exit_date = bars.dates[exit_idx]
        exit_price = bars.closes[exit_idx]
        raw = exit_price / entry_price - 1.0 if entry_price else None
        if bench is None:
            status = "missing_benchmark"
            horizon = {"trading_days": trading_days, "status": status, "exit_date": exit_date.isoformat()}
            if raw is not None:
                horizon["raw_return"] = raw
            call["horizons"][key] = horizon
            horizon_statuses.append(status)
            continue
        bench_entry = bench.by_date.get(entry_date)
        bench_exit = bench.by_date.get(exit_date)
        if bench_entry is None or bench_exit is None:
            if not bench.dates or bench.dates[-1] < exit_date:
                status = "open"
            else:
                status = "missing_benchmark"
            horizon = {"trading_days": trading_days, "status": status, "exit_date": exit_date.isoformat()}
            if raw is not None:
                horizon["raw_return"] = raw
            call["horizons"][key] = horizon
            horizon_statuses.append(status)
            continue
        if raw is None:
            horizon = {"trading_days": trading_days, "status": "missing_price", "exit_date": exit_date.isoformat()}
            call["horizons"][key] = horizon
            horizon_statuses.append("missing_price")
            continue
        bench_entry_price = bench_entry[0]
        bench_exit_price = bench_exit[1]
        bench_raw = bench_exit_price / bench_entry_price - 1.0 if bench_entry_price else None
        if bench_raw is None or not (math.isfinite(raw) and math.isfinite(bench_raw)):
            horizon = {"trading_days": trading_days, "status": "missing_benchmark", "exit_date": exit_date.isoformat()}
            horizon["raw_return"] = raw
            call["horizons"][key] = horizon
            horizon_statuses.append("missing_benchmark")
            continue
        numbers = _horizon_numbers(raw_return=raw, benchmark_return=bench_raw, direction=direction)
        call["horizons"][key] = {
            "trading_days": trading_days,
            "status": "scored",
            "exit_date": exit_date.isoformat(),
            "exit_price": exit_price,
            "benchmark_entry_price": bench_entry_price,
            "benchmark_exit_price": bench_exit_price,
            **numbers,
        }
        horizon_statuses.append("scored")

    if "scored" in horizon_statuses:
        call["status"] = "scored"
    elif horizon_statuses and all(status == "open" for status in horizon_statuses):
        call["status"] = "open"
    elif "missing_benchmark" in horizon_statuses:
        call["status"] = "missing_benchmark"
    elif "missing_price" in horizon_statuses:
        call["status"] = "missing_price"
    else:
        call["status"] = horizon_statuses[0] if horizon_statuses else "no_next_bar"
    return call


def _confidence(values: list[float]) -> tuple[float | None, bool, str]:
    n = len(values)
    if n == 0:
        return None, True, (
            f"Too small to mean anything: 0 scored calls at this horizon "
            f"(minimum {MIN_CALLS_FOR_CONFIDENCE})."
        )
    mean = statistics.fmean(values)
    t_like: float | None = None
    if n >= 2:
        spread = statistics.stdev(values)
        if spread > 0:
            t_like = mean / (spread / math.sqrt(n))
    small = n < MIN_CALLS_FOR_CONFIDENCE
    if small:
        return t_like, True, (
            f"Too small to mean anything: only {n} scored call{'s' if n != 1 else ''} at this "
            f"horizon (minimum {MIN_CALLS_FOR_CONFIDENCE})."
        )
    if t_like is None:
        return None, False, (
            f"Too few distinct outcomes to compute a t-like statistic from {n} scored calls; "
            "treat this as a rough signal, not proof."
        )
    return t_like, False, (
        f"Approximate t-like statistic = {t_like:.2f} from {n} scored calls; "
        "this is a rough signal, not proof."
    )


def aggregate_calls(calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for call in calls:
        channel = str(call.get("channel") or "Unknown")
        grouped.setdefault(channel, []).append(call)

    channels: list[dict[str, Any]] = []
    for channel, channel_calls in sorted(grouped.items()):
        channel_ids = Counter(
            str(call.get("channel_id") or "") for call in channel_calls if call.get("channel_id")
        )
        channel_id = channel_ids.most_common(1)[0][0] if channel_ids else ""
        channel_row: dict[str, Any] = {
            "name": channel,
            "channel_id": channel_id,
            "calls": len(channel_calls),
            "horizons": {},
        }
        for key, label, trading_days in HORIZONS:
            horizon_rows = [call["horizons"].get(key) or {} for call in channel_calls]
            scored = [row for row in horizon_rows if row.get("status") == "scored"]
            excess = [float(row["excess_return"]) for row in scored if row.get("excess_return") is not None]
            raw = [float(row["raw_return"]) for row in scored if row.get("raw_return") is not None]
            rights = [bool(row["right"]) for row in scored if row.get("right") is not None]
            n = len(scored)
            hit_rate = (sum(1 for value in rights if value) / len(rights)) if rights else None
            avg_excess = statistics.fmean(excess) if excess else None
            median_excess = statistics.median(excess) if excess else None
            avg_raw = statistics.fmean(raw) if raw else None
            median_raw = statistics.median(raw) if raw else None
            t_like, small_sample, note = _confidence(excess)
            channel_row["horizons"][key] = {
                "label": label,
                "trading_days": trading_days,
                "n": n,
                "scored_calls": n,
                "open_calls": sum(1 for row in horizon_rows if row.get("status") == "open"),
                "no_next_bar_calls": sum(1 for row in horizon_rows if row.get("status") == "no_next_bar"),
                "missing_price_calls": sum(
                    1 for row in horizon_rows if row.get("status") == "missing_price"
                ),
                "missing_benchmark_calls": sum(
                    1 for row in horizon_rows if row.get("status") == "missing_benchmark"
                ),
                "hit_rate": hit_rate,
                "average_excess_return": avg_excess,
                "median_excess_return": median_excess,
                "average_raw_return": avg_raw,
                "median_raw_return": median_raw,
                "t_like": t_like,
                "small_sample": small_sample,
                "thin": small_sample,
                "confidence_note": note,
            }
        channels.append(channel_row)
    return channels


def _claim_with_source_text(root: Path, claim: dict[str, Any]) -> dict[str, Any]:
    """Add quoted_text from the per-claim JSON when the index row omits it."""
    if claim.get("quoted_text"):
        return claim
    slug = str(claim.get("channel_slug") or "")
    claim_id = str(claim.get("claim_id") or "")
    if not slug or not claim_id:
        return claim
    path = root / "data" / "claims" / slug / f"{claim_id}.json"
    if not path.is_file():
        return claim
    try:
        full = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return claim
    if not isinstance(full, dict) or not full.get("quoted_text"):
        return claim
    merged = dict(claim)
    merged["quoted_text"] = full.get("quoted_text")
    return merged


def _fingerprint_price_file(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"exists": False, "rows": 0, "sha256": None}
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    rows = int(len(pd.read_parquet(path, columns=["date"])))
    return {"exists": True, "rows": rows, "sha256": digest.hexdigest()}


def price_file_fingerprints(
    root: str | Path, tickers: list[str] | set[str]
) -> dict[str, dict[str, Any]]:
    """Return path, row count and SHA-256 hash for each daily price file."""
    root_path = Path(root).resolve()
    fingerprints: dict[str, dict[str, Any]] = {}
    for ticker in sorted({str(value) for value in tickers if value}):
        rel = f"data/daily/ticker={ticker}/part.parquet"
        fingerprints[ticker] = {
            "path": rel,
            **_fingerprint_price_file(root_path / rel),
        }
    return fingerprints


def restamp_price_file_fingerprints(
    root: str | Path, tickers: Iterable[str]
) -> dict[str, dict[str, Any]]:
    """Refresh stored price-file fingerprints after a fill appends bars.

    Only tickers already recorded under ``price_files`` in
    ``data/forward/summary.json`` are updated. Scoring fields and calls stay
    untouched; a missing summary or untracked tickers are a no-op.
    """
    root_path = Path(root).resolve()
    wanted = sorted({str(value) for value in tickers if value})
    summary_path = root_path / "data" / "forward" / "summary.json"
    if not wanted or not summary_path.is_file():
        return {}
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if not isinstance(summary, dict):
        raise ForwardError("data/forward/summary.json must be a JSON object")
    stored = summary.get("price_files")
    if not isinstance(stored, dict):
        raise ForwardError(
            "data/forward/summary.json has no price_files fingerprints to re-stamp"
        )
    current = price_file_fingerprints(root_path, wanted)
    updated: dict[str, dict[str, Any]] = {}
    for ticker in wanted:
        if ticker not in stored:
            continue
        fingerprint = current[ticker]
        entry = {
            "path": fingerprint["path"],
            "exists": fingerprint["exists"],
            "rows": fingerprint["rows"],
            "sha256": fingerprint["sha256"],
        }
        if stored.get(ticker) != entry:
            stored[ticker] = entry
            updated[ticker] = entry
    if updated:
        summary["price_files"] = stored
        summary_path.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return updated


def format_stale_price_files(stale: list[dict[str, Any]]) -> str:
    labels: list[str] = []
    for row in stale:
        ticker = row.get("ticker") or "forward_summary"
        reason = row.get("reason")
        labels.append(f"{ticker} ({reason})" if reason else str(ticker))
    return ", ".join(labels)


def check_forward_price_freshness(root: str | Path) -> list[dict[str, Any]]:
    """Return stale price-file entries for stored forward results.

    Compares the SHA-256 hash, row count and existence stored in
    data/forward/summary.json with each current daily price file. An empty list
    means the stored forward results match current files, or no stored forward
    results exist yet.
    """
    root_path = Path(root).resolve()
    forward_dir = root_path / "data" / "forward"
    summary_path = forward_dir / "summary.json"
    calls_path = forward_dir / "calls.json"
    if not summary_path.is_file():
        if calls_path.is_file():
            return [
                {
                    "ticker": None,
                    "path": "data/forward/summary.json",
                    "reason": "missing_forward_summary",
                    "detail": "calls.json exists but summary.json is missing; rescore forward returns",
                }
            ]
        return []
    try:
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [
            {
                "ticker": None,
                "path": "data/forward/summary.json",
                "reason": "invalid_forward_summary",
                "detail": str(exc),
            }
        ]
    if not isinstance(summary, dict):
        return [
            {
                "ticker": None,
                "path": "data/forward/summary.json",
                "reason": "invalid_forward_summary",
                "detail": "summary.json must be a JSON object",
            }
        ]
    stored = summary.get("price_files")
    if not isinstance(stored, dict):
        return [
            {
                "ticker": None,
                "path": "data/forward/summary.json",
                "reason": "missing_price_file_fingerprints",
                "detail": "stored forward results have no price file fingerprints; rescore forward returns",
            }
        ]
    stale: list[dict[str, Any]] = []
    for ticker in sorted(str(key) for key in stored):
        entry = stored.get(ticker)
        if not isinstance(entry, dict):
            stale.append(
                {
                    "ticker": ticker,
                    "path": f"data/daily/ticker={ticker}/part.parquet",
                    "reason": "invalid_price_file_fingerprint",
                }
            )
            continue
        rel = str(entry.get("path") or f"data/daily/ticker={ticker}/part.parquet")
        current = _fingerprint_price_file(root_path / rel)
        stored_exists = bool(entry.get("exists", entry.get("sha256") is not None))
        if stored_exists != current["exists"]:
            stale.append(
                {
                    "ticker": ticker,
                    "path": rel,
                    "reason": "price_file_missing" if stored_exists else "price_file_added",
                    "stored_rows": entry.get("rows"),
                    "current_rows": current["rows"],
                    "stored_sha256": entry.get("sha256"),
                    "current_sha256": current["sha256"],
                }
            )
            continue
        if current["exists"] and (
            entry.get("sha256") != current["sha256"]
            or entry.get("rows") != current["rows"]
        ):
            stale.append(
                {
                    "ticker": ticker,
                    "path": rel,
                    "reason": "price_file_changed",
                    "stored_rows": entry.get("rows"),
                    "current_rows": current["rows"],
                    "stored_sha256": entry.get("sha256"),
                    "current_sha256": current["sha256"],
                }
            )
    if calls_path.is_file():
        try:
            calls = json.loads(calls_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            return stale + [
                {
                    "ticker": None,
                    "path": "data/forward/calls.json",
                    "reason": "invalid_forward_calls",
                    "detail": str(exc),
                }
            ]
        if isinstance(calls, list):
            referenced: set[str] = set()
            for call in calls:
                if not isinstance(call, dict):
                    continue
                for field in ("asset", "benchmark"):
                    value = call.get(field)
                    if value:
                        referenced.add(str(value))
            for ticker in sorted(referenced - set(stored)):
                stale.append(
                    {
                        "ticker": ticker,
                        "path": f"data/daily/ticker={ticker}/part.parquet",
                        "reason": "not_fingerprinted",
                    }
                )
    return stale


def score_from_root(root: str | Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    root_path = Path(root).resolve()
    claims = load_claims(root_path)
    claims_by_id = {str(claim.get("claim_id") or ""): claim for claim in claims}
    video_dates, blog_dates = load_catalog_dates(root_path)
    available = available_daily_tickers(root_path)
    config_path = root_path / "config" / "asset_aliases.yaml"
    aliases = load_asset_aliases(config_path if config_path.is_file() else None)
    prices: dict[str, DailyBars | None] = {}

    directional = [
        claim
        for claim in claims
        if str(claim.get("direction") or "").lower() in ("long", "short")
    ]
    excluded_claims: list[dict[str, Any]] = []
    excluded_by_reason: Counter[str] = Counter()
    excluded_by_channel_reason: dict[str, dict[str, int]] = {}
    ambiguous_claims = 0
    no_stored_asset = 0
    with_stored_asset = 0
    missing_date_by_channel: dict[str, int] = {}
    date_source_split: dict[str, int] = {"claim": 0, "video": 0, "post": 0, "none": 0}
    eligible_claim_ids: set[str] = set()
    calls: list[dict[str, Any]] = []
    all_used_dates: list[date] = []
    multi_asset_claims = 0

    def record_exclusion(claim: dict[str, Any], reason: str, detail: str) -> None:
        channel = str(claim.get("channel") or "Unknown")
        excluded_by_reason[reason] += 1
        by_channel = excluded_by_channel_reason.setdefault(channel, {})
        by_channel[reason] = by_channel.get(reason, 0) + 1
        excluded_claims.append(
            {
                "claim_id": claim.get("claim_id"),
                "channel": channel,
                "channel_id": claim.get("channel_id"),
                "source_type": claim.get("source_type"),
                "source_id": claim.get("source_id"),
                "title": claim.get("title"),
                "direction": claim.get("direction"),
                "claimed_assets": list(claim.get("assets") or []),
                "reason": reason,
                "detail": detail,
            }
        )

    for claim in sorted(directional, key=lambda row: str(row.get("claim_id") or "")):
        resolution: ClaimAssetResolution = aliases.resolve_claim(claim, available)
        if not resolution.matched and not (claim.get("assets") or []):
            enriched = _claim_with_source_text(root_path, claim)
            if enriched is not claim:
                claim = enriched
                resolution = aliases.resolve_claim(claim, available)
        if not resolution.matched:
            no_stored_asset += 1
            reason = resolution.reason if resolution.reason in EXCLUSION_REASONS else "no_asset"
            if reason == "no_asset" and resolution.detail.startswith("ambiguous"):
                ambiguous_claims += 1
            record_exclusion(claim, reason, resolution.detail)
            continue
        with_stored_asset += 1
        tickers = list(resolution.tickers)
        call_date, date_source = resolve_call_date(claim, video_dates, blog_dates)
        if call_date is None or date_source == "none":
            record_exclusion(
                claim,
                "no_date",
                "no claim date, source video upload date, or blog/Telegram post date",
            )
            channel = str(claim.get("channel") or "Unknown")
            missing_date_by_channel[channel] = missing_date_by_channel.get(channel, 0) + 1
            date_source_split["none"] = date_source_split.get("none", 0) + 1
            continue
        eligible_claim_ids.add(str(claim.get("claim_id") or ""))
        if len(tickers) > 1:
            multi_asset_claims += 1
        for ticker in tickers:
            if ticker not in prices:
                prices[ticker] = load_daily_bars(root_path, ticker)
            benchmark = benchmark_for_ticker(ticker)
            if benchmark not in prices:
                prices[benchmark] = load_daily_bars(root_path, benchmark)
            call = score_call(claim, ticker, call_date, date_source, prices)
            call["asset_from"] = "claim_assets" if claim.get("assets") else "claim_text"
            call["asset_detail"] = resolution.detail
            calls.append(call)
            for ticker_key in (ticker, benchmark):
                bars = prices.get(ticker_key)
                if bars and bars.dates:
                    all_used_dates.append(bars.dates[-1])

    calls.sort(
        key=lambda row: (
            str(row.get("call_date") or ""),
            str(row.get("channel") or ""),
            str(row.get("claim_id") or ""),
            str(row.get("asset") or ""),
        )
    )
    calls_before_dedup = len(calls)
    calls, dedup_stats = dedup_calls(calls, claims_by_id)
    for call in calls:
        date_source_split[str(call.get("date_source") or "claim")] = (
            date_source_split.get(str(call.get("date_source") or "claim"), 0) + 1
        )
    price_through = max(all_used_dates).isoformat() if all_used_dates else None
    price_tickers = {
        str(call.get(key))
        for call in calls
        for key in ("asset", "benchmark")
        if call.get(key)
    }
    price_files = price_file_fingerprints(root_path, price_tickers)
    channels = aggregate_calls(calls)

    horizon_outcomes: dict[str, Any] = {}
    counts_horizons: dict[str, int] = {}
    for key, label, trading_days in HORIZONS:
        scored = sum(
            1
            for call in calls
            if (call["horizons"].get(key) or {}).get("status") == "scored"
        )
        no_price = sum(
            1
            for call in calls
            if (call["horizons"].get(key) or {}).get("status") != "scored"
        )
        counts_horizons[key] = scored
        out_by_reason = {
            "no_asset": excluded_by_reason.get("no_asset", 0),
            "no_date": excluded_by_reason.get("no_date", 0),
            "unknown_ticker": excluded_by_reason.get("unknown_ticker", 0),
            "no_price_on_date": no_price,
        }
        horizon_outcomes[key] = {
            "label": label,
            "trading_days": trading_days,
            "scored": scored,
            "out_total": sum(out_by_reason.values()),
            "out_by_reason": out_by_reason,
        }

    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "price_data_through": price_through,
        "price_files": price_files,
        "horizons": [
            {"key": key, "label": label, "trading_days": days}
            for key, label, days in HORIZONS
        ],
        "minimum_calls_for_confidence": MIN_CALLS_FOR_CONFIDENCE,
        "fees_applied": False,
        "fees_note": FEES_NOTE,
        "benchmarks": BENCHMARKS,
        "date_source_split": date_source_split,
        "asset_alias_config": "config/asset_aliases.yaml",
        "dedup": dedup_stats,
        "horizon_outcomes": horizon_outcomes,
        "input_counts": {
            "claims_total": len(claims),
            "directional_claims": len(directional),
            "directional_with_stored_asset": with_stored_asset,
            "directional_without_stored_asset": no_stored_asset,
            "directional_missing_source_date": sum(missing_date_by_channel.values()),
            "eligible_claims": len(eligible_claim_ids),
            "eligible_calls": len(calls),
            "calls_before_dedup": calls_before_dedup,
            "multi_asset_claims": multi_asset_claims,
            "scored_calls_by_horizon": counts_horizons,
        },
        "excluded": {
            "by_reason": {
                reason: excluded_by_reason.get(reason, 0) for reason in EXCLUSION_REASONS
            },
            "ambiguous_claims": ambiguous_claims,
            "by_channel_reason": {
                channel: dict(sorted(counts.items()))
                for channel, counts in sorted(excluded_by_channel_reason.items())
            },
            "missing_source_date_by_channel": dict(sorted(missing_date_by_channel.items())),
            "missing_source_date_note": (
                "Directional claims with a stored asset and no claim date, no source video "
                "upload date, and no blog/Telegram post date are not scored. The none count "
                "in date_source_split is the number of these excluded claims."
            ),
            "claims": excluded_claims,
        },
        "channels": channels,
    }
    return calls, summary


def render_summary_markdown(summary: dict[str, Any]) -> str:
    lines: list[str] = [
        "# Forward-return scoring",
        "",
        f"Generated: {summary.get('generated_at')}",
        f"Price data through: {summary.get('price_data_through')}",
        "",
        f"**Fees:** {summary.get('fees_note')}",
        "",
        "Benchmarks: **SPY** for stocks, ETFs and FX, **BTC-USD** for crypto.",
        "",
        "Entry is the next daily open after the call date. The horizon exits at the close of the "
        "5th, 21st, 63rd or 252nd trading bar after the call date. A horizon past the newest "
        "stored data is `open` and is not scored.",
        "",
        "Call date source: `claim` = date stated in the claim, `video` = upload date of the "
        "source video in the channel catalog, `post` = date of the blog or Telegram post, "
        "`none` = no date source (the claim stays excluded).",
        "",
        "A call on an old video is scored from the video's date, so a 2023 claim is measured "
        "in 2023, not today.",
        "",
        "Excess return is raw asset return minus benchmark return. A short call is right when "
        "its directional return is above zero (the sign flips).",
        "",
        f"A horizon with fewer than **{summary.get('minimum_calls_for_confidence', 30)}** scored "
        "calls is too small to mean anything. The t-like number is only a rough signal, not proof.",
        "",
        "Assets are mapped through `config/asset_aliases.yaml` to stored daily tickers. "
        "Ambiguous claim text stays out and records why. Repeated ideas in the same video or "
        "post are merged into one call with `repeat_count`. Forward hit rate is a separate "
        "track record and does not move a channel's red/black/gray band on its own.",
        "",
        "## Input counts",
        "",
    ]
    counts = summary.get("input_counts") or {}
    for key, value in counts.items():
        if isinstance(value, dict):
            value_text = ", ".join(f"{k}={v}" for k, v in value.items())
        else:
            value_text = str(value)
        lines.append(f"- `{key}`: {value_text}")
    split = summary.get("date_source_split") or {}
    if split:
        lines.append(
            "- `date_source_split`: "
            + ", ".join(f"{key}={value}" for key, value in split.items())
            + " (none = excluded claims with a stored asset but no date source)"
        )
    excluded = summary.get("excluded") or {}
    by_reason = excluded.get("by_reason") or {}
    if by_reason:
        lines.append(
            "- `excluded_by_reason` (directional claims): "
            + ", ".join(f"{key}={value}" for key, value in by_reason.items())
        )
    if excluded.get("ambiguous_claims"):
        lines.append(
            f"- `ambiguous_claims`: {excluded.get('ambiguous_claims')} (asset left empty with reason)"
        )
    missing_by_channel = excluded.get("missing_source_date_by_channel") or {}
    if missing_by_channel:
        lines.append("- Directional claims with a stored asset but no source date, by channel:")
        for channel, count in missing_by_channel.items():
            lines.append(f"  - {channel}: {count}")
    outcomes = summary.get("horizon_outcomes") or {}
    if outcomes:
        lines.extend(
            [
                "",
                "## Per horizon: scored calls and calls still out",
                "",
                "| Horizon | Scored | Out total | No asset | No date | Unknown ticker | No price on that date |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for key, _label, _days in HORIZONS:
            row = outcomes.get(key) or {}
            reasons = row.get("out_by_reason") or {}
            lines.append(
                f"| {row.get('label') or key} ({row.get('trading_days')} trading days) | "
                f"{row.get('scored', 0)} | {row.get('out_total', 0)} | "
                f"{reasons.get('no_asset', 0)} | {reasons.get('no_date', 0)} | "
                f"{reasons.get('unknown_ticker', 0)} | {reasons.get('no_price_on_date', 0)} |"
            )
    dedup = summary.get("dedup") or {}
    if dedup:
        lines.extend(["", "## Deduplication", ""])
        lines.append(f"- Rule: {dedup.get('rule')}")
        lines.append(
            f"- Calls before dedup: {dedup.get('calls_before')}; removed: "
            f"{dedup.get('removed')}; remaining: {dedup.get('remaining')}"
        )
        removed_by = dedup.get("removed_by_channel") or {}
        remaining_by = dedup.get("remaining_by_channel") or {}
        if removed_by or remaining_by:
            lines.append("- By channel (removed / remaining):")
            for channel in sorted(set(removed_by) | set(remaining_by)):
                lines.append(
                    f"  - {channel}: {removed_by.get(channel, 0)} removed, "
                    f"{remaining_by.get(channel, 0)} remaining"
                )
    lines.extend(["", "## Per channel", ""])
    channels = summary.get("channels") or []
    if not channels:
        lines.append("No eligible calls.")
    for channel in channels:
        lines.append(f"### {channel.get('name')} ({channel.get('calls')} calls)")
        lines.append("")
        lines.append(
            "| Horizon | Sample size (n) | Hit rate | Avg excess return | Median excess return | Open / no next bar | Confidence note |"
        )
        lines.append("| --- | ---: | ---: | ---: | ---: | --- | --- |")
        for key, _label, _days in HORIZONS:
            row = (channel.get("horizons") or {}).get(key) or {}
            n = row.get("n", 0)
            hit = row.get("hit_rate")
            avg = row.get("average_excess_return")
            med = row.get("median_excess_return")
            hit_text = "—" if hit is None else f"{hit * 100:.1f}%"
            avg_text = "—" if avg is None else f"{avg * 100:+.2f}%"
            med_text = "—" if med is None else f"{med * 100:+.2f}%"
            label = f"{row.get('label') or key} ({row.get('trading_days')} trading days)"
            note = str(row.get("confidence_note") or "")
            if row.get("small_sample"):
                note = f"**TOO SMALL** — {note}"
            open_text = f"{row.get('open_calls', 0)} open"
            no_next = row.get("no_next_bar_calls", 0)
            if no_next:
                open_text += f", {no_next} no next bar"
            missing_bench = row.get("missing_benchmark_calls", 0)
            if missing_bench:
                open_text += f", {missing_bench} missing benchmark"
            lines.append(
                f"| {label} | {n} | {hit_text} | {avg_text} | {med_text} | "
                f"{open_text} | {note} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_forward_outputs(root: str | Path, calls: list[dict[str, Any]], summary: dict[str, Any]) -> Path:
    root_path = Path(root).resolve()
    out_dir = root_path / "data" / "forward"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "calls.json").write_text(
        json.dumps(calls, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "summary.md").write_text(render_summary_markdown(summary), encoding="utf-8")
    excluded_claims = (summary.get("excluded") or {}).get("claims") or []
    (out_dir / "excluded_claims.json").write_text(
        json.dumps(excluded_claims, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return out_dir


def _latest_price_date(path: Path) -> date | None:
    if not path.is_file():
        return None
    frame = pd.read_parquet(path, columns=["date"])
    if frame.empty:
        return None
    latest = pd.to_datetime(frame["date"]).max()
    if pd.isna(latest):
        return None
    return latest.date() if hasattr(latest, "date") else latest


def _default_excluded() -> dict[str, Any]:
    return {
        "by_reason": {
            "no_asset": 0,
            "no_date": 0,
            "unknown_ticker": 0,
            "no_price_on_date": 0,
        },
        "ambiguous_claims": 0,
        "by_channel_reason": {},
        "missing_source_date_by_channel": {},
        "missing_source_date_note": (
            "Directional claims with a stored asset and no claim date, no source video "
            "upload date, and no blog/Telegram post date are not scored. The none count "
            "in date_source_split is the number of these excluded claims."
        ),
        "claims": [],
    }


def rebuild_summary_from_calls(root: str | Path) -> dict[str, Any]:
    """Rebuild summary.json and summary.md from stored calls.json only.

    This keeps the stored call set unchanged. Call-derived aggregates, price-file
    fingerprints and scores are rebuilt from calls.json. Claims-universe counts
    (claims_total, directional_without_stored_asset) and excluded-claim details
    are carried over from the previous summary because calls.json does not store
    excluded claims.
    """
    root_path = Path(root).resolve()
    forward_dir = root_path / "data" / "forward"
    calls_path = forward_dir / "calls.json"
    if not calls_path.is_file():
        raise ForwardError(f"missing stored forward calls: {calls_path}")
    try:
        calls = json.loads(calls_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ForwardError(f"invalid stored forward calls: {exc}") from exc
    if not isinstance(calls, list) or any(not isinstance(call, dict) for call in calls):
        raise ForwardError("stored forward calls must be a JSON list of call objects")

    summary_path = forward_dir / "summary.json"
    previous: dict[str, Any] = {}
    if summary_path.is_file():
        try:
            loaded = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ForwardError(f"invalid existing forward summary: {exc}") from exc
        if isinstance(loaded, dict):
            previous = loaded

    previous_excluded = previous.get("excluded")
    excluded = dict(previous_excluded) if isinstance(previous_excluded, dict) else _default_excluded()
    default_excluded = _default_excluded()
    by_reason_raw = excluded.get("by_reason")
    by_reason = dict(by_reason_raw) if isinstance(by_reason_raw, dict) else {}
    for reason, count in default_excluded["by_reason"].items():
        by_reason.setdefault(reason, count)
    excluded["by_reason"] = by_reason
    for key, value in default_excluded.items():
        excluded.setdefault(key, value)
    missing_date = int(by_reason.get("no_date") or 0)

    previous_counts = previous.get("input_counts")
    old_counts = previous_counts if isinstance(previous_counts, dict) else {}
    previous_dedup = previous.get("dedup")
    old_dedup = previous_dedup if isinstance(previous_dedup, dict) else {}

    remaining = len(calls)
    calls_before = 0
    removed_by_channel: Counter[str] = Counter()
    remaining_by_channel: Counter[str] = Counter()
    claim_assets: dict[str, set[str]] = {}
    date_source_counts: Counter[str] = Counter()
    for call in calls:
        channel = str(call.get("channel") or "Unknown")
        remaining_by_channel[channel] += 1
        try:
            repeat_count = max(1, int(call.get("repeat_count") or 1))
        except (TypeError, ValueError):
            repeat_count = 1
        calls_before += repeat_count
        if repeat_count > 1:
            removed_by_channel[channel] += repeat_count - 1
        date_source_counts[str(call.get("date_source") or "claim")] += 1
        asset = str(call.get("asset") or "")
        claim_ids = [str(call.get("claim_id") or "")]
        claim_ids.extend(str(value) for value in (call.get("repeat_claim_ids") or []))
        for claim_id in claim_ids:
            if not claim_id:
                continue
            claim_assets.setdefault(claim_id, set())
            if asset:
                claim_assets[claim_id].add(asset)

    eligible_claims = len(claim_assets)
    multi_asset_claims = sum(1 for assets in claim_assets.values() if len(assets) > 1)
    dedup_removed = calls_before - remaining

    scorecards = aggregate_calls(calls)
    horizon_outcomes: dict[str, Any] = {}
    scored_horizons: dict[str, int] = {}
    for key, label, trading_days in HORIZONS:
        scored = 0
        no_price = 0
        for call in calls:
            horizon = (call.get("horizons") or {}).get(key) or {}
            if horizon.get("status") == "scored":
                scored += 1
            else:
                no_price += 1
        out_by_reason = {
            "no_asset": int(by_reason.get("no_asset") or 0),
            "no_date": int(by_reason.get("no_date") or 0),
            "unknown_ticker": int(by_reason.get("unknown_ticker") or 0),
            "no_price_on_date": no_price,
        }
        horizon_outcomes[key] = {
            "label": label,
            "trading_days": trading_days,
            "scored": scored,
            "out_total": sum(out_by_reason.values()),
            "out_by_reason": out_by_reason,
        }
        scored_horizons[key] = scored

    tickers = sorted(
        {
            str(call.get(key))
            for call in calls
            for key in ("asset", "benchmark")
            if call.get(key)
        }
    )
    price_files = price_file_fingerprints(root_path, tickers)
    latest_dates = [
        latest
        for ticker in tickers
        if (latest := _latest_price_date(root_path / "data" / "daily" / f"ticker={ticker}" / "part.parquet"))
        is not None
    ]
    price_through = max(latest_dates).isoformat() if latest_dates else None

    without_stored_asset = int(old_counts.get("directional_without_stored_asset") or 0)
    directional_with_stored_asset = eligible_claims + missing_date
    date_source_split = {
        "claim": date_source_counts.get("claim", 0),
        "video": date_source_counts.get("video", 0),
        "post": date_source_counts.get("post", 0),
        "none": missing_date,
    }
    for key in sorted(set(date_source_counts) - {"claim", "video", "post", "none"}):
        date_source_split[key] = date_source_counts[key]

    dedup_rule = old_dedup.get("rule") or (
        "One call per channel, source video or post, asset, direction and "
        "normalised rule text (entry, exit, stop, target, risk). "
        "repeat_count keeps how many repeats were merged."
    )
    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "price_data_through": price_through,
        "price_files": price_files,
        "horizons": [
            {"key": key, "label": label, "trading_days": days}
            for key, label, days in HORIZONS
        ],
        "minimum_calls_for_confidence": MIN_CALLS_FOR_CONFIDENCE,
        "fees_applied": False,
        "fees_note": FEES_NOTE,
        "benchmarks": BENCHMARKS,
        "date_source_split": date_source_split,
        "asset_alias_config": "config/asset_aliases.yaml",
        "dedup": {
            "rule": dedup_rule,
            "removed": dedup_removed,
            "remaining": remaining,
            "calls_before": calls_before,
            "removed_by_channel": dict(sorted(removed_by_channel.items())),
            "remaining_by_channel": dict(sorted(remaining_by_channel.items())),
        },
        "horizon_outcomes": horizon_outcomes,
        "input_counts": {
            "claims_total": int(old_counts.get("claims_total") or 0),
            "directional_claims": directional_with_stored_asset + without_stored_asset,
            "directional_with_stored_asset": directional_with_stored_asset,
            "directional_without_stored_asset": without_stored_asset,
            "directional_missing_source_date": missing_date,
            "eligible_claims": eligible_claims,
            "eligible_calls": remaining,
            "calls_before_dedup": calls_before,
            "multi_asset_claims": multi_asset_claims,
            "scored_calls_by_horizon": scored_horizons,
        },
        "excluded": excluded,
        "channels": scorecards,
    }
    forward_dir.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (forward_dir / "summary.md").write_text(render_summary_markdown(summary), encoding="utf-8")
    stale_after = check_forward_price_freshness(root_path)
    if stale_after:
        raise ForwardError(
            "forward price freshness check failed after summary rebuild: "
            + format_stale_price_files(stale_after)
        )
    return {
        "calls": calls,
        "summary": summary,
        "counts": {
            "eligible_calls": remaining,
            "eligible_claims": eligible_claims,
            "channels": len(scorecards),
            "scored_1w": scored_horizons.get("1w", 0),
            "scored_1m": scored_horizons.get("1m", 0),
            "scored_1q": scored_horizons.get("1q", 0),
            "scored_1y": scored_horizons.get("1y", 0),
        },
        "stale_price_files": [],
    }


def run_forward_scoring(root: str | Path) -> dict[str, Any]:
    root_path = Path(root).resolve()
    stale_before = check_forward_price_freshness(root_path)
    calls, summary = score_from_root(root_path)
    write_forward_outputs(root_path, calls, summary)
    stale_after = check_forward_price_freshness(root_path)
    if stale_after:
        raise ForwardError(
            "forward price freshness check failed after scoring: "
            + format_stale_price_files(stale_after)
        )
    counts = {
        "claims_checked": summary["input_counts"]["claims_total"],
        "directional_claims": summary["input_counts"]["directional_claims"],
        "eligible_calls": summary["input_counts"]["eligible_calls"],
        "channels": len(summary["channels"]),
        "scored_1w": summary["input_counts"]["scored_calls_by_horizon"].get("1w", 0),
        "scored_1m": summary["input_counts"]["scored_calls_by_horizon"].get("1m", 0),
        "scored_1q": summary["input_counts"]["scored_calls_by_horizon"].get("1q", 0),
        "scored_1y": summary["input_counts"]["scored_calls_by_horizon"].get("1y", 0),
        "date_claim": summary["date_source_split"].get("claim", 0),
        "date_video": summary["date_source_split"].get("video", 0),
        "date_post": summary["date_source_split"].get("post", 0),
        "date_none": summary["date_source_split"].get("none", 0),
    }
    return {
        "calls": calls,
        "summary": summary,
        "counts": counts,
        "stale_price_files": stale_before,
    }
