# Rule card: e5c72e0bd24beb8c — RSI Indicator Explained: How to Use the Relative Strength Index (Without Getting Fooled) | ChartMini Blog

- **Rule (one line):** Missing exit, stop — Asset: BTC; Timeframe: daily; Side: long; Entry: A trader who sold at RSI 70 would have missed a $30,000 move.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [RSI Indicator Explained: How to Use the Relative Strength Index (Without Getting Fooled) | ChartMini Blog](https://chartmini.com/blog/rsi-indicator-explained) (blog), published 2026-06-28T00:00:00Z
- **Source URL:** https://chartmini.com/blog/rsi-indicator-explained
- **Claim quote (stored):** "Example: During Bitcoin's 2024 rally from $40,000 to $70,000, RSI stayed above 70 on the daily chart for over 30 consecutive days. A trader who sold at RSI 70 would have missed a $30,000 move. In a strong downtrend, RSI can stay below 30 for weeks. If you buy every time RSI hits 30, you're catching falling knives. Each "oversold" reading is followed by another leg down."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: exit or stop..

## Rule detail

- **Asset:** BTC
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** A trader who sold at RSI 70 would have missed a $30,000 move.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi

- **Blocked:** Card incomplete: missing exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), entry_rule (context), timeframe (context).
- **Claim testability reason:** Missing: exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/e5c72e0bd24beb8c.json](../../data/claims/yitalks/e5c72e0bd24beb8c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
