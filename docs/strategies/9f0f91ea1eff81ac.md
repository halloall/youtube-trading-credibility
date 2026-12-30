# Rule card: 9f0f91ea1eff81ac — 4 QQQ trading strategies (Backtested with Settings)

- **Rule (one line):** Blocked: The rule needs intraday session-VWAP and bar-level conditions (10:00-13:00 ET window, prior-bar high, bottom 40% of the day range so far, and every earlier five-minute close below a VWAP distance) that no existing engine block models.
- **Channel:** Quantified Strategies
- **Source:** [4 QQQ trading strategies (Backtested with Settings)](https://quantifiedstrategies.substack.com/p/qqq-trading-strategies) (blog), published 2026-11-12T20:56:00Z
- **Claim quote (stored):** "From 10:00 to 13:00 Eastern time, find the first five-minute bar that finishes more than 0.10% below session VWAP and above the prior bar’s high. Buy at the next bar’s open only if the signal bar closes in the bottom 40% of the day’s range as observed at that moment and every earlier five-minute close was less than 1% above its own session VWAP."

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 5m
- **Side:** long
- **Venue:** nasdaq_intraday
- **Rule source:** quoted

- **Blocked:** The rule needs intraday session-VWAP and bar-level conditions (10:00-13:00 ET window, prior-bar high, bottom 40% of the day range so far, and every earlier five-minute close below a VWAP distance) that no existing engine block models.

## Costs and results

- **Status:** Blocked. The runner writes a blocked spec with the reason above and does not run a backtest.

## Ambiguity

A value the claim does not give is needed to make this rule executable, and it is not covered by the defaults in `src/backtest/defaults.py`: The rule needs intraday session-VWAP and bar-level conditions (10:00-13:00 ET window, prior-bar high, bottom 40% of the day range so far, and every earlier five-minute close below a VWAP distance) that no existing engine block models.

## Data and links

- **Spec:** [specs/9f0f91ea1eff81ac.yaml](../../specs/9f0f91ea1eff81ac.yaml) (blocked; no backtest)
- **Source URL:** https://quantifiedstrategies.substack.com/p/qqq-trading-strategies
