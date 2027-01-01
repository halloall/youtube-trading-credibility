# Rule card: 8f3ea8d21dcbda29 — 真正有用的指标只有10个了，一次讲完！！半神MACD三背离这么用胜率100%，那么用就会亏钱，洛伦兹胜率72%，聪明钱盈亏比能到8倍多等等。。。几十期指标全部重新回测后，没用的已经全部下架！

- **Rule (one line):** Missing exit — Asset: BTC, NVDA; Timeframe: 1h; Side: long; Entry: 因为 ADX 不分涨跌 放在二十五的话 做多的信号里有四成多 其实是跌得猛把它推上去的 放到五十 就只剩一成多了 我们在一小时图上做 做多要三个条件同时满足 价格在四小时的两百均线上面 ADX; Stop: 也就是回调了一下 两条线一金叉 就在这根收盘进场 止损放在画面上那条止损线下面 止盈跟 Vegas 而且是绿的 上面出了三角或圆点 这根还是阳线 就收盘进场 止损放在线的下面 这条线会跟着价格往上挪
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source:** [真正有用的指标只有10个了，一次讲完！！半神MACD三背离这么用胜率100%，那么用就会亏钱，洛伦兹胜率72%，聪明钱盈亏比能到8倍多等等。。。几十期指标全部重新回测后，没用的已经全部下架！](https://www.youtube.com/watch?v=XGprSA41GNA) (video), published 2026-12-08T04:09:25Z
- **Source URL:** https://www.youtube.com/watch?v=XGprSA41GNA
- **Claim quote (stored):** "问题就出在没趋势的时候 也在做趋势单 第四个 ADX 就是看现在到底有没有趋势 它不管涨跌 数值越高单边走得越猛 发明它的人说二十五以上就算有趋势 我们的门槛定在五十 只做最猛的那一段 因为 ADX 不分涨跌 放在二十五的话 做多的信号里有四成多 其实是跌得猛把它推上去的 放到五十 就只剩一成多了 我们在一小时图上做 做多要三个条件同时满足 价格在四小时的两百均线上面 ADX 在五十以上 就是大方向向上 而且走得很猛 但这时候不追高 要等随机 RSI 掉到二十以下的超卖区"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (exit).
- **Claim testability:** testable — Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset..

## Rule detail

- **Asset:** BTC, NVDA
- **Timeframe:** 1h
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 因为 ADX 不分涨跌 放在二十五的话 做多的信号里有四成多 其实是跌得猛把它推上去的 放到五十 就只剩一成多了 我们在一小时图上做 做多要三个条件同时满足 价格在四小时的两百均线上面 ADX
- **Stop:** 也就是回调了一下 两条线一金叉 就在这根收盘进场 止损放在画面上那条止损线下面 止盈跟 Vegas 而且是绿的 上面出了三角或圆点 这根还是阳线 就收盘进场 止损放在线的下面 这条线会跟着价格往上挪
- **Target:** 也就是回调了一下 两条线一金叉 就在这根收盘进场 止损放在画面上那条止损线下面 止盈跟 Vegas
- **Exit:** missing — creator did not state an exit rule.
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi / moving_average / trend
- **Regime (claim record):** 趋势

- **Blocked:** Card incomplete: missing exit; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing exit; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing exit; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — exit:** creator did not state an exit rule.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** stop, target, target_or_exit, asset. The generator used the stored record as-is and added no other values.
- **Claim testability reason:** Names an explicit entry condition, stop/invalidation, target or exit, and a timeframe or asset.

## Data and links

- **Claim record:** [data/claims/speculation-lab/8f3ea8d21dcbda29.json](../../data/claims/speculation-lab/8f3ea8d21dcbda29.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
