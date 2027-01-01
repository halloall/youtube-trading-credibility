# Rule card: 1cc8b9d3d6a8ed0d — Backtesting Test Plan: Define Rules Before You Run It | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, direction, exit, stop — Entry: The test will examine whether a rules-based continuation entry behaves differently from a simple benchmark after costs.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Backtesting Test Plan: Define Rules Before You Run It | ChartMini Blog](https://chartmini.com/blog/backtesting-mastery-how-to-validate-your-trading-strategy-before-risking-real-money-2026) (blog), published 2026-07-27T00:00:00Z
- **Source URL:** https://chartmini.com/blog/backtesting-mastery-how-to-validate-your-trading-strategy-before-risking-real-money-2026
- **Claim quote (stored):** "After a directional move, a controlled pullback that holds above a previously broken boundary may indicate that the prior direction remains intact. The test will examine whether a rules-based continuation entry behaves differently from a simple benchmark after costs."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The test will examine whether a rules-based continuation entry behaves differently from a simple benchmark after costs.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback

- **Blocked:** Card incomplete: missing asset, timeframe, direction, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/1cc8b9d3d6a8ed0d.json](../../data/claims/yitalks/1cc8b9d3d6a8ed0d.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
