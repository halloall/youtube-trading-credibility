# Scoring rules (Phase 5)

This file defines the scoring rules. The generated files
`data/scorecards/index.json` and `data/scorecards/index.md`, and the public site
in `site/`, are outputs only and must never be edited by hand.

## What counts as a tested claim

A row from `data/backtest/summary.json` counts as a tested claim when all of
these are true:

1. The row has `status: done` (it has a backtest result), and its own spec file
   exists at `specs/<claim_id>.yaml`.
2. It has at least **20 trades**.
3. It is not a later duplicate in the same test set.

A **test set** is the same source video URL, the same executable rule blocks
(`entry`, `exit`, `stop`, `target`, with the descriptive `basis` text removed),
and the same asset, timeframe, venue, side and entry timing.

When two done rows share a test set, the row with the lexicographically smaller
`claim_id` is the earlier one and counts. The later row stays in the per-claim
rows for visibility, but it is marked `counted: false` and
`duplicate_of: <earlier claim_id>`.

Blocked rows are not tested and are not scored. A channel with blocked specs
but no tested claims has 0 tested claims and is gray.

**Default interpretations.** Some specs carry `interpretation: default` and a
`defaults:` map of the values used when the claim leaves a rule detail open. A
done result from such a spec counts as a tested claim and toward the channel
band exactly like a literal spec; thresholds, weights, the 20-trade minimum,
the duplicate rules and the multiple-testing rule do not change. Literal specs
(no `interpretation` field, or `interpretation: literal`) are scored exactly as
before. The scorecard index records `interpretation` and `defaults` per claim
row and `defaults_used` per channel; the channel page states how many of its
tested claims used defaults, and a small "default interpretation" badge marks
those rows on the channel page and the rule card. A default-interpretation
result judges our documented default reading as much as the creator's claim.

## Multiple-testing correction

The scored percentile is the matched-exit random-control percentile: it
compares the actual entry timing with random entries that use the same exits
(the rule's own stop, target, trail and time/session exits) — "percentile vs
random entries with the same exits". The earlier random-entry percentile, which
exits at the close after the matched hold time, is kept in the JSON as the
legacy number (`random_control_percentile`, `low_cost_random_control_percentile`)
and shown as legacy in the result docs. It no longer feeds the score.

When many claims are tested, a high raw percentile is weaker than it looks
because one lucky test is more likely.

Let `N` be the number of `status: done` rows in `summary.json` that have a
matched-exit percentile. Every backtest attempt counts in `N`, including
duplicates and rows excluded for having fewer than 20 trades.

For a raw matched-exit percentile `p` (between 0 and 1), the adjusted percentile is:

```
p_adj = max(0, 1 - N * (1 - p))
```

This is a Bonferroni-style correction on the upper-tail probability. With
`N = 1` the adjusted percentile equals the raw percentile. Each extra test
makes the adjusted percentile smaller. The code applies this correction before
computing the percentile part of a claim score. If a row has no matched-exit
percentile, its percentile component is 0.

## Per-claim score (0 to 100)

Each metric is turned into a 0 to 100 component:

- **Profit factor:** `100 * clip(PF / 2.0, 0, 1)`. PF 1.0 gives 50; PF 2.0 or
  more gives 100; PF 0 or less gives 0. An infinite profit factor (no losing
  trades) gives 100. A missing value gives 0.
- **Total return after costs:** `100 * clip((R + 0.5) / 1.0, 0, 1)`. Return
  -50% or worse gives 0; 0% gives 50; +50% or better gives 100.
- **Max drawdown:** `100 * clip(1 - DD / 0.5, 0, 1)`. Drawdown 0% gives 100;
  25% gives 50; 50% or worse gives 0. Lower drawdown is better.
- **Matched-exit percentile (scored; percentile vs random entries with the
  same exits):** `100 * p_adj` using the adjusted matched-exit percentile from
  the multiple-testing correction above.
- **Out-of-sample return:** the same scale as total return:
  `100 * clip((OOS + 0.5) / 1.0, 0, 1)`.

The claim score is the weighted sum of these components:

| Component | Weight |
| --- | ---: |
| Profit factor | 25% |
| Total return after costs | 20% |
| Max drawdown | 15% |
| Adjusted matched-exit percentile | 25% |
| Out-of-sample return | 15% |

The weights add to 100%. The score is rounded to two decimals for display.

A claim is a **winning claim** when its total return after costs is greater
than 0.

## Costs

Every backtest result used here is net of costs: **0.05% fee per side** (taker
fee), **1 tick of adverse slippage per fill** (real per-symbol tick: NQ 0.25 points = $5.00 tick value, ES 0.25 points = $12.50, MNQ 0.25 = $0.50, MES 0.25 = $1.25; GLD, equities and other stored non-futures assets 0.01 = $0.01; plain stored ES/CL are equity series; see `src/backtest/instruments.py`), fixed
risk of **1% of current equity** per trade with notional capped at **1x equity**
(no leverage above 1x and no margin). There are no borrow costs, funding,
futures basis, taxes, partial fills or price adjustments. See
`docs/backtest-methods.md` for the full execution assumptions.

**Ties** between claim scores break in this order: higher adjusted matched-exit percentile,
higher profit factor, higher total return, lower max drawdown, then smaller
`claim_id`.

## Per-channel score

The channel score is a **trade-weighted mean of its counted claim scores**:

```
base = sum(claim_score * claim_trades) / sum(claim_trades)
```

The channel row shows both the number of tested claims and the total trades
(`sum(claim_trades)`), so the sample size is always visible.

**Duplicate-rule penalty:** testing the same rule from the same video more than
once adds a penalty even though only the first duplicate counts in the mean. A
repeat means the same source video URL plus the same executable rule blocks
(asset and timeframe are ignored for this penalty). Each extra repeat costs
**5 points**, with a cap of **20 points** per channel.

```
channel_score = max(0, base - duplicate_penalty)
```

If a channel has no counted tested claims, its score is `null`.

**Ties** between channel scores break in this order: higher score, more tested
claims, more total trades, then smaller `channel_id`, then smaller `name`.

## Bands: red, black and gray

Thresholds:

- **Black threshold:** score below **40**.
- **Red threshold:** score at least **65**.
- **Gray** is the default when a channel has fewer than **3 tested claims** or
  fewer than **100 total trades**. The `--min-claims` option can override the
  claim-count default for testing or sensitivity checks; the 100-trade minimum
  stays fixed.
- **One winning claim never makes a channel red.** Red needs at least **2**
  counted winning claims (each with total return above 0 after costs).
- A channel that is not gray on sample size, but has a score between 40 and 65
  or fewer than 2 winning claims, is **gray** (no clear verdict).

The band decision runs in this order:

1. If there are no counted claims, or fewer tested claims than the minimum, or
   fewer than 100 total trades: **gray**.
2. Else if the score is below 40: **black**.
3. Else if the score is at least 65 and there are at least 2 winning claims:
   **red**.
4. Else: **gray**.

Every channel row gives one sentence that states the reason for its band.

## Channel pages

Every tracked channel has a page on the site, including tracked channels in
`data/youtube/channels.yaml` and `data/youtube/sources.yaml`, channels with
forward calls and channels with extracted claims. A channel with no tested
rule still gets its own page. The page says plainly that no rule has been
tested yet and why it is gray, then shows its forward bands per horizon and
its call counts.

**Gray with no tested rule is an honest result, not a missing page.** A
channel can be tracked and still have no tested rule card. That does not mean
the page is missing.

## Forward bands (separate evidence)

Forward bands score what each creator said at 1 week (`1w`), 1 month (`1m`),
1 quarter (`1q`) and 1 year (`1y`). They are built from
`data/forward/summary.json` by `src/scoring/forward_bands.py` and written by
`scripts/scoring/build_forward_bands.py` to
`data/scorecards/forward_bands.json` and `data/scorecards/forward_bands.md`.

**Forward bands are separate evidence from the backtest bands.** They do not
change a backtest band, and the two numbers are never merged into one score.
A red forward band on a gray backtest channel is not a recommendation. The red
list stays the good list and the black list stays the not-recommended list;
the forward band is shown beside the backtest band, per horizon.

Thresholds, kept as named constants in `src/scoring/forward_bands.py`:

- `FORWARD_MIN_SCORED_CALLS = 30`: **gray** (too little data) when a channel
  has fewer than 30 scored calls at that horizon. The row says the number of
  scored calls.
- `FORWARD_MIN_MEAN_EXCESS_RETURN = 0.0` and `FORWARD_MIN_HIT_RATE = 0.50`:
  otherwise **red** when the mean excess return is above 0 and the hit rate is
  at least 50%.
- Otherwise **black**.

Decision order:

1. If `n < 30` (or the horizon is missing, so `n = 0`): **gray**.
2. Else if mean excess return `> 0` and hit rate `>= 0.50`: **red**.
3. Else: **black**.

These thresholds are fixed before looking at any channel and are not tuned to
make a channel look better. They are simple and symmetric: red needs a
positive mean excess return and a hit rate of at least a coin flip, and black
is every other case with enough data.

**Small-sample caveat: 30 scored calls is a low bar.** It is the minimum for a
forward band at all, not proof of skill. With 30 calls the standard error of a
hit rate near 50% is about 9 percentage points, so many channels can cross the
line by chance. Every forward band row shows its `n`, and the site marks rows
under 30 calls as too small to trust.

Forward bands also inherit the limits of forward scoring (no fees or slippage,
ETF proxies for some assets, calls that name no stored ticker stay out). See
`docs/forward-returns.md`.

## Cross-video idea dedup and test priority

These two workflow rules decide which spec is written next. They never change
the scoring thresholds, the multiple-testing correction, the duplicate
penalty, or how a finished result is scored. The spec caps follow the owner's
rule: credible creators have no per-channel cap, non-credible creators keep
the 8-rule cap, and the batch cap is 40 new specs per run.

### Cross-video idea dedup (backtesting only)

Forward scoring stays per call and is deduped per source video or post
(`src/forward/scorer.py`); the 1w to 1y record is unchanged.

For backtesting clusters (`src/claims/cluster.py`), claims from the same
channel with the same normalised idea collapse into one cluster when they are
inside a rolling **14-day** window. The normalised idea is: channel, asset,
side, normalised rule text, and the same stop and exit values. The window is
14 days because creators post several similar videos in a short burst, so two
weeks covers one burst of the same opinion; a restatement 30 days later starts
a new cluster because it is a separate period. Claims with no stored date stay
in the same idea cluster because no date is guessed.

Each cluster keeps the newest claim's date (`latest_date`), the number of
claims (`repeat_count`), and the list of source videos or posts
(`source_videos`, with `source_video_count`). A cluster whose representative
already has a spec adds no new spec and no new backtest. Channel pages and rule
cards show the count as a sentence such as "1 rule, said in 4 videos".

### Test priority order

`src/backtest/priority.py` orders the clusters that get a spec next:

1. **Front:** clusters from creators whose forward band is red at any horizon,
   or whose backtest band is red or gray with tested claims.
2. **Next:** creators with no verdict yet (no scorecard row, or zero tested
   claims and not forward-red).
3. **Last:** creators whose backtest band is black. A non-credible black-band
   creator gets a spec only for a new idea, not for a cluster whose idea repeats
   an already tested rule. That repeat cluster is held back.

Owner rule: "If a youtuber is credible, do test them all. If a YouTuber is
non-credible, you can just ignore some claims and only test a few you feel
useful."

- **Credible creators** (forward band red at any horizon, plus every gray
  creator; a red backtest band also counts): no per-channel cap. Test every
  complete cluster that is not already tested and not held back.
- **Non-credible creators** (black backtest band and no red forward band):
  keep the 8 tested-rule cap per channel, new ideas only, and keep black-band
  repeats held back. A black creator can earn more tests if its forward band
  turns red: it then counts as credible and gets all its complete clusters
  tested.
- **Batch cap:** 40 new specs per run, with one job per workflow so Actions
  stays under 8 jobs. The cap can be set lower, never above 40.

Current creators: credible are Algomatic Trading Database, The Algorithmic
Advantage, PyQuant News, Quantified Strategies, The Rumers and HangukQuant
Research; non-credible are 罗尼交易指南 and 投机实验室. The priority order only
decides which eligible clusters fill the slots first. `scripts/backtest/make_specs.py`
passes uncapped credible channel slugs to `select_top_clusters` and prints
`skipped_black_band_repeat` in its summary JSON; `scripts/backtest/priority_report.py`
writes `docs/test-priority.md` with the policy, the owner quote and both channel
lists.

## Current snapshot (2027-01-01)

**24 scorecard channels (18 gray / 6 black at both cost levels, 0 red), 137 counted rules, 106,547 trades, N = 198; 56 counted rules pass at 5 bp per side, 70 at 2 bp, 56 at both.** The 2027-01-01 MACD triple-divergence 5m pass added spec-only extension `b0bbaed167d70704` (same rule; no separate stored 5m claim record); all five timeframes lose at 5 bp and 2 bp. Counted rules rose 136 -> 137 and counted trades 98,431 -> 106,547; N rose 197 -> 198; passes stayed 56 at 5 bp, 70 at 2 bp and 56 at both; no channel band moved; `投机实验室` score moved 0.00 -> 0.00 at 5 bp and 0.00 -> 0.14 at 2 bp (black both), The Rumers moved 9.70 -> 9.68 / 17.22 -> 17.20, and Whitman Trading 70.37 -> 70.25 / 70.58 -> 70.45; forward bands stayed 26 channels / 104 cells with 0 band moves. Earlier on 2027-01-01 the daily (`291adf25ce37f936`) and 1h (`cbfc32a8f262d12a`) timeframe pass made the 3%/yr short borrow assumption explicit on the 4h (`a5db66a995619ea6`) and 15m (`0ea51420353dde27`) specs; counted rules rose 134 -> 136, counted trades 97,324 -> 98,431 and N rose 195 -> 197. Earlier on 2027-01-01 the noise-band rerun (`0ad0489a1d882c31`) on the full 843,192-bar NQ 5m file turned 12 uncounted trades into 1,751 counted trades (PF 0.76 at 5 bp / 1.05 at 2 bp), moving counted rules 133 -> 134 and counted trades 95,570 -> 97,321. The rules, weights, thresholds, fee/cost rules, caps and N formula on this page are unchanged.

**Matched-exit scoring snapshot (2027-01-01):** adopted `matched_exit_random_control_percentile` as the scored percentile at both 5 bp and 2 bp; `random_control_percentile` is kept as the legacy number. Only the percentile input changed: weights, band cutoffs (40/65), caps, pass rules and costs are unchanged. N stays 195. **25 of 195** claim scores changed; channel scores changed for **8 channels at 5 bp and 9 at 2 bp** (largest moves: Rayner Teo 62.06 -> 87.06, Trading to Freedom 57.92 -> 82.92, Critical Trading 53.79 -> 78.79, Project Trade 77.54 -> 89.24, Algorithmic Trading With Jeff Swanson 73.31 -> 61.65 at 5 bp). Official channel bands did **not** move: 24 channels, **18 gray / 6 black / 0 red** before and after at both costs. **11 specs** cross the 40/65 score cutoffs (all gray -> red at the claim level). Counted pass rules stay **56 at 5 bp, 70 at 2 bp, 56 at both**. Forward bands stay unchanged (26 channels, 104 channel-horizon cells, 0 band moves).

## Outputs and commands

`scripts/scoring/build_scorecards.py` reads `data/backtest/summary.json`, the
specs and the claims index for channel ids. It writes:

- `data/scorecards/index.json`: one entry per channel with name, channel id,
  tested claims, total trades, per-claim rows, score, band, one-sentence reason
  and the date computed, plus the rules used. Top-level metadata records
  `percentile_input`, `legacy_percentile_input` and `percentile_label`; each
  claim row keeps `random_control_percentile` / `_2bp` as the legacy number
  beside `legacy_adjusted_percentile` / `_2bp`, and records
  `matched_exit_random_control_percentile` / `_2bp` beside the scored
  `adjusted_percentile` / `_2bp`.
- `data/scorecards/index.md`: a short readable table for a human.

Options:

- `--dry-run`: compute and print the table without writing files.
- `--min-claims N`: override the default minimum tested-claim count of 3.

`scripts/site/build_site.py` reads `data/scorecards/index.json`,
`data/backtest/summary.json`, the specs, `docs/strategies/*.md`,
`data/youtube/channels.yaml`, `data/youtube/sources.yaml`, the forward summary
and the claims index, and writes the static public site to `site/`. It fails if
a scorecard channel or a tracked channel has no page. No backtest spec, result
file or scorecard input is changed by the scoring or site code.

## Disclaimer

**No result is investment advice.** Backtests are historical simulations on a
small number of claims; they do not predict future returns and they do not tell
you whether to trade.
