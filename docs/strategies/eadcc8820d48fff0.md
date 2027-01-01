# Rule card: eadcc8820d48fff0 — Market Review & NQ Futures Trade Recap 07/08/2026

- **Rule (one line):** Missing exit, stop — Asset: NQ; Timeframe: daily; Side: long; Entry: Actually, some of the live streamers, you know, the ones with the big mouths, they were trying to go long here again, and then gave up the ghost, went lower.
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [Market Review & NQ Futures Trade Recap 07/08/2026](https://www.youtube.com/watch?v=JmAJfuSkY1g) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=JmAJfuSkY1g
- **Claim quote (stored):** "And it ran up. This right here faked a lot of people out. Actually, some of the live streamers, you know, the ones with the big mouths, they were trying to go long here again, and then gave up the ghost, went lower. Okay, so if you look at it from the inversion fair value gap, once we left it here with the close, the body stayed in the lower octants of this inversion fair value gap."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** NQ
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Actually, some of the live streamers, you know, the ones with the big mouths, they were trying to go long here again, and then gave up the ghost, went lower.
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

- **Claim record:** [data/claims/inner-circle-trader/eadcc8820d48fff0.json](../../data/claims/inner-circle-trader/eadcc8820d48fff0.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
