# Rule card: 6c1d84ff8f2ff1fb — 神作必看！国内外十大币圈实盘交易员，各个都小账户做到1000万上亿，揭秘他们赚过钱的超强策略！！#bit浪浪 #半木夏 #比特皇 #欧阳拽白

- **Rule (one line):** Long BTC-USD 4h: Entry: 要找到长时间震荡的区间 等放量突破后再开仓 第二种是在牛市趋势中 价格快速暴跌10%以上的时候 Plain default 20-bar breakout lookback when the claim gives no number. / 使用它的后果是仓位很 可能100次有99次都会爆仓 所以不要轻易尝试 后果自负 半木夏最新版的MACD三 Plain default MACD parameters 12/26/9 because the claim gives no numbers.; Stop: 是在第三次价格低点出现后 并且确认红柱缩短 的那天早上的8点 日线收盘 止损方面 顶背离做空时 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).; Target: 000美金 甚至达到最终目标156 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.; Exit: closed by the stop or target
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source URL:** https://www.youtube.com/watch?v=xUFMBzOzU7U
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (exit).
- **Source:** [神作必看！国内外十大币圈实盘交易员，各个都小账户做到1000万上亿，揭秘他们赚过钱的超强策略！！#bit浪浪 #半木夏 #比特皇 #欧阳拽白](https://www.youtube.com/watch?v=xUFMBzOzU7U) (source), published date not recorded in stored metadata
- **Claim quote (stored):** "要找到长时间震荡的区间 等放量突破后再开仓 第二种是在牛市趋势中 价格快速暴跌10%以上的时候 这种暴跌通常拉回去的概率很高 可以找位置尝试开浮盈滚仓 第三种是从最低点反弹至少20% 经过长期盘整后 放量突破4小时或 日线Vegas通道的时候 可以入场 这通常是一段新趋势 这套方法就叫做滚仓 使用它的后果是仓位很 可能100次有99次都会爆仓 所以不要轻易尝试 后果自负 半木夏最新版的MACD三 背离策略非常简单好用 MACD指标的参数就用最常用的 快线是12 慢线是26 平滑周期是9"

## Rule detail

- **Asset:** BTC-USD
- **Timeframe:** 4h
- **Side:** long
- **Venue:** binance_btc
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:**
  - `breakout` (level=high, lookback=20) — basis: 要找到长时间震荡的区间 等放量突破后再开仓 第二种是在牛市趋势中 价格快速暴跌10%以上的时候 Plain default 20-bar breakout lookback when the claim gives no number.
  - `macd_triple_divergence` (confirmation_bars=2, fast=12, signal=9, slow=26) — basis: 使用它的后果是仓位很 可能100次有99次都会爆仓 所以不要轻易尝试 后果自负 半木夏最新版的MACD三 Plain default MACD parameters 12/26/9 because the claim gives no numbers.
- **Stop:** `signal_bar_extreme` — basis: 是在第三次价格低点出现后 并且确认红柱缩短 的那天早上的8点 日线收盘 止损方面 顶背离做空时 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- **Target:** `r_ladder` (breakeven_after_first=false, legs=[{"fraction": 1.0, "r_multiple": 2.0}]) — basis: 000美金 甚至达到最终目标156 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.
- **Exit:** none — closed by the stop or target.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 1 | inf | 153.93% | 1.54% | 0.18% | 82.5% | 88.5% |
| 2 bp (optimistic) | 1 | inf | 159.98% | 1.60% | 0.15% | 82.5% | 88.5% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 88.5% at 5 bp and 88.5% at 2 bp (legacy random-entry control, not scored: 82.5% at 5 bp, 82.5% at 2 bp).

- **Trade count:** 1 trades; profit factor inf at 5 bp per side and inf at 2 bp per side.
- **Average return:** 153.93% per trade at 5 bp per side (total return 1.54% at 5 bp, 1.60% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 1043.96%, max drawdown 83.92%, annualised 29.72%; strategy annualised 0.16% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented plain defaults (recorded in the spec; no named constant in `src/backtest/defaults.py` applies):

- 要找到长时间震荡的区间 等放量突破后再开仓 第二种是在牛市趋势中 价格快速暴跌10%以上的时候 Plain default 20-bar breakout lookback when the claim gives no number.
- 使用它的后果是仓位很 可能100次有99次都会爆仓 所以不要轻易尝试 后果自负 半木夏最新版的MACD三 Plain default MACD parameters 12/26/9 because the claim gives no numbers.
- 是在第三次价格低点出现后 并且确认红柱缩短 的那天早上的8点 日线收盘 止损方面 顶背离做空时 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- 000美金 甚至达到最终目标156 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.
- Stop uses a price-level rule; plain default signal-bar extreme used in basis.
- Target uses a relative price level; plain default 2R target used in basis.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Exit:** missing — creator did not state an exit rule.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2017-08-17T04:00:00+00:00 .. 2026-12-29T00:00:00+00:00; bars used 20509.
- **Spec:** [specs/6c1d84ff8f2ff1fb.yaml](../../specs/6c1d84ff8f2ff1fb.yaml)
- **Machine-readable result:** [data/backtest/6c1d84ff8f2ff1fb.json](../../data/backtest/6c1d84ff8f2ff1fb.json)
