# Test priority queue

Generated: 2027-01-02T08:10:40+00:00 from `data/claims/clusters.json`. Generated file: do not edit by hand.

Cross-video idea window: **14 days**. The priority order only changes which cluster gets a spec next. It never changes the scoring thresholds or how a result is scored. Credible creators have no per-channel cap; non-credible creators keep an 8-rule cap; the batch cap is 40 new specs per run.

## Owner rule

> Owner rule: "If a youtuber is credible, do test them all. If a YouTuber is non-credible, you can just ignore some claims and only test a few you feel useful."

- **Credible creators** (forward band red at any horizon, or gray/red backtest band): no per-channel cap. Test every complete cluster that is not already tested and not held back.
- **Non-credible creators** (black backtest band and no red forward band): keep the 8 tested-rule cap per channel, new ideas only, and keep black-band repeats held back.
- A black creator can earn more tests if its forward band turns red: it then counts as credible and gets all its complete clusters tested.
- Batch cap: **40** new specs per run (one job per workflow, under the 8-job Actions limit).

### Credible creators

- Jonee de Leon
- Darthh/NasdaqBacktests
- LiberatedStockTrader
- The Algorithmic Advantage
- Algorithmic Trading With Jeff Swanson
- Critical Trading
- Financial Wisdom
- The Inner Circle Trader
- Project Trade
- Pursuit of Edge
- PyQuant News
- Quantified Strategies
- Ali Casey | StatOasis
- The Rumers
- Trading to Freedom
- Rayner Teo
- Project Trade
- Whitman Trading
- HangukQuant Research
- Day Trading Geek
- Laofeng Trading
- Trade with Pat

### Non-credible creators

- Algomatic Trading Database
- 罗尼交易指南
- 投机实验室
- 已泰

## Priority order

1. **Front (front: forward band red at any horizon, or backtest band red or gray with tested claims):** creators whose forward band is red at any horizon, or whose backtest band is red or gray with an existing scorecard row.
2. **Next:** creators with no verdict yet (no scorecard row or zero tested claims and not forward-red).
3. **Last:** creators whose backtest band is black. A black-band creator gets a spec only for a new idea; a cluster whose idea repeats an already tested rule is held back.

## Totals

- Clusters total: 487
- Clusters eligible (complete rule): 460
- Clusters waiting for a spec: 114
- Clusters already covered by an existing spec (same cluster): 335
- **Specs skipped because the creator has a black band and the idea repeats:** 11
- Incomplete clusters (not eligible): 27

## Creators that move to the front

- None

Skipped now because the creator has a black band and the idea repeats: **11**.

## Queue per creator

| Creator | Credible? | Backtest band | Tested claims | Forward red? | Tier | Clusters | Eligible | Waiting | Held back (black repeat) | Already tested cluster | Incomplete |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Jonee de Leon | yes | gray | 2 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Darthh/NasdaqBacktests | yes | gray | 1 | no | - | 0 | 0 | 0 | 0 | 0 | 0 |
| LiberatedStockTrader | yes | gray | 2 | no | - | 0 | 0 | 0 | 0 | 0 | 0 |
| The Algorithmic Advantage | yes | gray | 1 | no | 0 | 2 | 2 | 0 | 0 | 2 | 0 |
| Algorithmic Trading With Jeff Swanson | yes | gray | 2 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Critical Trading | yes | gray | 2 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Financial Wisdom | yes | gray | 2 | no | 0 | 6 | 6 | 0 | 0 | 6 | 0 |
| The Inner Circle Trader | yes | gray | 0 | yes | 0 | 2 | 2 | 0 | 0 | 2 | 0 |
| Project Trade | yes | gray | 2 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Pursuit of Edge | yes | gray | 2 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| PyQuant News | yes | black | 9 | yes | 0 | 19 | 18 | 0 | 0 | 18 | 1 |
| Quantified Strategies | yes | black | 50 | yes | 0 | 73 | 71 | 0 | 0 | 71 | 2 |
| Ali Casey | StatOasis | yes | gray | 4 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| The Rumers | yes | black | 8 | yes | 0 | 32 | 32 | 0 | 0 | 32 | 0 |
| Trading to Freedom | yes | gray | 1 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Rayner Teo | yes | gray | 2 | no | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Project Trade | yes | gray | 2 | no | 0 | 13 | 0 | 0 | 0 | 0 | 13 |
| Whitman Trading | yes | gray | 1 | no | 0 | 6 | 6 | 0 | 0 | 6 | 0 |
| HangukQuant Research | yes | gray | 0 | no | - | 0 | 0 | 0 | 0 | 0 | 0 |
| Day Trading Geek | yes | gray | 0 | no | 1 | 2 | 2 | 0 | 0 | 2 | 0 |
| Laofeng Trading | yes | gray | 0 | no | 1 | 19 | 19 | 0 | 0 | 19 | 0 |
| Trade with Pat | yes | gray | 0 | no | 1 | 1 | 1 | 0 | 0 | 1 | 0 |
| Algomatic Trading Database | no | black | 5 | no | 2 | 17 | 14 | 0 | 0 | 14 | 3 |
| 罗尼交易指南 | no | black | 3 | no | 2 | 20 | 20 | 0 | 0 | 20 | 0 |
| 投机实验室 | no | black | 38 | no | 2 | 259 | 259 | 114 | 11 | 134 | 0 |
| 已泰 | no | black | 3 | no | 2 | 8 | 8 | 0 | 0 | 8 | 0 |

## Open question

The cross-video idea match still uses the exact normalized rule text. Paraphrases of the same rule from one creator therefore count as separate ideas and separate clusters. We keep this exact match for now; loosening it is an open question for a later change, not part of this pass.
