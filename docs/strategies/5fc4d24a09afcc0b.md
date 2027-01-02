# Rule card: 5fc4d24a09afcc0b — Start Trading Forex from Scratch (A 2025 Beginner's Guide)

- **Rule (one line):** Missing asset, entry, exit, stop — Timeframe: daily; Side: neutral
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [Start Trading Forex from Scratch (A 2025 Beginner's Guide)](https://www.youtube.com/watch?v=r2UlvqXJrQQ) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=r2UlvqXJrQQ
- **Claim quote (stored):** "This is a good way to start trading when you're first starting out. So, we're trading from our support level. We have our range break, and we want the pullback. That's all we're looking for on this trading position. So, let's go ahead and see what happens as price comes down, taps into our level, and then starts pushing up, and does smash our take profit right there for a fantastic win of $1."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** neutral
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** So, let's go ahead and see what happens as price comes down, taps into our level, and then starts pushing up, and does smash our take profit right there for a fantastic win of $1.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback / support
- **Regime (claim record):** range

- **Blocked:** Card incomplete: missing asset, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** target_rule (context), timeframe (context).
- **Claim testability reason:** Missing: entry condition, stop/invalidation.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/5fc4d24a09afcc0b.json](../../data/claims/trade-with-pat/5fc4d24a09afcc0b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
