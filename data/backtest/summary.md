# Backtest summary

Generated: 2026-12-29T05:06:17+00:00. Sorted by random-control percentile (high to low); blocked and unrun specs are last.
Total specs: 15; done: 7; blocked: 8; not run: 0.

| claim_id | channel | asset | timeframe | rule_source | trades | win rate | profit factor | total return | max drawdown | random-control percentile | in-sample return | out-of-sample return | status |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 93f4fb89a10d5b58 | 投机实验室 | BTC-USD | 1d | mixed | 137 | 76.64% | 1.53 | 14.89% | 4.20% | 96.0% | 7.34% | 7.04% | done |
| 242f92a1d357b3f2 | 投机实验室 | TSLA | 1d | mixed | 35 | 25.71% | 1.97 | 28.31% | 13.04% | 75.5% | 35.61% | -5.38% | done |
| 447493867ff60685 | 投机实验室 | TSLA | 1d | mixed | 35 | 25.71% | 1.97 | 28.31% | 13.04% | 75.5% | 35.61% | -5.38% | done |
| a5db66a995619ea6 | 投机实验室 | BTC-USD | 4h | mixed | 271 | 45.39% | 0.85 | -13.50% | 20.88% | 66.5% | -15.11% | 1.90% | done |
| 0ea51420353dde27 | 投机实验室 | BTC-USD | 15m | mixed | 3272 | 34.63% | 0.60 | -96.56% | 96.62% | 44.0% | -90.26% | -64.69% | done |
| df5415f05762e4e7 | 投机实验室 | BTC-USD | 1d | mixed | 1260 | 76.35% | 1.10 | 34.28% | 17.92% | 41.5% | 50.32% | -10.90% | done |
| 2aa9e63198d017e3 | 投机实验室 | BTC-USD | 1h | mixed | 131 | 47.33% | 0.69 | -13.93% | 18.97% | 36.5% | -13.14% | -0.91% | done |
| 095734a56b55dcf5 | 投机实验室 | BTC-USD | 1d | quoted | — | — | — | — | — | — | — | — | blocked |
| 1476abb0f1665be8 | 投机实验室 | QQQ | 1m | quoted | — | — | — | — | — | — | — | — | blocked |
| 38c841fa9b3a680e | 罗尼交易指南 | BTC-USD | 4h | quoted | — | — | — | — | — | — | — | — | blocked |
| 46fa43b22ad6b20d | 投机实验室 | BTC-USD | 1h | quoted | — | — | — | — | — | — | — | — | blocked |
| 609b561528766b13 | 投机实验室 | BTC-USD | 15m | quoted | — | — | — | — | — | — | — | — | blocked |
| 6d2989961b8af214 | 投机实验室 | SPY, QQQ | 1d | quoted | — | — | — | — | — | — | — | — | blocked |
| 7c516c7303459e38 | 投机实验室 | NQ | 1m | quoted | — | — | — | — | — | — | — | — | blocked |
| c81acb0abd8f34c9 | 投机实验室 | QQQ | 5m | quoted | — | — | — | — | — | — | — | — | blocked |

## Blocked specs (not tested)

- `095734a56b55dcf5` [rule]: Transcript still leaves exact executable thresholds undefined: knife-catch key-support zones are discretionary (structure/supply-demand/Fib/trendline/prior highs-lows) with no numeric large-down-day or huge-volume threshold, and the RSI/volume divergence rule does not fix the divergence lookback, confirmation bar, stop, target or holding time.
- `1476abb0f1665be8` [data]: Missing stored data: QQQ 1m covers only 2026 (two 2026 sessions missing) and there is no NQ 1m, order-flow or options data; the value-area window and open/initial-balance definition also need exact fixing.
  - needed: QQQ 1m bars for 2026-01-02..2026-12-28, including the missing sessions 2026-02-02 and 2026-02-03 (and any earlier QQQ 1m history the rule needs).
  - needed: NQ futures 1m bars for the same window if the rule uses futures open/initial balance.
  - needed: Order-flow (bid/ask or delta/tape) or options data if the IVB filters need them; no proxy data.
- `38c841fa9b3a680e` [rule]: Transcript is discretionary chart commentary: the M2/trendline/neckline, swing anchors and measured-move target for the M-head are not defined with numeric rules or a fixed lookback, so no reproducible entry/stop/target can be fixed without guessing.
- `46fa43b22ad6b20d` [rule]: Transcript describes the custom 'volume support/resistance' indicator only qualitatively and does not define its pivot detection or the exact support/resistance line-selection rule, so the stop and resistance levels cannot be fixed without guessing.
- `609b561528766b13` [rule]: Transcript names BOS, CHoCH, order blocks and the 'lower half of the range' but does not define swing pivots, break/close confirmation, order-block detection, or how the range midpoint is measured; exact trade rules cannot be fixed without guessing.
- `6d2989961b8af214` [rule]: Transcript gives lines, confirmation and sizing but not the exact numeric test for a 'quick/large' rejection at resistance, how many touches/lookback define a valid line, or how the 'next line above' target is selected; no executable signal can be fixed without guessing.
- `7c516c7303459e38` [data]: Missing stored data: CME NQ futures 1m and 30s bars for 2026 are not in the repo; QQQ is not an allowed proxy.
  - needed: CME NQ futures 1m bars for 2026-01-01..2026-12-28.
  - needed: CME NQ futures 30s bars for 2026-01-01..2026-12-28 if the rule card uses 30s confirmation; no QQQ proxy.
- `c81acb0abd8f34c9` [data]: Missing stored data: 173 of 293 QQQ 5m sessions in 2025-10-28..2026-12-28 are absent (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) futures volume, not QQQ shares.
  - needed: QQQ 5m bars with reliable volume for all sessions 2025-10-28..2026-12-28 (currently 120 of 293 sessions; gap 2026-01-26..2026-10-01).
  - needed: Micro E-mini Nasdaq-100 (MNQ) futures 5m volume for the same window for the 20k-contract filter; no proxy data.

No result is investment advice. See `docs/backtest-methods.md` for limits and multiple-testing caveats.
