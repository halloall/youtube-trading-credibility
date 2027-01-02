# Rule card: 4dbb8048da0dcad7 — 日內交易如何突破盲點 ｜ 不用去猜

- **Rule (one line):** Missing asset, entry, stop — Timeframe: 4h; Side: long; Exit: 然后去找做多到这边出场 OK 至于我们要在哪里等到回调呢 因为一小时已经收盘了 收盘了吗 看一下
- **Channel:** 交易倫 - AT
- **Creator:** 交易倫 - AT
- **Source:** [日內交易如何突破盲點 ｜ 不用去猜](https://www.youtube.com/watch?v=B7rumsOw6_U) (video), published 2026-05-28T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=B7rumsOw6_U
- **Claim quote (stored):** "其實orderblow也可以 這邊all the block可能是價格想要去的位置 那我就先畫這個出來好了 ok 那這邊是剛剛好all the block的一半 所以如果我們可以做多的話 上面就可以做我們的指引 然後在4小時呢 目前你可以發現到是低位都越變越高 ok 所以價格只要繼續低位越變越高的話 然後突破了 那我們做多的偏向就來了 這個時候我還不用看五分鐘先 好突破了 1小時突破了 4小時也是紐式的K線 那OK 然後呢我要判斷是什麼?有動能嗎?"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, entry, stop).
- **Claim testability:** partly_testable — Missing: entry condition, stop/invalidation..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 4h
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** missing — creator did not state an entry rule.
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 然后去找做多到这边出场 OK 至于我们要在哪里等到回调呢 因为一小时已经收盘了 收盘了吗 看一下
- **Exit:** 然后去找做多到这边出场 OK 至于我们要在哪里等到回调呢 因为一小时已经收盘了 收盘了吗 看一下
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** Card incomplete: missing asset, entry, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, entry, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, entry, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — entry:** creator did not state an entry rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit. The generator used the stored record as-is and added no other values.
- **Claim field sources:** exit_rule (context).
- **Claim testability reason:** Missing: entry condition, stop/invalidation.

## Data and links

- **Claim record:** [data/claims/luntrading/4dbb8048da0dcad7.json](../../data/claims/luntrading/4dbb8048da0dcad7.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
