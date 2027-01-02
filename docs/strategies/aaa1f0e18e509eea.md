# Rule card: aaa1f0e18e509eea — How a US Investing Champion Finds Low-Risk Trade Entries | Martin Luk

- **Rule (one line):** Missing asset, direction — Timeframe: daily; Entry: He bought the five-minute candle breakout as the stock stabilized near its nine EMA.; Exit: It was a 2% stop loss trade that delivered a return of 67% before it closed below the nine EMA, which is Martin's standard exit level for profitable trades.; Stop: It was a 2% stop loss trade that delivered a return of 67% before it closed below the nine EMA, which is Martin's standard exit level for profitable trades.
- **Channel:** Financial Wisdom
- **Creator:** Financial Wisdom
- **Source:** [How a US Investing Champion Finds Low-Risk Trade Entries | Martin Luk](https://www.youtube.com/watch?v=KHlttie44A0) (video), published 2026-12-24T11:17:08Z
- **Source URL:** https://www.youtube.com/watch?v=KHlttie44A0
- **Claim quote (stored):** "For example, MRVL on April 1st was a focus watchlist stock that opened with a big gap on the 31st of March. It showed massive relative strength since its earning announcement on 5th of March, and it then pulled back to its daily nine EMA intraday during an index dip. He bought the five-minute candle breakout as the stock stabilized near its nine EMA."
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (asset, direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** He bought the five-minute candle breakout as the stock stabilized near its nine EMA.
- **Stop:** It was a 2% stop loss trade that delivered a return of 67% before it closed below the nine EMA, which is Martin's standard exit level for profitable trades.
- **Target:** It was a 2% stop loss trade that delivered a return of 67% before it closed below the nine EMA, which is Martin's standard exit level for profitable trades.
- **Exit:** It was a 2% stop loss trade that delivered a return of 67% before it closed below the nine EMA, which is Martin's standard exit level for profitable trades.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** ema / breakout / gap

- **Blocked:** 2027-01-02: Stored quote names MRVL, a 2% stop and a close-below-9-ema exit, but no chart timeframe is stated (daily nine EMA with a five-minute candle breakout trigger); the breakout level and "stabilized near its nine EMA" trigger are unquantified, and stored five-minute MRVL bars do not define them.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-02: Stored quote names MRVL, a 2% stop and a close-below-9-ema exit, but no chart timeframe is stated (daily nine EMA with a five-minute candle breakout trigger); the breakout level and "stabilized near its nine EMA" trigger are unquantified, and stored five-minute MRVL bars do not define them.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, stop, exit. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), exit_rule (context), stop_rule (context).
- **Existing spec blocked reason:** 2027-01-02: Stored quote names MRVL, a 2% stop and a close-below-9-ema exit, but no chart timeframe is stated (daily nine EMA with a five-minute candle breakout trigger); the breakout level and "stabilized near its nine EMA" trigger are unquantified, and stored five-minute MRVL bars do not define them.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/financial-wisdom/aaa1f0e18e509eea.json](../../data/claims/financial-wisdom/aaa1f0e18e509eea.json)
- **Spec:** [specs/aaa1f0e18e509eea.yaml](../../specs/aaa1f0e18e509eea.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
