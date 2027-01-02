# Rule card: 6cfaa7badadffa98 — 马来西亚25岁交易员Mr. T，1000美元的小账户做到了100万美元，一年半翻了1000倍！！他只做黄金，胜率极高，他的SnR支撑阻力策略被我挖到了！！

- **Rule (one line):** Missing direction — Asset: GOLD; Timeframe: 1m; Entry: 看到价格真的掉头了再进场 这样止损可以放得最小 确认具体看什么 他只公开演示过一种 叫假突破 就是价格先冲过关键位 但没站住 很快又收了回来 就在收回来的地方进场 止损他早期是固定放二十到三十个点; Exit: 按他的算法 就是金价反着走两三美元 赚到三十个点就看前面最近的那个位 价格收不过去就平仓 收过去了就把止损挪到保本; Stop: 看到价格真的掉头了再进场 这样止损可以放得最小 确认具体看什么 他只公开演示过一种 叫假突破 就是价格先冲过关键位 但没站住 很快又收了回来 就在收回来的地方进场 止损他早期是固定放二十到三十个点
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [马来西亚25岁交易员Mr. T，1000美元的小账户做到了100万美元，一年半翻了1000倍！！他只做黄金，胜率极高，他的SnR支撑阻力策略被我挖到了！！](https://www.youtube.com/watch?v=PdK0L0h8Dek) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=PdK0L0h8Dek
- **Claim quote (stored):** "看到价格真的掉头了再进场 这样止损可以放得最小 确认具体看什么 他只公开演示过一种 叫假突破 就是价格先冲过关键位 但没站住 很快又收了回来 就在收回来的地方进场 止损他早期是固定放二十到三十个点 按他的算法 就是金价反着走两三美元 赚到三十个点就看前面最近的那个位 价格收不过去就平仓 收过去了就把止损挪到保本 接着拿 后来金价翻了一倍还多 波动大了很多 他就改成每一笔看着图来放止损 不再用固定的点数 再说仓位 他刚开始那种打法 在马来西亚叫翻账户 就是拿小账户冒大风险 短时间翻上好几倍 他自己也说这样很不健康"
- **Status:** blocked — existing spec does not run a backtest.
- **Card fields:** missing a field (direction).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** 1m
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 看到价格真的掉头了再进场 这样止损可以放得最小 确认具体看什么 他只公开演示过一种 叫假突破 就是价格先冲过关键位 但没站住 很快又收了回来 就在收回来的地方进场 止损他早期是固定放二十到三十个点
- **Stop:** 看到价格真的掉头了再进场 这样止损可以放得最小 确认具体看什么 他只公开演示过一种 叫假突破 就是价格先冲过关键位 但没站住 很快又收了回来 就在收回来的地方进场 止损他早期是固定放二十到三十个点
- **Target:** 手数就越小 因为不是每一笔单子都能走到预想的止盈位 所以不能死等 这一份赚了一半 也就是两百五十美元 正好是止损的两倍半 就先止盈一部分 剩下的让它接着跑 等这一份翻了倍 就把钱并回大账户 再拿新的一份出来做
- **Exit:** 按他的算法 就是金价反着走两三美元 赚到三十个点就看前面最近的那个位 价格收不过去就平仓 收过去了就把止损挪到保本
- **Size:** 再说仓位 他刚开始那种打法 在马来西亚叫翻账户 就是拿小账户冒大风险 短时间翻上好几倍 他自己也说这样很不健康
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** 2027-01-02: GLD 1m is only partly stored (Yahoo 7d: 1,366 rows, 2026-12-24..2026-12-30); full GLD 1m is not free (syncster raw 1m is license 'other') and the engine spec grid supports 5m/15m/1h/4h/1d, not 1m.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — the existing spec is blocked.
- **Costs at 2 bp per side (optimistic):** not yet run — the existing spec is blocked.
- **Status:** blocked — 2027-01-02: GLD 1m is only partly stored (Yahoo 7d: 1,366 rows, 2026-12-24..2026-12-30); full GLD 1m is not free (syncster raw 1m is license 'other') and the engine spec grid supports 5m/15m/1h/4h/1d, not 1m.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, target_or_exit, timeframe. The generator used the stored record as-is and added no other values.
- **Existing spec blocked reason:** 2027-01-02: GLD 1m is only partly stored (Yahoo 7d: 1,366 rows, 2026-12-24..2026-12-30); full GLD 1m is not free (syncster raw 1m is license 'other') and the engine spec grid supports 5m/15m/1h/4h/1d, not 1m.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/6cfaa7badadffa98.json](../../data/claims/speculation-lab/6cfaa7badadffa98.json)
- **Spec:** [specs/6cfaa7badadffa98.yaml](../../specs/6cfaa7badadffa98.yaml) (status: blocked)
- **Result:** not yet run — no stored backtest result.
