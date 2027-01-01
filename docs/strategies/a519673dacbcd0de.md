# Rule card: a519673dacbcd0de — 3 IWM Trading Strategies for the Russell 2000 ETF

- **Rule (one line):** Missing timeframe, stop — Asset: IWM; Side: short; Entry: On a qualifying swing setup, it sells IWM short and later buys the shares back. An arbitrary short entry after a down day would give you little basis for comparison with these figures.; Exit: A trader holding 50 shares has lost $100 before taking the scheduled exit, even if small caps recover by lunchtime.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source:** [3 IWM Trading Strategies for the Russell 2000 ETF](https://quantifiedstrategies.substack.com/p/iwm-trading-strategies) (blog), published 2026-08-19T20:22:00Z
- **Source URL:** https://quantifiedstrategies.substack.com/p/iwm-trading-strategies
- **Claim quote (stored):** "On a qualifying swing setup, it sells IWM short and later buys the shares back. If the ETF falls between those two transactions, the price move works in the trader’s favor. The public study gives the performance summary, while the full specification contains the signal and exit. An arbitrary short entry after a down day would give you little basis for comparison with these figures."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: timeframe..

## Rule detail

- **Asset:** IWM
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** On a qualifying swing setup, it sells IWM short and later buys the shares back. An arbitrary short entry after a down day would give you little basis for comparison with these figures.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** A trader holding 50 shares has lost $100 before taking the scheduled exit, even if small caps recover by lunchtime.
- **Exit:** A trader holding 50 shares has lost $100 before taking the scheduled exit, even if small caps recover by lunchtime.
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
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim record missing field:** timeframe
- **Claim testability reason:** Missing: timeframe.

## Data and links

- **Claim record:** [data/claims/quantified-strategies/a519673dacbcd0de.json](../../data/claims/quantified-strategies/a519673dacbcd0de.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
