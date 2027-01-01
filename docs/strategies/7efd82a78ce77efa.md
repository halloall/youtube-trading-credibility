# Rule card: 7efd82a78ce77efa — ICT ATM模型实战讲解：我如何等破位、回踩与确认

- **Rule (one line):** Missing asset, timeframe, direction, entry, exit, stop
- **Channel:** Laofeng Trading
- **Creator:** Laofeng Trading
- **Source:** [ICT ATM模型实战讲解：我如何等破位、回踩与确认](https://www.laofengtrading.com/archives/3071) (blog), published 2026-09-30T07:49:34Z
- **Source URL:** https://www.laofengtrading.com/archives/3071
- **Claim quote (stored):** "对照回测和实盘有没有执行成同一个模型 我对 ICT ATM 模型的结论 我把 ATM 用作一个先判断、后等待的流程：读高周期摆动 确认短期结构被反向突破 标记 Key High 或 Key Low 等价格回踩 再用低周期条件决定是否行动"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, direction, entry, exit, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout / pullback

- **Blocked:** Card incomplete: missing asset, timeframe, direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/laofeng-trading/7efd82a78ce77efa.json](../../data/claims/laofeng-trading/7efd82a78ce77efa.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
