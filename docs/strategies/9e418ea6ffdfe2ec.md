# Rule card: 9e418ea6ffdfe2ec — What Moves Exchange Rates? 9 Forex Drivers Explained | ChartMini Blog

- **Rule (one line):** Missing asset, direction, exit, stop — Timeframe: 15m; Entry: Measure spread widening: Wait for the post-release bid-ask spread to normalize back to under 1.5 pips on majors before entering.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [What Moves Exchange Rates? 9 Forex Drivers Explained | ChartMini Blog](https://chartmini.com/blog/what-moves-exchange-rates-key-factors-in-forex-markets-2026) (blog), published 2026-11-02T00:00:00Z
- **Source URL:** https://chartmini.com/blog/what-moves-exchange-rates-key-factors-in-forex-markets-2026
- **Claim quote (stored):** "Quantify the net surprise: Calculate both the headline deviation and the net revision of the previous release. Measure spread widening: Wait for the post-release bid-ask spread to normalize back to under 1.5 pips on majors before entering. Identify technical structure: Align the macro surprise with higher-timeframe support and resistance levels."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 15m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Measure spread widening: Wait for the post-release bid-ask spread to normalize back to under 1.5 pips on majors before entering.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** support / resistance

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
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Missing: asset, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/9e418ea6ffdfe2ec.json](../../data/claims/yitalks/9e418ea6ffdfe2ec.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
