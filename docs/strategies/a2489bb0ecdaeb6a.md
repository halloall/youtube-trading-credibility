# Rule card: a2489bb0ecdaeb6a — Gap Trading: How to Read, Measure, and Test Price Gaps | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: both; Entry: During a gap, fast market, or reopening auction, the difference can be material.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Gap Trading: How to Read, Measure, and Test Price Gaps | ChartMini Blog](https://chartmini.com/blog/gap-trading-how-to-read-and-trade-price-gaps-2026) (blog), published 2026-10-26T00:00:00Z
- **Source URL:** https://chartmini.com/blog/gap-trading-how-to-read-and-trade-price-gaps-2026
- **Claim quote (stored):** "The last-traded price may differ from the available bid or ask when the order reaches the market. During a gap, fast market, or reopening auction, the difference can be material. A buy limit order can execute only at the limit price or lower a sell limit only at the limit price or higher. This protects the price boundary but creates non-execution and partial-execution risk."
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

- **Entry:** During a gap, fast market, or reopening auction, the difference can be material.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** This protects the price boundary but creates non-execution and partial-execution risk.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap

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
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/a2489bb0ecdaeb6a.json](../../data/claims/yitalks/a2489bb0ecdaeb6a.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
