# Rule card: c3533c6ccf4afa5a — 2 Monster Trades. 1 Boring Strategy.

- **Rule (one line):** Missing exit — Asset: ES; Timeframe: 1h; Side: long; Entry: We don't want to start forcing trades or looking for shorts.; Stop: This is going to be my entry, and my stop loss is going to be placed just below. Because I don't know if the price is going to reverse or continue higher, what I like doing in cases like that is just moving my stop loss above my entry and booking partial profits.
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [2 Monster Trades. 1 Boring Strategy.](https://www.youtube.com/watch?v=dOl7kKPXrnA) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=dOl7kKPXrnA
- **Claim quote (stored):** "We don't want to start forcing trades or looking for shorts. We want to wait for the price to calm down and to build a new structure. In a few hours later, the price is back down into our breakout area. So, this breakout area becomes our new structure. We want to go with the trend and look for long setups at that zone."
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (exit).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** ES
- **Timeframe:** 1h
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** We don't want to start forcing trades or looking for shorts.
- **Stop:** This is going to be my entry, and my stop loss is going to be placed just below. Because I don't know if the price is going to reverse or continue higher, what I like doing in cases like that is just moving my stop loss above my entry and booking partial profits.
- **Target:** Now, my first target is the previous high right here.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout / trend

- **Blocked:** 2027-01-01: ES=F 1h and 15m bars are stored, but the claim gives no entry trigger, exit rule or numeric stop/target beyond "just below" and "previous high".

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: ES=F 1h and 15m bars are stored, but the claim gives no entry trigger, exit rule or numeric stop/target beyond "just below" and "previous high".

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, target, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** No stored ES intraday bars exist and the rule additionally requires 15m confirmation data, so the spec remains data-blocked.
- **Existing spec blocked reason:** 2027-01-01: ES=F 1h and 15m bars are stored, but the claim gives no entry trigger, exit rule or numeric stop/target beyond "just below" and "previous high".
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/the-rumers/c3533c6ccf4afa5a.json](../../data/claims/the-rumers/c3533c6ccf4afa5a.json)
- **Spec:** [specs/c3533c6ccf4afa5a.yaml](../../specs/c3533c6ccf4afa5a.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
