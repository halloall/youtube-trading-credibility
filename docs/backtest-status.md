# Backtest status and blocked-spec reports (2026-12-29; owner-decisions update 2026-12-30)

## Owner decisions and rerun pass (2026-12-30): 217 specs = 85 done, 2 no signal, 130 blocked; site 116 pages

`data/backtest/summary.json`: **217 specs** = **85 done**, **2 no signal**, **130 blocked** (112 rule, 9 indicator, 3 both, 6 data), **0 not run**. Multiple-testing attempts N = **85**. All five owner decisions are applied (details in `docs/data-quality.md`, `docs/data-gaps.md`, `docs/data.md`): (1) 838 remaining intraday equity bars / 1,070 minutes accepted as a limit (manifest `accepted_limits`, not an open flag); (2) close-only skip enforced in OHLC backtest blocks via `DEFAULT_OHLC_START = "2000-01-01"` with tests; (3) HUBB/NVR pre-split periods excluded in backtests via manifest per-symbol `start_date`/`split_date` (data kept); (4) daily BTC-USD rebuilt from Binance BTCUSDT 1d UTC from 2017-08-17 with Yahoo only before 2017-08-17 (overlap 0/3,421 days >1%, max 0.51%); (5) 19 specs rerun with `meta.rerun_reason`. No threshold, cap, cost or band rule changed; no paid spend.

### Rerun results (19 specs; 5 bp / 2 bp per side)

| Spec id | Channel | Asset / timeframe | Window change | Trades before -> after | Return 5 bp before -> after | Return 2 bp before -> after | Rerun reason (short) |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| `066299cf3dc5d91d` | Quantified Strategies | MLM / 1d | close-only skip; start 2000-01-03 | 1,560 -> 1,232 | -89.89% -> -79.93% | -80.18% -> -66.16% | Close-only OHLC skip |
| `1f8dcaf0f4b7d1c0` | PyQuant News | AAPL / 1d | close-only skip; start 2000-01-03 | 1,527 -> 819 | -100.00% -> -91.98% | -100.00% -> -89.35% | Close-only OHLC skip |
| `35f79339ad39c787` | PyQuant News | AAPL / 1d | close-only skip; start 2000-01-03 | 395 -> 242 | -61.36% -> +67.51% | -57.74% -> +80.74% | Close-only OHLC skip |
| `3ace55e26575b86a` | PyQuant News | AAPL / 1d | close-only skip; start 2000-01-03 | 28 -> 13 | +441.11% -> +466.04% | +445.07% -> +469.21% | Close-only OHLC skip; now <20 trades, not counted |
| `acac1e17008be39c` | Algomatic Trading Database | ES / 1d | close-only skip; start 2000-01-03 | 488 -> 362 | -72.17% -> -46.15% | -63.66% -> -34.21% | Close-only OHLC skip |
| `06844373f85010dc` | Quantified Strategies | SPY / 5m | 60 -> 2,762 sessions | 25 -> 1,225 | -2.87% -> -65.87% | -1.40% -> -29.01% | 5m SPY history filled 2016-2026 |
| `59e8a56be6858dfd` | Algomatic Trading Database | SPY / 1d (from 5m) | 60 -> 2,762 sessions | 2 -> 119 | -0.31% -> -6.62% | -0.24% -> -1.11% | 5m SPY history; now counted |
| `709048237771f867` | Quantified Strategies | SPY / 5m | 60 -> 2,762 sessions | 47 -> 2,360 | +2.08% -> -90.79% | +4.99% -> -62.26% | 5m SPY history filled |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY / 5m | 60 -> 2,762 sessions; was no_signal | 0 -> 11 | — -> +3.95% | — -> +4.63% | 5m SPY history; set ready, <20 trades |
| `36b0616e442cdbe1` | 投机实验室 | QQQ / 1d (from 5m) | source rows filled; was no_signal | 0 -> 2 | — -> +1.23% | — -> +1.35% | 5m QQQ history; set ready, <20 trades |
| `a705487a122f33fb` | 投机实验室 | QQQ / 1d (from 5m) | source rows filled; was no_signal | 0 -> 3 | — -> +0.37% | — -> +0.55% | 5m QQQ history; set ready, <20 trades |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | early-close bars removed | 362 -> 361 | -43.30% -> -42.89% | -29.63% -> -29.16% | 2 off-grid 18:00Z bars removed |
| `cab3112311184766` | 投机实验室 | QQQ / 5m | early-close bars removed | 603 -> 602 | -49.14% -> -48.63% | -27.04% -> -26.35% | 2 off-grid 18:00Z bars removed |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | 2 early-close bars removed | 131 -> 131 | -15.88% -> -15.89% | -9.13% -> -9.14% | Source rows/bars changed |
| `09596bba17a1f4d2` | The Rumers | IWM / 1h | fill + refresh | 470 -> 470 | -32.14% -> -33.00% | -11.05% -> -12.17% | IWM 1h bars changed |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | fill + refresh | 377 -> 377 | -36.67% -> -36.37% | -20.88% -> -20.51% | IWM 1h bars changed |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | fill + refresh | 377 -> 377 | -36.67% -> -36.37% | -20.88% -> -20.51% | IWM 1h bars changed (duplicate) |
| `ce2bc9c136c8978f` | The Rumers | IWM / 1h | fill + refresh | 145 -> 147 | -13.74% -> -15.17% | -6.27% -> -7.71% | IWM 1h bars changed |
| `d214beb0af74c2c3` | The Rumers | IWM / 1h | fill + refresh | 470 -> 470 | -32.14% -> -33.00% | -11.05% -> -12.17% | IWM 1h bars changed (duplicate) |

### Scorecards at both cost levels (rules and thresholds unchanged)

| Channel | Tested claims | Trades | Score 5 bp | Band 5 bp | Score 2 bp | Band 2 bp | Change |
| --- | ---: | ---: | ---: | --- | ---: | --- | --- |
| Quantified Strategies | 32 | 23,186 | 2.11 | black | 9.90 | black | was 3.35/10.71, 20,001 trades |
| PyQuant News | 6 | 2,639 | 27.65 | black | 31.22 | black | was 31.23/33.69, 7 claims, 3,528 trades |
| Algomatic Trading Database | 4 | 1,288 | 17.39 | black | 25.44 | black | was 13.31/19.78, 3 claims, 1,295 trades |
| The Algorithmic Advantage | 1 | 196 | 58.13 | gray | 60.56 | gray | unchanged |
| The Rumers | 5 | 1,486 | 11.39 | black | 20.00 | black | was 11.50/20.11 |
| 罗尼交易指南 | 3 | 2,353 | 6.95 | black | 9.17 | black | unchanged |
| 投机实验室 | 20 | 25,738 | 0.00 | black | 0.00 | black | was 2.21/5.07; duplicate penalty 10 -> 20 cap |
| HangukQuant Research | 0 | 0 | — | gray | — | gray | unchanged |
| The Inner Circle Trader | 0 | 0 | — | gray | — | gray | unchanged |

Scorecards and site rebuilt (116 pages, 25 channels, 71 tested claims, 56,886 trades, 85 tested-rule rows, 89 rule cards); forward bands rebuilt byte-identical (unchanged). The 3 newly ready specs are below 20 trades, so counted-claim totals change only via `59e8a56be6858dfd` entering and `3ace55e26575b86a` leaving; multiple-testing N rises 82 -> 85. The two newly done duplicate extras (`36b0616e442cdbe1`, `a705487a122f33fb`) put 投机实验室 at the 20-point duplicate penalty cap. Deep validation: 0 hard failures, 628 warnings; full pytest and `scripts/validate.py --samples` passed.

## Discovery five promotion pass (2026-12-30): five channels promoted, 0 complete clusters, 0 new specs

Five discovery picks were added to tracking: 已泰, Laofeng Trading, Financial Wisdom, Data Trader and 交易倫 - AT. The free first pass stored 3 whisper transcripts and produced 26 claims (0 testable), so these five channels have **0 complete clusters and 0 new specs**; existing spec results were not rerun. Summary on merged main **217 specs = 85 done, 2 no signal, 130 blocked, 0 not run** and 395 clusters. Forward scoring rebuilt 1,398 calls across 11 channels (Laofeng 1 call); site rebuilt 30 channels / 121 pages / 71 tested claims / 56,886 trades / 85 tested-rule rows / 89 rule cards; all five new channels show as gray with no tested rule yet.

## Credible queue finish and blocked-spec pass (2026-12-30): 4 blocked specs unblocked, 2 QS waiting clusters built; 188 specs = 82 done, 5 no signal, 101 blocked

`data/backtest/summary.json`: **188 specs** = **82 done**, **5 no signal**, **101 blocked**, **0 not run**. Multiple-testing attempts N = **82** (scorecards compute N from done specs with a random-control percentile; `68d47ced40806c08` is a duplicate of `02ed90d7d29b6c2f` and is **not counted** in QS tested claims). Blocked totals: **89 rule**, **8 indicator**, **3 both**, **1 data-only**. No scoring threshold, band rule, 8-rule black-channel cap, cost assumption or dedup window changed; no claim schema change, so no re-extract or re-cluster was needed (clusters remain **394** on **811 testable claims**). No paid/API spend; `data/youtube`, `data/blog`, `src/youtube`, `src/blog` untouched.

### Small blocks and honest unblocks

- Added exit block **`next_open_exit`** (sell at the next bar open) and exit block **`same_bar_close_exit`** (sell at the entry session close), plus calendar entry rule **`day_before_nth_weekday`** (signal on the prior trading bar so a next-open entry lands on the stated weekday open). Named timing constants in `src/backtest/defaults.py`: `NEXT_OPEN_EXIT_DELAY_BARS = 1`, `SAME_BAR_EXIT_OFFSET_BARS = 0`, `CALENDAR_SIGNAL_ONE_BAR_BEFORE = 1`, `PLAIN_MOVING_AVERAGE_TYPE = "sma"`. Documented in `docs/backtest-methods.md`; unit tests in `tests/test_backtest_extra_blocks.py` (passed).

- **35303c03c0d6376b** (QS SPY daily): reused existing `price_vs_ma` entry and `ema_exit` with the stated 200-day moving average (plain moving average -> documented SMA default), no guessed threshold. Unblocked because the quote states price above/below the 200-day MA.

- **a3b91fc14c0c9bbe** (QS GOLD daily -> stored GLD): `always` close entry + new `next_open_exit`; creator states buy the close and sell the next open; GOLD maps to the stored GLD daily series as in existing convention.

- **930afb32a1e0d7f1** (QS GLD daily): `always` open entry + new `same_bar_close_exit`; creator states buy the open and sell the close.

- **d0fecb79ec7e47f5** (QS QQQ daily): new `day_before_nth_weekday` signal (third Friday, month any) + entry at next open + `same_bar_close_exit`; quote names QQQ and the third-Friday open-to-close short. Effective asset now QQQ (was wrongly TLT from list context).

- **68d47ced40806c08** (QS IWM daily, last waiting cluster): calendar parser extended for “first trading day after June 23” and exit “first trading day in July”; generated and ran; it is the same test as `02ed90d7d29b6c2f` and is flagged duplicate (not counted).

- **9ba4ba09b0d19c74** (QS QQQ daily, last waiting cluster): built and stays **blocked** because it needs licensed Nasdaq-100 index-inclusion data (additions calendar with source per row and added/delisted constituent daily bars; article uses Norgate; QQQ is not the added stock).


### New ready specs and results at 5 bp / 2 bp per side

| Spec id | Channel | Asset / timeframe | Side | Rule | Trades | Win 5 bp | PF 5 bp | Return 5 bp | DD 5 bp | Random pctl | IS / OOS 5 bp | Return 2 bp | PF 2 bp |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `35303c03c0d6376b` | Quantified Strategies | SPY / 1d | long | Buy above 200-day MA; exit below 200-day MA | 142 | 17.61% | 2.613 | +292.16% | 22.41% | 45.5% | +141.52% / +74.78% | +318.78% | 2.811 |
| `a3b91fc14c0c9bbe` | Quantified Strategies | GLD / 1d | long | Buy close; sell next open (overnight) | 5,531 | 45.45% | 0.759 | -98.56% | 98.56% | 48.5% | -96.48% / -59.11% | -65.00% | 0.928 |
| `930afb32a1e0d7f1` | Quantified Strategies | GLD / 1d | long | Buy open; sell close (intraday) | 4,350 | 35.75% | 0.663 | -98.23% | 98.26% | 87.0% | -94.69% / -66.53% | -82.32% | 0.821 |
| `d0fecb79ec7e47f5` | Quantified Strategies | QQQ / 1d | short | Third-Friday open-to-close short | 251 | 45.02% | 1.300 | +20.32% | 6.87% | 99.5% | +2.53% / +17.35% | +35.42% | 1.555 |
| `68d47ced40806c08` | Quantified Strategies | IWM / 1d | long | Buy close first trading day after Jun 23; sell close first trading day in Jul (DUPLICATE of 02ed90d7d29b6c2f, not counted) | 27 | 14.81% | 0.687 | -5.40% | 7.53% | 33.0% | -3.40% / -2.07% | -3.96% | 0.755 |

`68d47ced40806c08` is flagged duplicate of `02ed90d7d29b6c2f` and excluded from tested claims; QS tested claims rose 28 -> **32** (4 new counted rules). Ready cards are in `docs/strategies/`.

### Scorecards at both cost levels (thresholds and band rules unchanged)

| Channel | Tested claims | Trades | Score 5 bp | Band 5 bp | Score 2 bp | Band 2 bp |
| --- | ---: | ---: | ---: | --- | ---: | --- |
| Quantified Strategies | 32 | 20,001 | 3.35 | black | 10.71 | black |
| PyQuant News | 7 | 3,528 | 31.23 | black | 33.69 | black |
| Algomatic Trading Database | 3 | 1,295 | 13.31 | black | 19.78 | black |
| The Algorithmic Advantage | 1 | 196 | 58.13 | gray | 60.56 | gray |
| The Rumers | 5 | 1,485 | 11.50 | black | 20.11 | black |
| HangukQuant Research | 0 | 0 | — | gray | — | gray |
| The Inner Circle Trader | 0 | 0 | — | gray | — | gray |
| 罗尼交易指南 | 3 | 2,353 | 6.95 | black | 9.17 | black |
| 投机实验室 | 20 | 25,739 | 2.21 | black | 5.07 | black |

QS score fell from 15.88/22.71 to 3.35/10.71 because the four new counted rules include two large negative rule sets; QS stays black at both cost levels. Site rebuilt: **116 pages**, 25 channels, **71 tested claims**, **54,597 trades**, 82 tested-rule rows, 89 rule cards. Forward bands rebuilt (9 channels); thresholds unchanged. Queue (`docs/test-priority.md`): **394 clusters**, 388 eligible, **209 waiting**, 176 covered, 3 black-band repeats held back, 6 incomplete. **Credible waiting = 0 for every credible channel** (Algomatic 0, Algorithmic Advantage 0, Inner Circle 0, PyQuant 0, Quantified Strategies 0, Rumers 0, Hanguk 0). Non-credible waiting: 罗尼交易指南 5, 投机实验室 204 (209 total).

### Blocked specs grouped by exact unmet need (101 specs)

| Group | Count |
| --- | ---: |
| Missing numeric threshold, period, stop, target or lookback | 29 |
| Missing executable entry, exit or setup rule | 24 |
| Missing asset, timeframe or direction | 21 |
| Licensed or complex data (index-inclusion, order-flow, GEX, value-area, missing history) | 10 |
| Indicator definition or context incomplete | 8 |
| Missing executable exit or target definition | 6 |
| Complex setup block or owner detail | 2 |
| Missing stored data series | 1 |

Per-spec exact missing item:

| Channel | Spec id | Asset / timeframe | Blocker | Exact missing item |
| --- | --- | --- | --- | --- |
| Algomatic Trading Database | `f6f28751b9f7c62d` | QQQ / 1d | rule | Exit says today’s close exceeds the high X days ago; X is a placeholder, not a number. |
| PyQuant News | `77c49dd516ddb9d9` | MSFT / 1d | rule | Article names a simple moving average crossover with reverse-cross exit, but does not state the short or long SMA periods in the text or code; choosing periods would guess. |
| PyQuant News | `99f40652e5f09068` | AAPL / 1d | rule | Long-term SMA period is not stated; the extracted quote stops at short_period 50. |
| Quantified Strategies | `070a4f933a35ffed` | SPY / 1d | rule | Quote says “RSI 9 is simply the best level” without stating the entry threshold or direction, or the lookback for the RSI(2) exit above 70. |
| Quantified Strategies | `0e1ebac63e564586` | ES / 1d | rule | Quote is a general discussion of gap fade/continuation data timing and begins “1. ES intraday gap-down reversal” without giving the entry, stop or exit rules. |
| Quantified Strategies | `12dbe5d5ce9a591c` | QQQ / 1d | rule | Quote summarizes four QQQ strategies without giving the entry, exit or calendar rules for any of them. |
| Quantified Strategies | `1964df721b64778a` | TLT / 1d | rule | Quote names a weak-Monday low-IBS weekday pullback and previous-high exit but gives no eligible weekday, IBS threshold, entry timing, or previous-high lookback. |
| Quantified Strategies | `1a738d761dc090f6` | SPY / 1d | rule | Quote names a SPY 20-day EMA study and then an SMA downward-cross study without SMA periods, direction of the SPY study, or which study the claim refers to. |
| Quantified Strategies | `34886288fa24e0e4` | SPY / 1d | rule | Rule uses a VIX breakout as a SPY signal and exits at 11:30; VIX daily and SPY intraday data are now stored, but the quote does not state the breakout threshold or window, so the entry is not executable. |
| Quantified Strategies | `368b44bc7323a92d` | QQQ / weekly | rule | Quote describes ranking stocks by distance to the 52-week high but gives no entry threshold, holding period, exit rule, or rebalance rule. |
| Quantified Strategies | `3752d7c70de0ed63` | SPY / 1d | rule | VIX breakout as a SPY short signal; the quote gives no breakout window or threshold, so the entry is not executable. VIX daily and SPY intraday data are now stored, but the stated 11:30 exit does not define the entry. |
| Quantified Strategies | `58ab545adf0dfe81` | SPY / 5m | rule | Quote only states that a 5-minute opening range defines the range and that scalp holds can be one minute; it gives no short entry, stop, target or exit rule. |
| Quantified Strategies | `7c1be617e41ab824` | SPY / 1d | rule | Quote names “SPY afternoon momentum with a distance-to-average filter” but the text moves straight to a different Bitcoin study and gives no entry, filter or exit rule for SPY. |
| Quantified Strategies | `8079c398e6e3c308` | SPY / 1d | rule | Excerpt only describes a SPY pullback after a new high in a list of price-action studies; it gives no numeric entry trigger, exit or N-day lookback. |
| Quantified Strategies | `82b09a70151586df` | BTC / 1d | rule | Bitcoin upper-band breakout excerpt gives no band period/width, no middle-average period and no exit rule; thresholds would be guessed. |
| Quantified Strategies | `992699b95352972a` | QQQ / 1d | rule | Quote lists three different QQQ short studies (RSI pullback with trend and volume filters, a Cutler RSI reversal, and a third-Friday calendar short) but gives no numeric RSI thresholds, trend/volume filter definitions, or calendar exit. The excerpt does not define one executable rule. |
| Quantified Strategies | `9ff1a89390a267ad` | GOLD / 1d | rule | Extracted sentence mixes two separate studies (buy an SMA cross downward and buy an SMA cross upward) with a fixed holding period but gives no SMA periods or holding-period length. |
| Quantified Strategies | `a007832cdf55d720` | SPY / 1d | rule | Entry needs a band defined earlier in the article ('that band you calculated'); the claim does not state the band formula or value. |
| Quantified Strategies | `aabf672662394194` | BTC-USD / 1d | rule | Quote names a Bitcoin upper-band breakout with middle-average exit but gives no band period/width, no middle-average period and no exit threshold; the excerpt does not define a complete rule for either side. |
| Quantified Strategies | `b20b3bed1dd401f8` | SPY / 1d | rule | Entry says 'buys weakness' with no numeric RSI threshold or executable entry condition. |
| Quantified Strategies | `d107a6244f95cd06` | BTC-USD / 1d | rule | Quote says the Bitcoin breakout buys strength near an upper price band but gives no band period, standard-deviation width, exit rule, or short-entry rule for the extracted both direction. |
| Quantified Strategies | `d66ee8fb44a53a92` | BTC-USD / 1d | rule | Quote describes the same Bitcoin breakout with no band parameters or short-entry rule; the extracted short direction has no executable sell trigger in the quote. |
| Quantified Strategies | `d984144ef4209d2f` | SPY / 1d | rule | Quote names a three-period RSI with next-open entry and a close-based recovery exit, but gives no oversold threshold and no recovery exit level. |
| Quantified Strategies | `f7b257ac02d48bb2` | BTC / 1d | rule | Modified Turtle study excerpt gives no breakout lookback, no long-average period and no exit rule; the cited figures are not rules. |
| The Rumers | `0d1e7f02ea4e3a74` | YM / 5m | rule | Quote describes a five-minute YM VWAP-extension trade with stop above the day's high and target at VWAP or 2:1, but gives no numeric VWAP-extension entry trigger and no entry timing; YM 5m data is now stored, so only the rule gap remains. |
| The Rumers | `6d2d37c2099ab0f1` | — / — | rule | Quote only gives a VWAP or 2:1 target and stop above the day’s high; it gives no asset, direction, entry trigger or timeframe. |
| The Rumers | `9d27f260b2d41899` | ES / — | rule | Quote gives RSI overbought at 70 near previous-high resistance but no RSI period, no numeric entry trigger, no stop distance and no timeframe; the short target is only “previous low”. |
| 投机实验室 | `f23b2e4713493d16` | BTC / 4h | rule | ADX entry condition has no numeric threshold in the claim. |
| 罗尼交易指南 | `b6c033757dba3b7f` | CL / weekly | rule | Stored CL daily bars can be resampled to weekly, but the claim does not state a weekly chart: the video title and quote talk about a small-timeframe pullback, and the same video's CL break-retest cluster is already tested at daily as 45e03c54e4d4f62c. Resampling to weekly would guess the timeframe; the quote also gives no numeric stop or target. |
| Algomatic Trading Database | `4db51ce26cac1524` | QQQ / 1d | rule | Extracted text is a bullet summary with no numeric entry, exit, stop or timeframe. |
| Algomatic Trading Database | `6bfc9527805424f0` | GOLD / 1d | rule | Engine now has Hull MA and MACD histogram-hook blocks, but the full stored post does not state the HMA period, the MACD fast/slow/signal values or the histogram pullback length; it only says to 'consider optimizing the MACD and Hull MA periods' and omits the code block. Choosing values would guess, so the spec stays blocked. |
| Algomatic Trading Database | `8fa4366805a035b1` | GOLD / 1d | rule | Quote is a high-level summary of the linear-regression hook strategy with no numeric period, exit level or stop; the detailed Strategy #4 spec (72f7f1619a73a26d) carries the numeric rule. |
| PyQuant News | `2d7fd8dac1e3bcf9` | BTC / 1h | rule | Entry rule is only a generic mention with no executable condition. |
| PyQuant News | `3bd74b2975beb647` | TLT / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| PyQuant News | `55bcb5a8210b6a6d` | AAPL / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| PyQuant News | `60ed419f58f29bf4` | TLT / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| PyQuant News | `e7c0dd3354c26112` | TLT / 1d | rule | Extracted text is code-template prose with no entry price, signal or exit rule. |
| Quantified Strategies | `41af7ed9e8b73882` | SPY / weekly | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `4285d4e62ac719ae` | CL / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| Quantified Strategies | `50d350904572417b` | SPY / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `5964ba0d8dcba120` | SPY / 5m | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `9ba4ba09b0d19c74` | QQQ / 1d | rule | Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituent stocks are not stored (source uses Norgate); QQQ is not the added stock; article uses holding N 1..21 (quote says 5 days after inclusion). |
| Quantified Strategies | `9fd477726b3fa164` | QQQ / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| Quantified Strategies | `e64e69f71fef67a9` | SPY / 1d | rule | Quote is a portfolio-combination summary (“all five strategies share the same sell signal”); the individual strategies' entry and exit rules are not in this excerpt. |
| Quantified Strategies | `f0d296ec90d2c781` | BTC-USD / 1d | rule | Quote is an example about Bitcoin daily close cutoffs and a hypothetical buy order above an undefined level; it gives no strategy entry, exit or level definition. |
| The Rumers | `e94db514f94d59e6` | IWM / 1h | rule | Quote only recalls buying a breakout at previous-high resistance early in the speaker's career; it gives no executable entry trigger, exit or timeframe, so stored IWM 1h data does not make this rule testable. |
| The Rumers | `fcbcf704904da589` | QQQ / 1h | rule | Entry rule is only a generic mention with no executable condition. |
| 投机实验室 | `4188bc31ba3ce08a` | EURUSD / 1d | rule | Entry uses a discretionary OTE/Fibonacci retracement model (0.2 and 0.5 ratio references) without the swing anchors, confirmation trigger or numeric stop/target definition; a 20-bar breakout and 2R target would guess the rule. |
| 投机实验室 | `daf9ffa034ac3465` | BTC / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| 罗尼交易指南 | `0665fe0baeeda459` | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| 罗尼交易指南 | `15a0e1be6d4ee4e7` | ETH / 4h | rule | ETH 4h bars are now stored (2017-08-17..2026-12-29), but the quote only says to watch a support/resistance flip and a 61.8% Fibonacci pullback on a small timeframe; it gives no executable entry trigger, stop distance or exit. |
| 罗尼交易指南 | `71a036839ceda9d3` | BTC-USD / 4h | rule | Quote is commentary on a 4-hour descending trendline breakdown and retest; it gives no numeric entry trigger, stop or target, and the auto-generated long 20-bar low breakout contradicts the quoted breakdown context. |
| 罗尼交易指南 | `7fbcd28d7060e30e` | CL / 1h | rule | CL 1h bars are now stored (Yahoo CL=F 730-day window, 2024-08-07..2026-12-29), but the quote is discretionary commentary: watch a support/resistance flip near 3570 and look for a long if price retests it; it gives no executable entry trigger, stop distance or target. |
| 罗尼交易指南 | `d81a435260975a9d` | GLD / 1d | rule | Quote is discretionary commentary on shorting a shallow high breakout; it gives no numeric entry trigger, stop or target, so a 20-bar breakout and 2R target would guess the rule. |
| Quantified Strategies | `10c6937ce7652fcf` | QQQ / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| The Inner Circle Trader | `580589a7dfcb1b44` | NQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Inner Circle Trader | `775eef2485eeb021` | QQQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `0dade134e3b77712` | NQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `12347f0f41fb8cd8` | ES / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `1d06f47299b8080d` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `381dc039380965f2` | AMD / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `39e71ecdd2371f00` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `3dac300833062768` | — / 1h | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `4207323825924254` | TSLA / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `48ea91169b62dd9a` | QQQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `4aead28691501412` | AMD / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `6526f7ad1e5b84ea` | TSLA / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `7265874122edaca4` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `adb89b74dde7ac7e` | QQQ / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `c3533c6ccf4afa5a` | ES / — | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `e8c8f701091ab197` | — / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| The Rumers | `f2eb96cd35bb62a1` | — / 15m | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| 投机实验室 | `1ba34fb5609c1898` | — / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| 投机实验室 | `1d95ad66bb2012ee` | — / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| 罗尼交易指南 | `8e845fcbc489dd7e` | BTC / 4h | rule | Direction is missing and cannot be inferred from the entry rule. |
| Quantified Strategies | `4780868ba7dbd38f` | QQQ / 1d | rule | Quote describes buying the constituent stock at the open and selling at the close on the last trading day before Nasdaq-100 inclusion (one-day test) or buying at the close N trading days before inclusion (N tested 1..21); the extracted asset is QQQ, which is not the stock being added. A historical additions calendar with a source per row and daily bars for added/delisted constituents are not stored; the source article uses Norgate historical constituents, so the spec stays blocked. |
| Quantified Strategies | `5f20080ff1a1c2b7` | QQQ / 1d | rule | Quote is the pre-inclusion strategy on constituent/delisted stocks (buy N days before inclusion) and does not state a single N (the article tests 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| Quantified Strategies | `87b46f83d5bd132c` | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| Quantified Strategies | `981f993b53252bfe` | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| 投机实验室 | `1476abb0f1665be8` | QQQ / 1m | both | Stored QQQ 1m still covers only 2026-01-12..2026-12-28 with sessions 2026-02-02 and 2026-02-03 missing; an HF syncster QQQ 1m series covers those dates but its license is 'other' so raw 1m bars cannot be copied into the repo. Order-flow/options data is absent, and the plain-price IVB version still needs a value-area/POC volume-profile block and exact opening-range/value-area rules that the engine lacks. |
| 投机实验室 | `7c516c7303459e38` | NQ / 1m | both | NQ 1m bars are stored for 2015-01-01..2025-07-25 (HF mdelcristo, MIT), but 2026 and 30s NQ bars are missing; the transcript gives MACD 12/26/9 and RSI 14 with 70/30 levels, but does not state a pivot/divergence lookback, and the rule also needs Fibonacci 23.6% entry / 38.2% target blocks; the generic rsi_divergence block requires an explicit lookback and does not make the spec runnable. |
| 投机实验室 | `8477b0908b514df5` | QQQ / 5m | rule | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |
| 投机实验室 | `c81acb0abd8f34c9` | QQQ / 5m | both | QQQ 5m gap is now filled: stored QQQ 5m covers all 293 sessions 2025-10-28..2026-12-28 after filling 2026-01-26..2026-10-01 from derived syncster QQQ 1m bars. The spec still stays blocked: the 20k-contract volume filter needs Micro E-mini Nasdaq-100 (MNQ) 5m volume, which is not stored and was not found free (only NQ, not MNQ, exists on syncster), and the rule needs order-flow footprint/delta absorption, value-area/POC and options GEX levels that the engine lacks. |
| 投机实验室 | `daa6bc9c8d34da4d` | QQQ / 5m | rule | Entry needs order-flow/value-area signals (discount zone, low-volume gap, absorption and seller-failure low); the engine has no order-flow block and a price-action plus 20-bar breakout would guess the rule. |
| Algomatic Trading Database | `3122c5dca91047d0` | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| Algomatic Trading Database | `6048d8676eb68e39` | FTSE / 1d | indicator | ProRealCode RSI Divergence definition absent: divergence plot, pivot lookback and +1/-1 exit signal not stated; code block missing. Cannot configure the indicator. |
| Algomatic Trading Database | `ab029c390a2674bd` | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| Algomatic Trading Database | `e6f037e942fc87b0` | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| Algomatic Trading Database | `ea5f0ca4c3070e77` | FTSE / 1d | indicator | ProRealCode RSI Divergence definition absent: divergence plot, pivot lookback and +1/-1 exit signal not stated; code block missing. Cannot configure the indicator. |
| Quantified Strategies | `b1277aff0ab481be` | BTC / 1m | indicator | Exact ETF asset is not named ("liquid US equity ETF"; claim stores BTC), and stored 1m history is only 2026 vs the stated 1998-2026 test; the RSI 2-period <10 entry / >80 exit is explicit. |
| Quantified Strategies | `f3a68dbb70375802` | SPY / 1d | indicator | Entry confirmation trigger is undefined (article steps skip 2 to 4; no threshold or confirmation definition); 5-day RSI exit at 50 is stated. |
| The Rumers | `7c65c9220b6d7f42` | RKLB / — | indicator | Entry setup ("when you get that extension") and timeframe are not defined for the 9 EMA rule; target/stop need the setup trigger. |
| Algomatic Trading Database | `4bf8aad438234c1b` | QQQ / 1d | rule | No existing backtest exit condition matches the claim target rule (no indicator). |
| PyQuant News | `69995e3a5f9e4241` | SPY / 1d | rule | No existing backtest exit condition matches the claim target rule (price). |
| Quantified Strategies | `d2d9bf1272112636` | SPY / 1d | rule | No existing backtest exit condition matches the claim target rule (close). |
| The Rumers | `66fbcf8c11e589a2` | TSLA / 1d | rule | No existing backtest exit condition matches the claim target rule (price). |
| The Rumers | `962a2382a8d74440` | QQQ / 1h | rule | No existing backtest exit condition matches the claim target rule (price). |
| 罗尼交易指南 | `075f5b1c6a06b2ba` | CL / 1d | rule | No existing backtest exit condition matches the claim target rule (no indicator). |
| The Rumers | `4a2d64586f793f45` | META / 15m | rule | Needs exact power-of-tower/John Wick candle definitions on 5-minute sub-timeframe, first-15-minute opening range >=20% daily ATR(14), following-candle break entry and target 50-100% of range (range, not one number); not a small clean block. |
| 投机实验室 | `1f7d5f1e9df4a0ff` | QQQ / 5m | rule | Breakout key-level/SMT rules need exact level definition, pullback/engulfing key-candle rules, stop buffer and target RR; non-credible channel, not a small clean block. |
| The Rumers | `8939411ec25d22be` | GOLD / 1h | data | No stored 1h gold series (claim GOLD maps to GLD daily; video uses Gold futures 1h), and the "magic line"/liquidity-zone lookback, 3-5 red-candle setup and exit/trailing rule need owner detail. |

No blocked spec requires a two-position engine; none was added. The order-flow/GEX/value-area, Nasdaq-100 index-inclusion and missing intraday-history groups need licensed data or owner detail, so no new block was added for them. The META 15m candle setup, NQ 1m divergence/Fibonacci setup and LEVEL/SMT breakout setup are not small clean blocks and stay blocked pending owner detail.


## Credible one-field-short context pass (2026-12-29): 47 reviewed quote fills, 40 new specs, 5 ready specs run

`data/backtest/summary.json`: **186 specs** = **77 done**, **5 no signal**, **104 blocked**, **0 not run**. Multiple-testing count: **77**. Blocked totals: **92 rule**, **8 indicator**, **3 both**, **1 data-only** (was 62 / 4 / 3 / 0). No scoring threshold, band, 8-rule black-channel cap, rule-text match or dedup window changed; no new price data and no paid/API calls.

We read all **343** credible-channel one-field-short claims with about 4000 characters before and after the quote (stored post text or transcript). **47** claims received an explicit missing field from the creator's own sentence and now carry `field_source: quote` plus `field_source_sentence`: Quantified Strategies 20, The Rumers 17, Algomatic Trading Database 8, PyQuant News 2. Five reviewed rules were already testable after the full re-extract, one reviewed fill was a duplicate rule already represented, and 9 current one-field-short claims are new quote windows from the re-extract. Current stored credible one-field-short claims: **300** (QS 141: exit/stop 69, timeframe 40, asset 22, entry 10; PyQuant 62: asset 27, exit/stop 23, timeframe 11, entry 1; Algomatic 20: exit/stop 11, entry 6, timeframe 2, asset 1; Algorithmic Advantage 10: exit/stop 10; Rumers 65: target/exit 42, stop/invalidation 22, entry 1; Hanguk 2: exit/stop 2). Each keeps `missing_field` and a written `short_reason`; nothing was inferred. Full per-claim tables are in `docs/claims.md`.

Re-extracted all sources (`scripts/claims/extract.py --source all --force --export-parquet`) and re-clustered with the 14-day idea window (`data/claims/clusters.json`: **394 clusters** on **811 testable claims**; 388 complete). Built **40 new specs** from complete credible clusters: **5 ready**, **35 blocked** (30 rule, 4 indicator, 1 data). No new engine block or named constant was needed: the 5 ready specs use existing entry/exit blocks and documented defaults, and the 35 blocked rules do not state every parameter they would need.

### New ready specs and results

| Spec id | Channel | Asset / timeframe | Side | Trades | Win rate | PF 5 bp | Return 5 bp | Max DD | Random pctl | IS / OOS | Return 2 bp | PF 2 bp |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `066299cf3dc5d91d` | Quantified Strategies | MLM / 1d | short | 1,560 | 34.36% | 0.602 | -89.89% | 90.23% | 71.5% | -82.21% / -42.57% | -80.18% | 0.698 |
| `09596bba17a1f4d2` | The Rumers | IWM / 1h | short | 470 | 36.81% | 0.825 | -32.14% | 39.62% | 87.0% | -19.19% / -20.25% | -11.05% | 0.942 |
| `d214beb0af74c2c3` | The Rumers | IWM / 1h | short | 470 | 36.81% | 0.825 | -32.14% | 39.62% | 87.0% | -19.19% / -20.25% | -11.05% | 0.942 |
| `ce2bc9c136c8978f` | The Rumers | IWM / 1h | long | 145 | 31.03% | 0.814 | -13.74% | 18.64% | 29.0% | -8.25% / -5.99% | -6.27% | 0.912 |
| `acac1e17008be39c` | Algomatic Trading Database | ES / 1d | long | 488 | 25.82% | 0.471 | -72.17% | 72.17% | 2.5% | -57.71% / -34.20% | -63.66% | 0.543 |

`d214beb0af74c2c3` is the inferred-direction duplicate of `09596bba17a1f4d2` and is flagged duplicate by the scorecard (not counted). The other 4 are counted (>=20 trades); all 5 ran literal/mixed with `rule_source: mixed` and the documented signal-bar extreme stop where the blog or video gives no exact stop. Ready cards are in `docs/strategies/`; the 35 new blocked spec files state their exact missing rule, indicator or data reason.

### Scorecards at both cost levels (thresholds unchanged)

| Channel | Tested claims | Trades | Return 5 bp | Score 5 bp | Band 5 bp | Return 2 bp | Score 2 bp | Band 2 bp |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| Quantified Strategies | 28 | 9,727 | +14.71% | 15.88 | black | +30.46% | 22.71 | black |
| PyQuant News | 7 | 3,528 | +76.79% | 31.23 | black | +95.09% | 33.69 | black |
| Algomatic Trading Database | 3 | 1,295 | -44.62% | 13.31 | black | -32.11% | 19.78 | black |
| The Algorithmic Advantage | 1 | 196 | +43.94% | 58.13 | gray | +50.26% | 60.56 | gray |
| The Rumers | 5 | 1,485 | -28.35% | 11.50 | black | -15.39% | 20.11 | black |
| HangukQuant Research | 0 | 0 | — | — | gray | — | — | gray |
| 罗尼交易指南 | 3 | 2,353 | -66.76% | 6.95 | black | -62.38% | 9.17 | black |
| 投机实验室 | 20 | 25,739 | -25.25% | 2.21 | black | -15.51% | 5.07 | black |
| The Inner Circle Trader | 0 | 0 | — | — | gray | — | — | gray |

Before this pass the credible channels stood at: QS black 19.17 / 26.73 (27 tested, 8,167 trades), Algomatic gray 24.39 / 33.43 (2, 807), Algorithmic Advantage gray 58.13 / 60.56 (1, 196), PyQuant black 31.23 / 33.69 (7, 3,528), Rumers black 14.53 / 23.43 (3, 870), Hanguk gray (0, 0). Algomatic moves gray to black now that it has 3 tested claims and enough trades, but stays credible through its red forward band. All six requested credible channels remain credible; multiple-testing N is **77**.

Site rebuilt: **111 pages**, 25 channels, **67 tested claims**, **44,323 trades**, 77 tested-rule rows, 84 rule cards. Forward bands rebuilt and unchanged (9 channels). Queue (`docs/test-priority.md`): 394 clusters = 388 eligible, 211 waiting, 174 already covered, 3 black-band repeats held back, 6 incomplete. Credible waiting: Quantified Strategies **2** complete clusters (the 40-spec batch cap was reached); all other credible channels 0. Non-credible waiting: 罗尼交易指南 5, 投机实验室 204. `tests/claims/test_context_fill.py` added (6 tests); full pytest and `scripts/validate.py --samples` passed.


## Two cost levels pass (2026-12-29): 72 specs run at 5 bp and 2 bp per side

Every completed spec now carries two cost assumptions side by side. **Headline** = **5 bp commission/fee per side** + **1 tick ($0.01) adverse slippage per fill** (the existing number, unchanged). **Optimistic** = **2 bp commission/fee per side** + the same 1 tick adverse slippage per fill; the round-trip fee is 4 bp. The multiple-testing count is unchanged at **72**. No matching, dedup, minimum trade count, forward band or queue rule changed; no new specs were added.

All **72** completed specs ran at both levels with **0 failures** (plus the same 5 no-signal and 69 blocked specs; summary 146 specs = 72 done, 5 no signal, 69 blocked, 0 not run). Every old top-level result (metrics, benchmark, random control, walk-forward, yearly, trades) is byte-for-byte unchanged at 5 bp. Each result JSON now has `cost_bps_side` and `cost_scenarios` keyed `"5"` and `"2"`, each with `cost_bps_side` 5 or 2. Result cards, the trades table, summary, scorecards and site show both levels. The 2 bp view is optimistic and the 5 bp headline stays the published number; a rule that only works at 2 bp is not a good rule. No channel changes band at 2 bp. Six individual rules flip from negative to positive total return (Quantified Strategies `740e62e5d7ea3d59`, `5e4f11c7bcf7390a`, `c495056adf96b2e5`, `bb98d46fa212b651`; 罗尼交易指南 `90d132fdb617a4eb`; 投机实验室 `67fe9990807db390`).

Channel return below is the equal-weight average total return of counted tested rules; score and band are the channel scorecard values.

| Channel | Tested claims | Trades | Return 5 bp | Score 5 bp | Band 5 bp | Return 2 bp | Score 2 bp | Band 2 bp |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| Quantified Strategies | 27 | 8,167 | +18.59% | 19.17 | black | +34.56% | 26.73 | black |
| Algomatic Trading Database | 2 | 807 | -30.84% | 24.39 | gray | -16.34% | 33.43 | gray |
| The Algorithmic Advantage | 1 | 196 | +43.94% | 58.13 | gray | +50.26% | 60.56 | gray |
| PyQuant News | 7 | 3,528 | +76.79% | 31.23 | black | +95.09% | 33.69 | black |
| The Rumers | 3 | 870 | -31.95% | 14.53 | black | -19.88% | 23.43 | black |
| 罗尼交易指南 | 3 | 2,353 | -66.76% | 6.95 | black | -62.38% | 9.17 | black |
| 投机实验室 | 20 | 25,739 | -25.25% | 2.21 | black | -15.51% | 5.07 | black |
| HangukQuant Research | 0 | 0 | — | — | gray | — | — | gray |

Site rebuilt: **106 pages**, 25 channels, **63 tested claims**, **41,660 trades**, 72 tested-rule rows, 79 rule cards. Forward bands and queue are unchanged (only generated timestamps were kept from earlier build). Full `pytest -q` and `scripts/validate.py --samples` passed.

## One-field-short prose pass (2026-12-29): 9 new testable claims, 7 new specs, 3 ready specs run

`data/backtest/summary.json`: **146 specs** = **72 done**, **5 no signal**, **69 blocked**, **0 not run**. Multiple-testing count: **72**. Re-extracted the five `web-*` channels with the widened prose patterns, re-clustered with the unchanged 14-day dedup (673 -> **676 testable claims**, 319 -> **325 clusters**), built specs for the **7 new complete untested clusters** from these channels (3 ready, 4 blocked), and reran all 72 ready specs through `scripts/backtest/run_all.py` (exit 0). Blocked totals: **62 rule**, **4 indicator**, **3 both**, **0 data-only** (was 59/3/3/0). No scoring threshold, band, per-channel cap, rule-text matching or dedup threshold changed; no new price data or paid/API calls. Five-channel testable claims: 162 -> **169** (+9 new testable records, 2 old performance-summary records reclassified `not_testable`; QS 112 -> 115, Algomatic 22 -> 26, PyQuant 26, Algorithmic Advantage 2, Hanguk 0).

### New engine block and tests

- `prev_close_exit` in `src/backtest/engine.py` with named constant `PREV_CLOSE_LOOKBACK = 1` in `src/backtest/defaults.py` and spec validation in `src/backtest/spec.py`: exits at the next bar's open when the previous bar's close is above the preceding close (Cutler rule). Tests: `tests/test_backtest_extra_blocks.py` (prev_close exit), `tests/test_backtest_event_blocks.py` (calendar month-end), and 5 new prose tests in `tests/claims/test_blog_prose.py`.

### New specs and results

| Spec id | Channel | Asset / timeframe | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `3e5764b3d4ffed5d` | Quantified Strategies | QQQ / 1d | 177 | 37.85% | 0.856 | -10.01% | 23.67% | 60.5% | -11.72% / +1.94% |
| `d80724427ae8b260` | Quantified Strategies | SPY / 1d | 544 | 22.79% | 1.001 | +0.15% | 34.35% | 88.0% | -11.39% / +13.02% |
| `5ee894fef00f3bb8` | Quantified Strategies | SPY / 1d | 397 | 31.99% | 0.603 | -41.13% | 42.85% | 10.0% | -32.05% / -13.36% |

All three ready specs are counted (>= 20 trades) and use the documented default signal-bar extreme stop. New blocked specs: `ea5f0ca4c3070e77` (Algomatic FTSE, indicator RSI divergence unsupported), `41af7ed9e8b73882` (QS OPEX, generic calendar-week rule has no exact executable entry), `60ed419f58f29bf4` (PyQuant template prose, generic rule only), `9fd477726b3fa164` (QS QQQ, generic entry mention). The Algomatic linear-regression claims (`c075675a2ccc8c49`, `4563b15bebdf10db`) merged into the already-tested cluster `cl_09ec45767055` (existing spec `72f7f1619a73a26d`), so no duplicate spec was built. `2386e01ae331dfd9`/`d8208a17211fa391` performance summaries are `not_testable`; old summary spec `992699b95352972a` stays as a blocked file.

### Scorecards, site and queue

Scorecards rebuilt: Quantified Strategies black **19.17** (27 tested claims, 8,167 trades; was 19.15 / 24 / 7,049); others unchanged (Algorithmic Advantage gray 58.13 1/196, PyQuant black 31.23 7/3,528, Algomatic gray 24.39 2/807, Rumers black 14.53 3/870, 罗尼 black 6.95 3/2,353, 投机 black 2.21 20/25,739, Hanguk gray 0/0). Forward bands rebuilt and unchanged (9 channels). Site rebuilt: **106 pages**, 25 channels, **63 tested claims**, **41,660 trades**, 72 tested-rule rows, 79 rule cards. Queue (`docs/test-priority.md`): 325 clusters = 320 eligible, 179 waiting (176 投机实验室 + 3 罗尼交易指南), 138 covered, 3 held back black-band repeats, 5 incomplete; credible written channels have 0 waiting.

## Free written-archive mining pass (2026-12-29): 65 free posts fetched, 111 new claims, 1 new Keltner spec tested

`data/backtest/summary.json`: **139 specs** = **69 done**, **5 no signal**, **65 blocked**, **0 not run**. Multiple-testing count: **69**. This pass mined the free archives of the five `web-*` written channels, fetched 65 missing free posts, re-ran the committed claim extractor, clustering and 14-day dedup, added the Keltner entry and typical-price exit blocks with tests, and ran all 69 ready specs through `scripts/backtest/run_all.py` (exit 0). No scoring threshold, band, per-channel cap or rule-text matching changed. Blocked totals remain **59 rule**, **3 indicator**, **3 both**, **0 data-only**. No new price series or paid data was added.

### Free archive discovery and fetch

Discovery used the existing polite fetcher (`youtube-credibility-blog/1.0 (+repo)`, robots.txt allowed for all tested endpoints, cache in `data/blog/_cache`). For Substack channels the public archive API (`/api/v1/archive?sort=new&limit=25`, paginated with `cursor`) was checked against `sitemap.xml` and the RSS feed; the archive API `audience` field identified free (`everyone`) versus paid (`only_paid`, `only_subscribers`, `founding`) posts. The blog runner now uses that archive listing for Substack hosts, marks paid posts, skips them before fetching and records them in the existing `skipped_paid` manifest counter; RSS/sitemap fallback remains for non-Substack sites and offline fixtures. PyQuant News was checked with its sitemap (439 locations, 407 post-like URLs: 173 newsletter + 234 free-python-resources) plus the existing GitHub README source. The Quantified Strategies main site returns HTTP 403 to cloud fetchers (unchanged known block); its Substack archive was reachable. No other cloud-IP block was observed and no payment or login was used.

| Channel | Total posts found | Free posts | Paid/members-only skipped | Stored before | Added | Stored after | Route |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Quantified Strategies | 694 | 133 | 561 | 78 | 55 | 133 | Substack archive API + sitemap cross-check |
| PyQuant News | 407 post URLs | 407 | 0 known | 407 + 1 GitHub README = 408 | 0 | 408 | sitemap (173 newsletter + 234 free-python-resources) |
| Algomatic Trading Database | 87 | 64 | 23 | 64 | 0 | 64 | Substack archive API + sitemap cross-check |
| The Algorithmic Advantage | 90 | 90 | 0 | 80 | 10 | 90 | Substack archive API + sitemap cross-check |
| HangukQuant Research | 312 | 153 | 159 | 153 | 0 | 153 | Substack archive API + sitemap cross-check |

Fetch summary: 65 new free posts stored (55 Quantified Strategies, 10 The Algorithmic Advantage), 743 paid/members-only posts skipped and counted (561 Quantified, 23 Algomatic, 159 HangukQuant), 0 fetch errors. `data/blog/parquet/blog.parquet` now has 890 rows. No paid post content was stored.

### Claims, clusters and new spec

Claim extractor with the committed prose patterns processed the 65 new posts (40 with claims): **111 new claims** (101 Quantified Strategies, 10 The Algorithmic Advantage), 23 duplicates; 2 testable, 42 partly_testable, 67 not_testable. Clustering with the unchanged 14-day dedup gave 669 testable claims and 319 clusters (up from 303; 16 older unclustered testable claims in non-credible channels became clustered on the rebuild). From the five credible written channels the only new complete untested cluster was Quantified Strategies `cl_018ace2d1abf` (representative `740e62e5d7ea3d59`), the Keltner Channel strategy. The credible written-channel queue is now **0 waiting**; 132 clusters covered. The 16 extra clusters are outside these channels (投机实验室 12, 罗尼交易指南 3, Quantified Strategies 1).

New engine blocks (with named constant `KELTNER_ATR_METHOD = "sma"` in `defaults.py`): `keltner_breakout` entry (EMA(period) +/- atr_mult * ATR(period), explicit period/atr_mult/relation/atr_method) and `typical_price_exit` (close above/below `(high+low+close)/3`). Tests: `tests/test_backtest_keltner.py` (3 passed; also `tests/blog/test_blog.py` 20 passed including archive paid-skip test). The new spec `specs/740e62e5d7ea3d59.yaml` uses SPY daily, long, close-of-bar entry when close is below the lower Keltner band with period 6 and 1.3 ATR (the post's reported backtest settings), and exit at close when close is above typical price; the post gives no explicit stop so the documented blog default signal-bar-extreme stop is used (`rule_source: mixed`, `interpretation: default`, direction inferred long; the extracted claim's short direction was a keyword artifact).

| Spec id | Channel | Asset / timeframe | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS | Counted? |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `740e62e5d7ea3d59` | Quantified Strategies | SPY / 1d | 149 | 30.20% | 0.947 | -3.50% | 20.09% | 72.5% | -18.34% / +18.17% | yes (149 >= 20), default stop |

- Quote states: close below lower band -> enter at close; close above typical price -> exit at close; reported backtest uses six days and a 1.3 ATR. Keltner ATR lookback is the stated band period (standard Keltner formula); ATR method simple average is the repo convention because the post does not name Wilder vs simple. Stop default is documented, not an invented threshold.
- Signals: 174 long, 1 skipped position open, 24 skipped invalid stop; final equity $9,649.69; average hold 1.13 bars; exposure 3.41%. Walk-forward IS 100 trades -18.34% PF 0.61; OOS 49 trades +18.17% PF 1.80.

### Rules that stay blocked / unclustered from the new text

No new spec file remains blocked: the Keltner cluster was the only complete untested cluster from these five channels and is now ready and tested. The other 109 new claims did not form complete executable clusters under the committed extractor; 42 are partly_testable and 67 not_testable. Examples with exact extractor missing fields (not loosened in this pass): Quantified Strategies Williams %R (`5ebaada0e9796209`) missing `entry condition` (the post's entry sentence was not parsed by the committed prose patterns); OPEX Seasonality (`62a4ba431ffe30ee`) missing `timeframe`; Moving Average Crossover (`8d831f03fb284338`) missing `asset, entry condition, exit or stop`; Gold Strategy (`7654086afec9ac7f`) missing `timeframe, entry condition, exit or stop`; The Algorithmic Advantage `f195420fda59d8e3` missing `asset, entry condition, exit or stop`. All previously blocked specs keep their existing exact reasons below.

### Bands, queue and site after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | unchanged |
| PyQuant News | black | 31.23 | 7 | 3,528 | unchanged |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | unchanged |
| Quantified Strategies | black | 19.15 | 24 | 7,049 | was 18.91, 23 tested, 6,900; new Keltner spec counted |
| The Rumers | black | 14.53 | 3 | 870 | unchanged |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.21 | 20 | 25,739 | unchanged |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: **103 pages**, 25 published channels, **60 tested claims**, **40,542 trades**, 69 tested-rule rows, 76 rule cards. Queue: **319 clusters** = 314 eligible, 132 covered, 3 black-band repeats held back, 5 incomplete, 179 waiting (176 投机实验室 + 3 罗尼交易指南); credible written-channel waiting = **0**. Previously waiting was 164 all 投机实验室; the 16 newly surfaced clusters are older unclustered non-credible claims.

## Specialist-blocks pass (2026-12-29): monthly last-N calendar and two-leg sequential run; HMA/MACD, RSI divergence and Nasdaq stay blocked (2026-12-29): monthly last-N calendar and two-leg sequential run; HMA/MACD, RSI divergence and Nasdaq stay blocked

`data/backtest/summary.json`: **138 specs** = **68 done**, **5 no signal**, **65 blocked**, **0 not run**. Multiple-testing count: **68**. This pass built the specialist engine blocks, added unit tests, reran all 68 ready specs through `scripts/backtest/run_all.py` (exit 0), rescored and rebuilt the site. No scoring threshold or rule-text matching was changed. Blocked totals: **59 rule**, **3 indicator**, **3 both**, **0 data-only**. No new price series was added.

### Blocks built with constants

- Monthly last-N calendar: `calendar_entry`/`calendar_exit` support `rule: nth_last_trading_day` and `month: any` (only for `nth_trading_day`/`nth_last_trading_day`), matched from stored daily trading bars. `MONTH_TRADING_DAY_MAX = 23`; N comes from the claim (`9c5f8d684510157a` states fifth-last and third-next-month).
- Two-leg sequential position: `sequential_legs`/`sequential_legs_exit` with stop `sequence_none`; `SEQUENTIAL_LEG_COUNT = 2`, `SEQUENTIAL_TIME_EXIT_MAX_BARS = 250`. Nested entries: `futures_expiration_entry`, `calendar_entry`, `after_previous_exit`; nested exits: `futures_expiration_exit`, `calendar_exit`, `time_exit`. Each leg is a separate all-in 1x close-fill position with fees/slippage, per-leg trade records/summary and a random-date control matched to leg sides and holds.
- Hull moving average: `hma_trend`/`hma_exit` use `WMA(2*WMA(period/2)-WMA(period), round(sqrt(period)))`; `HMA_MIN_PERIOD = 2`, `HMA_HALF_DIVISOR = 2`, `HMA_SQRT_ROUNDING = "nearest"`; `period` and relation are explicit.
- MACD histogram hook: `macd_hist_hook`/`macd_hist_hook_exit`; `MACD_HOOK_MIN_PULLBACK_BARS = 1`; `fast`, `slow`, `signal` and `pullback_bars` are explicit required fields, with optional direction and line side. No settings are defaulted.
- RSI divergence: `rsi_divergence`/`rsi_divergence_exit`; `RSI_DIVERGENCE_MIN_LOOKBACK = 2`; `rsi_period` and `lookback` are explicit; swing pivots over `lookback`; bullish = lower price low + higher RSI low, bearish = higher price high + lower RSI high; signal confirmed on `pivot + lookback` (causal).

Tests: `tests/test_backtest_specialist_blocks.py` (7 passed). Full `pytest -q` and `scripts/validate.py --samples` passed.

### Specs moved from blocked to run (2)

| Spec id | Channel | Asset / timeframe | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS | Counted? |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `9c5f8d684510157a` | Quantified Strategies | SPY / 1d | 403 | 21.84% | 0.854 | -25.53% | 33.92% | 22.5% | -20.83% / -5.41% | yes (403 >= 20), default stop |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | 498 | 51.41% | 1.031 | +17.20% | 35.98% | 92.5% | +12.82% / +3.88% | yes (498 >= 20), literal |

- `9c5f8d684510157a`: fifth-last trading day entry (`nth: 5`), third trading day of next month exit (`nth: 3`); 407 signals, 4 rejected; claim gives no stop so documented default signal-bar extreme stop is used (`rule_source: mixed`, `interpretation: default`).
- `ccef35102b853e9f`: leg 1 short USO at close before WTI expiration (`offset: -1`), cover at close first trading day after expiration (`offset: +1`); leg 2 long at that same close, exit at next close (`time_exit bars: 1`). Per leg: **leg1** 249 trades, 122 wins, 49.00% win rate, PF 1.0135, compounded +11.40%, total PnL +$451.33; **leg2** 249 trades, 134 wins, 53.82% win rate, PF 1.0572, compounded +5.21%, total PnL +$1,268.57.
- All other 66 previously done specs had unchanged result numbers; only their generated timestamps changed.

### Other small-block count study

No other small honest block unblocks 3 or more blocked specs: Bollinger band rules appear in 4 blocked specs but the claim omits band period/width, middle period or exit; SMA-filter rules appear in 7 but SMA periods are not stated; ADX appears in 1 spec with no numeric threshold; named-price breakout appears in 1 spec with no numeric level. Order-flow, options/GEX, value-area/POC and MNQ-volume specs stay blocked without proxy data.

### Blocked specs that stay blocked and exact reasons (65)

Cause totals: **59 rule**, **3 indicator**, **3 both**, **0 data-only**. No data-only blocked spec remains.

| Spec id | Channel | Asset / timeframe | Blocker | Exact reason |
| --- | --- | --- | --- | --- |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | both | Stored QQQ 1m still covers only 2026-01-12..2026-12-28 with sessions 2026-02-02 and 2026-02-03 missing; an HF syncster QQQ 1m series covers those dates but its license is 'other' so raw 1m bars cannot be copied into the repo. Order-flow/options data is absent, and the plain-price IVB version still needs a value-area/POC volume-profile block and exact opening-range/value-area rules that the engine lacks. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | both | NQ 1m bars are stored for 2015-01-01..2025-07-25 (HF mdelcristo, MIT), but 2026 and 30s NQ bars are missing; the transcript gives MACD 12/26/9 and RSI 14 with 70/30 levels, but does not state a pivot/divergence lookback, and the rule also needs Fibonacci 23.6% entry / 38.2% target blocks; the generic rsi_divergence block requires an explicit lookback and does not make the spec runnable. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | both | QQQ 5m gap is now filled: stored QQQ 5m covers all 293 sessions 2025-10-28..2026-12-28 after filling 2026-01-26..2026-10-01 from derived syncster QQQ 1m bars. The spec still stays blocked: the 20k-contract volume filter needs Micro E-mini Nasdaq-100 (MNQ) 5m volume, which is not stored and was not found free (only NQ, not MNQ, exists on syncster), and the rule needs order-flow footprint/delta absorption, value-area/POC and options GEX levels that the engine lacks. |
| `3122c5dca91047d0` | Algomatic Trading Database | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| `ab029c390a2674bd` | Algomatic Trading Database | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| `e6f037e942fc87b0` | Algomatic Trading Database | QQQ / 1d | indicator | Rule uses ProRealCode's RSI Divergence indicator with settings [3, 40, 70, 20]; the stored article and quote do not define the divergence plot, pivot lookback or +/-1 exit signal (the code block is absent), so the generic rsi_divergence block (which needs an explicit lookback and RSI period) cannot be configured honestly. |
| `4db51ce26cac1524` | Algomatic Trading Database | QQQ / 1d | rule | Extracted text is a bullet summary with no numeric entry, exit, stop or timeframe. |
| `6bfc9527805424f0` | Algomatic Trading Database | GOLD / 1d | rule | Engine now has Hull MA and MACD histogram-hook blocks, but the full stored post does not state the HMA period, the MACD fast/slow/signal values or the histogram pullback length; it only says to 'consider optimizing the MACD and Hull MA periods' and omits the code block. Choosing values would guess, so the spec stays blocked. |
| `8fa4366805a035b1` | Algomatic Trading Database | GOLD / 1d | rule | Quote is a high-level summary of the linear-regression hook strategy with no numeric period, exit level or stop; the detailed Strategy #4 spec (72f7f1619a73a26d) carries the numeric rule. |
| `f6f28751b9f7c62d` | Algomatic Trading Database | QQQ / 1d | rule | Exit says today’s close exceeds the high X days ago; X is a placeholder, not a number. |
| `2d7fd8dac1e3bcf9` | PyQuant News | BTC / 1h | rule | Entry rule is only a generic mention with no executable condition. |
| `55bcb5a8210b6a6d` | PyQuant News | AAPL / 1d | rule | Entry rule is only a generic mention with no executable condition. |
| `77c49dd516ddb9d9` | PyQuant News | MSFT / 1d | rule | Article names a simple moving average crossover with reverse-cross exit, but does not state the short or long SMA periods in the text or code; choosing periods would guess. |
| `99f40652e5f09068` | PyQuant News | AAPL / 1d | rule | Long-term SMA period is not stated; the extracted quote stops at short_period 50. |
| `e7c0dd3354c26112` | PyQuant News | TLT / 1d | rule | Extracted text is code-template prose with no entry price, signal or exit rule. |
| `070a4f933a35ffed` | Quantified Strategies | SPY / 1d | rule | Quote says “RSI 9 is simply the best level” without stating the entry threshold or direction, or the lookback for the RSI(2) exit above 70. |
| `0e1ebac63e564586` | Quantified Strategies | ES / 1d | rule | Quote is a general discussion of gap fade/continuation data timing and begins “1. ES intraday gap-down reversal” without giving the entry, stop or exit rules. |
| `12dbe5d5ce9a591c` | Quantified Strategies | QQQ / 1d | rule | Quote summarizes four QQQ strategies without giving the entry, exit or calendar rules for any of them. |
| `1964df721b64778a` | Quantified Strategies | TLT / 1d | rule | Quote names a weak-Monday low-IBS weekday pullback and previous-high exit but gives no eligible weekday, IBS threshold, entry timing, or previous-high lookback. |
| `1a738d761dc090f6` | Quantified Strategies | SPY / 1d | rule | Quote names a SPY 20-day EMA study and then an SMA downward-cross study without SMA periods, direction of the SPY study, or which study the claim refers to. |
| `34886288fa24e0e4` | Quantified Strategies | SPY / 1d | rule | Rule uses a VIX breakout as a SPY signal and exits at 11:30; VIX daily and SPY intraday data are now stored, but the quote does not state the breakout threshold or window, so the entry is not executable. |
| `368b44bc7323a92d` | Quantified Strategies | QQQ / weekly | rule | Quote describes ranking stocks by distance to the 52-week high but gives no entry threshold, holding period, exit rule, or rebalance rule. |
| `3752d7c70de0ed63` | Quantified Strategies | SPY / 1d | rule | VIX breakout as a SPY short signal; the quote gives no breakout window or threshold, so the entry is not executable. VIX daily and SPY intraday data are now stored, but the stated 11:30 exit does not define the entry. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | rule | Quote describes buying the constituent stock at the open and selling at the close on the last trading day before Nasdaq-100 inclusion (one-day test) or buying at the close N trading days before inclusion (N tested 1..21); the extracted asset is QQQ, which is not the stock being added. A historical additions calendar with a source per row and daily bars for added/delisted constituents are not stored; the source article uses Norgate historical constituents, so the spec stays blocked. |
| `58ab545adf0dfe81` | Quantified Strategies | SPY / 5m | rule | Quote only states that a 5-minute opening range defines the range and that scalp holds can be one minute; it gives no short entry, stop, target or exit rule. |
| `5f20080ff1a1c2b7` | Quantified Strategies | QQQ / 1d | rule | Quote is the pre-inclusion strategy on constituent/delisted stocks (buy N days before inclusion) and does not state a single N (the article tests 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| `7c1be617e41ab824` | Quantified Strategies | SPY / 1d | rule | Quote names “SPY afternoon momentum with a distance-to-average filter” but the text moves straight to a different Bitcoin study and gives no entry, filter or exit rule for SPY. |
| `8079c398e6e3c308` | Quantified Strategies | SPY / 1d | rule | Excerpt only describes a SPY pullback after a new high in a list of price-action studies; it gives no numeric entry trigger, exit or N-day lookback. |
| `82b09a70151586df` | Quantified Strategies | BTC / 1d | rule | Bitcoin upper-band breakout excerpt gives no band period/width, no middle-average period and no exit rule; thresholds would be guessed. |
| `87b46f83d5bd132c` | Quantified Strategies | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| `981f993b53252bfe` | Quantified Strategies | QQQ / 1d | rule | Quote is the post-inclusion strategy on constituent stocks (buy when included and sell after N days) and does not state N (the article tests holding periods 1..21 days); a historical Nasdaq-100 additions calendar with a source per row and daily bars for added/delisted constituents are not stored (the article uses Norgate data), so the spec stays blocked. |
| `992699b95352972a` | Quantified Strategies | QQQ / 1d | rule | Quote lists three different QQQ short studies (RSI pullback with trend and volume filters, a Cutler RSI reversal, and a third-Friday calendar short) but gives no numeric RSI thresholds, trend/volume filter definitions, or calendar exit. The excerpt does not define one executable rule. |
| `9ff1a89390a267ad` | Quantified Strategies | GOLD / 1d | rule | Extracted sentence mixes two separate studies (buy an SMA cross downward and buy an SMA cross upward) with a fixed holding period but gives no SMA periods or holding-period length. |
| `a007832cdf55d720` | Quantified Strategies | SPY / 1d | rule | Entry needs a band defined earlier in the article ('that band you calculated'); the claim does not state the band formula or value. |
| `aabf672662394194` | Quantified Strategies | BTC-USD / 1d | rule | Quote names a Bitcoin upper-band breakout with middle-average exit but gives no band period/width, no middle-average period and no exit threshold; the excerpt does not define a complete rule for either side. |
| `b20b3bed1dd401f8` | Quantified Strategies | SPY / 1d | rule | Entry says 'buys weakness' with no numeric RSI threshold or executable entry condition. |
| `d0fecb79ec7e47f5` | Quantified Strategies | TLT / 1d | rule | Quote mentions a QQQ third-Friday open-to-close short as one item in a 146-strategy list; daily bars cannot enter at the third-Friday open and exit at that session's close, and the extracted asset is TLT while the quote describes QQQ. |
| `d107a6244f95cd06` | Quantified Strategies | BTC-USD / 1d | rule | Quote says the Bitcoin breakout buys strength near an upper price band but gives no band period, standard-deviation width, exit rule, or short-entry rule for the extracted both direction. |
| `d66ee8fb44a53a92` | Quantified Strategies | BTC-USD / 1d | rule | Quote describes the same Bitcoin breakout with no band parameters or short-entry rule; the extracted short direction has no executable sell trigger in the quote. |
| `d984144ef4209d2f` | Quantified Strategies | SPY / 1d | rule | Quote names a three-period RSI with next-open entry and a close-based recovery exit, but gives no oversold threshold and no recovery exit level. |
| `e64e69f71fef67a9` | Quantified Strategies | SPY / 1d | rule | Quote is a portfolio-combination summary (“all five strategies share the same sell signal”); the individual strategies' entry and exit rules are not in this excerpt. |
| `f0d296ec90d2c781` | Quantified Strategies | BTC-USD / 1d | rule | Quote is an example about Bitcoin daily close cutoffs and a hypothetical buy order above an undefined level; it gives no strategy entry, exit or level definition. |
| `f7b257ac02d48bb2` | Quantified Strategies | BTC / 1d | rule | Modified Turtle study excerpt gives no breakout lookback, no long-average period and no exit rule; the cited figures are not rules. |
| `0d1e7f02ea4e3a74` | The Rumers | YM / 5m | rule | Quote describes a five-minute YM VWAP-extension trade with stop above the day's high and target at VWAP or 2:1, but gives no numeric VWAP-extension entry trigger and no entry timing; YM 5m data is now stored, so only the rule gap remains. |
| `4a2d64586f793f45` | The Rumers | META / 15m | rule | META 15m regular-session bars are now stored (2016-01-04..2026-10-23), but the rule still needs exact candle and setup definitions the engine lacks: a power-of-tower (engulfing) or John Wick (hammer/inverted hammer) candle on a 5-minute sub-timeframe, a first-15-minute opening range >= 20% of daily ATR(14), entry on a following candle breaking the candle extreme, and a target of 50-100% of the range (a range, not one number). |
| `6d2d37c2099ab0f1` | The Rumers |  /  | rule | Quote only gives a VWAP or 2:1 target and stop above the day’s high; it gives no asset, direction, entry trigger or timeframe. |
| `9d27f260b2d41899` | The Rumers | ES /  | rule | Quote gives RSI overbought at 70 near previous-high resistance but no RSI period, no numeric entry trigger, no stop distance and no timeframe; the short target is only “previous low”. |
| `e94db514f94d59e6` | The Rumers | IWM / 1h | rule | Quote only recalls buying a breakout at previous-high resistance early in the speaker's career; it gives no executable entry trigger, exit or timeframe, so stored IWM 1h data does not make this rule testable. |
| `1ba34fb5609c1898` | 投机实验室 |  / 1d | rule | Asset or timeframe is missing from the rule, so no market data can be selected. |
| `1d95ad66bb2012ee` | 投机实验室 |  / 1d | rule | Direction is missing and cannot be inferred from the entry rule. |
| `1f7d5f1e9df4a0ff` | 投机实验室 | QQQ / 5m | rule | Unsupported breakout indicator: LEVEL. |
| `4188bc31ba3ce08a` | 投机实验室 | EURUSD / 1d | rule | Entry uses a discretionary OTE/Fibonacci retracement model (0.2 and 0.5 ratio references) without the swing anchors, confirmation trigger or numeric stop/target definition; a 20-bar breakout and 2R target would guess the rule. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | rule | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |
| `daa6bc9c8d34da4d` | 投机实验室 | QQQ / 5m | rule | Entry needs order-flow/value-area signals (discount zone, low-volume gap, absorption and seller-failure low); the engine has no order-flow block and a price-action plus 20-bar breakout would guess the rule. |
| `daf9ffa034ac3465` | 投机实验室 | BTC / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `f23b2e4713493d16` | 投机实验室 | BTC / 4h | rule | ADX entry condition has no numeric threshold in the claim. |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `075f5b1c6a06b2ba` | 罗尼交易指南 | CL / 1d | rule | No existing backtest exit condition matches the claim target rule (no indicator). |
| `15a0e1be6d4ee4e7` | 罗尼交易指南 | ETH / 4h | rule | ETH 4h bars are now stored (2017-08-17..2026-12-29), but the quote only says to watch a support/resistance flip and a 61.8% Fibonacci pullback on a small timeframe; it gives no executable entry trigger, stop distance or exit. |
| `71a036839ceda9d3` | 罗尼交易指南 | BTC-USD / 4h | rule | Quote is commentary on a 4-hour descending trendline breakdown and retest; it gives no numeric entry trigger, stop or target, and the auto-generated long 20-bar low breakout contradicts the quoted breakdown context. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | rule | CL 1h bars are now stored (Yahoo CL=F 730-day window, 2024-08-07..2026-12-29), but the quote is discretionary commentary: watch a support/resistance flip near 3570 and look for a long if price retests it; it gives no executable entry trigger, stop distance or target. |
| `8e845fcbc489dd7e` | 罗尼交易指南 | BTC / 4h | rule | Direction is missing and cannot be inferred from the entry rule. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | rule | Stored CL daily bars can be resampled to weekly, but the claim does not state a weekly chart: the video title and quote talk about a small-timeframe pullback, and the same video's CL break-retest cluster is already tested at daily as 45e03c54e4d4f62c. Resampling to weekly would guess the timeframe; the quote also gives no numeric stop or target. |
| `d81a435260975a9d` | 罗尼交易指南 | GLD / 1d | rule | Quote is discretionary commentary on shorting a shallow high breakout; it gives no numeric entry trigger, stop or target, so a 20-bar breakout and 2R target would guess the rule. |

### Bands, queue and site after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | unchanged |
| PyQuant News | black | 31.23 | 7 | 3,528 | unchanged |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | unchanged |
| Quantified Strategies | black | 18.91 | 23 | 6,900 | was 18.22, 21 tested, 5,999; two new specs counted |
| The Rumers | black | 14.53 | 3 | 870 | unchanged |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.21 | 20 | 25,739 | unchanged |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: **102 pages**, 25 published channels, **59 tested claims**, **40,393 trades**, 68 tested-rule rows, 75 rule cards. Queue unchanged: **0 credible clusters waiting**; 303 clusters = 298 eligible, 131 covered, 3 black-band repeats held back, 5 incomplete, 164 waiting (all 投机实验室).



## Price-data pass (2026-12-29): missing series added, one spec unblocked and run

`data/backtest/summary.json`: **138 specs** = **66 done**, **5 no signal**, **67 blocked**, **0 not run**. Multiple-testing count: **66**. This pass added the missing free price series, reran every ready spec through `scripts/backtest/run_all.py`, and rescored. No scoring threshold or rule-text matching was loosened.

### Data added (sources, licenses, rows, dates)

Build script: `scripts/data/build_price_data_pass.py`; manifest key `price_data_pass_2026_12_29`; Parquet zstd 17. Details and sanity checks are in `docs/data.md`.

| Series | Path | Source and license | Rows | Date range |
| --- | --- | --- | ---: | --- |
| XRP daily | `data/daily/ticker=XRP/part.parquet` | Yahoo Finance via yfinance `XRP-USD`; Yahoo public data (unofficial, free) | 3,338 | 2017-11-09 .. 2026-12-29 |
| ETH-USD 4h | `data/intraday/interval=4h/symbol=ETH-USD/part.parquet` | Binance public klines `ETHUSDT` interval 4h via data-api.binance.vision; Binance public market data (free, no key) | 20,513 | 2017-08-17 04:00Z .. 2026-12-29 12:00Z |
| NQ 1m | `data/intraday/interval=1m/symbol=NQ/part.parquet` | Hugging Face `mdelcristo/NQ-F_1min_OHLCV_Parquet` (2015-2025 files); MIT | 3,666,547 | 2015-01-01 23:00Z .. 2025-07-25 02:14Z |
| CL 1h | `data/intraday/interval=1h/symbol=CL/part.parquet` | Yahoo Finance via yfinance `CL=F`, interval=1h, 730 days; Yahoo public data (unofficial, free) | 13,501 | 2024-08-07 04:00Z .. 2026-12-29 18:00Z |
| META 15m | `data/intraday/interval=15m/symbol=META/part.parquet` | HF `syncster-data/historical-market-data` META 1m resampled to regular-session 15m bars; license **other** (derived bars only) | 70,646 | 2016-01-04 14:30Z .. 2026-10-23 19:45Z |
| QQQ 5m gap fill | `data/intraday/interval=5m/symbol=QQQ/part.parquet` | existing rows kept + missing sessions derived from HF syncster QQQ 1m (license **other**, derived bars only) | 22,712 total (+13,499) | 2025-10-28 13:30Z .. 2026-12-28 20:55Z |

QQQ 5m now covers all **293 sessions** 2025-10-28..2026-12-28 (289 full 78-bar days, 4 early closes); existing rows win on overlap. Validation: `scripts/validate.py --samples` OK (samples 620 rows; daily 537 files / 4,550,446 rows; intraday 12 files / 5,397,189 rows; 0 problems). New files: no OHLC violations, no duplicate timestamps, zero-volume bars recorded (ETH 1, CL 501, QQQ 129 from existing rows, NQ 0, META 0, XRP 0). Full data: 549 files, 185.8 MB; largest file NQ 1m 39.1 MB, so no GitHub Release is needed.

### Spec unblocked and run: `4848ec3bd05ff6d4` (XRP daily, Larry Williams outside bar)

Built a ready rule card from the full stored transcript (not only the short quote): outside bar + body >= 2x prior body + close below prior low (long) or above prior high (short), next-open entry; stop at the prior bar low/high plus 0.2 * ATR(14) buffer (the reported backtest sets the buffer parameter to 1 and its default is 0.2 ATR); FPO exit at the first profitable next-day open, or the first daily close in profit if not stopped; no fixed target. `rule_source: mixed` (buffer/FPO reading stated in `basis:` and notes). Added two small engine blocks with tests (`tests/test_backtest_xrp_fpo.py`, 2 passed): stop `prev_bar_extreme_atr` and exit `fpo_exit`.

| Spec id | Channel | Trades | Win rate | Profit factor | Return | Max DD | Random pctl | IS / OOS | Counted? |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `4848ec3bd05ff6d4` | 投机实验室 | 45 | 4.44% | 0.089 | -48.05% | 49.53% | 87.0% | -47.45% / -1.14% | yes (>=20 trades) |

Run window: stored XRP daily 2017-11-09..2026-12-29. Full rerun of all 66 ready specs via `scripts/backtest/run_all.py` exited 0; all results were unchanged except the new spec and the three QQQ intraday specs that now use the filled QQQ 5m file:

| Spec id | Channel | Asset / timeframe | Before | After |
| --- | --- | --- | --- | --- |
| `cab3112311184766` | 投机实验室 | QQQ / 5m | 241 trades, -22.80%, pctl 49.5% | 603 trades, -49.14%, pctl 32.0%, max DD 49.69% |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | 50 trades, -3.72%, pctl 53.0% | 131 trades, -15.88%, pctl 32.0%, max DD 20.03% |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | 138 trades, -6.92%, pctl 67.0% | 362 trades, -43.30%, pctl 3.5%, max DD 43.87% |

### Specs that stay blocked and exact reasons

`IWM 1h` was rechecked: stored IWM 1h exists and both specs (`76c09414158d2a6f` ready/done 377 trades -36.67% pctl 53.0%; `c6efdd89a6679b01` duplicate) are unchanged; `e94db514f94d59e6` is still rule-blocked (no executable entry). No data-only blocked spec remains after this pass.

| Spec id | Channel | Asset / timeframe | Blocker | Exact reason |
| --- | --- | --- | --- | --- |
| `4a2d64586f793f45` | The Rumers | META / 15m | rule | META 15m now stored, but the rule needs a 5-minute sub-timeframe pattern (power-of-tower engulfing or John Wick hammer), first-15-minute range >= 20% of daily ATR(14), entry break and a 50-100% range target; the candle definitions and target range are not numeric and no META 5m file is stored. |
| `15a0e1be6d4ee4e7` | 罗尼交易指南 | ETH / 4h | rule | ETH 4h now stored, but the quote only says support/resistance flip + 61.8% Fibonacci pullback on a small timeframe; no entry trigger, stop distance or exit. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | rule | CL 1h now stored (Yahoo 730-day window 2024-08-07..2026-12-29), but the quote is discretionary commentary around a ~3570 support retest; no numeric trigger, stop or target. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | rule | Stored CL daily can be resampled to weekly, but the claim is not weekly (video talks about small-timeframe pullback; same video's CL break-retest is tested at daily as `45e03c54e4d4f62c`); weekly resampling would guess the timeframe, and the quote gives no numeric stop/target. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | both | NQ 1m stored for 2015-01-01..2025-07-25 from HF (MIT), but 2026 and 30s NQ bars are still missing; the rule also needs Fibonacci 23.6% entry / 38.2% target plus MACD fast-line + RSI + volume divergence blocks that the engine lacks. |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | both | QQQ 1m still covers only 2026-01-12..2026-12-28 with 2026-02-02 and 2026-02-03 missing; HF syncster QQQ 1m covers them but its license "other" forbids copying raw 1m bars; order-flow/options data is absent and the plain IVB version needs a value-area/POC volume-profile block. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | both | QQQ 5m gap is now filled (293 sessions), but the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) 5m volume, which is not stored and no free source was found (syncster has NQ, not MNQ; NQ volume is not MNQ volume); the rule also needs order-flow footprint/delta absorption, value-area/POC and options GEX levels the engine lacks. |

### Bands and queue after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | unchanged |
| PyQuant News | black | 31.23 | 7 | 3,528 | unchanged |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | unchanged |
| Quantified Strategies | black | 18.22 | 21 | 5,999 | unchanged |
| The Rumers | black | 14.53 | 3 | 870 | was black 20.55, 3 tested, 565 trades; QQQ 1h/15m rerun on filled QQQ 5m |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.21 | 20 | 25,739 | was black 2.38, 19 tested, 25,332 trades; new XRP result counted |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: **100 pages**, 25 published channels, 57 tested claims, 39,492 trades, 66 tested-rule rows, 73 rule cards. Queue unchanged: 0 credible clusters waiting; 303 clusters = 298 eligible, 131 covered, 3 black-band repeats held back, 5 incomplete, 164 waiting (all 投机实验室). Blocked totals: **60 rule, 4 indicator, 3 both, 0 data**.


## Unblocking pass (2026-12-29): repeated engine blocks, data gaps, FOMC calendar

`data/backtest/summary.json`: **138 specs** = **65 done**, **5 no signal**, **68 blocked**, **0 not run**. Multiple-testing count: **65**. This pass added the repeated engine blocks, five data series, an FOMC decision-date calendar, reran all 8 old blocked specs that became ready, and built **27 new specs** (2 ready, 25 blocked) covering the remaining credible clusters. No scoring threshold or rule-text matching was loosened.

### Engine and data additions

- Monthly and weekly resampling (10-month MA and weekly RSI(2) rules), with partial buckets kept and counted; `pair_flip` two-position block (long SPY / short TLT, stated opening leg, one position per leg, costs and random control); `vix_term_entry`/`vix_term_exit` (VIX vs VIX3M term structure with SPY RSI and VIXY short legs); `fomc_entry` with `time_of_day_exit` at 13:00 ET; `linreg_hook` (3-period linear-regression slope of typical price, red candle, exit above 5-period SMA). Tests: `tests/test_backtest_resample_pair_fomc.py` (10 passed).
- Data added (Parquet zstd 17): VIX daily 9,343 rows 1990-01-02..2026-12-22 (Hugging Face `thillsss/SPX-MES-VIX-data/VIX_daily.txt`); VIXY daily 4,020 rows 2011-01-04..2026-12-29; VIX3M daily 5,146 rows 2006-07-17..2026-12-29; IWM 1h 5,047 rows 2024-02-01..2026-12-29; YM 5m 13,305 rows 2026-10-19..2026-12-29 (last four via Yahoo/yfinance). Build script: `scripts/data/build_added_series.py`; manifest has `added_series_2026_12_29`.
- FOMC calendar: `config/fomc_decision_dates.json`, 48 decision dates 2021-2026. Source: Federal Reserve Board, FOMC meeting calendars, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (retrieved 2026-12-29). Decision date is the second (final) day of each scheduled meeting; no dates were guessed.
- Defaults added: `MULTI_DAY_LOW_LOOKBACK = 5`, `FOMC_EXIT_TIME_ET = "13:00"`; documented in `docs/backtest-methods.md`.

### Reruns of old blocked specs that became ready (8) and newly ready credible specs (2)

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `6402cb3dff051450` | Quantified Strategies | SPY / monthly | 24 | +85.46% | 83.5% | yes (default) |
| `fd12780896a2a9cc` | Quantified Strategies | SPY / weekly | 75 | +18.08% | 63.0% | yes (default) |
| `3036b5f78d82e0a8` | PyQuant News | SPY/TLT / 1d pair | 586 | -39.43% | 15.0% | yes (literal) |
| `c0db376fafd2b387` | PyQuant News | SPY/TLT / 1d pair | 586 | -39.43% | 15.0% | no, duplicate of `3036b5f78d82e0a8` |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | 377 | -36.67% | 53.0% | yes (default) |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | 377 | -36.67% | 53.0% | no, duplicate of `76c09414158d2a6f` |
| `7388f86b6412614c` | The Algorithmic Advantage | VIXY / 1d | 196 | +43.94% | 92.5% | yes (default) |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY / 5m | 0 | — | — | no signal (`status: no_signal`, `signal_count: 0`) |
| `02ed90d7d29b6c2f` | Quantified Strategies | IWM / 1d | 27 | -5.40% | 33.0% | yes (default) |
| `72f7f1619a73a26d` | Algomatic Trading Database | QQQ / 1d | 373 | -35.73% | 51.5% | yes (default) |

`b7a254a0e673c208` (FOMC SPY 5m) had 0 trades in the stored 60-session SPY 5m window: the prior close on Oct 27 (769.72) was not at the 5-day closing low and Dec 8 (724.35) was not at the 5-day closing low, so no entry signal fired. It is recorded as no-signal, not blocked. The pair and IWM duplicates stay in the files but the scorecard counts one test each.

### Bands and queue after the pass

| Channel | Band | Score | Tested claims | Trades | Change |
| --- | --- | ---: | ---: | ---: | --- |
| The Algorithmic Advantage | gray | 58.13 | 1 | 196 | first tested claim (was gray, 0) |
| PyQuant News | black | 31.23 | 7 | 3,528 | was black 38.08, 6 tested, 2,942 |
| Algomatic Trading Database | gray | 24.39 | 2 | 807 | was gray 27.46, 1 tested, 434 |
| The Rumers | black | 20.55 | 3 | 565 | was gray 36.17, 2 tested, 188; now 3 claims, still credible through red forward band |
| Quantified Strategies | black | 18.22 | 21 | 5,999 | was black 17.71, 18 tested, 5,873 |
| 罗尼交易指南 | black | 6.95 | 3 | 2,353 | unchanged |
| 投机实验室 | black | 2.38 | 19 | 25,332 | unchanged |
| HangukQuant Research | gray | — | 0 | 0 | unchanged |

Thresholds unchanged. Forward bands rebuilt and unchanged. Site rebuilt: 99 pages, 25 published channels (includes the 9 promoted channels from the parallel promotion pass), 56 tested claims, 38,780 trades, 65 tested-rule rows, 72 rule cards. Multiple-testing count 65; scorecard tested claims 56 after duplicates and <20-trade exclusions.

Credible queue after the run: **0 complete clusters waiting** (Algomatic 0, Algorithmic Advantage 0, PyQuant 0, Quantified 0, The Rumers 0, Hanguk 0). Queue totals: 303 clusters = 298 eligible; 131 already covered by a spec; 3 black-band repeats held back; 5 incomplete; 164 waiting, all 投机实验室 (non-credible, 8-rule cap). The 68 blocked specs below are not results.

### Blocked specs after the pass (68)

The 8 old blocked specs above were unblocked and run; 4 old specs had their data gap resolved but stay rule-blocked (`0d1e7f02ea4e3a74`, `34886288fa24e0e4`, `3752d7c70de0ed63`, `e94db514f94d59e6`). The remaining 43 old blocked specs are the tables below minus those 8. New blocked specs: **25** (2 data, 23 rule).

New blocked specs from this pass:

| Spec id | Channel | Asset / timeframe | Why it stays blocked |
| --- | --- | --- | --- |
| `075f5b1c6a06b2ba` | Quantified Strategies | CL / 1d | No existing exit block matches the claim target rule. |
| `15a0e1be6d4ee4e7` | The Rumers | ETH / 4h | No stored ETH 4h bars. |
| `1ba34fb5609c1898` | Quantified Strategies | none / 1d | Asset or timeframe missing from the rule. |
| `1d95ad66bb2012ee` | Quantified Strategies | none / 1d | Direction missing and cannot be inferred. |
| `1f7d5f1e9df4a0ff` | Quantified Strategies | QQQ / 5m | Unsupported breakout indicator LEVEL. |
| `2d7fd8dac1e3bcf9` | Quantified Strategies | BTC / 1h | Entry is a generic mention with no executable condition. |
| `4188bc31ba3ce08a` | PyQuant News | EURUSD / 1d | Discretionary OTE/Fibonacci entry without swing anchors, trigger or numeric stop/target. |
| `4848ec3bd05ff6d4` | Quantified Strategies | XRP / 1d | No stored daily XRP data. |
| `55bcb5a8210b6a6d` | Quantified Strategies | AAPL / 1d | Entry is a generic mention with no executable condition. |
| `5f20080ff1a1c2b7` | Quantified Strategies | QQQ / 1d | Nasdaq-100 inclusion needs an additions calendar and constituent data; N is not stated. |
| `71a036839ceda9d3` | Quantified Strategies | BTC-USD / 4h | Trendline breakdown/retest commentary has no numeric trigger, stop or target. |
| `77c49dd516ddb9d9` | PyQuant News | MSFT / 1d | SMA crossover periods are not stated in the article or code. |
| `8079c398e6e3c308` | Quantified Strategies | SPY / 1d | Pullback-after-high description has no numeric trigger, exit or lookback. |
| `82b09a70151586df` | Quantified Strategies | BTC / 1d | Upper-band breakout has no band period/width, middle period or exit. |
| `87b46f83d5bd132c` | Quantified Strategies | QQQ / 1d | Nasdaq-100 inclusion needs an additions calendar and constituent data; N is not stated. |
| `8e845fcbc489dd7e` | Quantified Strategies | none / 1d | Direction missing and cannot be inferred. |
| `8fa4366805a035b1` | Algomatic Trading Database | GOLD / 1d | Summary of linear-regression hook has no numeric period, exit or stop; the detailed spec is `72f7f1619a73a26d`. |
| `981f993b53252bfe` | Quantified Strategies | QQQ / 1d | Nasdaq-100 inclusion needs an additions calendar and constituent data; N is not stated. |
| `9c5f8d684510157a` | Quantified Strategies | SPY / 1d | Numeric fifth-last/third-next-month rule needs a monthly last-N/next-month calendar block that the engine lacks. |
| `d0fecb79ec7e47f5` | Quantified Strategies | TLT / 1d | QQQ third-Friday open-to-close short is one item in a list; daily bars cannot model that session timing, and extracted asset is TLT. |
| `d81a435260975a9d` | Quantified Strategies | GLD / 1d | Discretionary shallow high breakout short has no numeric trigger, stop or target. |
| `daa6bc9c8d34da4d` | Quantified Strategies | QQQ / 5m | Needs order-flow/value-area signals not in the engine. |
| `daf9ffa034ac3465` | Quantified Strategies | BTC / 1d | Entry describes market behavior but no executable action. |
| `e64e69f71fef67a9` | Quantified Strategies | SPY / 1d | Portfolio-combination summary; individual entry/exit rules are not in the excerpt. |
| `f23b2e4713493d16` | Quantified Strategies | BTC / 4h | ADX entry condition has no numeric threshold. |

Blocked totals: **56 rule, 4 indicator, 8 data**. Full old tables (51 blocked before this pass) are kept below; their 43 still-blocked specs remain accurate except for the 4 wording updates noted above.

## Owner-policy pass (2026-12-29, credible creators uncapped, batch cap 40)

`data/backtest/summary.json`: **111 specs** = **56 done**, **4 no signal**, **51 blocked**, **0 not run**. Multiple-testing count: **56** (was 41). This pass added **40 new spec files** (15 ready + 25 blocked) from credible creators, front of the queue first, within the new batch cap of 40. No scoring threshold, forward rule or rule-text match changed.

Policy now in `src/backtest/priority.py`, `src/claims/cluster.py` and `scripts/backtest/make_specs.py`: credible creators (forward band red at any horizon, or gray/red backtest band) have no per-channel cap; non-credible creators (black backtest band and no red forward band) keep the 8-rule cap, new ideas only, and black-band repeats held back; batch cap **40**; a black creator can earn more tests if its forward band turns red. Owner rule: "If a youtuber is credible, do test them all. If a YouTuber is non-credible, you can just ignore some claims and only test a few you feel useful."

Bands after this pass (thresholds unchanged): Quantified Strategies stays **black**, score 17.71 (was 22.12), tested claims **18** (was 7), trades **5,873**; PyQuant News moves **gray to black**, score 38.08 (was 41.87), tested claims **6** (was 3), trades **2,942**; Algomatic Trading Database stays **gray**, now first score 27.46 with **1** tested claim (434 trades); The Rumers stays **gray** 36.17 (2 tested, 188 trades); The Algorithmic Advantage and HangukQuant Research stay **gray** with 0 tested claims; 罗尼交易指南 stays **black** 6.95 (3 tested, 2,353 trades); 投机实验室 stays **black** 2.38 (19 tested, 25,332 trades). Forward bands were rebuilt and are unchanged.

Credible creators after the run: Algomatic Trading Database (gray, forward red), PyQuant News (black, forward red), Quantified Strategies (black, forward red), The Algorithmic Advantage (gray, forward red), The Rumers (gray, forward red), HangukQuant Research (gray, no forward red). Non-credible: 罗尼交易指南 (black), 投机实验室 (black). PyQuant and Quantified stay credible through their red forward bands even though their backtest band is black.

### New ready specs run (all 15 use the documented default path and show the badge)

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `709048237771f867` | Quantified Strategies | SPY / 5m | 47 | +2.08% | 86.0% | yes |
| `cbc040232b8f111b` | Quantified Strategies | QQQ / 1d | 524 | -45.90% | 39.0% | yes |
| `26d5c0d8ef27f1b8` | Quantified Strategies | GLD / 1d | 419 | -33.44% | 30.0% | yes |
| `02c4ae01b95ce445` | Quantified Strategies | QQQ / 1d | 542 | +53.59% | 93.5% | yes |
| `7d2de03051f4a2d0` | Quantified Strategies | SPY / 1d | 77 | +222.61% | 46.5% | yes |
| `fd06d3e616e2bb2a` | Quantified Strategies | SPY / 1d | 439 | -28.96% | 31.0% | yes |
| `3ace55e26575b86a` | PyQuant News | AAPL / 1d | 28 | +441.11% | 92.0% | yes |
| `06844373f85010dc` | Quantified Strategies | SPY / 5m | 25 | -2.87% | 58.5% | yes |
| `bb98d46fa212b651` | Quantified Strategies | SPY / 1d | 484 | -17.97% | 49.5% | yes |
| `7be39b3ee9ba48ff` | PyQuant News | BTC-USD / 1h | 269 | +319.74% | 97.5% | yes |
| `9b3a1574f91f43b8` | PyQuant News | SPY / 1d | 634 | -52.18% | 11.0% | yes |
| `9d140ae408cb2c8f` | Algomatic Trading Database | QQQ / 1d | 434 | -25.96% | 57.0% | yes |
| `84c78c47223708f7` | Quantified Strategies | GLD / 1d | 51 | +161.27% | 77.5% | yes |
| `5e4f11c7bcf7390a` | Quantified Strategies | GLD / 1d | 289 | -11.79% | 62.5% | yes |
| `8779212a84a2c555` | Quantified Strategies | SPY / 1d | 142 | +292.16% | 45.5% | yes |

All 15 have at least 20 trades, so all 15 count. The two SPY 5m opening-range specs use stored SPY 5m bars (60 sessions, 2026-10-02..2026-12-28); the GLD specs use Yahoo GLD as the stored gold daily proxy; the BTC 1h spec uses stored Binance BTC bars. The rest use stored daily SPY, QQQ or AAPL bars.

### New blocked specs (25)

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `992699b95352972a` | Quantified Strategies | QQQ / 1d | rule | Quote lists three different QQQ short studies without numeric RSI thresholds, trend/volume filters or calendar exit. |
| `6402cb3dff051450` | Quantified Strategies | SPY / 1d | rule | Rule uses monthly closes and a 10-month MA; engine has no monthly resampling, daily bars would change the rule. |
| `d984144ef4209d2f` | Quantified Strategies | SPY / 1d | rule | Three-period RSI next-open study gives no oversold threshold and no recovery exit level. |
| `0e1ebac63e564586` | Quantified Strategies | ES / 1d | rule | Gap-fade discussion names an ES gap-down reversal but gives no entry, stop or exit. |
| `1964df721b64778a` | Quantified Strategies | TLT / 1d | rule | Weak-Monday low-IBS pullback gives no eligible weekday, IBS threshold, timing or lookback. |
| `9d27f260b2d41899` | The Rumers | ES / none | rule | RSI 70 near resistance gives no RSI period, entry trigger, stop distance or timeframe. |
| `368b44bc7323a92d` | Quantified Strategies | QQQ / weekly | rule | Ranking by 52-week-high distance gives no entry threshold, holding period, exit or rebalance rule. |
| `58ab545adf0dfe81` | Quantified Strategies | SPY / 5m | rule | 5-minute opening-range description gives no short entry, stop, target or exit. |
| `070a4f933a35ffed` | Quantified Strategies | SPY / 1d | rule | “RSI 9 is simply the best level” gives no entry threshold or direction; RSI(2) exit lookback missing. |
| `6d2d37c2099ab0f1` | The Rumers | none / none | rule | Only a VWAP/2:1 target and stop above the day’s high; no asset, direction, entry or timeframe. |
| `d107a6244f95cd06` | Quantified Strategies | BTC-USD / 1d | rule | Bitcoin upper-band breakout gives no band period/width, exit rule or short-entry rule. |
| `d66ee8fb44a53a92` | Quantified Strategies | BTC-USD / 1d | rule | Same Bitcoin breakout with no band parameters or executable short trigger. |
| `aabf672662394194` | Quantified Strategies | BTC-USD / 1d | rule | Bitcoin upper-band breakout with middle-average exit gives no band/MA periods or exit threshold. |
| `7c1be617e41ab824` | Quantified Strategies | SPY / 1d | rule | Names SPY afternoon momentum with distance-to-average filter, then text switches to Bitcoin with no SPY rule. |
| `12dbe5d5ce9a591c` | Quantified Strategies | QQQ / 1d | rule | Summarizes four QQQ strategies without entry, exit or calendar rules. |
| `1a738d761dc090f6` | Quantified Strategies | SPY / 1d | rule | Mixes a 20-day EMA study and an SMA downward-cross study with no SMA periods or clear choice. |
| `3036b5f78d82e0a8` | PyQuant News | SPY / 1d | rule | Monthly long-SPY/short-TLT flip needs two simultaneous positions and a defined opening leg. |
| `f0d296ec90d2c781` | Quantified Strategies | BTC-USD / 1d | rule | Bitcoin daily-cutoff example gives no strategy entry, exit or level definition. |
| `ab029c390a2674bd` | Algomatic Trading Database | QQQ / 1d | indicator | ProRealCode RSI Divergence [3,40,70,20] plot and ±1 exit are not defined in the quote. |
| `e94db514f94d59e6` | The Rumers | IWM / 1h | data | No stored 1h data for IWM. |
| `7388f86b6412614c` | The Algorithmic Advantage | VIX ETF / 1d | data | Needs VIX term-structure series and short VIX ETF bars, neither stored. |
| `3752d7c70de0ed63` | Quantified Strategies | SPY / 1d | both | VIX breakout has no window/threshold; no VIX series; 11:30 exit needs SPY intraday bars. |
| `0d1e7f02ea4e3a74` | The Rumers | YM / 5m | both | YM 5m VWAP-extension trade has no numeric entry trigger; YM 5m data not stored. |
| `fd12780896a2a9cc` | Quantified Strategies | SPY / weekly | both | Weekly RSI study gives no RSI threshold or price-exit rule; no weekly yahoo bars. |
| `b7a254a0e673c208` | The Algorithmic Advantage | SPY / 1d | both | Fed-day trade needs FOMC dates and next-day intraday SPY bars; “multi-day low” unstated. |

Blocked new specs by blocker: **18 rule**, **1 indicator**, **2 data**, **4 both**.

### Queue after the pass

`docs/test-priority.md`: **303** clusters total, **298** complete, **191** waiting, **104** already covered by an existing spec, **3** black-band repeats held back (all 投机实验室), **5** incomplete. Waiting per creator: Algomatic Trading Database **2**, The Algorithmic Advantage **0**, PyQuant News **3**, Quantified Strategies **9**, The Rumers **0**, HangukQuant Research **0**, 罗尼交易指南 **5**, 投机实验室 **172**. Incomplete per creator: Algomatic **2**, PyQuant **1**, Quantified Strategies **2**, others **0**. The 191 waiting includes non-credible channels; credible creators have **14** complete clusters left waiting (Algomatic 2, PyQuant 3, Quantified 9) because the 40-spec batch cap was reached this run. The next run can build those 14 without a per-channel cap; non-credible creators keep their 8-rule cap and new-ideas-only holdback.

Site rebuilt: **80 pages**, **16 channels**, **49 tested claims**, **37,122 trades**, **56 tested-rule rows**, **62 rule cards**. No new data source was added and no look-ahead was used. Fees and slippage stay on. Engine blocks added: `williams_r`, `bollinger_breakout`, `zscore`, `momentum_cross`, `weekday_pullback`, `opening_range_breakout`, `williams_r_exit`, `bollinger_exit`, `zscore_exit`, `session_end_exit`, plus `prev_high_exit.lookback`; tests in `tests/test_backtest_extra_blocks.py`. Full pytest and `scripts/validate.py --samples` passed.

## Priority-queue pass (2026-12-29, after cross-video idea dedup)

`data/backtest/summary.json`: **71 specs** = **41 done**, **4 no signal**, **26 blocked**, **0 not run**. Multiple-testing count: **41** (was 34). This pass added **20 new spec files** (7 ready + 13 blocked) from the front creators, within the unchanged caps (8 per channel, 20 total). No scoring threshold, cap, or forward rule changed.

Bands after this pass (thresholds unchanged): **no channel changed band**. Quantified Strategies stays **black**, score 22.12 (was 18.35), tested claims 7 (was 5), trades 2,834. PyQuant News stays **gray**, now with 3 tested claims and score 41.87 (was 0 tested claims, no score; 41.87 is between the 40 black and 65 red thresholds). The Rumers stays gray with 2 tested claims; Algomatic Trading Database, The Algorithmic Advantage and HangukQuant Research stay gray with 0 tested claims. Forward bands were rebuilt and are unchanged.

Front creators that moved: Quantified Strategies (5 to 7 tested claims, score 18.35 to 22.12, still black) and PyQuant News (0 to 3 tested claims, first real score 41.87, still gray). Algomatic Trading Database, The Algorithmic Advantage and The Rumers added no new tested claim this pass.

### New ready specs run (all 7 use the documented default path and show the badge)

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `1d4909dc59397bb2` | Quantified Strategies | QQQ / 1d | 323 | -19.08% | 63.5% | yes |
| `c495056adf96b2e5` | Quantified Strategies | SPY / 1d | 682 | -24.60% | 53.0% | yes |
| `bc70096a4b6f2493` | Quantified Strategies | SPY / 1d | 17 | -1.33% | 47.0% | no (<20 trades) |
| `35f79339ad39c787` | PyQuant News | AAPL / 1d | 395 | -61.36% | 1.0% | yes |
| `1f8dcaf0f4b7d1c0` | PyQuant News | AAPL / 1d | 1,527 | -100.00% | 1.0% | yes |
| `318537e983c70a24` | PyQuant News | BTC-USD / 1d | 9 | -9.06% | 9.5% | no (<20 trades) |
| `2e947d69150d8010` | PyQuant News | SPY / 1d | 89 | +29.64% | 33.0% | yes |

Small engine blocks added with tests for real rules: entry `ema_vs_past`, `rolling_vwap_discount`, `demarker`, `close_lowest`; exit `rsi_exit`, `macd_cross_exit`, `ma_cross_exit`, `prev_high_exit`. Also fixed walk-forward split time rounding for daily files stored as `datetime64[s]`. No default value was added to change a stated rule; defaults cover only unstated stop, entry timing, missing exit (5-bar hold) or example MA/MACD settings and are listed in each spec's `defaults:` map.

### New blocked specs (13, not tested)

| Spec id | Channel | Blocker | Reason |
| --- | --- | --- | --- |
| `a007832cdf55d720` | Quantified Strategies | rule | Entry needs a band defined earlier in the article; the band formula/value is not in the claim. |
| `b20b3bed1dd401f8` | Quantified Strategies | rule | Entry says "buys weakness" with no numeric RSI threshold or executable entry. |
| `f7b257ac02d48bb2` | Quantified Strategies | rule | Modified Turtle excerpt gives no breakout lookback, long-average period or exit. |
| `34886288fa24e0e4` | Quantified Strategies | data | VIX breakout threshold is not stated and VIX data is not stored; exit is 11:30 on entry day. |
| `9ff1a89390a267ad` | Quantified Strategies | rule | Mixes two opposite SMA-cross studies with unstated SMA periods and holding-period length. |
| `e7c0dd3354c26112` | PyQuant News | rule | Extracted text is code-template prose with no entry price, signal or exit. |
| `99f40652e5f09068` | PyQuant News | rule | Long-term SMA period is not stated; extracted quote stops at short_period 50. |
| `c0db376fafd2b387` | PyQuant News | rule | Trades long TLT and short SPY at the same time; engine supports one position per spec. |
| `3122c5dca91047d0` | Algomatic Trading Database | indicator | Custom ProRealCode RSI Divergence indicator [3, 40, 70, 20]; no such block. |
| `4db51ce26cac1524` | Algomatic Trading Database | rule | Bullet summary only; no numeric entry, exit, stop or timeframe. |
| `6bfc9527805424f0` | Algomatic Trading Database | indicator | Needs MACD histogram hook and Hull Moving Average; engine has neither. |
| `e6f037e942fc87b0` | Algomatic Trading Database | indicator | Custom ProRealCode RSI Divergence indicator [3, 40, 70, 20]; no such block. |
| `f6f28751b9f7c62d` | Algomatic Trading Database | rule | Exit says high "X days ago"; X is a placeholder, not a number. |

### Clusters still waiting per channel (after this pass)

- Algomatic Trading Database: 4 waiting (plus 2 incomplete, 6 already covered by specs including blocked ones)
- The Algorithmic Advantage: 2 waiting
- PyQuant News: 7 waiting (plus 1 incomplete)
- Quantified Strategies: 37 waiting (plus 16 black-band repeats held back, 2 incomplete)
- The Rumers: 4 waiting
- HangukQuant Research: 0 waiting
- 罗尼交易指南: 5 waiting (plus 7 black-band repeats held back)
- 投机实验室: 172 waiting (plus 26 black-band repeats held back)

Total waiting: **231**; already tested clusters: **18**; black-band repeats held back: **49**; incomplete: **5**.

---


## Status after the default-interpretation pass (previous run)

`data/backtest/summary.json`: **51 specs** = **34 done**, **4 no signal**, **13 blocked**, **0 not run**. Multiple-testing count: **34** (was 23).

Tested claims by channel (from `data/scorecards/index.json`, counted claims only): Quantified Strategies 5, 投机实验室 19 (8 used defaults), 罗尼交易指南 3 (0 counted defaults; `38c841fa9b3a680e` has 11 trades and is not counted), The Rumers 2 (both used defaults), The Algorithmic Advantage 0, Algomatic Trading Database 0, HangukQuant Research 0, PyQuant News 0. Total tested claims: **29** (was 19). Total counted trades: **29,702** (was 10,196).

Bands after this pass (thresholds unchanged): Quantified Strategies black 18.35; 投机实验室 black 2.38 (was 13.52; 8 default claims counted); 罗尼交易指南 black 6.95 (unchanged, 38c default claim had fewer than 20 trades); The Rumers gray 36.17 with 2 tested claims (needs at least 3). The other four zero-claim channels stay gray because this repo has no blocked specs of these two causes for them.

## Default-interpretation batch: 11 specs unblocked and run

All 11 used `interpretation: default` with a visible `defaults:` map. The 9 rule-ambiguity specs kept their extracted asset/timeframe. The 2 missing-asset The Rumers specs used QQQ (the channel's usual asset: 62 stored claims) with the spec timeframe (15m and 1h, resampled from stored QQQ 5m); the 3 missing-asset 投机实验室 stock/price-action specs defaulted to SPY daily and say so in the spec and rule card. Costs/stops stay on: 0.05% fee per side, 1 tick slippage, 1% risk, 1x cap, 200 random runs.

| Spec id | Channel | Asset / timeframe | Trades | Return | Random pctl | Counted? | Band effect |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `095734a56b55dcf5` | 投机实验室 | BTC-USD / 1d | 166 | -29.66% | 13.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `38c841fa9b3a680e` | 罗尼交易指南 | BTC-USD / 4h | 11 | +1371.50% | 53.5% | no (<20 trades) | stays black; score 6.95; this claim not counted (<20 trades) |
| `46fa43b22ad6b20d` | 投机实验室 | BTC-USD / 1h | 88 | -13.44% | 20.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `609b561528766b13` | 投机实验室 | BTC-USD / 15m | 12360 | -100.00% | 0.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `6d2989961b8af214` | 投机实验室 | SPY / 1d | 869 | -70.21% | 21.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `934503589fb9492a` | 投机实验室 | BTC-USD / 5m | 4107 | -99.35% | 0.0% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `67fe9990807db390` | 投机实验室 | SPY / 1d | 450 | -8.15% | 8.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `ac6a588f1f217c38` | 投机实验室 | SPY / 1d | 375 | -32.68% | 6.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | 138 | -6.92% | 67.0% | yes | stays gray; score 36.17, 2 tested claims (<3), 2 default |
| `c89b981149f808b9` | 投机实验室 | SPY / 1d | 903 | -88.20% | 11.5% | yes | stays black; score 2.38, 19 tested claims, 8 default |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | 50 | -3.72% | 53.0% | yes | stays gray; score 36.17, 2 tested claims (<3), 2 default |

## Full spec table (51 specs)

| Spec id | Channel | Asset / timeframe | Status | Trades | Return | Random pctl | Interpretation | One-line result or reason |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `93f4fb89a10d5b58` | 投机实验室 | BTC-USD / 1d | done | 137 | +14.89% | 96.0% | literal | 137 trades, return +14.89%, random percentile 96.0% |
| `90d132fdb617a4eb` | 罗尼交易指南 | BTC-USD / 4h | done | 391 | -8.46% | 95.0% | literal | 391 trades, return -8.46%, random percentile 95.0% |
| `c2b4d90956af2376` | 投机实验室 | BTC-USD / 1d | done | 64 | +4.76% | 93.0% | literal | 64 trades, return +4.76%, random percentile 93.0% |
| `943188fcdb64b070` | Quantified Strategies | USO / 1d | done | 247 | +16.07% | 92.5% | literal | 247 trades, return +16.07%, random percentile 92.5% |
| `44180427e6edbc57` | 投机实验室 | BTC-USD / 4h | done | 1 | +1.54% | 82.5% | literal | 1 trades, return +1.54%, random percentile 82.5% |
| `6c1d84ff8f2ff1fb` | 投机实验室 | BTC-USD / 4h | done | 1 | +1.54% | 82.5% | literal | 1 trades, return +1.54%, random percentile 82.5% |
| `16de0bd7621a1d1e` | 投机实验室 | BTC-USD / 4h | done | 507 | +84.04% | 78.0% | literal | 507 trades, return +84.04%, random percentile 78.0% |
| `526f7564a50744c0` | Quantified Strategies | GLD / 1d | done | 23 | +17.34% | 78.0% | literal | 23 trades, return +17.34%, random percentile 78.0% |
| `242f92a1d357b3f2` | 投机实验室 | TSLA / 1d | done | 35 | +28.31% | 75.5% | literal | 35 trades, return +28.31%, random percentile 75.5% |
| `447493867ff60685` | 投机实验室 | TSLA / 1d | done | 35 | +28.31% | 75.5% | literal | 35 trades, return +28.31%, random percentile 75.5% |
| `0ab8021fcb04eb4d` | 罗尼交易指南 | CL / 1d | done | 1199 | -98.64% | 73.5% | literal | 1199 trades, return -98.64%, random percentile 73.5% |
| `1b3648078f29bd3e` | Quantified Strategies | SPY / 1d | done | 33 | +8.45% | 67.0% | literal | 33 trades, return +8.45%, random percentile 67.0% |
| `c00eaa4cf140ac2b` | The Rumers | QQQ / 15m | done | 138 | -6.92% | 67.0% | default | 138 trades, return -6.92%, random percentile 67.0% |
| `a5db66a995619ea6` | 投机实验室 | BTC-USD / 4h | done | 271 | -13.50% | 66.5% | literal | 271 trades, return -13.50%, random percentile 66.5% |
| `f4e64b9a6d77dce8` | 投机实验室 | BTC-USD / 1d | done | 51 | +0.98% | 65.0% | literal | 51 trades, return +0.98%, random percentile 65.0% |
| `38c841fa9b3a680e` | 罗尼交易指南 | BTC-USD / 4h | done | 11 | +1371.50% | 53.5% | default | 11 trades, return +1371.50%, random percentile 53.5% |
| `f5f88f2fee09ca7b` | The Rumers | QQQ / 1h | done | 50 | -3.72% | 53.0% | default | 50 trades, return -3.72%, random percentile 53.0% |
| `cab3112311184766` | 投机实验室 | QQQ / 5m | done | 241 | -22.80% | 49.5% | literal | 241 trades, return -22.80%, random percentile 49.5% |
| `1162491b1c5cf85a` | Quantified Strategies | SPY / 1d | done | 1126 | -73.67% | 45.0% | literal | 1126 trades, return -73.67%, random percentile 45.0% |
| `0ea51420353dde27` | 投机实验室 | BTC-USD / 15m | done | 3272 | -96.56% | 44.0% | literal | 3272 trades, return -96.56%, random percentile 44.0% |
| `df5415f05762e4e7` | 投机实验室 | BTC-USD / 1d | done | 1260 | +34.28% | 41.5% | literal | 1260 trades, return +34.28%, random percentile 41.5% |
| `2aa9e63198d017e3` | 投机实验室 | BTC-USD / 1h | done | 131 | -13.93% | 36.5% | literal | 131 trades, return -13.93%, random percentile 36.5% |
| `59e8a56be6858dfd` | Algomatic Trading Database | SPY / 1d | done | 2 | -0.31% | 34.0% | literal | 2 trades, return -0.31%, random percentile 34.0% |
| `6d2989961b8af214` | 投机实验室 | SPY / 1d | done | 869 | -70.21% | 21.5% | default | 869 trades, return -70.21%, random percentile 21.5% |
| `46fa43b22ad6b20d` | 投机实验室 | BTC-USD / 1h | done | 88 | -13.44% | 20.5% | default | 88 trades, return -13.44%, random percentile 20.5% |
| `e51a061daccde2a2` | 投机实验室 | QQQ / 1d | done | 45 | -9.38% | 20.0% | literal | 45 trades, return -9.38%, random percentile 20.0% |
| `45e03c54e4d4f62c` | 罗尼交易指南 | CL / 1d | done | 763 | -93.18% | 18.0% | literal | 763 trades, return -93.18%, random percentile 18.0% |
| `095734a56b55dcf5` | 投机实验室 | BTC-USD / 1d | done | 166 | -29.66% | 13.0% | default | 166 trades, return -29.66%, random percentile 13.0% |
| `c89b981149f808b9` | 投机实验室 | SPY / 1d | done | 903 | -88.20% | 11.5% | default | 903 trades, return -88.20%, random percentile 11.5% |
| `67fe9990807db390` | 投机实验室 | SPY / 1d | done | 450 | -8.15% | 8.5% | default | 450 trades, return -8.15%, random percentile 8.5% |
| `ac6a588f1f217c38` | 投机实验室 | SPY / 1d | done | 375 | -32.68% | 6.5% | default | 375 trades, return -32.68%, random percentile 6.5% |
| `f96f6f1403e3a74a` | Quantified Strategies | SPY / 1d | done | 400 | -48.74% | 3.5% | literal | 400 trades, return -48.74%, random percentile 3.5% |
| `609b561528766b13` | 投机实验室 | BTC-USD / 15m | done | 12360 | -100.00% | 0.0% | default | 12360 trades, return -100.00%, random percentile 0.0% |
| `934503589fb9492a` | 投机实验室 | BTC-USD / 5m | done | 4107 | -99.35% | 0.0% | default | 4107 trades, return -99.35%, random percentile 0.0% |
| `36b0616e442cdbe1` | 投机实验室 | QQQ / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `458bc40e7e2b9c42` | 投机实验室 | BTC-USD / 4h | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `a705487a122f33fb` | 投机实验室 | QQQ / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `ce4a8e2b24fb74be` | 投机实验室 | BTC-USD / 1d | no_signal | 0 | — | — | literal | 0 signals, 0 trades |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | blocked | — | — | — | literal | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | blocked | — | — | — | literal | Missing stored data: QQQ 1m covers only 2026 (two 2026 sessions missing) and there is no NQ 1m, order-flow or options data; the value-area window and open/initial-balance definition also need exact fixing. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | blocked | — | — | — | literal | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | blocked | — | — | — | literal | Exit is tied to a Nasdaq-100 index-inclusion event; no historical additions calendar or constituent stock data is stored, and QQQ is not the stock being added. |
| `4a2d64586f793f45` | The Rumers | META / 15m | blocked | — | — | — | literal | No stored '15m' data for META; the engine has no intraday series for this asset. |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | blocked | — | — | — | literal | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | blocked | — | — | — | literal | Missing stored data: CME NQ futures 1m and 30s bars for 2026 are not in the repo; QQQ is not an allowed proxy. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | blocked | — | — | — | literal | No stored '1h' data for CL; the engine has no intraday series for this asset. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | blocked | — | — | — | literal | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | blocked | — | — | — | literal | No stored 'weekly' data for CL; the engine has no intraday series for this asset. |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | blocked | — | — | — | literal | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | blocked | — | — | — | literal | Missing stored data: 173 of 293 QQQ 5m sessions in 2025-10-28..2026-12-28 are absent (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) futures volume, not QQQ shares. |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | blocked | — | — | — | literal | Rule has two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec. |

## What stayed blocked (13) and why

### Order-flow or options data — 2

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `1476abb0f1665be8` | 投机实验室 | QQQ / 1m | data | Missing stored data: QQQ 1m covers only 2026 (two 2026 sessions missing) and there is no NQ 1m, order-flow or options data; the value-area window and open/initial-balance definition also need exact fixing. |
| `8477b0908b514df5` | 投机实验室 | QQQ / 5m | rule | Entry needs order-flow imbalance/IVB signals; the engine has no order-flow block, and a generic pullback block would guess. |

### Index-inclusion calendar — 1

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `4780868ba7dbd38f` | Quantified Strategies | QQQ / 1d | rule | Exit is tied to a Nasdaq-100 index-inclusion event; no historical additions calendar or constituent stock data is stored, and QQQ is not the stock being added. |

### Two sequential positions — 1

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `ccef35102b853e9f` | Quantified Strategies | USO / 1d | rule | Rule has two sequential legs (short then long) with different entry and exit times; the engine supports one position and one exit rule per spec. |

### No stored price data — 7

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `4a2d64586f793f45` | The Rumers | META / 15m | data | No stored '15m' data for META; the engine has no intraday series for this asset. |
| `76c09414158d2a6f` | The Rumers | IWM / 1h | data | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `7c516c7303459e38` | 投机实验室 | NQ / 1m | data | Missing stored data: CME NQ futures 1m and 30s bars for 2026 are not in the repo; QQQ is not an allowed proxy. |
| `7fbcd28d7060e30e` | 罗尼交易指南 | CL / 1h | data | No stored '1h' data for CL; the engine has no intraday series for this asset. |
| `b6c033757dba3b7f` | 罗尼交易指南 | CL / weekly | data | No stored 'weekly' data for CL; the engine has no intraday series for this asset. |
| `c6efdd89a6679b01` | The Rumers | IWM / 1h | data | No stored '1h' data for IWM; the engine has no intraday series for this asset. |
| `c81acb0abd8f34c9` | 投机实验室 | QQQ / 5m | data | Missing stored data: 173 of 293 QQQ 5m sessions in 2025-10-28..2026-12-28 are absent (gap 2026-01-26..2026-10-01) and the 20k-contract filter needs Micro E-mini Nasdaq-100 (MNQ) futures volume, not QQQ shares. |

### No executable entry action — 2

| Spec id | Channel | Asset / timeframe | Blocker | Why it stays blocked |
| --- | --- | --- | --- | --- |
| `0665fe0baeeda459` | 罗尼交易指南 | GOLD / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |
| `4285d4e62ac719ae` | Quantified Strategies | CL / 1d | rule | Entry sentence describes market behavior but gives no executable buy or sell action. |

## Honest limits

- Default interpretations judge our documented reading as much as the creator's claim. Every default is a named constant in `src/backtest/defaults.py`, listed with its reason in `docs/backtest-methods.md`, and shown in each spec and rule card.
- The 8 counted 投机实验室 default claims lowered that channel score (13.52 to 2.38) and kept it black; the band logic and thresholds did not change. `38c841fa9b3a680e` (11 trades) is excluded by the existing fewer-than-20-trades rule, so 罗尼交易指南 is unchanged.
- The Rumers moved from 0 to 2 tested claims (188 trades) but stays gray because the threshold needs 3 tested claims; the per-channel 8-spec cap was not touched and no new cluster was promoted.
- The Algorithmic Advantage, Algomatic Trading Database, PyQuant News and HangukQuant Research stay gray with 0 tested claims; no blocked specs in this repo belong to those channels.
- No new data source was added and no look-ahead was used. Fees and slippage stay on.
