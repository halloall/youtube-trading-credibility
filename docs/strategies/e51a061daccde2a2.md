# Backtest result: e51a061daccde2a2 — 西班牙交易员 David 连拿五届交易冠军，这个MACD三背离策略太强了，90天收益率 2200% 又破了世界杯交易赛纪录！！

Source claim: 投机实验室 (`e51a061daccde2a2`), video/source: https://www.youtube.com/watch?v=80Opy64nU8E.
Claim quote (truncated): "快线的低点却比上一个低点高 这是底背离 就要找做多的机会 没有 MACD 背离 RSI 和成交量再好看也不做 进入交易的第一步是先找位置 在日线和一小时图上标出支撑和阻力 价格到了这些地方 不提前挂限价单去接 要等背离出来才行 看背离和进场 用的周期可以小一些 纳指他是看三十秒图 也可以用一分钟和五分钟 第二步是定手数定仓位 MACD 背离了 先下一手 再看 RSI 和成交量 每多一样背离 就多下一手 一是 RSI 也背离 RSI 在零到一百之间 参数用十四 七十以上叫超买 三十以下叫超卖 二是看成交量的背离"

Spec: [specs/e51a061daccde2a2.yaml](../../specs/e51a061daccde2a2.yaml). Machine-readable results: [data/backtest/e51a061daccde2a2.json](../../data/backtest/e51a061daccde2a2.json).
Generated: 2026-12-30T07:56:09+00:00 by `scripts/backtest/run.py` on the repo's stored data. No market data was downloaded; all numbers come from the committed JSON.

## Verdict

- **Cost assumption:** headline = 5 bp per side commission/fee + 1 tick (0.01) adverse slippage per fill; optimistic = 2 bp per side commission/fee + the same 1 tick slippage (round-trip commission 4 bp).
- **Primary run (5 bp per side):** 45 trades, 12 wins, win rate 26.67%, profit factor 0.68, expectancy -0.29R, total return -9.38% at 1.0% risk per trade, max drawdown 16.38%, average hold 4.5 bars (107.7 h), exposure 2.89%.
- **Optimistic run (2 bp per side):** 45 trades, win rate 26.67%, profit factor 0.73, total return -7.82%, max drawdown 15.74%, random-control percentile 20.0%, in-sample -9.89%, out-of-sample 2.29%.

## Cost comparison

Headline stays the published number. A rule that only works at 2 bp per side is not a good rule.

| Cost (fee per side) | Trades | Profit factor | Total return | Max drawdown | Random percentile | In-sample return | Out-of-sample return | Total fees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp + 1 tick (headline) | 45 | 0.68 | -9.38% | 16.38% | 20.0 | -10.99% | 1.81% | 257.68 |
| 2 bp + 1 tick (optimistic) | 45 | 0.73 | -7.82% | 15.74% | 20.0 | -9.89% | 2.29% | 103.92 |

- **Buy-and-hold benchmark (same window):** total return 1226.48%, max drawdown 82.98%, annualised 9.74%; strategy annualised return -0.35%.
- **Random-entry control (200 runs):** random median total return -0.88% (p05 -21.23% .. p95 18.40%); actual result is at percentile 20.0 of random runs; random median win rate 51.11%.
- **Walk-forward 70/30:** in-sample (to 2018-08-27 00:00:00) 34 trades, return -10.99%, PF 0.55; out-of-sample 11 trades, return 1.81%, PF 1.30.
- **Year by year:** 10/28 positive years; best 2009 3.89%, worst 2001 -3.06%.
- **Blocked:** no — this spec is `status: ready`; every input is OHLCV-derived from stored repo data.

## Plain-reading choices (where the claim leaves detail open)

- Generated automatically from the top claim cluster representative.
- Cluster repeat_count: 9.
- MACD parameters were implicit; plain default 12/26/9 used in basis.
- RSI divergence mention ignored because it has no numeric threshold.
- MACD parameters were implicit; plain default 12/26/9 used in basis.
- MACD parameters were implicit; plain default 12/26/9 used in basis.
- RSI divergence mention ignored because it has no numeric threshold.
- MACD parameters were implicit; plain default 12/26/9 used in basis.
- Stop uses a price-level rule; plain default signal-bar extreme used in basis.
- Target uses a relative price level; plain default 2R target used in basis.

## Data and bars

- Venue/asset: `yahoo` / `QQQ`; timeframe `1d`; side `long`; entry timing `next_open`.
- Source file: `data/daily/ticker=QQQ/part.parquet` (6994 source rows; None .. None).
- Close-only rule: OHLC blocks skip close-only rows (open==high==low==close); when pre-2000 close-only rows exist the OHLC window starts at 2000-01-01.
- Bars used: 6994; window: 1999-03-10T00:00:00+00:00 .. 2026-12-29T00:00:00+00:00 (end exclusive in spec; last bar + timeframe shown); first bar 1999-03-10T00:00:00+00:00; last bar 2026-12-28T00:00:00+00:00.
- Costs: fee 0.050% per side, adverse slippage 1.0 tick(s) of 0.01; sizing fixed risk 1.0% of equity, notional capped at 1.0x (no_leverage).
- Conservative intrabar rule: when both the stop and a target are touched in the same bar, the stop is assumed to hit first for all remaining size; a breakeven stop moved after a partial target is active from the next bar.
- Exposure counts bars touched by an open position (entry and exit bars included; a same-day daily trade counts as one bar). End-of-bar exposure (position still open at the bar close) is 2.24%.

## Main results

| Strategy | Trades | Wins | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Avg hold (bars) | Exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strategy (costs on) | 45 | 12 | 26.67% | 0.68 | -0.29 | -1.06 | -9.38% | 16.38% | 4.5 | 2.89% |
| Buy-and-hold benchmark | 1 | — | — | — | — | — | 1226.48% | 82.98% | 6994 | 100.0% |

Benchmark detail: bought at 51.13 on 1999-03-10 00:00:00, marked at 678.66 on 2026-12-29 00:00:00, fees 0.0071 on 1x initial equity; annualised 9.74%.
R-multiple note: median R -1.06, median win R 1.95, median loss R -1.09; average win/loss in account % 1.89% / -0.98%.
Expectancy in R can be dominated by very small stop distances (a tiny stop makes one trade's R huge), so read it together with median R and account-percentage win/loss numbers; all returns above are net of fees and slippage.

## Walk-forward (70/30 time split)

Split time: 2018-08-27T00:00:00+00:00 (70% in-sample / 30% out-of-sample by elapsed window time).

| Segment | Start | End | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| In-sample (70%) | 1999-03-10 00:00:00 | 2018-08-27 00:00:00 | 34 | 23.53% | 0.55 | -0.37 | -1.06 | -10.99% | 16.38% | 256.61% |
| Out-of-sample (30%) | 2018-08-27 00:00:00 | 2026-12-29 00:00:00 | 11 | 36.36% | 1.30 | -0.05 | -1.07 | 1.81% | 5.15% | 269.79% |

## Year by year

Each year is simulated independently with fresh initial equity; an open position is closed at the year's last bar close. Benchmark is buy-and-hold over the same calendar-year bars.

| Year | Bars | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1999 | 207 | 1 | 0.00% | 0.00 | -1.08 | -1.08 | -1.08% | 1.08% | 78.53% |
| 2000 | 252 | 2 | 50.00% | 1.98 | 0.41 | 0.41 | 0.96% | 0.97% | -39.41% |
| 2001 | 248 | 3 | 0.00% | 0.00 | -1.03 | -1.03 | -3.06% | 4.03% | -33.67% |
| 2002 | 252 | 6 | 16.67% | 0.40 | -0.61 | -1.07 | -2.86% | 3.67% | -38.53% |
| 2003 | 252 | 2 | 0.00% | 0.00 | -1.15 | -1.15 | -1.88% | 1.88% | 47.27% |
| 2004 | 252 | 5 | 20.00% | 0.58 | -0.45 | -1.06 | -1.60% | 2.67% | 8.73% |
| 2005 | 252 | 2 | 0.00% | 0.00 | -1.11 | -1.11 | -2.20% | 2.20% | 0.65% |
| 2006 | 251 | 3 | 0.00% | 0.00 | -1.10 | -1.09 | -2.99% | 3.32% | 6.02% |
| 2007 | 251 | 0 | — | inf | — | — | 0.00% | 0.00% | 17.70% |
| 2008 | 253 | 2 | 0.00% | 0.00 | -1.05 | -1.05 | -2.08% | 2.08% | -42.10% |
| 2009 | 252 | 2 | 100.00% | inf | 1.93 | 1.93 | 3.89% | 0.00% | 53.57% |
| 2010 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 17.39% |
| 2011 | 252 | 1 | 100.00% | inf | 1.90 | 1.90 | 1.90% | 0.98% | 1.43% |
| 2012 | 250 | 1 | 0.00% | 0.00 | -1.12 | -1.12 | -1.08% | 1.92% | 14.30% |
| 2013 | 252 | 1 | 100.00% | inf | 1.82 | 1.82 | 1.47% | 0.18% | 31.66% |
| 2014 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 17.80% |
| 2015 | 252 | 1 | 0.00% | 0.00 | -1.15 | -1.15 | -1.15% | 1.15% | 7.68% |
| 2016 | 252 | 1 | 0.00% | 0.00 | -1.07 | -1.07 | -1.07% | 1.48% | 8.13% |
| 2017 | 251 | 1 | 100.00% | inf | 2.23 | 2.23 | 1.54% | 0.33% | 30.46% |
| 2018 | 251 | 0 | — | inf | — | — | 0.00% | 0.00% | -1.58% |
| 2019 | 252 | 1 | 100.00% | inf | 1.94 | 1.94 | 1.94% | 0.50% | 40.67% |
| 2020 | 253 | 2 | 50.00% | 1.92 | 0.50 | 0.50 | 0.97% | 2.02% | 46.20% |
| 2021 | 252 | 1 | 100.00% | inf | 0.51 | 0.51 | 0.51% | 0.94% | 26.14% |
| 2022 | 251 | 3 | 0.00% | 0.00 | -1.14 | -1.10 | -2.71% | 2.71% | -33.36% |
| 2023 | 250 | 2 | 50.00% | 7.60 | 0.11 | 0.11 | 1.67% | 0.25% | 52.30% |
| 2024 | 252 | 0 | — | inf | — | — | 0.00% | 0.00% | 25.85% |
| 2025 | 250 | 1 | 100.00% | inf | 1.94 | 1.94 | 1.94% | 0.74% | 19.33% |
| 2026 | 248 | 1 | 0.00% | 0.00 | -1.14 | -1.14 | -0.85% | 0.85% | 9.34% |

## Random-entry control (200 runs)

Method: Random entry bars drawn uniformly in the same window, same side mix and same hold-time multiset as actual trades; fixed exit after matched hold; no stop/target; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order. Seed: 20261229. Positive random runs: 92/200.
Percentile = share of random runs at or below the actual result (higher means the actual entry timing beat more random runs).

| Metric | Actual | Random mean | Random median | Random p05 | Random p95 | Percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total return | -9.38% | -0.07% | -0.88% | -21.23% | 18.40% | 20.0% |
| Win rate | 26.67% | 51.44% | 51.11% | 37.78% | 64.44% | 0.5% |
| Profit factor | 0.68 | 1.13 | 0.96 | 0.35 | 2.09 | 22.0% |
| Expectancy (R) | -0.29 | -0.04 | -0.06 | -0.74 | 0.61 | 20.0% |
| Max drawdown | 16.38% | 10.74% | 9.59% | 3.84% | 23.58% | 85.5% |

## Trades (45)

All fills include the spec's fees and adverse slippage; R is net PnL divided by initial stop risk in dollars (notional capped at 1x equity).

| # | Entry (UTC) | Exit (UTC) | Side | Entry | Stop | Exit | Exit reason | PnL % (headline) | R (headline) | PnL % (2 bp) | R (2 bp) | Hold (bars) |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1999-08-04 00:00:00 | 1999-08-04 00:00:00 | long | 56.08 | 55.25 | 55.24 | stop_loss | -1.079 | -1.08 | -1.039 | -1.04 | 1 |
| 2 | 2000-08-15 00:00:00 | 2000-08-24 00:00:00 | long | 92.76 | 90.20 | 97.83 | target_1 | 1.947 | 1.95 | 1.969 | 1.97 | 8 |
| 3 | 2000-09-26 00:00:00 | 2000-09-26 00:00:00 | long | 90.78 | 90.00 | 89.99 | stop_loss | -0.965 | -1.13 | -0.905 | -1.06 | 1 |
| 4 | 2001-03-05 00:00:00 | 2001-03-09 00:00:00 | long | 47.51 | 45.65 | 45.64 | stop_loss | -1.030 | -1.03 | -1.015 | -1.02 | 5 |
| 5 | 2001-03-15 00:00:00 | 2001-03-15 00:00:00 | long | 45.21 | 42.31 | 42.30 | stop_loss | -1.019 | -1.02 | -1.009 | -1.01 | 1 |
| 6 | 2001-03-23 00:00:00 | 2001-03-29 00:00:00 | long | 43.56 | 39.49 | 39.37 | stop_loss | -1.040 | -1.04 | -1.034 | -1.03 | 5 |
| 7 | 2002-02-27 00:00:00 | 2002-02-27 00:00:00 | long | 35.40 | 34.37 | 34.36 | stop_loss | -1.044 | -1.04 | -1.023 | -1.02 | 1 |
| 8 | 2002-07-08 00:00:00 | 2002-07-09 00:00:00 | long | 26.21 | 25.05 | 25.04 | stop_loss | -1.031 | -1.03 | -1.017 | -1.02 | 2 |
| 9 | 2002-09-27 00:00:00 | 2002-09-27 00:00:00 | long | 21.56 | 21.37 | 21.36 | stop_loss | -1.027 | -1.17 | -0.967 | -1.10 | 1 |
| 10 | 2002-10-03 00:00:00 | 2002-10-03 00:00:00 | long | 21.07 | 20.97 | 20.96 | stop_loss | -0.622 | -1.31 | -0.562 | -1.18 | 1 |
| 11 | 2002-10-11 00:00:00 | 2002-10-24 00:00:00 | long | 21.56 | 19.91 | 24.82 | target_1 | 1.962 | 1.96 | 1.970 | 1.97 | 10 |
| 12 | 2002-12-24 00:00:00 | 2002-12-27 00:00:00 | long | 25.51 | 25.13 | 25.12 | stop_loss | -1.093 | -1.09 | -1.053 | -1.05 | 3 |
| 13 | 2003-01-06 00:00:00 | 2003-01-06 00:00:00 | long | 25.72 | 25.28 | 25.27 | stop_loss | -1.081 | -1.08 | -1.046 | -1.05 | 1 |
| 14 | 2003-02-12 00:00:00 | 2003-02-12 00:00:00 | long | 24.08 | 23.92 | 23.91 | stop_loss | -0.806 | -1.21 | -0.746 | -1.12 | 1 |
| 15 | 2004-02-27 00:00:00 | 2004-02-27 00:00:00 | long | 36.77 | 36.31 | 36.30 | stop_loss | -1.101 | -1.10 | -1.054 | -1.05 | 1 |
| 16 | 2004-03-26 00:00:00 | 2004-04-02 00:00:00 | long | 35.31 | 34.62 | 36.88 | target_1 | 2.223 | 2.22 | 2.254 | 2.25 | 6 |
| 17 | 2004-05-13 00:00:00 | 2004-05-17 00:00:00 | long | 35.07 | 34.27 | 34.26 | stop_loss | -1.056 | -1.06 | -1.030 | -1.03 | 3 |
| 18 | 2004-05-20 00:00:00 | 2004-05-20 00:00:00 | long | 34.79 | 34.63 | 34.62 | stop_loss | -0.588 | -1.28 | -0.529 | -1.15 | 1 |
| 19 | 2004-07-29 00:00:00 | 2004-08-05 00:00:00 | long | 34.72 | 33.81 | 33.80 | stop_loss | -1.049 | -1.05 | -1.026 | -1.03 | 6 |
| 20 | 2005-01-19 00:00:00 | 2005-01-19 00:00:00 | long | 38.74 | 38.22 | 38.21 | stop_loss | -1.093 | -1.09 | -1.049 | -1.05 | 1 |
| 21 | 2005-04-01 00:00:00 | 2005-04-01 00:00:00 | long | 36.83 | 36.44 | 36.43 | stop_loss | -1.120 | -1.12 | -1.063 | -1.06 | 1 |
| 22 | 2006-02-16 00:00:00 | 2006-02-21 00:00:00 | long | 41.32 | 40.73 | 40.72 | stop_loss | -1.086 | -1.09 | -1.045 | -1.04 | 3 |
| 23 | 2006-06-02 00:00:00 | 2006-06-05 00:00:00 | long | 39.97 | 38.84 | 38.83 | stop_loss | -1.044 | -1.04 | -1.023 | -1.02 | 2 |
| 24 | 2006-07-26 00:00:00 | 2006-07-26 00:00:00 | long | 36.52 | 36.24 | 36.23 | stop_loss | -0.894 | -1.17 | -0.834 | -1.09 | 1 |
| 25 | 2008-07-17 00:00:00 | 2008-07-22 00:00:00 | long | 45.62 | 43.92 | 43.91 | stop_loss | -1.032 | -1.03 | -1.016 | -1.02 | 4 |
| 26 | 2008-10-20 00:00:00 | 2008-10-22 00:00:00 | long | 32.77 | 31.41 | 31.36 | stop_loss | -1.060 | -1.06 | -1.046 | -1.05 | 3 |
| 27 | 2009-03-12 00:00:00 | 2009-03-12 00:00:00 | long | 27.74 | 27.26 | 28.66 | target_1 | 1.858 | 1.86 | 1.893 | 1.89 | 1 |
| 28 | 2009-07-14 00:00:00 | 2009-07-20 00:00:00 | long | 35.56 | 34.48 | 37.75 | target_1 | 1.994 | 1.99 | 2.014 | 2.01 | 5 |
| 29 | 2011-06-22 00:00:00 | 2011-06-30 00:00:00 | long | 55.01 | 54.03 | 56.93 | target_1 | 1.902 | 1.90 | 1.936 | 1.94 | 7 |
| 30 | 2012-10-31 00:00:00 | 2012-11-07 00:00:00 | long | 65.28 | 64.65 | 64.64 | stop_loss | -1.080 | -1.12 | -1.020 | -1.06 | 6 |
| 31 | 2013-11-25 00:00:00 | 2013-11-29 00:00:00 | long | 84.30 | 83.62 | 85.62 | target_1 | 1.465 | 1.82 | 1.526 | 1.89 | 4 |
| 32 | 2015-12-17 00:00:00 | 2015-12-18 00:00:00 | long | 114.49 | 111.89 | 111.62 | stop_loss | -1.147 | -1.15 | -1.121 | -1.12 | 2 |
| 33 | 2016-02-01 00:00:00 | 2016-02-02 00:00:00 | long | 103.64 | 101.94 | 101.93 | stop_loss | -1.066 | -1.07 | -1.030 | -1.03 | 2 |
| 34 | 2017-04-19 00:00:00 | 2017-04-24 00:00:00 | long | 131.86 | 130.95 | 134.02 | target_1 | 1.537 | 2.23 | 1.598 | 2.32 | 4 |
| 35 | 2019-10-11 00:00:00 | 2019-11-01 00:00:00 | long | 190.84 | 187.12 | 198.24 | target_1 | 1.937 | 1.94 | 1.968 | 1.97 | 16 |
| 36 | 2020-09-23 00:00:00 | 2020-09-23 00:00:00 | long | 272.16 | 266.54 | 266.53 | stop_loss | -1.050 | -1.05 | -1.021 | -1.02 | 1 |
| 37 | 2020-09-28 00:00:00 | 2020-12-01 00:00:00 | long | 276.59 | 264.30 | 301.96 | target_1 | 2.041 | 2.04 | 2.055 | 2.05 | 46 |
| 38 | 2021-12-23 00:00:00 | 2022-01-05 00:00:00 | long | 394.32 | 388.23 | 388.22 | stop_loss | -1.066 | -1.07 | -1.027 | -1.03 | 9 |
| 39 | 2022-05-04 00:00:00 | 2022-05-04 00:00:00 | long | 319.32 | 315.98 | 315.97 | stop_loss | -1.098 | -1.10 | -1.041 | -1.04 | 1 |
| 40 | 2022-09-21 00:00:00 | 2022-09-21 00:00:00 | long | 289.60 | 286.38 | 286.37 | stop_loss | -1.093 | -1.09 | -1.039 | -1.04 | 1 |
| 41 | 2022-10-19 00:00:00 | 2022-10-19 00:00:00 | long | 269.94 | 268.74 | 268.73 | stop_loss | -0.548 | -1.23 | -0.488 | -1.10 | 1 |
| 42 | 2023-03-16 00:00:00 | 2023-03-17 00:00:00 | long | 298.01 | 293.24 | 307.51 | target_1 | 1.928 | 1.93 | 1.966 | 1.97 | 2 |
| 43 | 2023-10-06 00:00:00 | 2023-10-06 00:00:00 | long | 355.66 | 355.14 | 355.13 | stop_loss | -0.249 | -1.70 | -0.189 | -1.29 | 1 |
| 44 | 2025-09-05 00:00:00 | 2025-10-01 00:00:00 | long | 580.50 | 569.03 | 603.40 | target_1 | 1.945 | 1.94 | 1.976 | 1.98 | 19 |
| 45 | 2026-02-26 00:00:00 | 2026-02-26 00:00:00 | long | 615.60 | 611.00 | 610.99 | stop_loss | -0.848 | -1.14 | -0.789 | -1.06 | 1 |

## Reproduce

```sh
uv run python scripts/backtest/run.py --spec specs/e51a061daccde2a2.yaml
```
