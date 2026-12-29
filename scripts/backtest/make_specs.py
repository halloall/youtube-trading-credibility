#!/usr/bin/env python3
"""Generate YAML strategy specs automatically from cluster representatives.

Reads data/claims/clusters.json, picks the top eligible clusters per channel
(cap 8 per channel, 20 overall), and writes specs/<representative_claim_id>.yaml
for new representatives. Claims that need an indicator or rule block the
engine does not have are written as `status: blocked` with a concrete blocker;
missing numeric thresholds are never invented.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from claims.cluster import select_top_clusters  # noqa: E402
from backtest.spec import validate_spec  # noqa: E402

NAMED_INDICATORS = {
    "MACD",
    "RSI",
    "STOCH_RSI",
    "ADX",
    "ATR",
    "EMA",
    "SMA",
    "MA",
    "KDJ",
    "VWAP",
    "BOLLINGER",
    "VOLUME",
    "FIBONACCI",
    "SUPPORT_RESISTANCE",
    "DIVERGENCE",
    "CROSS",
}
PRICE_TERMS = {
    "",
    "price",
    "high",
    "low",
    "close",
    "open",
    "entry",
    "range",
    "level",
    "value_area",
    "order_block",
}
TIMEFRAME_MAP = {
    "1m": "1m",
    "5m": "5m",
    "15m": "15m",
    "1h": "1h",
    "4h": "4h",
    "daily": "1d",
    "1d": "1d",
    "weekly": "weekly",
}


class SpecBlock(Exception):
    def __init__(
        self,
        blocker: str,
        reason: str,
        *,
        indicator: str | None = None,
        needed_data: list[str] | None = None,
    ) -> None:
        super().__init__(reason)
        self.blocker = blocker
        self.reason = " ".join(str(reason).split())
        self.indicator = indicator
        self.needed_data = needed_data


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    number = _as_number(value)
    if number is None or not float(number).is_integer():
        return None
    return int(number)


def _one_line(value: Any, limit: int = 400) -> str:
    text = " ".join(str(value or "").split())
    return text[:limit]


def _entry_indicator_names(rn: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    for block in rn.get("entry_blocks") or []:
        ind = str(block.get("indicator") or "").strip().upper()
        if ind in NAMED_INDICATORS:
            names.add(ind)
    return names


def _unsupported_indicator_names(rn: dict[str, Any]) -> list[str]:
    """Named indicators used in parts with no matching engine block."""
    unsupported: set[str] = set()
    for block in rn.get("entry_blocks") or []:
        ind = str(block.get("indicator") or "").strip().upper()
        text = str(block.get("text") or "").lower()
        if ind == "RSI" and ("stoch" in text or "随机" in text):
            continue
        if ind in NAMED_INDICATORS and ind not in ("ADX", "STOCH_RSI", "MACD", "EMA"):
            unsupported.add(ind)
    stop = rn.get("stop_rule") or {}
    stop_ind = str(stop.get("indicator") or "").strip().upper()
    if stop_ind in NAMED_INDICATORS and stop_ind != "ATR":
        unsupported.add(stop_ind)
    target = rn.get("target_rule") or {}
    target_ind = str(target.get("indicator") or "").strip().upper()
    if target_ind in NAMED_INDICATORS:
        unsupported.add(target_ind)
    return sorted(unsupported)


def _map_entry_blocks(rn: dict[str, Any], chart_tf: str | None, side: str) -> tuple[list[dict[str, Any]], list[str]]:
    blocks: list[dict[str, Any]] = []
    notes: list[str] = []
    seen: set[str] = set()

    def add(block: dict[str, Any]) -> None:
        key = json.dumps({k: v for k, v in block.items() if k != "basis"}, sort_keys=True, default=str)
        if key not in seen:
            seen.add(key)
            blocks.append(block)

    for raw_block in rn.get("entry_blocks") or []:
        if not isinstance(raw_block, dict):
            continue
        kind = str(raw_block.get("block") or "")
        ind = str(raw_block.get("indicator") or "").strip().upper()
        op = str(raw_block.get("operator") or "").strip().lower()
        text = _one_line(raw_block.get("text"))
        lower = text.lower()
        basis = f"Cluster representative rule: {text}" if text else "Cluster representative rule."

        if ind == "ADX":
            value = _as_number(raw_block.get("value"))
            if value is None:
                raise SpecBlock("rule", "ADX entry condition has no numeric threshold in the claim.")
            if op in ("above", "breaks_above", "cross_above"):
                spec_op = ">"
            elif op in ("below", "breaks_below", "cross_below"):
                spec_op = "<"
            else:
                raise SpecBlock("rule", f"ADX comparison operator is not clear ({op or 'missing'}).")
            spec_block: dict[str, Any] = {
                "block": "adx",
                "basis": basis,
                "op": spec_op,
                "value": value,
            }
            period = _as_int(raw_block.get("period"))
            if period is not None and period >= 2:
                spec_block["period"] = period
            else:
                notes.append("ADX period was not stated in the claim; the engine default period is used.")
            add(spec_block)
            continue

        if ind in ("STOCH_RSI", "RSI") and (
            ind == "STOCH_RSI" or "stoch" in lower or "随机" in lower
        ):
            value = _as_number(raw_block.get("value"))
            if value is None:
                raise SpecBlock("rule", "Stoch RSI entry condition has no numeric oversold/overbought threshold in the claim.")
            if op in ("cross_above", "above", "breaks_above") or "金叉" in text or "cross" in lower and "above" in lower:
                direction = "bullish"
            elif op in ("cross_below", "below", "breaks_below") or "死叉" in text or "cross" in lower and "below" in lower:
                direction = "bearish"
            else:
                direction = "bullish" if side == "long" else "bearish"
            spec_block = {
                "block": "stoch_rsi_cross",
                "basis": basis,
                "oversold": value,
                "direction": direction,
            }
            period = _as_int(raw_block.get("period"))
            if period is not None and period >= 2:
                spec_block["rsi_period"] = period
                spec_block["stoch_period"] = period
            else:
                notes.append("Stoch RSI period values were not stated in the claim; engine defaults are used.")
            add(spec_block)
            continue

        if ind == "MACD" and (kind == "divergence" or "diverg" in lower or "背离" in text):
            fast = slow = signal = None
            m = re.search(
                r"(?:快线|fast)[^0-9]{0,12}(\d+).*?(?:慢线|slow)[^0-9]{0,12}(\d+).*?(?:平滑|信号|signal)[^0-9]{0,12}(\d+)",
                text,
                re.I,
            )
            if not m:
                m = re.search(r"MACD[^0-9]{0,18}(\d+)[^0-9]{1,12}(\d+)[^0-9]{1,12}(\d+)", text, re.I)
            if m:
                fast, slow, signal = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if not (fast and slow and signal and fast < slow):
                raise SpecBlock("rule", "MACD divergence entry has no explicit fast/slow/signal parameters in the claim.")
            add(
                {
                    "block": "macd_triple_divergence",
                    "basis": basis,
                    "fast": fast,
                    "slow": slow,
                    "signal": signal,
                    "confirmation_bars": 2,
                }
            )
            notes.append("MACD divergence mapped to the existing triple-divergence rule card.")
            continue

        if ind == "EMA":
            # Only the higher-timeframe EMA block exists in the engine.
            tf_match = re.search(r"\b(5m|15m|1h|4h|1d)\b", text, re.I)
            htf = TIMEFRAME_MAP.get(tf_match.group(1).lower()) if tf_match else None
            if htf is None:
                for word, mapped in (("四小时", "4h"), ("4小时", "4h"), ("日线", "1d"), ("daily", "1d"), ("小时", "1h")):
                    if word in text.lower():
                        htf = mapped
                        break
            if htf is None or htf == chart_tf:
                raise SpecBlock("rule", "EMA entry condition needs a higher timeframe that is not stated in the claim.")
            period = _as_int(raw_block.get("period"))
            if period is None or period <= 0:
                raise SpecBlock("rule", "EMA entry condition has no explicit period in the claim.")
            if op in ("above", "breaks_above", "cross_above"):
                relation = "above"
            elif op in ("below", "breaks_below", "cross_below"):
                relation = "below"
            else:
                relation = "above" if side == "long" else "below"
            add(
                {
                    "block": "htf_ema",
                    "basis": basis,
                    "timeframe": htf,
                    "period": period,
                    "relation": relation,
                }
            )
            continue

        raise SpecBlock(
            "rule",
            f"No existing backtest entry block matches the claim entry rule ({kind or 'unknown'} / {ind or 'no indicator'}).",
        )

    if not blocks:
        raise SpecBlock("rule", "Entry rule has no supported executable block.")
    return blocks, notes


def _map_stop(stop: dict[str, Any], side: str) -> dict[str, Any]:
    block = str(stop.get("block") or "").strip().lower()
    ind = str(stop.get("indicator") or "").strip().lower()
    op = str(stop.get("operator") or "").strip().lower()
    value = _as_number(stop.get("value"))
    text = _one_line(stop.get("text"))
    basis = f"Cluster representative stop rule: {text}" if text else "Cluster representative stop rule."

    if block == "atr":
        if value is None:
            raise SpecBlock("rule", "ATR stop has no explicit multiplier in the claim.")
        spec: dict[str, Any] = {
            "block": "signal_bar_extreme_atr",
            "basis": basis,
            "atr_mult": value,
            "atr_method": "sma",
        }
        period = _as_int(stop.get("period"))
        if period is not None and period >= 1:
            spec["atr_period"] = period
        return spec

    if block == "price_level" and ind == "low" and op == "below" and side == "long":
        return {"block": "signal_bar_extreme", "basis": basis}
    if block == "price_level" and ind == "high" and op == "above" and side == "short":
        return {"block": "signal_bar_extreme", "basis": basis}
    if block == "price_level" and ind in ("low", "high") and op in ("below", "above") and side == "both":
        raise SpecBlock("rule", "Two-sided stop references one side's extreme only; side-specific stops are not fixed.")
    raise SpecBlock("rule", f"No existing backtest stop block matches the claim stop rule ({block or 'unknown'} / {ind or 'no indicator'}).")


def _map_target(target: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    block = str(target.get("block") or "").strip().lower()
    text = _one_line(target.get("text"))
    basis = f"Cluster representative target rule: {text}" if text else "Cluster representative target rule."
    if block == "r_multiple":
        value = _as_number(target.get("value"))
        if value is None or value <= 0:
            raise SpecBlock("rule", "R-multiple target has no explicit positive value in the claim.")
        fraction = _as_number(target.get("fraction"))
        if fraction is None:
            fraction = 1.0
        if fraction <= 0 or fraction > 1:
            raise SpecBlock("rule", "Target fraction is outside (0, 1].")
        if abs(fraction - 1.0) > 1e-9:
            raise SpecBlock("rule", "Partial R target does not sum to 1.0; the remaining target is not given.")
        return (
            {
                "block": "r_ladder",
                "basis": basis,
                "breakeven_after_first": False,
                "legs": [{"r_multiple": value, "fraction": fraction}],
            },
            [],
        )
    raise SpecBlock("rule", f"No existing backtest target block matches the claim target rule ({block or 'unknown'}).")


def _resolve_market(
    asset_raw: Any,
    timeframe_raw: Any,
    root: Path,
) -> tuple[str, str, str, str]:
    """Return (asset, venue, timeframe, data_start) or raise data/rule block."""
    if not asset_raw or not timeframe_raw:
        raise SpecBlock("rule", "Asset or timeframe is missing from the rule, so no market data can be selected.")
    asset = str(asset_raw).strip().upper()
    tf_raw = str(timeframe_raw).strip().lower()
    tf = TIMEFRAME_MAP.get(tf_raw)
    if tf is None:
        raise SpecBlock("data", f"No stored market data for unsupported timeframe {timeframe_raw!r}.", needed_data=[f"{asset} {tf_raw} bars."])
    if asset in ("BTC", "BTC-USD", "BTCUSDT"):
        if tf not in ("5m", "15m", "1h", "4h", "1d"):
            raise SpecBlock(
                "data",
                f"Stored Binance BTC data does not support timeframe {timeframe_raw!r}.",
                needed_data=[f"BTC-USD {timeframe_raw} bars."],
            )
        path = root / "data" / "intraday" / "interval=5m" / "symbol=BTC-USD" / "part.parquet"
        if not path.exists():
            raise SpecBlock("data", "Stored Binance BTC 5m data file is missing.", needed_data=["BTC-USD 5m bars."])
        return "BTC-USD", "binance_btc", tf, "2017-08-17T00:00:00Z"
    if tf != "1d":
        raise SpecBlock(
            "data",
            f"No stored intraday data for {asset} {timeframe_raw!r}; Yahoo venue supports daily only.",
            needed_data=[f"{asset} {tf} bars for the rule window."],
        )
    path = root / "data" / "daily" / f"ticker={asset}" / "part.parquet"
    if not path.exists():
        raise SpecBlock(
            "data",
            f"No stored daily data file for ticker {asset}.",
            needed_data=[f"{asset} daily bars for the rule window."],
        )
    return asset, "yahoo", "1d", "1900-01-01T00:00:00Z"


def _entry_timing(claim: dict[str, Any]) -> str:
    text = " ".join(
        [
            str(claim.get("entry_rule") or ""),
            " ".join(str(b.get("text") or "") for b in (claim.get("rules_normalised") or {}).get("entry_blocks") or []),
        ]
    ).lower()
    if re.search(r"close of bar|at the close|on the close|收盘|收在", text):
        return "close_of_bar"
    return "next_open"


def _base_meta(claim: dict[str, Any]) -> dict[str, Any]:
    return {
        "claim_id": claim.get("claim_id"),
        "channel": claim.get("channel") or "",
        "title": claim.get("title") or "",
        "source_url": claim.get("source_url"),
    }


def _blocked_spec(
    claim: dict[str, Any],
    rn: dict[str, Any],
    exc: SpecBlock,
) -> dict[str, Any]:
    spec = _base_meta(claim)
    spec.update(
        {
            "status": "blocked",
            "rule_source": "quoted",
            "asset": rn.get("asset"),
            "timeframe": TIMEFRAME_MAP.get(str(rn.get("timeframe") or "").lower(), rn.get("timeframe")),
            "blocker": exc.blocker,
            "blocked_reason": exc.reason,
        }
    )
    if exc.blocker == "indicator":
        if exc.indicator:
            spec["indicator"] = exc.indicator
        else:
            names = _unsupported_indicator_names(rn)
            spec["indicator"] = ", ".join(names) if names else "unknown"
    if exc.needed_data:
        spec["needed_data"] = exc.needed_data
    spec["notes"] = [
        _one_line(claim.get("quoted_text"), 500),
    ]
    return spec


def generate_spec(cluster: dict[str, Any], *, root: str | Path = ".") -> dict[str, Any]:
    """Return one validated spec dict (ready or blocked) for a cluster representative."""
    root = Path(root)
    rep = cluster.get("representative") or {}
    rn = rep.get("rules_normalised") or {}
    try:
        return _generate_ready_or_blocked(cluster, root=root)
    except SpecBlock as exc:
        spec = _blocked_spec(rep, rn, exc)
        return validate_spec(spec)


def _generate_ready_or_blocked(cluster: dict[str, Any], *, root: Path) -> dict[str, Any]:
    rep = cluster.get("representative") or {}
    rn = rep.get("rules_normalised") or {}
    if not rn.get("entry_blocks") or not rn.get("stop_rule") or not rn.get("target_rule"):
        raise SpecBlock("rule", "Rule still has a null entry, stop, or target field.")

    unsupported = _unsupported_indicator_names(rn)
    if unsupported:
        raise SpecBlock(
            "indicator",
            "Rule needs indicator(s) the existing backtest engine does not support: " + ", ".join(unsupported) + ".",
            indicator=", ".join(unsupported),
        )

    direction = str(rn.get("direction") or "").strip().lower()
    if direction not in ("long", "short", "both"):
        raise SpecBlock("rule", f"Direction is missing or not tradeable ({direction or 'null'}).")
    side = direction
    raw_tf = rn.get("timeframe")
    chart_tf = TIMEFRAME_MAP.get(str(raw_tf or "").lower())

    entry_blocks, notes = _map_entry_blocks(rn, chart_tf, side)
    stop_block = _map_stop(rn.get("stop_rule") or {}, side)
    target_block, exit_blocks = _map_target(rn.get("target_rule") or {})

    try:
        asset, venue, timeframe, data_start = _resolve_market(rn.get("asset"), raw_tf, root)
    except SpecBlock as exc:
        spec = _blocked_spec(rep, rn, exc)
        return validate_spec(spec)

    spec = _base_meta(rep)
    spec.update(
        {
            "status": "ready",
            "rule_source": "mixed",
            "asset": asset,
            "venue": venue,
            "timeframe": timeframe,
            "data": {"start": data_start, "end": None},
            "side": side,
            "entry_timing": _entry_timing(rep),
            "entry": entry_blocks,
            "exit": exit_blocks,
            "stop": stop_block,
            "target": target_block,
            "sizing": {
                "mode": "fixed_risk",
                "risk_pct": 1.0,
                "initial_equity": 10000.0,
                "leverage_mode": "spot_1x" if venue == "binance_btc" else "no_leverage",
                "max_leverage": 1.0,
            },
            "costs": {"fee_rate": 0.0005, "slippage_ticks": 1, "tick_size": 0.01},
            "notes": [
                "Generated automatically from the top claim cluster representative.",
                f"Cluster repeat_count: {cluster.get('repeat_count')}.",
                *notes,
            ],
        }
    )
    return validate_spec(spec)


def generate_spec_for_cluster(cluster: dict[str, Any], *, root: str | Path = ".") -> dict[str, Any]:
    """Alias kept for callers that generate one spec per cluster."""
    return generate_spec(cluster, root=root)


def _yaml_clean(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: _yaml_clean(v)
            for k, v in value.items()
            if k not in ("start_ts", "end_ts")
        }
    if isinstance(value, list):
        return [_yaml_clean(v) for v in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def yaml_text(spec: dict[str, Any]) -> str:
    return yaml.safe_dump(_yaml_clean(spec), sort_keys=False, allow_unicode=True, width=120)


def make_specs(
    *,
    root: str | Path = ".",
    clusters_path: str | Path | None = None,
    specs_dir: str | Path | None = None,
    per_channel: int = 8,
    overall: int = 20,
    overwrite: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    root = Path(root)
    clusters_file = Path(clusters_path) if clusters_path else root / "data" / "claims" / "clusters.json"
    out_dir = Path(specs_dir) if specs_dir else root / "specs"
    doc = json.loads(clusters_file.read_text(encoding="utf-8"))
    selected = select_top_clusters(doc, per_channel=per_channel, overall=overall)
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[dict[str, Any]] = []
    existing: list[str] = []
    ready_count = 0
    blocked_count = 0
    indicators: dict[str, int] = {}
    blockers: dict[str, int] = {}
    for cluster in selected:
        rep_id = str(cluster.get("representative_claim_id") or "")
        spec_path = out_dir / f"{rep_id}.yaml"
        if spec_path.exists() and not overwrite:
            existing.append(rep_id)
            continue
        spec = generate_spec_for_cluster(cluster, root=root)
        if not dry_run:
            spec_path.write_text(yaml_text(spec), encoding="utf-8")
        created.append(
            {
                "claim_id": rep_id,
                "cluster_id": cluster.get("cluster_id"),
                "channel_slug": cluster.get("channel_slug"),
                "repeat_count": cluster.get("repeat_count"),
                "status": spec.get("status"),
                "blocker": spec.get("blocker"),
                "indicator": spec.get("indicator"),
                "spec_path": str(spec_path.relative_to(root)) if spec_path.is_relative_to(root) else str(spec_path),
            }
        )
        if spec.get("status") == "ready":
            ready_count += 1
        else:
            blocked_count += 1
            blocker = str(spec.get("blocker") or "unknown")
            blockers[blocker] = blockers.get(blocker, 0) + 1
            if spec.get("indicator"):
                ind = str(spec.get("indicator"))
                indicators[ind] = indicators.get(ind, 0) + 1
    return {
        "selected": len(selected),
        "created": len(created),
        "existing_skipped": len(existing),
        "ready": ready_count,
        "blocked": blocked_count,
        "blockers": dict(sorted(blockers.items())),
        "indicators": dict(sorted(indicators.items())),
        "specs": created,
        "existing_claim_ids": existing,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate YAML specs from top claim clusters.")
    parser.add_argument("--root", default=str(ROOT), help="Repo root (default: repo root)")
    parser.add_argument("--clusters", default="", help="Path to clusters.json (default: data/claims/clusters.json)")
    parser.add_argument("--specs-dir", default="", help="Output specs dir (default: specs)")
    parser.add_argument("--per-channel", type=int, default=8)
    parser.add_argument("--overall", type=int, default=20)
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing spec files")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        summary = make_specs(
            root=root,
            clusters_path=args.clusters or None,
            specs_dir=args.specs_dir or None,
            per_channel=args.per_channel,
            overall=args.overall,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
        )
    except (OSError, ValueError, SpecBlock) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
