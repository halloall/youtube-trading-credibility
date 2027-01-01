# Rule card: 6a9a8db1e0dc9cd6 — Position trading: the strategy nobody talks about because it's boring | ChartMini Blog

- **Rule (one line):** Missing direction, entry, exit, stop — Asset: XYZ; Timeframe: weekly
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Position trading: the strategy nobody talks about because it's boring | ChartMini Blog](https://chartmini.com/blog/position-trading-guide) (blog), published 2026-04-09T00:00:00Z
- **Source URL:** https://chartmini.com/blog/position-trading-guide
- **Claim quote (stored):** "If a stock goes from $42 to $120, I want to be there for as much of that as possible. Fixed targets would have pulled me out at $55 or $70. The trailing stop IS my take-profit mechanism. The trend decides when I exit, not an arbitrary price target. Say XYZ Corp is trending higher on the weekly chart. It's been going up for 4 months, from $35 to $55."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition..

## Rule detail

- **Asset:** XYZ
- **Timeframe:** weekly
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Fixed targets would have pulled me out at $55 or $70.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** trend
- **Regime (claim record):** trending

- **Blocked:** Card incomplete: missing direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), target_rule (context), timeframe (context).
- **Claim testability reason:** Missing: entry condition.

## Data and links

- **Claim record:** [data/claims/yitalks/6a9a8db1e0dc9cd6.json](../../data/claims/yitalks/6a9a8db1e0dc9cd6.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
