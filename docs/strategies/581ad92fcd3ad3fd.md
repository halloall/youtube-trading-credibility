# Rule card: 581ad92fcd3ad3fd — PyQuant News: Options Trading: Calls, Puts, and Strategies

- **Rule (one line):** Missing timeframe, stop — Asset: XYZ; Side: both; Entry: If the price of Company XYZ's stock rises to $60 within that period, you can exercise your option to buy the stock at $50, thereby making a profit. Investors buy put options when they expect the price of the underlying asset to fall.; Exit: A put option, conversely, gives the holder the right to sell an underlying asset at the strike price before the option expires.
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: Options Trading: Calls, Puts, and Strategies](https://www.pyquantnews.com/free-python-resources/options-trading-calls-puts-and-strategies) (blog), published 2026-03-30T03:37:34Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/options-trading-calls-puts-and-strategies
- **Claim quote (stored):** "If the price of Company XYZ's stock rises to $60 within that period, you can exercise your option to buy the stock at $50, thereby making a profit. Puts A put option, conversely, gives the holder the right to sell an underlying asset at the strike price before the option expires. Investors buy put options when they expect the price of the underlying asset to fall."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, stop).
- **Claim testability:** partly_testable — Missing: timeframe, exit or stop..

## Rule detail

- **Asset:** XYZ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** If the price of Company XYZ's stock rises to $60 within that period, you can exercise your option to buy the stock at $50, thereby making a profit. Investors buy put options when they expect the price of the underlying asset to fall.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** A put option, conversely, gives the holder the right to sell an underlying asset at the strike price before the option expires.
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

- **Claim record:** [data/claims/pyquant-news/581ad92fcd3ad3fd.json](../../data/claims/pyquant-news/581ad92fcd3ad3fd.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
