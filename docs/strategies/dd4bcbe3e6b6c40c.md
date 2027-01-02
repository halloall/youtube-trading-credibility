# Rule card: dd4bcbe3e6b6c40c — Trading Gold was HARD until I Learned this STRATEGY

- **Rule (one line):** Missing timeframe, entry, stop — Asset: GOLD; Side: short; Exit: Now, let me show you on the sell example.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [Trading Gold was HARD until I Learned this STRATEGY](https://www.youtube.com/watch?v=gd3z9yK8sgg) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=gd3z9yK8sgg
- **Claim quote (stored):** "We enter the trading position and it's going to shoot up all the way to our takerit. It's really, really that simple. Now, let me show you on the sell example. Let's turn that orb and targets on. You can see here broke out the bottom of the orb."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, entry, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** Now, let me show you on the sell example.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing timeframe, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim field sources:** assets (post_header).
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/dd4bcbe3e6b6c40c.json](../../data/claims/trade-with-pat/dd4bcbe3e6b6c40c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
