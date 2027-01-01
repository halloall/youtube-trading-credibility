# Rule card: ddf088d5d78fadce — 加拿大短线交易员Scarface，每月收入20万美元的疤脸哥，从穷学生到开着100万美元的兰博基尼接妹妹，24岁的他靠着简单的突破回踩策略走向巅峰！#交易之神Tony #交易策略回测 #trader

- **Rule (one line):** Missing stop — Asset: TSLA; Timeframe: 15m; Side: long; Entry: 提供一个可重复的突破逻辑 对大限度的过滤开盘时段那些假信号 我们看一个日内做多的案例 首先是15分钟的高低区间已经收盘成型; Exit: 但前提是 行情也必须足够快 如果开始走的比较莫及 就要果断离场 比如特斯拉这个例子 先在盘前的15分钟
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [加拿大短线交易员Scarface，每月收入20万美元的疤脸哥，从穷学生到开着100万美元的兰博基尼接妹妹，24岁的他靠着简单的突破回踩策略走向巅峰！#交易之神Tony #交易策略回测 #trader](https://www.youtube.com/watch?v=g65HQKVmLcQ) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=g65HQKVmLcQ
- **Claim quote (stored):** "等第一根15分钟K线收盘 收盘后标注出高点和低点的区间 第二步是切换到5分钟图表 等一个5分钟的K线突破 K线实体收盘的突破才算有效突破 影线不算 第三步是切换到1分钟图 利用OneCandle入的规则去等待回彩与确认 这种方式可以为开盘后的高波动状态 提供一个可重复的突破逻辑 对大限度的过滤开盘时段那些假信号 我们看一个日内做多的案例 首先是15分钟的高低区间已经收盘成型"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation..

## Rule detail

- **Asset:** TSLA
- **Timeframe:** 15m
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 提供一个可重复的突破逻辑 对大限度的过滤开盘时段那些假信号 我们看一个日内做多的案例 首先是15分钟的高低区间已经收盘成型
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 目标要放到盈亏比2比1以上 还有一种情况 是开盘瞬间就有非常强动能的交易日 就是那种跳空或强趋势盘前的走势
- **Exit:** 但前提是 行情也必须足够快 如果开始走的比较莫及 就要果断离场 比如特斯拉这个例子 先在盘前的15分钟
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout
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
- **Context-filled fields in the claim record:** target, exit, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation.

## Data and links

- **Claim record:** [data/claims/speculation-lab/ddf088d5d78fadce.json](../../data/claims/speculation-lab/ddf088d5d78fadce.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
