# Rule card: fc784c1ef1aa3df0 — Backtesting and Study Structure, Liquidity and POI

- **Rule (one line):** Missing asset, exit, stop — Timeframe: 4h; Side: both; Entry: So that 4 hour key level for sell and then we be sell from there.
- **Channel:** Day Trading Geek
- **Creator:** Day Trading Geek
- **Source:** [Backtesting and Study Structure, Liquidity and POI](https://www.youtube.com/watch?v=M4zv652xBdE) (video), published 2026-11-16T09:24:56Z
- **Source URL:** https://www.youtube.com/watch?v=M4zv652xBdE
- **Claim quote (stored):** "Let's mark it out again. So that 4 hour key level for sell and then we be sell from there. Or the buy retracement like I said buying to this extreme zone at the top. So we having that key level and then another one around here. So let's see how it looks like."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 4h
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** So that 4 hour key level for sell and then we be sell from there.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), timeframe (context).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/day-trading-geek/fc784c1ef1aa3df0.json](../../data/claims/day-trading-geek/fc784c1ef1aa3df0.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
