# Rule card: bae63eda74d880fc — Backtesting and Study Structure, Liquidity and POI

- **Rule (one line):** Missing stop — Asset: GOLD; Timeframe: daily; Side: both; Entry: So maybe once a new week starts, the new day candle starts, price going to come fill this key level and then we're going to see buy.; Exit: Then we're having a sell key level at the top around here on the daily time frame.
- **Channel:** Day Trading Geek
- **Creator:** Day Trading Geek
- **Source:** [Backtesting and Study Structure, Liquidity and POI](https://www.youtube.com/watch?v=bIrdKVkpzZg) (video), published 2026-12-14T08:17:37Z
- **Source URL:** https://www.youtube.com/watch?v=bIrdKVkpzZg
- **Claim quote (stored):** "So maybe once a new week starts, the new day candle starts, price going to come fill this key level and then we're going to see buy. Right, very like that's what's going to happen. Then we're having a sell key level at the top around here on the daily time frame. Possible sell key level. Um possible buy key level right here."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** So maybe once a new week starts, the new day candle starts, price going to come fill this key level and then we're going to see buy.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** Then we're having a sell key level at the top around here on the daily time frame.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (stored_text), entry_rule (context).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/day-trading-geek/bae63eda74d880fc.json](../../data/claims/day-trading-geek/bae63eda74d880fc.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
