# Rule card: ededb1affe7b0fa9 — Live Trading Forex, Gold & NQ (XAUUSD FULL PORT Friday!)

- **Rule (one line):** Missing timeframe, direction, exit, stop — Asset: GOLD, NQ; Entry: I would potentially re-enter at this position if it comes up.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [Live Trading Forex, Gold & NQ (XAUUSD FULL PORT Friday!)](https://www.youtube.com/watch?v=yrxpSTe39Lw) (video), published 2026-12-18T16:17:26Z
- **Source URL:** https://www.youtube.com/watch?v=yrxpSTe39Lw
- **Claim quote (stored):** "It's coming up right now. I would potentially re-enter at this position if it comes up. Uh the other re-entry was about here, I said. But, you know, if it's coming up hard, maybe we retest this swing low here again. Uh clearly a level of resistance, right?"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, direction, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** GOLD, NQ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** I would potentially re-enter at this position if it comes up.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** resistance

- **Blocked:** Card incomplete: missing timeframe, direction, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, direction, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, direction, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), entry_rule (context).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/ededb1affe7b0fa9.json](../../data/claims/trade-with-pat/ededb1affe7b0fa9.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
