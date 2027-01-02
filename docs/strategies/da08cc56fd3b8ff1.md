# Rule card: da08cc56fd3b8ff1 — PyQuant News: Mastering Trading with Backtrader: A Guide

- **Rule (one line):** Long AAPL 1d: Entry: Buy when SMA(50) crosses above SMA(200); code params are short_period 50 and long_period 200.; Stop: Default interpretation: stop at the signal bar low when the claim gives no numeric stop.; Target: none; Exit: Close long when SMA(50) crosses below SMA(200); code sells the long position on the opposite cross.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source URL:** https://www.pyquantnews.com/free-python-resources/mastering-trading-with-backtrader-a-guide
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
- **Source:** [PyQuant News: Mastering Trading with Backtrader: A Guide](https://www.pyquantnews.com/free-python-resources/mastering-trading-with-backtrader-a-guide) (blog), published 2026-04-04T12:12:52Z
- **Claim quote (stored):** "self.sma_long = bt.indicators.SimpleMovingAverage(self.data.close, period=self.params.long_period) def next(self): if self.sma_short > self.sma_long and not self.position: self.buy() elif self.sma_short < self.sma_long and self.position: self.sell() Backtesting Your Strategy"

## Rule detail

- **Asset:** AAPL
- **Timeframe:** 1d
- **Side:** long
- **Venue:** yahoo
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `ma_cross` (direction=bullish, fast_period=50, ma_type=sma, slow_period=200) — basis: Buy when SMA(50) crosses above SMA(200); code params are short_period 50 and long_period 200.
- **Stop:** `signal_bar_extreme` — basis: Default interpretation: stop at the signal bar low when the claim gives no numeric stop.
- **Target:** `none` — basis: Exit is set by the stated rule; no fixed price target.
- **Exit:** `ma_cross_exit` (direction=bearish, fast_period=50, ma_type=sma, slow_period=200) — basis: Close long when SMA(50) crosses below SMA(200); code sells the long position on the opposite cross.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 13 | 16.04 | 2870.47% | 455.45% | 28.48% | 77.5% | 98.0% |
| 2 bp (optimistic) | 13 | 16.91 | 2875.88% | 458.56% | 28.20% | 77.5% | 98.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 98.0% at 5 bp and 98.0% at 2 bp (legacy random-entry control, not scored: 77.5% at 5 bp, 77.5% at 2 bp).

- **Trade count:** 13 trades; profit factor 16.04 at 5 bp per side and 16.91 at 2 bp per side.
- **Average return:** 2870.47% per trade at 5 bp per side (total return 455.45% at 5 bp, 458.56% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 35525.16%, max drawdown 81.83%, annualised 24.32%; strategy annualised 6.56% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).
- `ma_periods = 50, 200` — spec default (no named constant in `src/backtest/defaults.py`).

Other plain-default notes:

- Default interpretation: stop at the signal bar low when the claim gives no numeric stop.
- Same stored article and executable rule as ready 99f40652e5f09068; uses the same quoted MA periods and documented default stop/timing.
- Default interpretation: the example states no stop-loss; the documented signal-bar extreme stop is used.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2000-01-03T00:00:00+00:00 .. 2027-01-01T00:00:00+00:00; bars used 6790.
- **Spec:** [specs/da08cc56fd3b8ff1.yaml](../../specs/da08cc56fd3b8ff1.yaml)
- **Machine-readable result:** [data/backtest/da08cc56fd3b8ff1.json](../../data/backtest/da08cc56fd3b8ff1.json)
