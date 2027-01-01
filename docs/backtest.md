# Backtest random-trade percentile

The random-control percentile ranks **total return after costs** (`total_return`). Each spec runs **200** random-entry simulations with seed **20261229**, separately for the 5 bp and 2 bp per-side scenarios, using the same fee, 1-tick adverse slippage and risk sizing (1x cap). A random run matches the actual trade count, side mix and hold-time multiset, draws entry bars uniformly in the same window, exits at the close after the matched hold time and compounds trades in entry-date order; stops and targets are not applied. The stored percentile is `mean(random_return <= actual_return)` over finite runs: 1.0 (100.0%) means the actual total return is at or above all 200 random runs, and 0.0 means it is below all of them. Costs are included on both sides of the comparison.

- [ ] TODO: add a profitability guard or a matched-exit random control so a losing strategy cannot show a high percentile only because the random control without stops lost more.
