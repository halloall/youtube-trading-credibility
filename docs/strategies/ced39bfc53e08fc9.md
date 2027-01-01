# Rule card: ced39bfc53e08fc9 — Smoothed Moving Average (SMMA) in TradingView: Formula, Settings, and Uses | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: both; Entry: A potential long signal appears when the fast line crosses above the slow line
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Smoothed Moving Average (SMMA) in TradingView: Formula, Settings, and Uses | ChartMini Blog](https://chartmini.com/blog/smoothed-moving-average-tradingview) (blog), published 2026-06-21T00:00:00Z
- **Source URL:** https://chartmini.com/blog/smoothed-moving-average-tradingview
- **Claim quote (stored):** "Plot a fast SMMA (e.g., 5–9) and a slow SMMA (e.g., 20–50). A potential long signal appears when the fast line crosses above the slow line a short signal on the reverse cross. Crossovers are smoother than EMA crossovers and tend to produce fewer signals — this reduces whipsaws in trending markets but delays entries. Always back-test crossover thresholds on your specific market and timeframe."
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

- **Entry:** A potential long signal appears when the fast line crosses above the slow line
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** ema / trend
- **Regime (claim record):** trending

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

- **Claim record:** [data/claims/yitalks/ced39bfc53e08fc9.json](../../data/claims/yitalks/ced39bfc53e08fc9.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
