# Rule card: 7d208a6df1da7abb — The PERFECT SCALPING Strategy That Actually Works...

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: long; Entry: Once these three criteria are met, we move to step four, the final step, which is the entry.
- **Channel:** Data Trader
- **Creator:** Data Trader
- **Source:** [The PERFECT SCALPING Strategy That Actually Works...](https://www.youtube.com/watch?v=vK28i-qy8Ec) (video), published 2026-02-26T15:17:48Z
- **Source URL:** https://www.youtube.com/watch?v=vK28i-qy8Ec
- **Claim quote (stored):** "And finally, we have an inverse fair value gap forming near that manipulation. Once these three criteria are met, we move to step four, the final step, which is the entry. For the entry, we place a buy position at the close of the inverse fair value gap. The stop loss goes slightly below the gap, and the take profit can be set at two times stop loss."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Once these three criteria are met, we move to step four, the final step, which is the entry.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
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
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/data-trader/7d208a6df1da7abb.json](../../data/claims/data-trader/7d208a6df1da7abb.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
