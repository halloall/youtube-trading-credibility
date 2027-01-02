# Rule card: 2d7fd8dac1e3bcf9 — PyQuant News: Python for Cryptocurrency Trading Algorithms

- **Rule (one line):** Long BTC-USD 1h: Entry: Buy when the short-term moving average crosses above the long-term moving average (documented default 50/200 periods because the excerpt gives no numbers).; Stop: Default interpretation: stop at the signal bar low when the claim gives no numeric stop.; Target: none; Exit: Sell when the short-term moving average crosses below the long-term moving average (same 50/200 default periods).
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source URL:** https://www.pyquantnews.com/free-python-resources/python-for-cryptocurrency-trading-algorithms
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
- **Source:** [PyQuant News: Python for Cryptocurrency Trading Algorithms](https://www.pyquantnews.com/free-python-resources/python-for-cryptocurrency-trading-algorithms) (blog), published 2026-04-19T03:44:07Z
- **Claim quote (stored):** "df['Signal'] = np.where(df['SMA_50'] > df['SMA_200'], 1, 0) df['Position'] = df['Signal'].diff() Strategy Development Strategy development involves creating rules for when to enter and exit trades. This can range from simple moving average crossovers to more complex machine learning-based models. A classic strategy uses moving averages to determine buy and sell signals."

## Rule detail

- **Asset:** BTC-USD
- **Timeframe:** 1h
- **Side:** long
- **Venue:** binance_btc
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `ma_cross` (direction=bullish, fast_period=50, ma_type=sma, slow_period=200) — basis: Buy when the short-term moving average crosses above the long-term moving average (documented default 50/200 periods because the excerpt gives no numbers).
- **Stop:** `signal_bar_extreme` — basis: Default interpretation: stop at the signal bar low when the claim gives no numeric stop.
- **Target:** `none` — basis: Exit is set by the stated rule; no fixed price target.
- **Exit:** `ma_cross_exit` (direction=bearish, fast_period=50, ma_type=sma, slow_period=200) — basis: Sell when the short-term moving average crosses below the long-term moving average (same 50/200 default periods).

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 269 | 1.97 | 65.97% | 319.74% | 23.48% | 97.5% | 94.5% |
| 2 bp (optimistic) | 269 | 2.24 | 71.76% | 390.16% | 21.04% | 97.5% | 94.5% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 94.5% at 5 bp and 94.5% at 2 bp (legacy random-entry control, not scored: 97.5% at 5 bp, 97.5% at 2 bp).

- **Trade count:** 269 trades; profit factor 1.97 at 5 bp per side and 2.24 at 2 bp per side.
- **Average return:** 65.97% per trade at 5 bp per side (total return 319.74% at 5 bp, 390.16% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 1043.96%, max drawdown 83.92%, annualised 29.72%; strategy annualised 16.55% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).
- `ma_periods = 50, 200` — spec default (no named constant in `src/backtest/defaults.py`).

Other plain-default notes:

- Buy when the short-term moving average crosses above the long-term moving average (documented default 50/200 periods because the excerpt gives no numbers).
- Default interpretation: stop at the signal bar low when the claim gives no numeric stop.
- Sell when the short-term moving average crosses below the long-term moving average (same 50/200 default periods).
- Quote gives a classic moving-average crossover example without numeric periods; documented default 50/200 periods are used on BTC 1h bars.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2017-08-17T04:00:00+00:00 .. 2026-12-29T00:00:00+00:00; bars used 81972.
- **Spec:** [specs/2d7fd8dac1e3bcf9.yaml](../../specs/2d7fd8dac1e3bcf9.yaml)
- **Machine-readable result:** [data/backtest/2d7fd8dac1e3bcf9.json](../../data/backtest/2d7fd8dac1e3bcf9.json)
