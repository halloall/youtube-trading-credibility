# Test priority queue

Generated: 2026-12-29T16:29:18+00:00 from `data/claims/clusters.json`. Generated file: do not edit by hand.

Cross-video idea window: **14 days**. The priority order only changes which cluster gets a spec next. It never changes the scoring thresholds or how a result is scored. Credible creators have no per-channel cap; non-credible creators keep an 8-rule cap; the batch cap is 40 new specs per run.

## Owner rule

> Owner rule: "If a youtuber is credible, do test them all. If a YouTuber is non-credible, you can just ignore some claims and only test a few you feel useful."

- **Credible creators** (forward band red at any horizon, or gray/red backtest band): no per-channel cap. Test every complete cluster that is not already tested and not held back.
- **Non-credible creators** (black backtest band and no red forward band): keep the 8 tested-rule cap per channel, new ideas only, and keep black-band repeats held back.
- A black creator can earn more tests if its forward band turns red: it then counts as credible and gets all its complete clusters tested.
- Batch cap: **40** new specs per run (one job per workflow, under the 8-job Actions limit).

### Credible creators

- Algomatic Trading Database
- The Algorithmic Advantage
- PyQuant News
- Quantified Strategies
- The Rumers
- HangukQuant Research

### Non-credible creators

- 罗尼交易指南
- 投机实验室

## Priority order

1. **Front (front: forward band red at any horizon, or backtest band red or gray with tested claims):** creators whose forward band is red at any horizon, or whose backtest band is red or gray with an existing scorecard row.
2. **Next:** creators with no verdict yet (no scorecard row or zero tested claims and not forward-red).
3. **Last:** creators whose backtest band is black. A black-band creator gets a spec only for a new idea; a cluster whose idea repeats an already tested rule is held back.

## Totals

- Clusters total: 303
- Clusters eligible (complete rule): 298
- Clusters waiting for a spec: 191
- Clusters already covered by an existing spec (same cluster): 104
- **Specs skipped because the creator has a black band and the idea repeats:** 3
- Incomplete clusters (not eligible): 5

## Creators that move to the front

- Algomatic Trading Database
- PyQuant News
- Quantified Strategies

Skipped now because the creator has a black band and the idea repeats: **3**.

## Queue per creator

| Creator | Credible? | Backtest band | Tested claims | Forward red? | Tier | Clusters | Eligible | Waiting | Held back (black repeat) | Already tested cluster | Incomplete |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Algomatic Trading Database | yes | gray | 1 | yes | 0 | 12 | 10 | 2 | 0 | 8 | 2 |
| The Algorithmic Advantage | yes | gray | 0 | yes | 0 | 2 | 2 | 0 | 0 | 2 | 0 |
| PyQuant News | yes | black | 6 | yes | 0 | 15 | 14 | 3 | 0 | 11 | 1 |
| Quantified Strategies | yes | black | 18 | yes | 0 | 55 | 53 | 9 | 0 | 44 | 2 |
| The Rumers | yes | gray | 2 | yes | 0 | 9 | 9 | 0 | 0 | 9 | 0 |
| HangukQuant Research | yes | gray | 0 | no | - | 0 | 0 | 0 | 0 | 0 | 0 |
| 罗尼交易指南 | no | black | 3 | no | 2 | 12 | 12 | 5 | 0 | 7 | 0 |
| 投机实验室 | no | black | 19 | no | 2 | 198 | 198 | 172 | 3 | 23 | 0 |

## Open question

The cross-video idea match still uses the exact normalized rule text. Paraphrases of the same rule from one creator therefore count as separate ideas and separate clusters. We keep this exact match for now; loosening it is an open question for a later change, not part of this pass.
