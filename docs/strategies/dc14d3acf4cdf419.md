# Rule card: dc14d3acf4cdf419 — 让交易开挂的神器！内置30多个指标的超级指标综合体，自动识别背离，自动标记谐波，Tradingview有史以来功能最强大的指标，每个都是上万推荐！！#高胜率策略 #高级交易工具 #crypto

- **Rule (one line):** Missing asset, timeframe, direction, exit — Entry: 还有两组参数需要了解 首先是入场比率 安吹Ratio和直损比率 ZopRatio 这个比率是计算AD 比如当前这个斜波是AD的幅度大于CD 我们选中非波纳气 从左网右连接AD 可以看到设定的入场比率是0.1; Stop: 直损比率要小于入场比率 不止止止损在AD之外 正值则表示止损在AD之间 其次是Target1-4
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [让交易开挂的神器！内置30多个指标的超级指标综合体，自动识别背离，自动标记谐波，Tradingview有史以来功能最强大的指标，每个都是上万推荐！！#高胜率策略 #高级交易工具 #crypto](https://www.youtube.com/watch?v=jUr7qs2982E) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=jUr7qs2982E
- **Claim quote (stored):** "还有两组参数需要了解 首先是入场比率 安吹Ratio和直损比率 ZopRatio 这个比率是计算AD 或者CD的非波纳气回彻数值 如果AD的幅度大就计算AD的非波纳气回彻 如果CD幅度大就用CD计算 比如当前这个斜波是AD的幅度大于CD 我们选中非波纳气 从左网右连接AD 可以看到设定的入场比率是0.1 指标标记的入场位置 也就在AD的非波纳气0.1位置下方 有一个等待确认斜波是否形成的功能 它的作用是 如果价格没有从地点反弹到0.1位置 就不能确定斜波最后一个点"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, exit).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 还有两组参数需要了解 首先是入场比率 安吹Ratio和直损比率 ZopRatio 这个比率是计算AD 比如当前这个斜波是AD的幅度大于CD 我们选中非波纳气 从左网右连接AD 可以看到设定的入场比率是0.1
- **Stop:** 直损比率要小于入场比率 不止止止损在AD之外 正值则表示止损在AD之间 其次是Target1-4
- **Target:** 也就是入场后的4个分批指引目标 个人习惯把目标1设在AD或CD最大值的 斐波那气0.382位置 目标2设0.618 目标31
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

- **Blocked:** Card incomplete: missing asset, timeframe, direction, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, target, target_or_exit. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/speculation-lab/dc14d3acf4cdf419.json](../../data/claims/speculation-lab/dc14d3acf4cdf419.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
