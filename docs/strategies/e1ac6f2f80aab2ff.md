# Rule card: e1ac6f2f80aab2ff — How market replay eliminates hindsight bias in your analysis | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe — Side: long; Entry: Entering long at 1.0842, stop at 1.0820.; Exit: Target 1.0870.; Stop: Entering long at 1.0842, stop at 1.0820.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [How market replay eliminates hindsight bias in your analysis | ChartMini Blog](https://chartmini.com/blog/hindsight-bias-trading-replay-eliminates-bias) (blog), published 2026-04-20T00:00:00Z
- **Source URL:** https://chartmini.com/blog/hindsight-bias-trading-replay-eliminates-bias
- **Claim quote (stored):** "You log: Confirmed breakout close. Entering long at 1.0842, stop at 1.0820. Target 1.0870. You advance further. Price hits target. You log the result."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Entering long at 1.0842, stop at 1.0820.
- **Stop:** Entering long at 1.0842, stop at 1.0820.
- **Target:** Target 1.0870.
- **Exit:** Target 1.0870.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** Card incomplete: missing asset, timeframe; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/e1ac6f2f80aab2ff.json](../../data/claims/yitalks/e1ac6f2f80aab2ff.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
