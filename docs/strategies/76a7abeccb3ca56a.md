# Rule card: 76a7abeccb3ca56a — Trading Under Uncertainty: Scenario Planning, Position Sizing, and Risk Control | ChartMini Blog

- **Rule (one line):** Missing asset, exit — Timeframe: 15m; Side: both; Entry: Action: Wait 15 minutes after open for gap to hold, then buy above first 15-minute high; Stop: Invalidation: Gap fills within the first 30 minutes
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Trading Under Uncertainty: Scenario Planning, Position Sizing, and Risk Control | ChartMini Blog](https://chartmini.com/blog/the-uncertainty-trap-how-to-trade-confidently-when-you-dont-know-what-happens-next-2026) (blog), published 2026-08-05T00:00:00Z
- **Source URL:** https://chartmini.com/blog/the-uncertainty-trap-how-to-trade-confidently-when-you-dont-know-what-happens-next-2026
- **Claim quote (stored):** "Confirmation: Gap up >4% next morning, volume >2x average Action: Wait 15 minutes after open for gap to hold, then buy above first 15-minute high Invalidation: Gap fills within the first 30 minutes No-trade condition: Gap up <4% or volume below average Scenario B: Bearish (earnings miss, negative guidance) Confirmation: Gap down >4%, volume >2x average"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit).
- **Claim testability:** partly_testable — Missing: asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 15m
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Action: Wait 15 minutes after open for gap to hold, then buy above first 15-minute high
- **Stop:** Invalidation: Gap fills within the first 30 minutes
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap_fill / gap / volume

- **Blocked:** Card incomplete: missing asset, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, stop, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), stop_rule (context), timeframe (context).
- **Claim testability reason:** Missing: asset.

## Data and links

- **Claim record:** [data/claims/yitalks/76a7abeccb3ca56a.json](../../data/claims/yitalks/76a7abeccb3ca56a.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
