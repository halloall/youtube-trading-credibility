# Rule card: 1f7d5f1e9df4a0ff — 美国交易员Vincent用美式突破策略，狂赚100万美金！！99%的人做突破都在亏就是漏看了SMT背离，交易赢在防守不在攻！！#交易系统 #高胜率交易策略 #smt背离

- **Rule (one line):** Missing direction — Asset: QQQ, SPY; Timeframe: 5m; Entry: 条件就全部满足 这根突破K线 就是我们要找的关键K线 关键K线的收盘价 就是我们的入场点位; Exit: 平掉一部分 这套策略不难 但实际用的时候还是很容易出现亏损 因为还少了两个关键的过滤条件 也就是4指数被离的时候不做; Stop: 如果价格收盘跌回关键位下方 就要立刻止损 可以自己设定一个小缓冲区 跌破就说明突破失败 如果离上一个突破高点的盈亏比超过1
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [美国交易员Vincent用美式突破策略，狂赚100万美金！！99%的人做突破都在亏就是漏看了SMT背离，交易赢在防守不在攻！！#交易系统 #高胜率交易策略 #smt背离](https://www.youtube.com/watch?v=PqveSaOuVXg) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=PqveSaOuVXg
- **Claim quote (stored):** "首先是标注关键位置 也就是前一日的高点区域 然后等价格突破 价格必须强势突破关键位后再回落 我们就可以打开2分钟或5分钟图表 等价格回彩的同时 观察这个整体的上涨形态 是否是一个标准的牛气形态 并且是否在关键位附近 出现了长下影线的拒绝行为 当一根阳线吞没了前面的阴线 又突破了这个牛气上颜的时候 条件就全部满足 这根突破K线 就是我们要找的关键K线 关键K线的收盘价 就是我们的入场点位 如果价格收盘跌回关键位下方 就要立刻止损 可以自己设定一个小缓冲区 跌破就说明突破失败 如果离上一个突破高点的盈亏比超过1"
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** QQQ, SPY
- **Timeframe:** 5m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 条件就全部满足 这根突破K线 就是我们要找的关键K线 关键K线的收盘价 就是我们的入场点位
- **Stop:** 如果价格收盘跌回关键位下方 就要立刻止损 可以自己设定一个小缓冲区 跌破就说明突破失败 如果离上一个突破高点的盈亏比超过1
- **Target:** 平掉一部分 这套策略不难 但实际用的时候还是很容易出现亏损 因为还少了两个关键的过滤条件 也就是4指数被离的时候不做
- **Exit:** 平掉一部分 这套策略不难 但实际用的时候还是很容易出现亏损 因为还少了两个关键的过滤条件 也就是4指数被离的时候不做
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** 2027-01-01: The rule needs a bull/bear-flag and four-index SMT divergence model plus a supported LEVEL block, which the engine lacks and the transcript does not turn into a clean single-asset trigger.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: The rule needs a bull/bear-flag and four-index SMT divergence model plus a supported LEVEL block, which the engine lacks and the transcript does not turn into a clean single-asset trigger.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: The rule needs a bull/bear-flag and four-index SMT divergence model plus a supported LEVEL block, which the engine lacks and the transcript does not turn into a clean single-asset trigger.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/1f7d5f1e9df4a0ff.json](../../data/claims/speculation-lab/1f7d5f1e9df4a0ff.json)
- **Spec:** [specs/1f7d5f1e9df4a0ff.yaml](../../specs/1f7d5f1e9df4a0ff.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
