# Rule card: aa8aceb29ee9ecce — 2 GOLD Trading Strategies are BETTER Than 1

- **Rule (one line):** Missing timeframe, direction, entry, exit — Asset: GOLD; Stop: After a couple hours, I moved my stop loss to the entry price right here.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [2 GOLD Trading Strategies are BETTER Than 1](https://www.youtube.com/watch?v=85TQBLttAgg) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=85TQBLttAgg
- **Claim quote (stored):** "We get the price break and close above that trend line. That's an indication that the market is ready to shift in the opposite direction. We have this significant pullback right here to our point of interest and we just need a few multiple confirmations to get into the trade. The next step is we can enter the trade at the retest or at an engulfing candle."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, direction, entry, exit).
- **Claim testability:** partly_testable — Missing: entry condition, target/exit..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** After a couple hours, I moved my stop loss to the entry price right here.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback / trend

- **Blocked:** Card incomplete: missing timeframe, direction, entry, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, direction, entry, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, direction, entry, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), stop_rule (context).
- **Claim testability reason:** Missing: entry condition, target/exit.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/aa8aceb29ee9ecce.json](../../data/claims/trade-with-pat/aa8aceb29ee9ecce.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
