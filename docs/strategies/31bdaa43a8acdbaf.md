# Rule card: 31bdaa43a8acdbaf — The ONLY INDICATOR I Use Everyday

- **Rule (one line):** Blocked: The chart timeframe is not stated in the stored quote, so no dataset can be selected; the quote also gives no executable entry trigger beyond price being above the 9 EMA and calls the stop an example rather than a fixed rule.
- **Channel:** The Rumers
- **Source:** [The ONLY INDICATOR I Use Everyday](https://www.youtube.com/watch?v=l0j1irTKIUw) (video), published date not recorded in stored metadata
- **Claim quote (stored):** "You're leaving all this money on the table. 9 EMA is a solution for that. You can see that if you just not fast enough, which is understandable when you first start out trading, the 9 EMA can cover for a lot of your mistakes. That's why so many people use it. Now, let me show you what it looks like on the other side if you're doing a buy side trade, the buy cross method."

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

- **Spec:** [specs/31bdaa43a8acdbaf.yaml](../../specs/31bdaa43a8acdbaf.yaml) (blocked; no backtest)
- **Source URL:** https://www.youtube.com/watch?v=l0j1irTKIUw
