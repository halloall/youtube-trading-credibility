# Rule card: ab9eea0cce859a96 — How to Stop Taking DUMB Trades in Choppy Markets (Live Trading)

- **Rule (one line):** Missing timeframe, stop — Asset: QQQ; Side: both; Entry: Because this is where amateur traders place their buy orders and chase breakouts. And institutional traders use that information to sell into their buy orders.; Exit: On the other hand, if the price reaches the upper line, I'm only looking to sell or to short. And institutional traders use that information to sell into their buy orders.
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [How to Stop Taking DUMB Trades in Choppy Markets (Live Trading)](https://www.youtube.com/watch?v=avCqX8ephOU) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=avCqX8ephOU
- **Claim quote (stored):** "On the other hand, if the price reaches the upper line, I'm only looking to sell or to short. Why? Because this is where amateur traders place their buy orders and chase breakouts. And institutional traders use that information to sell into their buy orders. So, these two lines are not my entry, they're just telling me where to pay attention to the price."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation, target/exit..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Because this is where amateur traders place their buy orders and chase breakouts. And institutional traders use that information to sell into their buy orders.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** On the other hand, if the price reaches the upper line, I'm only looking to sell or to short. And institutional traders use that information to sell into their buy orders.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** Card incomplete: missing timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/the-rumers/ab9eea0cce859a96.json](../../data/claims/the-rumers/ab9eea0cce859a96.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
