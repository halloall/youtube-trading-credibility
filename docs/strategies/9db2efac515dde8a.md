# Rule card: 9db2efac515dde8a — PyQuant News: Build a pairs trading strategy with Python

- **Rule (one line):** Missing timeframe, stop — Asset: AAPL, AMZN; Side: both; Entry: You buy the spread when it gets "too low" and sell the spread when it gets "too high." But what is too low and too high? If you buy the pair, you buy AAPL and sell b shares of AMZN.; Exit: You buy the spread when it gets "too low" and sell the spread when it gets "too high." But what is too low and too high? If you buy the pair, you buy AAPL and sell b shares of AMZN.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Build a pairs trading strategy with Python](https://www.pyquantnews.com/the-pyquant-newsletter/build-a-pairs-trading-strategy-python) (blog), published 2022-12-03T00:00:00Z
- **Source URL:** https://www.pyquantnews.com/the-pyquant-newsletter/build-a-pairs-trading-strategy-python
- **Claim quote (stored):** "b is the beta coefficient from the linear regression, otherwise known as the "hedge ratio." Now plot it. Step 4: Build a simple trading strategy You buy the spread when it gets "too low" and sell the spread when it gets "too high." But what is too low and too high? Use the z-score to normalize the spread and use it as the trade signal. If you buy the pair, you buy AAPL and sell b shares of AMZN."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: timeframe, exit or stop..

## Rule detail

- **Asset:** AAPL, AMZN
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** You buy the spread when it gets "too low" and sell the spread when it gets "too high." But what is too low and too high? If you buy the pair, you buy AAPL and sell b shares of AMZN.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** You buy the spread when it gets "too low" and sell the spread when it gets "too high." But what is too low and too high? If you buy the pair, you buy AAPL and sell b shares of AMZN.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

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
- **Claim testability reason:** Missing: timeframe, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/9db2efac515dde8a.json](../../data/claims/pyquant-news/9db2efac515dde8a.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
