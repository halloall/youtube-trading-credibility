# Rule card: 9df88bdbef683fd1 — 每天只赚几千美金的无名之辈Marco Acetony，用着价值100万美金的流动性陷阱策略，个人认为最顶最好的流动性交易策略！！核心要点：休眠流动性的高低点！！#价格行为 #日内交易 #高胜率策略

- **Rule (one line):** Missing direction — Asset: DIA; Timeframe: 5m; Entry: 并且突破了之前标记的高点 这时候应该触发了大多数散户的止损单 或者是突破进场单 但是突破后价格没能延续; Exit: 止损可以设置在这轮流动性临近的最高点 或者是刚被突破的高点上方 避免因为波动剧烈而被扫出场; Stop: 迅速回落到高点下方 这就是很明显的流动性扫单信号 市场可能在扫出高点上方的止损后 形成了陷阱
- **Channel:** 投机实验室 (Speculation Lab)
- **Creator:** 投机实验室 (Speculation Lab)
- **Source:** [每天只赚几千美金的无名之辈Marco Acetony，用着价值100万美金的流动性陷阱策略，个人认为最顶最好的流动性交易策略！！核心要点：休眠流动性的高低点！！#价格行为 #日内交易 #高胜率策略](https://www.youtube.com/watch?v=0365xQuG4ms) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=0365xQuG4ms
- **Claim quote (stored):** "这个高点就成为了一个关键的位置 等纽约时间开盘之后 打开五分钟图表观察形态 首先价格开始回升到了之前标记的高点附近 并且突破了之前标记的高点 这时候应该触发了大多数散户的止损单 或者是突破进场单 但是突破后价格没能延续 迅速回落到高点下方 这就是很明显的流动性扫单信号 市场可能在扫出高点上方的止损后 形成了陷阱 这就为我们做反转交易 提供了潜在机会 这时候就可以进入交易 在价格突破高点后 到到拒绝并回落到刚刚突破的 摆动高点下方的时候 立即进场作空 一定耐心等待 在关键高点上方的流动性清扫 并形成陷阱后才执行入场"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** DIA
- **Timeframe:** 5m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 并且突破了之前标记的高点 这时候应该触发了大多数散户的止损单 或者是突破进场单 但是突破后价格没能延续
- **Stop:** 迅速回落到高点下方 这就是很明显的流动性扫单信号 市场可能在扫出高点上方的止损后 形成了陷阱
- **Target:** 指引设置在被尊重过且推动过价格的低点附近 或者是真正的流动性目标位置 内部或外部的流动性都可以
- **Exit:** 止损可以设置在这轮流动性临近的最高点 或者是刚被突破的高点上方 避免因为波动剧烈而被扫出场
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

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
- **Context-filled fields in the claim record:** entry_condition, target, exit, asset, timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), entry_rule (context), exit_rule (context), target_rule (context), timeframe (context).
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/9df88bdbef683fd1.json](../../data/claims/speculation-lab/9df88bdbef683fd1.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
