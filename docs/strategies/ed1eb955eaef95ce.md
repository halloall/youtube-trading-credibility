# Rule card: ed1eb955eaef95ce — 4 QQQ trading strategies (Backtested with Settings)

- **Rule (one line):** Long QQQ 1d: Entry: Calculate the three-day RSI on daily closes; when it falls below 10, buy QQQ at the next session open.; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).; Target: none; Exit: After entry, watch for the first daily close above the previous session close; sell at the following open.
- **Channel:** Quantified Strategies
- **Source:** [4 QQQ trading strategies (Backtested with Settings)](https://quantifiedstrategies.substack.com/p/qqq-trading-strategies) (blog), published 2026-11-12T20:56:00Z
- **Claim quote (stored):** "When it falls below 10, buy QQQ at the next session’s open. After entry, watch for the first daily close above the previous session’s close. Sell at the following open. The exit compares one session’s close with the immediately preceding session’s close. It can trigger while the overall trade is still losing. The strategy simply asks whether prices have begun to recover on a close-to-close basis."

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 1d
- **Side:** long
- **Venue:** yahoo
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `rsi_threshold` (op=<, period=3, value=10.0) — basis: Calculate the three-day RSI on daily closes; when it falls below 10, buy QQQ at the next session open.
- **Stop:** `signal_bar_extreme` — basis: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).
- **Target:** none — basis: Exit is the stated daily-close rule; no fixed price target.
- **Exit:** `prev_close_exit` (lookback=1) — basis: After entry, watch for the first daily close above the previous session close; sell at the following open.

## Costs and results

- **Status:** Pending backtest. No result is written yet; the next claims batch run tests this ready spec with the existing costs, sizing and caps.

## Ambiguity

The quote names three-day Cutler RSI. The engine has only the Wilder-smoothed RSI block, so it is used with the quoted period 3 and threshold 10, consistent with existing cards 3e5764b3d4ffed5d and 1d4909dc59397bb2 from the same article family. Missing stop uses the plain default signal-bar extreme stop.

Defaults recorded in the spec (`interpretation: default`):

- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).
- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).

## Data and links

- **Spec:** [specs/ed1eb955eaef95ce.yaml](../../specs/ed1eb955eaef95ce.yaml) (ready; pending backtest)
- **Source URL:** https://quantifiedstrategies.substack.com/p/qqq-trading-strategies
