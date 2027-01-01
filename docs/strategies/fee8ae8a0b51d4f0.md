# Rule card: fee8ae8a0b51d4f0 — Order Block Trading Strategy: 27,286 Trades Tested

- **Rule (one line):** Missing direction, stop — Asset: MSFT; Timeframe: daily; Entry: The rule bought on 8 September.; Exit: Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%.
- **Channel:** Whitman Trading
- **Creator:** Whitman Trading
- **Source:** [Order Block Trading Strategy: 27,286 Trades Tested](https://whitmantrading.com/research/strategy-tests/order-block-retest/) (blog), published 2026-12-26T00:00:00Z
- **Source URL:** https://whitmantrading.com/research/strategy-tests/order-block-retest/
- **Claim quote (stored):** "The last down candle before that was 31 August, so that is the block. On 4 September the price came back into it and closed inside. The rule bought on 8 September. Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%. The loss. Microsoft broke out on 5 October 2026, and its block was the candle of 2 October."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, stop).
- **Claim testability:** testable — Names an explicit entry condition, exit or stop, asset and timeframe..

## Rule detail

- **Asset:** MSFT
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The rule bought on 8 September.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%.
- **Exit:** Three trading days later the stock closed above the target, and the rule sold on 14 September, up 5.5%.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing direction, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (stored_text), entry_rule (context).
- **Claim testability reason:** Names an explicit entry condition, exit or stop, asset and timeframe.

## Data and links

- **Claim record:** [data/claims/whitmantrading/fee8ae8a0b51d4f0.json](../../data/claims/whitmantrading/fee8ae8a0b51d4f0.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
