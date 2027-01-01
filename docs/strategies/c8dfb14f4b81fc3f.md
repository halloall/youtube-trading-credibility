# Rule card: c8dfb14f4b81fc3f — Fair Value Gap Trading Strategy: 4,220 Trades Tested

- **Rule (one line):** Missing asset, timeframe, stop — Side: long; Entry: The target is twice that distance above the buy price.; Exit: The target is twice that distance above the buy price.
- **Channel:** Whitman Trading
- **Creator:** Whitman Trading
- **Source:** [Fair Value Gap Trading Strategy: 4,220 Trades Tested](https://whitmantrading.com/research/strategy-tests/fair-value-gap-1-hour/) (blog), published 2026-12-27T00:00:00Z
- **Source URL:** https://whitmantrading.com/research/strategy-tests/fair-value-gap-1-hour/
- **Claim quote (stored):** "It goes under the low of the first candle, lower by a quarter of the 14-candle average true range. Set the target. Measure from the buy price to the stop. The target is twice that distance above the buy price. Cancel the order if it isn’t filled within 24 candles, if an hour opens at or under the stop, or if a candle closes below the last swing low. A newer gap replaces an older one."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The target is twice that distance above the buy price.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** The target is twice that distance above the buy price.
- **Exit:** The target is twice that distance above the buy price.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap
- **Regime (claim record):** range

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
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/whitmantrading/c8dfb14f4b81fc3f.json](../../data/claims/whitmantrading/c8dfb14f4b81fc3f.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
