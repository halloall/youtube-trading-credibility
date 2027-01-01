"""Render rule-card Markdown for every done backtest spec.

The card is built only from committed data: ``data/backtest/<claim_id>.json``
and ``data/backtest/results_index.parquet``. No market data is fetched and no
displayed number is typed by hand.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

try:  # defaults.py is the named source for documented default constants
    from backtest import defaults as _defaults
except Exception:  # pragma: no cover - only used when src is not importable
    _defaults = None


# Spec default key -> named constant in src/backtest/defaults.py.
DEFAULT_CONSTANTS: dict[str, str] = {
    "swing_pivot_length": "SWING_PIVOT_LENGTH",
    "trendline_min_touches": "TRENDLINE_MIN_TOUCHES",
    "trendline_slope_tolerance_pct": "TRENDLINE_SLOPE_TOLERANCE_PCT",
    "order_block_lookback": "ORDER_BLOCK_LOOKBACK",
    "range_midpoint_lookback": "RANGE_MIDPOINT_LOOKBACK",
    "pullback_depth_pct": "PULLBACK_DEPTH_PCT",
    "pullback_box_lookback": "PULLBACK_BOX_LOOKBACK",
    "breakout_retest_window": "BREAKOUT_RETEST_WINDOW",
    "stabilization_ma_period": "STABILIZATION_MA_PERIOD",
    "volume_lookback": "VOLUME_LOOKBACK",
    "large_down_day_pct": "LARGE_DOWN_DAY_PCTL",
    "huge_volume_pct": "HUGE_VOLUME_PCTL",
    "default_hold_bars": "DEFAULT_HOLD_BARS",
    "default_target_r": "DEFAULT_TARGET_R",
    "asset": "DEFAULT_ASSET",
    "timeframe": "DEFAULT_TIMEFRAME",
    "exit_time_et": "FOMC_EXIT_TIME_ET",
    "keltner_atr_method": "KELTNER_ATR_METHOD",
    "psar_step": "PARABOLIC_SAR_STEP",
    "psar_max_step": "PARABOLIC_SAR_MAX_STEP",
    "swing_pivot": "SWING_PIVOT_LENGTH",
    "ma_type": "PLAIN_MOVING_AVERAGE_TYPE",
    "exit_ma_type": "PLAIN_MOVING_AVERAGE_TYPE",
}


def _num(value: Any, digits: int = 2, dash: str = "n/a") -> str:
    if value is None:
        return dash
    try:
        number = float(value)
    except (TypeError, ValueError):
        return dash
    if number != number:
        return dash
    return f"{number:.{digits}f}"


def _pct(value: Any, digits: int = 2, dash: str = "n/a") -> str:
    if value is None:
        return dash
    try:
        number = float(value)
    except (TypeError, ValueError):
        return dash
    if number != number:
        return dash
    return f"{number * 100:.{digits}f}%"


def _pf(value: Any, wins: Any = None) -> str:
    if value is None:
        try:
            return "inf" if int(wins or 0) > 0 else "n/a"
        except (TypeError, ValueError):
            return "n/a"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if number != number:
        return _pf(None, wins)
    return f"{number:.2f}"


def _one_line(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if value is None:
        return "none"
    return str(value)


def _as_blocks(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _parts(spec: dict[str, Any], key: str) -> list[dict[str, Any]]:
    return _as_blocks(spec.get(key))


def _clean_basis(text: Any) -> str:
    out = _one_line(text)
    for prefix in (
        "Cluster representative rule: ",
        "Cluster representative target rule: ",
        "Cluster representative stop rule: ",
    ):
        if out.startswith(prefix):
            out = out[len(prefix) :]
    return out


def _basis_without_label(text: Any) -> str:
    out = _clean_basis(text)
    for prefix in ("Entry: ", "Exit: ", "Stop: ", "Target: "):
        if out.startswith(prefix):
            out = out[len(prefix) :]
            break
    return out


def _block_text(block: dict[str, Any]) -> str:
    name = str(block.get("block") or "unknown")
    params = [
        f"{key}={_value(value)}"
        for key, value in sorted(block.items())
        if key not in {"block", "basis"} and value is not None
    ]
    head = f"`{name}`"
    if params:
        head += " (" + ", ".join(params) + ")"
    basis = _clean_basis(block.get("basis"))
    if basis:
        head += f" — basis: {basis}"
    return head


def _rule_line(spec: dict[str, Any], meta: dict[str, Any]) -> str:
    bits: list[str] = []
    for label, key in (
        ("Entry", "entry"),
        ("Stop", "stop"),
        ("Target", "target"),
        ("Exit", "exit"),
    ):
        blocks = _parts(spec, key)
        if not blocks:
            if key == "exit":
                bits.append("Exit: closed by the stop or target")
            elif key == "target":
                bits.append("Target: none")
            continue
        if key == "target" and all(str(b.get("block")) == "none" for b in blocks):
            bits.append("Target: none")
            continue
        names = []
        for block in blocks:
            text = _basis_without_label(block.get("basis"))
            if not text:
                text = _block_text(block)
            names.append(text)
        if names:
            bits.append(f"{label}: " + " / ".join(names))
    rule = "; ".join(bits)
    if not rule:
        rule = _one_line(meta.get("claim_quote") or meta.get("title") or meta.get("claim_id"))
    side = str(spec.get("side") or "").strip()
    asset = str(spec.get("asset") or meta.get("asset") or "").strip()
    timeframe = str(spec.get("timeframe") or meta.get("timeframe") or "").strip()
    prefix = " ".join(part for part in (side.capitalize() if side else "", asset, timeframe) if part)
    return _one_line(f"{prefix}: {rule}" if prefix else rule)


def _source_date(meta: dict[str, Any], spec: dict[str, Any]) -> str:
    published = meta.get("published_at") or spec.get("published_at")
    if published:
        return str(published)
    notes = " ".join(str(item) for item in (meta.get("notes") or spec.get("notes") or []))
    match = re.search(r"latest claim date:\s*(\d{4}-\d{2}-\d{2})", notes)
    if match:
        return match.group(1)
    return "date not recorded in stored metadata"


def _ambiguity_lines(spec: dict[str, Any], meta: dict[str, Any]) -> list[str]:
    defaults = spec.get("defaults") or {}
    lines: list[str] = []
    if defaults:
        lines.append(
            "Unclear parts were settled with these documented defaults "
            f"(`interpretation: {spec.get('interpretation') or 'default'}`):"
        )
        lines.append("")
        for key in sorted(defaults):
            value = defaults[key]
            text_value = ", ".join(str(v) for v in value) if isinstance(value, list) else _value(value)
            constant = DEFAULT_CONSTANTS.get(key)
            if constant and _defaults is not None and hasattr(_defaults, constant):
                named_value = getattr(_defaults, constant)
                lines.append(
                    f"- `{key} = {text_value}` — named default `{constant} = "
                    f"{_value(named_value)}` in `src/backtest/defaults.py`."
                )
            else:
                lines.append(
                    f"- `{key} = {text_value}` — spec default (no named constant in "
                    "`src/backtest/defaults.py`)."
                )
        lines.append("")

    plain_notes: list[str] = []
    for key in ("entry", "stop", "target", "exit"):
        for block in _parts(spec, key):
            basis = _clean_basis(block.get("basis"))
            if basis and re.search(r"\bdefault\b", basis, re.I):
                if basis not in plain_notes:
                    plain_notes.append(basis)
    for note in list(meta.get("notes") or spec.get("notes") or []):
        text = _one_line(note)
        if not text or text.startswith("Generated automatically"):
            continue
        if re.search(r"\bdefault\b", text, re.I) and text not in plain_notes:
            plain_notes.append(text)

    if plain_notes:
        if not defaults:
            lines.append(
                "Unclear parts were settled with these documented plain defaults "
                "(recorded in the spec; no named constant in `src/backtest/defaults.py` applies):"
            )
        else:
            lines.append("Other plain-default notes:")
        lines.append("")
        for note in plain_notes:
            lines.append(f"- {note}")
        lines.append("")

    if not defaults and not plain_notes:
        lines.append(
            "Nothing was unclear in the stored quote; the rule was taken as stated, "
            "with no default substitution."
        )
    return lines


def render_card(result: dict[str, Any], spec: dict[str, Any] | None = None) -> str:
    """Render one rule card as Markdown from a result JSON dict."""
    meta = result.get("meta") or {}
    spec = spec or meta.get("spec") or {}
    claim_id = str(meta.get("claim_id") or spec.get("claim_id") or "")
    title = str(meta.get("title") or spec.get("title") or claim_id)
    channel = str(meta.get("channel") or spec.get("channel") or "unknown channel")
    source_url = str(meta.get("source_url") or spec.get("source_url") or "")
    source_type = str(spec.get("source_type") or "source")
    source_date = _source_date(meta, spec)
    quote = _one_line(meta.get("claim_quote") or "")

    lines: list[str] = [f"# Rule card: {claim_id} — {title}", ""]
    lines.append(f"- **Rule (one line):** {_rule_line(spec, meta)}")
    lines.append(f"- **Channel:** {channel}")
    if source_url:
        lines.append(f"- **Source:** [{title}]({source_url}) ({source_type}), published {source_date}")
    else:
        lines.append(f"- **Source:** {title} ({source_type}), published {source_date}")
    if quote:
        lines.append(f"- **Claim quote (stored):** \"{quote}\"")
    lines.append("")

    lines.append("## Rule detail")
    lines.append("")
    asset = spec.get("asset") or meta.get("asset") or "n/a"
    timeframe = spec.get("timeframe") or meta.get("timeframe") or "n/a"
    side = spec.get("side") or "n/a"
    venue = spec.get("venue") or "n/a"
    lines.append(f"- **Asset:** {asset}")
    lines.append(f"- **Timeframe:** {timeframe}")
    lines.append(f"- **Side:** {side}")
    lines.append(f"- **Venue:** {venue}")
    lines.append(f"- **Entry timing:** {spec.get('entry_timing') or 'next_open'}")
    lines.append(f"- **Rule source:** {spec.get('rule_source') or 'n/a'}")
    lines.append("")
    for label, key in (
        ("Entry", "entry"),
        ("Stop", "stop"),
        ("Target", "target"),
        ("Exit", "exit"),
    ):
        blocks = _parts(spec, key)
        if not blocks:
            if key == "exit":
                lines.append("- **Exit:** none — closed by the stop or target.")
            elif key == "target":
                lines.append("- **Target:** none — no separate price target.")
            else:
                lines.append(f"- **{label}:** none recorded.")
            continue
        if len(blocks) == 1:
            lines.append(f"- **{label}:** {_block_text(blocks[0])}")
        else:
            lines.append(f"- **{label}:**")
            for block in blocks:
                lines.append(f"  - {_block_text(block)}")
    lines.append("")

    lines.append("## Costs and results")
    lines.append("")
    costs = spec.get("costs") or {}
    sizing = spec.get("sizing") or {}
    lines.append(
        "- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + "
        f"{costs.get('slippage_ticks', 1.0)} tick(s) of {costs.get('tick_size', 0.01)} "
        "adverse slippage per fill."
    )
    lines.append(
        "- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + "
        f"the same {costs.get('slippage_ticks', 1.0)} tick(s) of {costs.get('tick_size', 0.01)} "
        "adverse slippage per fill."
    )
    lines.append(
        f"- **Sizing:** {sizing.get('mode', 'n/a')}, {sizing.get('risk_pct', 'n/a')}% equity risk "
        f"per trade, notional cap {sizing.get('max_leverage', sizing.get('leverage_mode', 'n/a'))}."
    )
    lines.append("")

    scenarios = result.get("cost_scenarios") or {}
    head_sc = scenarios.get("5") or {}
    low_sc = scenarios.get("2") or {}
    head_m = head_sc.get("metrics") or result.get("metrics") or {}
    low_m = low_sc.get("metrics") or {}
    bench = result.get("benchmark") or {}

    def scenario_percentile(sc: dict[str, Any]) -> Any:
        rc = sc.get("random_control") or {}
        ret = rc.get("total_return") or {}
        percentile = ret.get("percentile")
        if percentile is None:
            percentile = (result.get("random_control") or {}).get("total_return", {}).get("percentile")
        return percentile

    def scenario_matched_percentile(sc: dict[str, Any]) -> Any:
        mc = sc.get("matched_exit_random_control") or {}
        ret = mc.get("total_return") or {}
        percentile = ret.get("percentile")
        if percentile is None:
            percentile = (result.get("matched_exit_random_control") or {}).get("total_return", {}).get("percentile")
        return percentile

    lines.append("| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for label, metrics, sc in (
        ("5 bp (headline)", head_m, head_sc or {"metrics": head_m, "random_control": result.get("random_control")}),
        ("2 bp (optimistic)", low_m, low_sc),
    ):
        pf_text = _pf(metrics.get("profit_factor"), metrics.get("wins"))
        avg_return = metrics.get("expectancy_account_pct")
        avg_text = "n/a" if avg_return is None else _pct(avg_return, 2)
        lines.append(
            f"| {label} | {metrics.get('trades', 'n/a')} | {pf_text} | {avg_text} | "
            f"{_pct(metrics.get('total_return'))} | {_pct(metrics.get('max_drawdown'))} | "
            f"{_pct(scenario_percentile(sc), 1)} | {_pct(scenario_matched_percentile(sc), 1)} |"
        )
    lines.append("")
    lines.append(
        "- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, "
        "trail and time/session exits; percentile "
        f"{_pct(scenario_matched_percentile(head_sc or {'metrics': head_m, 'random_control': result.get('random_control'), 'matched_exit_random_control': result.get('matched_exit_random_control')}), 1)} at 5 bp "
        f"and {_pct(scenario_matched_percentile(low_sc), 1)} at 2 bp "
        f"(legacy random-entry control, not scored: {_pct(scenario_percentile(head_sc or {'metrics': head_m, 'random_control': result.get('random_control'), 'matched_exit_random_control': result.get('matched_exit_random_control')}), 1)} at 5 bp, "
        f"{_pct(scenario_percentile(low_sc), 1)} at 2 bp)."
    )
    lines.append("")
    lines.append(
        f"- **Trade count:** {head_m.get('trades', 'n/a')} trades; "
        f"profit factor {_pf(head_m.get('profit_factor'), head_m.get('wins'))} at 5 bp per side "
        f"and {_pf(low_m.get('profit_factor'), low_m.get('wins'))} at 2 bp per side."
    )
    lines.append(
        "- **Average return:** "
        f"{'n/a' if head_m.get('expectancy_account_pct') is None else _pct(head_m.get('expectancy_account_pct'), 2)} "
        "per trade at 5 bp per side (total return "
        f"{_pct(head_m.get('total_return'))} at 5 bp, {_pct(low_m.get('total_return'))} at 2 bp)."
    )
    lines.append(
        "- **Buy-and-hold comparison (same window):** total return "
        f"{_pct(bench.get('total_return'))}, max drawdown {_pct(bench.get('max_drawdown'))}, "
        f"annualised {_pct(bench.get('annualized_return'))}; strategy annualised "
        f"{_pct(head_m.get('annualized_return'))} at 5 bp."
    )
    lines.append("")

    lines.append("## Ambiguity")
    lines.append("")
    lines.extend(_ambiguity_lines(spec, meta))
    lines.append("")

    lines.append("## Data and links")
    lines.append("")
    window = meta.get("window") or {}
    data = meta.get("data") or {}
    lines.append(
        f"- **Window:** {window.get('start') or data.get('window_start', 'n/a')} .. "
        f"{window.get('end') or data.get('window_end', 'n/a')}; bars used {window.get('bars', head_m.get('bars', 'n/a'))}."
    )
    lines.append(f"- **Spec:** [specs/{claim_id}.yaml](../../specs/{claim_id}.yaml)")
    lines.append(f"- **Machine-readable result:** [data/backtest/{claim_id}.json](../../data/backtest/{claim_id}.json)")
    lines.append("")
    return "\n".join(lines)


def card_for_spec_id(root: str | Path, claim_id: str) -> str:
    root_path = Path(root)
    result_path = root_path / "data" / "backtest" / f"{claim_id}.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    spec = (result.get("meta") or {}).get("spec") or {}
    return render_card(result, spec)


def write_cards_index(root: str | Path) -> dict[str, int]:
    """Rebuild docs/strategies/index.md for every written rule card.

    Done cards keep the existing metric line. Pending cards (ready spec, not run),
    blocked cards (with the spec's blocked reason) and no-signal cards are listed
    too, so the index counts every rule card in docs/strategies.
    """
    import pandas as pd
    import yaml

    root_path = Path(root)
    cards_dir = root_path / "docs" / "strategies"
    index_path = root_path / "data" / "backtest" / "results_index.parquet"
    rows_by_id: dict[str, dict[str, Any]] = {}
    if index_path.is_file():
        frame = pd.read_parquet(index_path)
        for _, row in frame.iterrows():
            rows_by_id[str(row["claim_id"])] = row.to_dict()
    claims: dict[str, dict[str, Any]] = {}
    claims_path = root_path / "data" / "claims" / "index.jsonl"
    if claims_path.is_file():
        with claims_path.open(encoding="utf-8") as handle:
            for line in handle:
                text = line.strip()
                if not text:
                    continue
                try:
                    record = json.loads(text)
                except ValueError:
                    continue
                if isinstance(record, dict) and record.get("claim_id"):
                    claims[str(record["claim_id"])] = record

    by_channel: dict[str, list[tuple[str, str, str]]] = {}
    counts = {"done": 0, "pending": 0, "blocked": 0, "no_signal": 0, "card_only": 0}
    if cards_dir.is_dir():
        for path in sorted(cards_dir.glob("*.md")):
            claim_id = path.stem
            if not re.fullmatch(r"[0-9a-f]{16}", claim_id):
                continue
            row = rows_by_id.get(claim_id) or {}
            spec: dict[str, Any] = {}
            spec_path = root_path / str(row.get("spec_path") or f"specs/{claim_id}.yaml")
            if spec_path.is_file():
                try:
                    raw = yaml.safe_load(spec_path.read_text(encoding="utf-8")) or {}
                    spec = raw if isinstance(raw, dict) else {}
                except (OSError, yaml.YAMLError):
                    spec = {}
            claim = claims.get(claim_id) or {}
            channel = str(
                spec.get("channel") or row.get("channel") or claim.get("channel") or "unknown channel"
            )
            title = str(spec.get("title") or claim.get("title") or claim_id)
            rules = claim.get("rules_normalised") if isinstance(claim.get("rules_normalised"), dict) else {}
            claim_assets = claim.get("assets")
            claim_asset = (
                ", ".join(str(item) for item in claim_assets if str(item).strip())
                if isinstance(claim_assets, list) and claim_assets
                else str(rules.get("asset") or "")
            )
            asset = str(spec.get("asset") or claim_asset or "n/a")
            timeframe = str(spec.get("timeframe") or claim.get("timeframe") or rules.get("timeframe") or "n/a")
            run_status = str(row.get("run_status") or "")
            if run_status == "done":
                counts["done"] += 1
                trades = int(row.get("trades") or 0)
                pf5 = _pf(row.get("profit_factor_5bp"), row.get("wins"))
                pf2 = _pf(row.get("profit_factor_2bp"), row.get("wins"))
                detail = (
                    f"{asset} {timeframe} — {trades} trades, profit factor {pf5} "
                    f"(5 bp) / {pf2} (2 bp)"
                )
            elif run_status == "no_signal" or spec.get("status") == "no_signal":
                counts["no_signal"] += 1
                detail = f"{asset} {timeframe} — no signal (0 trades)"
            elif run_status == "blocked" or spec.get("status") == "blocked":
                counts["blocked"] += 1
                reason = _one_line(spec.get("blocked_reason") or row.get("blocked_reason") or "blocked")
                detail = f"{asset} {timeframe} — blocked: {reason}"
            elif spec.get("status") == "ready":
                counts["pending"] += 1
                detail = f"{asset} {timeframe} — pending backtest (ready spec)"
            else:
                counts["card_only"] += 1
                detail = f"{asset} {timeframe} — card only (no spec yet)"
            by_channel.setdefault(channel, []).append((claim_id, title, detail))

    total = sum(len(items) for items in by_channel.values())
    lines = [
        "# Rule cards by channel",
        "",
        "Every rule card lives here. Done cards show the rule in one line, the source, the exact entry, "
        "stop, target and exit, both cost levels (5 bp and 2 bp per side), the trade count, profit factor, "
        "average return, the buy-and-hold comparison, and how any ambiguity was settled. Cards with a ready "
        "spec wait for the next claims batch run; blocked cards list the reason no backtest can run.",
        "",
        f"Total cards: {total} ({counts['done']} done, {counts['pending']} ready/pending backtest, "
        f"{counts['blocked']} blocked, {counts['no_signal']} no signal, {counts['card_only']} card only).",
        "",
    ]
    for channel in sorted(by_channel):
        items = sorted(by_channel[channel], key=lambda item: (item[1].lower(), item[0]))
        lines.append(f"## {channel} ({len(items)})")
        lines.append("")
        for claim_id, title, detail in items:
            lines.append(f"- [{title}]({claim_id}.md) — `{claim_id}` — {detail}")
        lines.append("")
    cards_dir.mkdir(parents=True, exist_ok=True)
    (cards_dir / "index.md").write_text("\n".join(lines), encoding="utf-8")
    return {"cards": total, **counts, "channels": len(by_channel)}


def write_all_cards(root: str | Path) -> dict[str, int]:
    """Write docs/strategies/<id>.md for every done spec and docs/strategies/index.md."""
    import pandas as pd

    root_path = Path(root)
    index_path = root_path / "data" / "backtest" / "results_index.parquet"
    frame = pd.read_parquet(index_path)
    done = frame[frame["run_status"] == "done"]
    cards_dir = root_path / "docs" / "strategies"
    cards_dir.mkdir(parents=True, exist_ok=True)
    for _, row in done.iterrows():
        claim_id = str(row["claim_id"])
        text = card_for_spec_id(root_path, claim_id)
        (cards_dir / f"{claim_id}.md").write_text(text, encoding="utf-8")
    index_info = write_cards_index(root_path)
    return {"cards": index_info["cards"], "channels": index_info["channels"], "done_specs": int(len(done))}
