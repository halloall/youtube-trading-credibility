# Rule card: c81acb0abd8f34c9 — 180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！

- **Rule (one line):** Missing direction — Asset: QQQ; Timeframe: 5m; Entry: 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓; Exit: 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓 止盈目标看两个地方一个是poc也 也就是价值区里成交量最大的价位 另一个是前面的波段高点 持仓的时候只要买方还在把价格往上推; Stop: 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓 就一路往上去移动止损 按他自己统计这种方式做下来 平均盈亏比在一点五到两倍左右 他觉得一点五倍就够了
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！](https://www.youtube.com/watch?v=fklnLclljFQ) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=fklnLclljFQ
- **Claim quote (stored):** "进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓 止盈目标看两个地方一个是poc也 也就是价值区里成交量最大的价位 另一个是前面的波段高点 持仓的时候只要买方还在把价格往上推 就一路往上去移动止损 按他自己统计这种方式做下来 平均盈亏比在一点五到两倍左右 他觉得一点五倍就够了 比如五万美元的账户 最多只能亏两千 赚到三千就止盈 这就正好是一点五倍 还有两条过滤规则一是成交量 微型纳指的五分钟k线 成交量低于两万手就不能交易 开盘时一根通常都有五万手以上 一般中午前就会跌到两万以下"
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 5m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓
- **Stop:** 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓 就一路往上去移动止损 按他自己统计这种方式做下来 平均盈亏比在一点五到两倍左右 他觉得一点五倍就够了
- **Target:** 止盈目标看两个地方一个是poc也 也就是价值区里成交量最大的价位 另一个是前面的波段高点 持仓的时候只要买方还在把价格往上推 比如五万美元的账户 最多只能亏两千 赚到三千就止盈 这就正好是一点五倍 还有两条过滤规则一是成交量
- **Exit:** 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓 止盈目标看两个地方一个是poc也 也就是价值区里成交量最大的价位 另一个是前面的波段高点 持仓的时候只要买方还在把价格往上推
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** volume

- **Blocked:** 2027-01-01: Needs Micro E-mini Nasdaq-100 5m volume plus order-flow footprint/delta, value-area/POC and options GEX data.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: Needs Micro E-mini Nasdaq-100 5m volume plus order-flow footprint/delta, value-area/POC and options GEX data.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Existing spec blocked reason:** 2027-01-01: Needs Micro E-mini Nasdaq-100 5m volume plus order-flow footprint/delta, value-area/POC and options GEX data.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/c81acb0abd8f34c9.json](../../data/claims/speculation-lab/c81acb0abd8f34c9.json)
- **Spec:** [specs/c81acb0abd8f34c9.yaml](../../specs/c81acb0abd8f34c9.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
