# Rule card: 7efcffc7600b65de — Golden Cross Rules: Events, Failures, Replay Tests | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, stop — Side: short; Entry: A simulated trade loses money after the defined entry, exit and cost model.; Exit: A simulated trade loses money after the defined entry, exit and cost model.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Golden Cross Rules: Events, Failures, Replay Tests | ChartMini Blog](https://chartmini.com/blog/golden-cross-vs-death-cross-moving-average-crossover-strategy-2026) (blog), published 2026-08-04T00:00:00Z
- **Source URL:** https://chartmini.com/blog/golden-cross-vs-death-cross-moving-average-crossover-strategy-2026
- **Claim quote (stored):** "the inverse applies after a Death Cross. The independent swing or range condition used for confirmation is invalidated. A specified chart outcome does not occur within the evaluation horizon. A simulated trade loses money after the defined entry, exit and cost model. This is different from a chart-event failure. Every failure rule needs: start timestamp"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** A simulated trade loses money after the defined entry, exit and cost model.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** A simulated trade loses money after the defined entry, exit and cost model.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** death_cross
- **Regime (claim record):** range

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
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/7efcffc7600b65de.json](../../data/claims/yitalks/7efcffc7600b65de.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
