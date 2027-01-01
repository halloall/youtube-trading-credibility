# Rule card: cba830b03aebcad8 — Stop-Loss & Take-Profit: Levels, Orders, Position Size | ChartMini Blog

- **Rule (one line):** Missing asset, timeframe — Side: both; Entry: For a short setup, reverse the subtraction (stop trigger price - entry price for price risk, and entry price - target price for reward).; Exit: For a short setup, reverse the subtraction (stop trigger price - entry price for price risk, and entry price - target price for reward).; Stop: For a long setup where the target sits above entry and the protective stop sits below entry, compute unit distances before sizing the trade:
- **Channel:** 已泰
- **Creator:** 已泰
- **Source:** [Stop-Loss & Take-Profit: Levels, Orders, Position Size | ChartMini Blog](https://chartmini.com/blog/how-to-set-stop-loss-and-take-profit-orders-a-guide-to-protecting-your-capital-2026) (blog), published 2026-10-27T00:00:00Z
- **Source URL:** https://chartmini.com/blog/how-to-set-stop-loss-and-take-profit-orders-a-guide-to-protecting-your-capital-2026
- **Claim quote (stored):** "For a long setup where the target sits above entry and the protective stop sits below entry, compute unit distances before sizing the trade: For a short setup, reverse the subtraction (stop trigger price - entry price for price risk, and entry price - target price for reward)."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** For a short setup, reverse the subtraction (stop trigger price - entry price for price risk, and entry price - target price for reward).
- **Stop:** For a long setup where the target sits above entry and the protective stop sits below entry, compute unit distances before sizing the trade:
- **Target:** For a short setup, reverse the subtraction (stop trigger price - entry price for price risk, and entry price - target price for reward).
- **Exit:** For a short setup, reverse the subtraction (stop trigger price - entry price for price risk, and entry price - target price for reward).
- **Size:** For a short setup, reverse the subtraction (stop trigger price - entry price for price risk, and entry price - target price for reward).
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/yitalks/cba830b03aebcad8.json](../../data/claims/yitalks/cba830b03aebcad8.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
