# Rule card: 6c1dc7bcac0e9d74 — This One Indicator Spots Every Big Reversal (Simple & Proven)

- **Rule (one line):** Short IWM 1h: Entry: Wait for one red candlestick; enter short when price starts going below the low of that candlestick.; Stop: Plain default signal-bar extreme stop because the claim places the stop slightly above without an exact executable level (no named constant in src/backtest/defaults.py).; Target: The claim targets the previous low as a support zone, a relative level rather than a fixed price; plain default target uses 2R.; Exit: closed by the stop or target
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source URL:** https://www.youtube.com/watch?v=TksyFwpNQ1g
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (direction).
- **Source:** [This One Indicator Spots Every Big Reversal (Simple & Proven)](https://www.youtube.com/watch?v=TksyFwpNQ1g) (video), published date not recorded in stored metadata
- **Claim quote (stored):** "So that right here is a valid setup. So in order for me to enter, I want to see one red candlestick first, which is happening here. We have one red candlestick and I want to enter as soon as the price starts going below the low of this candlestick. In this case, the stop-loss can be placed slightly above. So that right here would be our entry and the stop-loss above."

## Rule detail

- **Asset:** IWM
- **Timeframe:** 1h
- **Side:** short
- **Venue:** nasdaq_intraday
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `price_action` (pattern=close_beyond_range) — basis: Wait for one red candlestick; enter short when price starts going below the low of that candlestick.
- **Stop:** `signal_bar_extreme` — basis: Plain default signal-bar extreme stop because the claim places the stop slightly above without an exact executable level (no named constant in src/backtest/defaults.py).
- **Target:** `r_ladder` (breakeven_after_first=false, legs=[{"fraction": 1.0, "r_multiple": 2.0}]) — basis: The claim targets the previous low as a support zone, a relative level rather than a fixed price; plain default target uses 2R.
- **Exit:** none — closed by the stop or target.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 470 | 0.82 | -8.05% | -33.00% | 40.40% | 88.5% | 98.5% |
| 2 bp (optimistic) | 470 | 0.94 | -2.29% | -12.17% | 31.32% | 88.5% | 99.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 98.5% at 5 bp and 99.0% at 2 bp (legacy random-entry control, not scored: 88.5% at 5 bp, 88.5% at 2 bp).
- **Trade count:** 470 trades; profit factor 0.82 at 5 bp per side and 0.94 at 2 bp per side.
- **Average return:** -8.05% per trade at 5 bp per side (total return -33.00% at 5 bp, -12.17% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 36.92%, max drawdown 29.14%, annualised 11.41%; strategy annualised -12.86% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `default_target_r = 2.0` — named default `DEFAULT_TARGET_R = 2.0` in `src/backtest/defaults.py`.

Other plain-default notes:

- Plain default signal-bar extreme stop because the claim places the stop slightly above without an exact executable level (no named constant in src/backtest/defaults.py).
- The claim targets the previous low as a support zone, a relative level rather than a fixed price; plain default target uses 2R.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Side:** missing — creator did not state a direction (long or short).
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2024-02-01T14:30:00+00:00 .. 2026-12-29T21:30:00+00:00; bars used 5084.
- **Spec:** [specs/6c1dc7bcac0e9d74.yaml](../../specs/6c1dc7bcac0e9d74.yaml)
- **Machine-readable result:** [data/backtest/6c1dc7bcac0e9d74.json](../../data/backtest/6c1dc7bcac0e9d74.json)
