# Rule card: 01dbea6de549de1a — RSI Divergence Strategy: 36 Settings Tested on 508 Stocks

- **Rule (one line):** Missing timeframe, exit, stop — Asset: MGM; Side: long; Entry: after the buy and cost 5.7%.
- **Channel:** Whitman Trading
- **Creator:** Whitman Trading
- **Source:** [RSI Divergence Strategy: 36 Settings Tested on 508 Stocks](https://whitmantrading.com/research/strategy-tests/rsi-divergence/) (blog), published 2026-12-26T00:00:00Z
- **Source URL:** https://whitmantrading.com/research/strategy-tests/rsi-divergence/
- **Claim quote (stored):** "A drawing made afterwards seems to buy at the exact low. In real time that low needs two more days to be confirmed, and price has often moved by then. Dominion closed with RSI above 60, so the rule sold for a gain of 6.7%. MGM closed under its second low, was sold five trading days after the buy and cost 5.7%. Then it turned up without us."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, exit, stop).
- **Claim testability:** partly_testable — Missing: timeframe, exit or stop..

## Rule detail

- **Asset:** MGM
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** after the buy and cost 5.7%.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi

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
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, asset. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), entry_rule (context).
- **Claim testability reason:** Missing: timeframe, exit or stop.

## Data and links

- **Claim record:** [data/claims/whitmantrading/01dbea6de549de1a.json](../../data/claims/whitmantrading/01dbea6de549de1a.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
