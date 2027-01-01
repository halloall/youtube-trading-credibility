# Rule card: d89b7d7bba9ece1c — 极其离谱的刺客打法！一年把一万的账户做到1137600美金，比特币胜率连续八年稳定在81.74%，世界最强交易员Larry Williams的外包线策略，策略代码限时全公开！！！#超高胜率 #交易系统

- **Rule (one line):** Short XRP, BTC daily: Entry: 满足做空条件的k线上方是红色三角形 并在下一根K线的开盘价入场 进入空头的规则相反 要求是在日线图表中 同时外包k线的收盘价要高于前一根k线的最高价 满足这些条件 我们就可以在下一日K线开盘的时候入场做空; Stop: 关于止损止盈 我写了三种方式 各位可以自由组合 第一种止损方式是最贴近 Larry 的想法 就是设置在前高前低附近; Target: 可以自己设置 止盈也有三种设置 第一种是Larry的PHL前高前低止盈 多单的止盈就是外包线的最高价 空单止盈就是在外包线的最低价 第二种是风险回报比止盈 策略计算的是开仓点到止损价的距离是风险; Exit: 关于止损止盈
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [极其离谱的刺客打法！一年把一万的账户做到1137600美金，比特币胜率连续八年稳定在81.74%，世界最强交易员Larry Williams的外包线策略，策略代码限时全公开！！！#超高胜率 #交易系统](https://www.youtube.com/watch?v=dupK4CXT7tU) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=dupK4CXT7tU
- **Claim quote (stored):** "满足做空条件的k线上方是红色三角形 并在下一根K线的开盘价入场 进入空头的规则相反 要求是在日线图表中 当前k线的最高点要高于前一根k线的最高点 最低点也要低于前一根k线的最低点 这样形成一种外包形态 同时外包k线的收盘价要高于前一根k线的最高价 满足这些条件 我们就可以在下一日K线开盘的时候入场做空 关于止损止盈 我写了三种方式 各位可以自由组合 第一种止损方式是最贴近 Larry 的想法 就是设置在前高前低附近"
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** complete.
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** XRP, BTC
- **Timeframe:** daily
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 满足做空条件的k线上方是红色三角形 并在下一根K线的开盘价入场 进入空头的规则相反 要求是在日线图表中 同时外包k线的收盘价要高于前一根k线的最高价 满足这些条件 我们就可以在下一日K线开盘的时候入场做空
- **Stop:** 关于止损止盈 我写了三种方式 各位可以自由组合 第一种止损方式是最贴近 Larry 的想法 就是设置在前高前低附近
- **Target:** 可以自己设置 止盈也有三种设置 第一种是Larry的PHL前高前低止盈 多单的止盈就是外包线的最高价 空单止盈就是在外包线的最低价 第二种是风险回报比止盈 策略计算的是开仓点到止损价的距离是风险
- **Exit:** 关于止损止盈
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** 2027-01-01: The claim defines the short outside-bar entry but says there are three stop-loss methods and three profit-target methods that can be combined freely, and it does not select one combination; no single executable stop, exit or target is stated.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-01: The claim defines the short outside-bar entry but says there are three stop-loss methods and three profit-target methods that can be combined freely, and it does not select one combination; no single executable stop, exit or target is stated.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-01: The claim defines the short outside-bar entry but says there are three stop-loss methods and three profit-target methods that can be combined freely, and it does not select one combination; no single executable stop, exit or target is stated.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/d89b7d7bba9ece1c.json](../../data/claims/speculation-lab/d89b7d7bba9ece1c.json)
- **Spec:** [specs/d89b7d7bba9ece1c.yaml](../../specs/d89b7d7bba9ece1c.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
