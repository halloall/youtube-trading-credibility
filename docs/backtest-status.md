# Backtest status and blocked-spec reports (2026-12-29)

## Priority-queue pass (2026-12-29, after cross-video idea dedup)

`data/backtest/summary.json`: **71 specs** = **41 done**, **4 no signal**, **26 blocked**, **0 not run**. Multiple-testing count: **41** (was 34). This pass added **20 new spec files** (7 ready + 13 blocked) from the front creators, within the unchanged caps (8 per channel, 20 total). No scoring threshold, cap, or forward rule changed.

Bands after this pass (thresholds unchanged): **no channel changed band**. Quantified Strategies stays **black**, score 22.12 (was 18.35), tested claims 7 (was 5), trades 2,834. PyQuant News stays **gray**, now with 3 tested claims and score 41.87 (was 0 tested claims, no score; 41.87 is between the 40 black and 65 red thresholds). The Rumers stays gray with 2 tested claims; Algomatic Trading Database, The Algorithmic Advantage and HangukQuant Research stay gray with 0 tested claims. Forward bands were rebuilt and are unchanged.

Front creators that moved: Quantified Strategies (5 to 7 tested claims, score 18.35 to 22.12, still black) and PyQuant News (0 to 3 tested claims, first real score 41.87, still gray). Algomatic Trading Database, The Algorithmic Advantage and The Rumers added no new tested claim this pass.

### New ready specs run (all 7 use the documented default path and show the badge)

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `1d4909dc59397bb2` | Quantified Strategies | QQQ / 1d | 323 | -19.08% | 63.5% | yes |
| `c495056adf96b2e5` | Quantified Strategies | SPY / 1d | 682 | -24.60% | 53.0% | yes |
| `bc70096a4b6f2493` | Quantified Strategies | SPY / 1d | 17 | -1.33% | 47.0% | no (<20 trades) |
| `35f79339ad39c787` | PyQuant News | AAPL / 1d | 395 | -61.36% | 1.0% | yes |
| `1f8dcaf0f4b7d1c0` | PyQuant News | AAPL / 1d | 1,527 | -100.00% | 1.0% | yes |
| `318537e983c70a24` | PyQuant News | BTC-USD / 1d | 9 | -9.06% | 9.5% | no (<20 trades) |
| `2e947d69150d8010` | PyQuant News | SPY / 1d | 89 | +29.64% | 33.0% | yes |

Small engine blocks added with tests for real rules: entry `ema_vs_past`, `rolling_vwap_discount`, `demarker`, `close_lowest`; exit `rsi_exit`, `macd_cross_exit`, `ma_cross_exit`, `prev_high_exit`. Also fixed walk-forward split time rounding for daily files stored as `datetime64[s]`. No default value was added to change a stated rule; defaults cover only unstated stop, entry timing, missing exit (5-bar hold) or example MA/MACD settings and are listed in each spec's `defaults:` map.

### New blocked specs (13, not tested)

| Spec id | Channel | Blocker | Reason |
| --- | --- | --- | --- |
| `a007832cdf55d720` | Quantified Strategies | rule | Entry needs a band defined earlier in the article; the band formula/value is not in the claim. |
| `b20b3bed1dd401f8` | Quantified Strategies | rule | Entry says "buys weakness" with no numeric RSI threshold or executable entry. |
| `f7b257ac02d48bb2` | Quantified Strategies | rule | Modified Turtle excerpt gives no breakout lookback, long-average period or exit. |
| `34886288fa24e0e4` | Quantified Strategies | data | VIX breakout threshold is not stated and VIX data is not stored; exit is 11:30 on entry day. |
| `9ff1a89390a267ad` | Quantified Strategies | rule | Mixes two opposite SMA-cross studies with unstated SMA periods and holding-period length. |
| `e7c0dd3354c26112` | PyQuant News | rule | Extracted text is code-template prose with no entry price, signal or exit. |
| `99f40652e5f09068` | PyQuant News | rule | Long-term SMA period is not stated; extracted quote stops at short_period 50. |
| `c0db376fafd2b387` | PyQuant News | rule | Trades long TLT and short SPY at the same time; engine supports one position per spec. |
| `3122c5dca91047d0` | Algomatic Trading Database | indicator | Custom ProRealCode RSI Divergence indicator [3, 40, 70, 20]; no such block. |
| `4db51ce26cac1524` | Algomatic Trading Database | rule | Bullet summary only; no numeric entry, exit, stop or timeframe. |
| `6bfc9527805424f0` | Algomatic Trading Database | indicator | Needs MACD histogram hook and Hull Moving Average; engine has neither. |
| `e6f037e942fc87b0` | Algomatic Trading Database | indicator | Custom ProRealCode RSI Divergence indicator [3, 40, 70, 20]; no such block. |
| `f6f28751b9f7c62d` | Algomatic Trading Database | rule | Exit says high "X days ago"; X is a placeholder, not a number. |

### Clusters still waiting per channel (after this pass)

- Algomatic Trading Database: 4 waiting (plus 2 incomplete, 6 already covered by specs including blocked ones)
- The Algorithmic Advantage: 2 waiting
- PyQuant News: 7 waiting (plus 1 incomplete)
- Quantified Strategies: 37 waiting (plus 16 black-band repeats held back, 2 incomplete)
- The Rumers: 4 waiting
- HangukQuant Research: 0 waiting
- 罗尼交易指南: 5 waiting (plus 7 black-band repeats held back)
- 投机实验室: 172 waiting (plus 26 black-band repeats held back)

Total waiting: **231**; already tested clusters: **18**; black-band repeats held back: **49**; incomplete: **5**.

---


## Status after the default-interpretation pass (previous run)

`data/backtest/summary.json`: **51 specs** = **34 done**, **4 no signal**, **13 blocked**, **0 not run**. Multiple-testing count: **34** (was 23).

Tested claims by channel (from `data/scorecards/index.json`, counted claims only): Quantified Strategies 5, 投机实验室 19 (8 used defaults), 罗尼交易指南 3 (0 counted defaults; `38c841fa9b3a680e` has 11 trades and is not counted), The Rumers 2 (both used defaults), The Algorithmic Advantage 0, Algomatic Trading Database 0, HangukQuant Research 0, PyQuant News 0. Total tested claims: **29** (was 19). Total counted trades: **29,702** (was 10,196).

Bands after this pass (thresholds unchanged): Quantified Strategies black 18.35; 投机实验室 black 2.38 (was 13.52; 8 default claims counted); 罗尼交易指南 black 6.95 (unchanged, 38c default claim had fewer than 20 trades); The Rumers gray 36.17 with 2 tested claims (needs at least 3). The other four zero-claim channels stay gray because this repo has no blocked specs of these two causes for them.

## Default-interpretation batch: 11 specs unblocked and run

All 11 used `interpretation: default` with a visible `defaults:` map. The 9 rule-ambiguity specs kept their extracted asset/timeframe. The 2 missing-asset The Rumers specs used QQQ (the channel's usual asset: 62 stored claims) with the spec timeframe (15m and 1h, resampled from stored QQQ 5m); the 3 missing-asset 投机实验室 stock/price-action specs defaulted to SPY daily and say so in the spec and rule card. Costs/stops stay on: 0.05% fee per side, 1 tick slippage, 1% risk, 1x cap, 200 random runs.

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? | Band effect |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `095734a56b55dcf5` | 投机实验室 | BTC-USD / 1d | 166 | -29.66% | 13.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `38c841fa9b3a680e` | 罗尼交易指南 | BTC-USD / 4h | 11 | +1371.50% | 53.5% | no (<20 trades) | stays black; score 6.95; this claim not counted (<20 trades) |
| `46fa43b22ad6b20d` | 投机实验室 | BTC-USD / 1h | 88 | -13.44% | 20.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `609b561528766b13` | 投机实验室 | BTC-USD / 15m | 12360 | -100.00% | 0.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `6d2989961b8af214` | 投机实验室 | SPY / 1d | 869 | -70.21% | 21.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `934503589fb9492a` | 投机实验室 | BTC-USD / 5m | 4107 | -99.35% | 0.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `67fe9990807db390` | 投机实验室 | SPY / 1d | 450 | -8.15% | 8.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `ac6a588f1f217c38` | 投机实验室 | SPY / 1d | 375 | -32.68% | 6.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | 138 | -6.92% | 67.0% | yes | stays gray; score 36.17, 2 tested claims (<3), 2 default |
| `c89b981149f808b9` | 投机实验室 | SPY / 1d | 903 | -88.20% | 11.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | 50 | -3.72% | 53.0% | yes | stays gray; score 36.17, 2 tested claims (<3), 2 default |

## Full spec table (51 specs)

| Spec id | Channel | Asset / timeframe | Status | Trades | Return | Random pctl | Interpretation | One-line result or reason |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `93f4fb89a10d5b58` | 投机实验室 | BTC-USD / 1d | done | 137 | +14.89% | 96.0% | literal | 137 trades, return +14.89%, random percentile 96.0% |
| `90d132fdb617a4eb` | 罗尼交易指南 | BTC-USD / 4h | done | 391 | -8.46% | 95.0% | literal | 391 trades, return -8.46%, random percentile 95.0% |
| `c2b4d90956af2376` | 投机实验室 | BTC-USD / 1d | done | 64 | +4.76% | 93.0% | literal | 64 trades, return +4.76%, random percentile 93.0% |
| `943188fcdb64b070` | Quantified Strategies | USO / 1d | done | 247 | +16.07% | 92.5% | literal | 247 trades, return +16.07%, random percentile 92.5% |
| `44180427e6edbc57` | 投机实验室 | BTC-USD / 4h | done | 1 | +1.54% | 82.5% | literal | 1 trades, return +1.54%, random percentile 82.5% |
| `6c1d84ff8f2ff1fb` | 投机实验室 | BTC-USD / 4h | done | 1 | +1.54% | 82.5% | literal | 1 trades, return +1.54%, random percentile 82.5% |
| `16de0bd7621a1d1e` | 投机实验室 | BTC-USD / 4h | done | 507 | +84.04% | 78.0% | literal | 507 trades, return +84.04%, random percentile 78.0% |
| `526f7564a50744c0` | Quantified Strategies | GLD / 1d | done | 23 | +17.34% | 78.0% | literal | 23 trades, return +17.34%, random percentile 78.0% |
| `242f92a1d357b3f2` | 投机实验室 | TSLA / 1d | done | 35 | +28.31% | 75.5% | literal | 35 trades, return +28.31%, random percentile 75.5% |
| `447493867ff60685` | 投机实验室 | TSLA / 1d | done | 35 | +28.31% | 75.5% | literal | 35 trades, return +28.31%, random percentile 75.5% |
| `0ab8021fcb04eb4d` | 罗尼交易指南 | CL / 1d | done | 1199 | -98.64% | 73.5% | literal | 1199 trades, return -98.64%, random percentile 73.5% |
| `1b3648078f29bd3e` | Quantified Strategies | SPY / 1d | done | 33 | +8.45% | 67.0% | literal | 33 trades, return +8.45%, random percentile 67.0% |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | done | 138 | -6.92% | 67.0% | default | 138 trades, return -6.92%, random percentile 67.0% |
| `a5db66a995619ea6` | 投机实验室 | BTC-USD / 4h | done | 271 | -13.50% | 66.5% | literal | 271 trades, return -13.50%, random percentile 66.5% |
| `f4e64b9a6d77dce8` | 投机实验室 | BTC-USD / 1d | done | 51 | +0.98% | 65.0% | literal | 51 trades, return +0.98%, random percentile 65.0% |
| `38c841fa9b3a680e` | 罗尼交易指南 | BTC-USD / 4h | done | 11 | +1371.50% | 53.5% | default | 11 trades, return +1371.50%, random percentile 53.5% |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | done | 50 | -3.72% | 53.0% | default | 50 trades, return -3.72%, random percentile 53.0% |
| `cab3112311184766` | 投机实验室 | QQQ / 5m | done | 241 | -22.80% | 49.5% | literal | 241 trades, return -22.80%, random percentile 49.5% |
| `1162491b1c5cf85a` | Quantified Strategies | SPY / 1d | done | 1126 | -73.67% | 45.0% | literal | 1126 trades, return -73.67%, random percentile 45.0% |
| `0ea51420353dde27` | 投机实验室 | BTC-USD / 15m | done | 3272 | -96.56% | 44.0% | literal | 3272 trades, return -96.56%, random percentile 44.0% |
| `df5415f05762e4e7` | 投机实验室 | BTC-USD / 1d | done | 1260 | +34.28% | 41.5% | literal | 1260 trades, return +34.28%, random percentile 41.5% |
| `2aa9e63198d017e3` | 投机实验室 | BTC-USD / 1h | done | 131 | -13.93% | 36.5% | literal | 131 trades, return -13.93%, random percentile 36.5% |
| `59e8a56be6858dfd` | Algomatic Trading Database | SPY / 1d | done | 2 | -0.31% | 34.0% | literal | 2 trades, return -0.31%, random percentile 34.0% |
| `6d2989961b8af214` | 投机实验室 | SPY / 1d | done | 869 | -70.21% | 21.5% | default | 869 trades, return -70.21%, random percentile 21.5% |
| `46fa43b22ad6b20d` | 投机实验室 | BTC-USD / 1h | done | 88 | -13.44% | 20.5% | default | 88 trades, return -13.44%, random percentile 20.5% |
| `e51a061daccde2a2` | 投机实验室 | QQQ / 1d | done | 45 | -9.38% | 20.0% | literal | 45 trades, return -9.38%, random percentile 20.0% |
| `45e03c54e4d4f62c` | 罗尼交易指南 | CL / 1d | done | 763 | -93.18% | 18.0% | literal | 763 trades, return -93.18%, random percentile 18.0% |
| `095734a56b55dcf5` | 投机实验室 | BTC-USD / 1d | done | 166 | -29.66% | 13.0% | default | 166 trades, return -29.66%, random percentile 13.0% |
| `c89b981149f808b9` | 投机实验室 | SPY / 1d | done | 903 | -88.20% | 11.5% | default | 903 trades, return -88.20%, random percentile 11.5% |
| `67fe9990807db390` | 投机实验室 | SPY / 1d | done | 450 | -8.15% | 8.5% | default | 450 trades, return -8.15%, random percentile 8.5% |
| `ac6a588f1f217c38` | 投机实验室 | SPY / 1d | done | 375 | -32.68% | 6.5% | default | 375 trades, return -32.68%, random percentile 6.5% |
| `f96f6f1403e3a74a` | Quantified Strategies | SPY / 1d | done | 400 | -48.74% | 3.5% | literal | 400 trades, return -48.74%, random percentile 3.5% |
| `609b561528766b13` | 投机实验室 | BTC-USD / 15m | done | 12360 | -100.00% | 0.0% | default | 12360 trades, return -100.00%, random percentile 0.0% |
| `934503589fb9492a` | 投机实验室 | BTC-USD / 5m | done | 4107 | -99.35% | 0.0% | default | 4107 trades, return -99.35%, random percentile 0.0% |
| `36b0616e442cdbe1` | 投机实验室 | QQQ / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `458bc40e7e2b9c42` | 投机实验室 | BTC-USD / 4h | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `a705487a122f33fb` | 投机实验室 | QQQ / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `ce4a8e2b24fb74be` | 投机实验室 | BTC-USD / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | blocked | — | — | — | literal | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | blocked | — | — | — | literal | Missing stored data: QQQ 1m covers only 2026 (two 2026 sessions missing) and there is no NQ 1m, order-flow or options data; the value-area window and open/initial-balance definition also need exact fixing. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | blocked | — | — | — | literal | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | blocked | — | — | — | literal | Exit is tied to a Nasdaq-100 index-inclusion event; no historical additions calendar or constituent stock data is stored, and QQQ is not the stock being added. |
| `4a2d64586f793f45` | The Rumers | META / 15m | blocked | — | — | — | literal | No stored '15m' data for META; the engine has no intraday series for this asset. |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | blocked | — | — | — | literal | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | blocked | — | — | — | literal | Missing stored data: CME NQ futures 1m and 30s bars for 2026 are not in the repo; QQQ is not an allowed proxy. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | blocked | — | — | — | literal | No stored '1h' data for CL; the engine has no intraday series for this asset. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | blocked | — | — | — | literal | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | blocked | — | — | — | literal | No stored 'weekly' data for CL; the engine has no intraday series for this asset. |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | blocked | — | — | — | literal | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | blocked | — | — | — | literal | Missing stored data: 173 of 293 QQQ 5m sessions in 2025-10-28..2026-12-28 are absent (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) futures volume, not QQQ shares. |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | blocked | — | — | — | literal | Rule has two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec. |

## What stayed blocked (13) and why

### Order-flow or options data — 2

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | data | Missing stored data: QQQ 1m covers only 2026 (two 2026 sessions missing) and there is no NQ 1m, order-flow or options data; the value-area window and open/initial-balance definition also need exact fixing. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | rule | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |

### Index-inclusion calendar — 1

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | rule | Exit is tied to a Nasdaq-100 index-inclusion event; no historical additions calendar or constituent stock data is stored, and QQQ is not the stock being added. |

### Two sequential positions — 1

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | rule | Rule has two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec. |

### No stored price data — 7

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `4a2d64586f793f45` | The Rumers | META / 15m | data | No stored '15m' data for META; the engine has no intraday series for this asset. |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | data | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | data | Missing stored data: CME NQ futures 1m and 30s bars for 2026 are not in the repo; QQQ is not an allowed proxy. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | data | No stored '1h' data for CL; the engine has no intraday series for this asset. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | data | No stored 'weekly' data for CL; the engine has no intraday series for this asset. |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | data | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | data | Missing stored data: 173 of 293 QQQ 5m sessions in 2025-10-28..2026-12-28 are absent (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) futures volume, not QQQ shares. |

### No executable entry action — 2

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |

## Honest limits

- Default interpretations judge our documented reading as much as the creator's claim. Every default is a named constant in `src/backtest/defaults.py`, listed with its reason in `docs/backtest-methods.md`, and shown in each spec and rule card.
- The 8 counted 投机实验室 default claims lowered that channel score (13.52 to 2.38) and kept it black; the band logic and thresholds did not change. `38c841fa9b3a680e` (11 trades) is excluded by the existing fewer-than-20-trades rule, so 罗尼交易指南 is unchanged.
- The Rumers moved from 0 to 2 tested claims (188 trades) but stays gray because the threshold needs 3 tested claims; the per-channel 8-spec cap was not touched and no new cluster was promoted.
- The Algorithmic Advantage, Algomatic Trading Database, PyQuant News and HangukQuant Research stay gray with 0 tested claims; no blocked specs in this repo belong to those channels.
- No new data source was added and no look-ahead was used. Fees and slippage stay on.
