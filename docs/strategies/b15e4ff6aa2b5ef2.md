# Rule card: b15e4ff6aa2b5ef2 — PyQuant News: Analyzing Market Microstructure with Python

- **Rule (one line):** Missing timeframe, exit, stop — Asset: BTC; Side: long; Entry: # Simulate price impact of a large buy order
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Analyzing Market Microstructure with Python](https://www.pyquantnews.com/free-python-resources/analyzing-market-microstructure-with-python) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/analyzing-market-microstructure-with-python
- **Claim quote (stored):** "# Calculate bid-ask spread spread = asks['Price'].min() - bids['Price'].max() print(f"Bid-Ask Spread: {spread}") # Simulate price impact of a large buy order large_order_volume = 10 # Example volume cumulative_volume = asks['Volume'].cumsum() price_impact = asks[cumulative_volume >= large_order_volume]['Price'].iloc[0]"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, exit, stop).
- **Claim testability:** partly_testable — Missing: timeframe, exit or stop..

## Rule detail

- **Asset:** BTC
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** # Simulate price impact of a large buy order
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** volume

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
- **Context-filled fields in the claim record:** asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: timeframe, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/b15e4ff6aa2b5ef2.json](../../data/claims/pyquant-news/b15e4ff6aa2b5ef2.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
