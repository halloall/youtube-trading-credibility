# Rule card: db3b92e37effb77b — Advanced Ichimoku Strategies for Stock Traders | ChartMini Blog

- **Rule (one line):** Missing asset, entry, exit, stop — Timeframe: daily; Side: short
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Advanced Ichimoku Strategies for Stock Traders | ChartMini Blog](https://chartmini.com/blog/mastering-ichimoku-cloud-advanced-strategies-for-stock-traders-2026) (blog), published 2026-08-03T00:00:00Z
- **Source URL:** https://chartmini.com/blog/mastering-ichimoku-cloud-advanced-strategies-for-stock-traders-2026
- **Claim quote (stored):** "unresolved-event frequency. Only then add a trade model. Define order timing, gap handling, spread, slippage, commissions, partial fills, short availability, and halt behavior. A daily candle cannot prove that a stop or limit order was filled at the displayed price."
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
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** gap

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
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Missing: asset, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/db3b92e37effb77b.json](../../data/claims/yitalks/db3b92e37effb77b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
