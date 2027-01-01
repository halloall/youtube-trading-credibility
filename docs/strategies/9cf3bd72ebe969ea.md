# Rule card: 9cf3bd72ebe969ea — 我终于找到Cameron用了20年的超级策略！赚了1881万美元的顶级交易员，又用46天把账户翻了50多倍，把2000美元做到了105000美元！！#rosscameron #实盘交易

- **Rule (one line):** Missing asset, direction — Timeframe: 1m; Entry: 如果是刚入场看到这种情况就更得走 这很容易被套住 二是有隐藏卖家 这么高的热度关注度 持续有人在买; Exit: 他已经开始卖了 几批卖出价分别在二点六、二点三、二点二三和二点一二美元附近 七点半之前 账户里的; Stop: 因为下面最近的支撑还在这波起涨的地方 止损可能会放的很远 盈亏比就不合适 要等第一次回调 股价冲上去以后回落几根K线 跌到止损舍得卖 涨起来也拿的住才可以 第三步是卖出 价格如果跌破回调的低点 持仓的理由就没了
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [我终于找到Cameron用了20年的超级策略！赚了1881万美元的顶级交易员，又用46天把账户翻了50多倍，把2000美元做到了105000美元！！#rosscameron #实盘交易](https://www.youtube.com/watch?v=UD4XwSs_0r8) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=UD4XwSs_0r8
- **Claim quote (stored):** "出一个就要减仓 至少先卖一部分 一是大卖单 比如买一价上挂着一千股 卖一价上突然挂出十万股 价格想涨过去 得有人把这十万股全吃掉 就很难 已经涨了一大段的股票很难做到 看到这种单子就要离场 如果是刚入场看到这种情况就更得走 这很容易被套住 二是有隐藏卖家 这么高的热度关注度 持续有人在买 但价格就是不见涨也不见跌 那可能是有人在这个价藏着卖单在出货 三是逐笔成交中 按买衣价或更低价格成交的记录突然增多 买衣价格也在下移 一大片红 就可能是有人按买衣价甚至更低在砸盘 说明这次突破有可能是假的 四是价格冲高后明显回落"
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (asset, direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 1m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 如果是刚入场看到这种情况就更得走 这很容易被套住 二是有隐藏卖家 这么高的热度关注度 持续有人在买
- **Stop:** 因为下面最近的支撑还在这波起涨的地方 止损可能会放的很远 盈亏比就不合适 要等第一次回调 股价冲上去以后回落几根K线 跌到止损舍得卖 涨起来也拿的住才可以 第三步是卖出 价格如果跌破回调的低点 持仓的理由就没了
- **Target:** 他已经开始卖了 几批卖出价分别在二点六、二点三、二点二三和二点一二美元附近 七点半之前 账户里的
- **Exit:** 他已经开始卖了 几批卖出价分别在二点六、二点三、二点二三和二点一二美元附近 七点半之前 账户里的
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** 2027-01-01: No single tradeable ticker is named (only discretionary small-cap examples) and the rule requires news, float and order-book screening data.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: No single tradeable ticker is named (only discretionary small-cap examples) and the rule requires news, float and order-book screening data.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit, timeframe, stop. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: No single tradeable ticker is named (only discretionary small-cap examples) and the rule requires news, float and order-book screening data.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/9cf3bd72ebe969ea.json](../../data/claims/speculation-lab/9cf3bd72ebe969ea.json)
- **Spec:** [specs/9cf3bd72ebe969ea.yaml](../../specs/9cf3bd72ebe969ea.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
