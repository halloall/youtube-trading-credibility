# Creator ranking by evidence

Part 1 has two views of the same 34 tracked channels (30 source-tracked channels plus 4 channels that now appear in forward calls):

- `site/creators.html` keeps the current **red / gray / black** label. The
  labels, thresholds, scores and reasons are not changed.
- `site/creators/ranking.html` ("Creators: ranked by evidence") measures
  skill, not activity. It has a **main ranked list** for channels with enough
  tested evidence and a separate **Too little evidence** table for the rest.
  Every channel stays visible, and the current label stays beside it.

The generated CSV is `data/scorecards/creator_rank.csv` (one row per channel:
both ranks, the evidence gate, every raw component, the component scores and
the one evidence score). Never edit it by hand. `site/creators/ranking.html`
is rendered by the normal site build.

```sh
.venv/bin/python scripts/scoring/build_creator_ranking.py
.venv/bin/python scripts/site/build_site.py
```

## Inputs (read-only)

Only stored repository files are read:

- `data/scorecards/index.json` for counted tested rules, counted trades, the
  counted claim rows and the current labels (`band` and `band_2bp`);
- `data/backtest/summary.json` and `data/claims/index.jsonl` for claim volume
  and stored-data coverage;
- `data/forward/summary.json` for forward calls and hit rates;
- `data/youtube/channels.yaml`, `data/youtube/sources.yaml` and the channel
  lists for the Part 1 universe.

No backtest result, spec, scorecard input, market data or label is rewritten.
No new data is fetched.

A channel's claims are matched by `channel_id` or exact channel name (deduped by
`claim_id`). Forward rows are matched by exact channel name first, then
`channel_id`. The universe is exactly the Part 1 universe: scorecard channels
plus extra tracked, forward and claims channels.

## Evidence gate and the two ranks

- **Main ranked list (`rank`)**: only channels with at least **3 counted tested
  rules** enter this list. They get main ranks 1, 2, 3, ...
- **Too little evidence**: channels with 0, 1 or 2 counted tested rules stay in
  the separate table and have no main rank (`rank` is blank in the CSV). They
  keep every raw number and their Evidence-only rank.
- **Evidence only (`evidence_only_rank`)**: the rank among all 34 channels by
  the evidence score alone, if the current labels and the evidence gate are
  ignored. It is the separate column that shows where the score disagrees with
  the black / red list. The current label is never used in the score.

The **main rank** is the gated list position. The **Evidence only** rank can
put a too-little-evidence channel above a main-list channel; that is the
disagreement the page names plainly.

## Metrics

For every channel:

- **Counted tested rules / counted trades**: the existing scorecard
  `tested_claims` and `total_trades` (done, at least 20 trades, non-duplicate).
- **Median PF at 5 bp and 2 bp**: median `profit_factor` and
  `profit_factor_2bp` over the channel's counted claim rows (blank when there
  are no counted rules).
- **Consistency: share of rules with PF above 1.0 at BOTH 5 bp and 2 bp**:
  counted rules with both `profit_factor > 1.0` and `profit_factor_2bp > 1.0`,
  divided by counted tested rules. This is the heaviest backtest part. The
  separate 5 bp and 2 bp shares are also in the CSV.
- **Forward calls and hit rates**: total forward calls and the stored `hit_rate`
  with `n` for each horizon (`1w`, `1m`, `1q`, `1y`). The forward component uses
  the equal average of the horizons that have scored calls (`n > 0`).
- **Claim volume**: extracted claims (`testable` + `partly_testable` +
  `not_testable`), testable claims (`testability: testable`), and share tested =
  counted tested rules divided by testable claims.
- **Data coverage**: the testable claims that actually ran on stored series
  (backtest summary status `done` or `no_signal`), divided by testable claims.
  Claims blocked for missing data (`blocker` `data` or `both`) and claims with
  no spec are also shown in the CSV. Unspecced claims are not guessed onto a
  series; coverage is conservative and counts only demonstrated runs.

## One evidence score (0 to 100)

Four component scores are combined with fixed weights:

| Component | Weight | Inside the component |
| --- | ---: | --- |
| Backtest quality | 60% | **Consistency: share PF > 1 at both 5 bp and 2 bp 50% (30% of final score)**; median PF 5 bp 30% (18%); median PF 2 bp 20% (12%) |
| Forward record | 20% | Average horizon hit rate, scored above the 50% coin flip |
| Claim volume | 10% | Extracted claims 3.33%; testable claims 3.33%; share tested 3.33% |
| Data coverage | 10% | Stored-series coverage share |

Sub-scores are on 0 to 100:

- **Median PF** (5 bp and 2 bp separately): `100 * clip((PF - 1.0) / 1.0, 0, 1)`.
  PF at or below 1.0 gives 0; PF at or above 2.0 gives 100.
- **Consistency (share PF > 1 at both)**: `100 * share`.
- **Forward record**: `100 * clip((average hit rate - 0.50) / 0.50, 0, 1)`.
  A 50% hit rate gives 0; 100% gives 100.
- **Claim volume**: extracted `100 * min(1, extracted / 100)`; testable
  `100 * min(1, testable / 20)`; share tested `100 * share`; the component is
  their equal average. Claim volume is **set to 0.0** unless the channel passes
  the 3-rule gate and at least half its counted rules have PF > 1.0 at 5 bp.
  Claim volume therefore cannot lift a channel whose rules mostly fail at 5 bp.
- **Data coverage**: `100 * (claims with stored data / testable claims)`.

The final score is
`0.60 * backtest quality + 0.20 * forward record + 0.10 * claim volume + 0.10 * data coverage`,
rounded to two decimals for display. Ties break on skill first: higher share
PF > 1 at both 5 bp and 2 bp, higher 5 bp share, higher median PF 5 bp, higher
forward hit rate, then smaller channel id and channel name. Rule count, trade
count and claim count are not tie-breakers.

## Sample-size shrink

The shrink factor is shown on the page in the **Backtest shrink** column and
in the CSV as `backtest_shrink`.

- Backtest quality is multiplied by
  `min(1, counted rules / 5) ** 2`. This quadratic ramp reaches full weight at
  about **5 counted rules**: 1 rule = 0.04, 3 rules = 0.36, 4 rules = 0.64,
  5 or more rules = 1.00. One lucky rule cannot carry a channel. A channel is
  marked for **few rules** when it has fewer than 5 counted tested rules.
- Forward record is multiplied by `min(1, total forward calls / 30)`. A channel
  is marked for **few calls** when it has fewer than 30 total forward calls.
- Data coverage is multiplied by `min(1, testable claims / 5)`.

These ranking safeguards are new and do not change any existing scorecard
threshold, band rule, fee, cost, cap or multiple-testing N.

## Agreement with the current labels (2026-12-31 build)

- Current labels unchanged for the original 30 source-tracked channels: **0 red /
  28 gray / 6 black** at both 5 bp and 2 bp. The 4 extra forward-call channels
  are gray only.
- Main ranked list: **6 channels**, all **black** (0 red, 0 gray, 6 black).
  Too little evidence: **28 channels**, all gray (0 red, 28 gray, 0 black).
- Channels with counted tested rules: 8 total; 6 are in the main list and 2
  are in Too little evidence. The two single-rule gray channels are
  The Algorithmic Advantage (1 rule) and 已泰 (1 rule). They stay visible in
  the Too little evidence table with shrink 0.04 and their Evidence-only rank.
- Evidence-only top 10 (labels and gate ignored): **5 black, 5 gray, 0 red**.
- In Evidence-only order, a gray channel ranks above a black channel in
  **14 of 168 gray-black pairs (8.3%)**: 美股大数据 (#5), Ali Casey | StatOasis
  (#6), Swing Trading and Coffee (#7) and Day Trading Geek (#8) sit above both
  The Rumers (#9) and 罗尼交易指南 (#16); six more gray channels sit above
  罗尼交易指南 (#16).
- Spearman rank correlation between the evidence score and label verdict
  (red +1, gray 0, black -1) is **-0.58**. A negative value means the score
  order does not reproduce the black = not-recommended ordering.
- **Disagreement named plainly:** the score disagrees with the labels because
  the only channels with at least 3 counted tested rules are black channels,
  so the main list is all black; Evidence only also puts five black channels in
  the top 10 and puts 14 gray-black pairs above black channels (four low-sample
  forward-only gray channels above black The Rumers). The gate keeps
  The Algorithmic Advantage and 已泰 out of the main list, but black channels
  remain in the main list on tested skill, not on claim volume. The black label
  stays "not recommended" and no label is changed.

### Top 10 by Evidence only

The main list has 6 channels because of the 3-rule gate. The page shows one
short numbers line for each channel in the Evidence-only top 10:

1. PyQuant News (black, 40.74) — main #1: 9 rules, 55.56% PF >1 at both
   5 bp and 2 bp, median PF 1.09 / 1.24, shrink 1.00.
2. Quantified Strategies (black, 15.33) — main #2: 44 rules, 31.82% PF >1 at
   both, median PF 0.86 / 0.97, shrink 1.00.
3. 投机实验室 (black, 13.61) — main #3: 28 rules, 42.86% PF >1 at both,
   median PF 0.90 / 1.01, shrink 1.00.
4. Algomatic Trading Database (black, 11.46) — main #4: 5 rules, 0.00% PF >1
   at both, median PF 0.80 / 0.92, forward component 48.5.
5. 美股大数据 (gray, 10.00) — Too little evidence: 0 rules, 15 forward calls
   (1w n=2 100.00%, 1m n=2 100.00%), forward component 50.0, shrink 0.50.
6. Ali Casey | StatOasis (gray, 8.00) — Too little evidence: 0 rules, 1 forward
   call, 4 testable claims with stored data, coverage 80.0.
7. Swing Trading and Coffee (gray, 7.62) — Too little evidence: 0 rules, 30
   forward calls (1w n=21 38.10%), forward component 38.1, shrink 1.00.
8. Day Trading Geek (gray, 7.39) — Too little evidence: 0 rules, 86 forward
   calls (1w n=83 66.27%), forward component 37.0, shrink 1.00.
9. The Rumers (black, 5.97) — main #5: 8 rules, 12.50% PF >1 at both,
   median PF 0.81 / 0.92, shrink 1.00.
10. The Algorithmic Advantage (gray, 5.69) — Too little evidence: 1 rule,
   100.00% PF >1 at both, median PF 1.39 / 1.45, shrink 0.04, coverage 40.0.

### Counted backtest totals at both costs

The labels and stored results are unchanged. Across the 99 counted tested
rules (79,302 counted trades):

- At **5 bp**: 34 of 99 rules have PF > 1, median PF 0.85, median total return
  -13.57%.
- At **2 bp**: 45 of 99 rules have PF > 1, median PF 0.97, median total return
  -2.14%.

Every backtest number is reported at both 5 bp and 2 bp, and no result is
investment advice.
