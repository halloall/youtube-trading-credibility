# Rule card: d2b5fef3c6ad8dfa — 20岁出头就这么牛了！！华盛顿大学金融男 JJ Simon，用打扑克赢的5000美元去做交易，一年多赚了 180 多万美元，相当于1000多万人民币，我把他的策略曝光了！！

- **Rule (one line):** Missing asset, direction, exit — Timeframe: 1m; Entry: 到了下一个时段 就拿价格最后停下来的地方当新的公允价 手上有单子的时候 碰上新时段开盘 先把止损挪到进场价; Stop: 到了下一个时段 就拿价格最后停下来的地方当新的公允价 手上有单子的时候 碰上新时段开盘 先把止损挪到进场价
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [20岁出头就这么牛了！！华盛顿大学金融男 JJ Simon，用打扑克赢的5000美元去做交易，一年多赚了 180 多万美元，相当于1000多万人民币，我把他的策略曝光了！！](https://www.youtube.com/watch?v=G-szvExXIHs) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=G-szvExXIHs
- **Claim quote (stored):** "美东下午两点 晚上六点期货重新开盘 晚上八点亚洲开盘 都按新的时段重新来一遍 同一个时段里 往回做的单子连亏三次 他就收手 连亏三次 说明价格一直在往一个方向走 公允价多半已经挪到别的地方了 到了下一个时段 就拿价格最后停下来的地方当新的公允价 手上有单子的时候 碰上新时段开盘 先把止损挪到进场价 最坏也就不赚不亏 九点四十五 十点还有数据或者有人讲话的 也别拿着单子过去 看一个例子 二零二六年 7 月 14 日 美国公布 CPI 八点二十九分那根 K 线收在两万九千六百九十四 这是数据公布前的价格"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, exit).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 1m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 到了下一个时段 就拿价格最后停下来的地方当新的公允价 手上有单子的时候 碰上新时段开盘 先把止损挪到进场价
- **Stop:** 到了下一个时段 就拿价格最后停下来的地方当新的公允价 手上有单子的时候 碰上新时段开盘 先把止损挪到进场价
- **Target:** 这根 K 线超过了二十五点 就按规则只做一半手数 止损五十点 止盈七十六点 结果价格根本没在开盘价停 五分钟就砸回了数据前的价格 九点三十五分最低到两万九千六百八十五 两笔都止盈了 他说碰上这种情况
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, direction, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, direction, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, direction, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, target_or_exit, timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/d2b5fef3c6ad8dfa.json](../../data/claims/speculation-lab/d2b5fef3c6ad8dfa.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
