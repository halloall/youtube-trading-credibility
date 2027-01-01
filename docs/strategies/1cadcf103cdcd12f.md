# Rule card: 1cadcf103cdcd12f — DEMA Indicator on TradingView: Formula, 9 DEMA & Testing | ChartMini Blog

- **Rule (one line):** Missing asset, exit, stop — Timeframe: daily; Side: short; Entry: Wait for price to tag the DEMA line and print a clear rejection candle in the direction of the main trend, rather than buying blindly the instant price touches the line.
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [DEMA Indicator on TradingView: Formula, 9 DEMA & Testing | ChartMini Blog](https://chartmini.com/blog/double-exponential-moving-average-dema-tradingview-tutorial) (blog), published 2026-11-24T00:00:00Z
- **Source URL:** https://chartmini.com/blog/double-exponential-moving-average-dema-tradingview-tutorial
- **Claim quote (stored):** "Look for bearish crosses below DEMA 21 only when price is beneath the macro baseline. Size your initial stop using 1.5 × ATR(14) rather than a fixed dollar target so normal volatility does not stop you out early. On 1-hour or daily trend legs, a 21-period or 50-period DEMA often holds as a rising floor during shallow pullbacks."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Missing: asset, exit or stop..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Wait for price to tag the DEMA line and print a clear rejection candle in the direction of the main trend, rather than buying blindly the instant price touches the line.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** atr / pullback / trend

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
- **Context-filled fields in the claim record:** entry_condition, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), timeframe (context).
- **Claim testability reason:** Missing: asset, exit or stop.

## Data and links

- **Claim record:** [data/claims/yitalks/1cadcf103cdcd12f.json](../../data/claims/yitalks/1cadcf103cdcd12f.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
