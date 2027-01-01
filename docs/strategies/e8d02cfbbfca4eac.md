# Rule card: e8d02cfbbfca4eac — How to Build a Trading System in 2026: A Step-by-Step Guide | ChartMini Blog

- **Rule (one line):** Missing asset, exit, stop — Timeframe: daily; Side: long; Entry: Example: "Buy a stop-limit order 1 cent above the high of the candle that touched the 20-day EMA."
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [How to Build a Trading System in 2026: A Step-by-Step Guide | ChartMini Blog](https://chartmini.com/blog/how-to-build-your-own-trading-system-a-step-by-step-guide-2026) (blog), published 2026-05-31T00:00:00Z
- **Source URL:** https://chartmini.com/blog/how-to-build-your-own-trading-system-a-step-by-step-guide-2026
- **Claim quote (stored):** "The Setup (Condition): The context window that places you on high alert. Example: "The daily price pulls back to test the rising 20-day EMA, and the daily RSI drops below 40." Example: "The daily price pulls back to test the rising 20-day EMA, and the daily RSI drops below 40." The Trigger: The event that executes the trade."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Example: "Buy a stop-limit order 1 cent above the high of the candle that touched the 20-day EMA."
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi / ema

- **Blocked:** Card incomplete: missing asset, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context).
- **Claim testability reason:** Missing: asset, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/e8d02cfbbfca4eac.json](../../data/claims/yitalks/e8d02cfbbfca4eac.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
