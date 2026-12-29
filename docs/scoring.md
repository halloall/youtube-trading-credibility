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

## Multiple-testing correction

The random-control percentile compares the actual entry timing with random
entries. When many claims are tested, a high raw percentile is weaker than it
looks because one lucky test is more likely.

Let `N` be the number of `status: done` rows in `summary.json` that have a
random-control percentile. Every backtest attempt counts in `N`, including
duplicates and rows excluded for having fewer than 20 trades.

For a raw percentile `p` (between 0 and 1), the adjusted percentile is:

```
p_adj = max(0, 1 - N * (1 - p))
```

This is a Bonferroni-style correction on the upper-tail probability. With
`N = 1` the adjusted percentile equals the raw percentile. Each extra test
makes the adjusted percentile smaller. The code applies this correction before
computing the percentile part of a claim score. If a row has no random-control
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
- **Random-control percentile:** `100 * p_adj` using the adjusted percentile
  from the multiple-testing correction above.
- **Out-of-sample return:** the same scale as total return:
  `100 * clip((OOS + 0.5) / 1.0, 0, 1)`.

The claim score is the weighted sum of these components:

| Component | Weight |
| --- | ---: |
| Profit factor | 25% |
| Total return after costs | 20% |
| Max drawdown | 15% |
| Adjusted random-control percentile | 25% |
| Out-of-sample return | 15% |

The weights add to 100%. The score is rounded to two decimals for display.

A claim is a **winning claim** when its total return after costs is greater
than 0.

## Costs

Every backtest result used here is net of costs: **0.05% fee per side** (taker
fee), **1 tick of adverse slippage per fill** ($0.01 for BTC and TSLA), fixed
risk of **1% of current equity** per trade with notional capped at **1x equity**
(no leverage above 1x and no margin). There are no borrow costs, funding,
futures basis, taxes, partial fills or price adjustments. See
`docs/backtest-methods.md` for the full execution assumptions.

**Ties** between claim scores break in this order: higher adjusted percentile,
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

## Outputs and commands

`scripts/scoring/build_scorecards.py` reads `data/backtest/summary.json`, the
specs and the claims index for channel ids. It writes:

- `data/scorecards/index.json`: one entry per channel with name, channel id,
  tested claims, total trades, per-claim rows, score, band, one-sentence reason
  and the date computed, plus the rules used.
- `data/scorecards/index.md`: a short readable table for a human.

Options:

- `--dry-run`: compute and print the table without writing files.
- `--min-claims N`: override the default minimum tested-claim count of 3.

`scripts/site/build_site.py` reads `data/scorecards/index.json`,
`data/backtest/summary.json`, the specs and `docs/strategies/*.md`, and writes
the static public site to `site/`. It fails if a scorecard channel has no page.
No backtest spec, result file or scorecard input is changed by the scoring or
site code.

## Disclaimer

**No result is investment advice.** Backtests are historical simulations on a
small number of claims; they do not predict future returns and they do not tell
you whether to trade.
