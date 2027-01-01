# Rule card: ed1eb955eaef95ce — 4 QQQ trading strategies (Backtested with Settings)

- **Rule (one line):** Long QQQ 1d: Entry: Calculate the three-day RSI on daily closes; when it falls below 10, buy QQQ at the next session open.; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).; Target: none; Exit: After entry, watch for the first daily close above the previous session close; sell at the following open.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source URL:** https://quantifiedstrategies.substack.com/p/qqq-trading-strategies
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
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
- **Target:** `none` — basis: basis: Exit is the stated daily-close rule; no fixed price target.
- **Exit:** `prev_close_exit` (lookback=1) — basis: After entry, watch for the first daily close above the previous session close; sell at the following open.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 177 | 0.86 | -5.35% | -10.01% | 23.67% | 60.5% | 65.5% |
| 2 bp (optimistic) | 177 | 0.97 | -0.62% | -2.14% | 18.27% | 60.5% | 69.5% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 65.5% at 5 bp and 69.5% at 2 bp (legacy random-entry control, not scored: 60.5% at 5 bp, 60.5% at 2 bp).
- **Trade count:** 177 trades; profit factor 0.86 at 5 bp per side and 0.97 at 2 bp per side.
- **Average return:** -5.35% per trade at 5 bp per side (total return -10.01% at 5 bp, -2.14% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 1226.48%, max drawdown 82.98%, annualised 9.74%; strategy annualised -0.38% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).

Other plain-default notes:

- Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 1999-03-10T00:00:00+00:00 .. 2026-12-29T00:00:00+00:00; bars used 6994.
- **Spec:** [specs/ed1eb955eaef95ce.yaml](../../specs/ed1eb955eaef95ce.yaml)
- **Machine-readable result:** [data/backtest/ed1eb955eaef95ce.json](../../data/backtest/ed1eb955eaef95ce.json)
