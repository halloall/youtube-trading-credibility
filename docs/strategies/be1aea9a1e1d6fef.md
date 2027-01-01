# Rule card: be1aea9a1e1d6fef — 180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！

- **Rule (one line):** Short QQQ 5m: Entry: 买方推不上去 K线翻阴他就做空 止损放在买方失败的高点上面 价格跌到两万七千八百八十附近卡住 / 他移动止损出场赚了七十多点 接着价格跌破亚洲盘低点 下一根k线往上反抽有大买单成交 价格还是推不上去k线再翻阴他又做空 Plain default 20-bar breakout lookback when the claim gives no number.; Stop: 买方推不上去 K线翻阴他就做空 止损放在买方失败的高点上面 价格跌到两万七千八百八十附近卡住 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).; Target: 目标直接定在看跌期权强 开盘不到二十分钟 价格就跌到了两万七千六百五十八 两笔加起来赚了一百五十点左右 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.; Exit: closed by the stop or target
- **Channel:** 投机实验室
- **Creator:** 投机实验室
- **Source URL:** https://www.youtube.com/watch?v=fklnLclljFQ
- **Status:** done — stored backtest result at 5 bp and 2 bp per side.
- **Card fields:** complete.
- **Source:** [180多万人围观的Chris Creamer订单流策略，连胜31天真无敌！26岁拿下罗宾斯日内交易赛冠军的含金量！！！](https://www.youtube.com/watch?v=fklnLclljFQ) (video), published 2026-09-30
- **Claim quote (stored):** "再看空单七月二十八日 纳指已经连着跌了好几天 价值区一天比一天低 开盘前价格在零伽马线两万八千一百四十下面是负伽马 看跌期权强在两万七千六百九十 开盘前的五分钟 价格已经往下砸了一段 九点半开盘第一根k线先反弹到两万七千九百九十二 买方推不上去 K线翻阴他就做空 止损放在买方失败的高点上面 价格跌到两万七千八百八十附近卡住 他移动止损出场赚了七十多点 接着价格跌破亚洲盘低点 下一根k线往上反抽有大买单成交 价格还是推不上去k线再翻阴他又做空 目标直接定在看跌期权强 开盘不到二十分钟 价格就跌到了两万七千六百五十八 两笔加起来赚了一百五十点左右"

## Rule detail

- **Asset:** QQQ
- **Timeframe:** 5m
- **Side:** short
- **Venue:** nasdaq_intraday
- **Entry timing:** next_open
- **Rule source:** mixed

- **Entry:**
  - `price_action` (pattern=close_beyond_range) — basis: 买方推不上去 K线翻阴他就做空 止损放在买方失败的高点上面 价格跌到两万七千八百八十附近卡住
  - `breakout` (level=low, lookback=20) — basis: 他移动止损出场赚了七十多点 接着价格跌破亚洲盘低点 下一根k线往上反抽有大买单成交 价格还是推不上去k线再翻阴他又做空 Plain default 20-bar breakout lookback when the claim gives no number.
- **Stop:** `signal_bar_extreme` — basis: 买方推不上去 K线翻阴他就做空 止损放在买方失败的高点上面 价格跌到两万七千八百八十附近卡住 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- **Target:** `r_ladder` (breakeven_after_first=false, legs=[{"fraction": 1.0, "r_multiple": 2.0}]) — basis: 目标直接定在看跌期权强 开盘不到二十分钟 价格就跌到了两万七千六百五十八 两笔加起来赚了一百五十点左右 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.
- **Exit:** none — closed by the stop or target.

## Costs and results

- **Costs at 5 bp per side (headline):** 5 bp commission/fee per side + 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Costs at 2 bp per side (optimistic):** 2 bp commission/fee per side + the same 1.0 tick(s) of 0.01 adverse slippage per fill.
- **Sizing:** fixed_risk, 1.0% equity risk per trade, notional cap 1.0.

| Cost (fee per side) | Trades | Profit factor | Average return per trade | Total return | Max drawdown | Legacy random percentile | Matched-exit percentile (scored) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 bp (headline) | 646 | 0.49 | -11.53% | -52.85% | 52.85% | 28.5% | 4.0% |
| 2 bp (optimistic) | 646 | 0.70 | -5.54% | -30.54% | 31.15% | 28.5% | 5.0% |

- **Matched-exit control (scored: percentile vs random entries with the same exits):** random entries use this rule's own stop, target, trail and time/session exits; percentile 4.0% at 5 bp and 5.0% at 2 bp (legacy random-entry control, not scored: 28.5% at 5 bp, 28.5% at 2 bp).
- **Trade count:** 646 trades; profit factor 0.49 at 5 bp per side and 0.70 at 2 bp per side.
- **Average return:** -11.53% per trade at 5 bp per side (total return -52.85% at 5 bp, -30.54% at 2 bp).
- **Buy-and-hold comparison (same window):** total return 7.57%, max drawdown 20.21%, annualised 6.45%; strategy annualised -47.49% at 5 bp.

## Ambiguity

Unclear parts were settled with these documented plain defaults (recorded in the spec; no named constant in `src/backtest/defaults.py` applies):

- 他移动止损出场赚了七十多点 接着价格跌破亚洲盘低点 下一根k线往上反抽有大买单成交 价格还是推不上去k线再翻阴他又做空 Plain default 20-bar breakout lookback when the claim gives no number.
- 买方推不上去 K线翻阴他就做空 止损放在买方失败的高点上面 价格跌到两万七千八百八十附近卡住 Plain default: signal-bar extreme stop (the claim gives no exact executable numeric price level).
- 目标直接定在看跌期权强 开盘不到二十分钟 价格就跌到了两万七千六百五十八 两笔加起来赚了一百五十点左右 Plain default target: 2R because the claim gives a relative price level, not an executable fixed target.
- Stop uses a price-level rule; plain default signal-bar extreme used in basis.
- Target uses a relative price level; plain default 2R target used in basis.


Claim-record gaps (values the creator did not state; the stored spec records how the backtest handled them):

- **Size:** missing — creator did not state position size or risk per trade.
- **Costs:** missing — creator did not state costs.

## Data and links

- **Window:** 2025-10-28T13:30:00+00:00 .. 2026-12-28T21:00:00+00:00; bars used 22710.
- **Spec:** [specs/be1aea9a1e1d6fef.yaml](../../specs/be1aea9a1e1d6fef.yaml)
- **Machine-readable result:** [data/backtest/be1aea9a1e1d6fef.json](../../data/backtest/be1aea9a1e1d6fef.json)
