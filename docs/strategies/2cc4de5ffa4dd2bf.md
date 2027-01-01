# Rule card: 2cc4de5ffa4dd2bf — Backtesting and Study Structure, Liquidity and POI

- **Rule (one line):** Missing asset, stop — Timeframe: daily; Side: both; Entry: Notice my the sale I had, but there was this four hour time frame buy key level, which is a major support level that the price got to.; Exit: So price got there and started buying, but I was still looking to sell, right?
- **Channel:** Day Trading Geek
- **Creator:** Day Trading Geek
- **Source:** [Backtesting and Study Structure, Liquidity and POI](https://www.youtube.com/watch?v=GiUMxjfs2Ok) (video), published 2026-11-09T08:23:14Z
- **Source URL:** https://www.youtube.com/watch?v=GiUMxjfs2Ok
- **Claim quote (stored):** "I started selling from this zone. Notice my the sale I had, but there was this four hour time frame buy key level, which is a major support level that the price got to. So price got there and started buying, but I was still looking to sell, right? And if you even check your daily, it was also there. Notice a daily time frame key level as well."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Notice my the sale I had, but there was this four hour time frame buy key level, which is a major support level that the price got to.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** So price got there and started buying, but I was still looking to sell, right?
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** support

- **Blocked:** Card incomplete: missing asset, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), timeframe (context).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/day-trading-geek/2cc4de5ffa4dd2bf.json](../../data/claims/day-trading-geek/2cc4de5ffa4dd2bf.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
