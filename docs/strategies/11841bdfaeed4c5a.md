# Rule card: 11841bdfaeed4c5a — Strategy #1: Escape Discretionary Trading: Automate a MACD Gold Strategy for Consistent Wins

- **Rule (one line):** Missing stop — Asset: GOLD; Timeframe: daily; Side: both; Entry: Step 1: Define Entry Conditions The strategy buys when:; Exit: Step 2: Set Exit Conditions 3-Day or 10-Day Exit: Lock in Profits Automatically
- **Channel:** Algomatic Trading Database
- **Creator:** Algomatic Trading Database
- **Source:** [Strategy #1: Escape Discretionary Trading: Automate a MACD Gold Strategy for Consistent Wins](https://algomatictrading.substack.com/p/escape-discretionary-trading-automate) (blog), published 2025-05-01T10:55:09Z
- **Source URL:** https://algomatictrading.substack.com/p/escape-discretionary-trading-automate
- **Claim quote (stored):** "Step 1: Define Entry Conditions Here's the key: We're using the MACD indicator to find momentum upticks in gold. The strategy buys when: The MACD line is above 0 The MACD histogram forms a "hook" (changes direction after a pullback) A Hull Moving Average then confirms the short-term trend. The MACD line above zero establishes the overall bullish bias."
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

- **Entry:** Step 1: Define Entry Conditions The strategy buys when:
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Step 2: Set Exit Conditions
- **Exit:** Step 2: Set Exit Conditions 3-Day or 10-Day Exit: Lock in Profits Automatically
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** macd / moving_average / pullback / trend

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
- **Context-filled fields in the claim record:** exit, target_or_exit, timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Names an explicit entry condition, exit or stop, asset and timeframe.

## Data and links

- **Claim record:** [data/claims/algomatic-trading-database/11841bdfaeed4c5a.json](../../data/claims/algomatic-trading-database/11841bdfaeed4c5a.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
