# Rule card: 7ccf4dae6e09b96e — 揭秘“双RSI顺势战法”：别再用默认参数，利用40/60分界线判断趋势，告别假信号，精准捕捉单边行情｜顺大逆小+回调入场建立完整的交易系统

- **Rule (one line):** Missing asset, timeframe, stop — Side: long; Entry: 可能会出现回调 是卖出的信号 当RSI低于30为超卖区域 也就是说价格过低 可能会反弹 是买入的信号; Exit: 可能会出现回调 是卖出的信号 当RSI低于30为超卖区域 也就是说价格过低 可能会反弹 是买入的信号
- **Channel:** 赛博泰
- **Creator:** 赛博泰
- **Source:** [揭秘“双RSI顺势战法”：别再用默认参数，利用40/60分界线判断趋势，告别假信号，精准捕捉单边行情｜顺大逆小+回调入场建立完整的交易系统](https://www.youtube.com/watch?v=3Kooa9SlKz0) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=3Kooa9SlKz0
- **Claim quote (stored):** "它的数值在0-100之间波动 反映市场短期内强弱的状态 要真正理解并用好RSI 必须掌握一个核心概念周期 默认情况下 RSI的计算周期是14 也就是基于过去14根K线的价格变化 来评估当前的动能 这个参数是可以调整的 不同的设置会显著影响RSI表现特性 如果我们把周期调小 比如设为7 那么RSI会变得非常灵敏 就算价格出现小幅波动 RSI也会快速反应 导致频繁出现假信号 相反如果我们把周期调大 比如设置为21 RSI就会变得滞后 这样的大周期 只对较大的价格变动做出反馈 从而过滤掉许多假信号 更适合中长期的趋势跟踪"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (asset, timeframe, stop).
- **Claim testability:** not_testable — No asset and no timeframe named; cannot map the rule to market data..

## Rule detail

- **Asset:** missing — creator did not state an asset or ticker.
- **Timeframe:** missing — creator did not state a timeframe.
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 可能会出现回调 是卖出的信号 当RSI低于30为超卖区域 也就是说价格过低 可能会反弹 是买入的信号
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 可能会出现回调 是卖出的信号 当RSI低于30为超卖区域 也就是说价格过低 可能会反弹 是买入的信号
- **Exit:** 可能会出现回调 是卖出的信号 当RSI低于30为超卖区域 也就是说价格过低 可能会反弹 是买入的信号
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** rsi / trend
- **Regime (claim record):** 趋势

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

- **Claim record:** [data/claims/yitalks/7ccf4dae6e09b96e.json](../../data/claims/yitalks/7ccf4dae6e09b96e.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
