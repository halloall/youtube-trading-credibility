# Rule card: bfbed9a5e51ab7e4 — PyQuant News: Developing Trading Algorithms with Python

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: both; Entry: A buy signal occurs when the 50-day SMA crosses above the 200-day SMA, and a sell signal occurs when the 50-day SMA crosses below the 200-day SMA. Create a function to generate buy and sell signals based on the SMA crossovers.; Exit: A buy signal occurs when the 50-day SMA crosses above the 200-day SMA, and a sell signal occurs when the 50-day SMA crosses below the 200-day SMA. Create a function to generate buy and sell signals based on the SMA crossovers.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Developing Trading Algorithms with Python](https://www.pyquantnews.com/free-python-resources/developing-trading-algorithms-with-python) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/developing-trading-algorithms-with-python
- **Claim quote (stored):** "A buy signal occurs when the 50-day SMA crosses above the 200-day SMA, and a sell signal occurs when the 50-day SMA crosses below the 200-day SMA. Step 3: Implement the Trading Logic Create a function to generate buy and sell signals based on the SMA crossovers. Step 4: Backtesting the Strategy Backtesting evaluates your strategy using historical data."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, stop).
- **Claim testability:** partly_testable — Missing: asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** A buy signal occurs when the 50-day SMA crosses above the 200-day SMA, and a sell signal occurs when the 50-day SMA crosses below the 200-day SMA. Create a function to generate buy and sell signals based on the SMA crossovers.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** sell signal occurs when the 50-day SMA crosses below the 200-day SMA.
- **Exit:** A buy signal occurs when the 50-day SMA crosses above the 200-day SMA, and a sell signal occurs when the 50-day SMA crosses below the 200-day SMA. Create a function to generate buy and sell signals based on the SMA crossovers.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** sma

- **Blocked:** Card incomplete: missing asset, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim record missing field:** asset
- **Claim testability reason:** Missing: asset.

## Data and links

- **Claim record:** [data/claims/pyquant-news/bfbed9a5e51ab7e4.json](../../data/claims/pyquant-news/bfbed9a5e51ab7e4.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
