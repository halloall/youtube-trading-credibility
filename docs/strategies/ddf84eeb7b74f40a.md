# Rule card: ddf84eeb7b74f40a — Forex spread explained: the hidden fee you're always paying | ChartMini Blog

- **Rule (one line):** Missing timeframe, stop — Asset: EURUSD; Side: both; Entry: The second (1.10016) is the ask — the price you can buy at.; Exit: The first number (1.10008) is the bid — the price you can sell at.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Forex spread explained: the hidden fee you're always paying | ChartMini Blog](https://chartmini.com/blog/forex-spread-explained-transaction-costs) (blog), published 2026-07-29T00:00:00Z
- **Source URL:** https://chartmini.com/blog/forex-spread-explained-transaction-costs
- **Claim quote (stored):** "When you look at a forex price on any broker platform, you'll see two numbers. EUR/USD might show 1.10008 / 1.10016. The first number (1.10008) is the bid — the price you can sell at. The second (1.10016) is the ask — the price you can buy at. The difference between them is 0.8 pips."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: timeframe, exit or stop..

## Rule detail

- **Asset:** EURUSD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The second (1.10016) is the ask — the price you can buy at.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** The first number (1.10008) is the bid — the price you can sell at.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, asset. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), entry_rule (context).
- **Claim testability reason:** Missing: timeframe, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/ddf84eeb7b74f40a.json](../../data/claims/yitalks/ddf84eeb7b74f40a.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
