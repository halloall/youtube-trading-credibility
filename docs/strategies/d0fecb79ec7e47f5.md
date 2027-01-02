# Rule card: d0fecb79ec7e47f5 — 146 ETF Trading Strategies (Settings And Rules)

- **Rule (one line):** Short QQQ 1d: Entry: The public test shorts at the third Friday’s open and covers at that session’s close. Calendar rule enters at the stated nth-weekday open, so the signal fires on the previous trading bar.; Stop: Plain default signal-bar extreme stop because the claim states no explicit stop. Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).; Target: none; Exit: The public test shorts at the third Friday’s open and covers at that session’s close. Sell at the close of the entry session.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source URL:** https://quantifiedstrategies.substack.com/p/etf-trading-strategies
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (stop).
- **Source:** [146 ETF Trading Strategies (Settings And Rules)](https://quantifiedstrategies.substack.com/p/etf-trading-strategies) (blog), published 2026-03-05T14:06:00Z
- **Claim quote (stored):** "The weekday filter is applied in the long Treasury market. Comparing it with equity weekday effects helps separate a bond-specific result from a general calendar pattern. 123. QQQ third-Friday short. The public test shorts at the third Friday’s open and covers at that session’s close. It reports 322 trades and a 1.7 profit factor, with costs unspecified. 124."

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 1d
- **Side:** short
- **Venue:** yahoo
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `calendar_entry` (month=any, nth=3, rule=day_before_nth_weekday, weekday=4) — basis: The public test shorts at the third Friday’s open and covers at that session’s close. Calendar rule enters at the stated nth-weekday open, so the signal fires on the previous trading bar.
- **Stop:** `signal_bar_extreme` — basis: Plain default signal-bar extreme stop because the claim states no explicit stop. Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- **Target:** `none` — basis: The public test shorts at the third Friday’s open and covers at that session’s close. Exit is the stated session close; no fixed price target.
- **Exit:** `same_bar_close_exit` — basis: The public test shorts at the third Friday’s open and covers at that session’s close. Sell at the close of the entry session.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 251 | 1.30 | 7.74% | 20.32% | 6.87% | 98.5% | 100.0% |
| 2 bp (optimistic) | 251 | 1.55 | 12.45% | 35.42% | 4.69% | 98.5% | 100.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 100.0% at 5 bp and 100.0% at 2 bp (legacy random-entry control, not scored: 98.5% at 5 bp, 98.5% at 2 bp).

- **Trade count:** 251 trades; profit factor 1.30 at 5 bp per side and 1.55 at 2 bp per side.
- **Average return:** 7.74% per trade at 5 bp per side (total return 20.32% at 5 bp, 35.42% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 1194.91%, max drawdown 82.98%, annualised 9.64%; strategy annualised 0.67% at 5 bp.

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

- **Window:** 1999-03-10T00:00:00+00:00 .. 2027-01-01T00:00:00+00:00; bars used 6997.
- **Spec:** [specs/d0fecb79ec7e47f5.yaml](../../specs/d0fecb79ec7e47f5.yaml)
- **Machine-readable result:** [data/backtest/d0fecb79ec7e47f5.json](../../data/backtest/d0fecb79ec7e47f5.json)
