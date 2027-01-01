# Rule card: 732e2ba7fbfafc25 — Living Day Trading Using Structure, Liquidity and POI

- **Rule (one line):** Missing asset, direction, exit, stop — Timeframe: 15m; Entry: Whatever entry that is showing, that's what you're going to make use of.
- **Channel:** Day Trading Geek
- **Creator:** Day Trading Geek
- **Source:** [Living Day Trading Using Structure, Liquidity and POI](https://www.youtube.com/watch?v=Zz6sqyobOto) (video), published 2026-12-02T20:06:09Z
- **Source URL:** https://www.youtube.com/watch?v=Zz6sqyobOto
- **Claim quote (stored):** "So if you go to your breakout app, use the 15 minutes time frame order block on the chart, then you use it you use the entry that is showing. Right? Whatever entry that is showing, that's what you're going to make use of. Believe you got it. >> So once you've done breakouts, you're using breakouts you go to your charts, you see the order block."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 15m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Whatever entry that is showing, that's what you're going to make use of.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** Card incomplete: missing asset, direction, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, direction, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, direction, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/day-trading-geek/732e2ba7fbfafc25.json](../../data/claims/day-trading-geek/732e2ba7fbfafc25.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
