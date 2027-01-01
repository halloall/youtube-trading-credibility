# Rule card: 9fac73bddf5b9b84 — Claude才是交易员的顶峰，世界最强帮手的提示词说明全公开！！

- **Rule (one line):** Missing direction, exit — Asset: BTC; Timeframe: 1m; Entry: 做一个仓位计算器 输入账户金额 这笔最多亏多少 进场价和止损价 算出该买多少 等一分钟左右 这笔最多亏百分之一 也就是一百美元 进场一百 止损九十八 一股亏两块 买五十股 要算上手续费; Stop: PPI 最后一条是 演示账户那笔比特币多单离止损不到百分之一 止损别往下挪 第三级是让它直接做东西 做一个仓位计算器 输入账户金额 这笔最多亏多少 进场价和止损价 算出该买多少 等一分钟左右
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [Claude才是交易员的顶峰，世界最强帮手的提示词说明全公开！！](https://www.youtube.com/watch?v=eXvgLNTB8V0) (video), published 2026-12-03T04:15:47Z
- **Source URL:** https://www.youtube.com/watch?v=eXvgLNTB8V0
- **Claim quote (stored):** "PPI 最后一条是 演示账户那笔比特币多单离止损不到百分之一 止损别往下挪 第三级是让它直接做东西 先在设置的功能里 把跑代码和做文件那个开关打开 不开的话 后面这些小工具和表格都做不出来 然后跟它说 做一个仓位计算器 输入账户金额 这笔最多亏多少 进场价和止损价 算出该买多少 等一分钟左右 它就在旁边做出一个能直接用的小工具 Claude 里叫 Artifact 比如账户一万美元 这笔最多亏百分之一 也就是一百美元 进场一百 止损九十八 一股亏两块 买五十股 要算上手续费"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, exit).
- **Claim testability:** partly_testable — Missing: entry condition, target/exit..

## Rule detail

- **Asset:** BTC
- **Timeframe:** 1m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 做一个仓位计算器 输入账户金额 这笔最多亏多少 进场价和止损价 算出该买多少 等一分钟左右 这笔最多亏百分之一 也就是一百美元 进场一百 止损九十八 一股亏两块 买五十股 要算上手续费
- **Stop:** PPI 最后一条是 演示账户那笔比特币多单离止损不到百分之一 止损别往下挪 第三级是让它直接做东西 做一个仓位计算器 输入账户金额 这笔最多亏多少 进场价和止损价 算出该买多少 等一分钟左右
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** PPI 最后一条是 演示账户那笔比特币多单离止损不到百分之一 止损别往下挪 第三级是让它直接做东西 做一个仓位计算器 输入账户金额 这笔最多亏多少 进场价和止损价 算出该买多少 等一分钟左右
- **Costs:** mentioned in the claim text (the claim record stores a boolean only, not a cost amount)

- **Blocked:** Card incomplete: missing direction, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — target:** creator did not state a target.
- **Claim testability reason:** Missing: entry condition, target/exit.

## Data and links

- **Claim record:** [data/claims/speculation-lab/9fac73bddf5b9b84.json](../../data/claims/speculation-lab/9fac73bddf5b9b84.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
