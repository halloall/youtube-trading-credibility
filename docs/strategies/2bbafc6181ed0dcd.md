# Rule card: 2bbafc6181ed0dcd — PyQuant News: Implementing Python Technical Indicators for Trading

- **Rule (one line):** Missing asset, timeframe, direction, entry, exit, stop
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Implementing Python Technical Indicators for Trading](https://www.pyquantnews.com/free-python-resources/implementing-python-technical-indicators-for-trading) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/implementing-python-technical-indicators-for-trading
- **Claim quote (stored):** "plt.title('Relative Strength Index (RSI)') plt.legend() plt.show() Implementing Moving Average Convergence Divergence (MACD) Calculate the MACD by subtracting the 26-period EMA from the 12-period EMA: def calculate_macd(data, short_window=12, long_window=26, signal_window=9): short_ema = data['Close'].ewm(span=short_window, adjust=False).mean()"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, entry, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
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
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** macd / rsi / ema / moving_average / divergence

- **Blocked:** Card incomplete: missing asset, timeframe, direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/pyquant-news/2bbafc6181ed0dcd.json](../../data/claims/pyquant-news/2bbafc6181ed0dcd.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
