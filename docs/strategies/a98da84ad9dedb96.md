# Rule card: a98da84ad9dedb96 — PyQuant News: What a quant trader does and how to build one in Python

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: both; Entry: If the price falls more than two standard deviations below its 20-day average, we buy.; Exit: We hold until the z-score returns to 0 or above, then we "sell." The z-score is calculated from today's closing price, so the signal appears after the market closes.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: What a quant trader does and how to build one in Python](https://www.pyquantnews.com/free-python-resources/what-quant-trader-build-one-python) (blog), published 2026-08-22T13:42:11Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/what-quant-trader-build-one-python
- **Claim quote (stored):** "For additional strategy types, this collection of quantitative finance techniques in Python covers more ground. Here is the rule. If the price falls more than two standard deviations below its 20-day average, we buy. When it returns to the average, we sell. Step 1: Get the Data"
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

- **Entry:** If the price falls more than two standard deviations below its 20-day average, we buy.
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
- **Context-filled fields in the claim record:** exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** asset
- **Claim testability reason:** Missing: asset.

## Data and links

- **Claim record:** [data/claims/pyquant-news/a98da84ad9dedb96.json](../../data/claims/pyquant-news/a98da84ad9dedb96.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
