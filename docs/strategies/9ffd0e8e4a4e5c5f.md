# Rule card: 9ffd0e8e4a4e5c5f — PyQuant News: Use Polars and DuckDB to build a research database

- **Rule (one line):** Missing asset, entry, exit, stop — Timeframe: daily; Side: short
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Use Polars and DuckDB to build a research database](https://www.pyquantnews.com/the-pyquant-newsletter/use-polars-duckdb-build-research-database) (blog), published 2024-11-23T00:00:00Z
- **Source URL:** https://www.pyquantnews.com/the-pyquant-newsletter/use-polars-duckdb-build-research-database
- **Claim quote (stored):** "Finally, a more complicated query computing the 20 day volume average weighted price (VWAP). The SL first calculates the daily VWAP by dividing the total value traded (Volume * Close) by the total volume for each day. Next, it computes a 20-day rolling average of these daily VWAPs to smooth short-term fluctuations and reveal longer-term price trends."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, entry condition, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** vwap / volume

- **Blocked:** Card incomplete: missing asset, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** Missing: asset, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/9ffd0e8e4a4e5c5f.json](../../data/claims/pyquant-news/9ffd0e8e4a4e5c5f.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
