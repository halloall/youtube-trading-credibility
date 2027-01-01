# Rule card: 6e571ee3e3bedae4 — Iron Condor Explained: Payoff, Risk, and Breakevens | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: short; Entry: Its maximum expiration profit occurs when the underlying finishes between the two short strikes, while its maximum expiration loss occurs beyond one of the long protective strikes.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Iron Condor Explained: Payoff, Risk, and Breakevens | ChartMini Blog](https://chartmini.com/blog/iron-condor-explained-a-complete-guide-to-neutral-market-options-trading-2026) (blog), published 2026-08-08T00:00:00Z
- **Source URL:** https://chartmini.com/blog/iron-condor-explained-a-complete-guide-to-neutral-market-options-trading-2026
- **Claim quote (stored):** "Learn how a short iron condor works, including its four option legs, max profit, max loss, breakevens, Greeks, assignment risk, and expiration outcomes. A short iron condor is a four-leg, defined-risk options position built from a bull put credit spread and a bear call credit spread with the same expiration. The position receives a net credit at entry."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Its maximum expiration profit occurs when the underlying finishes between the two short strikes, while its maximum expiration loss occurs beyond one of the long protective strikes.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** A short iron condor is a four-leg, defined-risk options position built from a bull put credit spread and a bear call credit spread with the same expiration.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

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
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/6e571ee3e3bedae4.json](../../data/claims/yitalks/6e571ee3e3bedae4.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
