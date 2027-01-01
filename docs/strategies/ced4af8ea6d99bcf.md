# Rule card: ced4af8ea6d99bcf — PyQuant News: Mastering Technical Analysis with Python Tools

- **Rule (one line):** Missing asset, timeframe, stop — Side: both; Entry: For example, you could create a strategy that buys when both the SMA and MACD signals indicate a buy, and sells when both indicate a sell.; Exit: For example, you could create a strategy that buys when both the SMA and MACD signals indicate a buy, and sells when both indicate a sell.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Mastering Technical Analysis with Python Tools](https://www.pyquantnews.com/free-python-resources/mastering-technical-analysis-with-python-tools) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/mastering-technical-analysis-with-python-tools
- **Claim quote (stored):** "Combining Indicators Combining multiple indicators can create a more robust and reliable trading strategy. For example, you could create a strategy that buys when both the SMA and MACD signals indicate a buy, and sells when both indicate a sell. data['Combined_Buy_Signal'] = (data['Buy_Signal'] & data['Buy_Signal_MACD'])"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** For example, you could create a strategy that buys when both the SMA and MACD signals indicate a buy, and sells when both indicate a sell.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** and sells when both indicate a sell.
- **Exit:** For example, you could create a strategy that buys when both the SMA and MACD signals indicate a buy, and sells when both indicate a sell.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** macd / sma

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
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/pyquant-news/ced4af8ea6d99bcf.json](../../data/claims/pyquant-news/ced4af8ea6d99bcf.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
