# Rule card: 8e8beceaf5e06e69 — Pre-Market & After-Hours Trading: Hours, Orders, Risks | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: both; Entry: A buy limit at 49.70 does not require a seller to trade at 49.70.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Pre-Market & After-Hours Trading: Hours, Orders, Risks | ChartMini Blog](https://chartmini.com/blog/pre-market-after-hours-trading-guide) (blog), published 2026-08-05T00:00:00Z
- **Source URL:** https://chartmini.com/blog/pre-market-after-hours-trading-guide
- **Claim quote (stored):** "For a sell limit order, it may execute at the limit price or higher. It may also receive no execution. Suppose the displayed quote is: A buy limit at 49.70 does not require a seller to trade at 49.70. A buy limit at 50.20 may execute only partially if the displayed quantity is smaller than the order or if another order has priority. If an order for 500 shares fills 80 shares, the trader now has:"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** A buy limit at 49.70 does not require a seller to trade at 49.70.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/8e8beceaf5e06e69.json](../../data/claims/yitalks/8e8beceaf5e06e69.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
