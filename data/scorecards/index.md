# Channel scorecards (Phase 5)

Computed on 2026-12-29 from `data/backtest/summary.json`. Generated file: do not edit by hand. Rules: `docs/scoring.md`.

Minimum tested claims: 3; minimum total trades: 100; multiple-testing attempts N: 41.

| Channel | Channel ID | Tested claims | Total trades | Score | Band | Reason |
| --- | --- | ---: | ---: | ---: | --- | --- |
| PyQuant News | web-pyquantnews | 3 | 2011 | 41.87 | gray | Gray: score 41.87 is between the 40 black threshold and the 65 red threshold, so there is no clear signal. |
| The Rumers | UCehQbRD_hqaurXYn0rFyNYA | 2 | 188 | 36.17 | gray | Gray: 2 tested claims (minimum 3) and 188 total trades (minimum 100) are too small a sample. |
| Quantified Strategies | web-quantifiedstrategies | 7 | 2834 | 22.12 | black | Black: score 22.12 is below the 40 black threshold across 7 tested claims and 2834 trades. |
| 罗尼交易指南 | UCWRAtzLosbGhVt4-fDDSNPw | 3 | 2353 | 6.95 | black | Black: score 6.95 is below the 40 black threshold across 3 tested claims and 2353 trades after a 5-point duplicate-rule penalty. |
| 投机实验室 | UCjQfmtuNPsHXVMhK74hFpog | 19 | 25332 | 2.38 | black | Black: score 2.38 is below the 40 black threshold across 19 tested claims and 25332 trades after a 10-point duplicate-rule penalty. |
| The Algorithmic Advantage | web-algoadvantage | 0 | 0 | — | gray | Gray: 0 tested claims (minimum 3) and 0 total trades (minimum 100) are too small a sample. |
| Algomatic Trading Database | web-algomatictrading | 0 | 0 | — | gray | Gray: 0 tested claims (minimum 3) and 0 total trades (minimum 100) are too small a sample. |
| HangukQuant Research | web-hangukquant | 0 | 0 | — | gray | Gray: 0 tested claims (minimum 3) and 0 total trades (minimum 100) are too small a sample. |

No list is published from this file. Gray is the default when a channel has too few tested claims or total trades. See `docs/scoring.md` for all rules.
