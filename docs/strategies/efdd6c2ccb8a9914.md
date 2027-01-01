# Rule card: efdd6c2ccb8a9914 — PyQuant News: Pairs Trading Guide for S&P 500 Stocks

- **Rule (one line):** Missing timeframe, stop — Asset: SPY, AAPL, MSFT; Side: both; Entry: Initiate the Trade: When a divergence is identified, go long on the undervalued stock and short on the overvalued stock.; Exit: Monitor and Exit: Watch the trade closely and adjust positions if needed.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Pairs Trading Guide for S&P 500 Stocks](https://www.pyquantnews.com/free-python-resources/pairs-trading-guide-s-p-500-stocks) (blog), published 2026-03-30T03:49:10Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/pairs-trading-guide-s-p-500-stocks
- **Claim quote (stored):** "Analyze Divergence: Monitor the price spread between the two stocks. Significant deviations from the historical mean spread signal potential trading opportunities. Initiate the Trade: When a divergence is identified, go long on the undervalued stock and short on the overvalued stock. Monitor and Exit: Watch the trade closely and adjust positions if needed."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: timeframe, exit or stop..

## Rule detail

- **Asset:** SPY, AAPL, MSFT
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Initiate the Trade: When a divergence is identified, go long on the undervalued stock and short on the overvalued stock.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** Monitor and Exit: Watch the trade closely and adjust positions if needed.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** divergence

- **Blocked:** Card incomplete: missing timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Context-filled fields in the claim record:** asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: timeframe, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/efdd6c2ccb8a9914.json](../../data/claims/pyquant-news/efdd6c2ccb8a9914.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
