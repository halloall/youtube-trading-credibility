# Rule card: daa6bc9c8d34da4d — 180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！

- **Rule (one line):** Both QQQ 5m: Entry: 上涨下跌震荡三种情况 每种都要写清楚价格到哪里 看到什么才能进场 盘中不能临时改变计划 第二步是找位置 也就是在哪里进场 上升结构里只在折扣区做多不能在高处追 价值区下方叫折扣区上方叫溢价区 具体位置可以用斐波那契来画; Stop: 三个信号都出现k线再翻阳 就可以进场做多只有吸收还 还不能进因为吸收不一定会反转 第四步是执行止损放在卖方第二次失败的低点下面 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓; Target: 止盈目标看两个地方一个是poc也 也就是价值区里成交量最大的价位 另一个是前面的波段高点 持仓的时候只要买方还在把价格往上推 比如五万美元的账户 最多只能亏两千 赚到三千就止盈 这就正好是一点五倍 还有两条过滤规则一是成交量; Exit: 就在最低点下面 五分钟后价格涨到三万零四十 他在三万零一十的附近出场 赚了一百点左右 大约两倍盈亏比
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！](https://www.youtube.com/watch?v=fklnLclljFQ) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=fklnLclljFQ
- **Claim quote (stored):** "看跌期权墙和零伽马线 两面墙是期权仓位最集中的价位 零伽马线是正负伽马的分界线 开盘前把计划写好 上涨下跌震荡三种情况 每种都要写清楚价格到哪里 看到什么才能进场 盘中不能临时改变计划 第二步是找位置 也就是在哪里进场 上升结构里只在折扣区做多不能在高处追 价值区下方叫折扣区上方叫溢价区 具体位置可以用斐波那契来画 从最近的波段低点拉到波段高点 零点七零五零点七八六零点八八六 这三条线之间就是进场区 这个区必须在价值区的外面 而且最好是之前价格很快冲过去后 成交量很少的地方 价格要是跌破零点八八六 这笔交易就不做了"
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** complete.
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 5m
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 上涨下跌震荡三种情况 每种都要写清楚价格到哪里 看到什么才能进场 盘中不能临时改变计划 第二步是找位置 也就是在哪里进场 上升结构里只在折扣区做多不能在高处追 价值区下方叫折扣区上方叫溢价区 具体位置可以用斐波那契来画
- **Stop:** 三个信号都出现k线再翻阳 就可以进场做多只有吸收还 还不能进因为吸收不一定会反转 第四步是执行止损放在卖方第二次失败的低点下面 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓
- **Target:** 止盈目标看两个地方一个是poc也 也就是价值区里成交量最大的价位 另一个是前面的波段高点 持仓的时候只要买方还在把价格往上推 比如五万美元的账户 最多只能亏两千 赚到三千就止盈 这就正好是一点五倍 还有两条过滤规则一是成交量
- **Exit:** 就在最低点下面 五分钟后价格涨到三万零四十 他在三万零一十的附近出场 赚了一百点左右 大约两倍盈亏比
- **Size:** 看跌期权墙和零伽马线 两面墙是期权仓位最集中的价位 零伽马线是正负伽马的分界线 开盘前把计划写好
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** volume / fibonacci
- **Regime (claim record):** 震荡

- **Blocked:** 2027-01-01: Needs order-flow footprint/delta, volume-profile and options GEX data (and an order-flow block) before the stated absorption setup is executable.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: Needs order-flow footprint/delta, volume-profile and options GEX data (and an order-flow block) before the stated absorption setup is executable.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, target, exit, target_or_exit, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: Needs order-flow footprint/delta, volume-profile and options GEX data (and an order-flow block) before the stated absorption setup is executable.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/daa6bc9c8d34da4d.json](../../data/claims/speculation-lab/daa6bc9c8d34da4d.json)
- **Spec:** [specs/daa6bc9c8d34da4d.yaml](../../specs/daa6bc9c8d34da4d.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
