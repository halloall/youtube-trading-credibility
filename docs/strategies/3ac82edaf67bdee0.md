# Rule card: 3ac82edaf67bdee0 — 180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！

- **Rule (one line):** Missing exit — Asset: QQQ; Timeframe: 5m; Side: both; Entry: 价值区就是一天里百分之七十的成交量所在的价格区间 价值区如果一天比一天高就是上升结构 那就只找做多的机会不去猜顶 一天比一天低就反过来只找做空的机会 二是伽马敞口也就是Gex 这是根据期权持仓估算出来的做市商对冲方向; Stop: 三个信号都出现k线再翻阳 就可以进场做多只有吸收还 还不能进因为吸收不一定会反转 第四步是执行止损放在卖方第二次失败的低点下面 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！](https://www.youtube.com/watch?v=fklnLclljFQ) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=fklnLclljFQ
- **Claim quote (stored):** "价值区就是一天里百分之七十的成交量所在的价格区间 价值区如果一天比一天高就是上升结构 那就只找做多的机会不去猜顶 一天比一天低就反过来只找做空的机会 二是伽马敞口也就是Gex 这是根据期权持仓估算出来的做市商对冲方向 正伽马的时候做市商涨了卖跌了买 波动会被压小突破就容易失败 负伽马的时候做 做市商涨了买跌了卖波动会被放大 行情走的就会非常快 所以正负伽马看的是波动大小 跟涨跌方向没关系 另外要标出三个价位看涨期权墙 看跌期权墙和零伽马线 两面墙是期权仓位最集中的价位 零伽马线是正负伽马的分界线 开盘前把计划写好"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 5m
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 价值区就是一天里百分之七十的成交量所在的价格区间 价值区如果一天比一天高就是上升结构 那就只找做多的机会不去猜顶 一天比一天低就反过来只找做空的机会 二是伽马敞口也就是Gex 这是根据期权持仓估算出来的做市商对冲方向
- **Stop:** 三个信号都出现k线再翻阳 就可以进场做多只有吸收还 还不能进因为吸收不一定会反转 第四步是执行止损放在卖方第二次失败的低点下面 进场后先看价格能不能回到价值区里面 回到了就继续拿 如果买方很用力 价格却回不去就把止损挪到保本位置或者直接平仓
- **Target:** 止盈目标看两个地方一个是poc也 也就是价值区里成交量最大的价位 另一个是前面的波段高点 持仓的时候只要买方还在把价格往上推 比如五万美元的账户 最多只能亏两千 赚到三千就止盈 这就正好是一点五倍 还有两条过滤规则一是成交量
- **Exit:** missing — creator did not state an exit rule.
- **Size:** 看跌期权墙和零伽马线 两面墙是期权仓位最集中的价位 零伽马线是正负伽马的分界线 开盘前把计划写好
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout / volume
- **Regime (claim record):** 区间

- **Blocked:** Card incomplete: missing exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, target, target_or_exit, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/3ac82edaf67bdee0.json](../../data/claims/speculation-lab/3ac82edaf67bdee0.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
