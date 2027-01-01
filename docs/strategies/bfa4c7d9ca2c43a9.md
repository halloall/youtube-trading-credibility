# Rule card: bfa4c7d9ca2c43a9 — PyQuant News: Pairs Trading Guide for S&P 500 Stocks

- **Rule (one line):** Missing timeframe, direction, entry, exit, stop — Asset: AAPL, MSFT
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Pairs Trading Guide for S&P 500 Stocks](https://www.pyquantnews.com/free-python-resources/pairs-trading-guide-s-p-500-stocks) (blog), published 2026-03-30T03:49:10Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/pairs-trading-guide-s-p-500-stocks
- **Claim quote (stored):** "Historical Correlation: Using statistical software, calculate the Pearson correlation coefficient for AAPL and MSFT over the past five years. A high correlation coefficient of 0.85 indicates a strong relationship. Price Divergence: Plot the price spread between AAPL and MSFT. Recently, AAPL's price increased significantly while MSFT's price remained stable, widening the spread abnormally."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, direction, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: timeframe, entry condition, exit or stop..

## Rule detail

- **Asset:** AAPL, MSFT
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** divergence

- **Blocked:** Card incomplete: missing timeframe, direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim testability reason:** Missing: timeframe, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/bfa4c7d9ca2c43a9.json](../../data/claims/pyquant-news/bfa4c7d9ca2c43a9.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
