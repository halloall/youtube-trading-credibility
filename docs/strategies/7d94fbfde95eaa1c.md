# Rule card: 7d94fbfde95eaa1c — Momentum Trading Guide 2026: Setups, Risk Filters, and Replay Practice | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, exit — Side: neutral; Entry: Enter only if price holds the gap and breaks the opening range high.; Stop: Place the stop below the opening range low or another predefined invalidation level.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Momentum Trading Guide 2026: Setups, Risk Filters, and Replay Practice | ChartMini Blog](https://chartmini.com/blog/momentum-trading-guide-2026) (blog), published 2026-06-05T00:00:00Z
- **Source URL:** https://chartmini.com/blog/momentum-trading-guide-2026
- **Claim quote (stored):** "Identify the catalyst before the market opens. Avoid entering in the first emotional spike. Wait 15 to 30 minutes for the opening range to form. Enter only if price holds the gap and breaks the opening range high. Place the stop below the opening range low or another predefined invalidation level. Prior close: $50 Gap open: $53"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** neutral
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Enter only if price holds the gap and breaks the opening range high.
- **Stop:** Place the stop below the opening range low or another predefined invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap
- **Regime (claim record):** range

- **Blocked:** Card incomplete: missing asset, timeframe, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/7d94fbfde95eaa1c.json](../../data/claims/yitalks/7d94fbfde95eaa1c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
