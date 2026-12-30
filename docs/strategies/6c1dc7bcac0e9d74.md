# Rule card: 6c1dc7bcac0e9d74 — This One Indicator Spots Every Big Reversal (Simple & Proven)

- **Rule (one line):** Short IWM 1h: Entry: Wait for one red candlestick; enter short when price starts going below the low of that candlestick.; Stop: Plain default signal-bar extreme stop because the claim places the stop slightly above without an exact executable level (no named constant in src/backtest/defaults.py).; Target: The claim targets the previous low as a support zone, a relative level rather than a fixed price; plain default target uses 2R.; Exit: closed by the stop or target
- **Channel:** The Rumers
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

- **Status:** Pending backtest. No result is written yet; the next claims batch run tests this ready spec with the existing costs, sizing and caps.

## Ambiguity

Same source video and setup as existing card d214beb0af74c2c3; the stored quote states the red candle, break of its low, stop slightly above and previous-low target. Stop uses the plain default signal-bar extreme, and the relative target uses the named default DEFAULT_TARGET_R = 2.0 because the claim gives no fixed price target.

Defaults recorded in the spec (`interpretation: default`):

- `default_stop = signal_bar_extreme` — spec default (no named constant in `src/backtest/defaults.py`).
- `default_target_r = 2.0` — named default `DEFAULT_TARGET_R = 2.0` in `src/backtest/defaults.py`.

## Data and links

- **Spec:** [specs/6c1dc7bcac0e9d74.yaml](../../specs/6c1dc7bcac0e9d74.yaml) (ready; pending backtest)
- **Source URL:** https://www.youtube.com/watch?v=TksyFwpNQ1g
