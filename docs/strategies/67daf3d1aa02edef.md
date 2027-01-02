# Rule card: 67daf3d1aa02edef — 2 GOLD Trading Strategies are BETTER Than 1

- **Rule (one line):** Missing timeframe, exit, stop — Asset: GOLD; Side: long; Entry: We want to be buying below 50%.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [2 GOLD Trading Strategies are BETTER Than 1](https://www.youtube.com/watch?v=85TQBLttAgg) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=85TQBLttAgg
- **Claim quote (stored):** "We want to be buying at a discount. Anything below 50% is a discount. It's a good place to enter a trade as you wait for that pullback. So, as price comes down, it's coming closer to our support level than it is our resistance level. So, we're buying essentially from the support level."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** We want to be buying below 50%.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback / support / resistance

- **Blocked:** Card incomplete: missing timeframe, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), entry_rule (context).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/67daf3d1aa02edef.json](../../data/claims/trade-with-pat/67daf3d1aa02edef.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
