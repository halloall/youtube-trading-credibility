# Rule card: f32532d7bcfecb7b — Bollinger Bands Squeeze & Breakout Strategy: Rules & Math | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, direction, entry — Exit: Middle-band trailing stop: Hold while closes stay above the rising 20-SMA (%b > 0.50) and exit on the first confirmed close back below the middle band.; Stop: Middle-band trailing stop: Hold while closes stay above the rising 20-SMA (%b > 0.50) and exit on the first confirmed close back below the middle band.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Bollinger Bands Squeeze & Breakout Strategy: Rules & Math | ChartMini Blog](https://chartmini.com/blog/bollinger-bands-squeeze-strategy-catching-explosive-moves-2026) (blog), published 2026-12-08T00:00:00Z
- **Source URL:** https://chartmini.com/blog/bollinger-bands-squeeze-strategy-catching-explosive-moves-2026
- **Claim quote (stored):** "In strong trends, price walks the band—printing consecutive closes near the upper envelope while %b remains above 0.50. Two objective exit rules keep you in winning trends without giving back the whole move: Middle-band trailing stop: Hold while closes stay above the rising 20-SMA (%b > 0.50) and exit on the first confirmed close back below the middle band."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, entry).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** Middle-band trailing stop: Hold while closes stay above the rising 20-SMA (%b > 0.50) and exit on the first confirmed close back below the middle band.
- **Target:** Middle-band trailing stop: Hold while closes stay above the rising 20-SMA (%b > 0.50) and exit on the first confirmed close back below the middle band.
- **Exit:** Middle-band trailing stop: Hold while closes stay above the rising 20-SMA (%b > 0.50) and exit on the first confirmed close back below the middle band.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** sma

- **Blocked:** Card incomplete: missing asset, timeframe, direction, entry; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, entry; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, entry; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, exit. The generator used the stored record as-is and added no other values.
- **Claim field sources:** exit_rule (context), stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/f32532d7bcfecb7b.json](../../data/claims/yitalks/f32532d7bcfecb7b.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
