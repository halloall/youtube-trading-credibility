# Rule card: fa3a4cedf852d4d7 — PyQuant News: Pairs Trading Guide for S&P 500 Stocks

- **Rule (one line):** Missing timeframe, entry, stop — Asset: MSFT, AAPL; Side: short; Exit: Monitoring and Exit: Monitor the spread closely. As the spread narrows and reverts to its historical mean, exit the trade to lock in a profit.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Pairs Trading Guide for S&P 500 Stocks](https://www.pyquantnews.com/free-python-resources/pairs-trading-guide-s-p-500-stocks) (blog), published 2026-03-30T03:49:10Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/pairs-trading-guide-s-p-500-stocks
- **Claim quote (stored):** "Trade Execution: Believing that the price spread will revert to its historical mean, purchase MSFT shares (undervalued) and short AAPL shares (overvalued). Monitoring and Exit: Monitor the spread closely. As the spread narrows and reverts to its historical mean, exit the trade to lock in a profit."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, entry, stop).
- **Claim testability:** partly_testable — Missing: timeframe, entry condition, exit or stop..

## Rule detail

- **Asset:** MSFT, AAPL
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** Monitoring and Exit: Monitor the spread closely. As the spread narrows and reverts to its historical mean, exit the trade to lock in a profit.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing timeframe, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim testability reason:** Missing: timeframe, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/fa3a4cedf852d4d7.json](../../data/claims/pyquant-news/fa3a4cedf852d4d7.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
