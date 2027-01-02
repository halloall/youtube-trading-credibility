# Rule card: 5a4ed6d5e1a0aee4 — 我做破位交易的完整清單

- **Rule (one line):** Missing asset, direction, entry, exit, stop — Timeframe: 4h
- **Channel:** 交易倫 - AT
- **Creator:** 交易倫 - AT
- **Source:** [我做破位交易的完整清單](https://www.youtube.com/watch?v=fTRv2HhTJUk) (video), published 2026-02-13T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=fTRv2HhTJUk
- **Claim quote (stored):** "或者是1比3的盈虧筆都可以 然後你可以用在4小時 1小時還有15分鐘實況都OK的 我個人是比較喜歡4小時的圖表 因为4小时的图表的质量会比较高 所有讯号质量都会比较高 然后我们需要什么样的条件 我们需要用一个工具 叫做RSI RSI14周 我们的条件是什么呢 来 我分享给你 RSI其实有两个用处 第一个用处就是帮助我们确认 这个回调的动能并没有很强 怎样子确定它不是强动能呢 就是我们要它回调的时候 RSI是不可以跌超过50的 如果他跌超过50代表这个回调的动能太强了 我们不要 所以我们希望可以看到就是他可以回调 他回调的时候"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, direction, entry, exit, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation, target/exit..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 4h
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
- **Filters (claim record):** rsi / pullback

- **Blocked:** Card incomplete: missing asset, direction, entry, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, direction, entry, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, direction, entry, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — direction:** creator did not state a direction (long or short).
- **Missing — entry:** creator did not state an entry rule.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Missing: entry condition, stop/invalidation, target/exit.

## Data and links

- **Claim record:** [data/claims/luntrading/5a4ed6d5e1a0aee4.json](../../data/claims/luntrading/5a4ed6d5e1a0aee4.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
