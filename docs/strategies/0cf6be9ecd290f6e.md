# Rule card: 0cf6be9ecd290f6e — NinjaTrader Strategy Analyzer: Futures Backtest Checklist | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, direction, stop — Entry: Entry handling; Exit: Exit on session close
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [NinjaTrader Strategy Analyzer: Futures Backtest Checklist | ChartMini Blog](https://chartmini.com/blog/ninjatrader-backtesting-validating-your-futures-trading-strategies-2026) (blog), published 2026-07-27T00:00:00Z
- **Source URL:** https://chartmini.com/blog/ninjatrader-backtesting-validating-your-futures-trading-strategies-2026
- **Claim quote (stored):** "Do not skip the remaining fields simply because the strategy code looks correct. Review: Entries per direction Entry handling Exit on session close Set order quantity Time in force."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Entry handling
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Exit on session close
- **Exit:** Exit on session close
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, direction, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit. The generator used the stored record as-is and added no other values.
- **Claim field sources:** exit_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/0cf6be9ecd290f6e.json](../../data/claims/yitalks/0cf6be9ecd290f6e.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
