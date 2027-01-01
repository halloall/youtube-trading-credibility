# Rule card: 1b6c6ebea39bab37 — 11 Essential Exits for Trend-Following Strategies

- **Rule (one line):** Missing asset, timeframe, stop — Side: both; Entry: Imagine a strategy that goes long when a fast moving average crosses above a slow moving average. The entry logic becomes the exit logic.; Exit: Instead of developing an entirely separate exit, you could simply wait until the fast moving average crosses back below the slow one. The entry logic becomes the exit logic.
- **Channel:** Algomatic Trading Database
- **Creator:** Algomatic Trading Database
- **Source:** [11 Essential Exits for Trend-Following Strategies](https://algomatictrading.substack.com/p/11-essential-exits-for-trend-following) (blog), published 2026-09-13T07:00:36Z
- **Source URL:** https://algomatictrading.substack.com/p/11-essential-exits-for-trend-following
- **Claim quote (stored):** "Imagine a strategy that goes long when a fast moving average crosses above a slow moving average. Instead of developing an entirely separate exit, you could simply wait until the fast moving average crosses back below the slow one. The entry logic becomes the exit logic. This approach is particularly common in systems designed to continuously switch between long and short positions."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Imagine a strategy that goes long when a fast moving average crosses above a slow moving average. The entry logic becomes the exit logic.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** Instead of developing an entirely separate exit, you could simply wait until the fast moving average crosses back below the slow one. The entry logic becomes the exit logic.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average

- **Blocked:** Card incomplete: missing asset, timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/algomatic-trading-database/1b6c6ebea39bab37.json](../../data/claims/algomatic-trading-database/1b6c6ebea39bab37.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
