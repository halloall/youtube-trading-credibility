# Rule card: ba51fa0b3eabba91 — Post PPI NQ Futures Commentary \ Weekly Analysis Delivered - 07/15/2026

- **Rule (one line):** Missing direction, entry, exit — Asset: NQ; Timeframe: weekly; Stop: And it just so happens that my stop loss it traded to the price of the stock but the spread did not permit it and the quote-unquote volume in the exchange and pairing of orders did not permit that execution there.
- **Channel:** The Inner Circle Trader
- **Creator:** The Inner Circle Trader
- **Source:** [Post PPI NQ Futures Commentary \ Weekly Analysis Delivered - 07/15/2026](https://www.youtube.com/watch?v=LBrsLPKXZ2E) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=LBrsLPKXZ2E
- **Claim quote (stored):** "There it is. Right underneath the little cursor thing and I'm adding more there. And it just so happens that my stop loss it traded to the price of the stock but the spread did not permit it and the quote-unquote volume in the exchange and pairing of orders did not permit that execution there. And it went lower. Now, if it would have stopped me out, okay?"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, entry, exit).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** NQ
- **Timeframe:** weekly
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** And it just so happens that my stop loss it traded to the price of the stock but the spread did not permit it and the quote-unquote volume in the exchange and pairing of orders did not permit that execution there.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** volume

- **Blocked:** Card incomplete: missing direction, entry, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, entry, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, entry, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/inner-circle-trader/ba51fa0b3eabba91.json](../../data/claims/inner-circle-trader/ba51fa0b3eabba91.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
