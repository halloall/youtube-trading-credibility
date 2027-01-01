# Rule card: b0dff5634ecef8fe — Order Flow Trading: Footprint, Delta & Absorption | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: both; Entry: They classify which side initiated the transaction.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Order Flow Trading: Footprint, Delta & Absorption | ChartMini Blog](https://chartmini.com/blog/order-flow-trading-mastery-how-to-read-market-activity-like-a-pro-2026) (blog), published 2026-10-31T00:00:00Z
- **Source URL:** https://chartmini.com/blog/order-flow-trading-mastery-how-to-read-market-activity-like-a-pro-2026
- **Claim quote (stored):** "Every completed trade has both a buyer and a seller. Order-flow displays do not discover that one side existed without the other. They classify which side initiated the transaction. A marketable buy order removes liquidity from the ask or offer. It is commonly labeled buyer-aggressive volume. A marketable sell order removes liquidity from the bid. It is commonly labeled seller-aggressive volume."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** They classify which side initiated the transaction.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** volume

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

- **Claim record:** [data/claims/yitalks/b0dff5634ecef8fe.json](../../data/claims/yitalks/b0dff5634ecef8fe.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
