# Rule card: dbc17da3c41d63ea — PyQuant News: Evaluate A Real Trading Strategy With Python and Pandas

- **Rule (one line):** Missing exit, stop — Asset: TLT; Timeframe: daily; Side: both; Entry: Buy and hold TLT during the last week of the month
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Evaluate A Real Trading Strategy With Python and Pandas](https://www.pyquantnews.com/the-pyquant-newsletter/evaluate-a-real-trading-strategy-python) (blog), published 2022-07-29T00:00:00Z
- **Source URL:** https://www.pyquantnews.com/the-pyquant-newsletter/evaluate-a-real-trading-strategy-python
- **Claim quote (stored):** "Step 4: Build A Simple Trading Strategy Let’s build a naive strategy to test our hypothesis: Buy and hold TLT during the last week of the month Short and hold TLT during the first week of the month Simple. This code creates 3 new columns: first_week_returns - the daily log return if it’s between the 1st and 7th day of the month, otherwise 0"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, exit or stop..

## Rule detail

- **Asset:** TLT
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Buy and hold TLT during the last week of the month
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** Missing: entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/dbc17da3c41d63ea.json](../../data/claims/pyquant-news/dbc17da3c41d63ea.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
