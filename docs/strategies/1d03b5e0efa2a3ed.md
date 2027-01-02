# Rule card: 1d03b5e0efa2a3ed — The 5 Minute Scalping Strategy I'm OBSESSED with (M&M Range Trading)

- **Rule (one line):** Missing asset, exit, stop — Timeframe: 5m; Side: long; Entry: Then I sell when price is at the top of the range and I buy when price is at the bottom of the range.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [The 5 Minute Scalping Strategy I'm OBSESSED with (M&M Range Trading)](https://www.youtube.com/watch?v=xlkkSAAHDiM) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=xlkkSAAHDiM
- **Claim quote (stored):** "This is why I'm a range trader. Price bounces between this range more than it breaks out from this range. So, if we're taking shorts near the top and we're buying near the bottom, we're going to give ourselves higher probabilities of winning trades in the long term. Don't worry, I'll show you a bunch of live trades later in the video. Now, let's get into step two, the micro range."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 5m
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Then I sell when price is at the top of the range and I buy when price is at the bottom of the range.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Regime (claim record):** range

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
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), timeframe (post_header).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/1d03b5e0efa2a3ed.json](../../data/claims/trade-with-pat/1d03b5e0efa2a3ed.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
