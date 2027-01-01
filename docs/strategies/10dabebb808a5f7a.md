# Rule card: 10dabebb808a5f7a — Five Algorithmic Trading Strategies for the Stock Market

- **Rule (one line):** Missing stop — Asset: SPY; Timeframe: daily; Side: long; Entry: Moving on to our third algorithmic trading strategy for the stock market: we enter a long position in the S&P 500 when the close falls below the lowest low of the previous five trading days and the IBS indicator finishes below 0.25.; Exit: As before, we exit when the close exceeds yesterday’s high. Using a 5-day lookback period, we enter a trade when the DeMarker indicator drops below 10 and exit when the close rises above yesterday’s high.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source:** [Five Algorithmic Trading Strategies for the Stock Market](https://quantifiedstrategies.substack.com/p/five-algorithmic-trading-strategies) (blog), published 2026-02-19T12:54:27Z
- **Source URL:** https://quantifiedstrategies.substack.com/p/five-algorithmic-trading-strategies
- **Claim quote (stored):** "Strategy #3 Moving on to our third algorithmic trading strategy for the stock market: we enter a long position in the S&P 500 when the close falls below the lowest low of the previous five trading days and the IBS indicator finishes below 0.25. That’s all - just two simple rules."
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (stop).
- **Claim testability:** testable — Names an explicit entry condition, exit or stop, asset and timeframe..

## Rule detail

- **Asset:** SPY
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Moving on to our third algorithmic trading strategy for the stock market: we enter a long position in the S&P 500 when the close falls below the lowest low of the previous five trading days and the IBS indicator finishes below 0.25.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** As before, we exit when the close exceeds yesterday’s high.
- **Exit:** As before, we exit when the close exceeds yesterday’s high. Using a 5-day lookback period, we enter a trade when the DeMarker indicator drops below 10 and exit when the close rises above yesterday’s high.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** 2027-01-01: The rule needs a five-day closing low plus an IBS-below-0.25 filter; the only IBS block (range_band_ibs) also requires a band lookback and range multiple that the claim does not give, and defaults.py has no defaults for them.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: The rule needs a five-day closing low plus an IBS-below-0.25 filter; the only IBS block (range_band_ibs) also requires a band lookback and range multiple that the claim does not give, and defaults.py has no defaults for them.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: The rule needs a five-day closing low plus an IBS-below-0.25 filter; the only IBS block (range_band_ibs) also requires a band lookback and range multiple that the claim does not give, and defaults.py has no defaults for them.
- **Claim testability reason:** Names an explicit entry condition, exit or stop, asset and timeframe.

## Data and links

- **Claim record:** [data/claims/quantified-strategies/10dabebb808a5f7a.json](../../data/claims/quantified-strategies/10dabebb808a5f7a.json)
- **Spec:** [specs/10dabebb808a5f7a.yaml](../../specs/10dabebb808a5f7a.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
