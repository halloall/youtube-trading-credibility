# Rule card: fafd7027ebaff2b6 — PyQuant News: Real-Time Financial Data with Python APIs

- **Rule (one line):** Missing exit, stop — Asset: AAPL; Timeframe: daily; Side: both; Entry: plt.plot(df['Short_MA'], label=f'Short {short_window}-Day MA')
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Real-Time Financial Data with Python APIs](https://www.pyquantnews.com/free-python-resources/real-time-financial-data-with-python-apis) (blog), published 2026-04-04T12:12:52Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/real-time-financial-data-with-python-apis
- **Claim quote (stored):** "df['Long_MA'] = df['Close'].rolling(window=long_window).mean() plt.figure(figsize=(14, 7)) plt.plot(df['Close'], label='Close Price') plt.plot(df['Short_MA'], label=f'Short {short_window}-Day MA') plt.plot(df['Long_MA'], label=f'Long {long_window}-Day MA') plt.title(f'{symbol} Moving Average Crossover') plt.legend()"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: exit or stop..

## Rule detail

- **Asset:** AAPL
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** plt.plot(df['Short_MA'], label=f'Short {short_window}-Day MA')
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average

- **Blocked:** Card incomplete: missing exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** exit or stop
- **Claim testability reason:** Missing: exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/fafd7027ebaff2b6.json](../../data/claims/pyquant-news/fafd7027ebaff2b6.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
