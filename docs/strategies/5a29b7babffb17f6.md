# Rule card: 5a29b7babffb17f6 — Forex spread explained: the hidden fee you're always paying | ChartMini Blog

- **Rule (one line):** Missing timeframe, exit, stop — Asset: EURUSD; Side: long; Entry: When you buy EUR/USD, the broker is simultaneously fulfilling that order, either from its own book or by routing to a liquidity provider.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Forex spread explained: the hidden fee you're always paying | ChartMini Blog](https://chartmini.com/blog/forex-spread-explained-transaction-costs) (blog), published 2026-07-29T00:00:00Z
- **Source URL:** https://chartmini.com/blog/forex-spread-explained-transaction-costs
- **Claim quote (stored):** "And you pay it the moment you enter any trade, regardless of what happens next. The broker is the intermediary between you and the interbank market. When you buy EUR/USD, the broker is simultaneously fulfilling that order, either from its own book or by routing to a liquidity provider. The spread is the broker's compensation for providing that service."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, exit, stop).
- **Claim testability:** partly_testable — Missing: timeframe, entry condition, exit or stop..

## Rule detail

- **Asset:** EURUSD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** When you buy EUR/USD, the broker is simultaneously fulfilling that order, either from its own book or by routing to a liquidity provider.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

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
- **Claim testability reason:** Missing: timeframe, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/5a29b7babffb17f6.json](../../data/claims/yitalks/5a29b7babffb17f6.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
