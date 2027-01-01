# Rule card: 9fdf7d1c6edf60b1 — PyQuant News: Fit a log linear model to find a trending stock

- **Rule (one line):** Missing asset, timeframe, direction, stop — Entry: The model's trend slope guides expectation, while deviations inform entry and exit points.; Exit: The model's trend slope guides expectation, while deviations inform entry and exit points.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Fit a log linear model to find a trending stock](https://www.pyquantnews.com/the-pyquant-newsletter/fit-a-log-linear-model-to-find-a-trending-stock) (blog), published 2025-09-13T00:00:00Z
- **Source URL:** https://www.pyquantnews.com/the-pyquant-newsletter/fit-a-log-linear-model-to-find-a-trending-stock
- **Claim quote (stored):** "In modern trading, professionals use log-linear models to spot trend direction, mean reversion points, and abnormal deviations. Traders fit the model to recent price data, then monitor the standardized residuals for mean reversion or breakout opportunities. The model's trend slope guides expectation, while deviations inform entry and exit points."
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

- **Entry:** The model's trend slope guides expectation, while deviations inform entry and exit points.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** exit points.
- **Exit:** The model's trend slope guides expectation, while deviations inform entry and exit points.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout / trend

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
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/pyquant-news/9fdf7d1c6edf60b1.json](../../data/claims/pyquant-news/9fdf7d1c6edf60b1.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
