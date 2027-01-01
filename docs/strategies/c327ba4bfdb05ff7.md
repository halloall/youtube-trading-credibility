# Rule card: c327ba4bfdb05ff7 — 8 Simple Entry Signals for Trend-Following Strategies

- **Rule (one line):** Missing asset, timeframe, stop — Side: long; Entry: Entry: When price breaks out following a period of unusually low volatility. A simple example: enter long when price closes above the recent high after ATR has fallen to a multi-month low.; Exit: If the exit determines how much of a trend you keep, the entry determines which trends you even try to capture.
- **Channel:** Algomatic Trading Database
- **Creator:** Algomatic Trading Database
- **Source:** [8 Simple Entry Signals for Trend-Following Strategies](https://algomatictrading.substack.com/p/8-simple-entry-signals-for-trend) (blog), published 2026-09-20T07:01:30Z
- **Source URL:** https://algomatictrading.substack.com/p/8-simple-entry-signals-for-trend
- **Claim quote (stored):** "7. Volatility Contraction Breakout Entry: When price breaks out following a period of unusually low volatility. The idea, sometimes called a “volatility squeeze,” is that periods of contraction can lead to sharp directional moves. A simple example: enter long when price closes above the recent high after ATR has fallen to a multi-month low."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Entry: When price breaks out following a period of unusually low volatility. A simple example: enter long when price closes above the recent high after ATR has fallen to a multi-month low.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** If the exit determines how much of a trend you keep, the entry determines which trends you even try to capture.
- **Exit:** If the exit determines how much of a trend you keep, the entry determines which trends you even try to capture.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** atr / breakout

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
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/algomatic-trading-database/c327ba4bfdb05ff7.json](../../data/claims/algomatic-trading-database/c327ba4bfdb05ff7.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
