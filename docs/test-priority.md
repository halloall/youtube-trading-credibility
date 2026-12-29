# Test priority queue

Generated: 2026-12-29T16:06:53+00:00 from `data/claims/clusters.json`. Generated file: do not edit by hand.

Cross-video idea window: **14 days**. The priority order only changes which cluster gets a spec next. It never changes the scoring thresholds, the 8-per-channel cap, or how a result is scored.

## Priority order

1. **Front (front: forward band red at any horizon, or backtest band red or gray with tested claims):** creators whose forward band is red at any horizon, or whose backtest band is red or gray with an existing scorecard row.
2. **Next:** creators with no verdict yet (no scorecard row or zero tested claims and not forward-red).
3. **Last:** creators whose backtest band is black. A black-band creator gets a spec only for a new idea; a cluster whose idea repeats an already tested rule is held back.

## Totals

- Clusters total: 303
- Clusters eligible (complete rule): 298
- Clusters waiting for a spec: 231
- Clusters already covered by an existing spec (same cluster): 18
- **Specs skipped because the creator has a black band and the idea repeats:** 49
- Incomplete clusters (not eligible): 5

## Creators that move to the front

- Algomatic Trading Database
- The Algorithmic Advantage
- PyQuant News
- Quantified Strategies
- The Rumers

Skipped now because the creator has a black band and the idea repeats: **49**.

## Queue per creator

| Creator | Backtest band | Tested claims | Forward red? | Tier | Clusters | Eligible | Waiting | Held back (black repeat) | Already tested cluster | Incomplete |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Algomatic Trading Database | gray | 0 | yes | 0 | 12 | 10 | 4 | 0 | 6 | 2 |
| The Algorithmic Advantage | gray | 0 | yes | 0 | 2 | 2 | 2 | 0 | 0 | 0 |
| PyQuant News | gray | 3 | yes | 0 | 15 | 14 | 7 | 0 | 7 | 1 |
| Quantified Strategies | black | 7 | yes | 0 | 55 | 53 | 37 | 16 | 0 | 2 |
| The Rumers | gray | 2 | yes | 0 | 9 | 9 | 4 | 0 | 5 | 0 |
| HangukQuant Research | gray | 0 | no | - | 0 | 0 | 0 | 0 | 0 | 0 |
| 罗尼交易指南 | black | 3 | no | 2 | 12 | 12 | 5 | 7 | 0 | 0 |
| 投机实验室 | black | 19 | no | 2 | 198 | 198 | 172 | 26 | 0 | 0 |

## Open question

The cross-video idea match still uses the exact normalized rule text. Paraphrases of the same rule from one creator therefore count as separate ideas and separate clusters. We keep this exact match for now; loosening it is an open question for a later change, not part of this pass.
