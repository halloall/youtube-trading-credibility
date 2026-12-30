# Rule card: 5d9cc4dbed92f7bf — The ONLY INDICATOR I Use Everyday

- **Rule (one line):** Blocked: The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.
- **Channel:** The Rumers
- **Source:** [The ONLY INDICATOR I Use Everyday](https://www.youtube.com/watch?v=l0j1irTKIUw) (video), published date not recorded in stored metadata
- **Claim quote (stored):** "We want to buy, remain buy, continue buying, never think about selling until that asset has crossed the 9 EMA again. So, what I'm going to do like I did the last time is we would just buy this right here. Now, in this case the stop loss would move to the low of the day, but I just want you to watch the candles first and foremost. So, if I move the next candle forward, what happens?"

## Rule detail

- **Asset:** QQQ
- **Side:** long
- **Rule source:** quoted

- **Blocked:** The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.

## Costs and results

- **Status:** Blocked. The runner writes a blocked spec with the reason above and does not run a backtest.

## Ambiguity

A value the claim does not give is needed to make this rule executable, and it is not covered by the defaults in `src/backtest/defaults.py`: The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.

## Data and links

- **Spec:** [specs/5d9cc4dbed92f7bf.yaml](../../specs/5d9cc4dbed92f7bf.yaml) (blocked; no backtest)
- **Source URL:** https://www.youtube.com/watch?v=l0j1irTKIUw
