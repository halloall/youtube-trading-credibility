# Rule card: 2cf13b62d95fdaea — Advanced TrendSpider Features: Automated Trendline Detection | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe, direction, entry, exit — Stop: Set volatility-adjusted stop loss: Calculate 1.0 to 1.5 times the 14-period ATR and position the stop beyond the swing anchor.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Advanced TrendSpider Features: Automated Trendline Detection | ChartMini Blog](https://chartmini.com/blog/advanced-trendspider-features-automated-trendline-detection-2026) (blog), published 2026-11-02T00:00:00Z
- **Source URL:** https://chartmini.com/blog/advanced-trendspider-features-automated-trendline-detection-2026
- **Claim quote (stored):** "Wait for bar close: Never execute on an intra-candle wick pierce wait for the full period candle to close to confirm rejection or breakout. Set volatility-adjusted stop loss: Calculate 1.0 to 1.5 times the 14-period ATR and position the stop beyond the swing anchor. Verify risk-to-reward ratio: Target the prior swing pivot"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, entry, exit).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** Set volatility-adjusted stop loss: Calculate 1.0 to 1.5 times the 14-period ATR and position the stop beyond the swing anchor.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** Verify risk-to-reward ratio: Target the prior swing pivot
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** atr / breakout

- **Blocked:** Card incomplete: missing asset, timeframe, direction, entry, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, entry, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, entry, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/2cf13b62d95fdaea.json](../../data/claims/yitalks/2cf13b62d95fdaea.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
