# Rule card: 3faefcc0ba022d0c — 8 Simple Entry Signals for Trend-Following Strategies

- **Rule (one line):** Missing asset, timeframe, stop — Side: both; Entry: The same indicator used as an exit in the last post works equally well as an entry trigger. Because SAR accelerates quickly, it tends to enter earlier than moving average crosses, but that speed comes with more false signals in ranging conditions.; Exit: As with the exit version, defining what counts as a “significant” swing high is the hard part for a systematic rule and usually requires some kind of lookback window or minimum retracement size.
- **Channel:** Algomatic Trading Database
- **Creator:** Algomatic Trading Database
- **Source:** [8 Simple Entry Signals for Trend-Following Strategies](https://algomatictrading.substack.com/p/8-simple-entry-signals-for-trend) (blog), published 2026-09-20T07:01:30Z
- **Source URL:** https://algomatictrading.substack.com/p/8-simple-entry-signals-for-trend
- **Claim quote (stored):** "The same indicator used as an exit in the last post works equally well as an entry trigger. A flip from bearish to bullish can mark the start of a new trend, particularly on higher timeframes where whipsaws are less frequent. Because SAR accelerates quickly, it tends to enter earlier than moving average crosses, but that speed comes with more false signals in ranging conditions. 4."
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** The same indicator used as an exit in the last post works equally well as an entry trigger. Because SAR accelerates quickly, it tends to enter earlier than moving average crosses, but that speed comes with more false signals in ranging conditions.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** As with the exit version, defining what counts as a “significant” swing high is the hard part for a systematic rule and usually requires some kind of lookback window or minimum retracement size.
- **Exit:** As with the exit version, defining what counts as a “significant” swing high is the hard part for a systematic rule and usually requires some kind of lookback window or minimum retracement size.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** moving_average / trend

- **Blocked:** Card incomplete: missing asset, timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/algomatic-trading-database/3faefcc0ba022d0c.json](../../data/claims/algomatic-trading-database/3faefcc0ba022d0c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
