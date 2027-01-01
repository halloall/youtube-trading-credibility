# Rule card: edb85efdefa895d2 — 9月23日-比特币高位出现小阴线意味着什么？回调与蓄力怎么区分？

- **Rule (one line):** Missing direction, exit, stop — Asset: BTC; Timeframe: 1h; Entry: 再去进场吧 比如说一小时的话
- **Channel:** 罗尼交易指南
- **Creator:** 罗尼交易指南
- **Source:** [9月23日-比特币高位出现小阴线意味着什么？回调与蓄力怎么区分？](https://www.youtube.com/watch?v=INZW8VnDtM4) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=INZW8VnDtM4
- **Claim quote (stored):** "没有的 找机会回调 再去进场吧 比如说一小时的话 一小时一太这里你可以花根去日线 看看有没有机会 小试图级别一太"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (direction, exit, stop).
- **Claim testability:** partly_testable — Missing: stop/invalidation..

## Rule detail

- **Asset:** BTC
- **Timeframe:** 1h
- **Side:** missing — creator did not state a direction (long or short).
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 再去进场吧 比如说一小时的话
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 4毫不留情面 对吧 那很明显啊 下一个目标就是资本前高 差不多在12书近了啊 12.2这样的一个位置
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback

- **Blocked:** Card incomplete: missing direction, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing direction, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing direction, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** target, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Missing: stop/invalidation.

## Data and links

- **Claim record:** [data/claims/luoni-trading-guide/edb85efdefa895d2.json](../../data/claims/luoni-trading-guide/edb85efdefa895d2.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
