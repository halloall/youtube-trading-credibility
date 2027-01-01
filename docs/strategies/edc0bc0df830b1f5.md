# Rule card: edc0bc0df830b1f5 — Chain Of Custody Of Price With RTH ORG

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: both; Entry: We have another sell side imbalance buy side inefficiency.; Exit: We have another sell side imbalance buy side inefficiency.
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [Chain Of Custody Of Price With RTH ORG](https://www.youtube.com/watch?v=V5crdCw0AsY) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=V5crdCw0AsY
- **Claim quote (stored):** "When bearish, if it trades down below it right here, then it can become an inversion fair value gap. And wouldn't you know it, it trades right up to the upper octant and then falls out of bed. We have another sell side imbalance buy side inefficiency. Suspension block. Does it look like it?"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** We have another sell side imbalance buy side inefficiency.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** We have another sell side imbalance buy side inefficiency.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap

- **Blocked:** Card incomplete: missing asset, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/inner-circle-trader/edc0bc0df830b1f5.json](../../data/claims/inner-circle-trader/edc0bc0df830b1f5.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
