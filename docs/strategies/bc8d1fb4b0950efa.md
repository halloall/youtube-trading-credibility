# Rule card: bc8d1fb4b0950efa — If I Had to Win My Next Trade, I’d Use This Strategy

- **Rule (one line):** Missing asset, exit, stop — Timeframe: daily; Side: long; Entry: And if all of my conditions are met, I can wait for the price to come to my level of demand, I can enter a buy trade, I can
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [If I Had to Win My Next Trade, I’d Use This Strategy](https://www.youtube.com/watch?v=WnzC8qnfhUA) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=WnzC8qnfhUA
- **Claim quote (stored):** "This is a fair value gap right here, and this is a fair value gap right here. These are imbalances in the market being created by huge buying pressure, which is another indication that the institutions are at these levels. You can see the candle on this wick doesn't come to fill this area here, and the wick on this candle does not come to fill this area right here."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** And if all of my conditions are met, I can wait for the price to come to my level of demand, I can enter a buy trade, I can
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** set my stop loss below the level of demand, I can set my take profit targeting the recent price right here, and then all
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap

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
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, target, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), target_rule (context), timeframe (context).
- **Claim record missing field:** stop/invalidation
- **Claim testability reason:** Missing: stop/invalidation.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/bc8d1fb4b0950efa.json](../../data/claims/trade-with-pat/bc8d1fb4b0950efa.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
