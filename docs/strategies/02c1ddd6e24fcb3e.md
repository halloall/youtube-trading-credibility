# Rule card: 02c1ddd6e24fcb3e — 胜率只有30%，还能把5000的账户做到1亿美元！！瑞典传奇交易员Qullamaggie的交易系统最新完整版。当过保安爆过仓，最后靠交易挤进瑞典收入榜第15人的传奇！！

- **Rule (one line):** Missing direction — Asset: QQQ; Timeframe: 1m; Entry: 进场有三种 一是跌破开盘区间低点 也就是开盘后第一根一分钟或者五分钟 K 线的最低点 二是开盘直接往上冲的; Exit: 价格重新站上均价线就走 目标是十日线和二十日线 这类股票通常跌到这两条线就会反弹 而且要一边跌一边平仓; Stop: VWAP 当天的成交量加权均价 这是他唯一在用的日内指标 止损放在当天最高点 用反弹这种进法的 不要等到最后 这种策略赚的倍数没有前两种大 突破和 EP 做对了 有时候能赚到止损的三十到五十倍
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [胜率只有30%，还能把5000的账户做到1亿美元！！瑞典传奇交易员Qullamaggie的交易系统最新完整版。当过保安爆过仓，最后靠交易挤进瑞典收入榜第15人的传奇！！](https://www.youtube.com/watch?v=8xEw0IlH5O8) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=8xEw0IlH5O8
- **Claim quote (stored):** "进场有三种 一是跌破开盘区间低点 也就是开盘后第一根一分钟或者五分钟 K 线的最低点 二是开盘直接往上冲的 等第一根五分钟阴线出来再空 三是第一次下跌以后 反弹到当天的均价线 站不上去再空 均价线就是 VWAP 当天的成交量加权均价 这是他唯一在用的日内指标 止损放在当天最高点 用反弹这种进法的 价格重新站上均价线就走 目标是十日线和二十日线 这类股票通常跌到这两条线就会反弹 而且要一边跌一边平仓 不要等到最后 这种策略赚的倍数没有前两种大 突破和 EP 做对了 有时候能赚到止损的三十到五十倍"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 1m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 进场有三种 一是跌破开盘区间低点 也就是开盘后第一根一分钟或者五分钟 K 线的最低点 二是开盘直接往上冲的
- **Stop:** VWAP 当天的成交量加权均价 这是他唯一在用的日内指标 止损放在当天最高点 用反弹这种进法的 不要等到最后 这种策略赚的倍数没有前两种大 突破和 EP 做对了 有时候能赚到止损的三十到五十倍
- **Target:** 价格重新站上均价线就走 目标是十日线和二十日线 这类股票通常跌到这两条线就会反弹 而且要一边跌一边平仓
- **Exit:** 价格重新站上均价线就走 目标是十日线和二十日线 这类股票通常跌到这两条线就会反弹 而且要一边跌一边平仓
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** vwap / breakout / volume
- **Regime (claim record):** 区间

- **Blocked:** Card incomplete: missing direction; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/02c1ddd6e24fcb3e.json](../../data/claims/speculation-lab/02c1ddd6e24fcb3e.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
