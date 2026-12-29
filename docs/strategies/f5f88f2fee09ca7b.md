# Backtest result: f5f88f2fee09ca7b — The ONLY INDICATOR That Predicts Every Mega Move (Most Traders Use It Wrong)

Source claim: The Rumers (`f5f88f2fee09ca7b`), video/source: https://www.youtube.com/watch?v=hMURCHLnZVE.
Claim quote (truncated): "So my second criteria is filled. Now I want to wait for one green candlestick first. As soon as I have a green candlestick and the price goes above the high of that green candlestick, aka my pitchfork, I'm going to be entering a trade on the long side. So, I'm looking to buy. So, now I have one first green candlestick."

Spec: [specs/f5f88f2fee09ca7b.yaml](../../specs/f5f88f2fee09ca7b.yaml). Machine-readable results: [data/backtest/f5f88f2fee09ca7b.json](../../data/backtest/f5f88f2fee09ca7b.json).
Generated: 2026-12-29T19:29:09+00:00 by `scripts/backtest/run.py` on the repo's stored data. No market data was downloaded; all numbers come from the committed JSON.

## Verdict

- **Primary run:** 131 trades, 44 wins, win rate 33.59%, profit factor 0.66, expectancy -0.50R, total return -15.88% at 1.0% risk per trade, max drawdown 20.03%, average hold 3.8 bars (3.8 h), exposure 24.15%.
- **Buy-and-hold benchmark (same window):** total return 7.57%, max drawdown 19.96%, annualised 6.45%; strategy annualised return -13.77%.
- **Random-entry control (200 runs):** random median total return -11.11% (p05 -26.50% .. p95 1.47%); actual result is at percentile 32.0 of random runs; random median win rate 41.22%.
- **Walk-forward 70/30:** in-sample (to 2026-08-24 13:00:00) 93 trades, return -12.07%, PF 0.63; out-of-sample 38 trades, return -3.85%, PF 0.75.
- **Year by year:** 0/2 positive years; best 2025 -2.78%, worst 2026 -13.48%.
- **Blocked:** no — this spec is `status: ready`; every input is OHLCV-derived from stored repo data.

## Default interpretation

This result uses a **default interpretation** (`interpretation: default`). The claim leaves a rule detail open, so the named defaults below were applied. The result judges this default reading as much as the creator's claim.

| Default | Value |
| --- | --- |
| `asset` | QQQ |
| `swing_pivot_length` | 3 |
| `target_lookback` | 20 |

## Plain-reading choices (where the claim leaves detail open)

- Default interpretation: the claim names no asset; QQQ is The Rumers usual asset and 1h is the spec timeframe, resampled from stored QQQ 5m bars.
- Previous resistance target uses a 20-bar lookback and 3-bar swing pivots.

## Data and bars

- Venue/asset: `nasdaq_intraday` / `QQQ`; timeframe `1h`; side `long`; entry timing `next_open`.
- Source file: `data/intraday/interval=5m/symbol=QQQ/part.parquet` (22712 source rows; 2025-10-28T13:30:00+00:00 .. 2026-12-28T20:55:00+00:00).
- Resampling: UTC epoch, left-labelled, left-closed; open=first, high=max, low=min, close=last, volume=sum; partial buckets kept, no bars fabricated.
- Bars used: 2041; window: 2025-10-28T13:00:00+00:00 .. 2026-12-28T21:00:00+00:00 (end exclusive in spec; last bar + timeframe shown); first bar 2025-10-28T13:00:00+00:00; last bar 2026-12-28T20:00:00+00:00.
- Partial buckets kept: 295 (exchange gaps and/or the unfinished final bucket; no bars fabricated).
- Costs: fee 0.050% per side, adverse slippage 1.0 tick(s) of 0.01; sizing fixed risk 1.0% of equity, notional capped at 1.0x (no_leverage).
- Conservative intrabar rule: when both the stop and a target are touched in the same bar, the stop is assumed to hit first for all remaining size; a breakeven stop moved after a partial target is active from the next bar.
- Exposure counts bars touched by an open position (entry and exit bars included; a same-day daily trade counts as one bar). End-of-bar exposure (position still open at the bar close) is 17.74%.

## Main results

| Strategy | Trades | Wins | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Avg hold (bars) | Exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strategy (costs on) | 131 | 44 | 33.59% | 0.66 | -0.50 | -1.16 | -15.88% | 20.03% | 3.8 | 24.15% |
| Buy-and-hold benchmark | 1 | — | — | — | — | — | 7.57% | 19.96% | 2041 | 100.0% |

Benchmark detail: bought at 630.33 on 2025-10-28 13:00:00, marked at 678.69 on 2026-12-28 21:00:00, fees 0.0010 on 1x initial equity; annualised 6.45%.
R-multiple note: median R -1.16, median win R 0.93, median loss R -1.33; average win/loss in account % 0.77% / -0.58%.
Expectancy in R can be dominated by very small stop distances (a tiny stop makes one trade's R huge), so read it together with median R and account-percentage win/loss numbers; all returns above are net of fees and slippage.

## Walk-forward (70/30 time split)

Split time: 2026-08-24T13:00:00+00:00 (70% in-sample / 30% out-of-sample by elapsed window time).

| Segment | Start | End | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| In-sample (70%) | 2025-10-28 13:00:00 | 2026-08-24 13:00:00 | 93 | 34.41% | 0.63 | -0.54 | -1.15 | -12.07% | 13.38% | 13.05% |
| Out-of-sample (30%) | 2026-08-24 13:00:00 | 2026-12-28 21:00:00 | 38 | 31.58% | 0.75 | -0.37 | -1.13 | -3.85% | 8.33% | -4.46% |

## Year by year

Each year is simulated independently with fresh initial equity; an open position is closed at the year's last bar close. Benchmark is buy-and-hold over the same calendar-year bars.

| Year | Bars | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025 | 311 | 20 | 20.00% | 0.62 | -0.70 | -1.23 | -2.78% | 4.31% | -2.65% |
| 2026 | 1730 | 111 | 36.04% | 0.67 | -0.47 | -1.13 | -13.48% | 17.02% | 9.35% |

## Random-entry control (200 runs)

Method: Random entry bars drawn uniformly in the same window, same side mix and same hold-time multiset as actual trades; fixed exit after matched hold; no stop/target; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order. Seed: 20261229. Positive random runs: 16/200.
Percentile = share of random runs at or below the actual result (higher means the actual entry timing beat more random runs).

| Metric | Actual | Random mean | Random median | Random p05 | Random p95 | Percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total return | -15.88% | -11.87% | -11.11% | -26.50% | 1.47% | 32.0% |
| Win rate | 33.59% | 41.79% | 41.22% | 34.35% | 49.66% | 4.5% |
| Profit factor | 0.66 | 0.73 | 0.73 | 0.45 | 1.04 | 38.0% |
| Expectancy (R) | -0.50 | -0.35 | -0.35 | -0.84 | 0.06 | 29.0% |
| Max drawdown | 20.03% | 17.13% | 16.18% | 8.62% | 29.20% | 73.0% |

## Trades (131)

All fills include the spec's fees and adverse slippage; R is net PnL divided by initial stop risk in dollars (notional capped at 1x equity).

| # | Entry (UTC) | Exit (UTC) | Side | Entry | Stop | Exit | Exit reason | PnL % | R | Hold (bars) |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| 1 | 2025-11-03 18:00:00 | 2025-11-03 19:00:00 | long | 633.08 | 631.47 | 631.46 | stop_loss | -0.355 | -1.40 | 2 |
| 2 | 2025-11-05 16:00:00 | 2025-11-06 14:00:00 | long | 622.83 | 620.34 | 620.33 | stop_loss | -0.501 | -1.25 | 6 |
| 3 | 2025-11-07 19:00:00 | 2025-11-10 14:00:00 | long | 603.89 | 601.45 | 618.88 | target_1 | 2.381 | 5.88 | 3 |
| 4 | 2025-11-10 15:00:00 | 2025-11-10 15:00:00 | long | 621.29 | 618.61 | 618.60 | stop_loss | -0.533 | -1.24 | 1 |
| 5 | 2025-11-10 20:00:00 | 2025-11-11 14:00:00 | long | 622.91 | 621.44 | 620.56 | stop_loss | -0.477 | -2.02 | 2 |
| 6 | 2025-11-11 19:00:00 | 2025-11-12 14:00:00 | long | 622.60 | 620.61 | 620.60 | stop_loss | -0.422 | -1.32 | 3 |
| 7 | 2025-11-14 16:00:00 | 2025-11-17 19:00:00 | long | 609.74 | 602.93 | 602.92 | stop_loss | -1.091 | -1.09 | 11 |
| 8 | 2025-11-18 18:00:00 | 2025-11-20 14:00:00 | long | 600.42 | 594.10 | 612.47 | target_1 | 1.808 | 1.81 | 11 |
| 9 | 2025-11-24 16:00:00 | 2025-11-25 14:00:00 | long | 601.49 | 598.69 | 598.68 | stop_loss | -0.568 | -1.22 | 6 |
| 10 | 2025-11-25 18:00:00 | 2025-11-25 18:00:00 | long | 606.65 | 604.40 | 606.67 | target_1 | -0.097 | -0.26 | 1 |
| 11 | 2025-12-01 17:00:00 | 2025-12-01 17:00:00 | long | 618.00 | 615.28 | 619.31 | target_1 | 0.112 | 0.25 | 1 |
| 12 | 2025-12-02 20:00:00 | 2025-12-03 14:00:00 | long | 622.89 | 621.20 | 619.59 | stop_loss | -0.630 | -2.32 | 2 |
| 13 | 2025-12-03 16:00:00 | 2025-12-03 19:00:00 | long | 621.27 | 619.38 | 623.74 | target_1 | 0.297 | 0.98 | 4 |
| 14 | 2025-12-04 17:00:00 | 2025-12-04 19:00:00 | long | 623.24 | 619.96 | 619.95 | stop_loss | -0.628 | -1.19 | 3 |
| 15 | 2025-12-09 17:00:00 | 2025-12-10 14:00:00 | long | 625.24 | 624.27 | 623.83 | stop_loss | -0.325 | -2.10 | 5 |
| 16 | 2025-12-10 18:00:00 | 2025-12-10 18:00:00 | long | 624.27 | 623.08 | 623.07 | stop_loss | -0.292 | -1.53 | 1 |
| 17 | 2025-12-11 20:00:00 | 2025-12-12 14:00:00 | long | 624.99 | 623.68 | 621.86 | stop_loss | -0.601 | -2.88 | 2 |
| 18 | 2025-12-17 14:00:00 | 2025-12-17 14:00:00 | long | 613.10 | 610.26 | 610.25 | stop_loss | -0.565 | -1.22 | 1 |
| 19 | 2025-12-22 18:00:00 | 2025-12-22 18:00:00 | long | 619.95 | 619.13 | 619.12 | stop_loss | -0.234 | -1.77 | 1 |
| 20 | 2025-12-23 17:00:00 | 2025-12-23 19:00:00 | long | 621.25 | 620.14 | 621.64 | target_1 | -0.037 | -0.21 | 3 |
| 21 | 2026-01-06 15:00:00 | 2026-01-06 18:00:00 | long | 621.97 | 618.55 | 622.84 | target_1 | 0.040 | 0.07 | 4 |
| 22 | 2026-01-09 14:00:00 | 2026-01-09 15:00:00 | long | 620.26 | 619.09 | 619.08 | stop_loss | -0.291 | -1.54 | 2 |
| 23 | 2026-01-09 16:00:00 | 2026-01-12 18:00:00 | long | 623.81 | 619.06 | 627.93 | target_1 | 0.560 | 0.74 | 10 |
| 24 | 2026-01-12 19:00:00 | 2026-01-12 19:00:00 | long | 627.83 | 627.51 | 627.50 | stop_loss | -0.153 | -2.99 | 1 |
| 25 | 2026-01-15 15:00:00 | 2026-01-15 15:00:00 | long | 625.17 | 624.66 | 624.65 | stop_loss | -0.182 | -2.26 | 1 |
| 26 | 2026-01-23 15:00:00 | 2026-01-23 15:00:00 | long | 621.09 | 618.65 | 622.23 | target_1 | 0.083 | 0.21 | 1 |
| 27 | 2026-01-28 19:00:00 | 2026-01-28 19:00:00 | long | 633.47 | 632.33 | 632.32 | stop_loss | -0.281 | -1.56 | 1 |
| 28 | 2026-01-29 18:00:00 | 2026-01-30 17:00:00 | long | 623.73 | 622.47 | 622.46 | stop_loss | -0.304 | -1.50 | 7 |
| 29 | 2026-02-02 15:00:00 | 2026-02-03 14:00:00 | long | 623.71 | 618.66 | 629.97 | target_1 | 0.903 | 1.12 | 7 |
| 30 | 2026-02-04 14:00:00 | 2026-02-04 14:00:00 | long | 615.03 | 612.21 | 612.20 | stop_loss | -0.560 | -1.22 | 1 |
| 31 | 2026-02-04 20:00:00 | 2026-02-05 14:00:00 | long | 608.32 | 602.44 | 600.20 | stop_loss | -1.434 | -1.48 | 2 |
| 32 | 2026-02-13 18:00:00 | 2026-02-13 19:00:00 | long | 605.13 | 603.78 | 603.77 | stop_loss | -0.325 | -1.46 | 2 |
| 33 | 2026-02-17 17:00:00 | 2026-02-18 15:00:00 | long | 600.82 | 596.80 | 606.47 | target_1 | 0.840 | 1.26 | 6 |
| 34 | 2026-02-19 16:00:00 | 2026-02-19 16:00:00 | long | 604.98 | 603.14 | 603.13 | stop_loss | -0.406 | -1.33 | 1 |
| 35 | 2026-02-20 15:00:00 | 2026-02-20 15:00:00 | long | 604.58 | 599.23 | 609.76 | target_1 | 0.757 | 0.85 | 1 |
| 36 | 2026-02-24 15:00:00 | 2026-02-25 14:00:00 | long | 604.09 | 599.73 | 611.06 | target_1 | 1.053 | 1.46 | 7 |
| 37 | 2026-02-26 20:00:00 | 2026-02-27 14:00:00 | long | 608.79 | 607.01 | 602.97 | stop_loss | -1.056 | -3.61 | 2 |
| 38 | 2026-02-27 16:00:00 | 2026-03-02 14:00:00 | long | 607.09 | 604.23 | 598.85 | stop_loss | -1.457 | -3.09 | 6 |
| 39 | 2026-03-02 16:00:00 | 2026-03-02 16:00:00 | long | 605.69 | 602.77 | 608.31 | target_1 | 0.332 | 0.69 | 1 |
| 40 | 2026-03-02 17:00:00 | 2026-03-02 17:00:00 | long | 608.32 | 603.95 | 608.31 | target_1 | -0.102 | -0.14 | 1 |
| 41 | 2026-03-02 18:00:00 | 2026-03-02 18:00:00 | long | 609.11 | 607.70 | 607.69 | stop_loss | -0.332 | -1.44 | 1 |
| 42 | 2026-03-06 16:00:00 | 2026-03-06 20:00:00 | long | 604.51 | 599.84 | 599.83 | stop_loss | -0.874 | -1.13 | 5 |
| 43 | 2026-03-09 16:00:00 | 2026-03-09 19:00:00 | long | 599.32 | 597.03 | 605.99 | target_1 | 1.012 | 2.65 | 4 |
| 44 | 2026-03-17 18:00:00 | 2026-03-17 18:00:00 | long | 603.98 | 603.05 | 603.04 | stop_loss | -0.256 | -1.66 | 1 |
| 45 | 2026-03-23 14:00:00 | 2026-03-23 15:00:00 | long | 592.99 | 589.00 | 588.99 | stop_loss | -0.774 | -1.15 | 2 |
| 46 | 2026-03-23 19:00:00 | 2026-03-23 19:00:00 | long | 590.98 | 588.62 | 588.61 | stop_loss | -0.501 | -1.25 | 1 |
| 47 | 2026-04-02 15:00:00 | 2026-04-06 13:00:00 | long | 583.83 | 576.23 | 587.73 | target_1 | 0.436 | 0.44 | 6 |
| 48 | 2026-04-07 17:00:00 | 2026-04-07 17:00:00 | long | 584.69 | 582.36 | 586.04 | target_1 | 0.131 | 0.33 | 1 |
| 49 | 2026-04-08 17:00:00 | 2026-04-08 18:00:00 | long | 607.36 | 605.40 | 605.39 | stop_loss | -0.424 | -1.31 | 2 |
| 50 | 2026-04-09 16:00:00 | 2026-04-09 16:00:00 | long | 608.58 | 604.38 | 609.89 | target_1 | 0.115 | 0.17 | 1 |
| 51 | 2026-04-13 14:00:00 | 2026-04-13 16:00:00 | long | 611.70 | 608.11 | 613.67 | target_1 | 0.222 | 0.38 | 3 |
| 52 | 2026-04-14 16:00:00 | 2026-04-14 16:00:00 | long | 625.44 | 622.76 | 626.73 | target_1 | 0.106 | 0.25 | 1 |
| 53 | 2026-04-14 17:00:00 | 2026-04-14 17:00:00 | long | 626.39 | 625.38 | 626.73 | target_1 | -0.045 | -0.28 | 1 |
| 54 | 2026-04-20 18:00:00 | 2026-04-21 14:00:00 | long | 645.91 | 644.75 | 649.99 | target_1 | 0.531 | 2.96 | 4 |
| 55 | 2026-04-27 18:00:00 | 2026-04-28 13:00:00 | long | 663.85 | 662.65 | 657.45 | stop_loss | -1.064 | -5.88 | 3 |
| 56 | 2026-04-28 18:00:00 | 2026-04-30 13:00:00 | long | 657.01 | 654.72 | 665.35 | target_1 | 1.169 | 3.35 | 10 |
| 57 | 2026-04-30 16:00:00 | 2026-04-30 17:00:00 | long | 663.00 | 661.65 | 664.41 | target_1 | 0.112 | 0.55 | 2 |
| 58 | 2026-05-12 19:00:00 | 2026-05-13 17:00:00 | long | 701.90 | 700.85 | 714.58 | target_1 | 1.706 | 11.40 | 6 |
| 59 | 2026-05-15 18:00:00 | 2026-05-15 19:00:00 | long | 714.24 | 710.92 | 710.91 | stop_loss | -0.566 | -1.22 | 2 |
| 60 | 2026-05-19 17:00:00 | 2026-05-19 17:00:00 | long | 703.96 | 698.41 | 706.09 | target_1 | 0.202 | 0.26 | 1 |
| 61 | 2026-05-19 18:00:00 | 2026-05-19 18:00:00 | long | 705.20 | 703.66 | 703.65 | stop_loss | -0.320 | -1.46 | 1 |
| 62 | 2026-05-20 15:00:00 | 2026-05-21 17:00:00 | long | 709.85 | 703.76 | 715.12 | target_1 | 0.643 | 0.75 | 10 |
| 63 | 2026-05-27 13:00:00 | 2026-05-27 13:00:00 | long | 732.97 | 728.45 | 728.44 | stop_loss | -0.718 | -1.16 | 1 |
| 64 | 2026-05-28 16:00:00 | 2026-05-29 13:00:00 | long | 734.75 | 733.22 | 738.99 | target_1 | 0.477 | 2.29 | 5 |
| 65 | 2026-06-01 13:00:00 | 2026-06-01 13:00:00 | long | 737.06 | 736.31 | 736.30 | stop_loss | -0.203 | -2.00 | 1 |
| 66 | 2026-06-01 16:00:00 | 2026-06-01 16:00:00 | long | 741.02 | 738.93 | 741.62 | target_1 | -0.019 | -0.07 | 1 |
| 67 | 2026-06-02 15:00:00 | 2026-06-02 15:00:00 | long | 744.57 | 741.99 | 745.64 | target_1 | 0.044 | 0.13 | 1 |
| 68 | 2026-06-03 18:00:00 | 2026-06-03 19:00:00 | long | 744.64 | 741.55 | 745.64 | target_1 | 0.034 | 0.08 | 2 |
| 69 | 2026-06-04 16:00:00 | 2026-06-05 13:00:00 | long | 738.97 | 737.48 | 730.05 | stop_loss | -1.306 | -6.48 | 5 |
| 70 | 2026-06-09 19:00:00 | 2026-06-10 13:00:00 | long | 706.71 | 699.92 | 699.91 | stop_loss | -1.062 | -1.11 | 2 |
| 71 | 2026-06-12 13:00:00 | 2026-06-15 13:00:00 | long | 717.68 | 710.81 | 738.07 | target_1 | 2.740 | 2.86 | 8 |
| 72 | 2026-06-22 18:00:00 | 2026-06-23 13:00:00 | long | 737.14 | 735.10 | 715.73 | stop_loss | -3.003 | -10.85 | 3 |
| 73 | 2026-06-26 15:00:00 | 2026-06-26 15:00:00 | long | 710.57 | 708.62 | 708.61 | stop_loss | -0.376 | -1.37 | 1 |
| 74 | 2026-06-29 16:00:00 | 2026-06-29 16:00:00 | long | 718.93 | 714.53 | 719.62 | target_1 | -0.004 | -0.01 | 1 |
| 75 | 2026-06-29 17:00:00 | 2026-06-30 13:00:00 | long | 720.72 | 718.80 | 726.65 | target_1 | 0.722 | 2.71 | 4 |
| 76 | 2026-07-06 13:00:00 | 2026-07-07 14:00:00 | long | 719.85 | 708.07 | 708.06 | stop_loss | -1.061 | -1.06 | 9 |
| 77 | 2026-07-07 17:00:00 | 2026-07-07 19:00:00 | long | 712.85 | 708.99 | 708.98 | stop_loss | -0.643 | -1.19 | 3 |
| 78 | 2026-07-09 13:00:00 | 2026-07-10 17:00:00 | long | 718.29 | 709.23 | 726.07 | target_1 | 0.779 | 0.78 | 12 |
| 79 | 2026-07-14 18:00:00 | 2026-07-14 19:00:00 | long | 721.52 | 720.14 | 720.13 | stop_loss | -0.293 | -1.53 | 2 |
| 80 | 2026-07-17 15:00:00 | 2026-07-23 14:00:00 | long | 694.55 | 693.03 | 693.02 | stop_loss | -0.320 | -1.46 | 28 |
| 81 | 2026-07-24 16:00:00 | 2026-07-24 18:00:00 | long | 691.31 | 685.98 | 685.97 | stop_loss | -0.872 | -1.13 | 3 |
| 82 | 2026-07-27 19:00:00 | 2026-07-28 13:00:00 | long | 681.94 | 677.83 | 676.29 | stop_loss | -0.928 | -1.54 | 2 |
| 83 | 2026-07-28 16:00:00 | 2026-07-29 13:00:00 | long | 678.63 | 671.82 | 671.81 | stop_loss | -1.101 | -1.10 | 5 |
| 84 | 2026-07-29 18:00:00 | 2026-07-29 18:00:00 | long | 670.78 | 667.82 | 679.40 | target_1 | 1.184 | 2.68 | 1 |
| 85 | 2026-07-29 19:00:00 | 2026-07-29 19:00:00 | long | 679.10 | 670.44 | 670.43 | stop_loss | -1.079 | -1.08 | 1 |
| 86 | 2026-07-31 18:00:00 | 2026-08-03 13:00:00 | long | 688.58 | 686.89 | 686.88 | stop_loss | -0.347 | -1.41 | 3 |
| 87 | 2026-08-06 15:00:00 | 2026-08-06 16:00:00 | long | 718.61 | 714.53 | 714.52 | stop_loss | -0.669 | -1.18 | 2 |
| 88 | 2026-08-07 16:00:00 | 2026-08-07 16:00:00 | long | 722.54 | 720.00 | 719.99 | stop_loss | -0.453 | -1.29 | 1 |
| 89 | 2026-08-13 18:00:00 | 2026-08-13 18:00:00 | long | 732.31 | 732.00 | 731.99 | stop_loss | -0.144 | -3.39 | 1 |
| 90 | 2026-08-14 19:00:00 | 2026-08-17 13:00:00 | long | 729.71 | 729.09 | 733.75 | target_1 | 0.453 | 5.34 | 2 |
| 91 | 2026-08-17 14:00:00 | 2026-08-17 14:00:00 | long | 733.36 | 731.65 | 731.64 | stop_loss | -0.334 | -1.43 | 1 |
| 92 | 2026-08-18 17:00:00 | 2026-08-18 17:00:00 | long | 719.17 | 718.05 | 718.04 | stop_loss | -0.257 | -1.65 | 1 |
| 93 | 2026-08-21 16:00:00 | 2026-08-24 13:00:00 | long | 714.61 | 711.78 | 709.65 | stop_loss | -0.794 | -2.00 | 5 |
| 94 | 2026-08-24 16:00:00 | 2026-08-27 13:00:00 | long | 708.00 | 704.82 | 716.93 | target_1 | 1.161 | 2.58 | 19 |
| 95 | 2026-09-01 16:00:00 | 2026-09-01 16:00:00 | long | 711.82 | 709.00 | 708.99 | stop_loss | -0.497 | -1.26 | 1 |
| 96 | 2026-09-03 14:00:00 | 2026-09-03 15:00:00 | long | 712.85 | 709.63 | 717.56 | target_1 | 0.560 | 1.24 | 2 |
| 97 | 2026-09-08 13:00:00 | 2026-09-08 13:00:00 | long | 720.89 | 717.48 | 717.47 | stop_loss | -0.574 | -1.21 | 1 |
| 98 | 2026-09-08 16:00:00 | 2026-09-08 18:00:00 | long | 720.00 | 718.56 | 718.55 | stop_loss | -0.301 | -1.51 | 3 |
| 99 | 2026-09-10 15:00:00 | 2026-09-14 13:00:00 | long | 711.82 | 707.76 | 703.32 | stop_loss | -1.294 | -2.27 | 13 |
| 100 | 2026-09-14 16:00:00 | 2026-09-15 14:00:00 | long | 709.80 | 705.26 | 705.25 | stop_loss | -0.741 | -1.16 | 6 |
| 101 | 2026-09-16 15:00:00 | 2026-09-16 18:00:00 | long | 710.69 | 708.75 | 708.74 | stop_loss | -0.374 | -1.37 | 4 |
| 102 | 2026-09-18 18:00:00 | 2026-09-18 18:00:00 | long | 717.60 | 716.54 | 719.53 | target_1 | 0.169 | 1.14 | 1 |
| 103 | 2026-09-18 19:00:00 | 2026-09-18 19:00:00 | long | 719.19 | 717.21 | 719.53 | target_1 | -0.053 | -0.19 | 1 |
| 104 | 2026-09-22 18:00:00 | 2026-09-22 18:00:00 | long | 746.21 | 744.82 | 746.60 | target_1 | -0.048 | -0.26 | 1 |
| 105 | 2026-09-24 17:00:00 | 2026-09-28 14:00:00 | long | 741.87 | 735.00 | 734.99 | stop_loss | -1.027 | -1.11 | 12 |
| 106 | 2026-09-28 17:00:00 | 2026-09-30 13:00:00 | long | 737.52 | 735.05 | 741.53 | target_1 | 0.443 | 1.32 | 11 |
| 107 | 2026-09-30 15:00:00 | 2026-09-30 17:00:00 | long | 743.61 | 742.10 | 742.09 | stop_loss | -0.304 | -1.50 | 3 |
| 108 | 2026-10-05 14:00:00 | 2026-10-05 16:00:00 | long | 751.68 | 749.08 | 754.52 | target_1 | 0.278 | 0.80 | 3 |
| 109 | 2026-10-07 16:00:00 | 2026-10-08 13:00:00 | long | 756.36 | 753.74 | 753.73 | stop_loss | -0.447 | -1.29 | 5 |
| 110 | 2026-10-09 14:00:00 | 2026-10-09 14:00:00 | long | 749.42 | 748.52 | 748.51 | stop_loss | -0.221 | -1.84 | 1 |
| 111 | 2026-10-09 19:00:00 | 2026-10-12 13:00:00 | long | 751.30 | 750.53 | 749.63 | stop_loss | -0.322 | -3.14 | 2 |
| 112 | 2026-10-19 14:00:00 | 2026-10-19 14:00:00 | long | 717.98 | 717.34 | 717.33 | stop_loss | -0.191 | -2.13 | 1 |
| 113 | 2026-10-19 16:00:00 | 2026-10-19 16:00:00 | long | 723.33 | 720.92 | 720.91 | stop_loss | -0.434 | -1.30 | 1 |
| 114 | 2026-10-20 15:00:00 | 2026-10-21 15:00:00 | long | 721.96 | 715.49 | 724.54 | target_1 | 0.258 | 0.29 | 8 |
| 115 | 2026-10-23 14:00:00 | 2026-10-27 19:00:00 | long | 705.54 | 701.16 | 722.74 | target_1 | 2.336 | 3.76 | 20 |
| 116 | 2026-10-28 17:00:00 | 2026-10-28 17:00:00 | long | 723.16 | 721.77 | 721.76 | stop_loss | -0.293 | -1.53 | 1 |
| 117 | 2026-11-02 15:00:00 | 2026-11-02 16:00:00 | long | 694.61 | 693.31 | 693.30 | stop_loss | -0.288 | -1.54 | 2 |
| 118 | 2026-11-03 16:00:00 | 2026-11-03 19:00:00 | long | 688.11 | 683.96 | 683.95 | stop_loss | -0.705 | -1.17 | 4 |
| 119 | 2026-11-04 15:00:00 | 2026-11-04 15:00:00 | long | 697.74 | 687.90 | 699.42 | target_1 | 0.100 | 0.10 | 1 |
| 120 | 2026-11-05 20:00:00 | 2026-11-05 20:00:00 | long | 656.83 | 650.05 | 650.04 | stop_loss | -1.098 | -1.10 | 1 |
| 121 | 2026-11-12 16:00:00 | 2026-11-13 14:00:00 | long | 691.80 | 683.49 | 683.48 | stop_loss | -1.084 | -1.08 | 6 |
| 122 | 2026-11-13 19:00:00 | 2026-11-16 14:00:00 | long | 679.21 | 675.65 | 671.04 | stop_loss | -1.302 | -2.48 | 3 |
| 123 | 2026-11-18 15:00:00 | 2026-11-18 16:00:00 | long | 660.88 | 653.80 | 653.79 | stop_loss | -1.094 | -1.09 | 2 |
| 124 | 2026-11-25 18:00:00 | 2026-11-30 14:00:00 | long | 623.98 | 613.23 | 655.77 | target_1 | 2.897 | 2.90 | 8 |
| 125 | 2026-12-02 18:00:00 | 2026-12-03 14:00:00 | long | 668.55 | 664.93 | 663.55 | stop_loss | -0.848 | -1.57 | 4 |
| 126 | 2026-12-08 15:00:00 | 2026-12-08 15:00:00 | long | 647.47 | 645.50 | 645.49 | stop_loss | -0.406 | -1.33 | 1 |
| 127 | 2026-12-08 18:00:00 | 2026-12-09 14:00:00 | long | 649.39 | 646.22 | 652.17 | target_1 | 0.328 | 0.67 | 4 |
| 128 | 2026-12-10 15:00:00 | 2026-12-10 15:00:00 | long | 655.03 | 646.56 | 646.55 | stop_loss | -1.078 | -1.08 | 1 |
| 129 | 2026-12-11 17:00:00 | 2026-12-14 16:00:00 | long | 642.11 | 638.94 | 638.93 | stop_loss | -0.595 | -1.21 | 7 |
| 130 | 2026-12-16 18:00:00 | 2026-12-17 14:00:00 | long | 634.16 | 631.91 | 650.72 | target_1 | 2.510 | 7.08 | 4 |
| 131 | 2026-12-23 15:00:00 | 2026-12-24 14:00:00 | long | 672.73 | 666.40 | 679.03 | target_1 | 0.836 | 0.89 | 7 |

## Reproduce

```sh
uv run python scripts/backtest/run.py --spec specs/f5f88f2fee09ca7b.yaml
```
