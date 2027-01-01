# Rule card: fb02b0c03fbc1be8 — 邪修版 SpeculationONE 策略指标！！回补率90%的CME缺口有了，监控关键区的大单成交量有了，超好用的订单块和FVG有了！！ #ONE指标

- **Rule (one line):** Missing timeframe, direction, entry, exit, stop — Asset: MCD
- **Channel:** 投机实验室 (Speculation Lab)
- **Creator:** 投机实验室 (Speculation Lab)
- **Source:** [邪修版 SpeculationONE 策略指标！！回补率90%的CME缺口有了，监控关键区的大单成交量有了，超好用的订单块和FVG有了！！ #ONE指标](https://www.youtube.com/watch?v=1WT2BJgjU54) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=1WT2BJgjU54
- **Claim quote (stored):** "是否还在延续的作用 我们可以通过观察MACD柱状图的连续增加 或连续减少来寻找交易信号 这里有三个决定成败的细节 第一个是一定只找波峰相差较大的连续背离 不连续的不要 第二个 波峰越标准越好 提行怪状的不要 第三个 三背离可以做中长线 双背离只做短线 MCD三背离胜率高力度大 但出现的频率较低 不限后非常值得参与 我们看一下三背离的交易规则 还是回到CME这个例子 一起看看这里MACD是以什么规则入场 可以看到 这时候MACD的零线下方 有三个珠庄博古 相差较大 且连续升高 同时MACD对应的K线博古"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, direction, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation..

## Rule detail

- **Asset:** MCD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 或者关键支撑位下方 直损幅度和指营幅度的比值 尽量保持在1比1.2到1.5之间 到指引比例后
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** macd / divergence

- **Blocked:** Card incomplete: missing timeframe, direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target. The generator used the stored record as-is and added no other values.
- **Claim field sources:** target_rule (context).
- **Claim testability reason:** Missing: entry condition, stop/invalidation.

## Data and links

- **Claim record:** [data/claims/speculation-lab/fb02b0c03fbc1be8.json](../../data/claims/speculation-lab/fb02b0c03fbc1be8.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
