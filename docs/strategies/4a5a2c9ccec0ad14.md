# Rule card: 4a5a2c9ccec0ad14 — Multiple Timeframe Analysis: Examples & Top-Down Rules | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, direction, exit — Entry: Setup: price trades below a pre-marked support zone and the 1-hour bar closes back above it.; Stop: Invalidation: predefined 1-hour structural level.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Multiple Timeframe Analysis: Examples & Top-Down Rules | ChartMini Blog](https://chartmini.com/blog/multiple-timeframe-analysis) (blog), published 2026-10-04T00:00:00Z
- **Source URL:** https://chartmini.com/blog/multiple-timeframe-analysis
- **Claim quote (stored):** "classify uptrend when the last two defined swing lows are rising. Decision timeframe: 1-hour. Setup: price trades below a pre-marked support zone and the 1-hour bar closes back above it. Execution: enter at the next allowed decision point according to the test plan. Invalidation: predefined 1-hour structural level. Counter-context samples: record separately rather than deleting them."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, exit).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Setup: price trades below a pre-marked support zone and the 1-hour bar closes back above it.
- **Stop:** Invalidation: predefined 1-hour structural level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** support

- **Blocked:** Card incomplete: missing asset, timeframe, direction, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/4a5a2c9ccec0ad14.json](../../data/claims/yitalks/4a5a2c9ccec0ad14.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
