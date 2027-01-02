# Rule card: 3c5b3b7ded94c1aa — Shotgun Saturday February 01, 2025

- **Rule (one line):** Missing timeframe, entry, exit, stop — Asset: SO; Side: both
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [Shotgun Saturday February 01, 2025](https://www.youtube.com/watch?v=ApRUZj_bDTs) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=ApRUZj_bDTs
- **Claim quote (stored):** "was short now they can go in and start working back towards the discount and the range okay and first percent of fair value Gap if you extend that over into the afternoon it becomes an inversion fair value Gap there so it's changing its characteristic from bullish to bearish so what's an easy little hanging fruit objective that can be utilized to as a draw on liquidity and"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** SO
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap
- **Regime (claim record):** range

- **Blocked:** Card incomplete: missing timeframe, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** asset. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context).
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/inner-circle-trader/3c5b3b7ded94c1aa.json](../../data/claims/inner-circle-trader/3c5b3b7ded94c1aa.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
