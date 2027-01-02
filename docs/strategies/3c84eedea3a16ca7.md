# Rule card: 3c84eedea3a16ca7 — 2 Step Supply & Demand Trading Strategy (That Actually Works)

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: short; Entry: So, I would pull my target up to this level right here, let that trade tap in, enter the position, and if all goes well, I smash the take profit.
- **Channel:** Trade with Pat
- **Creator:** Trade with Pat
- **Source:** [2 Step Supply & Demand Trading Strategy (That Actually Works)](https://www.youtube.com/watch?v=LpeThhwHiGA) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=LpeThhwHiGA
- **Claim quote (stored):** "In this one, we had three red candles, but one of them was absolutely massive, and it does help if we get a fair value gap as well. If you don't know what that is, check out some of my other videos. And then you can see here, I wait for that pullback. I want to get price at the level right up here. I want to go short at that level of supply."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** So, I would pull my target up to this level right here, let that trade tap in, enter the position, and if all goes well, I smash the take profit.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** So, I would pull my target up to this level right here, let that trade tap in, enter the position, and if all goes well, I smash the take profit.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback / gap

- **Blocked:** Card incomplete: missing asset, timeframe, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, target. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), target_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/trade-with-pat/3c84eedea3a16ca7.json](../../data/claims/trade-with-pat/3c84eedea3a16ca7.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
