# Rule card: 0efe8ed8e231fb7e — How To Trade Stocks In Play (Strategy And Rules)

- **Rule (one line):** Both SPY 5m: Entry: First 5-minute bar defines the opening range high and low; go long on a close above the high when the first bar is bullish, short on a close below the low when it is bearish.; Stop: ATR-based stop; the quote gives no ATR period or multiplier, so plain defaults use 14-period ATR and 1.0x multiplier.; Target: none; Exit: Exit all positions at the close of the same trading session.
- **Channel:** Quantified Strategies
- **Creator:** Quantified Strategies
- **Source URL:** https://quantifiedstrategies.substack.com/p/how-to-trade-stocks-in-play
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** complete.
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
- **Target:** `none` — basis: basis: Exit is the end-of-day exit; no fixed price target.
- **Exit:** `session_end_exit` — basis: Exit all positions at the close of the same trading session.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 2360 | 0.58 | -9.95% | -90.79% | 91.24% | 66.0% | 60.5% |
| 2 bp (optimistic) | 2360 | 0.80 | -3.98% | -62.26% | 65.09% | 66.0% | 61.5% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 60.5% at 5 bp and 61.5% at 2 bp (legacy random-entry control, not scored: 66.0% at 5 bp, 66.0% at 2 bp).
- **Trade count:** 2360 trades; profit factor 0.58 at 5 bp per side and 0.80 at 2 bp per side.
- **Average return:** -9.95% per trade at 5 bp per side (total return -90.79% at 5 bp, -62.26% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 268.16%, max drawdown 35.52%, annualised 12.60%; strategy annualised -19.52% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented defaults (`interpretation: default`):

- `atr_mult = 1.0` — spec default (no named constant in `src/backtest/defaults.py`).
- `atr_period = 14` — spec default (no named constant in `src/backtest/defaults.py`).
- `entry_timing = next_open` — spec default (no named constant in `src/backtest/defaults.py`).
- `orb_bars = 1` — spec default (no named constant in `src/backtest/defaults.py`).
- `range_direction = first 5-minute bar close vs open` — spec default (no named constant in `src/backtest/defaults.py`).


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2016-01-04T14:30:00+00:00 .. 2026-12-28T21:00:00+00:00; bars used 214590.
- **Spec:** [specs/0efe8ed8e231fb7e.yaml](../../specs/0efe8ed8e231fb7e.yaml)
- **Machine-readable result:** [data/backtest/0efe8ed8e231fb7e.json](../../data/backtest/0efe8ed8e231fb7e.json)
