# Rule card: 31bdaa43a8acdbaf — The ONLY INDICATOR I Use Everyday

- **Rule (one line):** Missing timeframe — Asset: QQQ; Side: long; Entry: Now, let me show you what it looks like on the other side if you're doing a buy side trade, the buy cross method.; Exit: You can see that if you just not fast enough, which is understandable when you first start out trading, the 9 EMA can cover for a lot of your mistakes.; Stop: Now, in this case the stop loss would move to the low of the day, but I just want you to watch the candles first and foremost.
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [The ONLY INDICATOR I Use Everyday](https://www.youtube.com/watch?v=l0j1irTKIUw) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=l0j1irTKIUw
- **Claim quote (stored):** "You're leaving all this money on the table. 9 EMA is a solution for that. You can see that if you just not fast enough, which is understandable when you first start out trading, the 9 EMA can cover for a lot of your mistakes. That's why so many people use it. Now, let me show you what it looks like on the other side if you're doing a buy side trade, the buy cross method."
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (timeframe).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** Now, let me show you what it looks like on the other side if you're doing a buy side trade, the buy cross method.
- **Stop:** Now, in this case the stop loss would move to the low of the day, but I just want you to watch the candles first and foremost.
- **Target:** You can see that if you just not fast enough, which is understandable when you first start out trading, the 9 EMA can cover for a lot of your mistakes.
- **Exit:** You can see that if you just not fast enough, which is understandable when you first start out trading, the 9 EMA can cover for a lot of your mistakes.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** ema

- **Blocked:** 2027-01-01: The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, asset. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/the-rumers/31bdaa43a8acdbaf.json](../../data/claims/the-rumers/31bdaa43a8acdbaf.json)
- **Spec:** [specs/31bdaa43a8acdbaf.yaml](../../specs/31bdaa43a8acdbaf.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
