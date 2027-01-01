# Rule card: a3b91fc14c0c9bbe — A Quantitative Look at the Gold Overnight Strategy

- **Rule (one line):** Long GLD 1d: Entry: To test the idea, we look at the performance of buying the close Stated rule: buy at the close and sell at the next open.; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop. Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).; Target: none; Exit: To test the idea, we look at the performance of buying the close and selling the next open in gold-related instruments. Sell at the next open after entry.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source URL:** https://quantifiedstrategies.substack.com/p/a-quantitative-look-at-the-gold-overnight
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
- **Source:** [A Quantitative Look at the Gold Overnight Strategy](https://quantifiedstrategies.substack.com/p/a-quantitative-look-at-the-gold-overnight) (blog), published 2026-03-11T10:40:13Z
- **Claim quote (stored):** "currency movements Because these events occur outside US trading hours, they can create gaps or price adjustments at the next open. Testing the overnight edge in gold To test the idea, we look at the performance of buying the close and selling the next open in gold-related instruments. Gold miners ETF First, consider the gold miners ETF VanEck Gold Miners ETF (GDX)."

## Rule detail

- **Asset:** GLD
- **Timeframe:** 1d
- **Side:** long
- **Venue:** yahoo
- **Entry timing:** close_of_bar
- **Rule source:** mixed

- **Entry:** `always` — basis: To test the idea, we look at the performance of buying the close Stated rule: buy at the close and sell at the next open.
- **Stop:** `signal_bar_extreme` — basis: Plain default signal-bar extreme stop because the claim states no explicit stop. Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- **Target:** `none` — basis: To test the idea, we look at the performance of buying the close and selling the next open in gold-related instruments. Exit is the stated next open; no fixed price target.
- **Exit:** `next_open_exit` — basis: To test the idea, we look at the performance of buying the close and selling the next open in gold-related instruments. Sell at the next open after entry.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 5531 | 0.76 | -7.35% | -98.56% | 98.56% | 48.5% | 40.5% |
| 2 bp (optimistic) | 5531 | 0.93 | -1.59% | -65.00% | 77.67% | 48.5% | 43.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 40.5% at 5 bp and 43.0% at 2 bp (legacy random-entry control, not scored: 48.5% at 5 bp, 48.5% at 2 bp).
- **Trade count:** 5531 trades; profit factor 0.76 at 5 bp per side and 0.93 at 2 bp per side.
- **Average return:** -7.35% per trade at 5 bp per side (total return -98.56% at 5 bp, -65.00% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 639.93%, max drawdown 45.56%, annualised 9.47%; strategy annualised -17.44% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented plain defaults (recorded in the spec; no named constant in `src/backtest/defaults.py` applies):

- Plain default signal-bar extreme stop because the claim states no explicit stop. Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- Blog claim gives no explicit stop; plain default signal-bar extreme stop used in basis.
- Stop uses a price-level rule; plain default signal-bar extreme used in basis.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Stop:** missing — creator did not state a stop or invalidation level.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2004-11-18T00:00:00+00:00 .. 2026-12-29T00:00:00+00:00; bars used 5561.
- **Spec:** [specs/a3b91fc14c0c9bbe.yaml](../../specs/a3b91fc14c0c9bbe.yaml)
- **Machine-readable result:** [data/backtest/a3b91fc14c0c9bbe.json](../../data/backtest/a3b91fc14c0c9bbe.json)
