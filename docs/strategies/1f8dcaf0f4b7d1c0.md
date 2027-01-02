# Rule card: 1f8dcaf0f4b7d1c0 — PyQuant News: Guide to Quantitative Trading Strategies and Backtesting

- **Rule (one line):** Long AAPL 1d: Entry: Buy when price is below its 30-day moving average.; Stop: Default interpretation: stop at the signal bar low when the claim gives no numeric stop.; Target: none; Exit: Sell when price closes above its 30-day moving average.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source URL:** https://www.pyquantnews.com/free-python-resources/guide-to-quantitative-trading-strategies-and-backtesting
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
- **Source:** [PyQuant News: Guide to Quantitative Trading Strategies and Backtesting](https://www.pyquantnews.com/free-python-resources/guide-to-quantitative-trading-strategies-and-backtesting) (blog), published 2026-03-30T03:37:34Z
- **Claim quote (stored):** "Case Study: Backtesting a Mean Reversion Strategy To illustrate the process of backtesting, let’s consider a simple mean reversion strategy. The strategy involves buying a stock when its price is below its 30-day moving average and selling when the price is above its 30-day moving average. Step-by-Step Backtesting Process"

## Rule detail

- **Asset:** AAPL
- **Timeframe:** 1d
- **Side:** long
- **Venue:** yahoo
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `price_vs_ma` (ma_type=sma, period=30, relation=below) — basis: Buy when price is below its 30-day moving average.
- **Stop:** `signal_bar_extreme` — basis: Default interpretation: stop at the signal bar low when the claim gives no numeric stop.
- **Target:** `none` — basis: Exit is set by the stated rule; no fixed price target.
- **Exit:** `ema_exit` (ma_type=sma, period=30, relation=above) — basis: Sell when price closes above its 30-day moving average.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 819 | 0.25 | -29.32% | -92.13% | 95.31% | 0.0% | 0.0% |
| 2 bp (optimistic) | 819 | 0.28 | -25.85% | -89.54% | 94.74% | 0.0% | 0.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 0.0% at 5 bp and 0.0% at 2 bp (legacy random-entry control, not scored: 0.0% at 5 bp, 0.0% at 2 bp).

- **Trade count:** 819 trades; profit factor 0.25 at 5 bp per side and 0.28 at 2 bp per side.
- **Average return:** -29.32% per trade at 5 bp per side (total return -92.13% at 5 bp, -89.54% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 35525.16%, max drawdown 81.83%, annualised 24.32%; strategy annualised -8.99% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).

Other plain-default notes:

- Default interpretation: stop at the signal bar low when the claim gives no numeric stop.
- Default interpretation: the claim gives no entry timing or stop, so entry is at the next open and the stop is the signal-bar low.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2000-01-03T00:00:00+00:00 .. 2027-01-01T00:00:00+00:00; bars used 6790.
- **Spec:** [specs/1f8dcaf0f4b7d1c0.yaml](../../specs/1f8dcaf0f4b7d1c0.yaml)
- **Machine-readable result:** [data/backtest/1f8dcaf0f4b7d1c0.json](../../data/backtest/1f8dcaf0f4b7d1c0.json)
