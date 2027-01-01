# Rule card: 71abfe6bebdf2cc6 — Supply and demand zones: why they work better than traditional support and resistance | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit — Side: long; Entry: I don't blindly buy when price touches the zone.; Stop: Stop goes below the bottom of the demand zone, plus a small buffer (I usually add 0.5 ATR).
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Supply and demand zones: why they work better than traditional support and resistance | ChartMini Blog](https://chartmini.com/blog/supply-and-demand-zones-trading) (blog), published 2026-08-02T00:00:00Z
- **Source URL:** https://chartmini.com/blog/supply-and-demand-zones-trading
- **Claim quote (stored):** "I don't blindly buy when price touches the zone. I wait for a reaction. The separate key-level decision framework explains how to predefine touch, rejection, breakout, retest, failure, expiry, and no-trade states without changing the zone after the outcome. My entry goes above the high of the rejection candle."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit).
- **Claim testability:** partly_testable — Policy own_position: personal position update or stated plan for the creator's own position; not a repeatable rule..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** I don't blindly buy when price touches the zone.
- **Stop:** Stop goes below the bottom of the demand zone, plus a small buffer (I usually add 0.5 ATR).
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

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
- **Claim testability reason:** Policy own_position: personal position update or stated plan for the creator's own position; not a repeatable rule.

## Data and links

- **Claim record:** [data/claims/yitalks/71abfe6bebdf2cc6.json](../../data/claims/yitalks/71abfe6bebdf2cc6.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
