# Rule card: fc40b6290bede5df — 这人厉害，韩媒说AOA是韩国顶级的炒币高手！！一个人赚了2.4 亿美元，拿走3537个比特币，把账户翻了40000多倍，实盘收益排行榜榜二，而且公开了140多万条成交记录！！

- **Rule (one line):** Missing stop — Asset: BTC; Timeframe: daily; Side: short; Entry: 成交量也够才考虑进场 他还会拿现在的走势 去对比特币以前走出过的相似行情 看以前走成这样的走势以后是涨还是跌; Exit: 他统计过自己二零一九到二零二一年的一千五百多笔单子 八成多一天之内就会平掉 胜率百分之七十一
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [这人厉害，韩媒说AOA是韩国顶级的炒币高手！！一个人赚了2.4 亿美元，拿走3537个比特币，把账户翻了40000多倍，实盘收益排行榜榜二，而且公开了140多万条成交记录！！](https://www.youtube.com/watch?v=SNSNzsFt9Ec) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=SNSNzsFt9Ec
- **Claim quote (stored):** "就是价格最近来回走的那段区间 箱体下沿就是价格便宜 可以考虑买 箱体上沿附近就是太贵了 适合卖出 一般不会去追已经走起来的行情 价格跌到下沿也不马上买 先看接下来几根 K 线守不守得住 没跌破 成交量也够才考虑进场 他还会拿现在的走势 去对比特币以前走出过的相似行情 看以前走成这样的走势以后是涨还是跌 提前挂单等价格过来 一般只在两种时候这么做 一是睡觉前 二是资金太大 等确认了再追就买不到量 有两种情况不做 一是日线在收敛 价格越走越窄 这时候猜往哪边走基本是五五开 假信号能出几十次"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation..

## Rule detail

- **Asset:** BTC
- **Timeframe:** daily
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 成交量也够才考虑进场 他还会拿现在的走势 去对比特币以前走出过的相似行情 看以前走成这样的走势以后是涨还是跌
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 他统计过自己二零一九到二零二一年的一千五百多笔单子 八成多一天之内就会平掉 胜率百分之七十一
- **Exit:** 他统计过自己二零一九到二零二一年的一千五百多笔单子 八成多一天之内就会平掉 胜率百分之七十一
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** volume
- **Regime (claim record):** 区间

- **Blocked:** Card incomplete: missing stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation.

## Data and links

- **Claim record:** [data/claims/speculation-lab/fc40b6290bede5df.json](../../data/claims/speculation-lab/fc40b6290bede5df.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
