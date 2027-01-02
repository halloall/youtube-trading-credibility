# Rule card: a3beb19f2ac8dd27 — 《ICT交易完整系列#5》 完整的入場模型 ｜ ICT Entry Model

- **Rule (one line):** Missing asset, exit, stop — Timeframe: 5m; Side: short; Entry: of block是我会等的 然后价格碰到了之后 直接做空 时数点离开 指引点要放哪裡呢 你可以放去左日的第一位
- **Channel:** 交易倫 - AT
- **Creator:** 交易倫 - AT
- **Source:** [《ICT交易完整系列#5》 完整的入場模型 ｜ ICT Entry Model](https://www.youtube.com/watch?v=7dDW8tF1cZo) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=7dDW8tF1cZo
- **Claim quote (stored):** "我们去可能5分钟 你就会看得比较清楚 找出来一下 来我来找一下 在这里 然后你会发现到 我会把整个比如说这个是整个突破的方向 那这个就是我们的out of block 然后呢 这边fvg其实我觉得还好 都没有很漂亮 那这个out of block是我会等的 然后价格碰到了之后 直接做空 时数点离开 指引點要放哪裡呢 你可以放去左日的第一位 就是在這裡 然後價格碰到了 1比7的盈虧比 當天鏡就是馬來西亞時間大概是 傍晚5點 然後大概是12點 凌晨12點就出場了 1比7的盈虧比 太不錯吧 所以你看一個簡單的模型 但是只要你等 它的每一個交易條件"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Policy own_position: personal position update or stated plan for the creator's own position; not a repeatable rule..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 5m
- **Side:** short
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** of block是我会等的 然后价格碰到了之后 直接做空 时数点离开 指引点要放哪裡呢 你可以放去左日的第一位
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** Card incomplete: missing asset, exit, stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing asset, exit, stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — asset:** creator did not state an asset or ticker.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — target:** creator did not state a target.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** timeframe. The generator used the stored record as-is and added no other values.
- **Claim field sources:** timeframe (context).
- **Claim testability reason:** Policy own_position: personal position update or stated plan for the creator's own position; not a repeatable rule.

## Data and links

- **Claim record:** [data/claims/luntrading/a3beb19f2ac8dd27.json](../../data/claims/luntrading/a3beb19f2ac8dd27.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
