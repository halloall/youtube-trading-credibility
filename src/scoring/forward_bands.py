"""Per-channel, per-horizon forward bands from forward-return scoring.

The rules implemented here are defined in docs/scoring.md. Forward bands are
separate evidence from the backtest bands in src/scoring/scorecard.py. This
module never changes a backtest band and never edits a forward summary file.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

FORWARD_HORIZONS = ("1w", "1m", "1q", "1y")

# Forward band thresholds (docs/scoring.md). 30 scored calls is a low bar: it
# is the minimum for a band at all, not proof of skill.
FORWARD_MIN_SCORED_CALLS = 30
FORWARD_MIN_HIT_RATE = 0.50
FORWARD_MIN_MEAN_EXCESS_RETURN = 0.0

DEFAULT_HORIZON_META = [
    {"key": "1w", "label": "1 week", "trading_days": 5},
    {"key": "1m", "label": "1 month", "trading_days": 21},
    {"key": "1q", "label": "1 quarter", "trading_days": 63},
    {"key": "1y", "label": "1 year", "trading_days": 252},
]


def _int_n(value: Any) -> int:
    if value is None or value == "":
        return 0
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def classify_forward_band(
    n: Any,
    hit_rate: Any,
    mean_excess_return: Any,
) -> str:
    """Return red, black or gray for one channel and horizon.

    Order:
      1. Fewer than 30 scored calls (or no calls): gray.
      2. Mean excess return above 0 and hit rate at least 50%: red.
      3. Otherwise: black.
    """
    calls = _int_n(n)
    if calls < FORWARD_MIN_SCORED_CALLS:
        return "gray"
    hit = _number(hit_rate)
    mean = _number(mean_excess_return)
    if (
        mean is not None
        and hit is not None
        and mean > FORWARD_MIN_MEAN_EXCESS_RETURN
        and hit >= FORWARD_MIN_HIT_RATE
    ):
        return "red"
    return "black"


def forward_band_reason(
    band: str,
    n: Any,
    hit_rate: Any,
    mean_excess_return: Any,
) -> str:
    calls = _int_n(n)
    hit = _number(hit_rate)
    mean = _number(mean_excess_return)
    if band == "gray":
        return (
            f"Gray: {calls} scored calls at this horizon (minimum "
            f"{FORWARD_MIN_SCORED_CALLS}); too little data for a forward band."
        )
    mean_text = "—" if mean is None else f"{mean * 100:+.2f}%"
    hit_text = "—" if hit is None else f"{hit * 100:.1f}%"
    if band == "red":
        return (
            f"Red: mean excess return {mean_text} is above 0 and hit rate "
            f"{hit_text} is at least {FORWARD_MIN_HIT_RATE * 100:.0f}% across "
            f"{calls} scored calls."
        )
    return (
        f"Black: mean excess return {mean_text} is not above 0 or hit rate "
        f"{hit_text} is below {FORWARD_MIN_HIT_RATE * 100:.0f}% across "
        f"{calls} scored calls."
    )


def band_for_horizon(row: Any) -> dict[str, Any]:
    """Return n, hit rate, mean excess and band for one horizon row."""
    if not isinstance(row, dict):
        row = {}
    n_value = row.get("n")
    if n_value is None:
        n_value = row.get("scored_calls")
    n = _int_n(n_value)
    hit = _number(row.get("hit_rate"))
    mean = _number(row.get("average_excess_return"))
    if mean is None:
        mean = _number(row.get("mean_excess_return"))
    band = classify_forward_band(n, hit, mean)
    return {
        "n": n,
        "hit_rate": hit,
        "mean_excess_return": mean,
        "band": band,
        "reason": forward_band_reason(band, n, hit, mean),
    }


def _horizon_keys(summary: dict[str, Any]) -> list[str]:
    keys: list[str] = []
    for item in summary.get("horizons") or []:
        if isinstance(item, dict) and item.get("key"):
            key = str(item["key"])
            if key not in keys:
                keys.append(key)
    for key in FORWARD_HORIZONS:
        if key not in keys:
            keys.append(key)
    return keys


def build_forward_bands(root: str | Path = ".", dry_run: bool = False) -> dict[str, Any]:
    """Read data/forward/summary.json and build per-channel forward bands."""
    root = Path(root)
    summary_path = root / "data" / "forward" / "summary.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"forward summary not found: {summary_path}")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if not isinstance(summary, dict):
        raise ValueError("forward summary must be a JSON object")

    horizon_keys = _horizon_keys(summary)
    computed_at = datetime.now(timezone.utc)
    channels: list[dict[str, Any]] = []
    for channel in summary.get("channels") or []:
        if not isinstance(channel, dict):
            continue
        raw_horizons = channel.get("horizons")
        if not isinstance(raw_horizons, dict):
            raw_horizons = {}
        horizons: dict[str, Any] = {}
        for key in horizon_keys:
            row = raw_horizons.get(key) or {}
            horizons[key] = band_for_horizon(row)
        channels.append(
            {
                "name": str(channel.get("name") or "Unknown channel"),
                "channel_id": str(channel.get("channel_id") or ""),
                "calls": _int_n(channel.get("calls")),
                "horizons": horizons,
            }
        )

    index = {
        "generated_at": computed_at.isoformat(timespec="seconds"),
        "computed_on": computed_at.date().isoformat(),
        "source": "data/forward/summary.json",
        "rules_doc": "docs/scoring.md",
        "horizons": [
            item for item in (summary.get("horizons") or DEFAULT_HORIZON_META) if isinstance(item, dict)
        ]
        or list(DEFAULT_HORIZON_META),
        "thresholds": {
            "min_scored_calls": FORWARD_MIN_SCORED_CALLS,
            "min_hit_rate": FORWARD_MIN_HIT_RATE,
            "min_mean_excess_return": FORWARD_MIN_MEAN_EXCESS_RETURN,
        },
        "separate_from_backtest_bands": True,
        "channel_count": len(channels),
        "channels": channels,
    }
    if not dry_run:
        write_forward_bands(root, index)
    return index


def _fmt_pct(value: Any, digits: int = 1) -> str:
    number = _number(value)
    return "—" if number is None else f"{number * 100:.{digits}f}%"


def _fmt_signed_pct(value: Any) -> str:
    number = _number(value)
    if number is None:
        return "—"
    if number == 0:
        return "0.00%"
    return f"{number * 100:+.2f}%"


def render_markdown(index: dict[str, Any]) -> str:
    lines = [
        "# Forward bands",
        "",
        f"Computed on {index.get('computed_on')} from `{index.get('source')}`. "
        "Generated file: do not edit by hand. Rules: `docs/scoring.md`.",
        "",
        "Forward bands are separate evidence from the backtest bands. "
        "A red forward band on a gray backtest channel is not a recommendation.",
        "",
        f"Thresholds: gray when n < {FORWARD_MIN_SCORED_CALLS} scored calls; "
        f"otherwise red when mean excess return > {FORWARD_MIN_MEAN_EXCESS_RETURN:g} "
        f"and hit rate >= {FORWARD_MIN_HIT_RATE * 100:.0f}%; otherwise black. "
        f"{FORWARD_MIN_SCORED_CALLS} scored calls is a low bar, not proof of skill.",
        "",
        "| Channel | Horizon | n | Hit rate | Mean excess | Band |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ]
    for channel in index.get("channels") or []:
        name = str(channel.get("name") or "—")
        horizons = channel.get("horizons") or {}
        for horizon in index.get("horizons") or []:
            key = str(horizon.get("key") or "")
            if not key:
                continue
            row = horizons.get(key) or {}
            cells = [
                name,
                key,
                str(_int_n(row.get("n"))),
                _fmt_pct(row.get("hit_rate")),
                _fmt_signed_pct(row.get("mean_excess_return")),
                str(row.get("band") or "gray"),
            ]
            lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def write_forward_bands(root: str | Path, index: dict[str, Any]) -> tuple[Path, Path]:
    root = Path(root)
    out_dir = root / "data" / "scorecards"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "forward_bands.json"
    md_path = out_dir / "forward_bands.md"
    json_path.write_text(
        json.dumps(index, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_markdown(index), encoding="utf-8")
    return json_path, md_path
