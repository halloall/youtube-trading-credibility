# Rule card: 0bc1ff5dcbb661b7 — Five Algorithmic Trading Strategies for the Stock Market

- **Rule (one line):** Missing timeframe, stop — Asset: SPY; Side: both; Entry: We trade all strategies simultaneously, allocating 100% of equity to a single position and ignoring new buy signals if a trade is already open. Since all strategies share the same sell signal, there are no conflicts when exiting.; Exit: Since all strategies share the same sell signal, there are no conflicts when exiting.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source:** [Five Algorithmic Trading Strategies for the Stock Market](https://quantifiedstrategies.substack.com/p/five-algorithmic-trading-strategies) (blog), published 2026-02-19T12:54:27Z
- **Source URL:** https://quantifiedstrategies.substack.com/p/five-algorithmic-trading-strategies
- **Claim quote (stored):** "We trade all strategies simultaneously, allocating 100% of equity to a single position and ignoring new buy signals if a trade is already open. Since all strategies share the same sell signal, there are no conflicts when exiting. An initial investment of 100,000 in 1993 would have grown to 3.6 million today, demonstrating the power of compounding."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: timeframe..

## Rule detail

- **Asset:** SPY
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** We trade all strategies simultaneously, allocating 100% of equity to a single position and ignoring new buy signals if a trade is already open. Since all strategies share the same sell signal, there are no conflicts when exiting.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Since all strategies share the same sell signal, there are no conflicts when exiting.
- **Exit:** Since all strategies share the same sell signal, there are no conflicts when exiting.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** asset. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** timeframe
- **Claim testability reason:** Missing: timeframe.

## Data and links

- **Claim record:** [data/claims/quantified-strategies/0bc1ff5dcbb661b7.json](../../data/claims/quantified-strategies/0bc1ff5dcbb661b7.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
