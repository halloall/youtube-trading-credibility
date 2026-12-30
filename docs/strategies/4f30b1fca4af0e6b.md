# Rule card: 4f30b1fca4af0e6b — PyQuant News: Guide to Analyzing and Modeling Cryptocurrency Data

- **Rule (one line):** Long BTC 1d: Entry: Buy when the short-term moving average crosses above the long-term moving average; the claim gives 50-day and 200-day as the example periods.; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).; Target: none; Exit: Sell when the short-term moving average crosses below the long-term moving average (50-day and 200-day example).
- **Channel:** PyQuant News
- **Source:** [PyQuant News: Guide to Analyzing and Modeling Cryptocurrency Data](https://www.pyquantnews.com/free-python-resources/guide-to-analyzing-and-modeling-cryptocurrency-data) (blog), published 2026-03-30T03:37:34Z
- **Claim quote (stored):** "Real-World Applications and Case Studies Case Study 1: Moving Average Crossover Strategy In this strategy, traders use two moving averages (e.g., 50-day and 200-day) to generate buy and sell signals. A buy signal is generated when the short-term moving average crosses above the long-term moving average, and a sell signal is generated when it crosses below."

## Rule detail

- **Asset:** BTC
- **Timeframe:** 1d
- **Side:** long
- **Venue:** binance_btc
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `ma_cross` (direction=bullish, fast_period=50, ma_type=sma, slow_period=200) — basis: Buy when the short-term moving average crosses above the long-term moving average; the claim gives 50-day and 200-day as the example periods.
- **Stop:** `signal_bar_extreme` — basis: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).
- **Target:** none — basis: Exit is set by the moving-average cross; no fixed price target.
- **Exit:** `ma_cross_exit` (direction=bearish, fast_period=50, ma_type=sma, slow_period=200) — basis: Sell when the short-term moving average crosses below the long-term moving average (50-day and 200-day example).

## Costs and results

- **Status:** Pending backtest. No result is written yet; the next claims batch run tests this ready spec with the existing costs, sizing and caps.

## Ambiguity

The claim gives 50-day and 200-day as an example ("e.g."); the same stored article and existing card 318537e983c70a24 use those example periods. BTC uses the stored BTC-USD daily series.

Defaults recorded in the spec (`interpretation: default`):

- `ma_periods = 50, 200` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).
- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).

## Data and links

- **Spec:** [specs/4f30b1fca4af0e6b.yaml](../../specs/4f30b1fca4af0e6b.yaml) (ready; pending backtest)
- **Source URL:** https://www.pyquantnews.com/free-python-resources/guide-to-analyzing-and-modeling-cryptocurrency-data
