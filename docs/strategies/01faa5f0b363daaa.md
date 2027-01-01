# Rule card: 01faa5f0b363daaa — PyQuant News: Basic Trading Algorithms in Python

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: both; Entry: We generate buy/sell signals where a '1' signifies a buy signal and '0' signifies a sell signal.; Exit: We generate buy/sell signals where a '1' signifies a buy signal and '0' signifies a sell signal.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Basic Trading Algorithms in Python](https://www.pyquantnews.com/free-python-resources/basic-trading-algorithms-in-python) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/basic-trading-algorithms-in-python
- **Claim quote (stored):** "stock_data['Position'] = stock_data['Signal'].diff() In this code: We calculate the 50-day SMA. We generate buy/sell signals where a '1' signifies a buy signal and '0' signifies a sell signal. The Position column indicates changes in position based on the difference between consecutive signals. Backtesting the Strategy"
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

- **Entry:** We generate buy/sell signals where a '1' signifies a buy signal and '0' signifies a sell signal.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** sell signals where a '1' signifies a buy signal and '0' signifies a sell signal.
- **Exit:** We generate buy/sell signals where a '1' signifies a buy signal and '0' signifies a sell signal.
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

- **Claim record:** [data/claims/pyquant-news/01faa5f0b363daaa.json](../../data/claims/pyquant-news/01faa5f0b363daaa.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
