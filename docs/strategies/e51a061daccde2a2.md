# Rule card: e51a061daccde2a2 — 西班牙交易员 David 连拿五届交易冠军，这个MACD三背离策略太强了，90天收益率 2200% 又破了世界杯交易赛纪录！！

- **Rule (one line):** Long QQQ 1d: Entry: 快线的低点却比上一个低点高 这是底背离 就要找做多的机会 没有 MACD 背离 RSI 和成交量再好看也不做 Plain default MACD parameters 12/26/9 because the claim gives no numbers.; Stop: MACD 和 RSI 也都往下走 三样都背离 所以他一共下了三手 第三步是用斐波那契定进场和止损 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).; Target: 进场看的是小周期上的这一小段 目标要看大一级的那一整波 做空就要再拉一个斐波那契 从这一波上涨的起点拉到新高 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.; Exit: closed by the stop or target
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source URL:** https://www.youtube.com/watch?v=80Opy64nU8E
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (exit).
- **Source:** [西班牙交易员 David 连拿五届交易冠军，这个MACD三背离策略太强了，90天收益率 2200% 又破了世界杯交易赛纪录！！](https://www.youtube.com/watch?v=80Opy64nU8E) (video), published date not recorded in stored metadata
- **Claim quote (stored):** "快线的低点却比上一个低点高 这是底背离 就要找做多的机会 没有 MACD 背离 RSI 和成交量再好看也不做 进入交易的第一步是先找位置 在日线和一小时图上标出支撑和阻力 价格到了这些地方 不提前挂限价单去接 要等背离出来才行 看背离和进场 用的周期可以小一些 纳指他是看三十秒图 也可以用一分钟和五分钟 第二步是定手数定仓位 MACD 背离了 先下一手 再看 RSI 和成交量 每多一样背离 就多下一手 一是 RSI 也背离 RSI 在零到一百之间 参数用十四 七十以上叫超买 三十以下叫超卖 二是看成交量的背离"

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 1d
- **Side:** long
- **Venue:** yahoo
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `macd_triple_divergence` (confirmation_bars=2, fast=12, signal=9, slow=26) — basis: 快线的低点却比上一个低点高 这是底背离 就要找做多的机会 没有 MACD 背离 RSI 和成交量再好看也不做 Plain default MACD parameters 12/26/9 because the claim gives no numbers.
- **Stop:** `signal_bar_extreme` — basis: MACD 和 RSI 也都往下走 三样都背离 所以他一共下了三手 第三步是用斐波那契定进场和止损 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- **Target:** `r_ladder` (breakeven_after_first=false, legs=[{"fraction": 1.0, "r_multiple": 2.0}]) — basis: 进场看的是小周期上的这一小段 目标要看大一级的那一整波 做空就要再拉一个斐波那契 从这一波上涨的起点拉到新高 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.
- **Exit:** none — closed by the stop or target.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 45 | 0.68 | -21.03% | -9.38% | 16.38% | 20.0% | 19.0% |
| 2 bp (optimistic) | 45 | 0.73 | -17.27% | -7.82% | 15.74% | 20.0% | 18.5% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 19.0% at 5 bp and 18.5% at 2 bp (legacy random-entry control, not scored: 20.0% at 5 bp, 20.0% at 2 bp).
- **Trade count:** 45 trades; profit factor 0.68 at 5 bp per side and 0.73 at 2 bp per side.
- **Average return:** -21.03% per trade at 5 bp per side (total return -9.38% at 5 bp, -7.82% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 1226.48%, max drawdown 82.98%, annualised 9.74%; strategy annualised -0.35% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented plain defaults (recorded in the spec; no named constant in `src/backtest/defaults.py` applies):

- 快线的低点却比上一个低点高 这是底背离 就要找做多的机会 没有 MACD 背离 RSI 和成交量再好看也不做 Plain default MACD parameters 12/26/9 because the claim gives no numbers.
- MACD 和 RSI 也都往下走 三样都背离 所以他一共下了三手 第三步是用斐波那契定进场和止损 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- 进场看的是小周期上的这一小段 目标要看大一级的那一整波 做空就要再拉一个斐波那契 从这一波上涨的起点拉到新高 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.
- MACD parameters were implicit; plain default 12/26/9 used in basis.
- Stop uses a price-level rule; plain default signal-bar extreme used in basis.
- Target uses a relative price level; plain default 2R target used in basis.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Exit:** missing — creator did not state an exit rule.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 1999-03-10T00:00:00+00:00 .. 2026-12-29T00:00:00+00:00; bars used 6994.
- **Spec:** [specs/e51a061daccde2a2.yaml](../../specs/e51a061daccde2a2.yaml)
- **Machine-readable result:** [data/backtest/e51a061daccde2a2.json](../../data/backtest/e51a061daccde2a2.json)
