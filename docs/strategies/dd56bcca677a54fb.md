# Rule card: dd56bcca677a54fb — Strategy #1: Escape Discretionary Trading: Automate a MACD Gold Strategy for Consistent Wins

- **Rule (one line):** Missing stop — Asset: GOLD; Timeframe: daily; Side: both; Entry: The strategy buys when: The MACD line is above 0 The MACD histogram forms a "hook" (changes direction after a pullback) A Hull Moving Average then confirms the short-term trend.; Exit: We're using two simple exit conditions: Sell after three bullish days in a row, OR
- **Channel:** Algomatic Trading Database
- **Creator:** Algomatic Trading Database
- **Source:** [Strategy #1: Escape Discretionary Trading: Automate a MACD Gold Strategy for Consistent Wins](https://algomatictrading.substack.com/p/escape-discretionary-trading-automate) (blog), published 2025-05-01T10:55:09Z
- **Source URL:** https://algomatictrading.substack.com/p/escape-discretionary-trading-automate
- **Claim quote (stored):** "We're using two simple exit conditions: Sell after three bullish days in a row, OR Sell after 10 trading days The 3-day bullish exit captures short-term gains while the 10-day exit provides a bit more room for the trend to continue. These pre-defined exits take the emotion out of selling. Step 3: Backtest and Understand Don't blindly trade this strategy."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** testable — Names an explicit entry condition, exit or stop, asset and timeframe..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The strategy buys when: The MACD line is above 0 The MACD histogram forms a "hook" (changes direction after a pullback) A Hull Moving Average then confirms the short-term trend.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Sell after 10 trading days
- **Exit:** We're using two simple exit conditions: Sell after three bullish days in a row, OR
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** trend

- **Blocked:** Card incomplete: missing stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** Names an explicit entry condition, exit or stop, asset and timeframe.

## Data and links

- **Claim record:** [data/claims/algomatic-trading-database/dd56bcca677a54fb.json](../../data/claims/algomatic-trading-database/dd56bcca677a54fb.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
