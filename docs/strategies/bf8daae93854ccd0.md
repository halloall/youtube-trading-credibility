# Rule card: bf8daae93854ccd0 — Penny Stock Trading Guide: Risks, OTC & Due Diligence | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit, stop — Side: short; Entry: recent volume and whether activity is concentrated in a short burst
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Penny Stock Trading Guide: Risks, OTC & Due Diligence | ChartMini Blog](https://chartmini.com/blog/penny-stock-trading-guide) (blog), published 2026-08-13T00:00:00Z
- **Source URL:** https://chartmini.com/blog/penny-stock-trading-guide
- **Claim quote (stored):** "A stock can be volatile and still be a poor trading instrument. Check: bid-ask spread relative to price recent volume and whether activity is concentrated in a short burst visible depth if your broker provides it how price behaves when orders hit the bid or lift the ask whether halts or discontinuous prints have occurred"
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

- **Entry:** recent volume and whether activity is concentrated in a short burst
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** volume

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
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/bf8daae93854ccd0.json](../../data/claims/yitalks/bf8daae93854ccd0.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
