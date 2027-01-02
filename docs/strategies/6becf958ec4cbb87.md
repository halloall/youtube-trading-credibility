# Rule card: 6becf958ec4cbb87 — MNQ Nasdaq Futures Live Trading | ICT First Trade 83 Points: FVG Entry, Stop Loss, and Scaling Out

- **Rule (one line):** Missing timeframe, exit — Asset: MNQ, NQ; Side: short; Entry: Now that price has taken out the US session low, I entered a short position here, with my stop loss above the opening price.; Stop: Now that price has taken out the US session low, I entered a short position here, with my stop loss above the opening price.
- **Channel:** Laofeng Trading
- **Creator:** Laofeng Trading
- **Source:** [MNQ Nasdaq Futures Live Trading | ICT First Trade 83 Points: FVG Entry, Stop Loss, and Scaling Out](https://www.youtube.com/watch?v=mYl2xydZud4) (video), published 2026-10-28T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=mYl2xydZud4
- **Claim quote (stored):** "If price hits this opening range gap at the 0.5 level , 29863, then I will move my stop to breakeven. Of course, there are still nine minutes until the micro session, we can wait, or not. If you don't want to enter this trade, that's fine too you can wait for the micro session, then look for another bearish FVG to form above, but this FVG is not a very strong one."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, exit).
- **Claim testability:** partly_testable — Policy own_position: personal position update or stated plan for the creator's own position; not a repeatable rule..

## Rule detail

- **Asset:** MNQ, NQ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Now that price has taken out the US session low, I entered a short position here, with my stop loss above the opening price.
- **Stop:** Now that price has taken out the US session low, I entered a short position here, with my stop loss above the opening price.
- **Target:** As for the target, let's place it here at the Asian session low, because before this Asian session low, before 98, it's also an NDOG, so I’ll put it at this position, 817.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap
- **Regime (claim record):** range

- **Blocked:** Card incomplete: missing timeframe, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, stop, target. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), entry_rule (context), stop_rule (context), target_rule (context).
- **Claim testability reason:** Policy own_position: personal position update or stated plan for the creator's own position; not a repeatable rule.

## Data and links

- **Claim record:** [data/claims/laofeng-trading/6becf958ec4cbb87.json](../../data/claims/laofeng-trading/6becf958ec4cbb87.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
