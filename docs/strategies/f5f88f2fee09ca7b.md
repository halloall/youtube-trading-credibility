# Rule card: f5f88f2fee09ca7b — The ONLY INDICATOR That Predicts Every Mega Move (Most Traders Use It Wrong)

- **Rule (one line):** Long QQQ 1h: Entry: Default interpretation: wait for a green candle, then buy a close above that green candle high.; Stop: Default interpretation: stop below the signal bar low when the green candle low is not the retest bar.; Target: Default interpretation: target the previous resistance/swing high within 20 bars (3-bar pivots).; Exit: closed by the stop or target
- **Channel:** The Rumers
- **Source:** [The ONLY INDICATOR That Predicts Every Mega Move (Most Traders Use It Wrong)](https://www.youtube.com/watch?v=hMURCHLnZVE) (source), published date not recorded in stored metadata
- **Claim quote (stored):** "So my second criteria is filled. Now I want to wait for one green candlestick first. As soon as I have a green candlestick and the price goes above the high of that green candlestick, aka my pitchfork, I'm going to be entering a trade on the long side. So, I'm looking to buy. So, now I have one first green candlestick."

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 1h
- **Side:** long
- **Venue:** nasdaq_intraday
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `price_action` (pattern=close_beyond_range, prev_color=green) — basis: Default interpretation: wait for a green candle, then buy a close above that green candle high.
- **Stop:** `signal_bar_extreme` — basis: Default interpretation: stop below the signal bar low when the green candle low is not the retest bar.
- **Target:** `swing_level` (level=high, lookback=20, pivot=3) — basis: Default interpretation: target the previous resistance/swing high within 20 bars (3-bar pivots).
- **Exit:** none — closed by the stop or target.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Random percentile |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 131 | 0.66 | -12.84% | -15.89% | 20.04% | 35.0% |
| 2 bp (optimistic) | 131 | 0.79 | -6.95% | -9.14% | 14.29% | 35.0% |

- **Trade count:** 131 trades; profit factor 0.66 at 5 bp per side and 0.79 at 2 bp per side.
- **Average return:** -12.84% per trade at 5 bp per side (total return -15.89% at 5 bp, -9.14% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 7.57%, max drawdown 19.96%, annualised 6.45%; strategy annualised -13.78% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `asset = QQQ` — named default `DEFAULT_ASSET = SPY` in `src/backtest/defaults.py`.
- `swing_pivot_length = 3` — named default `SWING_PIVOT_LENGTH = 3` in `src/backtest/defaults.py`.
- `target_lookback = 20` — spec default (no named constant in `src/backtest/defaults.py`).

Other plain-default notes:

- Default interpretation: wait for a green candle, then buy a close above that green candle high.
- Default interpretation: stop below the signal bar low when the green candle low is not the retest bar.
- Default interpretation: target the previous resistance/swing high within 20 bars (3-bar pivots).
- Default interpretation: the claim names no asset; QQQ is The Rumers usual asset and 1h is the spec timeframe, resampled from stored QQQ 5m bars.


## Data and links

- **Window:** 2025-10-28T13:00:00+00:00 .. 2026-12-28T21:00:00+00:00; bars used 2039.
- **Spec:** [specs/f5f88f2fee09ca7b.yaml](../../specs/f5f88f2fee09ca7b.yaml)
- **Machine-readable result:** [data/backtest/f5f88f2fee09ca7b.json](../../data/backtest/f5f88f2fee09ca7b.json)
