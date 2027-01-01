# Rule card: e71501caca3dbaa5 — 交易的神们！！全网100多种交易方法中测出的最强的10个！！个个被实盘验证过，个个有人赚了几百万上千万美金！#bit浪浪 #瑞典交易员Christian #Mark Minervini

- **Rule (one line):** Missing direction — Asset: BTC; Timeframe: daily; Entry: 000优的保证金 开仓了50倍的永续多单 到目前为止已已经赚了超过31; Exit: 很容易会出现大幅回落 这个阶段获利平仓的人会比较多 但是如果能成功挺到65; Stop: 加上磨损和隐含波动 这一阶段大概下跌1.5%就会爆仓 爆仓及止损当价格上涨2% 到了51 000油 我们这时候要把杠杆降低到30倍 然后把利润加进去 将仓位价值维持在6万油 同时可以选择设置止损
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [交易的神们！！全网100多种交易方法中测出的最强的10个！！个个被实盘验证过，个个有人赚了几百万上千万美金！#bit浪浪 #瑞典交易员Christian #Mark Minervini](https://www.youtube.com/watch?v=T1CawPmNG-0) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=T1CawPmNG-0
- **Claim quote (stored):** "但绝大多数人都做不到 进入策略的第一步 是要先搞懂这张滚仓收益表格 假如从比特币突破5万美金开始 我们就用1 000优的保证金 开仓了50倍的永续多单 到目前为止已已经赚了超过31 000邮 并且仓位还在以安全的 低倍率杠杆冲击255 900右的收益 初始本金是1"
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** BTC
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 000优的保证金 开仓了50倍的永续多单 到目前为止已已经赚了超过31
- **Stop:** 加上磨损和隐含波动 这一阶段大概下跌1.5%就会爆仓 爆仓及止损当价格上涨2% 到了51 000油 我们这时候要把杠杆降低到30倍 然后把利润加进去 将仓位价值维持在6万油 同时可以选择设置止损
- **Target:** 000美金 甚至最终目标156
- **Exit:** 很容易会出现大幅回落 这个阶段获利平仓的人会比较多 但是如果能成功挺到65
- **Size:** 000邮 并且仓位还在以安全的 低倍率杠杆冲击255
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** 2027-01-01: The quote is the 滚仓 leverage-ladder example (50x down to 5x, margin doubling, target 156,000); it gives no repeatable entry signal, and 50x leverage, profit add-ons and liquidation are not modeled by the 1x engine.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: The quote is the 滚仓 leverage-ladder example (50x down to 5x, margin doubling, target 156,000); it gives no repeatable entry signal, and 50x leverage, profit add-ons and liquidation are not modeled by the 1x engine.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, target, exit, target_or_exit, timeframe. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: The quote is the 滚仓 leverage-ladder example (50x down to 5x, margin doubling, target 156,000); it gives no repeatable entry signal, and 50x leverage, profit add-ons and liquidation are not modeled by the 1x engine.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/e71501caca3dbaa5.json](../../data/claims/speculation-lab/e71501caca3dbaa5.json)
- **Spec:** [specs/e71501caca3dbaa5.yaml](../../specs/e71501caca3dbaa5.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
