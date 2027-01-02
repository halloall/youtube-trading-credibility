# Rule card: c00eaa4cf140ac2b — The " ONE CANDLE " Scalping Strategy I Will Use For Life

- **Rule (one line):** Long QQQ 15m: Entry: Default interpretation of the one-candle long: a green candle engulfs the prior red candle; enter at the next open.; Stop: Default interpretation: stop below the signal bar low, as the claim places the stop between the candle low.; Target: Claim says standard 2:1; a 2R target is used.; Exit: closed by the stop or target
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source URL:** https://www.youtube.com/watch?v=aTMFouI9mF4
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** missing a field (asset).
- **Source:** [The " ONE CANDLE " Scalping Strategy I Will Use For Life](https://www.youtube.com/watch?v=aTMFouI9mF4) (source), published date not recorded in stored metadata
- **Claim quote (stored):** "And then the stop would be above the high of those candles. And then of course on the other one moving in the other direction here coming after a red I would enter about 50% right here. This would be my long entry stop between the low. Now if you didn't comprehend all of that right now that's okay because we're going to go through this step by step and you'll see them."

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 15m
- **Side:** long
- **Venue:** nasdaq_intraday
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `price_action` (pattern=engulfing) — basis: Default interpretation of the one-candle long: a green candle engulfs the prior red candle; enter at the next open.
- **Stop:** `signal_bar_extreme` — basis: Default interpretation: stop below the signal bar low, as the claim places the stop between the candle low.
- **Target:** `r_ladder` (breakeven_after_first=false, legs=[{"fraction": 1.0, "r_multiple": 2.0}]) — basis: Claim says standard 2:1; a 2R target is used.
- **Exit:** none — closed by the stop or target.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 361 | 0.52 | -15.31% | -42.89% | 43.46% | 0.0% | 0.0% |
| 2 bp (optimistic) | 361 | 0.66 | -9.35% | -29.16% | 30.75% | 0.0% | 0.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 0.0% at 5 bp and 0.0% at 2 bp (legacy random-entry control, not scored: 0.0% at 5 bp, 0.0% at 2 bp).

- **Trade count:** 361 trades; profit factor 0.52 at 5 bp per side and 0.66 at 2 bp per side.
- **Average return:** -15.31% per trade at 5 bp per side (total return -42.89% at 5 bp, -29.16% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 7.57%, max drawdown 20.21%, annualised 6.45%; strategy annualised -38.12% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `asset = QQQ` — named default `DEFAULT_ASSET = SPY` in `src/backtest/defaults.py`.
- `default_target_r = 2.0` — named default `DEFAULT_TARGET_R = 2.0` in `src/backtest/defaults.py`.
- `timeframe = 15m` — named default `DEFAULT_TIMEFRAME = 1d` in `src/backtest/defaults.py`.

Other plain-default notes:

- Default interpretation of the one-candle long: a green candle engulfs the prior red candle; enter at the next open.
- Default interpretation: stop below the signal bar low, as the claim places the stop between the candle low.
- Default interpretation: the claim names no asset; QQQ is The Rumers usual asset and 15m is the spec timeframe, resampled from stored QQQ 5m bars.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Asset:** missing — creator did not state an asset or ticker.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2025-10-28T13:30:00+00:00 .. 2026-12-28T21:00:00+00:00; bars used 7570.
- **Spec:** [specs/c00eaa4cf140ac2b.yaml](../../specs/c00eaa4cf140ac2b.yaml)
- **Machine-readable result:** [data/backtest/c00eaa4cf140ac2b.json](../../data/backtest/c00eaa4cf140ac2b.json)
