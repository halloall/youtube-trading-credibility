# Rule card: efad36feb45cce51 — Short Selling Explained: Borrowing, Fees & Margin | ChartMini Blog

- **Rule (one line):** Missing asset, entry, exit, stop — Timeframe: daily; Side: short
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Short Selling Explained: Borrowing, Fees & Margin | ChartMini Blog](https://chartmini.com/blog/short-selling-explained) (blog), published 2026-10-09T00:00:00Z
- **Source URL:** https://chartmini.com/blog/short-selling-explained
- **Claim quote (stored):** "FINRA's short-interest explanation notes that short interest is reported position data. Daily short-sale volume is flow data. A high value in either field does not by itself prove that a squeeze will occur. A short squeeze is a feedback process in which a price rise, risk limits, and covering demand reinforce one another. Potential contributors include: crowded positioning limited tradable float"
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
- **Size:** A short squeeze is a feedback process in which a price rise, risk limits, and covering demand reinforce one another.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** volume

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
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Missing: asset, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/efad36feb45cce51.json](../../data/claims/yitalks/efad36feb45cce51.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
