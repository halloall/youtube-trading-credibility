# Rule card: 86668bdd6eafedac — PyQuant News: How to establish a strategy with really strong 57% returns

- **Rule (one line):** Missing asset, direction, entry, stop — Timeframe: daily; Exit: The next step sets a target of 0% for those assets with a price that does not exceed the 10-month simple moving average.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: How to establish a strategy with really strong 57% returns](https://www.pyquantnews.com/the-pyquant-newsletter/establish-a-strategy-really-strong-57-returns) (blog), published 2023-07-08T00:00:00Z
- **Source URL:** https://www.pyquantnews.com/the-pyquant-newsletter/establish-a-strategy-really-strong-57-returns
- **Claim quote (stored):** "On the first trading day of every month, the logic checks if the current price is greater than the 10-month simple moving average. If so, it adds the symbol to a list. The next step sets a target of 0% for those assets with a price that does not exceed the 10-month simple moving average. Finally, we equal-weight the portfolio with the ETFs that are trending."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, entry, stop).
- **Claim testability:** partly_testable — Missing: asset, entry condition..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** The next step sets a target of 0% for those assets with a price that does not exceed the 10-month simple moving average.
- **Exit:** The next step sets a target of 0% for those assets with a price that does not exceed the 10-month simple moving average.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average / trend
- **Regime (claim record):** trending

- **Blocked:** Card incomplete: missing asset, direction, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, direction, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, direction, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** Missing: asset, entry condition.

## Data and links

- **Claim record:** [data/claims/pyquant-news/86668bdd6eafedac.json](../../data/claims/pyquant-news/86668bdd6eafedac.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
