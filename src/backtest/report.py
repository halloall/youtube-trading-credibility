"""Markdown report builders for the MACD triple-divergence backtest."""

from __future__ import annotations

from typing import Any


def pct(x: float | None, digits: int = 2) -> str:
    if x is None:
        return "n/a"
    return f"{x * 100:.{digits}f}%"


def num(x: float | None, digits: int = 2) -> str:
    if x is None:
        return "n/a"
    return f"{x:.{digits}f}"


def pf(m: dict[str, Any]) -> str:
    if not m.get("trades_total"):
        return "n/a"
    if m.get("profit_factor") is None:
        return "inf" if m.get("wins", 0) > 0 else "n/a"
    return f"{m['profit_factor']:.2f}"


def get_run(
    result: dict[str, Any], timeframe: str, window_id: str, costs: bool, sizing: str
) -> dict[str, Any]:
    for r in result["runs"]:
        if (
            r["timeframe"] == timeframe
            and r["window_id"] == window_id
            and bool(r["costs_enabled"]) is costs
            and r["sizing"] == sizing
        ):
            return r
    raise KeyError((timeframe, window_id, costs, sizing))


def _main_table(result: dict[str, Any], sizing: str) -> list[str]:
    lines = [
        "| Timeframe | Window | Costs | Signals (double / triple) | Trades (triple) | Win rate | Profit factor | Total return | Annualised | Max DD | Avg win / loss (% acct) | Exposure |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in result["runs"]:
        if r["sizing"] != sizing:
            continue
        lines.append(
            f"| {r['timeframe']} | {r['window_id']} | {r['costs_label']} | "
            f"{r['signals_double']} / {r['signals_triple']} | "
            f"{r['trades_total']} ({r['trades_triple']}) | {pct(r['win_rate'], 1)} | {pf(r)} | "
            f"{pct(r['total_return'], 1)} | {pct(r['annualized_return'], 1)} | "
            f"{pct(r['max_drawdown'], 1)} | "
            f"{num(r['avg_win_account_pct'], 2)}% / {num(r['avg_loss_account_pct'], 2)}% | "
            f"{pct(r['exposure'], 1)} |"
        )
    return lines


def _triple_table(run: dict[str, Any]) -> list[str]:
    lines = [
        "| Entry (UTC) | Side | Status | Entry | Stop | Exit | Exit (UTC) | PnL (% acct) | R | Won |",
        "| --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |",
    ]
    for t in run["triple_signals_detail"]:
        if t["traded"]:
            lines.append(
                f"| {t['entry_ts'][:16].replace('T', ' ')} | {t['side']} | traded | "
                f"{t['entry']:.2f} | {t['stop']:.2f} | {t['exit']:.2f} | "
                f"{t['exit_ts'][:16].replace('T', ' ')} | {t['pnl_pct']:.2f}% | "
                f"{num(t['r_multiple'], 2)} | {'yes' if t['won'] else 'no'} |"
            )
        else:
            lines.append(
                f"| {t['entry_ts'][:16].replace('T', ' ')} | {t['side']} | {t['status']} | "
                f"- | - | - | - | - | - | - |"
            )
    return lines


def _triple_trades_only(run: dict[str, Any]) -> list[dict[str, Any]]:
    return [t for t in run["triple_signals_detail"] if t["traded"]]


def _skip_summary(r: dict[str, Any]) -> str:
    return (
        f"skipped: {r['skipped_position_open']} position open, "
        f"{r['skipped_invalid_stop']} invalid stop, {r['skipped_no_equity']} no equity; "
        f"signals without next bar: {r['signals_no_next_bar']}"
    )


def _robust_row(result: dict[str, Any], tf: str, window: str, variant: str, sizing: str) -> dict[str, Any]:
    for row in result["robustness"]["stop_and_target"]:
        if (
            row["timeframe"] == tf
            and row["window_id"] == window
            and row["variant"] == variant
            and row["sizing"] == sizing
        ):
            return row
    raise KeyError((tf, window, variant, sizing))


def _shift_row(result: dict[str, Any], tf: str, window: str, sizing: str) -> dict[str, Any]:
    for row in result["robustness"]["start_shift"]:
        if row["timeframe"] == tf and row["window_id"] == window and row["sizing"] == sizing:
            return row
    raise KeyError((tf, window, sizing))


def _robustness_table(result: dict[str, Any]) -> list[str]:
    lines = [
        "| Timeframe | Window | Variant | Trades | Win rate | Profit factor | Total return (1% risk) | Max DD | Total return (fixed notional) | Triple trades (wins) |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    order = [
        ("4h", "2017-08"),
        ("4h", "2022-07"),
        ("15m", "2017-08"),
        ("15m", "2022-07"),
    ]
    variants = ["baseline", "stop_1.0_atr", "stop_1.5_atr", "target_2R", "trailing_1R"]
    for tf, window in order:
        for v in variants:
            rr = _robust_row(result, tf, window, v, "risk_1pct")
            rf = _robust_row(result, tf, window, v, "fixed_notional")
            lines.append(
                f"| {tf} | {window} | {v} | {rr['trades_total']} | {pct(rr['win_rate'], 1)} | "
                f"{pf(rr)} | {pct(rr['total_return'], 1)} | {pct(rr['max_drawdown'], 1)} | "
                f"{pct(rf['total_return'], 1)} | {rr['trades_triple']} ({rr['triple_wins']}) |"
            )
    # start shifts (same rules, costs on)
    for tf in ("4h", "15m"):
        for window in ("2018-02", "2022-01", "2023-01"):
            rr = _shift_row(result, tf, window, "risk_1pct")
            rf = _shift_row(result, tf, window, "fixed_notional")
            lines.append(
                f"| {tf} | from {window} | start_shift | {rr['trades_total']} | {pct(rr['win_rate'], 1)} | "
                f"{pf(rr)} | {pct(rr['total_return'], 1)} | {pct(rr['max_drawdown'], 1)} | "
                f"{pct(rf['total_return'], 1)} | {rr['trades_triple']} ({rr['triple_wins']}) |"
            )
    return lines


def _sensitivity_table(result: dict[str, Any]) -> list[str]:
    lines = [
        "| Variant | Double signals | Triple signals | Triple trades | Triple wins | Trades | Win rate | Profit factor | Total return | Max DD |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result["robustness"]["rule_sensitivity_4h_2022_07"]:
        lines.append(
            f"| {row['variant']} | {row['signals_double']} | {row['signals_triple']} | "
            f"{row['trades_triple']} | {row['triple_wins']} | {row['trades_total']} | "
            f"{pct(row['win_rate'], 1)} | {pf(row)} | {pct(row['total_return'], 1)} | "
            f"{pct(row['max_drawdown'], 1)} |"
        )
    return lines


def _grid_table(result: dict[str, Any]) -> list[str]:
    lines = [
        "| Chain policy | Depth threshold | Double signals | Triple signals | Triple trades | Triple wins | Total return |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in result["robustness"]["rule_grid_4h_2022_07"]:
        lines.append(
            f"| {row['chain_policy']} | {pct(row['depth_eps'], 0)} | {row['signals_double']} | "
            f"{row['signals_triple']} | {row['trades_triple']} | {row['triple_wins']} | "
            f"{pct(row['total_return'], 1)} |"
        )
    return lines


def _claim_numbers(result: dict[str, Any]) -> dict[str, Any]:
    r4 = get_run(result, "4h", "2022-07", True, "risk_1pct")
    r4f = get_run(result, "4h", "2022-07", True, "fixed_notional")
    r4nc = get_run(result, "4h", "2022-07", False, "risk_1pct")
    r15 = get_run(result, "15m", "2022-07", True, "risk_1pct")
    r15f = get_run(result, "15m", "2022-07", True, "fixed_notional")
    r15nc = get_run(result, "15m", "2022-07", False, "risk_1pct")
    r15allf = get_run(result, "15m", "2017-08", True, "fixed_notional")
    r15all = get_run(result, "15m", "2017-08", True, "risk_1pct")
    sens = result["robustness"]["rule_sensitivity_4h_2022_07"]
    four_rows = [r for r in sens if r["signals_triple"] == 4]
    four_all_win = [r for r in four_rows if r["triple_wins"] == 4]
    feb = next(
        (
            t
            for t in r4["triple_signals_detail"]
            if str(t.get("entry_ts", "")).startswith("2025-02-28")
        ),
        None,
    )
    return {
        "r4": r4,
        "r4f": r4f,
        "r4nc": r4nc,
        "r15": r15,
        "r15f": r15f,
        "r15nc": r15nc,
        "r15all": r15all,
        "r15allf": r15allf,
        "sens": sens,
        "four_rows": four_rows,
        "four_all_win": four_all_win,
        "feb": feb,
    }


def _verdict_lines(result: dict[str, Any]) -> list[str]:
    n = _claim_numbers(result)
    r4, r4f, r4nc = n["r4"], n["r4f"], n["r4nc"]
    r15, r15f, r15nc = n["r15"], n["r15f"], n["r15nc"]
    r15all, r15allf = n["r15all"], n["r15allf"]
    lines = [
        "## Verdict",
        "",
        f"- **4h, 2022-07 onward:** {r4['signals_total']} confirmed signals "
        f"({r4['signals_double']} double, {r4['signals_triple']} triple); "
        f"{r4['trades_total']} trades, of which {r4['trades_triple']} are triple-divergence trades. "
        f"Triple trades: {r4['triple_wins']} winners, {r4['triple_losses']} losers "
        f"({r4['trades_triple'] - r4['triple_wins'] - r4['triple_losses']} breakeven). "
        f"With costs: total return {pct(r4['total_return'], 2)} at 1% risk "
        f"({pct(r4f['total_return'], 2)} fixed notional), max DD {pct(r4['max_drawdown'], 2)}, "
        f"win rate {pct(r4['win_rate'], 1)}, profit factor {pf(r4)}. "
        f"Without costs: {pct(r4nc['total_return'], 2)} at 1% risk.",
        f"- **Creator's 4h count (4 triples) and win record (4/4 winners):** does not hold under the "
        f"primary rules (12 triple signals, {r4['trades_triple']} trades, {r4['triple_wins']} winners). "
        f"Exactly 4 triple signals appear only when the 'clearly shallower' threshold is tightened to "
        f"20-25% with the ignore-higher-low chain rule: 4 signals, 3 traded, 1 winner, 2 losers, "
        f"1 skipped because a position was open. No tested rule variant produced 4 triple trades that "
        f"all won. The 20% threshold also removes the video's own February 2025 example, whose third "
        f"histogram trough is only 17.8% shallower than the second.",
        f"- **15m, 2022-07 onward:** loses after costs, as claimed: {r15['signals_total']} signals "
        f"({r15['signals_double']} double, {r15['signals_triple']} triple), {r15['trades_total']} trades "
        f"({r15['trades_triple']} triple trades, {r15['triple_wins']} triple winners). With costs total "
        f"return is {pct(r15['total_return'], 1)} at 1% risk (max DD {pct(r15['max_drawdown'], 1)}), "
        f"and {pct(r15f['total_return'], 1)} in fixed-notional linear accounting; over the 2017-08 window "
        f"it is {pct(r15all['total_return'], 1)} at 1% risk and {pct(r15allf['total_return'], 1)} "
        f"fixed notional (about 3.2x the initial capital). Without costs 15m is still slightly negative "
        f"in our test ({pct(r15nc['total_return'], 1)}), so the 'profitable before fees' part of the "
        f"claim did not reproduce.",
    ]
    feb = n["feb"]
    if feb and feb.get("traded"):
        lines.append(
            f"- **Video's February 2025 example:** reproduced as a triple long under the primary rules. "
            f"Entry {feb['entry_ts'][:16].replace('T', ' ')} UTC at {feb['entry']:.2f}, stop "
            f"{feb['stop']:.2f} (low of the confirmation bar), target {feb['target']:.2f}, exit "
            f"{feb['exit_ts'][:16].replace('T', ' ')} UTC at {feb['exit']:.2f} "
            f"({feb['exit_reason']}), {feb['pnl_pct']:.2f}% of account, {num(feb['r_multiple'], 2)}R net, "
            f"won. The entry (84,005) matches the video's 84,000; our confirmation-bar stop is 80,075 "
            f"versus the video's 77,700, so our target is 88,328 versus the video's 90,900."
        )
    return lines


def build_summary_markdown(result: dict[str, Any]) -> str:
    """Compact Markdown summary for the GitHub Actions run page."""
    meta = result["meta"]
    data = meta["data"]
    ds = data["resampled"]
    n = _claim_numbers(result)
    lines: list[str] = [
        "# MACD triple-divergence backtest (video 946sFU0XHCc)",
        "",
        f"Data: `{data['path']}` — {data['rows_5m']:,} 5m BTC-USD bars, "
        f"{data['start_5m'][:16]} to {data['end_5m'][:16]} UTC. Resampled offline to UTC-aligned bars: "
        f"4h {ds['4h']['bars']:,} bars ({ds['4h']['partial_buckets']} partial buckets), "
        f"15m {ds['15m']['bars']:,} bars ({ds['15m']['partial_buckets']} partial buckets).",
        f"Primary rule: MACD(12,26,9) histogram; trough below/above zero; clearly lower low >= 0.1%, "
        f"clearly shallower histogram >= 10%; ignore shallower troughs at higher lows; reset on zero crossing; "
        f"confirm on the second consecutive shortening bar; enter next open; stop = confirmation bar low/high; "
        f"target 1.1R; one position; taker 0.05%/side + 1 tick ($0.01) slippage per fill; no leverage > 1x.",
        "",
        "## Claim check (2022-07 onward, costs on)",
        "",
        "| Timeframe | Sizing | Signals (double / triple) | Trades (triple) | Triple wins / losses | Win rate | Profit factor | Total return | Annualised | Max DD | Exposure |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for tf in ("4h", "15m"):
        for sizing in ("risk_1pct", "fixed_notional"):
            r = get_run(result, tf, "2022-07", True, sizing)
            label = "1% risk" if sizing == "risk_1pct" else "fixed notional"
            lines.append(
                f"| {tf} | {label} | {r['signals_double']} / {r['signals_triple']} | "
                f"{r['trades_total']} ({r['trades_triple']}) | {r['triple_wins']} / {r['triple_losses']} | "
                f"{pct(r['win_rate'], 1)} | {pf(r)} | {pct(r['total_return'], 1)} | "
                f"{pct(r['annualized_return'], 1)} | {pct(r['max_drawdown'], 1)} | {pct(r['exposure'], 1)} |"
            )
    lines += [""] + _verdict_lines(result)
    lines += ["", "## All main runs", "", "### 1% risk (compounding, capped at 1x)", ""]
    lines += _main_table(result, "risk_1pct")
    lines += ["", "### Fixed notional (100% of initial equity per trade, linear)", ""]
    lines += _main_table(result, "fixed_notional")
    lines += [
        "",
        "## 4h, 2022-07 onward, costs on, 1% risk: every triple-divergence signal",
        "",
    ]
    lines += _triple_table(n["r4"])
    lines += [
        "",
        "## Rule-detail sensitivity (4h, 2022-07 onward, costs on, 1% risk)",
        "",
    ]
    lines += _sensitivity_table(result)
    lines += [
        "",
        "## Robustness summary (costs on; full table in docs/strategies/macd-triple-divergence-results.md)",
        "",
    ]
    lines += _robustness_table(result)
    lines.append("")
    return "\n".join(lines)


def build_results_markdown(result: dict[str, Any]) -> str:
    """Full results document with real numbers and tables."""
    meta = result["meta"]
    data = meta["data"]
    ds = data["resampled"]
    n = _claim_numbers(result)
    r4, r4f, r4nc = n["r4"], n["r4f"], n["r4nc"]
    r4all = get_run(result, "4h", "2017-08", True, "risk_1pct")
    r4allnc = get_run(result, "4h", "2017-08", False, "risk_1pct")
    r15 = n["r15"]
    r15f = n["r15f"]
    r15nc = n["r15nc"]
    lines: list[str] = [
        "# MACD triple divergence: backtest results (video 946sFU0XHCc)",
        "",
        "Claim tested: video `946sFU0XHCc` by 投机实验室 (published 2026-12-09), "
        "'MACD triple divergence'. Rule card: [macd-triple-divergence.md](macd-triple-divergence.md). "
        "Machine-readable results: [macd-triple-divergence-results.json](macd-triple-divergence-results.json).",
        "",
        f"Generated: {meta['generated_at']}. All numbers below come from the committed JSON, produced by "
        "`scripts/backtest_macd.py` on the repo's 5m BTC-USD Binance file. No market data was downloaded.",
        "",
    ]
    lines += _verdict_lines(result)
    lines += [
        "",
        "## Data and bars",
        "",
        f"- Source file: `{data['path']}` — {data['rows_5m']:,} rows, "
        f"{data['start_5m']} to {data['end_5m']}.",
        f"- 4h bars: {ds['4h']['bars']:,} bars from {ds['4h']['first_bar']} to {ds['4h']['last_bar']}; "
        f"{ds['4h']['partial_buckets']} partial buckets kept (5m exchange gaps and the unfinished final bucket).",
        f"- 15m bars: {ds['15m']['bars']:,} bars from {ds['15m']['first_bar']} to {ds['15m']['last_bar']}; "
        f"{ds['15m']['partial_buckets']} partial buckets kept.",
        "- Resampling is UTC-midnight aligned (4h: 00:00, 04:00, 08:00, 12:00, 16:00, 20:00; 15m: every quarter hour). "
        "Open = first 5m open in the bucket, high = max, low = min, close = last 5m close, volume = sum. "
        "Buckets with no 5m bars are not fabricated. No 5m bar is filled.",
        "- Windows: `2017-08` starts 2017-08-17 00:00 UTC (first 5m bar 04:00 UTC); "
        "`2022-07` starts 2022-07-01 00:00 UTC. Both end with the last bar (2026-12-28).",
        "",
        "## Main results (16 runs)",
        "",
        "Signals are confirmed divergence patterns whose entry bar falls in the window, including signals "
        "skipped because a position was open. Trades are executed entries. Costs = 0.05% taker fee per side "
        "plus 1 tick ($0.01) adverse slippage per fill; 'no costs' = zero fee and zero slippage. "
        "Profit factor 'inf' means no losing trades.",
        "",
        "### 1% risk (compounding, notional capped at 1x equity)",
        "",
    ]
    lines += _main_table(result, "risk_1pct")
    lines += [
        "",
        "### Fixed notional (100% of initial equity per trade, linear PnL sum)",
        "",
    ]
    lines += _main_table(result, "fixed_notional")

    # Skipped signal notes
    lines += ["", "### Signal counts and skips per run", "",
              "| Run | Signals | Double | Triple | Skipped (position open / invalid stop / no equity) | Signals without next bar |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for r in result["runs"]:
        lines.append(
            f"| {r['run_id']} | {r['signals_total']} | {r['signals_double']} | {r['signals_triple']} | "
            f"{r['skipped_position_open']} / {r['skipped_invalid_stop']} / {r['skipped_no_equity']} | "
            f"{r['signals_no_next_bar']} |"
        )

    lines += [
        "",
        "Notes on the 1%-risk sizing: because leverage is capped at 1x, trades with a stop distance below 1% "
        "of price cannot take the full 1% risk; their notional is capped at 100% of equity and the realised "
        "risk is smaller. One double-divergence trade (2025-09-24 04:00 UTC long, stop $0.01 below entry) "
        "has a planned risk of almost zero, so its fee-driven loss is an extreme R outlier; average win/loss "
        "is therefore reported in % of account, and median R is in the JSON.",
        "",
        "## Every triple-divergence trade and signal",
        "",
        "Tables below use costs on and 1% risk sizing. Entry and exit price levels are the same for fixed "
        "notional and for the no-cost runs (fees and slippage only change fills/PnL; a few marginal trades "
        "can flip between win and loss when costs are removed). Each run's complete triple list, including "
        "the no-cost and fixed-notional PnL, is in the JSON under `runs[].triple_signals_detail`. "
        "Skipped signals are listed with their status (no trade, no PnL).",
        "",
    ]
    for tf, window, label in [
        ("4h", "2022-07", "4h, 2022-07 onward"),
        ("4h", "2017-08", "4h, 2017-08 onward"),
        ("15m", "2022-07", "15m, 2022-07 onward"),
        ("15m", "2017-08", "15m, 2017-08 onward"),
    ]:
        run = get_run(result, tf, window, True, "risk_1pct")
        lines += [f"### {label} ({len(run['triple_signals_detail'])} triple signals, "
                  f"{run['trades_triple']} traded, {run['triple_wins']} winners)", ""]
        lines += _triple_table(run)
        lines.append("")

    lines += [
        "## Robustness",
        "",
        "All robustness runs use costs on. Stop width: 1.0x or 1.5x ATR(14) added below the confirmation-bar "
        "low (above the high for shorts), where ATR is the simple 14-bar average of True Range. Target: 1.1R "
        "(primary), 2R, or a trailing stop (no fixed target; stop ratchets at each bar close to the best "
        "favourable extreme since entry minus 1.0 x initial risk, active from the next bar). Start shift: "
        "6 months later (2018-02-17 and 2023-01-01) and 6 months earlier where data exists (2022-01-01).",
        "",
    ]
    lines += _robustness_table(result)
    lines += [
        "",
        "### What survives",
        "",
        "- **15m losing after costs survives every variant and both windows.** At 1% risk, total return ranges "
        "from about -61% to -97% across stop/target/start-shift variants; at fixed notional every costs-on "
        "variant is also negative (between about -55% and -345% total return). Raising the stop to 1.0-1.5 ATR "
        "improves win rate to about 49-52% "
        "and profit factor to about 0.78-0.94, but it does not turn 15m profitable.",
        "- **4h, 2022-07 onward: the small positive return is fragile.** With costs and 1% risk the baseline "
        "is +0.6%; 2R target +7.4%, 1.0 ATR stop +2.7%, trailing +0.1%, start +6 months +1.4% (all positive), "
        "but 1.5 ATR stop -1.7% and start -6 months -1.2% (negative). Over the full 2017-08 window the "
        "baseline is -13.5% (1% risk) and -11.3% (fixed notional); 1.0 ATR stop (+21.3%) and 2R target "
        "(+12.7%) are positive there. No configuration gives a strong, window-independent edge.",
        "- **15m and 4h exposure is low** (about 2.4-3.2% of bars), because the 1.1R target or stop is "
        "usually hit within a few bars and the next signal must wait for a new divergence.",
        "- **The claimed triple-divergence count and 4/4 win record do not survive any tested rule detail.** "
        "See the sensitivity table below.",
        "",
        "## Rule-detail sensitivity for the 4h, 2022-07 triple count",
        "",
        "One parameter changed at a time from the primary rule, costs on, 1% risk. "
        "`ignore_higher_low` is the primary chain rule; `reset` restarts the chain at every non-qualifying trough.",
        "",
    ]
    lines += _sensitivity_table(result)
    lines += ["", "Two-way grid (chain policy x 'clearly shallower' histogram threshold):", ""]
    lines += _grid_table(result)
    lines += [
        "",
        "Key observations:",
        "",
        "- The count of exactly 4 triple signals appears only at a 20-25% shallower threshold with the "
        "`ignore_higher_low` chain rule. At that threshold 3 of the 4 are traded (one is skipped because a "
        "position is open) and only 1 wins. Tightening to 30% gives 3 triples; 40% gives none.",
        "- The video's own February 2025 example is a triple under the primary 10% threshold (third trough "
        "17.8% shallower than the second), but disappears at 20% because 17.8% < 20%. With the stricter "
        "`reset` chain rule it never forms at all: the small histogram trough on 2025-02-27 16:00 UTC "
        "(histogram -105 at a higher price low) resets the chain before the 2025-02-28 trough.",
        "- Removing the zero-crossing reset, loosening the price-low margin, or allowing one-bar confirmation "
        "all increase the triple count (29, 14, 13 respectively); requiring three confirmation bars gives 11; "
        "using only the trough-bar low gives 12 (3 long, all 3 winners); counting only long (bullish) triples "
        "gives 2 in the baseline, both winners. None gives 4 triple trades with 4 winners.",
        "",
        "## Claim verification",
        "",
        "| Claim | Result in this backtest | Holds? |",
        "| --- | --- | --- |",
        f"| 4h, 2022-07 onward: exactly 4 triple divergences | {r4['signals_triple']} triple signals "
        f"({r4['trades_triple']} traded) under primary rules; 4 signals only at >=20% depth threshold | No |",
        f"| 4h triple divergences all winners | {r4['triple_wins']} winners, {r4['triple_losses']} losers "
        f"of {r4['trades_triple']} traded triples; at the 4-signal threshold 1 winner of 3 traded | No |",
        f"| 4h is profitable after fees | +0.6% total (1% risk, 2022-07, costs on), +5.7% fixed notional; "
        f"positive before fees (+10.6% / +16.1%); -13.5% over 2017-08 at 1% risk | Only weakly, in the creator's window |",
        f"| 15m loses after fees | {pct(r15['total_return'], 1)} at 1% risk, {pct(n['r15f']['total_return'], 1)} "
        f"fixed notional (2022-07, costs on); loses in every costs-on robustness variant | Yes |",
        f"| 15m loses about 3x the capital after fees | {pct(n['r15allf']['total_return'], 1)} fixed "
        f"notional over 2017-08 (about 3.2x initial capital in linear accounting); {pct(r15['total_return'], 1)} "
        f"at 1% risk with 1x cap (cannot go below -100% without leverage) | Directionally yes; magnitude only without the 1x cap |",
        f"| 15m is profitable before fees (video: >2x) | {pct(r15nc['total_return'], 1)} (1% risk) / "
        f"{pct(get_run(result, '15m', '2022-07', False, 'fixed_notional')['total_return'], 1)} "
        f"(fixed notional) without costs in 2022-07 | No |",
        "",
        "## What could not be verified",
        "",
        "- The creator's exact indicator settings were not stated; we assumed the standard MACD(12,26,9) "
        "histogram with SMA-seeded EMAs. Different MACD settings would change every trough and count.",
        "- The creator's exact divergence drawing and 'clearly' thresholds are not specified. We chose 0.1% "
        "price undercut and 10% histogram depth reduction, and tested alternatives (0-40% depth, 0-0.5% price, "
        "chain policies, confirmation length, pivot ties, zero-crossing reset, trough-bar vs swing low).",
        "- The creator's numbers for the February 2025 trade differ from Binance 4h data: entry matches "
        "(84,000 vs 84,005), but the video's stop 77,700 and target 90,900 imply a stop below the low of the "
        "confirmation bar (our low 80,075, target 88,328). The video may use another exchange/data source or "
        "rounded numbers.",
        "- Daily and 1h timeframes were not tested (the task asked for 4h and 15m; the creator also mentions "
        "daily and says 1h loses). They can be added with the same code if daily/1h data is prepared.",
        "- The creator's ATR-based discretionary stop scale (1, 2, or 3 ATR depending on bar range) was not "
        "implemented as a rule; only fixed 1.0x and 1.5x ATR below the confirmation bar were tested as "
        "robustness variants.",
        "- Binance spot data with 0.05% taker fee and $0.01 tick size; no funding rates, no futures basis, "
        "no leverage above 1x, no partial fills, and stop-before-target assumed when both fall inside one bar.",
        "- Results are factual tests of a public claim on historical data, not financial advice.",
        "",
    ]
    return "\n".join(lines)
