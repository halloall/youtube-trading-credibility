# Rule card: f7df3e5f3ae8df0b — NQ AM Session Low Of Day Long Review

- **Rule (one line):** Missing stop — Asset: NQ; Timeframe: daily; Side: long; Entry: And it matters not how much the volume of their buying and selling because it's not the pressure of the number of contracts.; Exit: And it matters not how much the volume of their buying and selling because it's not the pressure of the number of contracts.
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [NQ AM Session Low Of Day Long Review](https://www.youtube.com/watch?v=UVVmS0de0g0) (video), published 2026-09-28T22:44:45Z
- **Source URL:** https://www.youtube.com/watch?v=UVVmS0de0g0
- **Claim quote (stored):** "Because large institutions, they have to space their purchasing or sale orders. They have to spread them out, okay? And it matters not how much the volume of their buying and selling because it's not the pressure of the number of contracts. It's the aspect of that order flow coming into the marketplace at a scheduled time."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** NQ
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** And it matters not how much the volume of their buying and selling because it's not the pressure of the number of contracts.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** And it matters not how much the volume of their buying and selling because it's not the pressure of the number of contracts.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** volume / order_flow

- **Blocked:** Card incomplete: missing stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/inner-circle-trader/f7df3e5f3ae8df0b.json](../../data/claims/inner-circle-trader/f7df3e5f3ae8df0b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
