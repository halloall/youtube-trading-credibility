# Rule card: f44fdd446ed1ff6f — PyQuant News: How to navigate the backtrader documentation and build your first strategy

- **Rule (one line):** Missing asset, timeframe, stop — Side: both; Entry: The [0] means "the current value on this bar." If we don't hold anything and the crossover just turned positive, we buy.; Exit: If we're holding shares and the crossover turned negative, we close the position (sell everything).
- **Channel:** PyQuant News
- **Creator:** PyQuant News
- **Source:** [PyQuant News: How to navigate the backtrader documentation and build your first strategy](https://www.pyquantnews.com/free-python-resources/navigate-backtrader-documentation-build-first-strategy) (blog), published 2026-09-04T08:03:22Z
- **Source URL:** https://www.pyquantnews.com/free-python-resources/navigate-backtrader-documentation-build-first-strategy
- **Claim quote (stored):** "In next, self.position tells us whether we currently hold any shares. The [0] means "the current value on this bar." If we don't hold anything and the crossover just turned positive, we buy. If we're holding shares and the crossover turned negative, we close the position (sell everything)."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The [0] means "the current value on this bar." If we don't hold anything and the crossover just turned positive, we buy.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** If we're holding shares and the crossover turned negative, we close the position (sell everything).
- **Exit:** If we're holding shares and the crossover turned negative, we close the position (sell everything).
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/pyquant-news/f44fdd446ed1ff6f.json](../../data/claims/pyquant-news/f44fdd446ed1ff6f.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
