# Rule card: c9a1ebcb3045e4bb — Donchian Channel Strategy: 791 Breakout Trades Tested

- **Rule (one line):** Missing direction, stop — Asset: BTC; Timeframe: daily; Entry: And the dip seems to matter more than the breakout: the same dip bought on any day, breakout or not, averaged $38 a trade; Exit: Three things differ: it sells on a 10-day low, it has a stop two average daily ranges away, and it also bets on falling prices.
- **Channel:** Whitman Trading
- **Creator:** Whitman Trading
- **Source:** [Donchian Channel Strategy: 791 Breakout Trades Tested](https://whitmantrading.com/research/strategy-tests/donchian-channel-20-20/) (blog), published 2026-12-25T00:00:00Z
- **Source URL:** https://whitmantrading.com/research/strategy-tests/donchian-channel-20-20/
- **Claim quote (stored):** "against $43. Buying weakness with RSI. The RSI 30/70 test with a 15% stop covers the same stocks, years and costs. The totals are close, but the RSI rule needed fewer than half the trades. Holding made far more than either. $10,000 in each of the 20 stocks grew by $747,253 without dividends and $955,669 with them. The"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, stop).
- **Claim testability:** testable — Names an explicit entry condition, exit or stop, asset and timeframe..

## Rule detail

- **Asset:** BTC
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** And the dip seems to matter more than the breakout: the same dip bought on any day, breakout or not, averaged $38 a trade
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** Three things differ: it sells on a 10-day low, it has a stop two average daily ranges away, and it also bets on falling prices.
- **Exit:** Three things differ: it sells on a 10-day low, it has a stop two average daily ranges away, and it also bets on falling prices.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi

- **Blocked:** Card incomplete: missing direction, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, exit, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), entry_rule (context), exit_rule (context), timeframe (context).
- **Claim testability reason:** Names an explicit entry condition, exit or stop, asset and timeframe.

## Data and links

- **Claim record:** [data/claims/whitmantrading/c9a1ebcb3045e4bb.json](../../data/claims/whitmantrading/c9a1ebcb3045e4bb.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
