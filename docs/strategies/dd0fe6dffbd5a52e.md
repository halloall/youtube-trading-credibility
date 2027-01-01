# Rule card: dd0fe6dffbd5a52e — QQQ Moving Average Strategy: Backtest Results

- **Rule (one line):** Missing stop — Asset: QQQ; Timeframe: daily; Side: both; Entry: When QQQ's price crosses above its 225-day moving average, you buy.; Exit: When it crosses below, you sell and move to cash.
- **Channel:** Financial Wisdom
- **Creator:** Financial Wisdom
- **Source:** [QQQ Moving Average Strategy: Backtest Results](https://www.financialwisdomtv.com/post/qqq-trading-strategy-that-beats-the-market-proven-backtest-results) (blog), published 2025-08-18T08:19:02Z
- **Source URL:** https://www.financialwisdomtv.com/post/qqq-trading-strategy-that-beats-the-market-proven-backtest-results
- **Claim quote (stored):** "Strategy One: The 225-Day Moving Average System This couldn't be more straightforward. When QQQ's price crosses above its 225-day moving average, you buy. When it crosses below, you sell and move to cash. That's it. The results over 25 years from January 2000 to February 2025? This simple system delivered 1,061% returns versus 628% for buy-and-hold."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** partly_testable — Missing: exit or stop..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** daily
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** When QQQ's price crosses above its 225-day moving average, you buy.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** When it crosses below, you sell and move to cash.
- **Size:** This simple system delivered 1,061% returns versus 628% for buy-and-hold.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average

- **Blocked:** Card incomplete: missing stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), entry_rule (context), timeframe (stored_text).
- **Claim record missing field:** exit or stop
- **Claim testability reason:** Missing: exit or stop.

## Data and links

- **Claim record:** [data/claims/financial-wisdom/dd0fe6dffbd5a52e.json](../../data/claims/financial-wisdom/dd0fe6dffbd5a52e.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
