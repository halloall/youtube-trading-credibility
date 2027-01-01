# Rule card: 1b6bc2024bf1badf — 11 Essential Exits for Trend-Following Strategies

- **Rule (one line):** Missing asset, timeframe, direction, entry, stop — Exit: Moving Average Cross Exit Exit: When price closes back below the moving average defining the trend, commonly something like the 50-period moving average.
- **Channel:** Algomatic Trading Database
- **Creator:** Algomatic Trading Database
- **Source:** [11 Essential Exits for Trend-Following Strategies](https://algomatictrading.substack.com/p/11-essential-exits-for-trend-following) (blog), published 2026-09-13T07:00:36Z
- **Source URL:** https://algomatictrading.substack.com/p/11-essential-exits-for-trend-following
- **Claim quote (stored):** "2. Moving Average Cross Exit Exit: When price closes back below the moving average defining the trend, commonly something like the 50-period moving average. I also included this exit for MR strategies but it was with a very fast moving average like a 5 or 10."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, entry, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Exit: When price closes back below the moving average defining the trend, commonly something like the 50-period moving average.
- **Exit:** Moving Average Cross Exit Exit: When price closes back below the moving average defining the trend, commonly something like the 50-period moving average.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average / trend

- **Blocked:** Card incomplete: missing asset, timeframe, direction, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/algomatic-trading-database/1b6bc2024bf1badf.json](../../data/claims/algomatic-trading-database/1b6bc2024bf1badf.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
