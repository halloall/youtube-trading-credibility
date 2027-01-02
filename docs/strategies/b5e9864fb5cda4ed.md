# Rule card: b5e9864fb5cda4ed — 2 GOLD Trading Strategies are BETTER Than 1

- **Rule (one line):** Missing exit, stop — Asset: GOLD; Timeframe: 1h; Side: long; Entry: Now, we're buying here, so resistance doesn't matter that much, but you can see we do have a bit of a resistance level around here.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [2 GOLD Trading Strategies are BETTER Than 1](https://www.youtube.com/watch?v=85TQBLttAgg) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=85TQBLttAgg
- **Claim quote (stored):** "and price just pulled back to that level again right there. So, this support level is our point of interest. Now, we're buying here, so resistance doesn't matter that much, but you can see we do have a bit of a resistance level around here. Now, for step number two, we just want to wait for price to pull back and tap into that zone, that point of interest."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** 1h
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Now, we're buying here, so resistance doesn't matter that much, but you can see we do have a bit of a resistance level around here.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** support / resistance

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
- **Claim field sources:** assets (post_header), timeframe (context).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/b5e9864fb5cda4ed.json](../../data/claims/trade-with-pat/b5e9864fb5cda4ed.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
