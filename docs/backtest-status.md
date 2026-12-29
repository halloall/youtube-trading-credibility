# Backtest status and blocked-spec reports (2026-12-29)

## Current status after the second batch

`data/backtest/summary.json`: **51 specs** = **23 done**, **4 no signal**, **24 blocked**, **0 not run**. Multiple-testing count: **23** (was 19).

Tested claims by channel (from `data/scorecards/index.json`, specs with status done, at least 20 trades and not duplicates): Quantified Strategies 5, 投机实验室 11 (was 8), 罗尼交易指南 3, The Rumers 0, The Algorithmic Advantage 0, Algomatic Trading Database 0, HangukQuant Research 0, PyQuant News 0. Total tested claims: **19** (was 16). Total counted trades: **10,196** (was 9,593).

### Second batch: clusters with no spec yet

The stored cluster file has **151 clusters** (116 with no spec). Only **12** of those no-spec clusters had a rule that the current engine blocks can express. All 12 are from 投机实验室; the other channels' no-spec clusters need missing data, an index-inclusion calendar, order flow or discretionary judgement. I applied the same cap as before (top 8 per channel, up to 20 overall) to the expressible clusters, so the batch is **8 specs, all 投机实验室**.

| Spec id | Asset / timeframe | Side | Status | One-line result or reason |
| --- | --- | --- | --- | --- |
| `e51a061daccde2a2` | QQQ 1d | long | done | 45 trades, -9.38% return, random percentile 0.20; counted (score 34.54). |
| `f4e64b9a6d77dce8` | BTC-USD 1d | both | done | 51 trades, +0.98% return, random percentile 0.65; counted (score 42.37). |
| `16de0bd7621a1d1e` | BTC-USD 4h | long | done | 507 trades, +84.04% return, random percentile 0.78; counted (score 45.29). |
| `44180427e6edbc57` | BTC-USD 4h | both | done | 1 trade, +1.54% return, random percentile 0.825; **not counted** (fewer than 20 trades). |
| `458bc40e7e2b9c42` | BTC-USD 4h | short | no_signal | 0 signals, 0 trades; combined entry conditions produced no signal. |
| `ce4a8e2b24fb74be` | BTC-USD 1d | both | no_signal | 0 signals, 0 trades; combined long/short breakout and support conditions produced no signal. |
| `934503589fb9492a` | BTC 5m | long | blocked | Pullback entry relies on discretionary `stable pullback`, `first divergence`, `leader`, `not too high` and box-top 3% conditions; a fixed 20-bar swing pullback would guess. |
| `8477b0908b514df5` | QQQ 5m | both | blocked | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |

Four other expressible no-spec clusters were not selected because the per-channel cap of 8 was full: `fe0a406f1e5cf480`, `e7d3fe95a2d1caa4`, `06c48249a8651d8e`, `ae6d1e89509f7e62`. They remain without specs.

### Earlier blocked-spec report

Before the first unlock pass, **27 specs** were blocked. The table below lists those 27 grouped by cause, with the exact missing piece and the state after the first pass. The **22** that stayed blocked are still blocked now; the second batch added 2 more blocked specs above, for **24 blocked** total.

## 1. Rule is not executable (no action or numeric definition) — 6 specs

| Spec id | Channel | Claim text (one line) | Exact missing piece | State after this pass |
| --- | --- | --- | --- | --- |
| `095734a56b55dcf5` | 投机实验室 | 炒币圣经：韩国交易员 Flight 的三套策略（逆势刀锋、高倍播种、成交量与 RSI 背离） | Key-support zones are discretionary; no fixed large-down-day or huge-volume threshold; divergence lookback, confirmation, stop, target and holding time are undefined. | Still blocked (rule). |
| `38c841fa9b3a680e` | 罗尼交易指南 | 12月28日 BTC 小时图承压回落，关注日内趋势线支撑做多 | Discretionary chart commentary; M2/trendline/neckline, swing anchors and measured-move target have no numeric rules or fixed lookback. | Still blocked (rule). |
| `4285d4e62ac719ae` | Quantified Strategies | A Crude Oil Trading Strategy: Weakness And Rebound | Entry sentence describes market behavior but gives no executable buy or sell action. | Still blocked (rule). |
| `46fa43b22ad6b20d` | 投机实验室 | 真正有用的指标只有10个了：半神 MACD 三背离、洛伦兹、聪明钱等指标回测 | Custom volume support/resistance indicator is qualitative; pivot detection and support/resistance line selection are undefined. | Still blocked (rule). |
| `609b561528766b13` | 投机实验室 | 真正有用的指标只有10个了：半神 MACD 三背离、洛伦兹、聪明钱等指标回测 | BOS, CHoCH, order blocks and "lower half of the range" have no defined swing pivots, break/close confirmation, order-block detection or range midpoint. | Still blocked (rule). |
| `6d2989961b8af214` | 投机实验室 | 越南交易员 Brando 的价格行为策略，6000美元做到1000多万 | No numeric test for a "quick/large" rejection at resistance, no touch/lookback count for a valid line, and no rule for choosing the "next line above" target. | Still blocked (rule). |

## 2. Rule is incomplete (asset or timeframe missing) — 5 specs

| Spec id | Channel | Claim text (one line) | Exact missing piece | State after this pass |
| --- | --- | --- | --- | --- |
| `67fe9990807db390` | 投机实验室 | 香港教师 J Law 用100万美元两年做到1600万，拿下美国投资锦标赛冠军 | Asset or timeframe is missing from the rule, so no market data can be selected. | Still blocked (rule). |
| `ac6a588f1f217c38` | 投机实验室 | 交易的神们：全网100多种方法中测出的最强10个 | Asset or timeframe is missing from the rule, so no market data can be selected. | Still blocked (rule). |
| `c00eaa4cf140ac2b` | The Rumers | The ONE CANDLE Scalping Strategy I Will Use For Life | Asset or timeframe is missing from the rule, so no market data can be selected. | Still blocked (rule). |
| `c89b981149f808b9` | 投机实验室 | 交易的神们：全网100多种方法中测出的最强10个 | Asset or timeframe is missing from the rule, so no market data can be selected. | Still blocked (rule). |
| `f5f88f2fee09ca7b` | The Rumers | The ONLY INDICATOR That Predicts Every Mega Move | Asset or timeframe is missing from the rule, so no market data can be selected. | Still blocked (rule). |

## 3. Rule needs two sequential positions — 1 spec

| Spec id | Channel | Claim text (one line) | Exact missing piece | State after this pass |
| --- | --- | --- | --- | --- |
| `ccef35102b853e9f` | Quantified Strategies | A Crude Oil Trading Strategy: Weakness And Rebound | Two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec. | Still blocked (rule). USO daily data is now stored. |

## 4. Index-inclusion event — 1 spec

| Spec id | Channel | Claim text (one line) | Exact missing piece | State after this pass |
| --- | --- | --- | --- | --- |
| `4780868ba7dbd38f` | Quantified Strategies | What Happens to Stocks When They Are Added to the Nasdaq-100? | Needs a historical Nasdaq-100 additions calendar and stock data for each added constituent; QQQ is not the stock being added. | Still blocked (rule/data). No honest block was built because the event dates and added stock are not stored. |

## 5. Missing intraday, futures or order-flow data — 8 specs

| Spec id | Channel | Claim text (one line) | Exact missing piece | State after this pass |
| --- | --- | --- | --- | --- |
| `1476abb0f1665be8` | 投机实验室 | Fabio 的 IVB 订单流策略（三套） | QQQ 1m covers only 2026 and misses two sessions; no NQ 1m, order-flow or options data; value-area window and open/initial-balance definition also need fixing. | Still blocked (data). |
| `4a2d64586f793f45` | The Rumers | If I Could Only Trade ONE Strategy… This Would Be It | No stored META 15m bars and no intraday series for META. | Still blocked (data). |
| `76c09414158d2a6f` | The Rumers | This One Indicator Spots Every Big Reversal (Simple & Proven) | No stored IWM 1h bars and no intraday series for IWM. | Still blocked (data). |
| `7c516c7303459e38` | 投机实验室 | 西班牙交易员 David 的 MACD 三背离策略，90天收益2200% | CME NQ futures 1m and 30s bars for 2026 are not stored; QQQ is not an allowed proxy. | Still blocked (data). |
| `7fbcd28d7060e30e` | 罗尼交易指南 | 12月28日 BTC 小时图承压回落，关注日内趋势线支撑做多 | No stored CL 1h bars. | Still blocked (data). |
| `b6c033757dba3b7f` | 罗尼交易指南 | 12月25日 比特币强势反弹近4000点，小周期回踩启动 | No stored CL weekly bars. | Still blocked (data). |
| `c6efdd89a6679b01` | The Rumers | This One Indicator Spots Every Big Reversal (Simple & Proven) | No stored IWM 1h bars and no intraday series for IWM. | Still blocked (data). |
| `c81acb0abd8f34c9` | 投机实验室 | Chris Creamer 订单流策略，连胜31天 | 173 of 293 QQQ 5m sessions are missing (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs MNQ futures volume, not QQQ shares. | Still blocked (data). |

## 6. Missing daily data and exit/entry blocks — 5 specs now ready and run

| Spec id | Channel | Claim text (one line) | Exact missing piece before this pass | Result after this pass |
| --- | --- | --- | --- | --- |
| `1162491b1c5cf85a` | Quantified Strategies | Does Short Selling Work Better in Bear Markets? A Backtest | No close-after-N-bars exit block (`time_exit`); SPY daily was routed to 60 days of 5m data instead of full daily history. | Ran on SPY daily 1993-2026: 1,126 trades, return -73.67%, random-control percentile 0.45. |
| `1b3648078f29bd3e` | Quantified Strategies | The Santa Claus Rally In Stocks | No calendar entry/exit blocks for third Friday of December and third trading day of January. | Ran on SPY daily 1993-2026: 33 trades, return +8.45%, random-control percentile 0.67. |
| `f96f6f1403e3a74a` | Quantified Strategies | A 24-Hour Trading Strategy in USO (#CL - WTI) | No futures-expiration entry/exit blocks; the quoted 0.15% was a reported result, not a price target. | Ran on SPY daily 1993-2026: 400 trades, return -48.74%, random-control percentile 0.035. |
| `943188fcdb64b070` | Quantified Strategies | A 24-Hour Trading Strategy in USO (#CL - WTI) | No USO daily data, no futures-expiration entry block, no one-bar time exit. | Ran on USO daily 2006-2026: 247 trades, return +16.07%, random-control percentile 0.925. |
| `526f7564a50744c0` | Quantified Strategies | Gold’s December–January Rally: What the Backtest Shows | No GLD daily data and no calendar entry/exit blocks (first trading day after Dec 15 and after Jan 15). | Ran on GLD daily 2004-2026: 23 trades, return +17.34%, random-control percentile 0.78. |

## 7. Missing gold daily data — 1 spec still blocked by its rule

| Spec id | Channel | Claim text (one line) | Exact missing piece | State after this pass |
| --- | --- | --- | --- | --- |
| `0665fe0baeeda459` | 罗尼交易指南 | 12月25日 比特币强势反弹近4000点，小周期回踩启动 | No stored GOLD daily data. GLD daily is now stored as the gold proxy, but the claim entry text gives no executable buy or sell action. | Still blocked (rule); data blocker cleared. |

## Honest limits from this pass

- `4780868ba7dbd38f` (Nasdaq-100 additions) stays blocked: no historical additions calendar and no constituent stock series are stored.
- `ccef35102b853e9f` (two-leg crude-oil reversal) stays blocked: the engine runs one position with one exit rule per spec; splitting the rule would invent a second test not in the claim.
- `4285d4e62ac719ae` and `0665fe0baeeda459` stay blocked: their entry text describes market behavior but gives no executable entry action.
- Intraday, futures and order-flow gaps are unchanged. No new data source was added; GLD and USO came from the existing Yahoo/yfinance daily source.
- Monetization/scoring thresholds, costs, stops and the multiple-testing rule were not edited. The multiple-testing count rose naturally from 14 to 19 because 5 more specs produced results.
