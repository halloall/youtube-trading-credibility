"""Forward-return scoring for dated, directional channel calls.

A call is a claim with direction long or short, a stored daily asset, and a
source date (claim published_at, YouTube catalog video date, or blog post date).
The call is entered at the next daily open after the call date and measured at
the close of the 5th, 21st, 63rd and 252nd trading bar after the call date.
No fees or slippage are applied here.
"""

from __future__ import annotations

import json
import math
import statistics
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

HORIZONS: tuple[tuple[str, str, int], ...] = (
    ("1w", "1 week", 5),
    ("1m", "1 month", 21),
    ("1q", "1 quarter", 63),
    ("1y", "1 year", 252),
)
MIN_CALLS_FOR_CONFIDENCE = 30
BENCHMARKS = {"stocks": "SPY", "crypto": "BTC-USD"}
ASSET_ALIASES = {
    "BTC": "BTC-USD",
    "BTCUSD": "BTC-USD",
    "BTC-USD": "BTC-USD",
    "BITCOIN": "BTC-USD",
}
FEES_NOTE = "No fees or slippage are applied to forward returns."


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


def canonical_ticker(asset: Any) -> str:
    text = str(asset or "").strip().upper()
    return ASSET_ALIASES.get(text, text)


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
                "confidence_note": note,
            }
        channels.append(channel_row)
    return channels


def score_from_root(root: str | Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    root_path = Path(root).resolve()
    claims = load_claims(root_path)
    video_dates, blog_dates = load_catalog_dates(root_path)
    available = available_daily_tickers(root_path)
    prices: dict[str, DailyBars | None] = {}

    directional = [
        claim
        for claim in claims
        if str(claim.get("direction") or "").lower() in ("long", "short")
    ]
    excluded_no_asset = 0
    missing_date_by_channel: dict[str, int] = {}
    date_source_split: dict[str, int] = {"claim": 0, "video": 0, "post": 0, "none": 0}
    eligible_claim_ids: set[str] = set()
    calls: list[dict[str, Any]] = []
    all_used_dates: list[date] = []
    multi_asset_claims = 0

    for claim in sorted(directional, key=lambda row: str(row.get("claim_id") or "")):
        tickers: list[str] = []
        for asset in claim.get("assets") or []:
            ticker = canonical_ticker(asset)
            if ticker in available and ticker not in tickers:
                tickers.append(ticker)
        if not tickers:
            excluded_no_asset += 1
            continue
        call_date, date_source = resolve_call_date(claim, video_dates, blog_dates)
        if call_date is None or date_source == "none":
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
            calls.append(call)
            date_source_split[date_source] = date_source_split.get(date_source, 0) + 1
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
    price_through = max(all_used_dates).isoformat() if all_used_dates else None
    channels = aggregate_calls(calls)

    counts_horizons: dict[str, int] = {}
    for key, _label, _days in HORIZONS:
        counts_horizons[key] = sum(
            1
            for call in calls
            if (call["horizons"].get(key) or {}).get("status") == "scored"
        )

    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "price_data_through": price_through,
        "horizons": [
            {"key": key, "label": label, "trading_days": days}
            for key, label, days in HORIZONS
        ],
        "minimum_calls_for_confidence": MIN_CALLS_FOR_CONFIDENCE,
        "fees_applied": False,
        "fees_note": FEES_NOTE,
        "benchmarks": BENCHMARKS,
        "date_source_split": date_source_split,
        "input_counts": {
            "claims_total": len(claims),
            "directional_claims": len(directional),
            "directional_with_stored_asset": sum(
                1
                for claim in directional
                if any(canonical_ticker(asset) in available for asset in (claim.get("assets") or []))
            ),
            "directional_without_stored_asset": excluded_no_asset,
            "directional_missing_source_date": sum(missing_date_by_channel.values()),
            "eligible_claims": len(eligible_claim_ids),
            "eligible_calls": len(calls),
            "multi_asset_claims": multi_asset_claims,
            "scored_calls_by_horizon": counts_horizons,
        },
        "excluded": {
            "missing_source_date_by_channel": dict(sorted(missing_date_by_channel.items())),
            "missing_source_date_note": (
                "Directional claims with a stored asset and no claim date, no source video "
                "upload date, and no blog/Telegram post date are not scored. The none count "
                "in date_source_split is the number of these excluded claims."
            ),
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
        "Benchmarks: **SPY** for stocks and ETFs, **BTC-USD** for crypto.",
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
    missing_by_channel = excluded.get("missing_source_date_by_channel") or {}
    if missing_by_channel:
        lines.append("- Directional claims with a stored asset but no source date, by channel:")
        for channel, count in missing_by_channel.items():
            lines.append(f"  - {channel}: {count}")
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
    return out_dir


def run_forward_scoring(root: str | Path) -> dict[str, Any]:
    root_path = Path(root).resolve()
    calls, summary = score_from_root(root_path)
    write_forward_outputs(root_path, calls, summary)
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
    return {"calls": calls, "summary": summary, "counts": counts}
