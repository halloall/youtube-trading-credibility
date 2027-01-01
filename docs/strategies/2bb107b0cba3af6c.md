# Rule card: 2bb107b0cba3af6c — Multiple Timeframe Analysis: Examples & Top-Down Rules | ChartMini Blog

- **Rule (one line):** Missing asset, direction, entry, exit, stop — Timeframe: 1h
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Multiple Timeframe Analysis: Examples & Top-Down Rules | ChartMini Blog](https://chartmini.com/blog/multiple-timeframe-analysis) (blog), published 2026-10-04T00:00:00Z
- **Source URL:** https://chartmini.com/blog/multiple-timeframe-analysis
- **Claim quote (stored):** "and display a 1-hour indicator. The 10:00–11:00 hourly bar is still forming. Its high, low, close, moving average input, RSI value, or other derived indicator may change before 11:00. TradingView's current MTF documentation distinguishes between higher-timeframe values that update while the larger bar is still forming and values that wait for the higher timeframe to close."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, entry condition, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 1h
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
- **Filters (claim record):** rsi / moving_average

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
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Missing: asset, entry condition, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/2bb107b0cba3af6c.json](../../data/claims/yitalks/2bb107b0cba3af6c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
