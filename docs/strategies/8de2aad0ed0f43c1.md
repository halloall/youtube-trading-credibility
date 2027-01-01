# Rule card: 8de2aad0ed0f43c1 — PyQuant News: How to build a margin calculator in Python with examples

- **Rule (one line):** Missing asset, direction, exit, stop — Timeframe: daily; Entry: The maintenance margin at entry ($3,750) reflects the requirement at the moment you open the trade.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: How to build a margin calculator in Python with examples](https://www.pyquantnews.com/free-python-resources/build-margin-calculator-python-examples) (blog), published 2026-04-19T03:44:07Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/build-margin-calculator-python-examples
- **Claim quote (stored):** "The margin call price is $100, which means the stock would need to fall from $150 to $100 before the broker demands more cash. Interest cost for the 30-day period is about $40.07. The maintenance margin at entry ($3,750) reflects the requirement at the moment you open the trade. As the stock price changes, your broker recalculates this against the current market value, not the purchase price."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, entry condition, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The maintenance margin at entry ($3,750) reflects the requirement at the moment you open the trade.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, direction, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, direction, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, direction, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** Missing: asset, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/8de2aad0ed0f43c1.json](../../data/claims/pyquant-news/8de2aad0ed0f43c1.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
