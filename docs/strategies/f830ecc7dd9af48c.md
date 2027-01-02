# Rule card: f830ecc7dd9af48c — PyQuant News: Creating and Backtesting Trading Strategies with Backtrader

- **Rule (one line):** Long AAPL 1d: Entry: Buy when the MACD line crosses above the signal line (12-day EMA, 26-day EMA, 9-day signal).; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).; Target: none; Exit: Sell when the MACD line crosses below the signal line (12/26/9).
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source URL:** https://www.pyquantnews.com/free-python-resources/creating-and-backtesting-trading-strategies-with-backtrader
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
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
- **Target:** `none` — basis: basis: Exit is set by the MACD cross below the signal line; no fixed price target.
- **Exit:** `macd_cross_exit` (direction=bearish, fast=12, signal=9, slow=26) — basis: Sell when the MACD line crosses below the signal line (12/26/9).

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 242 | 1.40 | 25.18% | 67.05% | 42.65% | 96.5% | 80.0% |
| 2 bp (optimistic) | 242 | 1.48 | 28.34% | 80.25% | 41.84% | 96.5% | 80.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 80.0% at 5 bp and 80.0% at 2 bp (legacy random-entry control, not scored: 96.5% at 5 bp, 96.5% at 2 bp).

- **Trade count:** 242 trades; profit factor 1.40 at 5 bp per side and 1.48 at 2 bp per side.
- **Average return:** 25.18% per trade at 5 bp per side (total return 67.05% at 5 bp, 80.25% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 35525.16%, max drawdown 81.83%, annualised 24.32%; strategy annualised 1.92% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `macd_fast = 12` — spec default (no named constant in `src/backtest/defaults.py`).
- `macd_signal = 9` — spec default (no named constant in `src/backtest/defaults.py`).
- `macd_slow = 26` — spec default (no named constant in `src/backtest/defaults.py`).

Other plain-default notes:

- Plain default signal-bar extreme stop because the claim states no explicit stop (no named constant in src/backtest/defaults.py).


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2000-01-03T00:00:00+00:00 .. 2027-01-01T00:00:00+00:00; bars used 6790.
- **Spec:** [specs/f830ecc7dd9af48c.yaml](../../specs/f830ecc7dd9af48c.yaml)
- **Machine-readable result:** [data/backtest/f830ecc7dd9af48c.json](../../data/backtest/f830ecc7dd9af48c.json)
