# Rule card: ac5ffbe411fedd2c — Fair Value Trading Strategies: How Often Do Fair Value Gaps Fill?

- **Rule (one line):** Missing asset, timeframe, direction, stop — Entry: Exit at the close of the sixth bar, counting the entry bar as bar one.; Exit: Exit at the close of the sixth bar, counting the entry bar as bar one.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source:** [Fair Value Trading Strategies: How Often Do Fair Value Gaps Fill?](https://quantifiedstrategies.substack.com/p/fair-value-trading-strategies) (blog), published 2026-11-21T10:27:56Z
- **Source URL:** https://quantifiedstrategies.substack.com/p/fair-value-trading-strategies
- **Claim quote (stored):** "Exit at the close of the sixth bar, counting the entry bar as bar one. Use a time exit with no stop or target. Ignore additional formations through the exit or expiry bar. Of 26,939 accepted setups, 19,653 triggered a trade and 7,286 expired. We assumed $0.03 per share in round-trip slippage plus 0.025% commission on each side."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Exit at the close of the sixth bar, counting the entry bar as bar one.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Exit at the close of the sixth bar, counting the entry bar as bar one.
- **Exit:** Exit at the close of the sixth bar, counting the entry bar as bar one.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing asset, timeframe, direction, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/quantified-strategies/ac5ffbe411fedd2c.json](../../data/claims/quantified-strategies/ac5ffbe411fedd2c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
