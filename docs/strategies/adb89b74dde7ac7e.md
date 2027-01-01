# Rule card: adb89b74dde7ac7e — How to trade the " Box Theory " in less than 20 minutes

- **Rule (one line):** Both QQQ 5m: Entry: QQQ 5m box theory: box is the previous day’s high and low; sell at upper part, buy at lower part, do nothing in middle.; Stop: Stop slightly above high of day (short) or below low of day (long).; Target: Target the middle or opposite side of the box.; Exit: You sell at the top, you buy at the bottom, stay the hell out of the middle.
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [How to trade the " Box Theory " in less than 20 minutes](https://www.youtube.com/watch?v=hMfu2V9zeHU) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=hMfu2V9zeHU
- **Claim quote (stored):** "And then I'm going to move the chart over here where we can see and kind of open it up nice and big for everyone. So, let's say based off the information we've collected in this video, the simple stuff. You sell at the top, you buy at the bottom, stay the hell out of the middle. Where is the price of the NASDAQ trading right now? It's at the top."
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** complete.
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 5m
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** QQQ 5m box theory: box is the previous day’s high and low; sell at upper part, buy at lower part, do nothing in middle.
- **Stop:** Stop slightly above high of day (short) or below low of day (long).
- **Target:** Target the middle or opposite side of the box.
- **Exit:** You sell at the top, you buy at the bottom, stay the hell out of the middle.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** 2027-01-01: The QQQ 5m box uses the previous day's high/low, but the claim leaves the entry as "upper/lower part", the stop slightly beyond high/low of day and the target as midpoint or opposite side; range_midpoint exists but no block takes a prior-day box with those stop/target choices.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: The QQQ 5m box uses the previous day's high/low, but the claim leaves the entry as "upper/lower part", the stop slightly beyond high/low of day and the target as midpoint or opposite side; range_midpoint exists but no block takes a prior-day box with those stop/target choices.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** The QQQ 5m trade-box rule needs a box top/bottom entry block and a midpoint/opposite-side target block, and neither exists.
- **Existing spec blocked reason:** 2027-01-01: The QQQ 5m box uses the previous day's high/low, but the claim leaves the entry as "upper/lower part", the stop slightly beyond high/low of day and the target as midpoint or opposite side; range_midpoint exists but no block takes a prior-day box with those stop/target choices.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/the-rumers/adb89b74dde7ac7e.json](../../data/claims/the-rumers/adb89b74dde7ac7e.json)
- **Spec:** [specs/adb89b74dde7ac7e.yaml](../../specs/adb89b74dde7ac7e.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
