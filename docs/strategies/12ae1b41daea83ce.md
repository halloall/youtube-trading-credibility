# Rule card: 12ae1b41daea83ce — The Only Trading Indicator I’ve Used For 20 Years

- **Rule (one line):** Missing direction, entry, exit, stop — Asset: META; Timeframe: daily
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [The Only Trading Indicator I’ve Used For 20 Years](https://www.youtube.com/watch?v=1yrYWtxD6EA) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=1yrYWtxD6EA
- **Claim quote (stored):** "If the if the instrument is extended above or below the VWAP by 20% of that number, that's adequate enough. And let me show you how that works. we go back to the intraday five minute and if we take $16 and we multiply that daily ATR by 20%. It's going to give us about $320. So at any given time the price of Meta extends $3.20 above or $3.20 below the VWAP."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** META
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** atr / vwap

- **Blocked:** Card incomplete: missing direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/the-rumers/12ae1b41daea83ce.json](../../data/claims/the-rumers/12ae1b41daea83ce.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
