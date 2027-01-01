# Rule card: 5edf3cfaef94c3bf — Bad News Hit Chip Stocks. Buyers Showed Up Anyway.

- **Rule (one line):** Missing timeframe, entry, exit, stop — Asset: PM; Side: short
- **Channel:** Swing Trading and Coffee
- **Creator:** Swing Trading and Coffee
- **Source:** [Bad News Hit Chip Stocks. Buyers Showed Up Anyway.](https://swingtradingandcoffee.com/blog/ai-chip-law-chip-stocks) (blog), published 2026-12-29T02:03:00Z
- **Source URL:** https://swingtradingandcoffee.com/blog/ai-chip-law-chip-stocks
- **Claim quote (stored):** "The stock market closes Thursday at 4 PM and doesn’t open again until Monday morning. Futures come back first, on Sunday at 6 PM. When you’re locked out Death cross due Fed minutes, 2 PM Stocks close at 4 PM The chip law starts"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: timeframe, entry condition, exit or stop..

## Rule detail

- **Asset:** PM
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** death_cross

- **Blocked:** Card incomplete: missing timeframe, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** asset. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context).
- **Claim testability reason:** Missing: timeframe, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/swing-trading-and-coffee/5edf3cfaef94c3bf.json](../../data/claims/swing-trading-and-coffee/5edf3cfaef94c3bf.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
