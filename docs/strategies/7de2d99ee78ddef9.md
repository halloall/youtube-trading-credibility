# Rule card: 7de2d99ee78ddef9 — PyQuant News: Implementing Python Technical Indicators for Trading

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: both; Entry: plt.plot(data[data['Position_SMA'] == 1].index, data['SMA_20'][data['Position_SMA'] == 1], '^', markersize=10, color='green', lw=0, label='Buy Signal') plt.plot(data[data['Position_SMA'] == -1].index, data['SMA_20'][data['Position_SMA'] == -1], 'v', markersize=10, color='red', lw=0, label='Sell Signal'); Exit: plt.plot(data[data['Position_SMA'] == -1].index, data['SMA_20'][data['Position_SMA'] == -1], 'v', markersize=10, color='red', lw=0, label='Sell Signal')
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Implementing Python Technical Indicators for Trading](https://www.pyquantnews.com/free-python-resources/implementing-python-technical-indicators-for-trading) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/implementing-python-technical-indicators-for-trading
- **Claim quote (stored):** "plt.plot(data['SMA_50'], label='50-Day SMA', color='purple') plt.plot(data[data['Position_SMA'] == 1].index, data['SMA_20'][data['Position_SMA'] == 1], '^', markersize=10, color='green', lw=0, label='Buy Signal') plt.plot(data[data['Position_SMA'] == -1].index, data['SMA_20'][data['Position_SMA'] == -1], 'v', markersize=10, color='red', lw=0, label='Sell Signal')"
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

- **Entry:** plt.plot(data[data['Position_SMA'] == 1].index, data['SMA_20'][data['Position_SMA'] == 1], '^', markersize=10, color='green', lw=0, label='Buy Signal') plt.plot(data[data['Position_SMA'] == -1].index, data['SMA_20'][data['Position_SMA'] == -1], 'v', markersize=10, color='red', lw=0, label='Sell Signal')
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** plt.plot(data[data['Position_SMA'] == -1].index, data['SMA_20'][data['Position_SMA'] == -1], 'v', markersize=10, color='red', lw=0, label='Sell Signal')
- **Exit:** plt.plot(data[data['Position_SMA'] == -1].index, data['SMA_20'][data['Position_SMA'] == -1], 'v', markersize=10, color='red', lw=0, label='Sell Signal')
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

- **Claim record:** [data/claims/pyquant-news/7de2d99ee78ddef9.json](../../data/claims/pyquant-news/7de2d99ee78ddef9.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
