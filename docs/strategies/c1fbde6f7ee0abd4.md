# Rule card: c1fbde6f7ee0abd4 — Can Simple Changes Improve the Turtle Trading Strategy? (21% Annual Returns)

- **Rule (one line):** Missing asset — Timeframe: daily; Side: neutral; Entry: Enter when price reaches the highest high of the preceding 55 completed sessions. In other words, you can enter at any time intraday whenever it breaks above.; Exit: Move the stop to breakeven after a gain of 1R. Sell half the position after a favorable move of four N.; Stop: Place the initial stop two Ns below the entry price. Exit through the protective stop or a break below the preceding 20-day low.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source:** [Can Simple Changes Improve the Turtle Trading Strategy? (21% Annual Returns)](https://quantifiedstrategies.substack.com/p/can-simple-changes-improve-the-turtle) (blog), published 2026-11-10T08:38:50Z
- **Source URL:** https://quantifiedstrategies.substack.com/p/can-simple-changes-improve-the-turtle
- **Claim quote (stored):** "Enter when price reaches the highest high of the preceding 55 completed sessions. This is a breakout order during the session, rather than a requirement to wait for a closing-price breakout. In other words, you can enter at any time intraday whenever it breaks above. Set an initial volatility stop. Measure volatility using the 20-day average true range (called “N” in the paper)."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset).
- **Claim testability:** partly_testable — Missing: asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** neutral
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Enter when price reaches the highest high of the preceding 55 completed sessions. In other words, you can enter at any time intraday whenever it breaks above.
- **Stop:** Place the initial stop two Ns below the entry price. Exit through the protective stop or a break below the preceding 20-day low.
- **Target:** Move the stop to breakeven after a gain of 1R.
- **Exit:** Move the stop to breakeven after a gain of 1R. Sell half the position after a favorable move of four N.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout
- **Regime (claim record):** range

- **Blocked:** Card incomplete: missing asset; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** asset
- **Claim testability reason:** Missing: asset.

## Data and links

- **Claim record:** [data/claims/quantified-strategies/c1fbde6f7ee0abd4.json](../../data/claims/quantified-strategies/c1fbde6f7ee0abd4.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
