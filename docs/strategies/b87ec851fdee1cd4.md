# Rule card: b87ec851fdee1cd4 — 日內交易止盈策略｜ICT系列第九集

- **Rule (one line):** Missing exit, stop — Asset: GOLD; Timeframe: 1h; Side: short; Entry: OK 所以如果我们做空了 比如說我们在这边 在黄金獵殺时段的时候 加个有回號去 我们在这边做空
- **Channel:** 交易倫 - AT
- **Creator:** 交易倫 - AT
- **Source:** [日內交易止盈策略｜ICT系列第九集](https://www.youtube.com/watch?v=Q371XdV3apE) (video), published 2026-04-23T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=Q371XdV3apE
- **Claim quote (stored):** "從它的高度到前低度 OK 畫出來用Fibonacci的工具 我們用-1-2-2.5-4 那在這邊 01-1-2-2.5-4 OK 然後這一個就是我們的Standard Reviation標準差的位置 OK 所以如果我們做空了 比如說我們在這邊 在黃金獵殺時段的時候 加個有回號去 我們在這邊做空 那我們指引呢 可以選擇這一個 或者是 檢視最遠是檢視 ok 應該比最高也是那邊 當然 我的用法是 不是隨便去選一個號碼 選你喜歡的號碼 而是哪一個號碼最多共識 哪一個數字呢 最多解構 比如說昨日的高地位"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit, stop).
- **Claim testability:** partly_testable — Policy trade_case_study: historical trade example or anecdote; not a repeatable rule..

## Rule detail

- **Asset:** GOLD
- **Timeframe:** 1h
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** OK 所以如果我们做空了 比如說我们在这边 在黄金獵殺时段的时候 加个有回號去 我们在这边做空
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** fibonacci

- **Blocked:** Card incomplete: missing exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Policy trade_case_study: historical trade example or anecdote; not a repeatable rule.

## Data and links

- **Claim record:** [data/claims/luntrading/b87ec851fdee1cd4.json](../../data/claims/luntrading/b87ec851fdee1cd4.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
