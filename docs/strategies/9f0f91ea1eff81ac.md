# Rule card: 9f0f91ea1eff81ac — 4 QQQ trading strategies (Backtested with Settings)

- **Rule (one line):** Long QQQ 5m: Entry: Stored quote: "From 10:00 to 13:00 Eastern time, find the first five-minute bar that finishes more than 0.10% below session VWAP and above the prior bar’s high. Buy at the next bar’s open only if the signal bar closes in the bottom 40% of the day’s range as observed at that moment and every earlier five-minute close was less than 1% above its own session VWAP."; Stop: No stop loss is stated in the stored quote.; Target: none; Exit: Stored exit rule: "From the entry bar onward, exit at the next bar’s open following a close at least 0.025% above VWAP." / Stored exit rule: "If that exit never triggers, close the trade at the regular session close."
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source URL:** https://quantifiedstrategies.substack.com/p/qqq-trading-strategies
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
- **Source:** [4 QQQ trading strategies (Backtested with Settings)](https://quantifiedstrategies.substack.com/p/qqq-trading-strategies) (blog), published 2026-11-12T20:56:00Z
- **Claim quote (stored):** "From 10:00 to 13:00 Eastern time, find the first five-minute bar that finishes more than 0.10% below session VWAP and above the prior bar’s high. Buy at the next bar’s open only if the signal bar closes in the bottom 40% of the day’s range as observed at that moment and every earlier five-minute close was less than 1% above its own session VWAP."

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 5m
- **Side:** long
- **Venue:** nasdaq_intraday
- **Entry timing:** next_open
- **Rule source:** quoted

- **Entry:** `session_vwap_reversion` (earlier_vwap_max_pct=1.0, end_time_et=13:00, range_position_max=0.4, start_time_et=10:00, vwap_discount_pct=0.1) — basis: Stored quote: "From 10:00 to 13:00 Eastern time, find the first five-minute bar that finishes more than 0.10% below session VWAP and above the prior bar’s high. Buy at the next bar’s open only if the signal bar closes in the bottom 40% of the day’s range as observed at that moment and every earlier five-minute close was less than 1% above its own session VWAP."
- **Stop:** `none` — basis: No stop loss is stated in the stored quote.
- **Target:** `none` — basis: No price target is stated; the exit rules close the trade.
- **Exit:**
  - `session_vwap_exit` (threshold_pct=0.025) — basis: Stored exit rule: "From the entry bar onward, exit at the next bar’s open following a close at least 0.025% above VWAP."
  - `session_end_exit` — basis: Stored exit rule: "If that exit never triggers, close the trade at the regular session close."

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 136 | 0.48 | -12.06% | -15.32% | 16.11% | 31.0% | 30.0% |
| 2 bp (optimistic) | 136 | 0.71 | -6.06% | -8.11% | 10.03% | 31.0% | 30.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 30.0% at 5 bp and 30.0% at 2 bp (legacy random-entry control, not scored: 31.0% at 5 bp, 31.0% at 2 bp).
- **Trade count:** 136 trades; profit factor 0.48 at 5 bp per side and 0.71 at 2 bp per side.
- **Average return:** -12.06% per trade at 5 bp per side (total return -15.32% at 5 bp, -8.11% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 7.57%, max drawdown 20.21%, annualised 6.45%; strategy annualised -13.28% at 5 bp.

## Ambiguity

Nothing was unclear in the stored quote; the rule was taken as stated, with no default substitution.

Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2025-10-28T13:30:00+00:00 .. 2026-12-28T21:00:00+00:00; bars used 22710.
- **Spec:** [specs/9f0f91ea1eff81ac.yaml](../../specs/9f0f91ea1eff81ac.yaml)
- **Machine-readable result:** [data/backtest/9f0f91ea1eff81ac.json](../../data/backtest/9f0f91ea1eff81ac.json)
