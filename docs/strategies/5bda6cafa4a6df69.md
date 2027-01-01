# Rule card: 5bda6cafa4a6df69 — PyQuant News: What a quant trader does and how to build one in Python

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: long; Entry: A z-score of -2.0 means the price is unusually far below the average, which might represent a buying opportunity if mean reversion holds.; Exit: We hold until the z-score returns to 0 or above, then we "sell." The z-score is calculated from today's closing price, so the signal appears after the market closes.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: What a quant trader does and how to build one in Python](https://www.pyquantnews.com/free-python-resources/what-quant-trader-build-one-python) (blog), published 2026-08-22T13:42:11Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/what-quant-trader-build-one-python
- **Claim quote (stored):** "Step 2: Calculate the Indicators The z_score column tells us how far the current price is from its recent average, measured in standard deviations. A z-score of -2.0 means the price is unusually far below the average, which might represent a buying opportunity if mean reversion holds. Step 3: Generate Trading Signals"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, stop).
- **Claim testability:** partly_testable — Missing: asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** A z-score of -2.0 means the price is unusually far below the average, which might represent a buying opportunity if mean reversion holds.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** We hold until the z-score returns to 0 or above, then we "sell." The z-score is calculated from today's closing price, so the signal appears after the market closes.
- **Exit:** We hold until the z-score returns to 0 or above, then we "sell." The z-score is calculated from today's closing price, so the signal appears after the market closes.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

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
- **Context-filled fields in the claim record:** exit, target_or_exit, timeframe. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** asset
- **Claim testability reason:** Missing: asset.

## Data and links

- **Claim record:** [data/claims/pyquant-news/5bda6cafa4a6df69.json](../../data/claims/pyquant-news/5bda6cafa4a6df69.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
