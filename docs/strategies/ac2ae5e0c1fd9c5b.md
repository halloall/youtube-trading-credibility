# Rule card: ac2ae5e0c1fd9c5b — The 1 Price Action Trading Strategy that made it ALL CLICK (Beginner Friendly)

- **Rule (one line):** Missing timeframe, exit, stop — Asset: ALL; Side: long; Entry: If a candle closes out the bottom, we are no longer in an uptrend, we are not looking for buy trades.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [The 1 Price Action Trading Strategy that made it ALL CLICK (Beginner Friendly)](https://www.youtube.com/watch?v=NWHFPAXUt8Q) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=NWHFPAXUt8Q
- **Claim quote (stored):** "In a downtrend, we're looking for sells. We get the push up from the swing low to the swing high. Then we get our pullback. Then we finally get the break of structure when this candle closes above the swing high. At this point, I'm adjusting to a new swing low, which is at the bottom of the pullback here."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** ALL
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** If a candle closes out the bottom, we are no longer in an uptrend, we are not looking for buy trades.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback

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

- **Claim record:** [data/claims/trade-with-pat/ac2ae5e0c1fd9c5b.json](../../data/claims/trade-with-pat/ac2ae5e0c1fd9c5b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
