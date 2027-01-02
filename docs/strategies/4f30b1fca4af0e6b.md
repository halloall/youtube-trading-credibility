# Rule card: 4f30b1fca4af0e6b — PyQuant News: Guide to Analyzing and Modeling Cryptocurrency Data

- **Rule (one line):** Long BTC-USD 1d: Entry: Buy when the short-term moving average crosses above the long-term moving average; the claim gives 50-day and 200-day as the example periods.; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).; Target: none; Exit: Sell when the short-term moving average crosses below the long-term moving average (50-day and 200-day example).
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source URL:** https://www.pyquantnews.com/free-python-resources/guide-to-analyzing-and-modeling-cryptocurrency-data
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
- **Source:** [PyQuant News: Guide to Analyzing and Modeling Cryptocurrency Data](https://www.pyquantnews.com/free-python-resources/guide-to-analyzing-and-modeling-cryptocurrency-data) (blog), published 2026-03-30T03:37:34Z
- **Claim quote (stored):** "Real-World Applications and Case Studies Case Study 1: Moving Average Crossover Strategy In this strategy, traders use two moving averages (e.g., 50-day and 200-day) to generate buy and sell signals. A buy signal is generated when the short-term moving average crosses above the long-term moving average, and a sell signal is generated when it crosses below."

## Rule detail

- **Asset:** BTC-USD
- **Timeframe:** 1d
- **Side:** long
- **Venue:** binance_btc
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `ma_cross` (direction=bullish, fast_period=50, ma_type=sma, slow_period=200) — basis: Buy when the short-term moving average crosses above the long-term moving average; the claim gives 50-day and 200-day as the example periods.
- **Stop:** `signal_bar_extreme` — basis: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).
- **Target:** `none` — basis: basis: Exit is set by the moving-average cross; no fixed price target.
- **Exit:** `ma_cross_exit` (direction=bearish, fast_period=50, ma_type=sma, slow_period=200) — basis: Sell when the short-term moving average crosses below the long-term moving average (50-day and 200-day example).

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 9 | 0.00 | -104.97% | -9.06% | 9.06% | 0.0% | 0.0% |
| 2 bp (optimistic) | 9 | 0.00 | -101.99% | -8.81% | 8.81% | 0.0% | 0.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 0.0% at 5 bp and 0.0% at 2 bp (legacy random-entry control, not scored: 0.0% at 5 bp, 0.0% at 2 bp).

- **Trade count:** 9 trades; profit factor 0.00 at 5 bp per side and 0.00 at 2 bp per side.
- **Average return:** -104.97% per trade at 5 bp per side (total return -9.06% at 5 bp, -8.81% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 1043.96%, max drawdown 83.20%, annualised 29.72%; strategy annualised -1.01% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).
- `ma_periods = 50, 200` — spec default (no named constant in `src/backtest/defaults.py`).

Other plain-default notes:

- Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2017-08-17T00:00:00+00:00 .. 2026-12-29T00:00:00+00:00; bars used 3421.
- **Spec:** [specs/4f30b1fca4af0e6b.yaml](../../specs/4f30b1fca4af0e6b.yaml)
- **Machine-readable result:** [data/backtest/4f30b1fca4af0e6b.json](../../data/backtest/4f30b1fca4af0e6b.json)
