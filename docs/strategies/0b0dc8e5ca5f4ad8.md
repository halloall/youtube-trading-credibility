# Rule card: 0b0dc8e5ca5f4ad8 — 必看！！顶级订单流交易员Fabio Valentino，今年最火的剥头皮交易模型全公开，他一年盈利500%的超精准交易策略！！！#Fabio Valentino #订单流策略 #高胜率策略

- **Rule (one line):** Missing timeframe, exit — Asset: EURUSD; Side: neutral; Entry: 第二步是识别入场结构 不能在价格第一次触及 或突破盘整边界的时候入场 我们要等一个特定的突破失败结构 这个波段的成交量分布图 第三步是入场 当价格回到低成交量节点的位置 我们可以观察是否有与回归方向一致的主动订单; Stop: 这是有大资金在推动价格回归的痕迹 止损还是设置在主动大单的后方 并加上一些小的缓冲空间 每笔交易的风险同样不能超过账户资金的0.5%
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [必看！！顶级订单流交易员Fabio Valentino，今年最火的剥头皮交易模型全公开，他一年盈利500%的超精准交易策略！！！#Fabio Valentino #订单流策略 #高胜率策略](https://www.youtube.com/watch?v=h4XTEKaqp_s) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=h4XTEKaqp_s
- **Claim quote (stored):** "也就是震荡行情适用的均值回归策略 他就适用于伦敦时段这种波动受限的时段 或波动较小的市场 进入策略的第一步 是识别市场是否正在盘整 标记出一个清晰的盘整区间 然后用成交量分布图覆盖这个区间 这就可以界定出明确的盘整区和控制点POC 第二步是识别入场结构 不能在价格第一次触及 或突破盘整边界的时候入场 我们要等一个特定的突破失败结构 也就是价格要先突破盘整区失败 突破未能延续表示动能不强 我们可以再标记出这个突破的发起点 到突破顶点 这个波段的成交量分布图 第三步是入场 当价格回到低成交量节点的位置 我们可以观察是否有与回归方向一致的主动订单"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe, exit).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** EURUSD
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** neutral
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 第二步是识别入场结构 不能在价格第一次触及 或突破盘整边界的时候入场 我们要等一个特定的突破失败结构 这个波段的成交量分布图 第三步是入场 当价格回到低成交量节点的位置 我们可以观察是否有与回归方向一致的主动订单
- **Stop:** 这是有大资金在推动价格回归的痕迹 止损还是设置在主动大单的后方 并加上一些小的缓冲空间 每笔交易的风险同样不能超过账户资金的0.5%
- **Target:** 止盈可以在当前盘整区间的控制点POC位置 因为POC是交易量最密集的位置 所以均值回归到这里的概率最高
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout / volume
- **Regime (claim record):** 震荡

- **Blocked:** Card incomplete: missing timeframe, exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe, exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe, exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, target, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/0b0dc8e5ca5f4ad8.json](../../data/claims/speculation-lab/0b0dc8e5ca5f4ad8.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
