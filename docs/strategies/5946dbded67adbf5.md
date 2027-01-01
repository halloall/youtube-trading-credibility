# Rule card: 5946dbded67adbf5 — Avoid Backtesting Mistakes and Build Systems That Actually Work in Live Markets

- **Rule (one line):** Missing timeframe, entry, stop — Asset: QQQ, GOLD; Side: neutral; Exit: ✅ Representative Data: Backtested through 1990–2025, covering dot-com, 2008, and 2020 crashes.
- **Channel:** Algomatic Trading Database
- **Creator:** Algomatic Trading Database
- **Source:** [Avoid Backtesting Mistakes and Build Systems That Actually Work in Live Markets](https://algomatictrading.substack.com/p/avoid-backtesting-mistakes-and-build) (blog), published 2026-01-04T08:30:38Z
- **Source URL:** https://algomatictrading.substack.com/p/avoid-backtesting-mistakes-and-build
- **Claim quote (stored):** "That’s it. Just a clean breakout logic tested across 35 years of Nasdaq and Gold data. Here’s why it’s a great case study: ✅ Representative Data: Backtested through 1990–2025, covering dot-com, 2008, and 2020 crashes. ✅ Costs Included: Slippage and spreads accounted for. ✅ No Overfitting: Works with broad lookback ranges. ✅ Out-of-Sample Resilience: Performs consistently in the last 15 years."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, entry, stop).
- **Claim testability:** partly_testable — Missing: timeframe, entry condition..

## Rule detail

- **Asset:** QQQ, GOLD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** neutral
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** ✅ Representative Data: Backtested through 1990–2025, covering dot-com, 2008, and 2020 crashes.
- **Exit:** ✅ Representative Data: Backtested through 1990–2025, covering dot-com, 2008, and 2020 crashes.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)
- **Filters (claim record):** breakout
- **Regime (claim record):** range

- **Blocked:** Card incomplete: missing timeframe, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim testability reason:** Missing: timeframe, entry condition.

## Data and links

- **Claim record:** [data/claims/algomatic-trading-database/5946dbded67adbf5.json](../../data/claims/algomatic-trading-database/5946dbded67adbf5.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
