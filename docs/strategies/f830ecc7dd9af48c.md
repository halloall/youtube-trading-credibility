# Rule card: f830ecc7dd9af48c — PyQuant News: Creating and Backtesting Trading Strategies with Backtrader

- **Rule (one line):** Long AAPL 1d: Entry: Buy when the MACD line crosses above the signal line (12-day EMA, 26-day EMA, 9-day signal).; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).; Target: none; Exit: Sell when the MACD line crosses below the signal line (12/26/9).
- **Channel:** PyQuant News
- **Source:** [PyQuant News: Creating and Backtesting Trading Strategies with Backtrader](https://www.pyquantnews.com/free-python-resources/creating-and-backtesting-trading-strategies-with-backtrader) (blog), published 2026-03-30T03:37:34Z
- **Claim quote (stored):** "self.sell() The MACD indicator consists of two components: the MACD line (the difference between the 12-day and 26-day exponential moving averages) and the signal line (the 9-day exponential moving average of the MACD line). When the MACD line crosses above the signal line, it generates a buy signal conversely, a cross below the signal line generates a sell signal."

## Rule detail

- **Asset:** AAPL
- **Timeframe:** 1d
- **Side:** long
- **Venue:** yahoo
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `macd_cross` (direction=bullish, fast=12, signal=9, slow=26) — basis: Buy when the MACD line crosses above the signal line (12-day EMA, 26-day EMA, 9-day signal).
- **Stop:** `signal_bar_extreme` — basis: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).
- **Target:** none — basis: Exit is set by the MACD cross below the signal line; no fixed price target.
- **Exit:** `macd_cross_exit` (direction=bearish, fast=12, signal=9, slow=26) — basis: Sell when the MACD line crosses below the signal line (12/26/9).

## Costs and results

- **Status:** Pending backtest. No result is written yet; the next claims batch run tests this ready spec with the existing costs, sizing and caps.

## Ambiguity

The stored quote gives the code crossover and states the 12-day EMA, 26-day EMA and 9-day signal line. Missing stop uses the plain default signal-bar extreme stop.

Defaults recorded in the spec (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `macd_fast = 12` — spec default (no named constant in `src/backtest/defaults.py`).
- `macd_signal = 9` — spec default (no named constant in `src/backtest/defaults.py`).
- `macd_slow = 26` — spec default (no named constant in `src/backtest/defaults.py`).

## Data and links

- **Spec:** [specs/f830ecc7dd9af48c.yaml](../../specs/f830ecc7dd9af48c.yaml) (ready; pending backtest)
- **Source URL:** https://www.pyquantnews.com/free-python-resources/creating-and-backtesting-trading-strategies-with-backtrader
