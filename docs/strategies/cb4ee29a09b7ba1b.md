# Rule card: cb4ee29a09b7ba1b — Position trading: the strategy nobody talks about because it's boring | ChartMini Blog

- **Rule (one line):** Missing asset, exit, stop — Timeframe: daily; Side: long; Entry: Before entering, I check two things.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Position trading: the strategy nobody talks about because it's boring | ChartMini Blog](https://chartmini.com/blog/position-trading-guide) (blog), published 2026-04-09T00:00:00Z
- **Source URL:** https://chartmini.com/blog/position-trading-guide
- **Claim quote (stored):** "I like pullbacks to the 50-day moving average, or the daily Kijun-sen if I'm using Ichimoku. A Fibonacci 38.2% or 50% retracement also works. The pullback needs to happen on declining volume (healthy correction, not distribution) and ideally shows a bullish reversal candle at the support level. Before entering, I check two things."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Before entering, I check two things.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average / pullback / volume / support / fibonacci

- **Blocked:** Card incomplete: missing asset, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), timeframe (context).
- **Claim testability reason:** Missing: asset, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/cb4ee29a09b7ba1b.json](../../data/claims/yitalks/cb4ee29a09b7ba1b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
