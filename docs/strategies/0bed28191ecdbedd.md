# Rule card: 0bed28191ecdbedd — If I Wanted To Make $100,000 Trading In 2026, I’d Do This

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: both; Entry: There's no way we can just buy assets above the 50-day moving average, sell assets below the 50-day moving average, and leave the ones alone that are clustered around it.; Exit: If the price of the asset we are trading is below the 50-day moving average, we want to look to sell into short-term strength or intraday strength.
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [If I Wanted To Make $100,000 Trading In 2026, I’d Do This](https://www.youtube.com/watch?v=lj0JR96bwlM) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=lj0JR96bwlM
- **Claim quote (stored):** "Now, at this moment, you might be thinking, "Dude, you got to be pulling my leg. There's no way we can just buy assets above the 50-day moving average, sell assets below the 50-day moving average, and leave the ones alone that are clustered around it. There's no way that can work."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** There's no way we can just buy assets above the 50-day moving average, sell assets below the 50-day moving average, and leave the ones alone that are clustered around it.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** If the price of the asset we are trading is below the 50-day moving average, we want to look to sell into short-term strength or intraday strength.
- **Exit:** If the price of the asset we are trading is below the 50-day moving average, we want to look to sell into short-term strength or intraday strength.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average

- **Blocked:** Card incomplete: missing asset, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** stop/invalidation
- **Claim testability reason:** Missing: stop/invalidation.

## Data and links

- **Claim record:** [data/claims/the-rumers/0bed28191ecdbedd.json](../../data/claims/the-rumers/0bed28191ecdbedd.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
