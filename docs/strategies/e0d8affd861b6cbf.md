# Rule card: e0d8affd861b6cbf — 从日线到1分钟 全程分解一整天的交易给你看 美股日内交易 ICT交易策略 老冯交易

- **Rule (one line):** Missing asset, timeframe — Side: short; Entry: 我希望价格回调 然后再去做空 价格并没有回到这个位置 继续下行 在这里我最后的一个M2也在这里; Exit: 然后我们看一下价格 很快达到了第二目标位 现在马上要开盘 所以我在这里 因为已经是9点27; Stop: 这是我的入场位置 直损 上方高点 指引放的比较远 我希望能够来到伦敦一段的地点 但是这笔交易
- **Channel:** Laofeng Trading
- **Creator:** Laofeng Trading
- **Source:** [从日线到1分钟 全程分解一整天的交易给你看 美股日内交易 ICT交易策略 老冯交易](https://www.youtube.com/watch?v=2xWc4U_bma4) (video), published 2026-02-27T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=2xWc4U_bma4
- **Claim quote (stored):** "只赢一目标位 这里 但是这个位置赢亏比就不太好 然后呢 我的第二目标位是这里的地点 这个位置 我们算一下这里 这个地点 这是第二目标位 然后最终的目标位 我希望能够拿到压盘地点 这是两次入场 然后我们看一下价格 很快达到了第二目标位 现在马上要开盘 所以我在这里 因为已经是9点27 马上开盘 开盘以后 价格波动会比较剧烈 上方还有没有被填不到的缺口 所以我预期的价格有可能 再次上去拿掉一次高点 然后再重新入坑作空 所以在这里我只剩下最后的一个mq 我们看开盘以后的价格走势"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 我希望价格回调 然后再去做空 价格并没有回到这个位置 继续下行 在这里我最后的一个M2也在这里
- **Stop:** 这是我的入场位置 直损 上方高点 指引放的比较远 我希望能够来到伦敦一段的地点 但是这笔交易
- **Target:** 然后我们看一下价格 很快达到了第二目标位 现在马上要开盘 所以我在这里 因为已经是9点27
- **Exit:** 然后我们看一下价格 很快达到了第二目标位 现在马上要开盘 所以我在这里 因为已经是9点27
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap

- **Blocked:** Card incomplete: missing asset, timeframe; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/laofeng-trading/e0d8affd861b6cbf.json](../../data/claims/laofeng-trading/e0d8affd861b6cbf.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
