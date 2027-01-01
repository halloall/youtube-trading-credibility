# Rule card: 1a2de0befbb7b29f — Once You Master Liquidity, You’ll Stop Making Dumb Trades

- **Rule (one line):** Missing asset, timeframe, stop — Side: short; Entry: I need 500,000 more short shares to get this position filled.; Exit: That should be easy, too." It's not because I need 500,000 buyers to fill my sell side order, right? I need buyers to to sell into, right?
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [Once You Master Liquidity, You’ll Stop Making Dumb Trades](https://www.youtube.com/watch?v=LM2AEAKrfDQ) (video), published 2026-11-07T15:30:12Z
- **Source URL:** https://www.youtube.com/watch?v=LM2AEAKrfDQ
- **Claim quote (stored):** "I need 500,000 more short shares to get this position filled. Now, I don't need just 500,000 shares cuz you may look at a volume graph at the bottom and say, "Wow, there's tons of shares being traded. That should be easy, too." It's not because I need 500,000 buyers to fill my sell side order, right? Make sense? I need buyers to to sell into, right?"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** I need 500,000 more short shares to get this position filled.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** That should be easy, too." It's not because I need 500,000 buyers to fill my sell side order, right? I need buyers to to sell into, right?
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** volume

- **Blocked:** Card incomplete: missing asset, timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/the-rumers/1a2de0befbb7b29f.json](../../data/claims/the-rumers/1a2de0befbb7b29f.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
