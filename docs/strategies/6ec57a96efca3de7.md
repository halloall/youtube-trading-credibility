# Rule card: 6ec57a96efca3de7 — RSI Signals: Rules, Failure Swings, and Replay Tests | ChartMini Blog

- **Rule (one line):** Missing asset, direction, entry, exit, stop — Timeframe: daily
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [RSI Signals: Rules, Failure Swings, and Replay Tests | ChartMini Blog](https://chartmini.com/blog/rsi-indicator-guide-mastering-overbought-and-oversold-signals-2026) (blog), published 2026-08-03T00:00:00Z
- **Source URL:** https://chartmini.com/blog/rsi-indicator-guide-mastering-overbought-and-oversold-signals-2026
- **Claim quote (stored):** "At each lower-timeframe decision timestamp, use only higher-timeframe bars that were fully closed. Do not use the final close or RSI value of a daily, four-hour, or hourly bar that was still forming. Record the timezone, session boundary, bar-close timestamp, RSI implementation, and the exact value visible at the decision time."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, entry condition, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi

- **Blocked:** Card incomplete: missing asset, direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** Missing: asset, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/6ec57a96efca3de7.json](../../data/claims/yitalks/6ec57a96efca3de7.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
