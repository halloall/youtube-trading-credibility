# Rule card: e72bc0dbf5bab674 — Backtesting Spreadsheet: Trade Log Template & Execution Guide | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, direction — Entry: when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle.; Exit: when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle.; Stop: when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Backtesting Spreadsheet: Trade Log Template & Execution Guide | ChartMini Blog](https://chartmini.com/blog/backtesting-trading-strategies-how-to-test-before-you-trade-2026) (blog), published 2026-11-05T00:00:00Z
- **Source URL:** https://chartmini.com/blog/backtesting-trading-strategies-how-to-test-before-you-trade-2026
- **Claim quote (stored):** "Select your testing sample and label the data as development (in-sample) or validation (out-of-sample). Advance candles one by one when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle. Deduct standard broker commissions, exchange fees, and a 1-tick to 2-tick slippage buffer on market orders."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle.
- **Stop:** when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle.
- **Target:** when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle.
- **Exit:** when an eligible signal appears, log the planned entry, stop loss, and target before viewing the next candle.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing asset, timeframe, direction; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/e72bc0dbf5bab674.json](../../data/claims/yitalks/e72bc0dbf5bab674.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
