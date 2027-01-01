# Rule card: 5d9cc4dbed92f7bf — The ONLY INDICATOR I Use Everyday

- **Rule (one line):** Missing timeframe — Asset: QQQ; Side: long; Entry: We want to buy, remain buy, continue buying, never think about selling until that asset has crossed the 9 EMA again. So, what I'm going to do like I did the last time is we would just buy this right here.; Exit: The 9 EMA again covering for your insecurities and mistakes.; Stop: Now, in this case the stop loss would move to the low of the day, but I just want you to watch the candles first and foremost.
- **Channel:** The Rumers
- **Creator:** The Rumers
- **Source:** [The ONLY INDICATOR I Use Everyday](https://www.youtube.com/watch?v=l0j1irTKIUw) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=l0j1irTKIUw
- **Claim quote (stored):** "We want to buy, remain buy, continue buying, never think about selling until that asset has crossed the 9 EMA again. So, what I'm going to do like I did the last time is we would just buy this right here. Now, in this case the stop loss would move to the low of the day, but I just want you to watch the candles first and foremost. So, if I move the next candle forward, what happens?"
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

- **Entry:** We want to buy, remain buy, continue buying, never think about selling until that asset has crossed the 9 EMA again. So, what I'm going to do like I did the last time is we would just buy this right here.
- **Stop:** Now, in this case the stop loss would move to the low of the day, but I just want you to watch the candles first and foremost.
- **Target:** The 9 EMA again covering for your insecurities and mistakes.
- **Exit:** The 9 EMA again covering for your insecurities and mistakes.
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
- **Context-filled fields in the claim record:** exit, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/the-rumers/5d9cc4dbed92f7bf.json](../../data/claims/the-rumers/5d9cc4dbed92f7bf.json)
- **Spec:** [specs/5d9cc4dbed92f7bf.yaml](../../specs/5d9cc4dbed92f7bf.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
