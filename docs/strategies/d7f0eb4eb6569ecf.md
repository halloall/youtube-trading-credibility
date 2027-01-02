# Rule card: d7f0eb4eb6569ecf — 我做破位交易的完整清單

- **Rule (one line):** Missing asset, timeframe, stop — Side: short; Entry: 我們知道我們要做多了 然後呢價格回調 回調的時候是沒有低過50的 所以ok 然後他再次突破的時候呢; Exit: 然后影盔笔呢 抓一笔3就好 差一点碰到一笔3 差一点这种很靠近 通常我都会手动出场 如果跌下来
- **Channel:** 交易倫 - AT
- **Creator:** 交易倫 - AT
- **Source:** [我做破位交易的完整清單](https://www.youtube.com/watch?v=fTRv2HhTJUk) (video), published 2026-02-13T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=fTRv2HhTJUk
- **Claim quote (stored):** "然後這一邊也有 這邊也是破位了之後 下個回調 然後這個回調你可以發現到 它其實根本就沒有碰到50以上 然後叮醒出現了 然後它下跌的時候呢 跌到這一邊 靠近30了 所以其實我們也可以做空了 做空那直順點 你可以選兩個 要嘛你就離開入場K線 然後這樣子就被打掉了 要嘛你就離開結構不要安全一點 然後你可以抓1比2或是1比3 那如果抓一比3的話 這一筆交易很有可能會評價保護 或者是失敗 只損失敗 然後第二次在入場可以嗎 可以的 比如說這一筆失敗了之後 因為我在這邊入場 我只順點放在這邊 只損失敗 那我可不可以重新進歸一次呢"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 我們知道我們要做多了 然後呢價格回調 回調的時候是沒有低過50的 所以ok 然後他再次突破的時候呢
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 然后影盔笔呢 抓一笔3就好 差一点碰到一笔3 差一点这种很靠近 通常我都会手动出场 如果跌下来
- **Exit:** 然后影盔笔呢 抓一笔3就好 差一点碰到一笔3 差一点这种很靠近 通常我都会手动出场 如果跌下来
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback

- **Blocked:** Card incomplete: missing asset, timeframe, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, timeframe, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** entry_condition, exit. The generator used the stored record as-is and added no other values.
- **Claim field sources:** entry_rule (context), exit_rule (context).
- **Claim testability reason:** No asset and no timeframe named; cannot map the rule to market data.

## Data and links

- **Claim record:** [data/claims/luntrading/d7f0eb4eb6569ecf.json](../../data/claims/luntrading/d7f0eb4eb6569ecf.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
