# Rule card: edf6e3fb70a3bbeb — Order Types Explained (2026): Market, Limit & Stop Rules | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: long; Entry: It prioritizes execution speed above price precision.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Order Types Explained (2026): Market, Limit & Stop Rules | ChartMini Blog](https://chartmini.com/blog/order-types-explained) (blog), published 2026-11-16T00:00:00Z
- **Source URL:** https://chartmini.com/blog/order-types-explained
- **Claim quote (stored):** "It prioritizes execution speed above price precision. When you submit a market buy for 100 shares of an asset quoted at $185.00 bid / $185.02 ask, your order sweeps available ask liquidity. In active, liquid shares with tight penny spreads, your execution typically occurs at or very near $185.02."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** It prioritizes execution speed above price precision.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/edf6e3fb70a3bbeb.json](../../data/claims/yitalks/edf6e3fb70a3bbeb.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
