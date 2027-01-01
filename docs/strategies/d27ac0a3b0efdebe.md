# Rule card: d27ac0a3b0efdebe — 邪修版 SpeculationONE 策略指标！！回补率90%的CME缺口有了，监控关键区的大单成交量有了，超好用的订单块和FVG有了！！ #ONE指标

- **Rule (one line):** Missing asset, timeframe, exit — Side: short; Entry: 会在K线上留下缺口 之后价格通常会回到缺口附近 尝试重新测试或填补 我们可以在缺口附近寻找入场机会; Stop: 各位可以自己去回测统计 找到最适合的品种和时间周期 开单指赢止损 条件跟3倍离一样 参数保持默认即可
- **Channel:** 投机实验室 (Speculation Lab)
- **Creator:** 投机实验室 (Speculation Lab)
- **Source:** [邪修版 SpeculationONE 策略指标！！回补率90%的CME缺口有了，监控关键区的大单成交量有了，超好用的订单块和FVG有了！！ #ONE指标](https://www.youtube.com/watch?v=1WT2BJgjU54) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=1WT2BJgjU54
- **Claim quote (stored):** "这就满足空头规则 P线上方就会显示红色三角形 同时信号公证表会亮红灯 第三个FVG公寓价值区和订单快 这两个标记的都是关键价格区 也是可能让价格产生停止行为的位置 FVG是一种价格形态 当价格突然朝一个方向猛冲 会在K线上留下缺口 之后价格通常会回到缺口附近 尝试重新测试或填补 我们可以在缺口附近寻找入场机会 FVG缺口和CME缺口有一些区别 FVG是一种价格行为理论 是技术面上的不平衡 CME缺口是芝加哥商品交易所 比特币期货的交易规则 当周末县货市场大幅波动 但是这时候CME修饰 周一开盘后CME价格就会直接跳空"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, exit).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 会在K线上留下缺口 之后价格通常会回到缺口附近 尝试重新测试或填补 我们可以在缺口附近寻找入场机会
- **Stop:** 各位可以自己去回测统计 找到最适合的品种和时间周期 开单指赢止损 条件跟3倍离一样 参数保持默认即可
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** gap

- **Blocked:** Card incomplete: missing asset, timeframe, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** stop_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/speculation-lab/d27ac0a3b0efdebe.json](../../data/claims/speculation-lab/d27ac0a3b0efdebe.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
