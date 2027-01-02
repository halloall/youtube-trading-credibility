# Rule card: abf7f707aacca53c — NQ伦敦盘交易复盘：我如何用ICT策略抓到800多点

- **Rule (one line):** Missing timeframe — Asset: NQ; Side: long; Entry: EPR入场模型以后呢 我在5点40块是多多 这是我的入场位置 然后呢; Exit: 然后我还剩下最后一个MQ 但价格突破上方3月16号的UWOG以后 我在这里离场 这是我昨天在伦敦期间做的联比交易; Stop: 价格回调到这个F1G的时候 我会再去加仓 希望价格能够到达上方标位 我在这里继续加仓 直损仍然是下方的地点
- **Channel:** Laofeng Trading
- **Creator:** Laofeng Trading
- **Source:** [NQ伦敦盘交易复盘：我如何用ICT策略抓到800多点](https://www.youtube.com/watch?v=rGJJ2_TNenk) (video), published 2026-03-24T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=rGJJ2_TNenk
- **Claim quote (stored):** "那么这里的是我们重点想要关注的一个位置 现在切换了一分钟 等待价格回调 价格在上面经过长时间的盘证 然后呢下行 到了我们想要去做多的位置 那么这个时候呢 我在观察对的反应 当价格在这里出现了 EPR入场模型以后呢 我在5点40块是多多 这是我的入场位置 然后呢 直损呢 是下方低点 至于呢"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (timeframe).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** NQ
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** EPR入场模型以后呢 我在5点40块是多多 这是我的入场位置 然后呢
- **Stop:** 价格回调到这个F1G的时候 我会再去加仓 希望价格能够到达上方标位 我在这里继续加仓 直损仍然是下方的地点
- **Target:** 然后我还剩下最后一个MQ 但价格突破上方3月16号的UWOG以后 我在这里离场 这是我昨天在伦敦期间做的联比交易
- **Exit:** 然后我还剩下最后一个MQ 但价格突破上方3月16号的UWOG以后 我在这里离场 这是我昨天在伦敦期间做的联比交易
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** pullback

- **Blocked:** Card incomplete: missing timeframe; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing timeframe; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing timeframe; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — timeframe:** creator did not state a timeframe.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, exit. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), exit_rule (context), stop_rule (context).
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/laofeng-trading/abf7f707aacca53c.json](../../data/claims/laofeng-trading/abf7f707aacca53c.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
