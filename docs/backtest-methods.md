# Backtest methods and honest limits

## Credible waiting-cluster check (2027-01-02)

Built the waiting queue with `backtest.priority.build_queue` from `data/claims/clusters.json` (no re-clustering, no rule changes). Of 450 clusters (423 eligible, 297 covered, 116 waiting, 10 held back, 27 incomplete), all 116 waiting clusters are non-credible `投机实验室`; the six named creators have **0 waiting complete non-held-back clusters**: Algomatic Trading Database 14 covered + 3 incomplete, The Algorithmic Advantage 2 covered, PyQuant News 18 covered + 1 incomplete, Quantified Strategies 71 covered + 2 incomplete, The Rumers 32 covered, HangukQuant Research 0. The earlier “14 waiting” number is stale: all 14 clusters (8 done, 6 blocked) already have specs. No stored text or existing engine block supplies the missing fields for the 6 blocked historical specs or the 6 incomplete clusters, and no blocked spec among these creators matches the newer engine blocks or stored series; therefore **0 new specs were written and 0 backtests were run**. Blocks were not invented or relaxed. Counts stay 448 specs = 201 done / 2 no signal / 245 blocked; 140 counted rules; 108,299 counted trades; N = 201; passes 56 at 5 bp / 72 at 2 bp / 56 both; no channel band moved. Full details, quotes and queue table are in `docs/backtest-status.md`.

## Too-little blocked-spec audit (2027-01-02)

Audited the 11 currently blocked specs from TODO.md item 5 (the twelfth, `06510f62dace7168`, was already done/counted on 2027-01-01) against stored claim, article and transcript text and the existing engine blocks. The three named series are now stored: 5m MRVL (4,530 rows, 2026-10-07..2026-12-30), EURAUD daily (6,005 rows, 2003-12-01..2026-12-30) and NQ 15m (3,690 rows, 2026-11-01..2026-12-31), so missing series no longer explain the blocks. Every remaining spec lacks a creator-stated field or leaves options/ranges that no existing block encodes without inventing a value. Existing blocks checked: `percent_from_entry`, `close_vs_ma_exit`, `absolute_price_entry` / `absolute_price_stop` / `absolute_price_target`, and `order_block_retest`. No engine block, threshold, period, stop, target, universe or default was added; **0 new unblocks, 0 reruns**. The dated `2027-01-02` reasons and exact stored source quotes are in the specs, rule cards and `docs/backtest-status.md`. Counts stay 448 specs = 201 done / 2 no signal / 245 blocked; 140 counted rules; 108,299 counted trades; N = 201; passes 56 at 5 bp / 72 at 2 bp / 56 both. The protected `src/scoring/evidence_gaps.py` work-list steps 5-6 still name the three series as missing; those files were not edited per the hands-off rule.

## Noise-band rerun after NQ 5m tail fill (2027-01-02)

Reran only `0ad0489a1d882c31` after adding 208 free Yahoo `NQ=F` 5m bars absent from the
stored file (2026-12-31 New York session 203 bars plus 5 single missing bars), taking the
stored NQ 5m file from 843,192 to **843,400 rows**, 3,732 to **3,733 New York session dates**
and 2,979 to **2,980 full 09:30-16:00 sessions** (range 2015-01-01T23:00Z..2026-12-31T21:55Z;
100 early closes; 2,965 full sessions tradable after the 14-session warmup). The rule, block
values, defaults, sizing, tick metadata and fee rule did not change; `specs/` was not edited
(its stored notes keep the prior 843,192-bar count, while result `meta.data` and
`meta.window` show 843,400). Signals 5,765 -> **5,773** (+8), trades **1,751 -> 1,752** (+1;
new last trade signals 2026-12-31T16:00Z, enters 16:05Z, exits 18:30Z on `atr_trail_stop`).
Old -> new at 5 bp: PF 0.7618 -> **0.7619**, return -58.833% -> **-58.808%**, max DD 61.396%
-> **61.396%**, win rate 34.09% -> **34.13%**, matched-exit percentile 0.0% -> **0.0%** (raw
100.0%); at 2 bp: PF 1.0514 -> **1.0518**, return 17.462% -> **17.606%**, max DD 19.325% ->
**19.325%**, win rate 37.24% -> **37.27%**, matched-exit percentile 100.0% -> **100.0%**.
Counted: yes (1,752 >= 20); counted rules 140, counted trades 108,298 -> **108,299**, N 201,
passes 56 / 72 / 56 unchanged. Darthh/NasdaqBacktests score 13.82 -> **13.83** at 5 bp and
69.42 -> **69.47** at 2 bp, gray both. The older 12-trade result (11,013 bars) was replaced
by the 2027-01-01 full-history pass (1,751 trades) before this tail fill.

## Order-block plan blocks and stated stock universe (2027-01-01, follow-up)

The stored Whitman order-block rule now has explicit, tested fields for its plan and universe, with no defaults. `order_block_low_stop` (required `trigger: close_through_block`, `execution: next_open`) uses the block low/high from the `order_block_retest` signal bar; it ignores intrabar wicks and exits at the next open after a close through the block. `order_block_r_target` (required `r_multiple`, `trigger: close_at_target`, `execution: next_open`) sets the target at entry as entry plus/minus `r_multiple` times the planned risk (entry to block low/high); it ignores intrabar touches and exits at the next open after a close at or beyond the target. The existing `time_exit` block with `bars: 20`, `execution: next_open` covers the stated 20-trading-day holding-time exit; it is an exit limit, not an entry limit. `stock_universe` (required `block: stated_stock_list`, `count`, `symbols`) validates that the roster length equals the stated count, rejects prohibited plain futures roots, and can resolve/load stored daily OHLCV frames for every listed symbol without proxies or fetching; it is a validation/loader block only, and the single-symbol runner refuses specs that use it until a fixed-notional multi-symbol portfolio runner exists. Synthetic-bar tests are in `tests/test_backtest_order_block_plan.py` and `tests/test_backtest_stock_universe.py`. Limit: the stored post's edge case where the next open is at or below the block low is not modeled; the engine rejects an entry at or below its long dynamic stop (`skipped_invalid_stop`) so position risk stays positive, and the fixed-notional $10,000 sizing in the post also has no runner path. The follow-up does not change any threshold, cap, cost or cron; `fee8ae8a0b51d4f0` stays blocked because the stored post gives no `sizing.risk_pct` number (it states $10,000 fixed notional per trade), the exact 508-stock roster is not stated in that post, and 5 implied symbols (NET, SAP, SNOW, TEAM, ZS) lack stored daily bars.

## Wedge, order-block retest and absolute price-level blocks (2027-01-01)

Three reusable engine blocks were added for the stored wedge, order-block-retest and fixed-price claims; each requires explicit numeric fields and has synthetic-bar tests. `wedge_breakout` (required `min_bars`, `max_bars`, `min_touches`, `min_reward_risk`) defines strict one-bar reaction highs/lows inside a 15-50 bar window, connects the first and last reaction points with same-direction converging lines, and triggers long on a falling-wedge close above the upper line or short on a rising-wedge close below the lower line. `wedge_structural_stop` returns the most recent internal reaction extreme or the breakout bar extreme; `measured_move` adds/subtracts the base height (pattern high minus low) to the breakout close. It does not model the stored article's volume contraction/surge filter (no numeric threshold), the descriptive 60%-75% breakout-location note, or discretionary drawing. `order_block_retest` (required `swing_bars`, `lookback`, `invalidation_bars`) triggers on the first whole-candle return within the retest window after a confirmed swing break; it models the entry trigger, and the follow-up section above adds the dynamic block-low stop, 3R next-open target, 20-bar next-open time exit and explicit stated stock-universe block. `absolute_price_entry`, `absolute_price_stop` and `absolute_price_target` take one required positive `price` each in the asset's own quote currency; entry fires on the first fresh touch/cross (bar 0 never fires), stop and target return the exact price, and long/short ordering is validated when an absolute entry is paired with absolute stop/target. They do not infer a timeframe or express limit-order fills, multi-level ladders or discretionary entries. No defaults were added; specs whose stored claim lacks the needed number stay blocked. See `docs/backtest-status.md` for the 2027-01-01 candidate audit and results.

## Noise-band rerun on full NQ 5m history (2027-01-01)

Reran `0ad0489a1d882c31` with the same rule, block values, defaults, sizing and fee rule on the full stored NQ 5m file: **843,192 bars, 3,732 New York session dates, 2,979 full 09:30-16:00 sessions**; the first 14 full sessions warm up (2,965 full sessions tradable) and 100 early closes plus 11 other short RTH dates are excluded from the noise history. Only the spec `notes` changed (bar/session/early-close counts). Signals were 5,765 (3,222 long / 2,543 short), with 1,751 trades and `skipped_rearm` 195. Old (11,013 bars, 12 trades) -> new at 5 bp: PF 1.4781 -> 0.7618, return 1.394% -> -58.833%, max DD 2.068% -> 61.396%, random pctl 85.5% -> 100.0%, win rate 33.33% -> 34.09%; at 2 bp: PF 1.8730 -> 1.0514, return 2.125% -> 17.462%, max DD 1.890% -> 19.325%, random pctl 85.5% -> 100.0%, win rate 33.33% -> 37.24%. The rule now counts (1,751 >= 20 trades): counted rules 133 -> 134, counted trades 95,570 -> 97,321, N 195, passes 56 at 5 bp / 70 at 2 bp / 56 both. Darthh/NasdaqBacktests score 38.82 / 69.42, band gray -> gray at both costs (1 tested claim still below the 3-claim minimum). Counted totals in the sections below are the prior symbol-label audit snapshot.

## Symbol-label audit and real contract mapping (2027-01-01)

**The bug.** Some specs named a futures root in `asset` but the stored plain ticker is a stock with the same letters. Plain `CL` daily is Colgate-Palmolive stock, plain `ES` daily is Eversource Energy stock, and plain `YM` is Full Truck Alliance stock. `0ab8021fcb04eb4d` and `45e03c54e4d4f62c` (CL 1d) and `acac1e17008be39c` (ES 1d) had counted results on those wrong stock series. The audit found **14** such specs: 6 CL (2 done + 4 rule-blocked), 6 ES (1 done + 5 rule-blocked), 2 YM (both rule-blocked).

**Fix.** New `scripts/backtest/audit_symbol_labels.py` (with `scripts/backtest/audit_symbol_labels.py --json`) lists any plain futures-root label that resolves to equity; a blocked spec is accepted only when its `blocked_reason` is a dated one-line reason that says the stored series is the wrong asset. `tests/test_backtest_symbol_audit.py` catches a ready `CL` spec, proves `validate_spec` rejects such a stock-labelled futures spec, and checks every spec in the repo. `src/backtest/instruments.py` now also maps stored continuous contracts (`CL=F`, `YM=F`, `GC=F`, `SI=F`, `HG=F`, `NG=F`, `ZB=F`, `ZN=F`, `6E=F`, `6J=F` and the existing roots) to real contract ticks and classifies indices and FX separately. `scripts/backtest/make_specs.py` and `src/incremental/cards.py` map a plain colliding root to the stored contract or raise a dated wrong-asset block when the contract is not stored; `validate_spec` refuses a ready stock-labelled futures spec.

**Re-pointed specs (14, 0 newly blocked).** All real contract series needed were already stored, so all 14 were re-pointed: `CL` -> `CL=F` (6), `ES` -> `ES=F` (6), `YM` -> `YM=F` (2). The 3 done specs were rerun at 5 and 2 bp with the new contract and real tick metadata (`CL=F` tick 0.01 / $10.00 tick value, `ES=F` tick 0.25 / $12.50); fee rate, cost bps, slippage ticks, thresholds, bands and caps did not change. The 11 already-blocked specs stay blocked for their existing rule/indicator reasons (their asset fields now point to the real contract). No spec needed a new wrong-asset block.

| Spec | Contract | Trades | Cost | Old PF | New PF | Old return | New return | Old max DD | New max DD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `0ab8021fcb04eb4d` | CL=F 1d | 1199 -> 544 | 5 bp | 0.3208 | 0.8989 | -98.641% | -33.822% | 98.679% | 44.297% |
| `0ab8021fcb04eb4d` | CL=F 1d | 1199 -> 544 | 2 bp | 0.3455 | 0.9424 | -97.846% | -20.281% | 97.909% | 36.397% |
| `45e03c54e4d4f62c` | CL=F 1d | 763 -> 346 | 5 bp | 0.3713 | 0.9609 | -93.182% | -9.144% | 93.258% | 29.083% |
| `45e03c54e4d4f62c` | CL=F 1d | 763 -> 346 | 2 bp | 0.4031 | 1.0072 | -90.939% | +1.709% | 91.084% | 23.154% |
| `acac1e17008be39c` | ES=F 1d | 362 -> 348 | 5 bp | 0.6566 | 0.7652 | -46.147% | -25.051% | 50.220% | 25.519% |
| `acac1e17008be39c` | ES=F 1d | 362 -> 348 | 2 bp | 0.7459 | 0.9198 | -34.209% | -8.338% | 40.149% | 13.183% |

Random-control percentiles: `0ab...` 73.5% -> 60.5%, `45e...` 18.0% -> 60.0%, `acac...` 17.0% -> 56.0%. Counted totals: **133 counted rules, 95,570 trades (was 96,656; -1,086), N = 195 (unchanged); passes 56 at 5 bp (unchanged), 69 at 2 bp (was 68; +1 from `45e...`), 56 both (unchanged)**. Bands stay 18 gray / 6 black at both costs; no red. Checked other class collisions: `FTSE` is the stored FTSE 100 index series, `EURUSD`/`EURAUD` are stored FX series, `GOLD` uses the stored GLD proxy and `NQ`/`NQ=F` are stored futures; no other spec mismatch was found. Plain `GC`, `SI`, `HG`, `NG`, `ZB`, `ZN`, `6E` and `6J` have no specs in the repo and are handled by the audit, validation and generator rules.

## Futures tick metadata and noise-band rearm (2027-01-01)

**Real tick metadata.** `src/backtest/instruments.py` holds the contract table: NQ (`NQ`, `NQ=F`) tick 0.25 points, $5.00 tick value, $20 point value; ES (`ES=F`) 0.25 / $12.50 / $50; MNQ (`MNQ`, `MNQ=F`) 0.25 / $0.50 / $2; MES (`MES`, `MES=F`) 0.25 / $1.25 / $5. GLD ETF and ordinary equities use 0.01 / $0.01 / $1. Plain `ES` and plain `CL` stay unit-tick because the stored daily series are Eversource Energy and Colgate-Palmolive stock, not futures; the real WTI series is stored as `CL=F`. Extended contract metadata used by the symbol-label audit adds CL (`CL=F`) 0.01 / $10.00 / $1000, YM (`YM=F`) 1.0 / $5.00 / $5, GC (`GC=F`) 0.10 / $10.00 / $100, SI (`SI=F`) 0.005 / $25.00 / $5000, HG (`HG=F`) 0.0005 / $12.50 / $25000, NG (`NG=F`) 0.001 / $10.00 / $10000, ZB (`ZB=F`) 0.03125 / $31.25 / $1000, ZN (`ZN=F`) 0.015625 / $15.625 / $1000, 6E (`6E=F`) 0.00005 / $6.25 / $125000 and 6J (`6J=F`) 0.0000005 / $6.25 / $12,500,000. Spec `costs.tick_value` defaults to `tick_size * point_value` when omitted and must be positive; `validate_spec` records it and results carry `tick_size` and `tick_value` in each cost scenario. The engine uses `tick_size` for adverse slippage per fill (`slip = slippage_ticks * tick_size`) and carries `tick_value` / `point_value` in context metadata and result payloads. Because the engine sizes fixed fractional risk on price units (not contract counts), the tick value cancels in the PnL algebra; the changed outcomes come from the wider NQ tick size (0.25 vs old 0.01 points per fill). Generated specs (`scripts/backtest/make_specs.py`, `src/incremental/cards.py`) take real per-asset tick defaults.

**General rearm feature.** Optional top-level spec block `rearm: {trigger: noise_band_inside, reset_on_new_session: true}` (valid only with a `noise_band` entry block). Initial state armed. Opening a trade sets armed false. While flat and unarmed, new qualifying signals are counted as `skipped_rearm` and do not enter. While flat and unarmed, a close inside the noise band arms the next bar; the first bar of each new New York date also arms when `reset_on_new_session` is true. One position at a time and no daily trade cap are unchanged. Tests: `tests/test_backtest_rearm.py` (validation, 16-session synthetic frame old 3 vs new 2 trades, `skipped_rearm == 1`, session reset mask, optional rearm keeps old trades). In `specs/0ad0489a1d882c31.yaml` the block is enabled; the stored 5m sample had 0 skipped rearm signals, so rearm alone leaves the old 12 trades and metrics unchanged.

**Futures reruns.** 2 NQ done specs changed at 5 / 2 bp: `0ad0489a1d882c31` NQ 5m PF 1.4879 -> 1.4781 / 1.8872 -> 1.8730, return 1.415% -> 1.394% / 2.146% -> 2.125%, max DD 2.062% -> 2.068% / 1.885% -> 1.890%; `9de8c230f77bfd60` NQ 1d PF 0.3936 -> 0.3828 / 0.4342 -> 0.4219, return -25.160% -> -25.881% / -22.347% -> -23.101%, max DD 26.986% -> 27.686% / 24.261% -> 24.991%. 2 CL-labelled done specs (`0ab8021fcb04eb4d`, `45e03c54e4d4f62c`) were initially rerun unchanged because stored `CL` is Colgate-Palmolive equity data with tick 0.01; the symbol-label audit above later corrected both to `CL=F` and reran them. No threshold, band, cap or fee rule changed.


## Data-block rerun after the full 1h pass (2026-12-31)

The data-block pass was re-run over the same 40 claims, with the same script
(`scripts/data/build_data_block_series.py`) and the same inputs. The script was
run in a scratch copy and its 17 outputs were byte-identical to the stored
series (17 of 17 sha256, size and rows matched); the committed data tree was not
touched. **Old: 0 of 40 runnable. New: 0 of 40 runnable.** The old 0 was a rule-completeness result, not
a thin-data result: the stored text of every one of the 40 claims is still not a
complete executable rule (order-flow or order-block commentary, undefined
P/S1/R1 points, discretionary setups, single-trade examples). All 40 claims now
have at least one named price series stored (40 of 40; 36 of 40 have every named
series: the four ES/SPY 5m claims lack ES futures 5m because ES is the stored
Eversource stock ticker, while SPY 5m is stored). No new card, spec, result or
counted rule was made. Report: `data/backtest/data_block_rerun.json`.

| Measure | Old pass | Rerun |
| --- | ---: | ---: |
| Claims in the pass | 40 | 40 |
| Runnable claims | 0 | 0 |
| New counted rules | 0 | 0 |
| Specs re-run | 0 | 0 |
| Claims with at least one named series stored | 40 / 40 | 40 / 40 |
| Claims with all named series stored | 36 / 40 | 36 / 40 |

### Blocked and no-signal cards with a missing price-series blocker

All **100** rule cards marked blocked or no signal were checked (98 blocked, 2
no signal). **10** blocked cards had a blocked reason that named a missing price
series; **0** are now runnable and **10** stay blocked. **0 cards changed state.**
The two no-signal cards (`458bc40e7e2b9c42`, `ce4a8e2b24fb74be`) are ready specs
with stored OHLCV data and 0 trades; they have no missing-series blocker and stay
no signal.

| Card | Channel | Asset / timeframe | Still blocked: why |
| --- | --- | --- | --- |
| `2898e44b7bd296ec` | 投机实验室 | NQ / 15m | NQ 15m is now stored (2027-01-02), but the rule still needs prior-day 70% volume value-area, structure high/low, 6-tick engulfing and news-day filters that no engine block models. |
| `2e5bbcce52833469` | The Rumers | GOLD / 1h | The gold series gap is closed: GLD 1h is stored (3,492 rows) and GOLD maps to GLD. The rule still gives no numeric entry or exit levels for the candlestick zones and no engine block models them. |
| `73e9d41f62ddd389` | The Inner Circle Trader | NQ / unstated | No chart timeframe is stated; NQ 15m is now stored (2027-01-02) but the stored context is discretionary trade-review commentary with no repeatable entry trigger, stop, target or exit. |
| `838a3f34c4da7379` | 投机实验室 | ETH / 1d | The quote is a worked PEOPLE-token example and PEOPLE has no stored series (ETH-USD daily is stored but is not the quoted token). The rule also needs a discretionary volume breakout, an undefined support zone and a partial exit with no engine block or numeric threshold. |
| `860d1638fc9dc24e` | 投机实验室 | NQ / 15m | NQ 15m is now stored (2027-01-02), but the rule still needs prior-day 70% volume value-area, structure high/low, 6-tick engulfing and news-day filters that no engine block models. |
| `923ce8301b7b791b` | 投机实验室 | ETH / 1d | The quote is a worked PEOPLE-token example and PEOPLE has no stored series (ETH-USD daily is stored but is not the quoted token). The rule also needs a discretionary volume breakout, an undefined support zone and a partial exit with no engine block or numeric threshold. |
| `9ff1a89390a267ad` | Quantified Strategies | GOLD / 1d | The GOLD daily gap is served by the stored GLD daily proxy (5,561 rows). The excerpt still gives two alternative SMA crosses (downward or upward) with no chosen study, so no single rule can be built without guessing. |
| `ae4dc0b24e53887c` | The Rumers | GOLD / 1h | The gold series gap is closed: GLD 1h is stored (3,492 rows) and GOLD maps to GLD. The rule still gives no numeric entry or exit levels for the candlestick zones and no engine block models them. |
| `b971e4fa09ce47ef` | 投机实验室 | NQ / 15m | NQ 15m is now stored (2027-01-02), but the rule still needs prior-day 70% volume value-area, structure high/low, 6-tick engulfing and news-day filters that no engine block models. |
| `f355067c5b299187` | 投机实验室 | ETH / 1d | The quote is a worked PEOPLE-token example and PEOPLE has no stored series (ETH-USD daily is stored but is not the quoted token). The rule also needs a discretionary volume breakout and an undefined support zone with no engine block or numeric threshold. |

**Changed state:** 0 cards. **Newly runnable:** 0 cards. **New counted rules:**
0. **New 5 bp / 2 bp results:** none; no new backtest was run. **Counts stay:**
288 rule cards = 188 done, 0 ready/pending, 98 blocked, 2 no signal; 388 specs
= 188 done, 2 no signal, 198 blocked, 0 not run; N = **188**; scorecard 127
counted rules; `what_survives.csv` and the what-survives page stay at 127 rows
(55 pass at 5 bp, 67 pass at 2 bp, 55 pass both). A full site rebuild matches the
committed files. No threshold, band, fee, cost, cap or cost model was changed and
no paid data or login was used.

## What survives at both cost levels (2026-12-31)

Read-only review of the **127 counted rules** (92,126 trades, 18 channels) in the 2026-12-31 scorecard. No spec, claim, result file, scorecard, label, verdict threshold, band, fee, cost, cap or multiple-testing N was changed; no new claim test or backtest was run. N stays **188**.

### Method

- Inputs: `data/scorecards/index.json` (claims with `counted: true`), `specs/<claim_id>.yaml` (`side`, `timeframe`, `stop` block names), `data/backtest/<claim_id>.json` (`trades[*].bars_held` and `trades[*].hold_hours` for the median holding time; the trades list is the same at both cost levels).
- **Pass at a cost level:** total return above zero at that cost, which is the scorecard `winning` flag (`winning` / `winning_2bp`). In this set it is identical to profit factor above 1 (0 mismatches over 127 rules). **Pass both:** pass at 5 bp and at 2 bp.
- **Median holding bars:** median of `bars_held` over all trades of the rule. Holding-time bins on that median: 1–2, 3–5, 6–10, 11–20 and more than 20 bars. Hours check: median `hold_hours` 24 or more vs less than 24.
- **Stop type:** block name(s) in the spec `stop` field (joined with `+` if more than one). `none`, `pair_none` and `sequence_none` are grouped as **no price stop**; all other names are shown as-is.
- **Asset class map:** SPY, QQQ, IWM, TLT, TQQQ, VIXY, SPY/TLT and TLT/SPY = index ETF; AAPL, AMD, MLM, MSFT, TSLA and ES = single stock; BTC-USD and XRP = crypto; `CL=F`, `ES=F`, `YM=F` (futures contracts) and USO (crude-oil ETF) = futures; GLD (gold ETF) = metals; EURUSD = FX (0 counted rules). Plain `CL` is Colgate-Palmolive stock, plain `ES` is Eversource Energy stock and plain `YM` is Full Truck Alliance stock; no counted rule uses those plain labels after the 2027-01-01 symbol-label audit.
- **Timeframe groups:** 1m, 5m, 15m, 1h, 4h, daily (raw `1d`), weekly, monthly. No counted rule uses 1m.
- **Sample-size rule:** fewer than 20 rules = too small to claim anything; 20–39 = small; 40 or more = larger sample. Groups with fewer than 20 rules are not used to claim a difference.
- **Statistics:** pass shares with Wilson 95% confidence intervals; two-sided Fisher exact test on each 2×2 pass/fail table; 21 trait comparisons, so the Bonferroni cut is 0.05/21 = 0.0024. "Suggestive" means p < 0.05 but above that cut; "inside the noise" means p ≥ 0.05 or too small a sample. Supporting medians (trades, holding time, profit factor) use a 4,000-draw permutation test on the difference in medians.
- **Repeated results:** result signature = asset, timeframe, direction, trades, profit factor at 5 bp and total return at 5 bp (rounded to 6 decimals). Rows with the same signature are counted separately by the scorecard unless they share the same source URL and test set; this pass reports both the 127 counted rows and the 117 distinct signatures.
- Output CSV columns (`data/backtest/what_survives.csv`, 127 rows, sorted by channel, then profit factor at 5 bp high to low): `claim_id, channel, rule_name, asset, asset_class, timeframe, timeframe_group, direction, trades, profit_factor_5bp, total_return_5bp_pct, profit_factor_2bp, total_return_2bp_pct, median_holding_bars, stop_type, passes_5bp, passes_2bp, passes_both_costs`. Returns are in percent.
- **Site and code:** `scripts/build_what_survives.py` is the source of truth for `data/backtest/what_survives.csv` and the what-survives page. It reads `data/scorecards/index.json`, `specs/<claim_id>.yaml` and `data/backtest/<claim_id>.json` with no network and no new tests. `python scripts/build_what_survives.py` rebuilds the CSV and `site/strategies/what-survives.html`; `python scripts/build_what_survives.py --check` exits 0 only when both match the committed files byte for byte. A rebuild must give the same numbers: **55 of 127 counted rules pass at both cost levels** (55 at 5 bp, 67 at 2 bp) and **49 of 117 distinct results pass both**. `src/site/site_builder.py` calls the same renderer, so a full site rebuild keeps the page and the strategies index link at `site/strategies.html` (before the builder change a full rebuild dropped the link and had 1,218 pages; after it the build has 1,219 pages, Part 2 397). The tiny-fixture test is `tests/test_what_survives.py`.

### Headline numbers

| Measure | Rules | Share / note |
| --- | ---: | --- |
| Counted rules | 127 | 100.0% |
| Pass at 5 bp per side | 55 | 43.3% |
| Pass at 2 bp per side | 67 | 52.8% |
| Pass at both cost levels | 55 | 43.3% |
| Pass only at 2 bp per side | 12 | 9.4% |
| Fail at both cost levels | 60 | 47.2% |
| Distinct results | 117 | 49 pass both (41.9%) |
| Adjusted random-control percentile above 0 at N = 188 | 11 | 10 pass both |

All 55 rules that pass at 5 bp also pass at 2 bp; 12 more rules pass only at 2 bp. Two channels own 79 of the 127 rules (Quantified Strategies 50, 投机实验室 29); 18 of the 21 scorecard channels have at least one counted rule. 106 rules are `mixed`, 21 are `quoted`; 63 use a `default` interpretation, 64 are `literal`.

### Groups

#### By timeframe

| Group | Rules | Trades | Median PF 5 bp | Median PF 2 bp | Pass both | Pass both share | Sample |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1m | 0 | 0 | — | — | 0 | — | no counted rules |
| 5m | 10 | 24,077 | 0.52 | 0.71 | 0/10 | 0.0% | too small |
| 15m | 3 | 15,993 | 0.60 | 0.73 | 0/3 | 0.0% | too small |
| 1h | 9 | 2,205 | 0.80 | 0.89 | 2/9 | 22.2% | too small |
| 4h | 5 | 1,667 | 1.15 | 1.19 | 3/5 | 60.0% | too small |
| daily (1d) | 96 | 48,033 | 0.97 | 1.07 | 46/96 | 47.9% | larger sample |
| weekly | 1 | 75 | 1.39 | 1.50 | 1/1 | 100.0% | too small |
| monthly | 3 | 76 | 7.57 | 7.75 | 3/3 | 100.0% | too small |

#### By asset class

| Group | Rules | Trades | Median PF 5 bp | Median PF 2 bp | Pass both | Pass both share | Sample |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| index ETF | 87 | 51,094 | 0.91 | 1.02 | 35/87 | 40.2% | larger sample |
| single stock | 8 | 3,379 | 1.06 | 1.09 | 4/8 | 50.0% | too small |
| crypto | 22 | 24,283 | 1.07 | 1.12 | 12/22 | 54.5% | small |
| futures | 4 | 2,707 | 0.70 | 0.75 | 2/4 | 50.0% | too small |
| metals | 6 | 10,663 | 0.86 | 0.99 | 2/6 | 33.3% | too small |
| FX | 0 | 0 | — | — | 0 | — | no counted rules |

#### By direction

| Group | Rules | Trades | Median PF 5 bp | Median PF 2 bp | Pass both | Pass both share | Sample |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| long | 91 | 44,048 | 0.95 | 1.05 | 42/91 | 46.2% | larger sample |
| short | 16 | 11,043 | 0.79 | 0.89 | 5/16 | 31.2% | too small |
| both | 20 | 37,035 | 0.76 | 0.88 | 8/20 | 40.0% | small |

#### By holding time (median bars per rule)

| Group | Rules | Trades | Median PF 5 bp | Median PF 2 bp | Pass both | Pass both share | Sample |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1-2 bars | 68 | 65,309 | 0.82 | 0.95 | 21/68 | 30.9% | larger sample |
| 3-5 bars | 38 | 14,788 | 1.42 | 1.52 | 22/38 | 57.9% | small |
| 6-10 bars | 14 | 2,935 | 1.75 | 1.85 | 11/14 | 78.6% | too small |
| 11-20 bars | 2 | 505 | 0.88 | 1.02 | 1/2 | 50.0% | too small |
| >20 bars | 5 | 8,589 | 0.58 | 0.80 | 0/5 | 0.0% | too small |

Median hold of 24 hours or more: 53/104 pass both (51.0%); less than 24 hours: 2/23 (8.7%); Fisher p = 0.0001.

#### By stop type

| Group | Rules | Trades | Median PF 5 bp | Median PF 2 bp | Pass both | Pass both share | Sample |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| no price stop | 26 | 12,109 | 2.16 | 2.32 | 19/26 | 73.1% | small |
| signal_bar_extreme | 84 | 68,930 | 0.85 | 0.97 | 26/84 | 31.0% | larger sample |
| signal_bar_extreme + ATR | 10 | 8,902 | 1.28 | 1.34 | 6/10 | 60.0% | too small |
| entry minus ATR | 2 | 512 | 1.48 | 1.58 | 2/2 | 100.0% | too small |
| previous-bar extreme + ATR | 2 | 93 | 0.68 | 0.80 | 1/2 | 50.0% | too small |
| Parabolic SAR | 1 | 369 | 1.28 | 1.33 | 1/1 | 100.0% | too small |
| swing trail | 2 | 1,211 | 0.86 | 0.99 | 0/2 | 0.0% | too small |

### Best and worst groups (at least 10 rules)

Ranked by the share that pass at both cost levels (ties: median profit factor at 5 bp).

- Best 3: holding time `6-10 bars`: 14 rules, 2,935 trades, median PF 1.75 at 5 bp and 1.85 at 2 bp, 11/14 pass both (78.6%), too small; stop type `no price stop`: 26 rules, 12,109 trades, median PF 2.16 at 5 bp and 2.32 at 2 bp, 19/26 pass both (73.1%), small; stop type `signal_bar_extreme + ATR`: 10 rules, 8,902 trades, median PF 1.28 at 5 bp and 1.34 at 2 bp, 6/10 pass both (60.0%), too small.
- Worst 3: timeframe `5m`: 10 rules, 24,077 trades, median PF 0.52 at 5 bp and 0.71 at 2 bp, 0/10 pass both (0.0%), too small; holding time `1-2 bars`: 68 rules, 65,309 trades, median PF 0.82 at 5 bp and 0.95 at 2 bp, 21/68 pass both (30.9%), larger sample; stop type `signal_bar_extreme`: 84 rules, 68,930 trades, median PF 0.85 at 5 bp and 0.97 at 2 bp, 26/84 pass both (31.0%), larger sample.
- Groups with at least 20 rules only: best stop type `no price stop`: 26 rules, 12,109 trades, median PF 2.16 at 5 bp and 2.32 at 2 bp, 19/26 pass both (73.1%), small; holding time `3-5 bars`: 38 rules, 14,788 trades, median PF 1.42 at 5 bp and 1.52 at 2 bp, 22/38 pass both (57.9%), small; asset class `crypto`: 22 rules, 24,283 trades, median PF 1.07 at 5 bp and 1.12 at 2 bp, 12/22 pass both (54.5%), small; worst holding time `1-2 bars`: 68 rules, 65,309 trades, median PF 0.82 at 5 bp and 0.95 at 2 bp, 21/68 pass both (30.9%), larger sample; stop type `signal_bar_extreme`: 84 rules, 68,930 trades, median PF 0.85 at 5 bp and 0.97 at 2 bp, 26/84 pass both (31.0%), larger sample; direction `both`: 20 rules, 37,035 trades, median PF 0.76 at 5 bp and 0.88 at 2 bp, 8/20 pass both (40.0%), small.

### Traits that separate the survivors from the failures

Clear differences (p below the Bonferroni cut 0.0024):

| Trait | Pass both with trait | Pass both without trait | Difference | Fisher p |
| --- | --- | --- | ---: | ---: |
| No price stop vs rest | 19/26 (73.1%) | 36/101 (35.6%) | +37.4 pp | 0.0008 |
| signal_bar_extreme stop vs rest | 26/84 (31.0%) | 29/43 (67.4%) | -36.5 pp | 0.0001 |
| 200 or more trades vs rest | 25/82 (30.5%) | 30/45 (66.7%) | -36.2 pp | 0.0001 |
| 400 or more trades vs rest | 11/54 (20.4%) | 44/73 (60.3%) | -39.9 pp | <0.0001 |
| Fewer than 100 trades vs rest | 21/25 (84.0%) | 34/102 (33.3%) | +50.7 pp | <0.0001 |
| Median hold 24 hours or more vs rest | 53/104 (51.0%) | 2/23 (8.7%) | +42.3 pp | 0.0001 |

Suggestive only (p below 0.05 but above 0.0024):

| Trait | Pass both with trait | Pass both without trait | Difference | Fisher p |
| --- | --- | --- | ---: | ---: |
| Intraday 5m-4h vs rest | 5/27 (18.5%) | 50/100 (50.0%) | -31.5 pp | 0.0041 |
| Quoted rule source vs mixed | 15/21 (71.4%) | 40/106 (37.7%) | +33.7 pp | 0.0071 |
| Literal vs default interpretation | 35/64 (54.7%) | 20/63 (31.7%) | +22.9 pp | 0.0121 |
| Median hold at most 3 bars vs rest | 31/87 (35.6%) | 24/40 (60.0%) | -24.4 pp | 0.0125 |
| PF gain 0.2 or more from 5 to 2 bp vs rest | 16/24 (66.7%) | 39/103 (37.9%) | +28.8 pp | 0.0125 |

Inside the noise (p ≥ 0.05 or too small): direction (long 42/91, short 5/16, both 8/20; p 0.33–0.81); asset class (index ETF 35/87 vs other classes 20/40, p 0.3385; crypto 12/22 vs rest 43/105, p 0.3441; single stock 4/8, futures 2/4, metals 2/6 too small); daily vs all other timeframes 46/96 vs 9/31 (p 0.0946); other stop types 10/17 vs rest 45/110 (p 0.1944); median hold more than 10 bars 1/7 vs 54/120 (p 0.1383); 5m 0/10, 15m 0/3, 1h 2/9, 4h 3/5, weekly 1/1, monthly 3/3 all too small; 11–20 bars 1/2 and more than 20 bars 0/5 too small.

Medians across rules: passers have 155 trades vs 438 for failures (4,000-draw permutation p=0.0002) and a median holding time of 72 hours vs 24 hours (p=0.0002).

Daily rules only (n = 96): signal_bar_extreme 21/63 vs other stops 25/33 (p <0.0001); no price stop 17/22 vs price stop 29/74 (p = 0.0030); fewer than 100 trades 17/20 vs 100 or more 29/76 (p = 0.0003); median hold 3 bars or more 28/37 vs 2 bars or less 18/59 (p <0.0001); literal 32/51 vs default 14/45 (p = 0.0023); quoted 13/17 vs mixed 33/79 (p = 0.0146).

Stop type × trade count (all 127 rules):

| Stop type | Trades | Rules | Pass both | Share | Sample |
| --- | --- | ---: | ---: | ---: | --- |
| no price stop | <100 | 6 | 6 | 100.0% | too small |
| no price stop | >=100 | 20 | 13 | 65.0% | small |
| price stop | <100 | 19 | 15 | 78.9% | too small |
| price stop | >=100 | 82 | 21 | 25.6% | larger sample |

### Multiple testing and repeated results

- 11 of 127 rules keep an adjusted random-control percentile above zero at N = 188 (7 at 1.00, 4 at 0.06; 116 at 0). 10 of the 11 pass both; the one failure is PyQuant News AAPL 1d (819 trades, profit factor 0.25, total return -92.0%, raw percentile 0.995). Three of the seven rules at 1.00 are the same SPY result repeated in three source articles.
- 127 counted rows contain 117 distinct result signatures; 19 rows in 9 groups repeat another counted rule's exact result from a different source article. 49 of 117 distinct results (41.9%) pass both. Full counts stay 55 of 127.
- Consistency fields (not traits): 51/55 passers (92.7%) have positive out-of-sample return vs 18/72 failures (25.0%); 21/23 rules with raw random-control percentile 95% or more pass both.

## Numeric-rule default pass (2026-12-31)

The 30 specs in the "Mechanical rule missing a numeric threshold, period, stop or target" group of `docs/backtest-status.md` were reviewed against `src/backtest/defaults.py`, this file and ready rule cards from the same creator or stored source. **8 specs moved to ready and ran**; **22 stay blocked** with a one-line reason. The rewrite logic is `scripts/backtest/apply_stated_defaults.py`. It writes the ready specs, rewrites the 22 blocked reasons and writes their blocked rule cards. No fee, cost, cap, threshold, engine block, band rule or data file changed; no paid data was used; `src/marketdb/`, `docs/equity-backtest.md` and the litmustrade files were not touched.

Defaults used, each shown in the spec `defaults` map, block `basis`/`notes` and the rule card `## Ambiguity`:

- Named constants in `src/backtest/defaults.py`: `PULLBACK_DEPTH_PCT = 3.0`, `DEFAULT_HOLD_BARS = 5`, `DEFAULT_TARGET_R = 2.0`, `DEFAULT_ASSET = SPY`, `DEFAULT_TIMEFRAME = 1d`.
- Plain spec defaults already used by ready cards and recorded as `spec default`: SMA 50/200 for a generic SMA cross (ready `3ace55e26575b86a`, `da08cc56fd3b8ff1`), 20-bar pullback lookback (ready `67fe9990807db390`), 20-day SMA support (same card), `signal_bar_extreme` stop, `next_open` entry timing, fixed-risk 1% sizing (ready `9d140ae408cb2c8f`).
- Same creator, stored follow-up article `f93db0285d7a22e1` (ready card `9d140ae408cb2c8f`): Algomatic Strategy #5 exits when the close rises above the high of five days earlier, which fills placeholder X in `f6f28751b9f7c62d`.
- Video statement "leave the settings as they are the standard way": RSI period 14 (standard TradingView default) for The Rumers `9d27f260b2d41899`; the 30/70 thresholds and 1h chart are quoted.

Per-spec choices (details in each rule card):

- `77c49dd516ddb9d9` MSFT 1d: SMA 50/200 bullish cross, bearish reverse-cross exit.
- `1a738d761dc090f6` SPY 1d: buy the 50/200 bearish cross, exit after 5 bars.
- `f6f28751b9f7c62d` QQQ 1d: quoted 10-day momentum entry; 5-day high exit; fixed-risk 1% sizing.
- `8079c398e6e3c308` SPY 1d: pullback within 3% of the 20-bar high with an up close; 5-bar hold.
- `248187a69d902636` AMD 1d: same rule as ready `67fe9990807db390` for the same video (pullback 20/3%, SMA 20 above, 4R target, signal-bar stop); asset AMD is stated by the claim.
- `66fbcf8c11e589a2` TSLA 1d: close beyond the prior bar as the break; signal-bar stop; 2R target (the quoted "back to the high" has no lookback).
- `962a2382a8d74440` QQQ 1h short: close below a red candle low; signal-bar stop; 2R target for the discretionary support zone.
- `9d27f260b2d41899` SPY 1h long: RSI <= 30 entry, RSI >= 70 exit, period 14. The original spec named ES (S&P 500 futures), but no ES futures 1h bars are stored (the stored symbol ES is Eversource Energy stock at about $53-76); `DEFAULT_ASSET = SPY` is used with the quoted 1h timeframe. This spec has no claim record in `data/claims/index.jsonl`, so it ran through `scripts/backtest/run.py`; the other 7 ran through `scripts/incremental/run_batch.py`.

Result: **366 specs = 155 done, 2 no signal, 209 blocked, 0 not run** (before 147 / 2 / 217 / 0). N = 155 (before 147); counted claims 99 (before 92); counted trades 79,302 (before 76,515). Median counted-claim profit factor / total return: 0.854 / -13.57% at 5 bp per side and 0.968 / -2.14% at 2 bp per side. Median across the 8 new specs: PF 1.056 / return 1.77% at 5 bp and PF 1.124 / return 5.80% at 2 bp. Bands stay **6 black / 6 gray / 0 red** at both cost levels. The 22 specs that stay blocked and the per-channel before/after table are in `docs/backtest-status.md`.

## Second blocked-spec review (2026-12-30)

All 135 blocked specs were re-read and grouped by reason in `docs/backtest-status.md` (table totals 135). **5 specs moved to ready and ran** as same-source or same-cluster duplicate tests of rules already in the repo, copying only existing blocks, exits and documented defaults from the ready twin: `da08cc56fd3b8ff1` (Backtrader SMA 50/200 cross, duplicate of `99f40652e5f09068`), `87b1d8fd9b58ec79` (Fund flows TLT/SPY `pair_flip`, duplicate of `60ed419f58f29bf4`, reusing the existing owner-decided 7-trading-day/cash-between-legs schedule), `58ab545adf0dfe81` (stocks-in-play 5m opening-range breakout, duplicate of `709048237771f867`, reusing its documented ATR(14) x 1.0 default), `b6303b2784f99fa5` (Bit浪浪 pullback cluster duplicate of `934503589fb9492a`) and `22b65b03c9dadd2f` (Brando trendline duplicate of `6d2989961b8af214`). No new engine block or default constant was added; no cap, threshold, band definition, dedup rule or cost setting changed; no price data or paid data was added; `data/forward`, `src/forward`, `docs/forward-returns.md`, `src/claims` and `data/youtube` were not touched. Blocked reasons on 13 specs with stale messages were corrected to name the actual missing number or block. Tests: `tests/test_backtest_unblocked_specs.py` (8 tests). Summary: **245 specs = 113 done, 2 no signal, 130 blocked, 0 not run**; multiple-testing N = 113; counted claims/trades stay 84 / 71,534. Per-channel scores/bands are in `docs/backtest-status.md`; bands stay 6 black / 6 gray / 0 red at both 5 bp and 2 bp (PyQuant News score 21.53 -> 16.39 at 5 bp and 26.00 -> 20.85 at 2 bp from N 108 -> 113 and duplicate penalty 15 -> 20; band black). `docs/claims.md` now states the current 2026-12-30 counts (13,625 = 821 / 5,639 / 7,165; 6,477 written = 202 / 2,260 / 4,015) and marks the old 13,603 / 6,472 figures as historical; no re-extraction was run.

## Blocked-pile reduction (2026-12-30)

The 138 blocked specs were reviewed once and grouped by one primary reason each. Three specs moved to ready and ran using only existing engine blocks and rules stated in their stored sources; no new engine block or default constant was added. `5cf193d69d7f4b2e` (BTC daily, both sides) reuses the stored-video outside-bar rule already tested on XRP (`4848ec3bd05ff6d4`) with `outside_bar` + `body_multiple` (2x) + `close_beyond_prev_extreme`, prior-bar low/high stop with the stated 0.2 * ATR(14) buffer, and `fpo_exit`. `5b8a2bbde9a8f985` (BTC daily, short) uses the short outside-bar variant from the same video as `df5415f05762e4e7`: outside bar + 2x body + close above prior high, stop 1 * ATR(14) above the outside-bar high, and `close_in_profit` exit. `2b23a9779cc6bb15` (SPY daily, long) is the same stored article and executable rule as `a007832cdf55d720` and uses the same documented defaults (`default_stop: signal_bar_extreme`, `entry_timing: close_of_bar`, marked `interpretation: default`), with `range_band_ibs` (10-day high, 25-day range, 2.5x, IBS < 0.3) and `prev_high_exit` (lookback 1). The duplicate-key policy counts one row of that pair. Tests: `tests/test_backtest_unblocked_specs.py` (3 tests). No cap, threshold, band, dedup rule, cost setting or data file changed; `src/claims` and `docs/claims.md` were not touched. Remaining 135 blocked specs and the exact group counts are in `docs/backtest-status.md`.


## Scan-universe option and flat pair legs (2026-12-30)

- **Scan universe (`scan_universe`):** an optional top-level spec section for cross-sectional watchlist rotation when a quote names the universe, a filter or rank, how many names to hold, and when to rebalance. `watchlist` is either a stored universe alias (`sp500`, `nasdaq100`, `stored_daily`, `stored_crypto_daily`) or an explicit non-empty list of tickers; every ticker must have a stored `data/daily/ticker=<T>/part.parquet` file, and the engine aligns all watchlist series on their common dates (no bars fabricated). `rank_by` is `none`, `daily_return` (one-bar close return), or `return`/`momentum` with an explicit positive `rank_lookback`; `rank_order` is `desc` or `asc`. Optional `filter` is a list of existing entry blocks evaluated causally on each ticker for the spec side; at least one of a non-`none` rank or a non-empty filter is required. `max_holdings` must be a fixed positive integer. `rebalance` is `daily`, `weekly`, `monthly`, or `every_n_bars` (with a positive `rebalance_bars`); rebalancing happens at the close of the first bar of the window, the first trading session of each new week/month, or every N bars from the window start. Scan specs use `venue: yahoo`, `side: long` or `short`, and `entry_timing: close_of_bar`. At each rebalance the engine selects the top `max_holdings` eligible names (ranked descending or ascending with deterministic ticker tie-break; watchlist order when `rank_by: none`) and allocates equal slots of at most current equity / `max_holdings` at the close; retained names stay open, dropouts close at the rebalance close, new names open at the rebalance close, and empty slots stay in cash. The final bar closes all positions at the close. Fees and one-tick adverse slippage use the same 5 bp / 2 bp per-side scenarios as all other specs; the benchmark is equal-weight buy-and-hold of the watchlist, the random control matches each scan trade's ticker/side/hold-bar multiset, and the 70/30 split and yearly slices run the same scan simulation. No scan-universe spec became ready in this pass: each of the 8 candidate quotes lacks a complete fixed stored watchlist/universe, rank or filter, `max_holdings`, or rebalance schedule (some also lack a numeric entry threshold or executable exit); they stay blocked with exact quote sentences and missing items recorded in `docs/backtest-status.md`.
- **Flat pair legs (`flat_between_legs`):** the existing `pair_flip` schedule assumes a leg is held continuously (open at the second-to-last trading day close and flip at the first-trading-day close). The optional `flat_between_legs: true` mode lets a pair spec hold cash between monthly legs with no exposure while flat. `opening_day: nth_last_trading_day` with `opening_nth_last` opens the stated opening leg at the close of that Nth-to-last trading day of each month (using the stored daily trading calendar); `flip_day: first_trading_day` (with `pair_flip_exit`) closes both legs at the close of the first trading day of the new month. The engine state is `-1` after the exit close (flat) until the next month's opening close, so equity stays in cash, exposure counts only active bars, and no new leg opens on the final data bar; each trade carries `exit_reason: pair_flat_exit` (or `end_of_data`). Costs, equal-dollar sizing and the random control are unchanged.
- **TLT/SPY swap owner decision (2026-12-30):** the quote says “seven days before the end of each month” and “unwinding at the start of the new month”; it does not say whether the seven days are calendar or trading days and does not define the gap between legs. The owner decision is to count the seven days in **trading days** and to **hold cash between the two monthly legs, with no exposure while flat**. Both specs from that article, `60ed419f58f29bf4` and `e7c0dd3354c26112`, use `opening_day: nth_last_trading_day`, `opening_nth_last: 7`, `flip_day: first_trading_day`, `flat_between_legs: true`, equal-dollar long TLT / short SPY at the close of the seventh-to-last trading day, and close both legs at the close of the first trading day of the next month. The existing continuous-flip specs `3036b5f78d82e0a8` and `c0db376fafd2b387` keep their original second-to-last-day / first-trading-day continuous behavior unchanged.

## Credible one-field-short context fill pass (2026-12-29)

Only the six credible channels were checked for one-field-short claims. For each of the 343 one-field-short claims, about 4000 characters before and after the stored quote were read from the stored post text or transcript. A missing field was filled only when the creator states it in that checked text. The claim keeps the exact sentence in `field_source_sentence` and sets `field_source: quote`; the new optional fields `missing_field` and `short_reason` record claims that stay short. Nothing was inferred: no stop, period, threshold, asset or timeframe. The completeness rule is unchanged. Reviewed fills are in `src/claims/context_fills.json`, matched by `channel|source_id|sha1(quoted_text)[:12]`, not by claim id; the general extractor rules were not loosened (an earlier broad-pattern experiment was reverted). `reviewed_exit_normalised` builds a minimal explicit exit condition only for a reviewed sentence that names a sell/exit/target action.

The full re-extract and 14-day re-cluster produced 40 new specs from complete credible clusters (5 ready, 35 blocked: 30 rule, 4 indicator, 1 data). No new engine block or named constant was needed: every ready cluster used existing blocks and documented defaults, and the blocked clusters do not state every parameter a new block would need. All ready specs ran with fees and slippage on at both 5 bp and 2 bp per side; no thresholds, bands, 8-rule cap for black channels, dedup window or cost assumptions changed. Multiple-testing N is **77** (4 new counted rules plus the rest of ready specs; one ready spec is a duplicate and is not counted). Full `pytest -q` and `scripts/validate.py --samples` passed. Details and bands are in `docs/backtest-status.md`; per-claim tables are in `docs/claims.md`.


This file explains how the shortlist backtests are produced and what they do
**not** prove. Read it before you use any number from `data/backtest/summary.json`
or `docs/strategies/<claim_id>.md`.

## Free written-archive pass additions (2026-12-29)

- `keltner_breakout`: EMA(period) +/- atr_mult * ATR(period), with explicit `period`, `atr_mult`, `relation` (`above_upper`/`below_lower`) and `atr_method` (default simple average `KELTNER_ATR_METHOD = "sma"`, matching the repo ATR convention when the post does not name Wilder vs simple). The claim `740e62e5d7ea3d59` states six days and a 1.3 ATR; no threshold was invented.
- `typical_price_exit`: close above (or below) the typical price `(high + low + close) / 3`, stated as the Keltner post's sell rule (`Sell when the close is above the typical price. Exit at the close.`). The post gives no explicit stop; the documented blog default signal-bar-extreme stop is used for fixed-risk sizing and declared in the spec defaults.
- Direction for `740e62e5d7ea3d59` is inferred long from the entry/exit prose (buy weakness below the lower band, sell reversion above typical price), declared `direction_source: inferred`; the extracted claim's short direction was a keyword artifact. No paid post content was fetched, and no matching rule was loosened.

## How many claims were tested (multiple testing)

- `docs/claims-shortlist.md` lists **15 claims**.
- We wrote a spec file for all 15. **7 claims** have stored OHLCV inputs and a
  rule with a stated basis, so we tested **7 claims in total**.
- **8 claims** are marked `status: blocked` and were not tested: 5 are blocked
  by missing rule detail (`blocker: rule`) and 3 by missing data
  (`blocker: data`). Their reasons and needed data are in their spec files and
  in `summary.json`; blocked rows are not results.
- The 7 tested claims are not 7 clean, independent tries. Six use the same BTC
  data and come from a shortlist already chosen by looking at the claims and
  the available data. The two MACD claims also had a separate rule card with
  many earlier robustness variants; the search over rules, timeframes, windows
  and parameters makes a lucky-looking result more likely. The two Qullamaggie
  specs (`242f92a1d357b3f2` and `447493867ff60685`) are duplicate excerpts from
  the same video with the same full rule set on TSLA daily, so they are one
  test, not two independent ones.
- No multiple-testing correction is applied. A **96th percentile** from one
  random-entry control means that entry timing beat 96% of 200 random entries
  with the same trade count, hold times and stop fractions. Across 7 tested
  claims (and the extra variants tried along the way), seeing at least one
  high percentile is not strong evidence of a real edge. Treat a high
  percentile as a screening clue that needs out-of-sample and forward checks,
  not as proof. A 36th or 41st percentile is not evidence of an edge.

The random-entry control is a timing test, not a p-value. Each random run has
the same number of trades, the same long/short mix, the same hold-time multiset
and the same stop-distance fractions as the actual trades, but chooses entry
bars uniformly in the same data window. It exits after the matched hold time
and does not use stops or targets. It therefore asks: did the actual entry
timing beat random dates with similar exposure? It does not test the exit rule
or the stop rule.

## `rule_source` and mixed/inferred rules

Every spec has `rule_source: quoted | inferred | mixed`, and every rule block
(entry, exit, stop, target) has a one-line `basis:` naming the transcript
sentence or the plain reading chosen. The summary table has a `rule_source`
column.

**Mixed and inferred rules are our reading of the creator's words.** Where the
transcript leaves a number, lookback, confirmation bar or exit timing open, the
spec fills that gap with an explicit plain reading. The result therefore
judges **our reading as much as the creator's claim**: a profitable result does
not prove the creator's own version is profitable, and a poor result does not
prove the creator's own version loses. The Qullamaggie pair is `mixed`: the
transcript states the breakout/base idea, stop at day low, ADR cap, 3-5 day
partial with breakeven and the 10/20-day MA trailing exit, while exact
lookbacks (60-day leg, 20-day base, 5th-bar partial, 10-day trail) are our
plain readings. The previous five tested specs are also `mixed` for the same
reason. Blocked specs carry `rule_source: quoted` because no executable rules
were added beyond the quoted text.

Newly ready claims get `rule_source: mixed` unless the transcript is explicit.
A claim is `status: ready` only when every needed rule has a basis.

## Same-bar stop-first rule

OHLC bars do not show the order of prices inside a bar. When both the stop and a
target are touched in the same bar, the engine assumes the **stop is hit first**
for all size still open. This is the conservative choice. It can make a trade
that would have hit a target first in live trading look like a loss. The entry
bar itself is checked for stop and target touches too, except for close-of-bar
entries where checks start on the next bar. A stop moved to breakeven after a
partial target only becomes active on the next bar. Gaps through a stop fill at
the bar open, which can be worse than the stop price. A gap through a target
fills at the open, which can be better than the target price.

## Fees, slippage and execution

- Every tested spec is reported at **two cost levels**, side by side. The
  **headline** number uses **5 basis points (bp) per side** of commission/fee
  (0.05%) plus **1 tick of adverse slippage per fill** (1 tick is $0.01 for
  both BTC and TSLA). The **optimistic view** uses **2 bp per side** of
  commission/fee plus the same 1 tick of adverse slippage per fill. A 2 bp fee
  per side means a **4 bp round-trip fee** (2 bp on entry and 2 bp on exit),
  before the one-tick-per-fill slippage is added.
- The current 5 bp headline stays the published number everywhere. The 2 bp
  result is a second view shown beside it: if a rule only works at 2 bp per
  side, it is not a good rule. Both levels are stored in every result file
  (`cost_scenarios` with `cost_bps_side` 5 and 2), the summary table, the
  channel scorecards (score and band at each level), and the site. The
  multiple-testing count does not change with cost.
- Every tested spec charges fees on entry notional and each exit notional;
  slippage moves entry fills against the trade and exit fills against the trade.
  Sizing and all other assumptions are the same at both cost levels.
- Sizing is fixed risk: **1% of current equity** is risked to the initial stop
  per trade, and notional is **capped at 1x equity**. When the stop distance is
  less than 1% of price, the 1x cap binds and the realised risk is below 1%.
  There is no leverage above 1x and no margin.
- BTC long and short trades are both modeled at 1x notional. Shorts do **not**
  include borrow costs, funding, futures basis or liquidation rules. That makes
  short results optimistic relative to a real leveraged short.
- No market impact beyond one tick per fill, no partial fills, no taxes, and no
  price adjustment (splits/dividends) are modeled. All BTC ready specs use
  Binance BTC data resampled from the stored 5m file; partial buckets and the
  unfinished final day are kept and counted, not fabricated. The TSLA specs
  use stored Yahoo daily bars (unadjusted OHLC).
- BTC data starts at the stored Binance start (2017-08-17) and ends at the
  latest stored bar (2026-12-28). TSLA daily starts at 2010-06-29. Results use
  all stored history; walk-forward is a single 70/30 time split, and each
  calendar-year row restarts with fresh equity and closes any open position at
  the year-end close.

## 1x cap and compounding

- Equity compounds trade by trade. The 1x cap limits every entry to at most
  100% of current equity notional, so a single trade cannot wipe out the account
  through leverage alone, but a stop-out can still lose more than the planned 1%
  once fees and slippage are counted.
- A very small stop distance can make one trade's R multiple huge (R is net PnL
  divided by planned stop risk). Read mean expectancy together with median R and
  the account-percentage win/loss numbers in each result card.

## New reusable blocks (2026-12-29)

- `time_exit` (exit): close the position at the close of the Nth trading bar after entry; `bars: 1` covers "next trading day" exits.
- `calendar_entry` and `calendar_exit` (entry/exit): enter or exit at the close when the bar matches a calendar rule: `nth_weekday` (e.g. third Friday of December), `nth_trading_day` (e.g. third trading day of January), or `first_trading_day_after` (e.g. first trading day after Dec 15). Dates come from the stored trading bars, so holidays are respected.
- `futures_expiration_entry` and `futures_expiration_exit` (entry/exit): enter or exit at the close on the Nth trading bar around the CME WTI crude-oil expiration date. WTI expiration is 3 CME business days before the 25th of the month before delivery, computed with `exchange_calendars` CME and matched to the stored trading bars; `offset` 0 is expiration day, +1 the next trading day, -1 the prior trading day. Dates outside the data range are skipped.
- `percent_target` (target): exit at an entry-referenced percent gain/loss target (`pct` in percent). It is used only when the claim states a target; it is not used to back-fit a reported result (the 0.15% in the USO claim is a reported outcome, not a target, so `f96f6f1403e3a74a` uses `none` plus a futures-expiration exit).
- Daily `1d` specs now prefer the stored daily file (`yahoo` venue) when it exists, so SPY/QQQ rules use full daily history instead of the 60-day 5m resample. Intraday-timeframe specs still use the intraday series.
- Not built honestly, so those specs stay blocked: a historical Nasdaq-100 additions calendar plus constituent stock data (`4780868ba7dbd38f`), a two-leg sequential-position model (`ccef35102b853e9f`), and rules whose entry sentence gives no executable buy/sell action (`4285d4e62ac719ae`, `0665fe0baeeda459`). Full table: `docs/backtest-status.md`.

## Unblocking pass (2026-12-29): resampling, pair flip, VIX term, FOMC and linreg

- Monthly and weekly resampling: daily bars are grouped by calendar month or ISO week and OHLCV is aggregated causally (open first, high max, low min, close last, volume sum). Partial buckets at the start and end of the file are kept and counted, not filled. Weekly/monthly specs load daily bars and resample in the engine.
- `pair_flip`: two-position block for the long-SPY / short-TLT flip with a stated opening leg. Both legs use the same signal and rebalance schedule; one position per leg, costs on every fill, and a pair random-entry control. The second spec of the same article is flagged as a duplicate by the scorecard, not counted twice.
- `vix_term_entry` / `vix_term_exit`: SPY RSI threshold plus VIX < VIX3M contango entry, short VIXY (the stored short VIX ETF) as primary, exit when RSI crosses above its level or VIX > VIX3M backwardation; SPY, VIX and VIX3M are auxiliary series. The stated default stop applies where the rule gives no stop.
- `fomc_entry` + `time_of_day_exit`: enter SPY at the prior trading day's close when it is at the 5-day closing low and avoid 10/20-day closing highs, exit at 13:00 ET the next day. Dates come from the checked-in calendar `config/fomc_decision_dates.json` (48 decision dates 2021-2026); source: Federal Reserve Board FOMC calendars, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm, retrieved 2026-12-29. Decision date is the second (final) day of each scheduled meeting; no dates are guessed. `MULTI_DAY_LOW_LOOKBACK = 5` and `FOMC_EXIT_TIME_ET = "13:00"` are in `src/backtest/defaults.py`.
- `linreg_hook`: 3-period linear-regression slope of typical price `(high+low+close)/3`; entry when slope > yesterday's slope and yesterday's slope < the day before, red candle, long; exit close above the 5-period SMA; default signal-bar stop.
- `prev_close_exit`: exits at the next bar's open when the previous bar's close is above the preceding bar's close; lookback must be `PREV_CLOSE_LOOKBACK = 1` (used by the Cutler 3-day RSI rule).
- Data added for named rules: VIX daily (HF `thillsss/SPX-MES-VIX-data/VIX_daily.txt`), VIXY and VIX3M daily, IWM 1h and YM 5m (Yahoo/yfinance fallback). All Parquet zstd 17; exact row counts and date ranges are in `docs/data.md` and `data/manifest.json`.
- Reruns and new ready specs with results are in `docs/backtest-status.md`. Summary is now **138 specs = 65 done, 5 no signal, 68 blocked, 0 not run** (multiple-testing count 65).

## Specialist blocks pass (2026-12-29): monthly last-N calendar, two-leg sequential; HMA/MACD, RSI divergence and Nasdaq stay blocked

- `calendar_entry` / `calendar_exit` now support `rule: nth_last_trading_day` (Nth-to-last trading day of the month) and `month: any` for `nth_trading_day` / `nth_last_trading_day` only. Dates are matched on stored daily trading bars, so holidays are respected; `nth` is 1..`MONTH_TRADING_DAY_MAX` (23) and `Month "any"` wraps the exit into the next month. No N is guessed: `9c5f8d684510157a` states fifth-last and third-next-month, so the spec uses `nth: 5` and `nth: 3`.
- `sequential_legs` / `sequential_legs_exit` (with stop `sequence_none`) model two separate positions in one run: leg one enters/exits on its own stated condition, then leg two enters after its stated condition (or immediately at leg one's exit close with `after_previous_exit`). Nested entry blocks are `futures_expiration_entry`, `calendar_entry`, `after_previous_exit`; nested exit blocks are `futures_expiration_exit`, `calendar_exit`, `time_exit`. Each leg is a separate all-in 1x notional close-fill position with the same fee/slippage model; trades carry `leg: leg1|leg2`, and the result card/summary reports trades, wins, win rate, profit factor, compounded return, total PnL and average trade per leg. Random control matches the actual leg side mix and hold-bar multiset.
- `hma_trend` / `hma_exit` implement the standard Hull moving average: `WMA(2 * WMA(period/2) - WMA(period), round(sqrt(period)))` with half=`period // 2`, `HMA_SQRT_ROUNDING="nearest"`. `period` is required from the claim (minimum `HMA_MIN_PERIOD=2`); relation is above/below/rising/falling. No default period is filled.
- `macd_hist_hook` / `macd_hist_hook_exit` require explicit `fast`, `slow`, `signal` and `pullback_bars` (minimum `MACD_HOOK_MIN_PULLBACK_BARS=1`), with optional `direction` (`auto`/bullish/bearish) and `line_side` (any/above_zero/below_zero). A bullish hook is `pullback_bars` declining histogram bars followed by a rising histogram bar; bearish is the reverse. No MACD settings are filled by default.
- `rsi_divergence` / `rsi_divergence_exit` require explicit `rsi_period` and `lookback` (minimum `RSI_DIVERGENCE_MIN_LOOKBACK=2`). Swing pivots use `lookback` bars on each side; bullish divergence is a lower price low with a higher RSI low; bearish is a higher price high with a lower RSI high. The signal is emitted on the pivot confirmation bar (`pivot + lookback`), not at the pivot, so it is causal. No lookback is guessed.
- Constants added to `src/backtest/defaults.py`: `MONTH_TRADING_DAY_MAX = 23`, `HMA_MIN_PERIOD = 2`, `HMA_HALF_DIVISOR = 2`, `HMA_SQRT_ROUNDING = "nearest"`, `MACD_HOOK_MIN_PULLBACK_BARS = 1`, `RSI_DIVERGENCE_MIN_LOOKBACK = 2`, `SEQUENTIAL_LEG_COUNT = 2`, `SEQUENTIAL_TIME_EXIT_MAX_BARS = 250`. Tests: `tests/test_backtest_specialist_blocks.py` (7 passed).
- Specs that stay blocked despite these blocks: `6bfc9527805424f0` (Hull MA + MACD histogram hook) because the full stored post gives no HMA period, no MACD fast/slow/signal values and no histogram pullback length/code block; `7c516c7303459e38` (NQ 1m) because 2026 and 30s NQ bars are missing, the transcript gives no divergence pivot lookback, and Fibonacci 23.6%/38.2% blocks are absent; `3122c5dca91047d0`, `ab029c390a2674bd`, `e6f037e942fc87b0` because the ProRealCode RSI Divergence [3,40,70,20] plot/pivot lookback and +/-1 exit signal are not defined; and the four Nasdaq-100 inclusion specs (`4780868ba7dbd38f`, `5f20080ff1a1c2b7`, `87b46f83d5bd132c`, `981f993b53252bfe`) because a historical additions calendar with source per row, daily bars for added/delisted constituents and a single stated N are not stored (the article uses Norgate data; `4780868ba7dbd38f` also extracted QQQ, not the added stock).
- Count study found no other small honest block that unblocks 3+ blocked specs: Bollinger band rules appear in 4 blocked specs but the quote omits band period/width, middle period or exit; SMA-filter rules appear in 7 but the SMA periods are not stated; ADX has 1 spec with no numeric threshold; named-price breakout has 1 spec with no numeric level. Order-flow, options/GEX, value-area/POC and MNQ-volume specs stay blocked without proxy data. Full table: `docs/backtest-status.md`.

## Close-only rows and per-symbol exclusions (2026-12-30)

- `DEFAULT_OHLC_START = "2000-01-01"` in `src/backtest/defaults.py` is the named default OHLC
  backtest start. A close-only daily row is `open == high == low == close`. OHLC-sensitive blocks
  (entries, exits, signal-bar stops, targets and sequential legs) skip close-only rows and refuse
  OHLC actions on them; close-to-close rules still use those rows. If a daily series has pre-2000
  close-only rows, its effective OHLC window starts at `DEFAULT_OHLC_START`. The engine records
  `default_ohlc_start` and `close_only_skip` in the yahoo loader metadata and a
  `skipped_close_only` count. Tests: `tests/test_backtest_close_only.py`.
- Manifest `datasets.daily_us_stocks.exclusions` sets per-symbol backtest start dates: HUBB
  `start_date`/`split_date` 1994-10-31 and NVR 1993-10-01, with one-line reasons. Rows before
  `start_date` are filtered when the daily series is loaded (`meta.symbol_exclusion`); both symbols
  stay in the daily files. No stored spec uses HUBB or NVR.
- These rules changed only the 5 close-only specs (rerun 2026-12-30 with window start 2000-01-03);
  the other pre-2000 SPY/QQQ/CL specs have no close-only rows and keep their windows.

## Data limits and blocked claims

- We only use stored repo OHLCV and the checked-in FOMC date calendar. No futures, order flow, order-book, options, M2/economic data or proxy data are used. Claims that need those, or need a rule definition we cannot pin down without guessing, are `status: blocked` and are not backtested.
- Current blocked totals after the 2026-12-30 scan-universe/flat-pair pass: **113** = **81 rule** + **10 indicator** + **9 both** + **13 data** (was 115 = 83 rule + 10 indicator + 9 both + 13 data before the two TLT/SPY pair specs moved to ready; all 8 scan-universe candidates remain blocked). Data-only (13) need NQ 1h, ES 1h, AAPL 15m/5m, TSLA 5m, META 5m, or TSM intraday bars; both-blocked (9) also need data such as ES 15m, EURUSD 15m/30m, NQ 1m after 2025-07-25, or SPY MenthorQ Gamma levels. Indicator-blocked 10 include incomplete indicator definitions; rule-blocked 81 need an engine block, a numeric threshold/period, an exit/stop, a stated asset/direction, or a complete scan-universe watchlist/rank/hold-count/rebalance rule. The 130-spec grouped table with each original missing field and the exact remaining blocker sentence, plus the distinct entry-block/indicator table for the 71 + 9 specs, is in `docs/backtest-status.md`; per-claim quote fills are in `docs/claims.md`.
- No result is investment advice. Backtests are historical simulations on a small number of claims; they do not predict future returns and they do not tell you whether to trade.

## Blocked-spec context review (2026-12-30)

All 130 blocked specs were re-read only from stored transcripts, blog posts and Telegram text within about 4,000 characters either side of each quote. No downloads, new sources or paid spend were used. **10 specs became ready**, all with `field_source: quote` and an exact stored creator sentence recorded in `field_source_sentence`; 0 came from `post_header`. Every recorded sentence was checked as an exact substring of the stored source text after whitespace normalisation. Seven of the ten are duplicate rule tests of already-tested rules; the scorecard dedup rule still counts one row per duplicate key and applies the unchanged duplicate penalty. `c46f294ab4230d8a` counts as a new 投机实验室 test; `070a4f933a35ffed` counts as a new Quantified Strategies test; `99f40652e5f09068` has 13 trades and is below the 20-trade count minimum. `4285d4e62ac719ae` uses USO because the article explicitly names USO; `2d7fd8dac1e3bcf9` is long-only because the stored code buys on the fast-above-slow cross and sells to close. `c46f294ab4230d8a` uses the documented plain MACD 12/26/9 default marked `interpretation: default`; its entry, ATR 14 stop, 1.1R target, direction and 1% risk are quoted. 32 more blocked claims/specs received partial quote fills but stay blocked because an engine block, indicator definition, dataset or rule detail is still missing; 88 stay blocked with unchanged fields. No threshold, cap, band rule, dedup rule or cost changed. The full grouped table is in `docs/backtest-status.md`.
## Entry-block and indicator pass (2026-12-30)

The review grouped **71 specs that needed an entry block** and **9 that needed an indicator**. This pass classified all 80 by the distinct block or indicator they ask for (table in `docs/backtest-status.md`) and built only the blocks whose full parameter set is in the stored quote text:

- `fair_value_gap`: three consecutive 5-minute candles; bullish gap when third low > first high, bearish when third high < first low, wicks included; midpoint = (first extreme + third extreme) / 2; wait up to `wait_bars` (12 in the spec) for the first midpoint touch after candle three; enter the gap direction at the next open; cancel on expiry; ignore new setups through the exit/expiry bar.
- `range_band_ibs`: close below (rolling `high_lookback`-day high − `range_mult` × rolling `range_lookback`-day average High−Low range) and IBS = (Close − Low)/(High − Low) below `ibs_max`; long at the close.
- `opex_week_entry` / `opex_day_exit` and `opex_day_entry`: monthly OPEX week entry from the first session of the third-Friday week (Monday, or next session if Monday is a holiday), and expiration-day exit at the close of the third Friday, moved to the preceding Thursday when that Friday is a market holiday; the day variant enters at the close of the prior trading day. No options data is used, only the stored daily bars and the article’s calendar definition.
- `month_flow_schedule` / `month_flow_exit`: side-specific monthly schedule with separate long and short entry/exit masks; the spec sets short entry on trading day 1, cover after `short_hold_bars` (5 bars after entry = close of the sixth trading day), long entry on the seventh-to-last trading day and long exit on the last trading day, all at closing prices.

All new entry/exit blocks are parameterized only from quoted values in the spec; no new named default constant was added. The default `signal_bar_extreme` stop is used only where the quote gives no stop, marked `interpretation: default`. Tests are in `tests/test_backtest_entry_blocks.py` (FVG long/short/touch/expiry, sixth-bar exit, IBS entry/exit, OPEX holiday Thursday rule, month-flow side-specific trades, and validation failures). The 5 newly ready specs are run at 5 bp and 2 bp; the distinct block/indicator table, outcomes, metrics and updated bands are in `docs/backtest-status.md`.
## Default interpretations (2026-12-29)

When a claim leaves a rule detail open, a spec may use a documented default
instead of guessing silently. Such a spec must set `interpretation: default`
and list every value it used in a `defaults:` map. The values are named
constants in `src/backtest/defaults.py`; each has one-line reason below. The
default and its values are shown in the spec, the result card and the rule
card, and the site marks those rows with a small "default interpretation"
badge. A default result counts toward the channel band under the unchanged
rules in `docs/scoring.md`. The result judges our default reading as much as
the creator's claim.

| Constant | Value | One-line reason |
| --- | ---: | --- |
| `SWING_PIVOT_LENGTH` | 3 | 3 bars on each side is the shortest stable swing on stored daily and intraday bars. |
| `TRENDLINE_MIN_TOUCHES` | 2 | Two swing touches define a line; one touch is a point, not a line. |
| `TRENDLINE_SLOPE_TOLERANCE_PCT` | 2.0 | A touch within 2% of the drawn line still counts as a touch on that line. |
| `ORDER_BLOCK_LOOKBACK` | 20 | 20 bars is the default window for the last opposing candle and break of structure. |
| `RANGE_MIDPOINT_LOOKBACK` | 20 | 20 bars is the default range window for the range midpoint and lower/upper half. |
| `PULLBACK_DEPTH_PCT` | 3.0 | A 3% pullback from the prior lookback high/low is the fixed default retrace depth. |
| `PULLBACK_BOX_LOOKBACK` | 288 | 288 bars is one 24-hour box on 5-minute bars for a breakout-then-pullback top. |
| `BREAKOUT_RETEST_WINDOW` | 48 | 48 bars is a 4-hour window on 5-minute bars for a breakout retest to happen. |
| `STABILIZATION_MA_PERIOD` | 50 | A 50-bar SMA is the default support where a pullback must close above to be stable. |
| `VOLUME_LOOKBACK` | 20 | 20 bars is the default percentile window for large down days and huge volume. |
| `LARGE_DOWN_DAY_PCTL` | 0.10 | A large down day is in the bottom 10% of returns over the last 20 bars. |
| `HUGE_VOLUME_PCTL` | 0.90 | Huge volume is in the top 10% of volume over the last 20 bars. |
| `DEFAULT_HOLD_BARS` | 5 | When a claim gives no target or exit time, close the trade after 5 bars. |
| `DEFAULT_TARGET_R` | 2.0 | When a claim gives no executable target, use a plain 2R target. |
| `DEFAULT_ASSET` | SPY | SPY daily is the default market when the claim names no asset or timeframe. |
| `DEFAULT_TIMEFRAME` | 1d | Daily bars are the default timeframe when the claim names none. |

Default-interpretation blocks added to `src/backtest/engine.py`: `trendline`
(swing pivots, touch count, slope tolerance), `order_block` (last opposing
candle, break and retest), `range_midpoint` (entry half-range filter and
target), `pullback_depth` (breakout then fixed percent pullback), 
`large_down_day_volume` (large down day and huge volume percentiles),
`volume_support_resistance` (volume-confirmed swing pivots), `macd_cross` and
`prev_close_break`, plus an optional `prev_color` filter on `price_action`.
No look-ahead is used: percentile windows and ranges use only prior bars and
swing pivots are confirmed only after their right-side bars exist.

Priority-queue pass additions (2026-12-29): entry blocks `ema_vs_past`
(EMA now vs N bars ago), `rolling_vwap_discount` (close at least X% below or
above a rolling VWAP), `demarker` (standard 0-100 DeMarker with period and
threshold) and `close_lowest` (close at the lowest close of the last N bars);
exit blocks `rsi_exit` (RSI crosses a threshold), `macd_cross_exit` (MACD line
crosses its signal line), `ma_cross_exit` (fast MA crosses a slow MA) and
`prev_high_exit` (close above yesterday's high). These blocks use only stated
numbers in the spec; defaults still live in the documented default path.

A missing asset/timeframe spec uses the channel's usual asset and the spec
timeframe when the channel posts name one (The Rumers: QQQ 15m and 1h, resampled
from stored QQQ 5m); otherwise it defaults to SPY daily and says so in the spec
and rule card. Full list of the 11 specs run, results and the 13 specs still
blocked: `docs/backtest-status.md`.

Owner-policy pass additions (2026-12-29): entry blocks `williams_r`
(Williams %R threshold), `bollinger_breakout` (close above upper or below lower
Bollinger band), `zscore` (rolling z-score threshold), `momentum_cross`
(N-bar price change crossing a level), `weekday_pullback` (weekday close beyond
the prior session extreme) and `opening_range_breakout` (first N bars of an
intraday session, long above the range high on a bullish first bar or short
below the low on a bearish one); exit blocks `williams_r_exit`, `bollinger_exit`,
`zscore_exit` and `session_end_exit` (last intraday bar of the session).
`prev_high_exit` now takes an optional `lookback` (default 1) for exits above
the high of N bars earlier. Bollinger bands and z-scores use population
standard deviation (ddof=0). The new blocks are covered in
`tests/test_backtest_extra_blocks.py`; no look-ahead is used and the scoring
thresholds are unchanged. The 15 ready specs from this pass use the documented
default path where a period, stop or timing is not quoted and show the default
badge.

Scheduled open/close pass (2026-12-30): exit block `next_open_exit` closes an
entry at the next bar open (used only when the claim says to buy at the close
and sell at the next open). Exit block `same_bar_close_exit` closes at the
entry session's close (used only when the claim says buy at the open and sell
at the close, or short the third-Friday open and cover at that session's
close). Calendar entry rule `day_before_nth_weekday` signals on the prior
trading bar so a next-open entry lands on the stated weekday open (for example
the third-Friday open). The named timing constants are
`NEXT_OPEN_EXIT_DELAY_BARS = 1`, `SAME_BAR_EXIT_OFFSET_BARS = 0`, and
`CALENDAR_SIGNAL_ONE_BAR_BEFORE = 1`; a plain "moving average" uses
`PLAIN_MOVING_AVERAGE_TYPE = "sma"` and the claim's stated period (the 200-day
filter claim states 200). No claim threshold, stop, target, asset or period was
invented. Unit tests are in `tests/test_backtest_extra_blocks.py`.

Proof engine blocks (2026-12-31): the 8 creator-stated Proof rules needed these
blocks and helpers; all are covered in `tests/test_backtest_proof_blocks.py`:

- **Stop `none`:** no price stop; the position holds until its exit block, target
  or the end of the window. Sizing uses the 1x notional cap (`max_leverage`),
  `risk_dollars` is 0, `stop_distance_frac` is null and R multiple is null. The
  random-entry control draws the same hold times and sides with no stop and the
  same 1x sizing.
- **Stop `parabolic_sar` / entry `psar` / exit `psar_exit`:** standard Wilder
  Parabolic SAR with the TradingView default acceleration step 0.02 and maximum
  0.2 (`PARABOLIC_SAR_STEP`, `PARABOLIC_SAR_MAX_STEP` in
  `src/backtest/defaults.py`), computed causally from high/low bars. The `psar`
  entry checks SAR below close for longs or above close for shorts; the
  `parabolic_sar` stop fixes the stop at the signal bar's SAR level; the
  `psar_exit` exit closes at the bar close when price crosses to the other side
  of SAR.
- **Entry `body_majority` with stop `percent_from_entry`:** `body_majority`
  compares the candle body midpoint `(open + close) / 2` with a named SMA/EMA
  (below for longs / above for shorts, or explicit relation).
  `percent_from_entry(pct)` places the stop at `entry_ref * (1 -/+ pct/100)`
  from the raw entry price, so the stop distance in the fill is the stated
  percentage plus slippage.
- **Stop `swing_trail`:** initial stop = `pct` below (long) or above (short)
  the entry price. Once a later bar's high (long) or low (short) reaches the
  last confirmed prior swing high (long) or low (short) at the signal bar, the
  stop moves to breakeven at the start of the next bar; after that it trails to
  the latest confirmed swing low (long) or high (short) known before the current
  bar. Swings use `ind.swing_pivots` with `pivot` bars each side (documented
  default `SWING_PIVOT_LENGTH = 3` when not quoted). Pivots are confirmed only
  after their right-side bars, so there is no look-ahead.
- **Stop `entry_minus_atr(atr_period, atr_mult, atr_method)`:** stop at the raw
  entry price minus (long) or plus (short) `atr_mult * ATR(atr_period)` computed
  at the signal bar with SMA or Wilder ATR (default `sma`).
- **Time-stop only:** `time_exit(bars, execution)` now accepts
  `execution: next_open` in addition to the default close; with `next_open` the
  trade exits at the open of bar `entry_bar + bars` (for a next-open entry this
  is the open of the 11th trading day when `bars=10`). Combined with stop
  `none`, it models a time-based stop with no price stop. `rsi_exit` also accepts
  `execution: next_open` (signal checked on the close, filled at the next open).
- **Exit `rolling_close_highest_exit(lookback, execution)`:** true when the
  current close is at least the highest close of the last `lookback` bars
  (current bar included, ties count); default `execution: next_open` sells at the
  next bar's open, and `execution: close` sells at the signal close.
- **Supporting blocks for the stated rules:** `open_of_bar` entry timing fills at
  the current bar's open for causal open-of-bar rules (the spec must use only
  information known at the open); `open_gap_below(lookback, pct)` compares the
  open with `close[t - lookback]`; `price_vs_ma` takes an optional `offset` to
  test the condition on an earlier bar; `weekday_filter(weekday, op)` filters a
  weekday (Monday=0); `aux_asset_down(asset, lookback)` attaches a stored daily
  auxiliary close series and tests it was lower `lookback` bars before the
  signal bar (for example SPY down the prior day); `rsi_threshold` accepts
  side-specific `short_op` / `short_value`; `close_vs_ma_exit(ma_type, period,
  relation)` exits a long/short on a close above or below a named MA (`auto` =
  long above / short below, or explicit `above`/`below`).

The 8 Proof specs use only the creator-stated numbers; indicator settings that
were not quoted are listed in each spec's `defaults` map and on its rule card.
Stored TQQQ daily OHLC is split-adjusted, so the fixed 1-tick $0.01 slippage is a
large fraction of early stored prices; this is visible in that rule's 5 bp and
2 bp results and no cost assumption was changed.

## Missing engine-block pass (2026-12-31)

The 56 specs in the "Missing engine block or indicator definition" group were
grouped by the missing block or indicator. Four groups (11 specs, all Quantified
Strategies) had every rule detail, stop, target and timing stated, so the blocks
below were added and those specs ran through the normal claims batch runner at
5 bp and 2 bp. The other groups stay blocked where a creator parameter, level,
exit or data series is missing; their one-line reasons are unchanged or refined
without inventing a value. Every new block reads only bars up to the current
close (no look-ahead); tests are in `tests/test_backtest_missing_blocks.py`.

- **Entry `consecutive_lower_closes(count, weekday)`:** true when each of the
  last `count` closes is strictly below the close before it (so `count=2` means
  two consecutive lower closes) and, when `weekday` is present, the current bar
  is that weekday (`0=Monday`). The count and weekday come from the rule; the
  mask uses only closes through the current bar. Used by the five Quantified
  Strategies SPY 1d specs that buy the Monday close after two consecutive lower
  closes and exit with `prev_high_exit(lookback=1)`, stop `none`, target `none`.
- **Entry `close_above_prev_close`:** true when the current close is strictly
  above the prior bar's close; uses only the current and prior close. Used by
  the three Quantified Strategies SPY 1d short specs that short at the close
  after a higher close and cover at the next close (`time_exit(bars=1, execution=close)`),
  stop `none`, target `none`.
- **Entry `choppiness(period, op, value)` and indicator `choppiness_index`:**
  standard Bill Dreiss Choppiness Index
  `100 * log10(sum(TR, period) / (highest_high - lowest_low)) / log10(period)`
  over the last `period` bars, clipped to 0..100 (`TR` is the repo's
  `true_range`, first bar uses high-low). The rolling window uses only bars
  through the current close. The indicator block was added for the stated
  15-day below-50 filter, but the stored quote for `1f566cb1bc01b34c` states no
  exit or stop at all (its `exit_rule` field is context-filled from a different
  Monday-close strategy), so that spec stays blocked until a creator exit/stop
  is stored rather than guessed.
- **Entry `session_vwap_reversion(start_time_et, end_time_et, vwap_discount_pct, range_position_max, earlier_vwap_max_pct)`:**
  for an intraday timeframe, computes the cumulative regular-session VWAP from
  New York session bars through each close: `VWAP = sum(((high + low + close) / 3) * volume) / sum(volume)`.
  A bar is a **primary** candidate when its New York timestamp is in
  `[start_time_et, end_time_et)` (bar start labels; so a 10:00-13:00 window
  uses bars finishing by 13:00), its close is more than `vwap_discount_pct`
  below that bar's session VWAP, and its close is above the prior bar's high.
  Only the first primary candidate in each session is considered; it signals
  only if its close is in the bottom `range_position_max` fraction of the
  session's running high-low range so far (0.40 means bottom 40%) and every
  earlier close in that session was less than `earlier_vwap_max_pct` (1.0%)
  above its own session VWAP. This encodes the stored QQQ 5m quote with its
  quoted 10:00-13:00, 0.10%, 40% and 1% values; entry is next bar open. No
  future session range, high or VWAP is used.
- **Exit `session_vwap_exit(threshold_pct)`:** true at a close at or above the
  bar's session VWAP times `(1 + threshold_pct / 100)`; it is filled at the
  next bar's open (checked on the prior bar's close). The QQQ spec pairs it
  with the existing `session_end_exit` so a day that never reaches the
  threshold closes at the regular session close, as the quote states. Both
  masks use only bars through the current close.
- **Entry `last_hour_extreme_entry`:** on the last intraday bar of each New
  York session, long side is true when the session's low occurred in its last
  hour, and short side is true when the session's high occurred in its last
  hour. The last hour is the final 60 minutes before the session's last bar
  ends (`last_bar_timestamp + bar_delta - 1 hour`; 15:00-16:00 ET for a regular
  09:30-16:00 session, and shortened automatically on a half day); ties count
  as occurring in that window. It signals at the session close for a next-open
  entry and uses only that session's completed bars. The two Quantified SPY 5m
  specs use `time_of_day_exit(time_et=11:30)`, stop `none`, target `none`.

The run added 6 counted results for Quantified Strategies (11 done specs; the
three duplicate-source Monday-close copies reduce to one counted rule for their
shared `5 Swing Trading Strategies` article, and duplicate-source copies of the
short and last-hour rules likewise count once per source). No label, threshold,
fee, cost, cap or multiple-testing formula changed.

### Grouping of the 56, ordered by specs then distinct channels unlocked

| Group (missing block or indicator) | Specs | Channels unlocked | Status / what is still needed |
| --- | ---: | ---: | --- |
| Monday two-lower-close long (`consecutive_lower_closes`) | 5 | 1 | Built and run; 3 counted results after source dedupe |
| Higher-close short (`close_above_prev_close`) | 3 | 1 | Built and run; 1 counted result after source dedupe |
| SPY last-hour low/high (`last_hour_extreme_entry`) | 2 | 1 | Built and run; 1 counted result after source dedupe |
| QQQ 5m session-VWAP reversion (`session_vwap_reversion`, `session_vwap_exit`) | 1 | 1 | Built and run; 1 counted result |
| Choppiness below 50 + RSI(2) below 20 (`choppiness_index`, `choppiness`) | 1 | 1 | Block and indicator built; spec stays blocked because the stored quote states no exit, stop or target (its `exit_rule` field is context-filled from a different Monday-close strategy) |
| RSI Divergence (ProRealCode plot/pivot lookback) | 5 | 1 | Needs the indicator's plot/pivot lookback definition or code; settings [3, 40, 70, 20] alone are not enough |
| Four-stochastic divergence and EMA rider | 4 | 1 | Needs a stochastic-divergence block, clean parameter sets/stop buffer/asset for the garbled examples, and an EMA-rider pattern definition |
| Lower/upper early-boundary SPY strategy | 3 | 1 | Needs the boundary formula/width deferred to code, hourly VWAP stop and semi-hourly intraday execution rule; one copy also needs portfolio position sizing |
| Bull/bear flag + four-index SMT divergence | 3 | 1 | Needs flag boundaries, SMT definition and indices, and partial swing-level exit; stop buffer and partial fraction are unstated ranges in some copies |
| ICT short (sweep of highs + 1h gap + daily gap edge) | 3 | 1 | Needs an asset name, repeatable entry definition and stop/target; the quote gives one example trade and a discretionary combination |
| VIX breakout SPY (long and short) | 2 | 1 | Needs a VIX breakout threshold, lookback window and VIX series/entry block; the quote states neither threshold nor window |
| Power-of-tower / John Wick | 2 | 1 | Needs the entry block definition, ATR period and a single target; the target is a 50-100% range |
| 半神 MACD conditional ATR stop + 1:1 partial exit | 2 | 1 | Needs the conditional 1/2/3 ATR stop by signal-bar range and the remainder exit after a 1:1 partial |
| 滚仓 leverage-ladder example | 2 | 1 | Needs a repeatable entry signal and leverage/add-on/liquidation modeling; the 1x engine cannot model 50x margin doubling |
| Fibonacci 50%/61.8% pullback zones | 2 | 1 | Needs a Fibonacci-retracement entry block, numeric stop level/buffer and entry-anchored targets; the quote says "here" for both |
| Hull MA period + three-consecutive-bullish-days exit | 1 | 1 | Needs the Hull MA period and a three-consecutive-bullish-days exit definition |
| RSI pullback confirmation | 1 | 1 | Needs the entry confirmation trigger for the stated 5-day RSI 30 pullback / 50 exit / 200-day filter |
| VWAP extension in daily-ATR units | 1 | 1 | Needs an ATR period, a single target and a block measuring VWAP extension in daily ATR units |
| Sneaky-pivot sequence | 1 | 1 | Needs the pivot definition (three bars holding the pivot then a close above the prior high) |
| 9 EMA extension | 1 | 1 | Needs a numeric separation threshold and timeframe; no EMA-distance default exists |
| QQQ 5m trade box | 1 | 1 | Needs the box top/bottom definition and a midpoint/opposite-side target block |
| Pitchfork chart pattern | 1 | 1 | Needs a pitchfork sequence definition and asset/timeframe clarification (context names ENQ futures 5m, not QQQ 1h) |
| PEAD consolidation | 1 | 1 | Needs stored earnings dates, box length, contraction thresholds, exit day (3-5), partial fraction (1/3-1/2), trailing MA (10/20/50) and usual-daily-move lookback |
| Box-top double-top/lower-third retest | 1 | 1 | Needs the numeric box lookback and pivot confirmation window, plus a single target rule |
| Leader-pivot entry | 1 | 1 | Needs the general long-only leader-pivot block definition; the spec currently uses one SOL example on BTC |
| Intraday parabolic short / VWAP failed bounce | 1 | 1 | Needs the failed-bounce VWAP block, prior-gain and lookback thresholds, and intraday mapping; daily QQQ does not fit |
| Vegas-tunnel band pullback + 1R partial/EMA676 trailing | 1 | 1 | Needs the Vegas-tunnel entry block, volume-average lookback and the partial-then-EMA676 trailing exit |
| SMC order-block tutorial | 1 | 1 | Needs an exact order-block definition, entry confirmation, stop buffer and numeric target |
| Community ADX + chart stop line | 1 | 1 | Needs the correct quoted section, custom community-ADX definition and numeric chart stop line |
| Percentage stop + 5m entry confirmation | 1 | 1 | 2027-01-02: 5m MRVL is now stored and `percent_from_entry`/`close_vs_ma_exit` cover the stated 2% stop and 9 EMA close exit, but the five-minute breakout level and "as the stock stabilized" entry trigger are unquantified |
| TSLA SMA periods + trailing stop + portfolio allocation | 1 | 1 | Needs fast/slow SMA periods, a 20% trailing-stop block and the shared 1h/4h/1d portfolio-allocation block (5%/10%/20%) |

Totals: 11 of the 56 specs (4 groups, 1 channel) are now runnable and run; 1 spec
(1 group) has its missing indicator and block built but stays blocked on an
unstated exit/stop; 44 specs in 26 groups (7 channels) remain blocked because
they need a value, definition or pattern that the stored creator text does not
state, so no parameter was guessed and no spec was run.

## Claim-pool pass (2026-12-31)

Screened the **477** testable claims that had no rule card and no spec at pass
start (of 854 testable claims), in this order: 已泰 (1 counted rule, 2 away from
the 3-rule gate), 投机实验室 (434 claims; already 28 counted), Algomatic Trading
Database (20 claims, 5 counted), 罗尼交易指南 (13 claims, 3 counted), and the
投机实验室 (Speculation Lab) alias (3 claims, same channel id). Second read of
the stored claim text left **1** complete executable rule and **476** claims out.

- **Built and run:** `e5a30d4755130bf1` (投机实验室, source video
  `https://www.youtube.com/watch?v=T1CawPmNG-0`), BTC-USD 1d short. Entry
  `prev_close_break` already requires the prior bearish bar and a close below
  that bar's close, matching the stored quote's "价格泛红 ... 跌破前一日k线的收盘价".
  Exit `prev_close_exit(lookback=1)` closes the short at the next open after a
  close back above the prior day's close, matching "占上前一日k线的收盘价 ...
  立刻止损离场". Stop and target are `none`; the quote states no separate price
  stop or fixed target. All masks use only the current and prior completed bar,
  and the `prev_close_break` signal bar closes before the next-open fill (no
  look-ahead). The quote's earlier small-size trial entry on a gap-up reversal
  is not modeled. The stored claim record supplies BTC and daily; the quote's
  prior-day K-line close and multi-day text imply daily bars. The spec was built
  from the rule card by the normal claims batch runner (no new engine block) and
  produced 412 trades, profit factor 0.7474 at 5 bp and 0.7790 at 2 bp, total
  return -77.28% / -70.87%; it is one counted rule (投机实验室 28 -> 29).
- **Left out (476):** 226 already represented by a same-source tested rule (225
  in already-tested clusters plus 1 sibling of the new rule); 210 not a complete
  executable rule on second read (130 missing asset/timeframe/direction, 28
  order-flow/order-block dependent, 16 range or alternative parameters, 15
  undefined chart pattern/support-resistance, 9 example-only, 12 other vague or
  discretionary); 40 with core fields but no stored series for the stated asset
  or interval (for example BTC 15m/1h, ETH 15m, BTC/ETH 5m, ES/SPY 5m, NQ
  daily/5m/1h, GOLD daily/15m/1m, EURUSD 15m/4h/1h). Near-complete examples left
  out: the BTC 15m pivot-point claim `b0edc5923d4820c4` leaves the stop as an
  undefined "SE" or short-term low/high alternative and the target as "2:1 or
  better"; the wedge and trend-day claims lack pattern/entry thresholds.
- No label, verdict threshold, band definition, fee, cost, cap or multiple-testing
  N was changed; no claim file or price series was edited or fetched.
