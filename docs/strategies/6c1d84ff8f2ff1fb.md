# Backtest result: 6c1d84ff8f2ff1fb — 神作必看！国内外十大币圈实盘交易员，各个都小账户做到1000万上亿，揭秘他们赚过钱的超强策略！！#bit浪浪 #半木夏 #比特皇 #欧阳拽白

Source claim: 投机实验室 (`6c1d84ff8f2ff1fb`), video/source: https://www.youtube.com/watch?v=xUFMBzOzU7U.
Claim quote (truncated): "要找到长时间震荡的区间 等放量突破后再开仓 第二种是在牛市趋势中 价格快速暴跌10%以上的时候 这种暴跌通常拉回去的概率很高 可以找位置尝试开浮盈滚仓 第三种是从最低点反弹至少20% 经过长期盘整后 放量突破4小时或 日线Vegas通道的时候 可以入场 这通常是一段新趋势 这套方法就叫做滚仓 使用它的后果是仓位很 可能100次有99次都会爆仓 所以不要轻易尝试 后果自负 半木夏最新版的MACD三 背离策略非常简单好用 MACD指标的参数就用最常用的 快线是12 慢线是26 平滑周期是9"

Spec: [specs/6c1d84ff8f2ff1fb.yaml](../../specs/6c1d84ff8f2ff1fb.yaml). Machine-readable results: [data/backtest/6c1d84ff8f2ff1fb.json](../../data/backtest/6c1d84ff8f2ff1fb.json).
Generated: 2026-12-30T00:02:32+00:00 by `scripts/backtest/run.py` on the repo's stored data. No market data was downloaded; all numbers come from the committed JSON.

## Verdict

- **Cost assumption:** headline = 5 bp per side commission/fee + 1 tick (0.01) adverse slippage per fill; optimistic = 2 bp per side commission/fee + the same 1 tick slippage (round-trip commission 4 bp).
- **Primary run (5 bp per side):** 1 trades, 1 wins, win rate 100.00%, profit factor inf, expectancy 1.88R, total return 1.54% at 1.0% risk per trade, max drawdown 0.18%, average hold 3.0 bars (12.0 h), exposure 0.01%.
- **Optimistic run (2 bp per side):** 1 trades, win rate 100.00%, profit factor inf, total return 1.60%, max drawdown 0.15%, random-control percentile 82.5%, in-sample 1.60%, out-of-sample 0.00%.

## Cost comparison

Headline stays the published number. A rule that only works at 2 bp per side is not a good rule.

| Cost (fee per side) | Trades | Profit factor | Total return | Max drawdown | Random percentile | In-sample return | Out-of-sample return | Total fees |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp + 1 tick (headline) | 1 | inf | 1.54% | 0.18% | 82.5 | 1.54% | 0.00% | 10.08 |
| 2 bp + 1 tick (optimistic) | 1 | inf | 1.60% | 0.15% | 82.5 | 1.60% | 0.00% | 4.03 |

- **Buy-and-hold benchmark (same window):** total return 1043.96%, max drawdown 83.92%, annualised 29.72%; strategy annualised return 0.16%.
- **Random-entry control (200 runs):** random median total return -0.01% (p05 -3.84% .. p95 3.99%); actual result is at percentile 82.5 of random runs; random median win rate 0.00%.
- **Walk-forward 70/30:** in-sample (to 2024-03-07 20:00:00) 1 trades, return 1.54%, PF inf; out-of-sample 0 trades, return 0.00%, PF inf.
- **Year by year:** 1/10 positive years; best 2022 1.54%, worst 2017 0.00%.
- **Blocked:** no — this spec is `status: ready`; every input is OHLCV-derived from stored repo data.

## Plain-reading choices (where the claim leaves detail open)

- Generated automatically from the top claim cluster representative.
- Cluster repeat_count: 13.
- Stop uses a price-level rule; plain default signal-bar extreme used in basis.
- Target uses a relative price level; plain default 2R target used in basis.

## Data and bars

- Venue/asset: `binance_btc` / `BTC-USD`; timeframe `4h`; side `long`; entry timing `next_open`.
- Source file: `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` (983477 source rows; 2017-08-17T04:00:00+00:00 .. 2026-12-28T23:15:00+00:00).
- Resampling: UTC epoch, left-labelled, left-closed; open=first, high=max, low=min, close=last, volume=sum; partial buckets kept, no bars fabricated.
- Bars used: 20509; window: 2017-08-17T04:00:00+00:00 .. 2026-12-29T00:00:00+00:00 (end exclusive in spec; last bar + timeframe shown); first bar 2017-08-17T04:00:00+00:00; last bar 2026-12-28T20:00:00+00:00.
- Partial buckets kept: 52 (exchange gaps and/or the unfinished final bucket; no bars fabricated).
- Costs: fee 0.050% per side, adverse slippage 1.0 tick(s) of 0.01; sizing fixed risk 1.0% of equity, notional capped at 1.0x (spot_1x).
- Conservative intrabar rule: when both the stop and a target are touched in the same bar, the stop is assumed to hit first for all remaining size; a breakeven stop moved after a partial target is active from the next bar.
- Exposure counts bars touched by an open position (entry and exit bars included; a same-day daily trade counts as one bar). End-of-bar exposure (position still open at the bar close) is 0.01%.

## Main results

| Strategy | Trades | Wins | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Avg hold (bars) | Exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strategy (costs on) | 1 | 1 | 100.00% | inf | 1.88 | 1.88 | 1.54% | 0.18% | 3.0 | 0.01% |
| Buy-and-hold benchmark | 1 | — | — | — | — | — | 1043.96% | 83.92% | 20509 | 100.0% |

Benchmark detail: bought at 4261.49 on 2017-08-17 04:00:00, marked at 48776.17 on 2026-12-29 00:00:00, fees 0.0062 on 1x initial equity; annualised 29.72%.
R-multiple note: median R 1.88, median win R 1.88, median loss R —; average win/loss in account % 1.54% / —%.
Expectancy in R can be dominated by very small stop distances (a tiny stop makes one trade's R huge), so read it together with median R and account-percentage win/loss numbers; all returns above are net of fees and slippage.

## Walk-forward (70/30 time split)

Split time: 2024-03-07T20:00:00+00:00 (70% in-sample / 30% out-of-sample by elapsed window time).

| Segment | Start | End | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| In-sample (70%) | 2017-08-17 04:00:00 | 2024-03-07 20:00:00 | 1 | 100.00% | inf | 1.88 | 1.88 | 1.54% | 0.18% | 1483.06% |
| Out-of-sample (30%) | 2024-03-07 20:00:00 | 2026-12-29 00:00:00 | 0 | — | inf | — | — | 0.00% | 0.00% | -27.82% |

## Year by year

Each year is simulated independently with fresh initial equity; an open position is closed at the year's last bar close. Benchmark is buy-and-hold over the same calendar-year bars.

| Year | Bars | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2017 | 821 | 0 | — | inf | — | — | 0.00% | 0.00% | 221.66% |
| 2018 | 2179 | 0 | — | inf | — | — | 0.00% | 0.00% | -73.07% |
| 2019 | 2186 | 0 | — | inf | — | — | 0.00% | 0.00% | 94.25% |
| 2020 | 2195 | 0 | — | inf | — | — | 0.00% | 0.00% | 301.73% |
| 2021 | 2190 | 0 | — | inf | — | — | 0.00% | 0.00% | 59.66% |
| 2022 | 2190 | 1 | 100.00% | inf | 1.88 | 1.88 | 1.54% | 0.18% | -64.27% |
| 2023 | 2190 | 0 | — | inf | — | — | 0.00% | 0.00% | 155.44% |
| 2024 | 2196 | 0 | — | inf | — | — | 0.00% | 0.00% | 121.15% |
| 2025 | 2190 | 0 | — | inf | — | — | 0.00% | 0.00% | -6.43% |
| 2026 | 2172 | 0 | — | inf | — | — | 0.00% | 0.00% | -44.43% |

## Random-entry control (200 runs)

Method: Random entry bars drawn uniformly in the same window, same side mix and same hold-time multiset as actual trades; fixed exit after matched hold; no stop/target; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order. Seed: 20261229. Positive random runs: 98/200.
Percentile = share of random runs at or below the actual result (higher means the actual entry timing beat more random runs).

| Metric | Actual | Random mean | Random median | Random p05 | Random p95 | Percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total return | 1.54% | 0.05% | -0.01% | -3.84% | 3.99% | 82.5% |
| Win rate | 100.00% | 49.00% | 0.00% | 0.00% | 100.00% | 100.0% |
| Profit factor | inf | 0.00 | 0.00 | 0.00 | 0.00 | — |
| Expectancy (R) | 1.88 | 0.06 | -0.02 | -4.68 | 4.86 | 82.5% |
| Max drawdown | 0.18% | 0.78% | 0.01% | 0.00% | 3.84% | 58.5% |

## Trades (1)

All fills include the spec's fees and adverse slippage; R is net PnL divided by initial stop risk in dollars (notional capped at 1x equity).

| # | Entry (UTC) | Exit (UTC) | Side | Entry | Stop | Exit | Exit reason | PnL % (headline) | R (headline) | PnL % (2 bp) | R (2 bp) | Hold (bars) |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2022-03-28 04:00:00 | 2022-03-28 12:00:00 | long | 47049.41 | 46663.56 | 47821.07 | target_1 | 1.539 | 1.88 | 1.600 | 1.95 | 3 |

## Reproduce

```sh
uv run python scripts/backtest/run.py --spec specs/6c1d84ff8f2ff1fb.yaml
```
