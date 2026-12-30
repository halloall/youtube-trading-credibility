# Rule card: 0efe8ed8e231fb7e — How To Trade Stocks In Play (Strategy And Rules)

- **Rule (one line):** Both SPY 5m: Entry: First 5-minute bar defines the opening range high and low; go long on a close above the high when the first bar is bullish, short on a close below the low when it is bearish.; Stop: ATR-based stop; the quote gives no ATR period or multiplier, so plain defaults use 14-period ATR and 1.0x multiplier.; Target: none; Exit: Exit all positions at the close of the same trading session.
- **Channel:** Quantified Strategies
- **Source:** [How To Trade Stocks In Play (Strategy And Rules)](https://quantifiedstrategies.substack.com/p/how-to-trade-stocks-in-play) (blog), published 2026-02-03T13:04:40Z
- **Claim quote (stored):** "• Go long if the price breaks above the high when the initial range is bullish short if it breaks below the low when bearish. • Use an ATR-based stop loss and exit all positions by the end of the day. Why Most ORB Results Are Weak on Their Own"

## Rule detail

- **Asset:** SPY
- **Timeframe:** 5m
- **Side:** both
- **Venue:** nasdaq_intraday
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:** `opening_range_breakout` (bars=1) — basis: First 5-minute bar defines the opening range high and low; go long on a close above the high when the first bar is bullish, short on a close below the low when it is bearish.
- **Stop:** `signal_bar_extreme_atr` (atr_method=sma, atr_mult=1.0, atr_period=14) — basis: ATR-based stop; the quote gives no ATR period or multiplier, so plain defaults use 14-period ATR and 1.0x multiplier.
- **Target:** none — basis: Exit is the end-of-day exit; no fixed price target.
- **Exit:** `session_end_exit` — basis: Exit all positions at the close of the same trading session.

## Costs and results

- **Status:** Pending backtest. No result is written yet; the next claims batch run tests this ready spec with the existing costs, sizing and caps.

## Ambiguity

The quote states the opening-range breakout, ATR stop and end-of-session exit, but gives no ATR period, multiplier, range direction rule or entry timing. Plain defaults (14-period ATR, 1.0x, next open, first-bar direction) are recorded; the same values are used by existing card 709048237771f867 from the same article.

Defaults recorded in the spec (`interpretation: default`):

- `atr_mult = 1.0` — spec default (no named constant in `src/backtest/defaults.py`).
- `atr_period = 14` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).
- `orb_bars = 1` — spec default (no named constant in `src/backtest/defaults.py`).
- `range_direction = first 5-minute bar close vs open` — spec default (no named constant in `src/backtest/defaults.py`).

## Data and links

- **Spec:** [specs/0efe8ed8e231fb7e.yaml](../../specs/0efe8ed8e231fb7e.yaml) (ready; pending backtest)
- **Source URL:** https://quantifiedstrategies.substack.com/p/how-to-trade-stocks-in-play
