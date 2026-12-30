# Rule card: 10dabebb808a5f7a — Five Algorithmic Trading Strategies for the Stock Market

- **Rule (one line):** Blocked: The rule needs a five-day closing low plus an IBS-below-0.25 filter; the only IBS block (range_band_ibs) also requires a band lookback and range multiple that the claim does not give, and defaults.py has no defaults for them.
- **Channel:** Quantified Strategies
- **Source:** [Five Algorithmic Trading Strategies for the Stock Market](https://quantifiedstrategies.substack.com/p/five-algorithmic-trading-strategies) (blog), published 2026-02-19T12:54:27Z
- **Claim quote (stored):** "Strategy #3 Moving on to our third algorithmic trading strategy for the stock market: we enter a long position in the S&P 500 when the close falls below the lowest low of the previous five trading days and the IBS indicator finishes below 0.25. That’s all - just two simple rules."

## Rule detail

- **Asset:** SPY
- **Timeframe:** 1d
- **Side:** long
- **Venue:** yahoo
- **Rule source:** quoted

- **Blocked:** The rule needs a five-day closing low plus an IBS-below-0.25 filter; the only IBS block (range_band_ibs) also requires a band lookback and range multiple that the claim does not give, and defaults.py has no defaults for them.

## Costs and results

- **Status:** Blocked. The runner writes a blocked spec with the reason above and does not run a backtest.

## Ambiguity

A value the claim does not give is needed to make this rule executable, and it is not covered by the defaults in `src/backtest/defaults.py`: The rule needs a five-day closing low plus an IBS-below-0.25 filter; the only IBS block (range_band_ibs) also requires a band lookback and range multiple that the claim does not give, and defaults.py has no defaults for them.

## Data and links

- **Spec:** [specs/10dabebb808a5f7a.yaml](../../specs/10dabebb808a5f7a.yaml) (blocked; no backtest)
- **Source URL:** https://quantifiedstrategies.substack.com/p/five-algorithmic-trading-strategies
