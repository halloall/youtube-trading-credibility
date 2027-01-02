# Rule card: c1485caea0eca0fa — NQ伦敦盘交易复盘：我如何用ICT策略抓到800多点

- **Rule (one line):** Missing timeframe — Asset: NQ; Side: long; Entry: 在这里走掉 整体来看的话 现在结构出现了5分钟的看 然后我在OTE的位置 继续等待做多机会; Exit: 然后我还剩下最后一个MQ 但价格突破上方3月16号的UWOG以后 我在这里离场 这是我昨天在伦敦期间做的联比交易; Stop: 价格回调到这个F1G的时候 我会再去加仓 希望价格能够到达上方标位 我在这里继续加仓 直损仍然是下方的地点
- **Channel:** Laofeng Trading
- **Creator:** Laofeng Trading
- **Source:** [NQ伦敦盘交易复盘：我如何用ICT策略抓到800多点](https://www.youtube.com/watch?v=rGJJ2_TNenk) (video), published 2026-03-24T00:00:00Z
- **Source URL:** https://www.youtube.com/watch?v=rGJJ2_TNenk
- **Claim quote (stored):** "然后目标位第一目标位是上方高点 这是第一目标位 第二目标位是这里的高点 最终的目标位是上方压盘高点 这是我整体的入场 无损以及指引位 价格在这里经过一段时间的盘着 在这里价格突然爆炸 然后所有的目标位都在这一分钟内达到 然后我还剩下最后一个MQ 但价格突破上方3月16号的UWOG以后 我在这里离场 这是我昨天在伦敦期间做的联比交易 第一笔交易应该是1比3的盈亏比 第二笔交易获得了1比14的盈亏比 非常夸张的一笔交易 两分钟之内大概转了有700点 OK这是昨天的两笔交易与大家一起分享 欢迎大家加入我们的会员一起观看交易直播 谢谢大家拜拜"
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

- **Entry:** 在这里走掉 整体来看的话 现在结构出现了5分钟的看 然后我在OTE的位置 继续等待做多机会
- **Stop:** 价格回调到这个F1G的时候 我会再去加仓 希望价格能够到达上方标位 我在这里继续加仓 直损仍然是下方的地点
- **Target:** 然后我还剩下最后一个MQ 但价格突破上方3月16号的UWOG以后 我在这里离场 这是我昨天在伦敦期间做的联比交易
- **Exit:** 然后我还剩下最后一个MQ 但价格突破上方3月16号的UWOG以后 我在这里离场 这是我昨天在伦敦期间做的联比交易
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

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
- **Context-filled fields in the claim record:** entry_condition, stop. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (post_header), entry_rule (context), stop_rule (context).
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/laofeng-trading/c1485caea0eca0fa.json](../../data/claims/laofeng-trading/c1485caea0eca0fa.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
