# Rule card: caaefb56aa6e3e28 — PyQuant News: Options Trading: Calls, Puts, and Strategies

- **Rule (one line):** Missing timeframe, stop — Asset: XYZ; Side: short; Entry: A protective put involves buying a put option while owning the underlying asset.; Exit: You sell a call option with a strike price of $55. If it rises above $55, you sell the shares at a profit.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Options Trading: Calls, Puts, and Strategies](https://www.pyquantnews.com/free-python-resources/options-trading-calls-puts-and-strategies) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/options-trading-calls-puts-and-strategies
- **Claim quote (stored):** "Example: You own 100 shares of Company XYZ, currently trading at $50. You sell a call option with a strike price of $55. If the stock price remains below $55, you keep the premium. If it rises above $55, you sell the shares at a profit. Protective Put A protective put involves buying a put option while owning the underlying asset."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: timeframe, exit or stop..

## Rule detail

- **Asset:** XYZ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** A protective put involves buying a put option while owning the underlying asset.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** You sell a call option with a strike price of $55. If it rises above $55, you sell the shares at a profit.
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
- **Claim testability reason:** Missing: timeframe, exit or stop.

## Data and links

- **Claim record:** [data/claims/pyquant-news/caaefb56aa6e3e28.json](../../data/claims/pyquant-news/caaefb56aa6e3e28.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
