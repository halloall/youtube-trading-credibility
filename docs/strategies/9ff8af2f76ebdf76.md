# Rule card: 9ff8af2f76ebdf76 — Moving Averages: The Ultimate Guide to Trend Following | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit — Side: short; Entry: Exit when price breaks below the MA; Stop: Set stop above the 50 SMA or 20 EMA
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Moving Averages: The Ultimate Guide to Trend Following | ChartMini Blog](https://chartmini.com/blog/moving-averages-the-ultimate-guide-to-trend-following-2026) (blog), published 2026-01-04T00:00:00Z
- **Source URL:** https://chartmini.com/blog/moving-averages-the-ultimate-guide-to-trend-following-2026
- **Claim quote (stored):** "As price rises, the MA rises Your stop rises automatically Exit when price breaks below the MA Short position: Set stop above the 50 SMA or 20 EMA As price falls, the MA falls Your stop falls automatically"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Exit when price breaks below the MA
- **Stop:** Set stop above the 50 SMA or 20 EMA
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** ema / sma

- **Blocked:** Card incomplete: missing asset, timeframe, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/9ff8af2f76ebdf76.json](../../data/claims/yitalks/9ff8af2f76ebdf76.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
