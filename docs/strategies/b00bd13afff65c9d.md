# Rule card: b00bd13afff65c9d — PyQuant News: Use GPT AI to query a SQL database of options prices

- **Rule (one line):** Missing asset, timeframe, entry, stop — Side: short; Exit: We also set bounds to restrict each weight between 0 and 1 to prevent short selling (you can set min weight to a negative number if you want to include short selling).
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Use GPT AI to query a SQL database of options prices](https://www.pyquantnews.com/the-pyquant-newsletter/gpt-ai-query-a-sql-database-of-options-prices) (blog), published 2023-06-17T00:00:00Z
- **Source URL:** https://www.pyquantnews.com/the-pyquant-newsletter/gpt-ai-query-a-sql-database-of-options-prices
- **Claim quote (stored):** "We start the optimization with an initial guess of equal weights and define constraints that ensure the weights sum to 1. We also set bounds to restrict each weight between 0 and 1 to prevent short selling (you can set min weight to a negative number if you want to include short selling). The result is the set of weights that minimizes the portfolio’s variance."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, entry, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** We also set bounds to restrict each weight between 0 and 1 to prevent short selling (you can set min weight to a negative number if you want to include short selling).
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/pyquant-news/b00bd13afff65c9d.json](../../data/claims/pyquant-news/b00bd13afff65c9d.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
