# Rule card: fc5fc3c99effee5d — 我做破位交易的完整清單

- **Rule (one line):** Missing asset, exit, stop — Timeframe: 4h; Side: both; Entry: 所以有两个條件 RSI第一判斷回调的條件 回调的动能不會太强 如果我们做多的話 它不可以低過50
- **Channel:** 交易倫 - AT
- **Creator:** 交易倫 - AT
- **Source:** [我做破位交易的完整清單](https://www.youtube.com/watch?v=fTRv2HhTJUk) (video), published 2026-02-13T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=fTRv2HhTJUk
- **Claim quote (stored):** "所以当他突破的时候 其实我很希望可以看到他很靠近70的这个位置 70或者是超过70的这个位置 就是告诉我们这是超买的现象 這就告訴我們很多人在市場正在做多 所以做多的動能非常的強 之後我們就可以入場了 所以有兩個條件 RSI第一判斷回調的條件 回調的動能不會太強 如果我們做多的話 它不可以低過50 如果我們要做空的話 可以但是RSI回調的時候 不可以超過50 超過50我們可能會篩選掉 然後第二破位的時候 我希望可以看到它是很靠近30 如果我要做空的話 或者是很靠近70 或者是超過如果要做多的話"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, exit, stop).
- **Claim testability:** partly_testable — Policy own_position: personal position update or stated plan for the creator's own position; not a repeatable rule..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** 4h
- **Side:** both
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 所以有两个條件 RSI第一判斷回调的條件 回调的动能不會太强 如果我们做多的話 它不可以低過50
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** missing — creator did not state a target.
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi / breakout / pullback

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

- **Claim record:** [data/claims/luntrading/fc5fc3c99effee5d.json](../../data/claims/luntrading/fc5fc3c99effee5d.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
