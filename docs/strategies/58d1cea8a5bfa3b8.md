# Rule card: 58d1cea8a5bfa3b8 — Futures Market Review \ Lecture On Shadows Validating PD Arrays

- **Rule (one line):** Missing exit, stop — Asset: PM; Timeframe: daily; Side: long; Entry: We drop down in during the PM session and it gives you an opportunity to then rip for the high on the buy side there.
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [Futures Market Review \ Lecture On Shadows Validating PD Arrays](https://www.youtube.com/watch?v=pq9WuZ9q4Bg) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=pq9WuZ9q4Bg
- **Claim quote (stored):** "always have to use my my name just find significance in your own efforts so the PM session here on Tuesday 1:30 30 right here. We drop down in during the PM session and it gives you an opportunity to then rip for the high on the buy side there. Nice little V gap there. We have a little bit of a wick that trades down into consequent encroachment."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** PM
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** We drop down in during the PM session and it gives you an opportunity to then rip for the high on the buy side there.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap

- **Blocked:** Card incomplete: missing exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/inner-circle-trader/58d1cea8a5bfa3b8.json](../../data/claims/inner-circle-trader/58d1cea8a5bfa3b8.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
