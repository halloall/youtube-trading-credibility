# Rule card: cfcce2d1a4fa1b84 — 正确止损 做有纪律的交易员 市场会回报你 ICT交易策略 老冯交易

- **Rule (one line):** Missing stop — Asset: NQ; Timeframe: daily; Side: long; Entry: 在这里突破结构 拿掉下方NDOG这个位置以后 突破结构 我在OB的地方买入 然后在这个拉的低点去支撒; Exit: 在这里呢 在这个低点的价格突破这个低点以后 离场 这笔交易是获得了16个点 第二笔交易价格
- **Channel:** Laofeng Trading
- **Creator:** Laofeng Trading
- **Source:** [正确止损 做有纪律的交易员 市场会回报你 ICT交易策略 老冯交易](https://www.youtube.com/watch?v=-GdZrq4V7jY) (video), published date not recorded in stored metadata
- **Source URL:** https://www.youtube.com/watch?v=-GdZrq4V7jY
- **Claim quote (stored):** "第三笔交易 每次交易呢 都是一个nq 第一笔交易呢 我是在这个节目说话以后呢 从这里 BPR的位置入场去做多 在这里呢 在这个低点的价格突破这个低点以后 离场 这笔交易是获得了16个点 第二笔交易价格 在这里突破结构 拿掉下方NDOG这个位置以后 突破结构 我在OB的地方买入 然后在这个拉的低点去支撒 这笔交易也是获得了只有四个点的收益 最后还进行了一个第三笔交易 在这盘证以后呢 我在这里吃损以后呢 来到阿达夏坊流动系 然后再次形成节目 包括我在FG的位置买入 然后这笔交易拿的时间比较长一些"
- **Status:** missing a field — no backtest spec written.
- **Card fields:** missing a field (stop).
- **Claim testability:** partly_testable — Policy trade_case_study: historical trade example or anecdote; not a repeatable rule..

## Rule detail

- **Asset:** NQ
- **Timeframe:** daily
- **Side:** long
- **Venue:** missing — creator did not state a venue.
- **Entry timing:** missing — creator did not state entry timing.
- **Rule source:** quoted

- **Entry:** 在这里突破结构 拿掉下方NDOG这个位置以后 突破结构 我在OB的地方买入 然后在这个拉的低点去支撒
- **Stop:** missing — creator did not state a stop or invalidation level.
- **Target:** 在这里呢 在这个低点的价格突破这个低点以后 离场 这笔交易是获得了16个点 第二笔交易价格
- **Exit:** 在这里呢 在这个低点的价格突破这个低点以后 离场 这笔交易是获得了16个点 第二笔交易价格
- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.
- **Filters (claim record):** breakout

- **Blocked:** Card incomplete: missing stop; the creator did not state these values, so no value was guessed and the card stays out of backtests.

## Costs and results

- **Costs at 5 bp per side (headline):** not yet run — incomplete card — missing stop; no value was guessed.
- **Costs at 2 bp per side (optimistic):** not yet run — incomplete card — missing stop; no value was guessed.
- **Status:** missing a field — no backtest spec written.

## Ambiguity

- **No default was chosen:** every value in this card comes from the claim record; the generator did not guess a period, threshold, direction, ticker, venue or default.
- **Missing — stop:** creator did not state a stop or invalidation level.
- **Missing — size:** creator did not state position size or risk per trade.
- **Missing — costs:** creator did not state costs.
- **Context-filled fields in the claim record:** exit, asset. The generator used the stored record as-is and added no other values.
- **Claim field sources:** assets (context), exit_rule (context), timeframe (stored_text).
- **Claim testability reason:** Policy trade_case_study: historical trade example or anecdote; not a repeatable rule.

## Data and links

- **Claim record:** [data/claims/laofeng-trading/cfcce2d1a4fa1b84.json](../../data/claims/laofeng-trading/cfcce2d1a4fa1b84.json)
- **Spec:** not written — no backtest spec exists for this claim.
- **Result:** not yet run — no stored backtest result.
