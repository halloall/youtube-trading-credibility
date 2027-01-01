# Rule card: f60f91fda8edfd0f — Day Trading Practice Simulator: A Structured Replay Session | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, direction — Entry: To maintain realistic training, log an assumed execution friction penalty for each simulated entry and stop-loss exit:; Exit: To maintain realistic training, log an assumed execution friction penalty for each simulated entry and stop-loss exit:; Stop: To maintain realistic training, log an assumed execution friction penalty for each simulated entry and stop-loss exit:
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Day Trading Practice Simulator: A Structured Replay Session | ChartMini Blog](https://chartmini.com/blog/day-trading-practice-simulator-replay-session) (blog), published 2026-11-08T00:00:00Z
- **Source URL:** https://chartmini.com/blog/day-trading-practice-simulator-replay-session
- **Claim quote (stored):** "In live day trading, order queue dynamics, market impact, and widening bid-ask spreads create execution drift. To maintain realistic training, log an assumed execution friction penalty for each simulated entry and stop-loss exit: If a simulated strategy relies on 2-pip targets while absorbing 1.5-pip spread frictions, the edge vanishes in real markets."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** To maintain realistic training, log an assumed execution friction penalty for each simulated entry and stop-loss exit:
- **Stop:** To maintain realistic training, log an assumed execution friction penalty for each simulated entry and stop-loss exit:
- **Target:** If a simulated strategy relies on 2-pip targets while absorbing 1.5-pip spread frictions, the edge vanishes in real markets.
- **Exit:** To maintain realistic training, log an assumed execution friction penalty for each simulated entry and stop-loss exit:
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing asset, timeframe, direction; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — size:** creator did not state position size or risk per trade.
- **Context-filled fields in the claim record:** target. The generator used the stored record as-is and added no other values.
- **Claim field sources:** target_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/f60f91fda8edfd0f.json](../../data/claims/yitalks/f60f91fda8edfd0f.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
