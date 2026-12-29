# Backtest result: f5f88f2fee09ca7b — The ONLY INDICATOR That Predicts Every Mega Move (Most Traders Use It Wrong)

Source claim: The Rumers (`f5f88f2fee09ca7b`), video/source: https://www.youtube.com/watch?v=hMURCHLnZVE.
Claim quote (truncated): "So my second criteria is filled. Now I want to wait for one green candlestick first. As soon as I have a green candlestick and the price goes above the high of that green candlestick, aka my pitchfork, I'm going to be entering a trade on the long side. So, I'm looking to buy. So, now I have one first green candlestick."

Spec: [specs/f5f88f2fee09ca7b.yaml](../../specs/f5f88f2fee09ca7b.yaml). Machine-readable results: [data/backtest/f5f88f2fee09ca7b.json](../../data/backtest/f5f88f2fee09ca7b.json).
Generated: 2026-12-29T14:17:16+00:00 by `scripts/backtest/run.py` on the repo's stored data. No market data was downloaded; all numbers come from the committed JSON.

## Verdict

- **Primary run:** 50 trades, 15 wins, win rate 30.00%, profit factor 0.79, expectancy -0.57R, total return -3.72% at 1.0% risk per trade, max drawdown 8.46%, average hold 3.7 bars (3.7 h), exposure 22.34%.
- **Buy-and-hold benchmark (same window):** total return 7.57%, max drawdown 19.96%, annualised 6.45%; strategy annualised return -3.20%.
- **Random-entry control (200 runs):** random median total return -4.21% (p05 -15.14% .. p95 17.22%); actual result is at percentile 53.0 of random runs; random median win rate 42.00%.
- **Walk-forward 70/30:** in-sample (to 2026-10-02 13:00:00) 26 trades, return -2.74%, PF 0.66; out-of-sample 24 trades, return -1.01%, PF 0.90.
- **Year by year:** 0/2 positive years; best 2026 -0.95%, worst 2025 -2.79%.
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
- Source file: `data/intraday/interval=5m/symbol=QQQ/part.parquet` (9213 source rows; 2025-10-28T13:30:00+00:00 .. 2026-12-28T20:55:00+00:00).
- Resampling: UTC epoch, left-labelled, left-closed; open=first, high=max, low=min, close=last, volume=sum; partial buckets kept, no bars fabricated.
- Bars used: 828; window: 2025-10-28T13:00:00+00:00 .. 2026-12-28T21:00:00+00:00 (end exclusive in spec; last bar + timeframe shown); first bar 2025-10-28T13:00:00+00:00; last bar 2026-12-28T20:00:00+00:00.
- Partial buckets kept: 123 (exchange gaps and/or the unfinished final bucket; no bars fabricated).
- Costs: fee 0.050% per side, adverse slippage 1.0 tick(s) of 0.01; sizing fixed risk 1.0% of equity, notional capped at 1.0x (no_leverage).
- Conservative intrabar rule: when both the stop and a target are touched in the same bar, the stop is assumed to hit first for all remaining size; a breakeven stop moved after a partial target is active from the next bar.
- Exposure counts bars touched by an open position (entry and exit bars included; a same-day daily trade counts as one bar). End-of-bar exposure (position still open at the bar close) is 16.30%.

## Main results

| Strategy | Trades | Wins | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Avg hold (bars) | Exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strategy (costs on) | 50 | 15 | 30.00% | 0.79 | -0.57 | -1.21 | -3.72% | 8.46% | 3.7 | 22.34% |
| Buy-and-hold benchmark | 1 | — | — | — | — | — | 7.57% | 19.96% | 828 | 100.0% |

Benchmark detail: bought at 630.33 on 2025-10-28 13:00:00, marked at 678.69 on 2026-12-28 21:00:00, fees 0.0010 on 1x initial equity; annualised 6.45%.
R-multiple note: median R -1.21, median win R 0.80, median loss R -1.33; average win/loss in account % 0.99% / -0.53%.
Expectancy in R can be dominated by very small stop distances (a tiny stop makes one trade's R huge), so read it together with median R and account-percentage win/loss numbers; all returns above are net of fees and slippage.

## Walk-forward (70/30 time split)

Split time: 2026-10-02T13:00:00+00:00 (70% in-sample / 30% out-of-sample by elapsed window time).

| Segment | Start | End | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| In-sample (70%) | 2025-10-28 13:00:00 | 2026-10-02 13:00:00 | 26 | 26.92% | 0.66 | -0.76 | -1.23 | -2.74% | 4.53% | -1.30% |
| Out-of-sample (30%) | 2026-10-02 13:00:00 | 2026-12-28 21:00:00 | 24 | 33.33% | 0.90 | -0.35 | -1.13 | -1.01% | 5.63% | -9.76% |

## Year by year

Each year is simulated independently with fresh initial equity; an open position is closed at the year's last bar close. Benchmark is buy-and-hold over the same calendar-year bars.

| Year | Bars | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2025 | 309 | 20 | 20.00% | 0.62 | -0.71 | -1.23 | -2.79% | 4.32% | -2.65% |
| 2026 | 519 | 30 | 36.67% | 0.91 | -0.47 | -1.13 | -0.95% | 5.63% | 9.35% |

## Random-entry control (200 runs)

Method: Random entry bars drawn uniformly in the same window, same side mix and same hold-time multiset as actual trades; fixed exit after matched hold; no stop/target; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order. Seed: 20261229. Positive random runs: 66/200.
Percentile = share of random runs at or below the actual result (higher means the actual entry timing beat more random runs).

| Metric | Actual | Random mean | Random median | Random p05 | Random p95 | Percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total return | -3.72% | -2.33% | -4.21% | -15.14% | 17.22% | 53.0% |
| Win rate | 30.00% | 42.32% | 42.00% | 32.00% | 54.00% | 4.5% |
| Profit factor | 0.79 | 0.94 | 0.75 | 0.31 | 2.09 | 52.5% |
| Expectancy (R) | -0.57 | -0.30 | -0.32 | -1.20 | 0.66 | 31.5% |
| Max drawdown | 8.46% | 10.05% | 9.61% | 4.01% | 18.94% | 38.5% |

## Trades (50)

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
| 11 | 2025-12-01 17:00:00 | 2025-12-01 17:00:00 | long | 618.00 | 615.28 | 619.23 | target_1 | 0.099 | 0.22 | 1 |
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
| 27 | 2026-10-05 14:00:00 | 2026-10-05 16:00:00 | long | 751.68 | 749.08 | 754.52 | target_1 | 0.278 | 0.80 | 3 |
| 28 | 2026-10-07 16:00:00 | 2026-10-08 13:00:00 | long | 756.36 | 753.74 | 753.73 | stop_loss | -0.447 | -1.29 | 5 |
| 29 | 2026-10-09 14:00:00 | 2026-10-09 14:00:00 | long | 749.42 | 748.52 | 748.51 | stop_loss | -0.221 | -1.84 | 1 |
| 30 | 2026-10-09 19:00:00 | 2026-10-12 13:00:00 | long | 751.30 | 750.53 | 749.63 | stop_loss | -0.322 | -3.14 | 2 |
| 31 | 2026-10-19 14:00:00 | 2026-10-19 14:00:00 | long | 717.98 | 717.34 | 717.33 | stop_loss | -0.191 | -2.13 | 1 |
| 32 | 2026-10-19 16:00:00 | 2026-10-19 16:00:00 | long | 723.33 | 720.92 | 720.91 | stop_loss | -0.434 | -1.30 | 1 |
| 33 | 2026-10-20 15:00:00 | 2026-10-21 15:00:00 | long | 721.96 | 715.49 | 724.54 | target_1 | 0.258 | 0.29 | 8 |
| 34 | 2026-10-23 14:00:00 | 2026-10-27 19:00:00 | long | 705.54 | 701.16 | 722.74 | target_1 | 2.336 | 3.76 | 20 |
| 35 | 2026-10-28 17:00:00 | 2026-10-28 17:00:00 | long | 723.16 | 721.77 | 721.76 | stop_loss | -0.293 | -1.53 | 1 |
| 36 | 2026-11-02 15:00:00 | 2026-11-02 16:00:00 | long | 694.61 | 693.31 | 693.30 | stop_loss | -0.288 | -1.54 | 2 |
| 37 | 2026-11-03 16:00:00 | 2026-11-03 19:00:00 | long | 688.11 | 683.96 | 683.95 | stop_loss | -0.705 | -1.17 | 4 |
| 38 | 2026-11-04 15:00:00 | 2026-11-04 15:00:00 | long | 697.74 | 687.90 | 699.42 | target_1 | 0.100 | 0.10 | 1 |
| 39 | 2026-11-05 20:00:00 | 2026-11-05 20:00:00 | long | 656.83 | 650.05 | 650.04 | stop_loss | -1.098 | -1.10 | 1 |
| 40 | 2026-11-12 16:00:00 | 2026-11-13 14:00:00 | long | 691.80 | 683.49 | 683.48 | stop_loss | -1.084 | -1.08 | 6 |
| 41 | 2026-11-13 19:00:00 | 2026-11-16 14:00:00 | long | 679.21 | 675.65 | 671.04 | stop_loss | -1.302 | -2.48 | 3 |
| 42 | 2026-11-18 15:00:00 | 2026-11-18 16:00:00 | long | 660.88 | 653.80 | 653.79 | stop_loss | -1.094 | -1.09 | 2 |
| 43 | 2026-11-25 18:00:00 | 2026-11-30 14:00:00 | long | 623.98 | 613.23 | 655.77 | target_1 | 2.897 | 2.90 | 8 |
| 44 | 2026-12-02 18:00:00 | 2026-12-03 14:00:00 | long | 668.55 | 664.93 | 663.55 | stop_loss | -0.848 | -1.57 | 4 |
| 45 | 2026-12-08 15:00:00 | 2026-12-08 15:00:00 | long | 647.47 | 645.50 | 645.49 | stop_loss | -0.406 | -1.33 | 1 |
| 46 | 2026-12-08 18:00:00 | 2026-12-09 14:00:00 | long | 649.39 | 646.22 | 652.17 | target_1 | 0.328 | 0.67 | 4 |
| 47 | 2026-12-10 15:00:00 | 2026-12-10 15:00:00 | long | 655.03 | 646.56 | 646.55 | stop_loss | -1.078 | -1.08 | 1 |
| 48 | 2026-12-11 17:00:00 | 2026-12-14 16:00:00 | long | 642.11 | 638.94 | 638.93 | stop_loss | -0.595 | -1.21 | 7 |
| 49 | 2026-12-16 18:00:00 | 2026-12-17 14:00:00 | long | 634.16 | 631.91 | 650.72 | target_1 | 2.510 | 7.08 | 4 |
| 50 | 2026-12-23 15:00:00 | 2026-12-24 14:00:00 | long | 672.73 | 666.40 | 679.03 | target_1 | 0.836 | 0.89 | 7 |

## Reproduce

```sh
uv run python scripts/backtest/run.py --spec specs/f5f88f2fee09ca7b.yaml
```
