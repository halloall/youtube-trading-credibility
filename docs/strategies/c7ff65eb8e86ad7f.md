# Rule card: c7ff65eb8e86ad7f — Backtesting and Study Structure, Liquidity and POI

- **Rule (one line):** Missing asset, exit, stop — Timeframe: weekly; Side: long; Entry: You know, price can use this AVG to buy.
- **Channel:** Day Trading Geek
- **Creator:** Day Trading Geek
- **Source:** [Backtesting and Study Structure, Liquidity and POI](https://www.youtube.com/watch?v=M4zv652xBdE) (video), published 2026-11-16T09:24:56Z
- **Source URL:** https://www.youtube.com/watch?v=M4zv652xBdE
- **Claim quote (stored):** "After market opens, you see. Now from from our from our weekly view, notice that I have to start from my weekly. There's no major buy level around here that the price is going to buy from. So, this is just a fair value gap, the AVG around here. You know, price can use this AVG to buy."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** weekly
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** You know, price can use this AVG to buy.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap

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
- **Context-filled fields in the claim record:** entry_condition, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), timeframe (context).
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/day-trading-geek/c7ff65eb8e86ad7f.json](../../data/claims/day-trading-geek/c7ff65eb8e86ad7f.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
