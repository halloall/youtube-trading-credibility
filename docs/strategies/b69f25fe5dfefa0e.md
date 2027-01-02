# Rule card: b69f25fe5dfefa0e — Sniper Entry 5 Minute Scalping Strategy (4 Live Trades)

- **Rule (one line):** Missing asset, entry, stop — Timeframe: 5m; Side: short; Exit: sell at resistance, break in the trend line, break in the range, EMA, fair value gap.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [Sniper Entry 5 Minute Scalping Strategy (4 Live Trades)](https://www.youtube.com/watch?v=5t0ul7hkFfU) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=5t0ul7hkFfU
- **Claim quote (stored):** "And this was a 1 to4.4 riskreward ratio. This works because of discretion and all of those confluences, right? sell at resistance, break in the trend line, break in the range, EMA, fair value gap. We're adding all of these things together and then we're smashing our takerit. Now, this trade should have made me over $7,000, but it didn't."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, entry, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 5m
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** sell at resistance, break in the trend line, break in the range, EMA, fair value gap.
- **Exit:** sell at resistance, break in the trend line, break in the range, EMA, fair value gap.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** ema / gap / resistance / trend
- **Regime (claim record):** range

- **Blocked:** Card incomplete: missing asset, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim field sources:** timeframe (post_header).
- **Claim testability reason:** Missing: entry condition, stop/invalidation.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/b69f25fe5dfefa0e.json](../../data/claims/trade-with-pat/b69f25fe5dfefa0e.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
