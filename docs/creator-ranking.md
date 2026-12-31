# Creator ranking by evidence

Part 1 has two views of the same 30 tracked channels:

- `site/creators.html` keeps the current **red / gray / black** label. The
  labels, thresholds, scores and reasons are not changed.
- `site/creators/ranking.html` ("Creators: ranked by evidence") puts every
  channel in one order by a separate, transparent evidence score. The current
  label is shown next to every rank.

The generated CSV is `data/scorecards/creator_rank.csv` (one row per channel:
every raw component, the component scores, the one evidence score and the
rank). Never edit it by hand. `site/creators/ranking.html` is rendered by the
normal site build.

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

## Metrics

For every channel:

- **Counted tested rules / counted trades**: the existing scorecard
  `tested_claims` and `total_trades` (done, at least 20 trades, non-duplicate).
- **Median PF at 5 bp and 2 bp**: median `profit_factor` and
  `profit_factor_2bp` over the channel's counted claim rows (blank when there
  are no counted rules).
- **Share of rules with PF above 1.0 at both levels**: counted rules with both
  `profit_factor > 1.0` and `profit_factor_2bp > 1.0`, divided by counted
  tested rules. The separate 5 bp and 2 bp shares are also in the CSV.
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
| Backtest quality | 50% | Median PF 5 bp 20%; median PF 2 bp 10%; share PF > 1 at both 20% |
| Forward record | 25% | Average horizon hit rate, scored above the 50% coin flip |
| Claim volume | 15% | Extracted claims 5%; testable claims 5%; share tested 5% |
| Data coverage | 10% | Stored-series coverage share |

Sub-scores are on 0 to 100:

- **Median PF** (5 bp and 2 bp separately): `100 * clip((PF - 1.0) / 1.0, 0, 1)`.
  PF at or below 1.0 gives 0; PF at or above 2.0 gives 100.
- **Share PF > 1 at both**: `100 * share`.
- **Forward record**: `100 * clip((average hit rate - 0.50) / 0.50, 0, 1)`.
  A 50% hit rate gives 0; 100% gives 100.
- **Claim volume**: extracted `100 * min(1, extracted / 100)`; testable
  `100 * min(1, testable / 20)`; share tested `100 * share`; the component is
  their equal average.
- **Data coverage**: `100 * (claims with stored data / testable claims)`.

The final score is
`0.50 * backtest quality + 0.25 * forward record + 0.15 * claim volume + 0.10 * data coverage`,
rounded to two decimals for display. Ties break on more counted rules, more
counted trades, more forward calls, smaller channel id, then channel name.

## Small samples

Sample size is shown next to every score in the table. Small samples are
shrunk and marked:

- Backtest quality is multiplied by `min(1, counted rules / 5)`. A channel is
  marked for **few rules** when it has fewer than **5** counted tested rules.
- Forward record is multiplied by `min(1, total forward calls / 30)`. A channel
  is marked for **few calls** when it has fewer than **30** total forward calls.
- Data coverage is multiplied by `min(1, testable claims / 5)`.

No channel is dropped: all 30 channels are ranked. These ranking safeguards are
new and do not change any existing scorecard threshold, band rule, fee, cost,
cap or multiple-testing N.

## Agreement with the current labels (2026-12-31 build)

- Current labels: **0 red / 24 gray / 6 black** at both 5 bp and 2 bp.
- Top 10 by rank: 6 black, 4 gray, 0 red. All 8 channels with a counted tested
  rule occupy ranks 1 to 8 (6 black + 2 gray); all 22 gray channels without a
  counted rule rank 9 to 30.
- Only 3 of 144 gray-black pairs have the gray channel ranked above the black
  channel (2.1%): the two small-sample gray channels with tested rules sit in
  the middle of the tested-rule group.
- Spearman rank correlation between the evidence score and the label verdict
  (red +1, gray 0, black -1) is **-0.67**. The negative sign means the evidence
  rank does **not** reproduce the black = not-recommended ordering: black
  channels have tested rules and outrank the gray channels with no tested rule.
  The rank is evidence strength, not the recommendation label.

The ranking combines evidence breadth (forward calls, claims, coverage) with
backtest quality; it does not replace the red / gray / black list. Every
backtest number is reported at both 5 bp and 2 bp, and no result is investment
advice.
