# Backtest summary

Generated: 2026-12-29T04:42:24+00:00. Sorted by random-control percentile (high to low); blocked and unrun specs are last.
Total specs: 15; done: 5; blocked: 10; not run: 0.

| claim_id | channel | asset | timeframe | trades | win rate | profit factor | total return | max drawdown | random-control percentile | in-sample return | out-of-sample return | status |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 93f4fb89a10d5b58 | 投机实验室 | BTC-USD | 1d | 137 | 76.64% | 1.53 | 14.89% | 4.20% | 96.0% | 7.34% | 7.04% | done |
| a5db66a995619ea6 | 投机实验室 | BTC-USD | 4h | 271 | 45.39% | 0.85 | -13.50% | 20.88% | 66.5% | -15.11% | 1.90% | done |
| 0ea51420353dde27 | 投机实验室 | BTC-USD | 15m | 3272 | 34.63% | 0.60 | -96.56% | 96.62% | 44.0% | -90.26% | -64.69% | done |
| df5415f05762e4e7 | 投机实验室 | BTC-USD | 1d | 1260 | 76.35% | 1.10 | 34.28% | 17.92% | 41.5% | 50.32% | -10.90% | done |
| 2aa9e63198d017e3 | 投机实验室 | BTC-USD | 1h | 131 | 47.33% | 0.69 | -13.93% | 18.97% | 36.5% | -13.14% | -0.91% | done |
| 095734a56b55dcf5 | 投机实验室 | BTC-USD | 1d | — | — | — | — | — | — | — | — | blocked |
| 1476abb0f1665be8 | 投机实验室 | QQQ | 1m | — | — | — | — | — | — | — | — | blocked |
| 242f92a1d357b3f2 | 投机实验室 | TSLA | 1d | — | — | — | — | — | — | — | — | blocked |
| 38c841fa9b3a680e | 罗尼交易指南 | BTC-USD | 4h | — | — | — | — | — | — | — | — | blocked |
| 447493867ff60685 | 投机实验室 | TSLA | 1d | — | — | — | — | — | — | — | — | blocked |
| 46fa43b22ad6b20d | 投机实验室 | BTC-USD | 1h | — | — | — | — | — | — | — | — | blocked |
| 609b561528766b13 | 投机实验室 | BTC-USD | 15m | — | — | — | — | — | — | — | — | blocked |
| 6d2989961b8af214 | 投机实验室 | SPY, QQQ | 1d | — | — | — | — | — | — | — | — | blocked |
| 7c516c7303459e38 | 投机实验室 | NQ | 1m | — | — | — | — | — | — | — | — | blocked |
| c81acb0abd8f34c9 | 投机实验室 | QQQ | 5m | — | — | — | — | — | — | — | — | blocked |

## Blocked specs (not tested)

- `095734a56b55dcf5`: Missing the exact key-support definition, confirmation/volume filter, stop, target and holding time; the claim is conceptual and cannot be fixed without guessing.
- `1476abb0f1665be8`: Missing the exact value-area window and open/initial-balance definition; QQQ 1m only starts in 2026 (240 of 242 sessions), and no NQ 1m or order-flow/options data are stored.
- `242f92a1d357b3f2`: Missing the buy setup/entry trigger, the ADR lookback period, and whether the trailing exit uses the 10-day or 20-day moving average.
- `38c841fa9b3a680e`: Missing pinned-down M2 trendline/neckline and head-and-shoulders measured-move rules plus swing/range lookback; the M2 definition is discretionary.
- `447493867ff60685`: Missing the buy setup/entry trigger, the exact ADR lookback, and whether the trailing exit uses the 10-day or 20-day moving average.
- `46fa43b22ad6b20d`: Missing the custom 'volume support/resistance' indicator definition, its pivot rule, and the trough-size filter (3x vs 5x); the stop and resistance levels cannot be fixed without guessing.
- `609b561528766b13`: Missing exact swing/BOS/CHoCH and order-block detection rules and how the 'lower half of the range' is measured; the order-block rule cannot be fixed without guessing.
- `6d2989961b8af214`: Missing the entry signal, stop placement, and 'next line above' definition; the quote only fixes position sizing, so no trade rule can be tested.
- `7c516c7303459e38`: Missing NQ futures 1m and 30s bars; the repo only has QQQ 1m for 2026, and no proxy is allowed.
- `c81acb0abd8f34c9`: Missing 173 of 293 QQQ 5m sessions and all QQQ 5m history before 2025-10; value-area/POC needs reliable volume, and the 20k-contract filter is micro NQ futures, not QQQ shares.

No result is investment advice. See `docs/backtest-methods.md` for limits and multiple-testing caveats.
