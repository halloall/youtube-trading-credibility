# Backtest result: da08cc56fd3b8ff1 — PyQuant News: Mastering Trading with Backtrader: A Guide

Source claim: PyQuant News (`da08cc56fd3b8ff1`), video/source: https://www.pyquantnews.com/free-python-resources/mastering-trading-with-backtrader-a-guide, published: 2026-04-04T12:12:52Z.
Claim quote (truncated): "self.sma_long = bt.indicators.SimpleMovingAverage(self.data.close, period=self.params.long_period) def next(self): if self.sma_short > self.sma_long and not self.position: self.buy() elif self.sma_short < self.sma_long and self.position: self.sell() Backtesting Your Strategy"

Spec: [specs/da08cc56fd3b8ff1.yaml](../../specs/da08cc56fd3b8ff1.yaml). Machine-readable results: [data/backtest/da08cc56fd3b8ff1.json](../../data/backtest/da08cc56fd3b8ff1.json).
Generated: 2026-12-30T19:35:05+00:00 by `scripts/backtest/run.py` on the repo's stored data. No market data was downloaded; all numbers come from the committed JSON.

## Verdict

- **Cost assumption:** headline = 5 bp per side commission/fee + 1 tick (0.01) adverse slippage per fill; optimistic = 2 bp per side commission/fee + the same 1 tick slippage (round-trip commission 4 bp).
- **Primary run (5 bp per side):** 13 trades, 2 wins, win rate 15.38%, profit factor 16.39, expectancy 49.34R, total return 466.04% at 1.0% risk per trade, max drawdown 28.48%, average hold 95.7 bars (2296.6 h), exposure 18.33%.
- **Optimistic run (2 bp per side):** 13 trades, win rate 15.38%, profit factor 17.28, total return 469.21%, max drawdown 28.20%, random-control percentile 78.5%, in-sample 307.26%, out-of-sample 39.77%.

## Cost comparison

Headline stays the published number. A rule that only works at 2 bp per side is not a good rule.

| Cost (fee per side) | Trades | Profit factor | Total return | Max drawdown | Random percentile | In-sample return | Out-of-sample return | Total fees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp + 1 tick (headline) | 13 | 16.39 | 466.04% | 28.48% | 78.5 | 306.16% | 39.36% | 329.55 |
| 2 bp + 1 tick (optimistic) | 13 | 17.28 | 469.21% | 28.20% | 78.5 | 307.26% | 39.77% | 132.22 |

- **Buy-and-hold benchmark (same window):** total return 36204.25%, max drawdown 81.83%, annualised 24.41%; strategy annualised return 6.63%.
- **Random-entry control (200 runs):** random median total return 209.18% (p05 -18.79% .. p95 1319.50%); actual result is at percentile 78.5 of random runs; random median win rate 46.15%.
- **Walk-forward 70/30:** in-sample (to 2018-11-26 00:00:00) 8 trades, return 306.16%, PF 21.37; out-of-sample 5 trades, return 39.36%, PF 11.48.
- **Year by year:** 2/27 positive years; best 2009 75.15%, worst 2003 -1.85%.
- **Blocked:** no — this spec is `status: ready`; every input is OHLCV-derived from stored repo data.

## Default interpretation

This result uses a **default interpretation** (`interpretation: default`). The claim leaves a rule detail open, so the named defaults below were applied. The result judges this default reading as much as the creator's claim.

| Default | Value |
| --- | --- |
| `default_stop` | signal_bar_extreme |
| `entry_timing` | next_open |
| `ma_periods` | 50, 200 |

## Plain-reading choices (where the claim leaves detail open)

- Context review 2026-12-30: field_source quote — params = ( ('short_period', 50), ('long_period', 200), )
- Stored code sets short_period 50 and long_period 200; long-only as coded (buy when short SMA is above long SMA and flat; sell to close when below).
- Same stored article and executable rule as ready 99f40652e5f09068; uses the same quoted MA periods and documented default stop/timing.
- Duplicate rule test: same source_url, asset, timeframe, side, blocks and defaults as already-ready 99f40652e5f09068; scorecard dedup treats one row as the counted test.
- Default interpretation: the example states no stop-loss; the documented signal-bar extreme stop is used.

## Data and bars

- Venue/asset: `yahoo` / `AAPL`; timeframe `1d`; side `long`; entry timing `next_open`.
- Source file: `data/daily/ticker=AAPL/part.parquet` (11603 source rows; None .. None).
- Close-only rule: OHLC blocks skip close-only rows (open==high==low==close); when pre-2000 close-only rows exist the OHLC window starts at 2000-01-01.
- Bars used: 6787; window: 2000-01-03T00:00:00+00:00 .. 2026-12-29T00:00:00+00:00 (end exclusive in spec; last bar + timeframe shown); first bar 1980-12-12T00:00:00+00:00; last bar 2026-12-28T00:00:00+00:00.
- Costs: fee 0.050% per side, adverse slippage 1.0 tick(s) of 0.01; sizing fixed risk 1.0% of equity, notional capped at 1.0x (no_leverage).
- Conservative intrabar rule: when both the stop and a target are touched in the same bar, the stop is assumed to hit first for all remaining size; a breakeven stop moved after a partial target is active from the next bar.
- Exposure counts bars touched by an open position (entry and exit bars included; a same-day daily trade counts as one bar). End-of-bar exposure (position still open at the bar close) is 18.14%.

## Main results

| Strategy | Trades | Wins | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Avg hold (bars) | Exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strategy (costs on) | 13 | 2 | 15.38% | 16.39 | 49.34 | -1.14 | 466.04% | 28.48% | 95.7 | 18.33% |
| Buy-and-hold benchmark | 1 | — | — | — | — | — | 36204.25% | 81.83% | 6787 | 100.0% |

Benchmark detail: bought at 0.95 on 2000-01-03 00:00:00, marked at 343.75 on 2026-12-29 00:00:00, fees 0.1821 on 1x initial equity; annualised 24.41%.
R-multiple note: median R -1.14, median win R 327.97, median loss R -1.21; average win/loss in account % 194.23% / -1.14%.
Expectancy in R can be dominated by very small stop distances (a tiny stop makes one trade's R huge), so read it together with median R and account-percentage win/loss numbers; all returns above are net of fees and slippage.

## Walk-forward (70/30 time split)

Split time: 2018-11-26T00:00:00+00:00 (70% in-sample / 30% out-of-sample by elapsed window time).

| Segment | Start | End | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| In-sample (70%) | 2000-01-03 00:00:00 | 2018-11-26 00:00:00 | 8 | 12.50% | 21.37 | 74.64 | -1.31 | 306.16% | 25.68% | 4447.89% |
| Out-of-sample (30%) | 2018-11-26 00:00:00 | 2026-12-29 00:00:00 | 5 | 20.00% | 11.48 | 8.85 | -1.12 | 39.36% | 13.83% | 688.52% |

## Year by year

Each year is simulated independently with fresh initial equity; an open position is closed at the year's last bar close. Benchmark is buy-and-hold over the same calendar-year bars.

| Year | Bars | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2000 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | -73.05% |
| 2001 | 248 | 1 | 0.00% | 0.00 | -1.42 | -1.42 | -1.42% | 1.42% | 38.14% |
| 2002 | 252 | 1 | 0.00% | 0.00 | -1.45 | -1.45 | -1.45% | 1.45% | -39.18% |
| 2003 | 252 | 1 | 0.00% | 0.00 | -1.85 | -1.85 | -1.85% | 1.85% | 39.36% |
| 2004 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 188.54% |
| 2005 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 119.03% |
| 2006 | 251 | 1 | 0.00% | 0.00 | -1.13 | -1.13 | -1.13% | 1.53% | 16.27% |
| 2007 | 251 | 0 | — | inf | — | — | 0.00% | 0.00% | 128.32% |
| 2008 | 253 | 1 | 0.00% | 0.00 | -1.41 | -1.41 | -0.85% | 0.85% | -57.44% |
| 2009 | 252 | 1 | 100.00% | inf | 132.68 | 132.68 | 75.15% | 8.72% | 144.08% |
| 2010 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 50.68% |
| 2011 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 24.07% |
| 2012 | 250 | 0 | — | inf | — | — | 0.00% | 0.00% | 29.72% |
| 2013 | 252 | 1 | 0.00% | 0.00 | -1.21 | -1.21 | -0.93% | 0.93% | 1.10% |
| 2014 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 38.81% |
| 2015 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | -5.67% |
| 2016 | 252 | 1 | 0.00% | 0.00 | -1.13 | -1.13 | -1.13% | 1.45% | 12.68% |
| 2017 | 251 | 0 | — | inf | — | — | 0.00% | 0.00% | 45.93% |
| 2018 | 251 | 0 | — | inf | — | — | 0.00% | 0.00% | -7.44% |
| 2019 | 252 | 1 | 0.00% | 0.00 | -1.60 | -1.60 | -0.88% | 1.30% | 89.37% |
| 2020 | 253 | 0 | — | inf | — | — | 0.00% | 0.00% | 78.99% |
| 2021 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 32.86% |
| 2022 | 251 | 1 | 0.00% | 0.00 | -1.12 | -1.12 | -0.98% | 0.98% | -27.03% |
| 2023 | 250 | 1 | 0.00% | 0.00 | -1.14 | -1.14 | -0.85% | 1.66% | 47.64% |
| 2024 | 252 | 1 | 0.00% | 0.00 | -1.10 | -1.10 | -1.10% | 1.10% | 33.68% |
| 2025 | 250 | 1 | 100.00% | inf | 15.93 | 15.93 | 14.51% | 5.32% | 9.10% |
| 2026 | 248 | 0 | — | inf | — | — | 0.00% | 0.00% | 26.14% |

## Random-entry control (200 runs)

Method: Random entry bars drawn uniformly in the same window, same side mix and same hold-time multiset as actual trades; fixed exit after matched hold; no stop/target; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order. Seed: 20261229. Positive random runs: 188/200.
Percentile = share of random runs at or below the actual result (higher means the actual entry timing beat more random runs).

| Metric | Actual | Random mean | Random median | Random p05 | Random p95 | Percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total return | 466.04% | 372.63% | 209.18% | -18.79% | 1319.50% | 78.5% |
| Win rate | 15.38% | 47.27% | 46.15% | 30.77% | 69.23% | 1.0% |
| Profit factor | 16.39 | 13.76 | 11.21 | 0.66 | 35.34 | 70.5% |
| Expectancy (R) | 49.34 | 34.15 | 22.46 | 1.36 | 123.78 | 83.5% |
| Max drawdown | 28.48% | 14.67% | 8.95% | 2.88% | 54.22% | 89.5% |

## Trades (13)

All fills include the spec's fees and adverse slippage; R is net PnL divided by initial stop risk in dollars (notional capped at 1x equity).

| # | Entry (UTC) | Exit (UTC) | Side | Entry | Stop | Exit | Exit reason | PnL % (headline) | R (headline) | PnL % (2 bp) | R (2 bp) | Hold (bars) |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2001-06-27 00:00:00 | 2001-06-27 00:00:00 | long | 0.44 | 0.41 | 0.40 | stop_loss | -1.423 | -1.42 | -1.413 | -1.41 | 1 |
| 2 | 2002-01-07 00:00:00 | 2002-01-07 00:00:00 | long | 0.43 | 0.41 | 0.40 | stop_loss | -1.452 | -1.45 | -1.441 | -1.44 | 1 |
| 3 | 2003-05-16 00:00:00 | 2003-05-16 00:00:00 | long | 0.34 | 0.33 | 0.32 | stop_loss | -1.851 | -1.85 | -1.834 | -1.83 | 1 |
| 4 | 2006-09-26 00:00:00 | 2006-10-03 00:00:00 | long | 2.73 | 2.63 | 2.62 | stop_loss | -1.130 | -1.13 | -1.113 | -1.11 | 6 |
| 5 | 2008-05-19 00:00:00 | 2008-05-19 00:00:00 | long | 6.72 | 6.68 | 6.67 | stop_loss | -0.854 | -1.41 | -0.795 | -1.31 | 1 |
| 6 | 2009-05-14 00:00:00 | 2012-12-07 00:00:00 | long | 4.29 | 4.26 | 19.03 | ma_cross_exit | 343.648 | 606.73 | 343.811 | 607.02 | 900 |
| 7 | 2013-09-13 00:00:00 | 2013-09-13 00:00:00 | long | 16.77 | 16.64 | 16.63 | stop_loss | -0.928 | -1.21 | -0.868 | -1.13 | 1 |
| 8 | 2016-09-06 00:00:00 | 2016-09-08 00:00:00 | long | 26.99 | 26.70 | 26.69 | stop_loss | -1.132 | -1.13 | -1.074 | -1.07 | 3 |
| 9 | 2019-05-08 00:00:00 | 2019-05-09 00:00:00 | long | 50.48 | 50.21 | 50.09 | stop_loss | -0.882 | -1.60 | -0.822 | -1.50 | 2 |
| 10 | 2022-09-29 00:00:00 | 2022-09-29 00:00:00 | long | 146.11 | 144.84 | 144.83 | stop_loss | -0.976 | -1.12 | -0.916 | -1.05 | 1 |
| 11 | 2023-03-24 00:00:00 | 2023-03-28 00:00:00 | long | 158.87 | 157.68 | 157.67 | stop_loss | -0.855 | -1.14 | -0.795 | -1.06 | 3 |
| 12 | 2024-06-14 00:00:00 | 2024-06-14 00:00:00 | long | 213.86 | 211.60 | 211.59 | stop_loss | -1.099 | -1.10 | -1.042 | -1.04 | 1 |
| 13 | 2025-09-16 00:00:00 | 2026-12-28 00:00:00 | long | 237.19 | 235.03 | 343.75 | end_of_data | 44.804 | 49.20 | 44.877 | 49.28 | 323 |

## Reproduce

```sh
uv run python scripts/backtest/run.py --spec specs/da08cc56fd3b8ff1.yaml
```
