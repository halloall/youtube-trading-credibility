# Rule card: f6cb4db7da0bfe84 — Trendline Trading: Break or Retest? 1,417 Trades Tested

- **Rule (one line):** Missing asset, timeframe, stop — Side: both; Entry: It is twice as far above the buy price as the stop is below it.; Exit: Set the target.
- **Channel:** Whitman Trading
- **Creator:** Whitman Trading
- **Source:** [Trendline Trading: Break or Retest? 1,417 Trades Tested](https://whitmantrading.com/research/strategy-tests/auto-trendline-break/) (blog), published 2026-12-27T00:00:00Z
- **Source URL:** https://whitmantrading.com/research/strategy-tests/auto-trendline-break/
- **Claim quote (stored):** "Set the stop. It is the lowest low from the break day to the signal day. After a close below it, sell at the next open. Set the target. It is twice as far above the buy price as the stop is below it. After a close at or above it, sell at the next open. Trade size: $10,000, one trade at a time per stock, never short."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** It is twice as far above the buy price as the stop is below it.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Set the target.
- **Exit:** Set the target.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/whitmantrading/f6cb4db7da0bfe84.json](../../data/claims/whitmantrading/f6cb4db7da0bfe84.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
