# Rule card: ce4a8e2b24fb74be — 这是高手，把5万账户做到3500万的币圈交易员Tony，顶部做空原油一天又赚150万：“用适合自己资金和性格的仓位去开仓，就是交易的一切。” #交易系统 #crypto #合约交易

- **Rule (one line):** Missing exit — Asset: BTC; Timeframe: daily; Side: both; Entry: 就是在上涨趋势中 价格突破压力位的时候做多 下降趋势跌破支撑位的时候做空 越大的时间周期越有效; Stop: 大的行情出现 只有所有的突破都当成真突破去做 还不会错过行情 这样做需要付出一定的代价 就是假突破过多会导致频繁的止损
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [这是高手，把5万账户做到3500万的币圈交易员Tony，顶部做空原油一天又赚150万：“用适合自己资金和性格的仓位去开仓，就是交易的一切。” #交易系统 #crypto #合约交易](https://www.youtube.com/watch?v=_sMLV6bSS6s) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=_sMLV6bSS6s
- **Claim quote (stored):** "就是在上涨趋势中 价格突破压力位的时候做多 下降趋势跌破支撑位的时候做空 越大的时间周期越有效 但是有个基本原则 就是所有的突破 都要当成真突破去做 不要去猜这是真突还是假突 市场可能一年就一两波 大的行情出现 只有所有的突破都当成真突破去做 还不会错过行情 这样做需要付出一定的代价 就是假突破过多会导致频繁的止损 但要知道无论做任何事 想要得到首先就要考虑付出 如果总是想规避假突破 就会付出踏空的代价 那趋势行情来的时候 可能不是在踏空就是在扛单 解决的办法 就是 最好能选震荡时间久的形态去做 市场走势 在小的架差区间里停留的越久"
- **Status:** no signal — stored backtest result has no trades.
- **Card fields:** missing a field (exit).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** BTC
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 就是在上涨趋势中 价格突破压力位的时候做多 下降趋势跌破支撑位的时候做空 越大的时间周期越有效
- **Stop:** 大的行情出现 只有所有的突破都当成真突破去做 还不会错过行情 这样做需要付出一定的代价 就是假突破过多会导致频繁的止损
- **Target:** 情中EMR1的作用也经常很大 这条线甚至可以作为加仓点去用 止盈有两个思路 一个是主动止盈 所以认为大概率会回调或见顶 另一个是被动止盈 被动止盈是右侧交易 就是等行情跌出趋势再去止盈
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout / support / trend
- **Regime (claim record):** 趋势

## Costs and results

- **Costs at 5 bp per side (headline):** no signal — stored backtest result has 0 trades.
- **Costs at 2 bp per side (optimistic):** no signal — stored backtest result has 0 trades.
- **Status:** no signal (0 trades); not a counted rule.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, target_or_exit, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/ce4a8e2b24fb74be.json](../../data/claims/speculation-lab/ce4a8e2b24fb74be.json)
- **Spec:** [specs/ce4a8e2b24fb74be.yaml](../../specs/ce4a8e2b24fb74be.yaml) (status: no_signal)
- **Machine-readable result:** [data/backtest/ce4a8e2b24fb74be.json](../../data/backtest/ce4a8e2b24fb74be.json)

<!-- hand-written notes preserved by write_claim_cards.py -->

## Verdict

- **Primary run:** 0 trades, 0 wins, win rate —, profit factor inf, expectancy —R, total return 0.00% at 1.0% risk per trade, max drawdown 0.00%, average hold — bars (— h), exposure 0.00%.
- **Buy-and-hold benchmark (same window):** total return 1043.96%, max drawdown 83.20%, annualised 29.72%; strategy annualised return 0.00%.
- **Random-entry control (legacy, not scored, 200 runs):** random median total return — (p05 — .. p95 —); actual result is at legacy random percentile — of random runs; random median win rate —.
- **Walk-forward 70/30:** in-sample (to 2024-03-08 00:00:00) 0 trades, return 0.00%, PF inf; out-of-sample 0 trades, return 0.00%, PF inf.
- **Year by year:** 0/10 positive years; best 2017 0.00%, worst 2017 0.00%.
- **Blocked:** no — this spec is `status: ready`; every input is OHLCV-derived from stored repo data.

## Plain-reading choices (where the claim leaves detail open)

- Generated automatically from the top claim cluster representative.
- Cluster repeat_count: 2.
- Stop uses a price-level rule; plain default signal-bar extreme used in basis.
- Target uses a relative price level; plain default 2R target used in basis.

## Data and bars

- Venue/asset: `binance_btc` / `BTC-USD`; timeframe `1d`; side `both`; entry timing `next_open`.
- Source file: `data/intraday/interval=5m/symbol=BTC-USD/part.parquet` (983477 source rows; 2017-08-17T04:00:00+00:00 .. 2026-12-28T23:15:00+00:00).
- Resampling: UTC epoch, left-labelled, left-closed; open=first, high=max, low=min, close=last, volume=sum; partial buckets kept, no bars fabricated.
- Bars used: 3421; window: 2017-08-17T00:00:00+00:00 .. 2026-12-29T00:00:00+00:00 (end exclusive in spec; last bar + timeframe shown); first bar 2017-08-17T00:00:00+00:00; last bar 2026-12-28T00:00:00+00:00.
- Partial buckets kept: 36 (exchange gaps and/or the unfinished final bucket; no bars fabricated).
- Costs: fee 0.050% per side, adverse slippage 1.0 tick(s) of 0.01; sizing fixed risk 1.0% of equity, notional capped at 1.0x (spot_1x).
- Conservative intrabar rule: when both the stop and a target are touched in the same bar, the stop is assumed to hit first for all remaining size; a breakeven stop moved after a partial target is active from the next bar.
- Exposure counts bars touched by an open position (entry and exit bars included; a same-day daily trade counts as one bar). End-of-bar exposure (position still open at the bar close) is 0.00%.

## Main results

| Strategy | Trades | Wins | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Avg hold (bars) | Exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strategy (costs on) | 0 | 0 | — | inf | — | — | 0.00% | 0.00% | — | 0.00% |
| Buy-and-hold benchmark | 1 | — | — | — | — | — | 1043.96% | 83.20% | 3421 | 100.0% |

Benchmark detail: bought at 4261.49 on 2017-08-17 00:00:00, marked at 48776.17 on 2026-12-29 00:00:00, fees 0.0062 on 1x initial equity; annualised 29.72%.
R-multiple note: median R —, median win R —, median loss R —; average win/loss in account % —% / —%.
Expectancy in R can be dominated by very small stop distances (a tiny stop makes one trade's R huge), so read it together with median R and account-percentage win/loss numbers; all returns above are net of fees and slippage.

## Walk-forward (70/30 time split)

Split time: 2024-03-08T00:00:00+00:00 (70% in-sample / 30% out-of-sample by elapsed window time).

| Segment | Start | End | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| In-sample (70%) | 2017-08-17 00:00:00 | 2024-03-08 00:00:00 | 0 | — | inf | — | — | 0.00% | 0.00% | 1467.24% |
| Out-of-sample (30%) | 2024-03-08 00:00:00 | 2026-12-29 00:00:00 | 0 | — | inf | — | — | 0.00% | 0.00% | -27.09% |

## Year by year

Each year is simulated independently with fresh initial equity; an open position is closed at the year's last bar close. Benchmark is buy-and-hold over the same calendar-year bars.

| Year | Bars | Trades | Win rate | Profit factor | Expectancy (R) | Median R | Total return | Max DD | Benchmark return |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2017 | 137 | 0 | — | inf | — | — | 0.00% | 0.00% | 221.66% |
| 2018 | 365 | 0 | — | inf | — | — | 0.00% | 0.00% | -73.07% |
| 2019 | 365 | 0 | — | inf | — | — | 0.00% | 0.00% | 94.25% |
| 2020 | 366 | 0 | — | inf | — | — | 0.00% | 0.00% | 301.73% |
| 2021 | 365 | 0 | — | inf | — | — | 0.00% | 0.00% | 59.66% |
| 2022 | 365 | 0 | — | inf | — | — | 0.00% | 0.00% | -64.27% |
| 2023 | 365 | 0 | — | inf | — | — | 0.00% | 0.00% | 155.44% |
| 2024 | 366 | 0 | — | inf | — | — | 0.00% | 0.00% | 121.15% |
| 2025 | 365 | 0 | — | inf | — | — | 0.00% | 0.00% | -6.43% |
| 2026 | 362 | 0 | — | inf | — | — | 0.00% | 0.00% | -44.43% |

## Random-entry control (legacy, not scored, 200 runs)

Method: Random entry bars drawn uniformly in the same window, same side mix and same hold-time multiset as actual trades; fixed exit after matched hold; no stop/target; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order. Seed: 20261229. Positive random runs: None/200.
Percentile = share of random runs at or below the actual result (higher means the actual entry timing beat more random runs).

| Metric | Actual | Random mean | Random median | Random p05 | Random p95 | Percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total return | 0.00% | — | — | — | — | — |
| Win rate | — | — | — | — | — | — |
| Profit factor | inf | inf | inf | inf | inf | — |
| Expectancy (R) | — | — | — | — | — | — |
| Max drawdown | 0.00% | — | — | — | — | — |

## Matched-exit random-entry control (scored: percentile vs random entries with the same exits, 200 runs)

Method: Matched-exit control: same random entry draws, side mix, hold-time draw bounds, seed and run count as the random-entry control; each random trade uses the rule's own stop, target, trailing stop, time/session exit and other exit blocks; same fees/slippage/risk sizing, 1x cap, compounded in entry-date order. Seed: 20261229. Positive random runs: None/200.
Each random entry uses the same draw as the random-entry control above, but exits with the rule's own stop, target, trailing stop and time/session exits. Percentile = share of matched-exit random runs at or below the actual result.

| Metric | Actual | Matched mean | Matched median | Matched p05 | Matched p95 | Percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total return | 0.00% | — | — | — | — | — |
| Win rate | — | — | — | — | — | — |
| Profit factor | inf | inf | inf | inf | inf | — |
| Expectancy (R) | — | — | — | — | — | — |
| Max drawdown | 0.00% | — | — | — | — | — |

## Trades (0)

All fills include the spec's fees and adverse slippage; R is net PnL divided by initial stop risk in dollars (notional capped at 1x equity).

| # | Entry (UTC) | Exit (UTC) | Side | Entry | Stop | Exit | Exit reason | PnL % | R | Hold (bars) |
| ---: | --- | --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |

## Reproduce

```sh
uv run python scripts/backtest/run.py --spec specs/ce4a8e2b24fb74be.yaml
```
