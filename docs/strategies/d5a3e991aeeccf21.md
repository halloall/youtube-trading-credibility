# Rule card: d5a3e991aeeccf21 — 邪修版 SpeculationONE 策略指标！！回补率90%的CME缺口有了，监控关键区的大单成交量有了，超好用的订单块和FVG有了！！ #ONE指标

- **Rule (one line):** Missing direction, entry, exit — Asset: BTC; Timeframe: daily; Stop: 各位可以自己去回测统计 找到最适合的品种和时间周期 开单指赢止损 条件跟3倍离一样 参数保持默认即可
- **Channel:** 投机实验室 (Speculation Lab)
- **Creator:** 投机实验室 (Speculation Lab)
- **Source:** [邪修版 SpeculationONE 策略指标！！回补率90%的CME缺口有了，监控关键区的大单成交量有了，超好用的订单块和FVG有了！！ #ONE指标](https://www.youtube.com/watch?v=1WT2BJgjU54) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=1WT2BJgjU54
- **Claim quote (stored):** "如果按照1.2到1.5之间的盈亏比计算 从比特币这轮最低点1万多美金上来 到现在只20 000上下 一共出现过12次交易机会 有9次都成功指赢 只有3次被打损 胜率超过75% 其他级别表现也不错 各位可以自己去回测统计 找到最适合的品种和时间周期 开单指赢止损 条件跟3倍离一样 参数保持默认即可 快线长度是13 慢线34 为了避免无效被离 可通过调整波风大小 差异最小高度等参数调试 方便适配不同品种和时间周期 指标也可以作为普通背离指标使用 只需调节一下数值 如果只想要3背离 可以勾掉前两个 如果只需要双背离"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, entry, exit).
- **Claim testability:** partly_testable — Missing: entry condition..

## Rule detail

- **Asset:** BTC
- **Timeframe:** daily
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** 各位可以自己去回测统计 找到最适合的品种和时间周期 开单指赢止损 条件跟3倍离一样 参数保持默认即可
- **Target:** 或者关键支撑位下方 直损幅度和指营幅度的比值 尽量保持在1比1.2到1.5之间 到指引比例后
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** divergence

- **Blocked:** Card incomplete: missing direction, entry, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, entry, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, entry, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), target_rule (context), timeframe (context).
- **Claim record missing field:** entry condition
- **Claim testability reason:** Missing: entry condition.

## Data and links

- **Claim record:** [data/claims/speculation-lab/d5a3e991aeeccf21.json](../../data/claims/speculation-lab/d5a3e991aeeccf21.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
