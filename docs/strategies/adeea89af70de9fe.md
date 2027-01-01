# Rule card: adeea89af70de9fe — PyQuant News: Building and Backtesting Trading Strategies with Python

- **Rule (one line):** Missing stop — Asset: AAPL; Timeframe: daily; Side: both; Entry: # Generate signals: 1 for buy, 0 for sell; Exit: # Generate signals: 1 for buy, 0 for sell
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Building and Backtesting Trading Strategies with Python](https://www.pyquantnews.com/free-python-resources/building-and-backtesting-trading-strategies-with-python) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/building-and-backtesting-trading-strategies-with-python
- **Claim quote (stored):** "import numpy as np # Initialize the 'Signal' column with zeros data['Signal'] = 0 # Generate signals: 1 for buy, 0 for sell data['Signal'][50:] = np.where(data['SMA_50'][50:] > data['SMA_200'][50:], 1, 0) # Calculate the positions: difference in signals data['Position'] = data['Signal'].diff()"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** partly_testable — Missing: exit or stop..

## Rule detail

- **Asset:** AAPL
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** # Generate signals: 1 for buy, 0 for sell
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** # Generate signals: 1 for buy, 0 for sell
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** exit or stop
- **Claim testability reason:** Missing: exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/adeea89af70de9fe.json](../../data/claims/pyquant-news/adeea89af70de9fe.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
